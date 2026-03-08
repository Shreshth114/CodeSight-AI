"""Basic unit tests for GitHub client functionality."""

import pytest
import responses
from github_client import (
    fetch_repository_structure,
    GitHubAPIError,
    RepositoryStructure,
    _get_headers,
    _check_rate_limit
)
import base64


def test_get_headers_without_token(monkeypatch):
    """Test headers generation without GitHub token."""
    monkeypatch.delenv('GITHUB_TOKEN', raising=False)
    headers = _get_headers()
    
    assert 'Accept' in headers
    assert 'User-Agent' in headers
    assert 'Authorization' not in headers


def test_get_headers_with_token(monkeypatch):
    """Test headers generation with GitHub token."""
    monkeypatch.setenv('GITHUB_TOKEN', 'test_token_123')
    headers = _get_headers()
    
    assert 'Accept' in headers
    assert 'User-Agent' in headers
    assert 'Authorization' in headers
    assert headers['Authorization'] == 'token test_token_123'


@responses.activate
def test_fetch_repository_structure_success():
    """Test successful repository structure fetch."""
    owner = "testowner"
    repo = "testrepo"
    
    # Mock repository metadata response
    responses.add(
        responses.GET,
        f"https://api.github.com/repos/{owner}/{repo}",
        json={
            "name": repo,
            "description": "Test repository",
            "language": "Python",
            "default_branch": "main"
        },
        status=200
    )
    
    # Mock tree response
    responses.add(
        responses.GET,
        f"https://api.github.com/repos/{owner}/{repo}/git/trees/main?recursive=1",
        json={
            "sha": "abc123",
            "tree": [
                {"path": "README.md", "type": "blob"},
                {"path": "src/main.py", "type": "blob"}
            ],
            "truncated": False
        },
        status=200
    )
    
    # Mock README response
    readme_content = "# Test Repository\nThis is a test."
    encoded_readme = base64.b64encode(readme_content.encode('utf-8')).decode('utf-8')
    responses.add(
        responses.GET,
        f"https://api.github.com/repos/{owner}/{repo}/readme",
        json={
            "content": encoded_readme,
            "encoding": "base64"
        },
        status=200
    )
    
    # Mock languages response
    responses.add(
        responses.GET,
        f"https://api.github.com/repos/{owner}/{repo}/languages",
        json={
            "Python": 50000,
            "JavaScript": 10000
        },
        status=200
    )
    
    # Fetch repository structure
    result = fetch_repository_structure(owner, repo)
    
    # Verify result
    assert isinstance(result, RepositoryStructure)
    assert result.name == repo
    assert result.description == "Test repository"
    assert result.primary_language == "Python"
    assert result.readme_content == readme_content
    assert len(result.directory_tree['tree']) == 2
    assert result.languages == {"Python": 50000, "JavaScript": 10000}


@responses.activate
def test_fetch_repository_not_found():
    """Test handling of 404 repository not found error."""
    owner = "testowner"
    repo = "nonexistent"
    
    responses.add(
        responses.GET,
        f"https://api.github.com/repos/{owner}/{repo}",
        json={"message": "Not Found"},
        status=404
    )
    
    with pytest.raises(GitHubAPIError) as exc_info:
        fetch_repository_structure(owner, repo)
    
    assert exc_info.value.status_code == 404
    assert exc_info.value.error_type == 'REPO_NOT_FOUND'


@responses.activate
def test_fetch_repository_access_denied():
    """Test handling of 403 access denied error."""
    owner = "testowner"
    repo = "privaterepo"
    
    responses.add(
        responses.GET,
        f"https://api.github.com/repos/{owner}/{repo}",
        json={"message": "Forbidden"},
        status=403
    )
    
    with pytest.raises(GitHubAPIError) as exc_info:
        fetch_repository_structure(owner, repo)
    
    assert exc_info.value.status_code == 403
    assert exc_info.value.error_type == 'ACCESS_DENIED'


@responses.activate
def test_fetch_repository_rate_limit():
    """Test handling of rate limit exceeded."""
    owner = "testowner"
    repo = "testrepo"
    
    responses.add(
        responses.GET,
        f"https://api.github.com/repos/{owner}/{repo}",
        json={"message": "API rate limit exceeded"},
        status=403,
        headers={
            'X-RateLimit-Remaining': '0',
            'X-RateLimit-Reset': '1234567890'
        }
    )
    
    with pytest.raises(GitHubAPIError) as exc_info:
        fetch_repository_structure(owner, repo)
    
    assert exc_info.value.error_type == 'GITHUB_RATE_LIMIT'


@responses.activate
def test_fetch_repository_without_readme():
    """Test fetching repository when README doesn't exist."""
    owner = "testowner"
    repo = "testrepo"
    
    # Mock repository metadata response
    responses.add(
        responses.GET,
        f"https://api.github.com/repos/{owner}/{repo}",
        json={
            "name": repo,
            "description": "Test repository",
            "language": "Python",
            "default_branch": "main"
        },
        status=200
    )
    
    # Mock tree response
    responses.add(
        responses.GET,
        f"https://api.github.com/repos/{owner}/{repo}/git/trees/main?recursive=1",
        json={
            "sha": "abc123",
            "tree": [{"path": "src/main.py", "type": "blob"}],
            "truncated": False
        },
        status=200
    )
    
    # Mock README not found
    responses.add(
        responses.GET,
        f"https://api.github.com/repos/{owner}/{repo}/readme",
        json={"message": "Not Found"},
        status=404
    )
    
    # Mock languages response
    responses.add(
        responses.GET,
        f"https://api.github.com/repos/{owner}/{repo}/languages",
        json={"Python": 50000},
        status=200
    )
    
    # Fetch repository structure
    result = fetch_repository_structure(owner, repo)
    
    # Verify result - should have empty README
    assert isinstance(result, RepositoryStructure)
    assert result.readme_content == ''
    assert result.name == repo


@responses.activate
def test_fetch_repository_with_different_default_branch():
    """Test fetching repository with non-main default branch."""
    owner = "testowner"
    repo = "testrepo"
    
    # Mock repository metadata with master branch
    responses.add(
        responses.GET,
        f"https://api.github.com/repos/{owner}/{repo}",
        json={
            "name": repo,
            "description": "Test repository",
            "language": "Python",
            "default_branch": "master"
        },
        status=200
    )
    
    # Mock tree response for master branch
    responses.add(
        responses.GET,
        f"https://api.github.com/repos/{owner}/{repo}/git/trees/master?recursive=1",
        json={
            "sha": "abc123",
            "tree": [{"path": "README.md", "type": "blob"}],
            "truncated": False
        },
        status=200
    )
    
    # Mock README response
    readme_content = "# Test"
    encoded_readme = base64.b64encode(readme_content.encode('utf-8')).decode('utf-8')
    responses.add(
        responses.GET,
        f"https://api.github.com/repos/{owner}/{repo}/readme",
        json={"content": encoded_readme},
        status=200
    )
    
    # Mock languages response
    responses.add(
        responses.GET,
        f"https://api.github.com/repos/{owner}/{repo}/languages",
        json={"Python": 50000},
        status=200
    )
    
    # Fetch repository structure
    result = fetch_repository_structure(owner, repo)
    
    # Verify it used the correct branch
    assert isinstance(result, RepositoryStructure)
    assert result.name == repo
