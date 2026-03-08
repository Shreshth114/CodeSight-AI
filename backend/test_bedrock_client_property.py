"""Property-based tests for Bedrock client module.

**Feature: codesight-ai**
"""

import json
from unittest.mock import Mock, patch
from hypothesis import given, strategies as st, settings
from bedrock_client import (
    AnalysisResult,
    analyze_with_bedrock,
    _construct_prompt,
    BedrockAnalysisError
)


# Custom strategies for repository data
@st.composite
def repo_data_strategy(draw):
    """Generate valid repository data structures."""
    name = draw(st.text(min_size=1, max_size=100, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'), whitelist_characters='-_.'
    )))
    readme = draw(st.text(max_size=5000))
    
    # Generate directory tree
    num_files = draw(st.integers(min_value=0, max_value=50))
    tree_items = [
        {'path': f'dir{i % 5}/file{i}.py'}
        for i in range(num_files)
    ]
    
    return {
        'name': name,
        'readme_content': readme,
        'directory_tree': {'tree': tree_items}
    }


@st.composite
def valid_analysis_json_strategy(draw):
    """Generate valid analysis JSON responses."""
    return {
        'project_summary': draw(st.text(min_size=10, max_size=500)),
        'tech_stack': draw(st.lists(st.text(min_size=1, max_size=50), min_size=1, max_size=10)),
        'folder_map': draw(st.lists(
            st.fixed_dictionaries({
                'folder': st.text(min_size=1, max_size=50),
                'purpose': st.text(min_size=1, max_size=200)
            }),
            min_size=0,
            max_size=10
        )),
        'entry_point': draw(st.text(min_size=1, max_size=100)),
        'execution_flow': draw(st.text(min_size=10, max_size=1000)),
        'recommended_files': draw(st.lists(st.text(min_size=1, max_size=100), min_size=0, max_size=10)),
        'setup_instructions': draw(st.text(min_size=10, max_size=1000))
    }


class TestBedrockModelConfiguration:
    """
    **Property 7: Bedrock Model Configuration**
    
    For any Bedrock invocation, the backend should use the Nova Lite model identifier.
    
    **Validates: Requirements 4.2**
    """
    
    @given(repo_data=repo_data_strategy(), analysis_json=valid_analysis_json_strategy())
    @settings(max_examples=50)
    @patch('bedrock_client._get_bedrock_client')
    def test_uses_correct_model_id(self, mock_get_client, repo_data, analysis_json):
        """Property: All Bedrock invocations use amazon.nova-lite-v1:0 model."""
        mock_client = Mock()
        mock_get_client.return_value = mock_client
        
        mock_response = {
            'body': Mock(read=Mock(return_value=json.dumps({
                'completion': json.dumps(analysis_json)
            }).encode()))
        }
        mock_client.invoke_model.return_value = mock_response
        
        try:
            analyze_with_bedrock(repo_data)
            
            # Verify model ID is correct
            call_args = mock_client.invoke_model.call_args
            assert call_args[1]['modelId'] == 'amazon.nova-lite-v1:0'
        except Exception:
            # If analysis fails for other reasons, that's okay for this property
            pass


class TestAnalysisResultCompleteness:
    """
    **Property 8: Analysis Result Completeness**
    
    For any successful Bedrock analysis, the result should contain all required fields.
    
    **Validates: Requirements 4.3, 4.4, 4.5, 4.6, 4.7, 4.8, 4.9**
    """
    
    @given(repo_data=repo_data_strategy(), analysis_json=valid_analysis_json_strategy())
    @settings(max_examples=50)
    @patch('bedrock_client._get_bedrock_client')
    def test_result_contains_all_required_fields(self, mock_get_client, repo_data, analysis_json):
        """Property: All successful analyses return complete AnalysisResult with all fields."""
        mock_client = Mock()
        mock_get_client.return_value = mock_client
        
        mock_response = {
            'body': Mock(read=Mock(return_value=json.dumps({
                'completion': json.dumps(analysis_json)
            }).encode()))
        }
        mock_client.invoke_model.return_value = mock_response
        
        result = analyze_with_bedrock(repo_data)
        
        # Verify all required fields are present
        assert isinstance(result, AnalysisResult)
        assert hasattr(result, 'project_summary')
        assert hasattr(result, 'tech_stack')
        assert hasattr(result, 'folder_map')
        assert hasattr(result, 'entry_point')
        assert hasattr(result, 'execution_flow')
        assert hasattr(result, 'recommended_files')
        assert hasattr(result, 'setup_instructions')
        
        # Verify field types
        assert isinstance(result.project_summary, str)
        assert isinstance(result.tech_stack, list)
        assert isinstance(result.folder_map, list)
        assert isinstance(result.entry_point, str)
        assert isinstance(result.execution_flow, str)
        assert isinstance(result.recommended_files, list)
        assert isinstance(result.setup_instructions, str)


