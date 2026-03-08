"""
Unit tests for Lambda handler function.

Tests specific examples and edge cases for the main Lambda handler,
including request validation, error handling, and response formatting.
"""

import json
import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone

from lambda_function import lambda_handler, create_success_response
from url_parser import RepositoryURL
from github_client import RepositoryStructure, GitHubAPIError
from bedrock_client import AnalysisResult, BedrockAnalysisError


class TestLambdaHandler:
    """Test suite for lambda_handler function."""
    
    def test_missing_repository_url(self):
        """Test that missing repository_url returns validation error."""
        event = {
            'body': json.dumps({})
        }
        context = {}
        
        response = lambda_handler(event, context)
        
        assert response['statusCode'] == 400
        body = json.loads(response['body'])
        assert body['status'] == 'error'
        assert body['error']['code'] == 'VALIDATION_ERROR'
        assert 'repository_url' in body['error']['message']
    
    def test_invalid_json_body(self):
        """Test that invalid JSON returns validation error."""
        event = {
            'body': 'not valid json'
        }
        context = {}
        
        response = lambda_handler(event, context)
        
        assert response['statusCode'] == 400
        body = json.loads(response['body'])
        assert body['status'] == 'error'
        assert body['error']['code'] == 'VALIDATION_ERROR'
        assert 'JSON' in body['error']['message']
    
    def test_invalid_github_url(self):
        """Test that invalid GitHub URL returns invalid URL error."""
        event = {
            'body': json.dumps({
                'repository_url': 'https://gitlab.com/owner/repo'
            })
        }
        context = {}
        
        response = lambda_handler(event, context)
        
        assert response['statusCode'] == 400
        body = json.loads(response['body'])
        assert body['status'] == 'error'
        assert body['error']['code'] == 'INVALID_URL'
    
    @patch('lambda_function.check_cache')
    def test_cache_hit_returns_cached_result(self, mock_check_cache):
        """Test that cache hit returns cached analysis without calling GitHub or Bedrock."""
        cached_analysis = {
            'project_summary': 'Cached summary',
            'tech_stack': ['Python'],
            'folder_map': [],
            'entry_point': 'main.py',
            'execution_flow': 'Cached flow',
            'recommended_files': ['main.py'],
            'setup_instructions': 'Cached setup'
        }
        mock_check_cache.return_value = cached_analysis
        
        event = {
            'body': json.dumps({
                'repository_url': 'https://github.com/owner/repo'
            })
        }
        context = {}
        
        response = lambda_handler(event, context)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['status'] == 'success'
        assert body['data']['cached'] is True
        assert body['data']['analysis'] == cached_analysis
        assert body['data']['repository_url'] == 'https://github.com/owner/repo'
    
    @patch('lambda_function.store_in_cache')
    @patch('lambda_function.analyze_with_bedrock')
    @patch('lambda_function.fetch_repository_structure')
    @patch('lambda_function.check_cache')
    def test_cache_miss_performs_full_analysis(
        self, mock_check_cache, mock_fetch, mock_analyze, mock_store
    ):
        """Test that cache miss triggers GitHub fetch and Bedrock analysis."""
        # Mock cache miss
        mock_check_cache.return_value = None
        
        # Mock GitHub fetch
        mock_repo_structure = RepositoryStructure(
            name='test-repo',
            description='Test repository',
            readme_content='# Test',
            directory_tree={'tree': []},
            primary_language='Python',
            languages={'Python': 1000}
        )
        mock_fetch.return_value = mock_repo_structure
        
        # Mock Bedrock analysis
        mock_analysis = AnalysisResult(
            project_summary='Test summary',
            tech_stack=['Python'],
            folder_map=[{'folder': 'src', 'purpose': 'Source code'}],
            entry_point='main.py',
            execution_flow='Test flow',
            recommended_files=['main.py'],
            setup_instructions='pip install'
        )
        mock_analyze.return_value = mock_analysis
        
        event = {
            'body': json.dumps({
                'repository_url': 'https://github.com/owner/repo'
            })
        }
        context = {}
        
        response = lambda_handler(event, context)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['status'] == 'success'
        assert body['data']['cached'] is False
        assert body['data']['analysis']['project_summary'] == 'Test summary'
        
        # Verify all functions were called
        mock_check_cache.assert_called_once()
        mock_fetch.assert_called_once_with('owner', 'repo')
        mock_analyze.assert_called_once()
        mock_store.assert_called_once()
    
    @patch('lambda_function.fetch_repository_structure')
    @patch('lambda_function.check_cache')
    def test_github_repo_not_found(self, mock_check_cache, mock_fetch):
        """Test that GitHub 404 error returns repo not found error."""
        mock_check_cache.return_value = None
        mock_fetch.side_effect = GitHubAPIError(
            "Repository not found",
            status_code=404,
            error_type='REPO_NOT_FOUND'
        )
        
        event = {
            'body': json.dumps({
                'repository_url': 'https://github.com/owner/nonexistent'
            })
        }
        context = {}
        
        response = lambda_handler(event, context)
        
        assert response['statusCode'] == 404
        body = json.loads(response['body'])
        assert body['status'] == 'error'
        assert body['error']['code'] == 'REPO_NOT_FOUND'
    
    @patch('lambda_function.fetch_repository_structure')
    @patch('lambda_function.check_cache')
    def test_github_access_denied(self, mock_check_cache, mock_fetch):
        """Test that GitHub 403 error returns access denied error."""
        mock_check_cache.return_value = None
        mock_fetch.side_effect = GitHubAPIError(
            "Access denied",
            status_code=403,
            error_type='ACCESS_DENIED'
        )
        
        event = {
            'body': json.dumps({
                'repository_url': 'https://github.com/owner/private-repo'
            })
        }
        context = {}
        
        response = lambda_handler(event, context)
        
        assert response['statusCode'] == 403
        body = json.loads(response['body'])
        assert body['status'] == 'error'
        assert body['error']['code'] == 'ACCESS_DENIED'
    
    @patch('lambda_function.fetch_repository_structure')
    @patch('lambda_function.check_cache')
    def test_github_rate_limit(self, mock_check_cache, mock_fetch):
        """Test that GitHub rate limit error is handled correctly."""
        mock_check_cache.return_value = None
        mock_fetch.side_effect = GitHubAPIError(
            "Rate limit exceeded",
            status_code=429,
            error_type='GITHUB_RATE_LIMIT'
        )
        
        event = {
            'body': json.dumps({
                'repository_url': 'https://github.com/owner/repo'
            })
        }
        context = {}
        
        response = lambda_handler(event, context)
        
        assert response['statusCode'] == 429
        body = json.loads(response['body'])
        assert body['status'] == 'error'
        assert body['error']['code'] == 'GITHUB_RATE_LIMIT'
    
    @patch('lambda_function.analyze_with_bedrock')
    @patch('lambda_function.fetch_repository_structure')
    @patch('lambda_function.check_cache')
    def test_bedrock_analysis_failed(self, mock_check_cache, mock_fetch, mock_analyze):
        """Test that Bedrock analysis failure returns analysis failed error."""
        mock_check_cache.return_value = None
        
        mock_repo_structure = RepositoryStructure(
            name='test-repo',
            description='Test',
            readme_content='# Test',
            directory_tree={'tree': []},
            primary_language='Python',
            languages={}
        )
        mock_fetch.return_value = mock_repo_structure
        
        mock_analyze.side_effect = BedrockAnalysisError(
            "Analysis failed",
            error_type='ANALYSIS_FAILED'
        )
        
        event = {
            'body': json.dumps({
                'repository_url': 'https://github.com/owner/repo'
            })
        }
        context = {}
        
        response = lambda_handler(event, context)
        
        assert response['statusCode'] == 500
        body = json.loads(response['body'])
        assert body['status'] == 'error'
        assert body['error']['code'] == 'ANALYSIS_FAILED'
    
    @patch('lambda_function.store_in_cache')
    @patch('lambda_function.analyze_with_bedrock')
    @patch('lambda_function.fetch_repository_structure')
    @patch('lambda_function.check_cache')
    def test_cache_storage_failure_still_returns_success(
        self, mock_check_cache, mock_fetch, mock_analyze, mock_store
    ):
        """Test that cache storage failure doesn't prevent successful response."""
        mock_check_cache.return_value = None
        
        mock_repo_structure = RepositoryStructure(
            name='test-repo',
            description='Test',
            readme_content='# Test',
            directory_tree={'tree': []},
            primary_language='Python',
            languages={}
        )
        mock_fetch.return_value = mock_repo_structure
        
        mock_analysis = AnalysisResult(
            project_summary='Test summary',
            tech_stack=['Python'],
            folder_map=[],
            entry_point='main.py',
            execution_flow='Test flow',
            recommended_files=['main.py'],
            setup_instructions='pip install'
        )
        mock_analyze.return_value = mock_analysis
        
        # Mock cache storage failure
        mock_store.side_effect = Exception("DynamoDB error")
        
        event = {
            'body': json.dumps({
                'repository_url': 'https://github.com/owner/repo'
            })
        }
        context = {}
        
        response = lambda_handler(event, context)
        
        # Should still return success even though cache storage failed
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['status'] == 'success'
        assert body['data']['analysis']['project_summary'] == 'Test summary'


class TestCreateSuccessResponse:
    """Test suite for create_success_response helper function."""
    
    def test_creates_valid_response_structure(self):
        """Test that success response has correct structure."""
        analysis = {
            'project_summary': 'Test',
            'tech_stack': ['Python'],
            'folder_map': [],
            'entry_point': 'main.py',
            'execution_flow': 'Flow',
            'recommended_files': ['main.py'],
            'setup_instructions': 'Setup'
        }
        
        response = create_success_response(
            repo_url='https://github.com/owner/repo',
            analysis=analysis,
            cached=True,
            analyzed_at='2024-01-15T10:00:00Z'
        )
        
        assert response['statusCode'] == 200
        assert 'headers' in response
        assert response['headers']['Content-Type'] == 'application/json'
        assert response['headers']['Access-Control-Allow-Origin'] == '*'
        
        body = json.loads(response['body'])
        assert body['status'] == 'success'
        assert body['data']['repository_url'] == 'https://github.com/owner/repo'
        assert body['data']['analysis'] == analysis
        assert body['data']['cached'] is True
        assert body['data']['analyzed_at'] == '2024-01-15T10:00:00Z'
