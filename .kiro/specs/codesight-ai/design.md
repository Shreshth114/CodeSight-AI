# Design Document: CodeSight AI

## Overview

CodeSight AI is a serverless web application that provides AI-powered repository analysis for GitHub projects. The system follows a three-tier architecture:

1. **Frontend Layer**: Static web interface hosted on AWS S3
2. **API Layer**: AWS API Gateway + Lambda function for request handling
3. **Data & AI Layer**: DynamoDB for caching + Amazon Bedrock for AI analysis

The workflow is straightforward: users submit a GitHub repository URL through the web interface, the backend fetches repository structure via GitHub API, checks DynamoDB cache for existing analysis, and either returns cached results or performs fresh AI analysis using Amazon Bedrock's Nova Lite model. Results are cached for 24 hours to optimize costs and performance.

## Architecture

### System Components

```mermaid
graph TB
    User[User Browser]
    S3[AWS S3 Static Website]
    APIGW[API Gateway]
    Lambda[Lambda Function Python]
    DDB[DynamoDB Cache]
    GitHub[GitHub API]
    Bedrock[Amazon Bedrock Nova Lite]
    
    User -->|1. Submit URL| S3
    S3 -->|2. POST /analyze| APIGW
    APIGW -->|3. Invoke| Lambda
    Lambda -->|4. Check cache| DDB
    Lambda -->|5. Fetch repo| GitHub
    Lambda -->|6. Analyze| Bedrock
    Lambda -->|7. Store result| DDB
    Lambda -->|8. Return| APIGW
    APIGW -->|9. Response| S3
    S3 -->|10. Display| User
```

### Component Responsibilities

**Frontend (S3 Static Website)**:
- Render user interface for URL input
- Validate URL format client-side
- Send analysis requests to API Gateway
- Display analysis results in structured format
- Handle error states and loading indicators

**API Gateway**:
- Expose REST API endpoint: `POST /analyze`
- Handle CORS configuration
- Validate request structure
- Route requests to Lambda function
- Return responses to frontend

**Lambda Function (Python)**:
- Parse and validate GitHub repository URLs
- Check DynamoDB cache for existing analysis
- Fetch repository structure from GitHub API
- Construct prompts for Bedrock AI analysis
- Invoke Bedrock Nova Lite model
- Parse and structure AI responses
- Store results in DynamoDB cache
- Handle errors and timeouts

**DynamoDB**:
- Store analysis results keyed by repository URL
- Track analysis timestamps
- Support TTL for automatic expiration after 24 hours
- Enable fast cache lookups

**GitHub API Integration**:
- Fetch repository metadata
- Retrieve directory structure
- Access README content
- Handle rate limiting

**Amazon Bedrock Integration**:
- Use Nova Lite model for analysis
- Process repository structure data
- Generate comprehensive analysis results

## Components and Interfaces

### Frontend Interface

**HTML Structure**:
```html
<form id="analyzeForm">
  <input type="text" id="repoUrl" placeholder="Enter GitHub repository URL" />
  <button type="submit">Analyze Repository</button>
</form>
<div id="results"></div>
<div id="error"></div>
<div id="loading"></div>
```

**JavaScript API Client**:
```javascript
async function analyzeRepository(repoUrl) {
  const response = await fetch(API_ENDPOINT, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ repository_url: repoUrl })
  });
  return await response.json();
}
```

### API Gateway Endpoint

**Endpoint**: `POST /analyze`

**Request Schema**:
```json
{
  "repository_url": "https://github.com/owner/repo"
}
```

**Success Response Schema**:
```json
{
  "status": "success",
  "data": {
    "repository_url": "https://github.com/owner/repo",
    "analysis": {
      "project_summary": "string",
      "tech_stack": ["string"],
      "folder_map": [
        {
          "folder": "string",
          "purpose": "string"
        }
      ],
      "entry_point": "string",
      "execution_flow": "string",
      "recommended_files": ["string"],
      "setup_instructions": "string"
    },
    "cached": true,
    "analyzed_at": "ISO8601 timestamp"
  }
}
```

**Error Response Schema**:
```json
{
  "status": "error",
  "error": {
    "code": "string",
    "message": "string"
  }
}
```

### Lambda Function Interface

**Handler Function**:
```python
def lambda_handler(event, context):
    """
    Main Lambda handler for repository analysis requests.
    
    Args:
        event: API Gateway event containing request body
        context: Lambda context object
        
    Returns:
        dict: Response object with status code and body
    """
    pass
```

