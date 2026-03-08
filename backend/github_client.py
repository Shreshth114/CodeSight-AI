"""GitHub API client for fetching repository structure and metadata."""

import os
import time
from dataclasses import dataclass
from typing import Optional
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# GitHub API base URL
GITHUB_API_BASE = "https://api.github.com"

# Retry configuration
MAX_RETRIES = 3
BACKOFF_FACTOR = 2  # Exponential backoff: 2, 4, 8 seconds


@dataclass
class RepositoryStructure:
    """Repository data fetched from GitHub."""
    name: str
    description: str
    readme_content: str
    directory_tree: dict
    primary_language: str
    languages: dict[str, int]


class GitHubAPIError(Exception):
    """Custom exception for GitHub API errors."""
    def __init__(self, message: str, status_code: Optional[int] = None, error_type: Optional[str] = None):
        self.message = message
        self.status_code = status_code
        self.error_type = error_type
        super().__init__(self.message)


def _get_session() -> requests.Session:
    """
    Create a requests session with retry logic for 5xx errors.
    
    Returns:
        requests.Session: Configured session with retry adapter
    """
    session = requests.Session()
    
    # Configure retry strategy for 5xx errors only
    retry_strategy = Retry(
        total=MAX_RETRIES,
        backoff_factor=BACKOFF_FACTOR,
        status_forcelist=[500, 502, 503, 504],
        allowed_methods=["GET"]
    )
    
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    
    return session


def _get_headers() -> dict:
    """
    Get headers for GitHub API requests.
    
    Returns:
        dict: Headers including authentication if token is available
    """
    headers = {
        'Accept': 'application/vnd.github.v3+json',
        'User-Agent': 'CodeSight-AI'
    }
    
    # Read token at runtime, not at module load time
    github_token = os.environ.get('GITHUB_TOKEN', '')
    if github_token:
        headers['Authorization'] = f'token {github_token}'
    
    return headers


def _check_rate_limit(response: requests.Response) -> None:
    """
    Check GitHub API rate limit headers and raise error if exceeded.
    
    Args:
        response: Response object from GitHub API
        
    Raises:
        GitHubAPIError: If rate limit is exceeded
    """
    remaining = response.headers.get('X-RateLimit-Remaining')
    reset_time = response.headers.get('X-RateLimit-Reset')
    
    if remaining is not None and int(remaining) == 0:
        reset_timestamp = int(reset_time) if reset_time else 0
        current_time = int(time.time())
        wait_seconds = max(0, reset_timestamp - current_time)
        
        raise GitHubAPIError(
            f"GitHub API rate limit exceeded. Resets in {wait_seconds} seconds.",
            status_code=429,
            error_type='GITHUB_RATE_LIMIT'
        )


def _make_github_request(url: str, session: requests.Session) -> dict:
    """
    Make a request to GitHub API with error handling.
    
    Args:
        url: GitHub API endpoint URL
        session: Requests session with retry configuration
        
    Returns:
        dict: JSON response from GitHub API
        
    Raises:
        GitHubAPIError: For various GitHub API errors
    """
    try:
        response = session.get(url, headers=_get_headers(), timeout=10)
        
        # Check rate limit before processing response
        _check_rate_limit(response)
        
        # Handle different status codes
        if response.status_code == 200:
            return response.json()
        elif response.status_code == 404:
            raise GitHubAPIError(
                "Repository not found. Please check the URL and try again.",
                status_code=404,
                error_type='REPO_NOT_FOUND'
            )
        elif response.status_code == 403:
            # Could be rate limit or access denied
            if 'rate limit' in response.text.lower():
                raise GitHubAPIError(
                    "GitHub API rate limit exceeded.",
                    status_code=403,
                    error_type='GITHUB_RATE_LIMIT'
                )
            else:
                raise GitHubAPIError(
                    "Access denied. The repository may be private or require authentication.",
                    status_code=403,
                    error_type='ACCESS_DENIED'
                )
        elif response.status_code == 401:
            raise GitHubAPIError(
                "Authentication failed. Please check your GitHub token.",
                status_code=401,
                error_type='ACCESS_DENIED'
            )
        else:
            raise GitHubAPIError(
                f"GitHub API error: {response.status_code} - {response.text}",
                status_code=response.status_code,
                error_type='GITHUB_API_ERROR'
            )
            
    except requests.exceptions.Timeout:
        raise GitHubAPIError(
            "GitHub API request timed out.",
            error_type='TIMEOUT'
        )
    except requests.exceptions.ConnectionError:
        raise GitHubAPIError(
            "Failed to connect to GitHub API.",
            error_type='CONNECTION_ERROR'
        )
    except requests.exceptions.RequestException as e:
        raise GitHubAPIError(
            f"GitHub API request failed: {str(e)}",
            error_type='REQUEST_ERROR'
        )


def fetch_repository_structure(owner: str, repo: str) -> RepositoryStructure:
    """
    Fetch repository structure and metadata from GitHub API.
    
    This function makes three API calls:
    1. GET /repos/{owner}/{repo} - Repository metadata
    2. GET /repos/{owner}/{repo}/git/trees/main?recursive=1 - Full directory structure
    3. GET /repos/{owner}/{repo}/readme - README content
    
    Args:
        owner: Repository owner (username or organization)
        repo: Repository name
        
    Returns:
        RepositoryStructure: Complete repository data including metadata, tree, and README
        
    Raises:
        GitHubAPIError: For various GitHub API errors (404, 403, rate limit, etc.)
    """
    session = _get_session()
    
    # 1. Fetch repository metadata
    repo_url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}"
    repo_data = _make_github_request(repo_url, session)
    
    # Extract metadata
    name = repo_data.get('name', repo)
    description = repo_data.get('description', '') or ''
    primary_language = repo_data.get('language', '') or ''
    default_branch = repo_data.get('default_branch', 'main')
    
    # 2. Fetch repository tree structure (recursive)
    tree_url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/git/trees/{default_branch}?recursive=1"
    tree_data = _make_github_request(tree_url, session)
    
    # Extract directory tree
    directory_tree = {
        'sha': tree_data.get('sha', ''),
        'tree': tree_data.get('tree', []),
        'truncated': tree_data.get('truncated', False)
    }
    
    # 3. Fetch README content
    readme_content = ''
    try:
        readme_url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/readme"
        readme_data = _make_github_request(readme_url, session)
        
        # README content is base64 encoded
        import base64
        if 'content' in readme_data:
            readme_content = base64.b64decode(readme_data['content']).decode('utf-8')
    except GitHubAPIError as e:
        # If README doesn't exist (404), continue without it
        if e.status_code == 404:
            readme_content = ''
        else:
            raise
    
    # 4. Fetch languages (optional, for additional context)
    languages = {}
    try:
        languages_url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/languages"
        languages = _make_github_request(languages_url, session)
    except GitHubAPIError:
        # If languages endpoint fails, continue without it
        languages = {}
    
    return RepositoryStructure(
        name=name,
        description=description,
        readme_content=readme_content,
        directory_tree=directory_tree,
        primary_language=primary_language,
        languages=languages
    )
