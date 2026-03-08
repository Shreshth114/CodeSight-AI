"""DynamoDB cache management for repository analysis results."""

import os
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Optional
import boto3
from botocore.exceptions import ClientError


# DynamoDB table name from environment variable
TABLE_NAME = os.environ.get('DYNAMODB_TABLE_NAME', 'codesight-analysis-cache')

# Cache TTL duration in seconds (24 hours)
CACHE_TTL_SECONDS = 24 * 60 * 60


@dataclass
class CacheEntry:
    """DynamoDB cache entry for repository analysis."""
    repository_url: str
    analysis: dict
    analyzed_at: str  # ISO8601 timestamp
    ttl: int  # Unix timestamp for DynamoDB TTL
    
    def is_expired(self) -> bool:
        """
        Check if cache entry is older than 24 hours.
        
        Returns:
            bool: True if the entry is expired (older than 24 hours)
        """
        try:
            analyzed_time = datetime.fromisoformat(self.analyzed_at.replace('Z', '+00:00'))
            current_time = datetime.now(timezone.utc)
            age_seconds = (current_time - analyzed_time).total_seconds()
            return age_seconds >= CACHE_TTL_SECONDS
        except (ValueError, AttributeError):
            # If we can't parse the timestamp, consider it expired
            return True
    
    def to_dynamodb_item(self) -> dict:
        """
        Convert CacheEntry to DynamoDB item format.
        
        Returns:
            dict: DynamoDB item with all attributes
        """
        return {
            'repository_url': self.repository_url,
            'analysis': self.analysis,
            'analyzed_at': self.analyzed_at,
            'ttl': self.ttl
        }
    
    @staticmethod
    def from_dynamodb_item(item: dict) -> 'CacheEntry':
        """
        Parse DynamoDB item into CacheEntry.
        
        Args:
            item: DynamoDB item dictionary
            
        Returns:
            CacheEntry: Parsed cache entry object
            
        Raises:
            ValueError: If required fields are missing
        """
        required_fields = ['repository_url', 'analysis', 'analyzed_at', 'ttl']
        missing_fields = [field for field in required_fields if field not in item]
        
        if missing_fields:
            raise ValueError(f"Missing required fields: {', '.join(missing_fields)}")
        
        return CacheEntry(
            repository_url=item['repository_url'],
            analysis=item['analysis'],
            analyzed_at=item['analyzed_at'],
            ttl=int(item['ttl'])
        )


def _get_dynamodb_client():
    """Get DynamoDB client (helper for testing)."""
    region = os.environ.get('AWS_DEFAULT_REGION', 'us-east-1')
    return boto3.client('dynamodb', region_name=region)


def _get_dynamodb_resource():
    """Get DynamoDB resource (helper for testing)."""
    region = os.environ.get('AWS_DEFAULT_REGION', 'us-east-1')
    return boto3.resource('dynamodb', region_name=region)


def check_cache(repo_url: str) -> Optional[dict]:
    """
    Check DynamoDB for cached analysis result.
    
    Args:
        repo_url: GitHub repository URL to look up
        
    Returns:
        dict: Cached analysis result if found and not expired, None otherwise
        
    Raises:
        Exception: If DynamoDB operation fails
    """
    try:
        dynamodb = _get_dynamodb_resource()
        table = dynamodb.Table(TABLE_NAME)
        
        # Query DynamoDB by repository URL (primary key)
        response = table.get_item(
            Key={'repository_url': repo_url}
        )
        
        # Check if item exists
        if 'Item' not in response:
            return None
        
        # Parse the cache entry
        cache_entry = CacheEntry.from_dynamodb_item(response['Item'])
        
        # Check if expired
        if cache_entry.is_expired():
            return None
        
        # Return the cached analysis
        return cache_entry.analysis
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        error_msg = e.response['Error']['Message']
        raise Exception(f"DynamoDB error ({error_code}): {error_msg}")
    except Exception as e:
        raise Exception(f"Cache lookup failed: {str(e)}")


def store_in_cache(repo_url: str, analysis: dict, timestamp: Optional[str] = None) -> None:
    """
    Store analysis result in DynamoDB cache with TTL.
    
    Args:
        repo_url: GitHub repository URL (primary key)
        analysis: Complete analysis result dictionary
        timestamp: ISO8601 timestamp (defaults to current time if not provided)
        
    Raises:
        Exception: If DynamoDB operation fails
    """
    try:
        # Use provided timestamp or generate current timestamp
        if timestamp is None:
            analyzed_at = datetime.now(timezone.utc).isoformat()
        else:
            analyzed_at = timestamp
        
        # Calculate TTL as current timestamp + 24 hours
        current_unix_time = int(datetime.now(timezone.utc).timestamp())
        ttl = current_unix_time + CACHE_TTL_SECONDS
        
        # Create cache entry
        cache_entry = CacheEntry(
            repository_url=repo_url,
            analysis=analysis,
            analyzed_at=analyzed_at,
            ttl=ttl
        )
        
        # Store in DynamoDB
        dynamodb = _get_dynamodb_resource()
        table = dynamodb.Table(TABLE_NAME)
        
        table.put_item(Item=cache_entry.to_dynamodb_item())
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        error_msg = e.response['Error']['Message']
        raise Exception(f"DynamoDB error ({error_code}): {error_msg}")
    except Exception as e:
        raise Exception(f"Cache storage failed: {str(e)}")
