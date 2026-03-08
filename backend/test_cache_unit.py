"""Unit tests for cache module."""

import pytest
from datetime import datetime, timezone, timedelta
from moto import mock_aws
import boto3
from cache import CacheEntry, check_cache, store_in_cache, TABLE_NAME, CACHE_TTL_SECONDS


@pytest.fixture
def dynamodb_table():
    """Create a mock DynamoDB table for testing."""
    with mock_aws():
        # Create DynamoDB resource
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        
        # Create table
        table = dynamodb.create_table(
            TableName=TABLE_NAME,
            KeySchema=[
                {'AttributeName': 'repository_url', 'KeyType': 'HASH'}
            ],
            AttributeDefinitions=[
                {'AttributeName': 'repository_url', 'AttributeType': 'S'}
            ],
            BillingMode='PAY_PER_REQUEST'
        )
        
        yield table


class TestCacheEntry:
    """Test CacheEntry model."""
    
    def test_is_expired_fresh_entry(self):
        """Test that a fresh cache entry is not expired."""
        current_time = datetime.now(timezone.utc)
        analyzed_at = current_time.isoformat()
        ttl = int(current_time.timestamp()) + CACHE_TTL_SECONDS
        
        entry = CacheEntry(
            repository_url="https://github.com/owner/repo",
            analysis={"project_summary": "Test"},
            analyzed_at=analyzed_at,
            ttl=ttl
        )
        
        assert not entry.is_expired()
    
    def test_is_expired_old_entry(self):
        """Test that an old cache entry is expired."""
        # Create entry from 25 hours ago
        old_time = datetime.now(timezone.utc) - timedelta(hours=25)
        analyzed_at = old_time.isoformat()
        ttl = int(old_time.timestamp()) + CACHE_TTL_SECONDS
        
        entry = CacheEntry(
            repository_url="https://github.com/owner/repo",
            analysis={"project_summary": "Test"},
            analyzed_at=analyzed_at,
            ttl=ttl
        )
        
        assert entry.is_expired()
    
    def test_is_expired_exactly_24_hours(self):
        """Test cache entry exactly at 24 hours boundary."""
        # Create entry from exactly 24 hours ago
        exact_time = datetime.now(timezone.utc) - timedelta(seconds=CACHE_TTL_SECONDS)
        analyzed_at = exact_time.isoformat()
        ttl = int(exact_time.timestamp()) + CACHE_TTL_SECONDS
        
        entry = CacheEntry(
            repository_url="https://github.com/owner/repo",
            analysis={"project_summary": "Test"},
            analyzed_at=analyzed_at,
            ttl=ttl
        )
        
        # At exactly 24 hours, should be expired (>= check)
        assert entry.is_expired()
    
    def test_is_expired_just_before_24_hours(self):
        """Test cache entry just before 24 hours (should be valid)."""
        # Create entry from 23 hours 59 minutes ago
        almost_expired_time = datetime.now(timezone.utc) - timedelta(hours=23, minutes=59)
        analyzed_at = almost_expired_time.isoformat()
        ttl = int(almost_expired_time.timestamp()) + CACHE_TTL_SECONDS
        
        entry = CacheEntry(
            repository_url="https://github.com/owner/repo",
            analysis={"project_summary": "Test"},
            analyzed_at=analyzed_at,
            ttl=ttl
        )
        
        assert not entry.is_expired()
    
    def test_is_expired_just_after_24_hours(self):
        """Test cache entry just after 24 hours (should be expired)."""
        # Create entry from 24 hours 1 minute ago
        just_expired_time = datetime.now(timezone.utc) - timedelta(hours=24, minutes=1)
        analyzed_at = just_expired_time.isoformat()
        ttl = int(just_expired_time.timestamp()) + CACHE_TTL_SECONDS
        
        entry = CacheEntry(
            repository_url="https://github.com/owner/repo",
            analysis={"project_summary": "Test"},
            analyzed_at=analyzed_at,
            ttl=ttl
        )
        
        assert entry.is_expired()
    
    def test_is_expired_invalid_timestamp(self):
        """Test that invalid timestamp is considered expired."""
        entry = CacheEntry(
            repository_url="https://github.com/owner/repo",
            analysis={"project_summary": "Test"},
            analyzed_at="invalid-timestamp",
            ttl=12345
        )
        
        assert entry.is_expired()
    
    def test_to_dynamodb_item(self):
        """Test conversion to DynamoDB item format."""
        analyzed_at = "2024-01-15T10:30:00+00:00"
        ttl = 1705406400
        analysis = {
            "project_summary": "Test project",
            "tech_stack": ["Python"]
        }
        
        entry = CacheEntry(
            repository_url="https://github.com/owner/repo",
            analysis=analysis,
            analyzed_at=analyzed_at,
            ttl=ttl
        )
        
        item = entry.to_dynamodb_item()
        
        assert item['repository_url'] == "https://github.com/owner/repo"
        assert item['analysis'] == analysis
        assert item['analyzed_at'] == analyzed_at
        assert item['ttl'] == ttl
    
    def test_from_dynamodb_item(self):
        """Test parsing from DynamoDB item."""
        item = {
            'repository_url': "https://github.com/owner/repo",
            'analysis': {"project_summary": "Test"},
            'analyzed_at': "2024-01-15T10:30:00+00:00",
            'ttl': 1705406400
        }
        
        entry = CacheEntry.from_dynamodb_item(item)
        
        assert entry.repository_url == "https://github.com/owner/repo"
        assert entry.analysis == {"project_summary": "Test"}
        assert entry.analyzed_at == "2024-01-15T10:30:00+00:00"
        assert entry.ttl == 1705406400
    
    def test_from_dynamodb_item_missing_fields(self):
        """Test that missing fields raise ValueError."""
        item = {
            'repository_url': "https://github.com/owner/repo",
            'analysis': {"project_summary": "Test"}
            # Missing analyzed_at and ttl
        }
        
        with pytest.raises(ValueError, match="Missing required fields"):
            CacheEntry.from_dynamodb_item(item)


