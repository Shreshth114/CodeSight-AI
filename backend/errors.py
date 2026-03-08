"""
Error models and response formatting for CodeSight AI API.

This module provides standardized error handling with error codes,
messages, and API Gateway response formatting.
"""

from dataclasses import dataclass
from typing import Dict, Any


@dataclass
class APIError:
    """
    Standardized error response model.
    
    Attributes:
        code: Error code identifier (e.g., INVALID_URL, REPO_NOT_FOUND)
        message: Human-readable error message
    """
    code: str
    message: str
    
    def to_response(self, status_code: int) -> Dict[str, Any]:
        """
        Convert error to API Gateway response format.
        
        Args:
            status_code: HTTP status code for the response
            
        Returns:
            dict: API Gateway response with status code, headers, and body
        """
        return {
            'statusCode': status_code,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type',
                'Access-Control-Allow-Methods': 'POST, OPTIONS'
            },
            'body': {
                'status': 'error',
                'error': {
                    'code': self.code,
                    'message': self.message
                }
            }
        }


# Error code constants
INVALID_URL = 'INVALID_URL'
REPO_NOT_FOUND = 'REPO_NOT_FOUND'
ACCESS_DENIED = 'ACCESS_DENIED'
GITHUB_RATE_LIMIT = 'GITHUB_RATE_LIMIT'
ANALYSIS_FAILED = 'ANALYSIS_FAILED'
CACHE_ERROR = 'CACHE_ERROR'
TIMEOUT = 'TIMEOUT'
VALIDATION_ERROR = 'VALIDATION_ERROR'
INTERNAL_ERROR = 'INTERNAL_ERROR'


# Helper functions for common error responses

def invalid_url_error(url: str = None) -> APIError:
    """
    Create an invalid URL error.
    
    Args:
        url: Optional URL that was invalid
        
    Returns:
        APIError: Error instance for invalid URL
    """
    message = "The provided URL is not a valid GitHub repository URL. Expected format: https://github.com/owner/repo"
    if url:
        message = f"{message}. Received: {url}"
    return APIError(code=INVALID_URL, message=message)


def repo_not_found_error(repo: str = None) -> APIError:
    """
    Create a repository not found error.
    
    Args:
        repo: Optional repository identifier
        
    Returns:
        APIError: Error instance for repository not found
    """
    message = "The repository could not be found. Please check the URL and try again."
    if repo:
        message = f"Repository '{repo}' could not be found. Please check the URL and try again."
    return APIError(code=REPO_NOT_FOUND, message=message)


def access_denied_error(repo: str = None) -> APIError:
    """
    Create an access denied error.
    
    Args:
        repo: Optional repository identifier
        
    Returns:
        APIError: Error instance for access denied
    """
    message = "Access to the repository is denied. The repository may be private or require authentication."
    if repo:
        message = f"Access to repository '{repo}' is denied. The repository may be private or require authentication."
    return APIError(code=ACCESS_DENIED, message=message)


def github_rate_limit_error() -> APIError:
    """
    Create a GitHub rate limit error.
    
    Returns:
        APIError: Error instance for rate limit exceeded
    """
    return APIError(
        code=GITHUB_RATE_LIMIT,
        message="GitHub API rate limit exceeded. Please try again in a few minutes."
    )


def analysis_failed_error(reason: str = None) -> APIError:
    """
    Create an analysis failed error.
    
    Args:
        reason: Optional reason for analysis failure
        
    Returns:
        APIError: Error instance for analysis failure
    """
    message = "AI analysis failed. Please try again later."
    if reason:
        message = f"AI analysis failed: {reason}"
    return APIError(code=ANALYSIS_FAILED, message=message)


def cache_error(operation: str = None) -> APIError:
    """
    Create a cache operation error.
    
    Args:
        operation: Optional cache operation that failed
        
    Returns:
        APIError: Error instance for cache error
    """
    message = "Cache operation failed. The request will proceed without caching."
    if operation:
        message = f"Cache {operation} operation failed. The request will proceed without caching."
    return APIError(code=CACHE_ERROR, message=message)


def timeout_error(operation: str = None) -> APIError:
    """
    Create a timeout error.
    
    Args:
        operation: Optional operation that timed out
        
    Returns:
        APIError: Error instance for timeout
    """
    message = "The request timed out. Please try again."
    if operation:
        message = f"The {operation} operation timed out. Please try again."
    return APIError(code=TIMEOUT, message=message)


def validation_error(field: str = None, reason: str = None) -> APIError:
    """
    Create a validation error.
    
    Args:
        field: Optional field that failed validation
        reason: Optional reason for validation failure
        
    Returns:
        APIError: Error instance for validation error
    """
    message = "Request validation failed. Please check your input."
    if field and reason:
        message = f"Validation failed for field '{field}': {reason}"
    elif field:
        message = f"Validation failed for field '{field}'."
    elif reason:
        message = f"Validation failed: {reason}"
    return APIError(code=VALIDATION_ERROR, message=message)


def internal_error(details: str = None) -> APIError:
    """
    Create an internal server error.
    
    Args:
        details: Optional error details (should not expose sensitive info)
        
    Returns:
        APIError: Error instance for internal error
    """
    message = "An internal error occurred. Please try again later."
    if details:
        message = f"An internal error occurred: {details}"
    return APIError(code=INTERNAL_ERROR, message=message)