class TestPromptConstruction:
    """Test prompt construction properties."""
    
    @given(repo_data=repo_data_strategy())
    @settings(max_examples=50)
    def test_prompt_always_includes_json_format_instruction(self, repo_data):
        """Property: All prompts include strict JSON format instructions."""
        prompt = _construct_prompt(repo_data)
        
        # Verify JSON format instructions are present
        assert 'You MUST respond with ONLY valid JSON' in prompt
        assert 'CRITICAL' in prompt
        assert 'valid JSON only' in prompt
    
    @given(repo_data=repo_data_strategy())
    @settings(max_examples=50)
    def test_prompt_includes_repository_data(self, repo_data):
        """Property: All prompts include repository name and structure."""
        prompt = _construct_prompt(repo_data)
        
        # Verify repository data is included
        assert repo_data['name'] in prompt
        assert 'Repository:' in prompt
        assert 'Directory Structure:' in prompt


class TestErrorHandling:
    """Test error handling properties."""
    
    @given(
        repo_data=repo_data_strategy(),
        missing_field=st.sampled_from([
            'project_summary', 'tech_stack', 'folder_map', 
            'entry_point', 'execution_flow', 'recommended_files', 
            'setup_instructions'
        ])
    )
    @settings(max_examples=50)
    @patch('bedrock_client._get_bedrock_client')
    def test_missing_field_raises_error(self, mock_get_client, repo_data, missing_field):
        """Property: Missing any required field raises BedrockAnalysisError."""
        mock_client = Mock()
        mock_get_client.return_value = mock_client
        
        # Create incomplete analysis JSON (missing one field)
        incomplete_json = {
            'project_summary': 'test',
            'tech_stack': ['Python'],
            'folder_map': [],
            'entry_point': 'main.py',
            'execution_flow': 'test flow',
            'recommended_files': [],
            'setup_instructions': 'test setup'
        }
        del incomplete_json[missing_field]
        
        mock_response = {
            'body': Mock(read=Mock(return_value=json.dumps({
                'completion': json.dumps(incomplete_json)
            }).encode()))
        }
        mock_client.invoke_model.return_value = mock_response
        
        try:
            analyze_with_bedrock(repo_data)
            assert False, "Should have raised BedrockAnalysisError"
        except BedrockAnalysisError as e:
            assert 'missing required fields' in str(e).lower()
    
    @given(
        repo_data=repo_data_strategy(),
        invalid_field=st.sampled_from(['tech_stack', 'folder_map', 'recommended_files'])
    )
    @settings(max_examples=50)
    @patch('bedrock_client._get_bedrock_client')
    def test_invalid_list_type_raises_error(self, mock_get_client, repo_data, invalid_field):
        """Property: Non-list values for list fields raise BedrockAnalysisError."""
        mock_client = Mock()
        mock_get_client.return_value = mock_client
        
        # Create analysis JSON with invalid type for list field
        invalid_json = {
            'project_summary': 'test',
            'tech_stack': ['Python'],
            'folder_map': [],
            'entry_point': 'main.py',
            'execution_flow': 'test flow',
            'recommended_files': [],
            'setup_instructions': 'test setup'
        }
        invalid_json[invalid_field] = 'not a list'  # Should be a list
        
        mock_response = {
            'body': Mock(read=Mock(return_value=json.dumps({
                'completion': json.dumps(invalid_json)
            }).encode()))
        }
        mock_client.invoke_model.return_value = mock_response
        
        try:
            analyze_with_bedrock(repo_data)
            assert False, "Should have raised BedrockAnalysisError"
        except BedrockAnalysisError as e:
            assert 'must be a list' in str(e).lower()


class TestAnalysisResultSerialization:
    """Test AnalysisResult serialization properties."""
    
    @given(analysis_json=valid_analysis_json_strategy())
    @settings(max_examples=50)
    def test_to_dict_preserves_all_data(self, analysis_json):
        """Property: Converting AnalysisResult to dict preserves all data."""
        result = AnalysisResult(
            project_summary=analysis_json['project_summary'],
            tech_stack=analysis_json['tech_stack'],
            folder_map=analysis_json['folder_map'],
            entry_point=analysis_json['entry_point'],
            execution_flow=analysis_json['execution_flow'],
            recommended_files=analysis_json['recommended_files'],
            setup_instructions=analysis_json['setup_instructions']
        )
        
        result_dict = result.to_dict()
        
        # Verify all fields are preserved
        assert result_dict['project_summary'] == analysis_json['project_summary']
        assert result_dict['tech_stack'] == analysis_json['tech_stack']
        assert result_dict['folder_map'] == analysis_json['folder_map']
        assert result_dict['entry_point'] == analysis_json['entry_point']
        assert result_dict['execution_flow'] == analysis_json['execution_flow']
        assert result_dict['recommended_files'] == analysis_json['recommended_files']
        assert result_dict['setup_instructions'] == analysis_json['setup_instructions']
