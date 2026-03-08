"""Property-based tests for URL parser.

Feature: codesight-ai, Property 1: GitHub URL Parsing

Validates: Requirements 1.2, 1.3, 1.4, 2.1
"""

import pytest
from hypothesis import given, strategies as st, assume
from url_parser import RepositoryURL


# Strategy for valid GitHub owner names
# GitHub usernames: alphanumeric and hyphens, cannot start/end with hyphen
valid_owner_strategy = st.from_regex(
    r'^[a-zA-Z0-9]([a-zA-Z0-9-]{0,37}[a-zA-Z0-9])?$',
    fullmatch=True
)

# Strategy for valid GitHub repository names
# Repo names: alphanumeric, dots, underscores, hyphens
valid_repo_strategy = st.from_regex(
    r'^[a-zA-Z0-9._-]{1,100}$',
    fullmatch=True
)

# Strategy for valid GitHub URLs in different formats
@st.composite
def valid_github_url(draw):
    """Generate valid GitHub URLs in various formats."""
    owner = draw(valid_owner_strategy)
    repo = draw(valid_repo_strategy)
    
    # Choose URL format
    format_choice = draw(st.integers(min_value=0, max_value=5))
    
    if format_choice == 0:
        # Standard HTTPS format
        url = f"https://github.com/{owner}/{repo}"
    elif format_choice == 1:
        # Without protocol
        url = f"github.com/{owner}/{repo}"
    elif format_choice == 2:
        # With trailing slash
        url = f"https://github.com/{owner}/{repo}/"
    elif format_choice == 3:
        # With .git suffix
        url = f"https://github.com/{owner}/{repo}.git"
    elif format_choice == 4:
        # With query parameters
        query = draw(st.text(alphabet=st.characters(whitelist_categories=('L', 'N')), min_size=1, max_size=20))
        url = f"https://github.com/{owner}/{repo}?tab={query}"
    else:
        # With fragment
        fragment = draw(st.text(alphabet=st.characters(whitelist_categories=('L', 'N')), min_size=1, max_size=20))
        url = f"https://github.com/{owner}/{repo}#{fragment}"
    
    return url, owner, repo


# Strategy for invalid GitHub URLs
@st.composite
def invalid_github_url(draw):
    """Generate invalid GitHub URLs."""
    choice = draw(st.integers(min_value=0, max_value=3))
    
    if choice == 0:
        # Non-GitHub domain
        domain = draw(st.sampled_from(['gitlab.com', 'bitbucket.org', 'example.com', 'google.com']))
        owner = draw(valid_owner_strategy)
        repo = draw(valid_repo_strategy)
        url = f"https://{domain}/{owner}/{repo}"
    elif choice == 1:
        # Missing repository name
        owner = draw(valid_owner_strategy)
        url = f"https://github.com/{owner}"
    elif choice == 2:
        # Empty string or whitespace
        url = draw(st.sampled_from(['', '   ', '\t', '\n']))
    else:
        # Invalid characters in owner/repo
        invalid_owner = draw(st.text(alphabet='@#$%^&*()', min_size=1, max_size=10))
        repo = draw(valid_repo_strategy)
        url = f"https://github.com/{invalid_owner}/{repo}"
    
    return url


@given(valid_github_url())
def test_property_valid_github_url_parsing(url_data):
    """
    Property 1: GitHub URL Parsing - Valid URLs
    
    For any valid GitHub repository URL in formats:
    - https://github.com/owner/repo
    - github.com/owner/repo
    - With trailing slashes, query parameters, fragments, or .git suffix
    
    Parsing should correctly extract the owner and repository name.
    
    Validates: Requirements 1.2, 1.3, 1.4, 2.1
    """
    url, expected_owner, expected_repo = url_data
    
    # Remove .git suffix from expected repo if present in URL
    if url.endswith('.git') or '.git?' in url or '.git#' in url:
        # Expected repo should not have .git
        pass
    
    result = RepositoryURL.parse(url)
    
    # Verify correct extraction
    assert result.owner == expected_owner, f"Owner mismatch for URL: {url}"
    assert result.repo == expected_repo, f"Repo mismatch for URL: {url}"
    assert result.full_url == f"https://github.com/{expected_owner}/{expected_repo}"
    
    # Verify the parsed URL is valid
    assert result.is_valid(), f"Parsed URL should be valid: {url}"


@given(invalid_github_url())
def test_property_invalid_github_url_rejection(url):
    """
    Property 1: GitHub URL Parsing - Invalid URLs
    
    For any invalid GitHub URL (non-GitHub domains, missing repo, malformed),
    parsing should reject the URL with an appropriate ValueError.
    
    Validates: Requirements 1.2, 1.3, 1.4, 2.1
    """
    with pytest.raises(ValueError):
        RepositoryURL.parse(url)


@given(st.text(min_size=1, max_size=100))
def test_property_non_github_url_rejection(random_text):
    """
    Property 1: GitHub URL Parsing - Non-GitHub URLs
    
    For any random text that is not a valid GitHub URL,
    parsing should reject it with a ValueError.
    
    Validates: Requirements 1.2, 1.3, 1.4, 2.1
    """
    # Assume the text doesn't accidentally form a valid GitHub URL
    assume('github.com' not in random_text.lower())
    
    with pytest.raises(ValueError):
        RepositoryURL.parse(random_text)


@given(valid_owner_strategy, valid_repo_strategy)
def test_property_url_normalization(owner, repo):
    """
    Property 1: GitHub URL Parsing - URL Normalization
    
    For any valid owner and repo combination, different URL formats
    should normalize to the same canonical form.
    
    Validates: Requirements 1.2, 1.3, 1.4, 2.1
    """
    # Test various formats
    formats = [
        f"https://github.com/{owner}/{repo}",
        f"github.com/{owner}/{repo}",
        f"https://github.com/{owner}/{repo}/",
        f"https://github.com/{owner}/{repo}.git",
        f"https://github.com/{owner}/{repo}?tab=readme",
        f"https://github.com/{owner}/{repo}#readme",
    ]
    
    results = [RepositoryURL.parse(url) for url in formats]
    
    # All should produce the same owner, repo, and full_url
    for result in results:
        assert result.owner == owner
        assert result.repo == repo
        assert result.full_url == f"https://github.com/{owner}/{repo}"
