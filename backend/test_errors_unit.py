"""
Unit tests for error models and response formatting.
"""

import pytest
from errors import (
    APIError,
    INVALID_URL, REPO_NOT_FOUND, ACCESS_DENIED, GITHUB_RATE_LIMIT,
    ANALYSIS_FAILED, CACHE_ERROR, TIMEOUT, VALIDATION_ERROR, INTERNAL_ERROR,
    invalid_url_error, repo_not_found_error, access_denied_error,
    github_rate_limit_error, analysis_failed_error, cache_error,
    timeout_error, validation_error, internal_error
)


class TestAPIError:
    """Test cases for APIError class."""
    
    def test_to_response_basic(self):
        """Test basic error response formatting."""
        error = APIError(code="TEST_ERROR", message="Test message")
        response = error.to_response(400)
        
        assert response['statusCode'] == 400
        assert response['body']['status'] == 'error'
        assert response['body']['error']['code'] == 'TEST_ERROR'
        assert response['body']['error']['message'] == 'Test message'
    
    def test_to_response_includes_cors_headers(self):
        """Test that response includes CORS headers."""
        error = APIError(code="TEST_ERROR", message="Test")
        response = error.to_response(500)
        
        assert 'headers' in response
        assert response['headers']['Access-Control-Allow-Origin'] == '*'
        assert 'Content-Type' in response['headers']
        assert 'Access-Control-Allow-Headers' in response['headers']
        assert 'Access-Control-Allow-Methods' in response['headers']
    
    def test_to_response_different_status_codes(self):
        """Test response with different HTTP status codes."""
        error = APIError(code="ERROR", message="Message")
        
        response_400 = error.to_response(400)
        assert response_400['statusCode'] == 400
        
        response_404 = error.to_response(404)
        assert response_404['statusCode'] == 404
        
        response_500 = error.to_response(500)
        assert response_500['statusCode'] == 500


class TestErrorConstants:
    """Test that error code constants are defined."""
    
    def test_error_codes_exist(self):
        """Test all required error codes are defined."""
        assert INVALID_URL == 'INVALID_URL'
        assert REPO_NOT_FOUND == 'REPO_NOT_FOUND'
        assert ACCESS_DENIED == 'ACCESS_DENIED'
        assert GITHUB_RATE_LIMIT == 'GITHUB_RATE_LIMIT'
        assert ANALYSIS_FAILED == 'ANALYSIS_FAILED'
        assert CACHE_ERROR == 'CACHE_ERROR'
        assert TIMEOUT == 'TIMEOUT'
        assert VALIDATION_ERROR == 'VALIDATION_ERROR'
        assert INTERNAL_ERROR == 'INTERNAL_ERROR'


