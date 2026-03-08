"""Unit tests for Bedrock client module."""

import json
import pytest
from unittest.mock import Mock, patch, MagicMock
from botocore.exceptions import ClientError
from bedrock_client import (
    AnalysisResult,
    BedrockAnalysisError,
    analyze_with_bedrock,
    _construct_prompt,
    _invoke_bedrock_with_retry,
    BEDROCK_MODEL_ID,
    MAX_TOKENS,
    TEMPERATURE
)


class TestAnalysisResult:
    """Test AnalysisResult dataclass."""
    
    def test_to_dict_conversion(self):
        """Test converting AnalysisResult to dictionary."""
        result = AnalysisResult(
            project_summary="Test project",
            tech_stack=["Python", "Flask"],
            folder_map=[{"folder": "src", "purpose": "Source code"}],
            entry_point="app.py",
            execution_flow="Starts from app.py",
            recommended_files=["app.py", "README.md"],
            setup_instructions="Run pip install"
        )
        
        result_dict = result.to_dict()
        
        assert result_dict['project_summary'] == "Test project"
        assert result_dict['tech_stack'] == ["Python", "Flask"]
        assert len(result_dict['folder_map']) == 1
        assert result_dict['entry_point'] == "app.py"


class TestConstructPrompt:
    """Test prompt construction."""
    
    def test_basic_prompt_construction(self):
        """Test constructing prompt with basic repository data."""
        repo_data = {
            'name': 'test-repo',
            'readme_content': 'This is a test README',
            'directory_tree': {
                'tree': [
                    {'path': 'src/main.py'},
                    {'path': 'tests/test_main.py'}
                ]
            }
        }
        
        prompt = _construct_prompt(repo_data)
        
        assert 'test-repo' in prompt
        assert 'This is a test README' in prompt
        assert 'src/main.py' in prompt
        assert 'tests/test_main.py' in prompt
        assert 'You MUST respond with ONLY valid JSON' in prompt
    
    def test_prompt_with_missing_readme(self):
        """Test prompt construction when README is missing."""
        repo_data = {
            'name': 'test-repo',
            'directory_tree': {'tree': []}
        }
        
        prompt = _construct_prompt(repo_data)
        
        assert 'No README available' in prompt
    
    def test_prompt_truncates_long_tree(self):
        """Test that prompt truncates directory tree beyond 200 items."""
        tree_items = [{'path': f'file{i}.py'} for i in range(250)]
        repo_data = {
            'name': 'large-repo',
            'readme_content': 'Large repo',
            'directory_tree': {'tree': tree_items}
        }
        
        prompt = _construct_prompt(repo_data)
        
        assert 'and 50 more files' in prompt
    
    def test_prompt_truncates_long_readme(self):
        """Test that prompt truncates README beyond 2000 characters."""
        long_readme = 'A' * 3000
        repo_data = {
            'name': 'test-repo',
            'readme_content': long_readme,
            'directory_tree': {'tree': []}
        }
        
        prompt = _construct_prompt(repo_data)
        
        # Should only include first 2000 characters of README
        # Count 'A's in the README section (between "README: " and "Directory Structure:")
        readme_section = prompt.split('README: ')[1].split('\nDirectory Structure:')[0]
        assert len(readme_section) == 2000


class TestInvokeBedrockWithRetry:
    """Test Bedrock invocation with retry logic."""
    
    def test_successful_invocation(self):
        """Test successful Bedrock invocation."""
        mock_client = Mock()
        mock_response = {
            'body': Mock(read=Mock(return_value=json.dumps({
                'completion': json.dumps({
                    'project_summary': 'Test summary',
                    'tech_stack': ['Python'],
                    'folder_map': [],
                    'entry_point': 'main.py',
                    'execution_flow': 'Test flow',
                    'recommended_files': [],
                    'setup_instructions': 'Test setup'
                })
            }).encode()))
        }
        mock_client.invoke_model.return_value = mock_response
        
        result = _invoke_bedrock_with_retry(mock_client, "test prompt")
        
        assert result['project_summary'] == 'Test summary'
        assert result['tech_stack'] == ['Python']
        mock_client.invoke_model.assert_called_once()
    
    def test_invocation_with_correct_parameters(self):
        """Test that Bedrock is invoked with correct parameters."""
        mock_client = Mock()
        mock_response = {
            'body': Mock(read=Mock(return_value=json.dumps({
                'completion': '{}'
            }).encode()))
        }
        mock_client.invoke_model.return_value = mock_response
        
        _invoke_bedrock_with_retry(mock_client, "test prompt")
        
        call_args = mock_client.invoke_model.call_args
        assert call_args[1]['modelId'] == BEDROCK_MODEL_ID
        assert call_args[1]['contentType'] == 'application/json'
        assert call_args[1]['accept'] == 'application/json'
        
        body = json.loads(call_args[1]['body'])
        assert body['max_tokens'] == MAX_TOKENS
        assert body['temperature'] == TEMPERATURE
        assert body['prompt'] == "test prompt"
    
    def test_retry_on_throttling(self):
        """Test retry logic for throttling errors."""
        mock_client = Mock()
        
        # First call raises throttling error, second succeeds
        throttling_error = ClientError(
            {'Error': {'Code': 'ThrottlingException', 'Message': 'Rate exceeded'}},
            'invoke_model'
        )
        success_response = {
            'body': Mock(read=Mock(return_value=json.dumps({
                'completion': '{"project_summary": "test"}'
            }).encode()))
        }
        
        mock_client.invoke_model.side_effect = [throttling_error, success_response]
        
        with patch('time.sleep'):  # Mock sleep to speed up test
            result = _invoke_bedrock_with_retry(mock_client, "test prompt")
        
        assert result['project_summary'] == 'test'
        assert mock_client.invoke_model.call_count == 2
    
    def test_max_retries_exceeded(self):
        """Test that function raises error after max retries."""
        mock_client = Mock()
        
        throttling_error = ClientError(
            {'Error': {'Code': 'ThrottlingException', 'Message': 'Rate exceeded'}},
            'invoke_model'
        )
        mock_client.invoke_model.side_effect = throttling_error
        
        with patch('time.sleep'):
            with pytest.raises(BedrockAnalysisError) as exc_info:
                _invoke_bedrock_with_retry(mock_client, "test prompt")
        
        assert 'ThrottlingException' in str(exc_info.value)
        assert mock_client.invoke_model.call_count == 2  # Initial + 1 retry
    
    def test_json_parsing_error(self):
        """Test handling of invalid JSON response."""
        mock_client = Mock()
        mock_response = {
            'body': Mock(read=Mock(return_value=json.dumps({
                'completion': 'This is not valid JSON'
            }).encode()))
        }
        mock_client.invoke_model.return_value = mock_response
        
        with pytest.raises(BedrockAnalysisError) as exc_info:
            _invoke_bedrock_with_retry(mock_client, "test prompt")
        
        assert 'Failed to parse Bedrock response as JSON' in str(exc_info.value)
    
    def test_empty_completion(self):
        """Test handling of empty completion response."""
        mock_client = Mock()
        mock_response = {
            'body': Mock(read=Mock(return_value=json.dumps({
                'completion': ''
            }).encode()))
        }
        mock_client.invoke_model.return_value = mock_response
        
        with pytest.raises(BedrockAnalysisError) as exc_info:
            _invoke_bedrock_with_retry(mock_client, "test prompt")
        
        assert 'empty response' in str(exc_info.value)
    
    def test_markdown_code_block_cleanup(self):
        """Test that markdown code blocks are removed from response."""
        mock_client = Mock()
        json_content = '{"project_summary": "test"}'
        mock_response = {
            'body': Mock(read=Mock(return_value=json.dumps({
                'completion': f'```json\n{json_content}\n```'
            }).encode()))
        }
        mock_client.invoke_model.return_value = mock_response
        
        result = _invoke_bedrock_with_retry(mock_client, "test prompt")
        
        assert result['project_summary'] == 'test'