**Core Functions**:
```python
def parse_github_url(url: str) -> tuple[str, str]:
    """Extract owner and repo name from GitHub URL."""
    pass

def check_cache(repo_url: str) -> dict | None:
    """Check DynamoDB for cached analysis result."""
    pass

def fetch_repository_structure(owner: str, repo: str) -> dict:
    """Fetch repository data from GitHub API."""
    pass

def analyze_with_bedrock(repo_data: dict) -> dict:
    """Send repository data to Bedrock for AI analysis."""
    pass

def store_in_cache(repo_url: str, analysis: dict) -> None:
    """Store analysis result in DynamoDB with TTL."""
    pass
```

### DynamoDB Schema

**Table Name**: `codesight-analysis-cache`

**Primary Key**: `repository_url` (String)

**Attributes**:
- `repository_url` (String, Primary Key): Full GitHub repository URL
- `analysis` (Map): Complete analysis result object
- `analyzed_at` (String): ISO8601 timestamp
- `ttl` (Number): Unix timestamp for automatic expiration (24 hours)

**Example Item**:
```json
{
  "repository_url": "https://github.com/owner/repo",
  "analysis": {
    "project_summary": "...",
    "tech_stack": ["Python", "Flask"],
    "folder_map": [...],
    "entry_point": "app.py",
    "execution_flow": "...",
    "recommended_files": ["app.py", "README.md"],
    "setup_instructions": "..."
  },
  "analyzed_at": "2024-01-15T10:30:00Z",
  "ttl": 1705406400
}
```

### GitHub API Integration

**Endpoints Used**:
- `GET /repos/{owner}/{repo}`: Repository metadata
- `GET /repos/{owner}/{repo}/git/trees/main?recursive=1`: Full repository structure (recursive tree)
- `GET /repos/{owner}/{repo}/readme`: README content

**Authentication**: 
- Use GitHub Personal Access Token (stored in Lambda environment variable)
- Handle rate limiting (5000 requests/hour for authenticated requests)

**Tree API Response**:
The recursive tree endpoint returns the complete repository structure including all files and directories, which enables comprehensive analysis of the entire codebase organization.

### Bedrock Integration

**Model**: `amazon.nova-lite-v1:0`

**Prompt Structure**:
```python
prompt = f"""Analyze the following GitHub repository structure and provide a comprehensive analysis.

Repository: {repo_name}
README: {readme_content}
Directory Structure:
{directory_tree}

You MUST respond with ONLY valid JSON in the following exact format with no additional text before or after:

{{
  "project_summary": "A brief description of what this project does",
  "tech_stack": ["technology1", "technology2", "framework1"],
  "folder_map": [
    {{"folder": "folder_name", "purpose": "description of purpose"}},
    {{"folder": "another_folder", "purpose": "description of purpose"}}
  ],
  "entry_point": "main file where execution begins (e.g., app.py, index.js)",
  "execution_flow": "Detailed explanation of how the application runs from start to finish",
  "recommended_files": ["file1.py", "file2.js", "file3.md"],
  "setup_instructions": "Step-by-step instructions to set up and run this project"
}}

CRITICAL: Your response must be valid JSON only. Do not include any explanatory text, markdown formatting, or code blocks. Start with {{ and end with }}.
"""
```

**Invocation Parameters**:
```python
{
    "modelId": "amazon.nova-lite-v1:0",
    "contentType": "application/json",
    "accept": "application/json",
    "body": {
        "prompt": prompt,
        "max_tokens": 2000,
        "temperature": 0.3
    }
}
```

## Data Models

### Repository URL Model

```python
@dataclass
class RepositoryURL:
    """Represents a parsed GitHub repository URL."""
    owner: str
    repo: str
    full_url: str
    
    @staticmethod
    def parse(url: str) -> 'RepositoryURL':
        """Parse GitHub URL into components."""
        pass
    
    def is_valid(self) -> bool:
        """Validate URL format."""
        pass
```

### Repository Structure Model

```python
@dataclass
class RepositoryStructure:
    """Repository data fetched from GitHub."""
    name: str
    description: str
    readme_content: str
    directory_tree: dict
    primary_language: str
    languages: dict[str, int]
```

### Analysis Result Model

```python
@dataclass
class AnalysisResult:
    """Complete analysis result from Bedrock."""
    project_summary: str
    tech_stack: list[str]
    folder_map: list[dict[str, str]]
    entry_point: str
    execution_flow: str
    recommended_files: list[str]
    setup_instructions: str
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        pass
```

### Cache Entry Model

