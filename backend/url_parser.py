"""GitHub repository URL parsing and validation."""

from dataclasses import dataclass
import re
from urllib.parse import urlparse


@dataclass
class RepositoryURL:
    """Represents a parsed GitHub repository URL."""
    owner: str
    repo: str
    full_url: str
    
    @staticmethod
    def parse(url: str) -> 'RepositoryURL':
        """
        Parse GitHub URL into components.
        
        Supports formats:
        - https://github.com/owner/repo
        - github.com/owner/repo
        
        Handles edge cases:
        - Trailing slashes
        - Query parameters
        - Fragments
        
        Args:
            url: GitHub repository URL string
            
        Returns:
            RepositoryURL: Parsed repository URL object
            
        Raises:
            ValueError: If URL is invalid or not a GitHub URL
        """
        if not url or not isinstance(url, str):
            raise ValueError("URL must be a non-empty string")
        
        # Strip whitespace
        url = url.strip()
        
        # Add https:// if missing
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        # Parse URL
        parsed = urlparse(url)
        
        # Validate it's a GitHub URL
        if parsed.netloc.lower() not in ('github.com', 'www.github.com'):
            raise ValueError("URL must be a GitHub repository URL")
        
        # Extract path and remove query parameters and fragments
        path = parsed.path.strip('/')
        
        # Split path into components
        path_parts = [p for p in path.split('/') if p]
        
        # Must have exactly owner/repo format
        if len(path_parts) < 2:
            raise ValueError("URL must contain owner and repository name (e.g., github.com/owner/repo)")
        
        # Extract owner and repo (first two parts)
        owner = path_parts[0]
        repo = path_parts[1]
        
        # Remove .git suffix if present
        if repo.endswith('.git'):
            repo = repo[:-4]
        
        # Validate owner and repo names (GitHub username/repo rules)
        if not re.match(r'^[a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?$', owner):
            raise ValueError(f"Invalid GitHub owner name: {owner}")
        
        if not re.match(r'^[a-zA-Z0-9._-]+$', repo):
            raise ValueError(f"Invalid GitHub repository name: {repo}")
        
        # Construct clean full URL
        full_url = f"https://github.com/{owner}/{repo}"
        
        return RepositoryURL(owner=owner, repo=repo, full_url=full_url)
    
    def is_valid(self) -> bool:
        """
        Validate URL format.
        
        Returns:
            bool: True if the RepositoryURL object is valid
        """
        # Check that all fields are non-empty strings
        if not self.owner or not self.repo or not self.full_url:
            return False
        
        # Validate owner format
        if not re.match(r'^[a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?$', self.owner):
            return False
        
        # Validate repo format
        if not re.match(r'^[a-zA-Z0-9._-]+$', self.repo):
            return False
        
        # Validate full_url format
        expected_url = f"https://github.com/{self.owner}/{self.repo}"
        if self.full_url != expected_url:
            return False
        
        return True
