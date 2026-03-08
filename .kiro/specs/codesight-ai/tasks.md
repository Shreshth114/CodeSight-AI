# Implementation Plan: CodeSight AI

## Overview

This implementation plan breaks down the CodeSight AI feature into discrete coding tasks. The approach follows an incremental development strategy: set up infrastructure, implement core backend functionality with caching, integrate AI analysis, build the frontend, and wire everything together. Each task builds on previous work to ensure continuous integration.

## Tasks

- [x] 1. Set up project structure and AWS infrastructure configuration
  - Create directory structure for Lambda function (`backend/`) and frontend (`frontend/`)
  - Create `requirements.txt` for Python dependencies (boto3, requests, pytest, hypothesis, moto, responses)
  - Create `package.json` for frontend dependencies (if using build tools)
  - Define infrastructure as code (CloudFormation or Terraform) for DynamoDB table, Lambda function, API Gateway, and S3 bucket
  - Configure DynamoDB table schema with `repository_url` as primary key and TTL attribute
  - _Requirements: 7.1, 7.3, 8.1, 10.1, 10.5_

- [x] 2. Implement URL parsing and validation
  - [x] 2.1 Create `url_parser.py` with `RepositoryURL` class
    - Implement `parse()` method to extract owner and repo from GitHub URLs
    - Support formats: `https://github.com/owner/repo` and `github.com/owner/repo`
    - Implement `is_valid()` method to validate URL format
    - Handle edge cases: trailing slashes, query parameters, fragments
    - _Requirements: 1.4, 2.1_
  
  - [x] 2.2 Write property test for URL parsing
    - **Property 1: GitHub URL Parsing**
    - **Validates: Requirements 1.2, 1.3, 1.4, 2.1**
    - Generate random valid GitHub URLs and verify correct parsing
    - Generate invalid URLs and verify rejection with appropriate errors
    - Generate non-GitHub URLs and verify rejection
  
  - [ ]* 2.3 Write unit tests for URL parsing edge cases
    - Test URLs with trailing slashes
    - Test URLs with query parameters
    - Test URLs with fragments
    - Test malformed URLs
    - _Requirements: 1.2, 1.3, 1.4_

- [x] 3. Implement DynamoDB cache operations
  - [x] 3.1 Create `cache.py` with cache management functions
    - Implement `check_cache(repo_url)` to query DynamoDB
    - Implement `store_in_cache(repo_url, analysis, timestamp)` to write to DynamoDB
    - Implement `CacheEntry` model with `is_expired()` method (24-hour check)
    - Implement `to_dynamodb_item()` and `from_dynamodb_item()` conversion methods
    - Calculate TTL as current timestamp + 24 hours
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 10.1, 10.2, 10.3_
  
  - [ ]* 3.2 Write property test for cache operations
    - **Property 6: Cache Storage After Analysis**
    - **Validates: Requirements 3.4, 3.5, 10.1, 10.2, 10.3**
    - Generate random analysis results and verify complete storage
    - Verify repository URL is used as key
    - Verify timestamp is stored
  
  - [ ]* 3.3 Write unit tests for cache expiration
    - Test cache entry exactly at 24 hours
    - Test cache entry just before 24 hours (should be valid)
    - Test cache entry just after 24 hours (should be expired)
    - _Requirements: 3.2, 3.3_

- [x] 4. Implement GitHub API client
  - [x] 4.1 Create `github_client.py` with repository fetching functions
    - Implement `fetch_repository_structure(owner, repo)` function
    - Call `GET /repos/{owner}/{repo}` for metadata
    - Call `GET /repos/{owner}/{repo}/git/trees/main?recursive=1` for full structure
    - Call `GET /repos/{owner}/{repo}/readme` for README content
    - Use GitHub token from environment variable for authentication
    - Implement retry logic with exponential backoff for 5xx errors (max 3 attempts)
    - Handle rate limiting (check X-RateLimit headers)
    - Return `RepositoryStructure` model
    - _Requirements: 2.2, 2.5_
  
  - [ ]* 4.2 Write property test for repository data completeness
    - **Property 3: Repository Data Completeness**
    - **Validates: Requirements 2.5**
    - Mock GitHub API responses
    - Verify returned data contains file structure, directory tree, and README
  
  - [ ]* 4.3 Write unit tests for GitHub error handling
    - Test 404 response (repository not found)
    - Test 403 response (access denied)
    - Test 429 response (rate limit exceeded)
    - Test network timeout
    - _Requirements: 2.3, 2.4, 6.3_