```python
@dataclass
class CacheEntry:
    """DynamoDB cache entry."""
    repository_url: str
    analysis: AnalysisResult
    analyzed_at: datetime
    ttl: int
    
    def is_expired(self) -> bool:
        """Check if cache entry is older than 24 hours."""
        pass
    
    def to_dynamodb_item(self) -> dict:
        """Convert to DynamoDB item format."""
        pass
    
    @staticmethod
    def from_dynamodb_item(item: dict) -> 'CacheEntry':
        """Parse DynamoDB item into CacheEntry."""
        pass
```

### Error Model

```python
@dataclass
class APIError:
    """Standardized error response."""
    code: str
    message: str
    
    def to_response(self, status_code: int) -> dict:
        """Convert to API Gateway response format."""
        pass
```

**Error Codes**:
- `INVALID_URL`: URL format is invalid
- `REPO_NOT_FOUND`: Repository does not exist
- `ACCESS_DENIED`: Repository is private or inaccessible
- `GITHUB_RATE_LIMIT`: GitHub API rate limit exceeded
- `ANALYSIS_FAILED`: Bedrock analysis failed
- `CACHE_ERROR`: DynamoDB operation failed
- `TIMEOUT`: Request exceeded time limit


## Correctness Properties

A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.

### Property 1: GitHub URL Parsing

*For any* valid GitHub repository URL in formats `https://github.com/owner/repo` or `github.com/owner/repo`, parsing should correctly extract the owner and repository name, and reject invalid URLs or non-GitHub URLs with appropriate error messages.

**Validates: Requirements 1.2, 1.3, 1.4, 2.1**

### Property 2: Frontend Request Transmission

*For any* valid GitHub repository URL submitted through the frontend, the request should reach the backend via API Gateway with the correct payload structure containing the repository URL.

**Validates: Requirements 1.1**

### Property 3: Repository Data Completeness

*For any* successful repository fetch from GitHub API, the returned data should contain file structure, directory tree, and README content.

**Validates: Requirements 2.5**

### Property 4: Cache Lookup Before Analysis

*For any* repository analysis request, the backend should check the cache before invoking Bedrock, and only proceed with AI analysis if no valid cached result exists.

**Validates: Requirements 3.1, 3.3**

### Property 5: Cache Hit Behavior

*For any* repository URL with a cached result less than 24 hours old, the backend should return the cached result without calling Bedrock.

**Validates: Requirements 3.2**

### Property 6: Cache Storage After Analysis

*For any* successful new analysis, the backend should store the complete result in cache with repository URL as key, analysis data, and timestamp.

**Validates: Requirements 3.4, 3.5, 10.1, 10.2, 10.3**

### Property 7: Bedrock Model Configuration

*For any* Bedrock invocation, the backend should use the Nova Lite model identifier (`amazon.nova-lite-v1:0`).

**Validates: Requirements 4.2**

### Property 8: Analysis Result Completeness

*For any* successful Bedrock analysis, the result should contain all required fields: project_summary, tech_stack, folder_map, entry_point, execution_flow, recommended_files, and setup_instructions.

**Validates: Requirements 4.3, 4.4, 4.5, 4.6, 4.7, 4.8, 4.9**

### Property 9: Frontend Result Display Completeness

*For any* analysis result received by the frontend, the rendered display should include all components: project summary, tech stack, folder map, entry point, execution flow, recommended files, and setup instructions.

**Validates: Requirements 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7, 5.8**

### Property 10: Structured Error Responses

*For any* error condition in the backend, the response should follow the structured error format with status "error", error code, and error message.

**Validates: Requirements 6.1, 6.2**

### Property 11: Request Parameter Validation

*For any* API request missing the required `repository_url` parameter, the backend should reject the request with a validation error.

**Validates: Requirements 8.5**

### Property 12: Concurrent Request Isolation

*For any* set of concurrent repository analysis requests, each request should be processed independently without interference, producing correct results for each repository.

**Validates: Requirements 9.1**

## Error Handling

### Error Categories

**Client Errors (4xx)**:
- `INVALID_URL` (400): Malformed or non-GitHub URL
- `REPO_NOT_FOUND` (404): Repository does not exist on GitHub
- `ACCESS_DENIED` (403): Repository is private or requires authentication
- `VALIDATION_ERROR` (400): Missing required parameters

**Server Errors (5xx)**:
- `GITHUB_RATE_LIMIT` (429): GitHub API rate limit exceeded
- `ANALYSIS_FAILED` (500): Bedrock analysis failed
- `CACHE_ERROR` (500): DynamoDB operation failed
- `TIMEOUT` (504): Request exceeded time limit
- `INTERNAL_ERROR` (500): Unexpected server error