class TestCacheOperations:
    """Test cache operations with DynamoDB."""
    
    def test_check_cache_miss(self, dynamodb_table):
        """Test cache miss returns None."""
        result = check_cache("https://github.com/owner/repo")
        assert result is None
    
    def test_check_cache_hit(self, dynamodb_table):
        """Test cache hit returns analysis."""
        repo_url = "https://github.com/owner/repo"
        analysis = {"project_summary": "Test project"}
        
        # Store in cache
        store_in_cache(repo_url, analysis)
        
        # Check cache
        result = check_cache(repo_url)
        
        assert result is not None
        assert result == analysis
    
    def test_check_cache_expired_entry(self, dynamodb_table):
        """Test that expired cache entry returns None."""
        repo_url = "https://github.com/owner/repo"
        analysis = {"project_summary": "Test project"}
        
        # Store with old timestamp (25 hours ago)
        old_time = datetime.now(timezone.utc) - timedelta(hours=25)
        old_timestamp = old_time.isoformat()
        
        store_in_cache(repo_url, analysis, timestamp=old_timestamp)
        
        # Check cache - should return None because expired
        result = check_cache(repo_url)
        
        assert result is None
    
    def test_store_in_cache_with_timestamp(self, dynamodb_table):
        """Test storing with explicit timestamp."""
        repo_url = "https://github.com/owner/repo"
        analysis = {"project_summary": "Test project"}
        timestamp = "2024-01-15T10:30:00+00:00"
        
        store_in_cache(repo_url, analysis, timestamp=timestamp)
        
        # Verify stored (will be expired but we can check it was stored)
        table = dynamodb_table
        response = table.get_item(Key={'repository_url': repo_url})
        
        assert 'Item' in response
        assert response['Item']['analyzed_at'] == timestamp
    
    def test_store_in_cache_without_timestamp(self, dynamodb_table):
        """Test storing without timestamp uses current time."""
        repo_url = "https://github.com/owner/repo"
        analysis = {"project_summary": "Test project"}
        
        before_store = datetime.now(timezone.utc)
        store_in_cache(repo_url, analysis)
        after_store = datetime.now(timezone.utc)
        
        # Verify stored
        table = dynamodb_table
        response = table.get_item(Key={'repository_url': repo_url})
        
        assert 'Item' in response
        stored_time = datetime.fromisoformat(response['Item']['analyzed_at'].replace('Z', '+00:00'))
        
        # Stored time should be between before and after
        assert before_store <= stored_time <= after_store
    
    def test_store_in_cache_calculates_ttl(self, dynamodb_table):
        """Test that TTL is calculated correctly."""
        repo_url = "https://github.com/owner/repo"
        analysis = {"project_summary": "Test project"}
        
        before_store = int(datetime.now(timezone.utc).timestamp())
        store_in_cache(repo_url, analysis)
        after_store = int(datetime.now(timezone.utc).timestamp())
        
        # Verify TTL
        table = dynamodb_table
        response = table.get_item(Key={'repository_url': repo_url})
        
        assert 'Item' in response
        ttl = response['Item']['ttl']
        
        # TTL should be current time + 24 hours
        expected_min_ttl = before_store + CACHE_TTL_SECONDS
        expected_max_ttl = after_store + CACHE_TTL_SECONDS
        
        assert expected_min_ttl <= ttl <= expected_max_ttl
