"""
Custom exceptions for the API client.

This module defines a set of exceptions that can be raised by the API client
to provide more specific and user-friendly error messages for common issues
like connection problems or authentication failures.
"""


class APIClientError(Exception):
    """Base exception for all API client errors."""

    def __init__(self, message="An unexpected error occurred with the API client."):
        self.message = message
        super().__init__(self.message)

    def __str__(self):
        return self.message


class APIConnectionError(APIClientError):
    """
    Raised when the client can't connect to the API.

    This usually indicates a network problem, a DNS failure, or that the
    API service is down.
    """

    def __init__(
        self,
        message="Could not connect to the API. Please check your network connection and try again.",
    ):
        super().__init__(message)


class AuthenticationError(APIClientError):
    """
    Raised when authentication fails (e.g., invalid API key).

    This corresponds to HTTP 401 Unauthorized or 403 Forbidden responses.
    """

    def __init__(
        self,
        message="Authentication failed. Please check your API key and permissions.",
    ):
        super().__init__(message)


class APIError(APIClientError):
    """
    Raised for other non-2xx API responses.

    This is a general-purpose exception for API errors that aren't related to
    connection or authentication, such as a 400 Bad Request or a 500 Internal
    Server Error.
    """

    def __init__(self, status_code, response_body):
        self.status_code = status_code
        self.response_body = response_body
        message = f"API request failed with status {status_code}: {response_body}"
        super().__init__(message)

    def __str__(self):
        return f"HTTP {self.status_code} Error: {self.response_body}"