### Error Handling Strategy

**Frontend Error Handling**:
1. Display user-friendly error messages
2. Provide actionable guidance (e.g., "Check the URL format")
3. Log errors to browser console for debugging
4. Clear loading states on error
5. Allow retry for transient errors

**Backend Error Handling**:
1. Catch all exceptions and convert to structured error responses
2. Log errors with context (repository URL, timestamp, stack trace)
3. Return appropriate HTTP status codes
4. Include error codes for programmatic handling
5. Sanitize error messages to avoid exposing sensitive information

**Retry Logic**:
- GitHub API: Retry on 5xx errors with exponential backoff (max 3 attempts)
- Bedrock: Retry on throttling errors with exponential backoff (max 2 attempts)
- DynamoDB: Retry on provisioned throughput exceeded (max 3 attempts)

**Timeout Configuration**:
- GitHub API calls: 10 seconds
- Bedrock invocation: 25 seconds
- Lambda total execution: 30 seconds
- Frontend request timeout: 35 seconds

### Error Response Examples

**Invalid URL**:
```json
{
  "status": "error",
  "error": {
    "code": "INVALID_URL",
    "message": "The provided URL is not a valid GitHub repository URL. Expected format: https://github.com/owner/repo"
  }
}
```

**Repository Not Found**:
```json
{
  "status": "error",
  "error": {
    "code": "REPO_NOT_FOUND",
    "message": "The repository could not be found. Please check the URL and try again."
  }
}
```

**Rate Limit Exceeded**:
```json
{
  "status": "error",
  "error": {
    "code": "GITHUB_RATE_LIMIT",
    "message": "GitHub API rate limit exceeded. Please try again in a few minutes."
  }
}
```

## Testing Strategy

### Dual Testing Approach

The testing strategy employs both unit tests and property-based tests to ensure comprehensive coverage:

- **Unit tests**: Verify specific examples, edge cases, and error conditions
- **Property tests**: Verify universal properties across all inputs

Together, these approaches provide comprehensive coverage where unit tests catch concrete bugs and property tests verify general correctness.

### Property-Based Testing

**Library**: Use `hypothesis` for Python (backend Lambda function)

**Configuration**:
- Minimum 100 iterations per property test
- Each test tagged with format: **Feature: codesight-ai, Property {number}: {property_text}**
- Each correctness property implemented by a single property-based test

**Test Generators**:
- GitHub URLs (valid and invalid formats)
- Repository structures with varying complexity
- Analysis results with all required fields
- Cache entries with different timestamps
- Error conditions and edge cases

### Unit Testing

**Focus Areas**:
- URL parsing edge cases (trailing slashes, query parameters, fragments)
- Cache expiration boundary conditions (exactly 24 hours, just before/after)
- Specific error scenarios (404, 403, rate limits)
- Integration between components
- Mock responses from GitHub API and Bedrock

**Test Coverage Goals**:
- Backend Lambda function: >85% code coverage
- Frontend JavaScript: >75% code coverage
- Critical paths: 100% coverage

### Integration Testing

**Scenarios**:
1. End-to-end flow: URL submission → GitHub fetch → Bedrock analysis → cache storage → response
2. Cache hit scenario: Submit same URL twice, verify second request uses cache
3. Error propagation: GitHub API error → structured error response → frontend display
4. Concurrent requests: Multiple simultaneous requests for different repositories

### Testing Tools

**Backend**:
- `pytest`: Test framework
- `hypothesis`: Property-based testing
- `moto`: AWS service mocking (DynamoDB, Bedrock)
- `responses`: HTTP mocking for GitHub API
- `pytest-cov`: Coverage reporting

**Frontend**:
- `Jest`: Test framework
- `@testing-library/dom`: DOM testing utilities
- `MSW` (Mock Service Worker): API mocking
- `fast-check`: Property-based testing for JavaScript

### Test Organization

```
tests/
├── unit/
│   ├── test_url_parsing.py
│   ├── test_cache_operations.py
│   ├── test_github_client.py
│   ├── test_bedrock_client.py
│   └── test_error_handling.py
├── property/
│   ├── test_url_properties.py
│   ├── test_cache_properties.py
│   ├── test_analysis_properties.py
│   └── test_error_properties.py
└── integration/
    ├── test_end_to_end.py
    └── test_concurrent_requests.py
```

### Continuous Testing

- Run unit tests on every commit
- Run property tests on every pull request
- Run integration tests before deployment
- Monitor test execution time (target: <2 minutes for unit tests)
