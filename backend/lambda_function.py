"""
AWS Lambda handler for CodeSight AI repository analysis.

This module implements the main Lambda handler that orchestrates the entire
repository analysis workflow: URL parsing, cache checking, GitHub fetching,
Bedrock analysis, and cache storage.
"""

import json
import os
from typing import Dict, Any

from url_parser import RepositoryURL
from cache import check_cache, store_in_cache
from github_client import fetch_repository_structure, GitHubAPIError
from bedrock_client import analyze_with_bedrock, BedrockAnalysisError
from errors import (
    APIError,
    invalid_url_error,
    repo_not_found_error,
    access_denied_error,
    github_rate_limit_error,
    analysis_failed_error,
    cache_error,
    timeout_error,
    validation_error,
    internal_error,
    REPO_NOT_FOUND,
    ACCESS_DENIED,
    GITHUB_RATE_LIMIT,
    ANALYSIS_FAILED,
    CACHE_ERROR,
    TIMEOUT,
    VALIDATION_ERROR
)


def create_success_response(repo_url: str, analysis: dict, cached: bool, analyzed_at: str) -> Dict[str, Any]:
    """
    Create a successful API Gateway response.
    
    Args:
        repo_url: Repository URL
        analysis: Analysis result dictionary
        cached: Whether the result was from cache
        analyzed_at: ISO8601 timestamp of analysis
        
    Returns:
        dict: API Gateway response with success data
    """
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Headers': 'Content-Type',
            'Access-Control-Allow-Methods': 'POST, OPTIONS'
        },
        'body': json.dumps({
            'status': 'success',
            'data': {
                'repository_url': repo_url,
                'analysis': analysis,
                'cached': cached,
                'analyzed_at': analyzed_at
            }
        })
    }


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main Lambda handler for repository analysis requests.
    
    Workflow:
    1. Parse and validate request body
    2. Extract repository_url parameter
    3. Parse GitHub URL to extract owner and repo
    4. Check cache for existing analysis
    5. If cache hit and not expired, return cached result
    6. If cache miss or expired, fetch repository from GitHub
    7. Analyze repository with Bedrock
    8. Store result in cache
    9. Return success response
    
    Args:
        event: API Gateway event containing request body
        context: Lambda context object
        
    Returns:
        dict: API Gateway response with status code, headers, and body
    """
    try:
        # Parse request body
        body = event.get('body', '')
        if isinstance(body, str):
            try:
                body = json.loads(body)
            except json.JSONDecodeError:
                error = validation_error(reason="Invalid JSON in request body")
                response = error.to_response(400)
                response['body'] = json.dumps(response['body'])
                return response
        
        # Validate required parameter: repository_url
        repository_url = body.get('repository_url')
        if not repository_url:
            error = validation_error(field='repository_url', reason='Missing required parameter')
            response = error.to_response(400)
            response['body'] = json.dumps(response['body'])
            return response
        
        # Parse GitHub URL
        try:
            parsed_url = RepositoryURL.parse(repository_url)
            owner = parsed_url.owner
            repo = parsed_url.repo
            clean_url = parsed_url.full_url
        except ValueError as e:
            error = invalid_url_error(repository_url)
            response = error.to_response(400)
            response['body'] = json.dumps(response['body'])
            return response
        
        # Check cache for existing analysis
        try:
            cached_analysis = check_cache(clean_url)
            if cached_analysis:
                # Cache hit - return cached result
                from datetime import datetime, timezone
                analyzed_at = datetime.now(timezone.utc).isoformat()
                return create_success_response(
                    repo_url=clean_url,
                    analysis=cached_analysis,
                    cached=True,
                    analyzed_at=analyzed_at
                )
        except Exception as e:
            # Log cache error but continue with fresh analysis
            print(f"Cache check failed: {str(e)}")
            # Don't return error - proceed with analysis
        
        # Cache miss or expired - fetch repository structure
        try:
            repo_structure = fetch_repository_structure(owner, repo)
        except GitHubAPIError as e:
            # Map GitHub errors to appropriate API errors
            if e.error_type == REPO_NOT_FOUND:
                error = repo_not_found_error(f"{owner}/{repo}")
            elif e.error_type == ACCESS_DENIED:
                error = access_denied_error(f"{owner}/{repo}")
            elif e.error_type == GITHUB_RATE_LIMIT:
                error = github_rate_limit_error()
            elif e.error_type == TIMEOUT:
                error = timeout_error("GitHub API")
            else:
                error = internal_error("Failed to fetch repository data")
            
            response = error.to_response(e.status_code if e.status_code else 500)
            response['body'] = json.dumps(response['body'])
            return response
        
        # Prepare repository data for Bedrock
        repo_data = {
            'name': repo_structure.name,
            'description': repo_structure.description,
            'readme_content': repo_structure.readme_content,
            'directory_tree': repo_structure.directory_tree,
            'primary_language': repo_structure.primary_language,
            'languages': repo_structure.languages
        }
        
        # Analyze with Bedrock
        try:
            analysis_result = analyze_with_bedrock(repo_data)
            analysis_dict = analysis_result.to_dict()
        except BedrockAnalysisError as e:
            error = analysis_failed_error(e.message)
            response = error.to_response(500)
            response['body'] = json.dumps(response['body'])
            return response
        
        # Store in cache
        from datetime import datetime, timezone
        analyzed_at = datetime.now(timezone.utc).isoformat()
        
        try:
            store_in_cache(clean_url, analysis_dict, analyzed_at)
        except Exception as e:
            # Log cache storage error but still return successful analysis
            print(f"Cache storage failed: {str(e)}")
            # Don't return error - analysis was successful
        
        # Return success response
        return create_success_response(
            repo_url=clean_url,
            analysis=analysis_dict,
            cached=False,
            analyzed_at=analyzed_at
        )
    
    except Exception as e:
        # Catch-all for unexpected errors
        print(f"Unexpected error: {str(e)}")
        error = internal_error("An unexpected error occurred")
        response = error.to_response(500)
        response['body'] = json.dumps(response['body'])
        return response