class TestHelperFunctions:
    """Test cases for error helper functions."""
    
    def test_invalid_url_error_without_url(self):
        """Test invalid URL error without specific URL."""
        error = invalid_url_error()
        assert error.code == INVALID_URL
        assert "valid GitHub repository URL" in error.message
        assert "https://github.com/owner/repo" in error.message
    
    def test_invalid_url_error_with_url(self):
        """Test invalid URL error with specific URL."""
        error = invalid_url_error("http://example.com")
        assert error.code == INVALID_URL
        assert "http://example.com" in error.message
    
    def test_repo_not_found_error_without_repo(self):
        """Test repository not found error without repo name."""
        error = repo_not_found_error()
        assert error.code == REPO_NOT_FOUND
        assert "could not be found" in error.message
    
    def test_repo_not_found_error_with_repo(self):
        """Test repository not found error with repo name."""
        error = repo_not_found_error("owner/repo")
        assert error.code == REPO_NOT_FOUND
        assert "owner/repo" in error.message
    
    def test_access_denied_error_without_repo(self):
        """Test access denied error without repo name."""
        error = access_denied_error()
        assert error.code == ACCESS_DENIED
        assert "denied" in error.message
        assert "private" in error.message
    
    def test_access_denied_error_with_repo(self):
        """Test access denied error with repo name."""
        error = access_denied_error("owner/private-repo")
        assert error.code == ACCESS_DENIED
        assert "owner/private-repo" in error.message
    
    def test_github_rate_limit_error(self):
        """Test GitHub rate limit error."""
        error = github_rate_limit_error()
        assert error.code == GITHUB_RATE_LIMIT
        assert "rate limit" in error.message
        assert "try again" in error.message
    
    def test_analysis_failed_error_without_reason(self):
        """Test analysis failed error without reason."""
        error = analysis_failed_error()
        assert error.code == ANALYSIS_FAILED
        assert "AI analysis failed" in error.message
    
    def test_analysis_failed_error_with_reason(self):
        """Test analysis failed error with reason."""
        error = analysis_failed_error("Model timeout")
        assert error.code == ANALYSIS_FAILED
        assert "Model timeout" in error.message
    
    def test_cache_error_without_operation(self):
        """Test cache error without operation."""
        error = cache_error()
        assert error.code == CACHE_ERROR
        assert "Cache operation failed" in error.message
    
    def test_cache_error_with_operation(self):
        """Test cache error with operation."""
        error = cache_error("read")
        assert error.code == CACHE_ERROR
        assert "read" in error.message
    
    def test_timeout_error_without_operation(self):
        """Test timeout error without operation."""
        error = timeout_error()
        assert error.code == TIMEOUT
        assert "timed out" in error.message
    
    def test_timeout_error_with_operation(self):
        """Test timeout error with operation."""
        error = timeout_error("GitHub API")
        assert error.code == TIMEOUT
        assert "GitHub API" in error.message
    
    def test_validation_error_without_details(self):
        """Test validation error without details."""
        error = validation_error()
        assert error.code == VALIDATION_ERROR
        assert "validation failed" in error.message.lower()
    
    def test_validation_error_with_field_only(self):
        """Test validation error with field only."""
        error = validation_error(field="repository_url")
        assert error.code == VALIDATION_ERROR
        assert "repository_url" in error.message
    
    def test_validation_error_with_field_and_reason(self):
        """Test validation error with field and reason."""
        error = validation_error(field="repository_url", reason="missing")
        assert error.code == VALIDATION_ERROR
        assert "repository_url" in error.message
        assert "missing" in error.message
    
    def test_validation_error_with_reason_only(self):
        """Test validation error with reason only."""
        error = validation_error(reason="Invalid format")
        assert error.code == VALIDATION_ERROR
        assert "Invalid format" in error.message
    
    def test_internal_error_without_details(self):
        """Test internal error without details."""
        error = internal_error()
        assert error.code == INTERNAL_ERROR
        assert "internal error" in error.message.lower()
    
    def test_internal_error_with_details(self):
        """Test internal error with details."""
        error = internal_error("Database connection failed")
        assert error.code == INTERNAL_ERROR
        assert "Database connection failed" in error.message


class TestErrorResponseIntegration:
    """Test error responses in API Gateway format."""
    
    def test_invalid_url_response_format(self):
        """Test invalid URL error produces correct API response."""
        error = invalid_url_error("bad-url")
        response = error.to_response(400)
        
        assert response['statusCode'] == 400
        assert response['body']['status'] == 'error'
        assert response['body']['error']['code'] == INVALID_URL
        assert "bad-url" in response['body']['error']['message']
    
    def test_repo_not_found_response_format(self):
        """Test repo not found error produces correct API response."""
        error = repo_not_found_error("owner/repo")
        response = error.to_response(404)
        
        assert response['statusCode'] == 404
        assert response['body']['error']['code'] == REPO_NOT_FOUND
    
    def test_rate_limit_response_format(self):
        """Test rate limit error produces correct API response."""
        error = github_rate_limit_error()
        response = error.to_response(429)
        
        assert response['statusCode'] == 429
        assert response['body']['error']['code'] == GITHUB_RATE_LIMIT
    
    def test_internal_error_response_format(self):
        """Test internal error produces correct API response."""
        error = internal_error()
        response = error.to_response(500)
        
        assert response['statusCode'] == 500
        assert response['body']['error']['code'] == INTERNAL_ERROR
