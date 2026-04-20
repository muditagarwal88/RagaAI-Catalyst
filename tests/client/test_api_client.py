import pytest
import requests
import requests_mock

# Note: In a real project, these would be in separate files (e.g., my_app/client/exceptions.py)
# They are included here to make the test file self-contained and demonstrate the goal.

class ApiClientError(Exception):
    """Base exception for our API client."""
    pass


class ApiClientConnectionError(ApiClientError):
    """Indicates a problem connecting to the API server."""
    pass


class ApiClientAuthenticationError(ApiClientError):
    """Indicates an authentication failure (e.g., bad API key)."""
    pass


# This is the "refactored" client we're testing.
# It translates low-level `requests` errors into our custom, user-friendly exceptions.
class ApiClient:
    def __init__(self, api_key: str, base_url: str = "https://api.service.com"):
        if not api_key:
            raise ValueError("API key cannot be empty.")
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({"Authorization": f"Bearer {api_key}"})

    def _request(self, method: str, endpoint: str) -> dict:
        url = f"{self.base_url}{endpoint}"
        try:
            response = self.session.request(method, url, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.ConnectionError as e:
            # Catch low-level network errors and raise a more helpful exception.
            raise ApiClientConnectionError(
                f"Could not connect to the API at {self.base_url}. "
                "Please check your network connection and the API host."
            ) from e
        except requests.exceptions.HTTPError as e:
            # Handle specific HTTP error codes with specific exceptions.
            if e.response.status_code in (401, 403):
                raise ApiClientAuthenticationError(
                    "Authentication failed. Please check your API key is correct "
                    "and has the necessary permissions."
                ) from e
            
            # For all other HTTP errors, raise a generic but informative error.
            raise ApiClientError(
                f"API request to '{endpoint}' failed with status {e.response.status_code}. "
                f"Response: {e.response.text}"
            ) from e

    def get_project(self, project_id: str) -> dict:
        return self._request("GET", f"/v1/projects/{project_id}")


# --- Tests ---

def test_get_project_success(requests_mock):
    """Verify a successful API call works as expected."""
    client = ApiClient(api_key="test-key")
    project_id = "proj_123"
    expected_response = {"id": project_id, "name": "My Test Project"}
    
    requests_mock.get(
        f"https://api.service.com/v1/projects/{project_id}",
        json=expected_response,
        status_code=200
    )

    project = client.get_project(project_id)
    assert project == expected_response


def test_connection_error_raises_clear_exception(requests_mock):
    """Verify network connection errors produce a user-friendly message."""
    client = ApiClient(api_key="test-key")
    project_id = "proj_123"
    
    requests_mock.get(
        f"https://api.service.com/v1/projects/{project_id}",
        exc=requests.exceptions.ConnectionError
    )

    with pytest.raises(ApiClientConnectionError) as exc_info:
        client.get_project(project_id)

    assert "Could not connect to the API" in str(exc_info.value)
    assert "check your network connection" in str(exc_info.value)


def test_authentication_error_raises_clear_exception(requests_mock):
    """Verify a 401 Unauthorized error produces a specific auth error."""
    client = ApiClient(api_key="invalid-key")
    project_id = "proj_123"
    
    requests_mock.get(
        f"https://api.service.com/v1/projects/{project_id}",
        status_code=401,
        json={"error": "Invalid authentication credentials"}
    )

    with pytest.raises(ApiClientAuthenticationError) as exc_info:
        client.get_project(project_id)

    assert "Authentication failed" in str(exc_info.value)
    assert "check your API key" in str(exc_info.value)


def test_server_error_raises_clear_exception(requests_mock):
    """Verify a 500 Internal Server Error includes the status and response body."""
    client = ApiClient(api_key="test-key")
    project_id = "proj_456"
    error_response = '{"detail": "An unexpected error occurred on the server."}'
    
    requests_mock.get(
        f"https://api.service.com/v1/projects/{project_id}",
        status_code=500,
        text=error_response
    )

    with pytest.raises(ApiClientError) as exc_info:
        client.get_project(project_id)

    # The error should contain the key info for debugging.
    assert "failed with status 500" in str(exc_info.value)
    assert f"Response: {error_response}" in str(exc_info.value)
    # Also, make sure it's not misidentified as an auth error.
    assert not isinstance(exc_info.value, ApiClientAuthenticationError)


def test_not_found_error_raises_clear_exception(requests_mock):
    """Verify a 404 Not Found error is handled gracefully."""
    client = ApiClient(api_key="test-key")
    project_id = "proj_nonexistent"
    error_response = '{"error": "Project not found"}'

    requests_mock.get(
        f"https://api.service.com/v1/projects/{project_id}",
        status_code=404,
        text=error_response
    )

    with pytest.raises(ApiClientError) as exc_info:
        client.get_project(project_id)

    assert "failed with status 404" in str(exc_info.value)
    assert f"Response: {error_response}" in str(exc_info.value)