class TestAnalyzeWithBedrock:
    """Test main analyze_with_bedrock function."""
    
    @patch('bedrock_client._get_bedrock_client')
    def test_successful_analysis(self, mock_get_client):
        """Test successful repository analysis."""
        mock_client = Mock()
        mock_get_client.return_value = mock_client
        
        analysis_json = {
            'project_summary': 'A Python web application',
            'tech_stack': ['Python', 'Flask', 'SQLite'],
            'folder_map': [
                {'folder': 'src', 'purpose': 'Source code'},
                {'folder': 'tests', 'purpose': 'Unit tests'}
            ],
            'entry_point': 'app.py',
            'execution_flow': 'Application starts from app.py',
            'recommended_files': ['app.py', 'README.md', 'requirements.txt'],
            'setup_instructions': 'Run pip install -r requirements.txt'
        }
        
        mock_response = {
            'body': Mock(read=Mock(return_value=json.dumps({
                'completion': json.dumps(analysis_json)
            }).encode()))
        }
        mock_client.invoke_model.return_value = mock_response
        
        repo_data = {
            'name': 'test-repo',
            'readme_content': 'Test README',
            'directory_tree': {'tree': [{'path': 'app.py'}]}
        }
        
        result = analyze_with_bedrock(repo_data)
        
        assert isinstance(result, AnalysisResult)
        assert result.project_summary == 'A Python web application'
        assert result.tech_stack == ['Python', 'Flask', 'SQLite']
        assert len(result.folder_map) == 2
        assert result.entry_point == 'app.py'
    
    @patch('bedrock_client._get_bedrock_client')
    def test_missing_required_fields(self, mock_get_client):
        """Test error when response is missing required fields."""
        mock_client = Mock()
        mock_get_client.return_value = mock_client
        
        incomplete_json = {
            'project_summary': 'Test',
            'tech_stack': ['Python']
            # Missing other required fields
        }
        
        mock_response = {
            'body': Mock(read=Mock(return_value=json.dumps({
                'completion': json.dumps(incomplete_json)
            }).encode()))
        }
        mock_client.invoke_model.return_value = mock_response
        
        repo_data = {
            'name': 'test-repo',
            'readme_content': 'Test',
            'directory_tree': {'tree': []}
        }
        
        with pytest.raises(BedrockAnalysisError) as exc_info:
            analyze_with_bedrock(repo_data)
        
        assert 'missing required fields' in str(exc_info.value)
    
    @patch('bedrock_client._get_bedrock_client')
    def test_invalid_field_types(self, mock_get_client):
        """Test error when response has invalid field types."""
        mock_client = Mock()
        mock_get_client.return_value = mock_client
        
        invalid_json = {
            'project_summary': 'Test',
            'tech_stack': 'Python',  # Should be a list
            'folder_map': [],
            'entry_point': 'app.py',
            'execution_flow': 'Test',
            'recommended_files': [],
            'setup_instructions': 'Test'
        }
        
        mock_response = {
            'body': Mock(read=Mock(return_value=json.dumps({
                'completion': json.dumps(invalid_json)
            }).encode()))
        }
        mock_client.invoke_model.return_value = mock_response
        
        repo_data = {
            'name': 'test-repo',
            'readme_content': 'Test',
            'directory_tree': {'tree': []}
        }
        
        with pytest.raises(BedrockAnalysisError) as exc_info:
            analyze_with_bedrock(repo_data)
        
        assert 'tech_stack must be a list' in str(exc_info.value)