- [x] 5. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 6. Implement Amazon Bedrock client
  - [x] 6.1 Create `bedrock_client.py` with AI analysis functions
    - Implement `analyze_with_bedrock(repo_data)` function
    - Construct prompt with repository name, README, and directory tree
    - Use strict JSON output format in prompt (as specified in design)
    - Invoke Bedrock with model ID `amazon.nova-lite-v1:0`
    - Set parameters: max_tokens=2000, temperature=0.3
    - Parse JSON response into `AnalysisResult` model
    - Implement retry logic for throttling errors (max 2 attempts)
    - Handle JSON parsing errors gracefully
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 4.8, 4.9_
  
  - [ ]* 6.2 Write property test for Bedrock model configuration
    - **Property 7: Bedrock Model Configuration**
    - **Validates: Requirements 4.2**
    - Verify all Bedrock invocations use Nova Lite model ID
  
  - [ ]* 6.3 Write property test for analysis result completeness
    - **Property 8: Analysis Result Completeness**
    - **Validates: Requirements 4.3, 4.4, 4.5, 4.6, 4.7, 4.8, 4.9**
    - Mock Bedrock responses
    - Verify all required fields are present in analysis results
  
  - [ ]* 6.4 Write unit tests for Bedrock error handling
    - Test Bedrock service failure
    - Test Bedrock timeout
    - Test invalid JSON response
    - _Requirements: 4.10_

- [x] 7. Implement error handling and response formatting
  - [x] 7.1 Create `errors.py` with error models and response formatting
    - Implement `APIError` class with error codes and messages
    - Implement `to_response()` method for API Gateway response format
    - Define all error codes: INVALID_URL, REPO_NOT_FOUND, ACCESS_DENIED, GITHUB_RATE_LIMIT, ANALYSIS_FAILED, CACHE_ERROR, TIMEOUT, VALIDATION_ERROR, INTERNAL_ERROR
    - Create helper functions for common error responses
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5_
  
  - [ ]* 7.2 Write property test for structured error responses
    - **Property 10: Structured Error Responses**
    - **Validates: Requirements 6.1, 6.2**
    - Generate various error conditions
    - Verify all errors follow structured format with status, code, and message

- [x] 8. Implement main Lambda handler
  - [x] 8.1 Create `lambda_function.py` with main handler
    - Implement `lambda_handler(event, context)` function
    - Parse request body to extract `repository_url`
    - Validate required parameters (return VALIDATION_ERROR if missing)
    - Call `parse_github_url()` to extract owner and repo
    - Call `check_cache()` to look for cached results
    - If cache hit and not expired, return cached result
    - If cache miss or expired, call `fetch_repository_structure()`
    - Call `analyze_with_bedrock()` with repository data
    - Call `store_in_cache()` with analysis result
    - Format success response with analysis data
    - Wrap all operations in try-except for error handling
    - Set timeout configurations (GitHub: 10s, Bedrock: 25s, total: 30s)
    - _Requirements: 2.1, 3.1, 3.2, 3.3, 3.4, 4.1, 6.1, 8.2, 8.5_
  
  - [ ]* 8.2 Write property test for cache lookup before analysis
    - **Property 4: Cache Lookup Before Analysis**
    - **Validates: Requirements 3.1, 3.3**
    - Verify cache is checked before Bedrock invocation
  
  - [ ]* 8.3 Write property test for cache hit behavior
    - **Property 5: Cache Hit Behavior**
    - **Validates: Requirements 3.2**
    - Create cached entries with recent timestamps
    - Verify Bedrock is not called when cache is valid
  
  - [ ]* 8.4 Write property test for request parameter validation
    - **Property 11: Request Parameter Validation**
    - **Validates: Requirements 8.5**
    - Generate requests with missing repository_url
    - Verify validation error is returned

