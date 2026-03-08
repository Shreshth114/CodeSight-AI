"""Basic tests for URL parser to verify implementation."""

import pytest
from url_parser import RepositoryURL


def test_parse_https_url():
    """Test parsing standard HTTPS GitHub URL."""
    url = "https://github.com/owner/repo"
    result = RepositoryURL.parse(url)
    assert result.owner == "owner"
    assert result.repo == "repo"
    assert result.full_url == "https://github.com/owner/repo"


def test_parse_url_without_protocol():
    """Test parsing GitHub URL without protocol."""
    url = "github.com/owner/repo"
    result = RepositoryURL.parse(url)
    assert result.owner == "owner"
    assert result.repo == "repo"
    assert result.full_url == "https://github.com/owner/repo"


def test_parse_url_with_trailing_slash():
    """Test parsing URL with trailing slash."""
    url = "https://github.com/owner/repo/"
    result = RepositoryURL.parse(url)
    assert result.owner == "owner"
    assert result.repo == "repo"
    assert result.full_url == "https://github.com/owner/repo"


def test_parse_url_with_query_parameters():
    """Test parsing URL with query parameters."""
    url = "https://github.com/owner/repo?tab=readme"
    result = RepositoryURL.parse(url)
    assert result.owner == "owner"
    assert result.repo == "repo"
    assert result.full_url == "https://github.com/owner/repo"


def test_parse_url_with_fragment():
    """Test parsing URL with fragment."""
    url = "https://github.com/owner/repo#readme"
    result = RepositoryURL.parse(url)
    assert result.owner == "owner"
    assert result.repo == "repo"
    assert result.full_url == "https://github.com/owner/repo"


def test_parse_url_with_git_suffix():
    """Test parsing URL with .git suffix."""
    url = "https://github.com/owner/repo.git"
    result = RepositoryURL.parse(url)
    assert result.owner == "owner"
    assert result.repo == "repo"
    assert result.full_url == "https://github.com/owner/repo"


def test_parse_invalid_non_github_url():
    """Test that non-GitHub URLs are rejected."""
    url = "https://gitlab.com/owner/repo"
    with pytest.raises(ValueError, match="must be a GitHub repository URL"):
        RepositoryURL.parse(url)


def test_parse_invalid_missing_repo():
    """Test that URLs without repo name are rejected."""
    url = "https://github.com/owner"
    with pytest.raises(ValueError, match="must contain owner and repository name"):
        RepositoryURL.parse(url)


def test_parse_empty_string():
    """Test that empty strings are rejected."""
    with pytest.raises(ValueError, match="must be a non-empty string"):
        RepositoryURL.parse("")


def test_is_valid_returns_true_for_valid_url():
    """Test is_valid returns True for valid RepositoryURL."""
    repo_url = RepositoryURL(
        owner="owner",
        repo="repo",
        full_url="https://github.com/owner/repo"
    )
    assert repo_url.is_valid() is True


def test_is_valid_returns_false_for_invalid_owner():
    """Test is_valid returns False for invalid owner."""
    repo_url = RepositoryURL(
        owner="invalid@owner",
        repo="repo",
        full_url="https://github.com/invalid@owner/repo"
    )
    assert repo_url.is_valid() is False


def test_is_valid_returns_false_for_empty_fields():
    """Test is_valid returns False for empty fields."""
    repo_url = RepositoryURL(
        owner="",
        repo="repo",
        full_url="https://github.com//repo"
    )
    assert repo_url.is_valid() is False
