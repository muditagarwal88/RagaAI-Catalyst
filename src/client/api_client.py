import requests
import os

# --- Custom Exceptions for Clearer Feedback ---

class APIError(Exception):
    """Base exception for all API client errors."""
    pass

class ConnectionAPIError(APIError):
    """Raised when the client can't connect to the server."""
    pass

class AuthenticationAPIError(APIError):
    """Raised for authentication failures (e.g., 401 Unauthorized, 403 Forbidden)."""
    pass

class TimeoutAPIError(APIError):
    """Raised when a request to the API times out."""
    pass


# --- API Client ---

class ApiClient:
    """
    A client for interacting with a remote API, with a focus on
    clear, user-friendly error messages for common problems.
    """
    def __init__(self, base_url: str, api_key: str = None, timeout: int = 15):
        if not base_url:
            raise ValueError("The 'base_url' cannot be empty.")

        self.base_url = base_url.rstrip('/')
        self.timeout = timeout

        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "Accept": "application/json",
        })

        # Prefer the provided API key, but fall back to an environment variable.
        # This makes configuration more flexible for the user.
        effective_api_key = api_key or os.environ.get("MY_API_KEY")
        if effective_api_key:
            self.session.headers.update({"Authorization": f"Bearer {effective_api_key}"})

    def _request(self, method: str, endpoint: str, **kwargs) -> dict:
        """
        The core method for making API requests.

        It wraps the 'requests' library to translate low-level network
        errors into high-level, actionable exceptions.
        """
        url = f"{self.base_url}/{endpoint.lstrip('/')}"

        # Ensure our default timeout is set if not overridden by the caller.
        kwargs.setdefault("timeout", self.timeout)

        try:
            response = self.session.request(method, url, **kwargs)
            self._handle_error_response(response)
            return response.json()

        except requests.exceptions.Timeout as e:
            raise TimeoutAPIError(
                f"The request to '{url}' timed out after {kwargs['timeout']} seconds. "
                "The server might be under heavy load, or your network connection may be slow."
            ) from e

        except requests.exceptions.ConnectionError as e:
            raise ConnectionAPIError(
                f"Could not connect to the server at '{self.base_url}'. "
                "Please check your network connection and the server address."
            ) from e

        except requests.exceptions.RequestException as e:
            # Catch any other low-level requests exceptions.
            raise APIError(f"An unexpected network error occurred: {e}") from e

    def _handle_error_response(self, response: requests.Response):
        """
        Checks the HTTP response for errors and raises the appropriate exception.
        """
        if response.ok:
            return

        if response.status_code in [401, 403]:
            raise AuthenticationAPIError(
                "Authentication failed. Please check that your API key is correct and has the "
                f"necessary permissions. (Status: {response.status_code})"
            )

        # For other errors, try to get a meaningful message from the response body.
        try:
            # Many APIs return a JSON object with an error message.
            error_details = response.json().get("detail", response.text)
        except requests.exceptions.JSONDecodeError:
            error_details = response.text

        raise APIError(
            f"API request failed with status {response.status_code}: {error_details}"
        )

    def get(self, endpoint: str, params: dict = None) -> dict:
        """Sends a GET request to the specified endpoint."""
        return self._request("GET", endpoint, params=params)

    def post(self, endpoint: str, json_data: dict) -> dict:
        """Sends a POST request with JSON data to the specified endpoint."""
        return self._request("POST", endpoint, json=json_data)

    def put(self, endpoint: str, json_data: dict) -> dict:
        """Sends a PUT request with JSON data to the specified endpoint."""
        return self._request("PUT", endpoint, json=json_data)

    def delete(self, endpoint: str) -> dict:
        """Sends a DELETE request to the specified endpoint."""
        return self._request("DELETE", endpoint)