- [x] 9. Checkpoint - Ensure backend tests pass
  - Ensure all backend tests pass, ask the user if questions arise.

- [x] 10. Implement frontend HTML structure
  - [x] 10.1 Create `index.html` with UI components
    - Create form with input field for repository URL
    - Add submit button for analysis
    - Create results container div for displaying analysis
    - Create error container div for error messages
    - Create loading indicator div
    - Add basic styling for clean layout
    - _Requirements: 5.8, 7.3_

- [x] 11. Implement frontend JavaScript functionality
  - [x] 11.1 Create `app.js` with API client and UI logic
    - Implement `analyzeRepository(repoUrl)` function to call API Gateway
    - Implement client-side URL validation (check format before submission)
    - Implement form submission handler
    - Implement `displayResults(analysisData)` function to render all analysis components
    - Display project summary, tech stack, folder map, entry point, execution flow, recommended files, and setup instructions
    - Implement `displayError(errorMessage)` function
    - Implement loading state management (show/hide spinner)
    - Set request timeout to 35 seconds
    - Handle network errors and timeouts
    - Store API Gateway endpoint URL in configuration
    - _Requirements: 1.1, 1.2, 1.3, 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7, 6.2, 6.4, 6.5, 7.4_
  
  - [ ]* 11.2 Write property test for frontend request transmission
    - **Property 2: Frontend Request Transmission**
    - **Validates: Requirements 1.1**
    - Generate valid GitHub URLs
    - Verify requests reach backend with correct payload
  
  - [ ]* 11.3 Write property test for frontend result display completeness
    - **Property 9: Frontend Result Display Completeness**
    - **Validates: Requirements 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7, 5.8**
    - Generate analysis results
    - Verify rendered HTML contains all required components
  
  - [ ]* 11.4 Write unit tests for frontend error handling
    - Test display of various error messages
    - Test loading state transitions
    - Test timeout handling
    - _Requirements: 6.2, 6.4, 6.5_

- [x] 12. Configure API Gateway CORS and deployment
  - [x] 12.1 Update infrastructure configuration for API Gateway
    - Configure CORS headers to allow frontend origin
    - Set up POST /analyze endpoint
    - Configure request/response mappings
    - Set up Lambda integration
    - Deploy API Gateway stage
    - _Requirements: 8.1, 8.3, 8.4_

- [x] 13. Deploy and wire all components together
  - [x] 13.1 Deploy infrastructure and application
    - Deploy DynamoDB table
    - Package Lambda function with dependencies
    - Deploy Lambda function with environment variables (GitHub token, DynamoDB table name)
    - Deploy API Gateway
    - Upload frontend files to S3 bucket
    - Configure S3 bucket for static website hosting
    - Update frontend configuration with API Gateway endpoint URL
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 8.1, 8.2_

- [ ]* 14. Write integration tests
  - [ ]* 14.1 Write end-to-end integration test
    - Test complete flow: URL submission → GitHub fetch → Bedrock analysis → cache storage → response
    - Test cache hit scenario: submit same URL twice, verify second uses cache
    - Test error propagation: GitHub error → structured response → frontend display
    - _Requirements: All_
  
  - [ ]* 14.2 Write property test for concurrent request isolation
    - **Property 12: Concurrent Request Isolation**
    - **Validates: Requirements 9.1**
    - Generate multiple concurrent requests for different repositories
    - Verify each request produces correct independent results

- [x] 15. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation at key milestones
- Property tests validate universal correctness properties across generated inputs
- Unit tests validate specific examples, edge cases, and error conditions
- The implementation uses Python for backend (Lambda) and vanilla JavaScript for frontend
- AWS services: Lambda, API Gateway, DynamoDB, S3, Bedrock
