# Requirements Document: CodeSight AI

## Introduction

CodeSight AI is an AI-powered tool that helps developers quickly understand GitHub repositories by generating guided architecture maps. The system accepts a GitHub repository URL, analyzes the repository structure using Amazon Bedrock's Nova Lite model, and produces a comprehensive onboarding guide including project summaries, tech stack detection, folder purposes, entry points, execution flows, and setup instructions.

## Glossary

- **System**: The CodeSight AI application (frontend + backend + AI processing)
- **User**: A developer who wants to understand a GitHub repository
- **Repository**: A GitHub repository containing source code
- **Analysis_Result**: The structured output containing project summary, tech stack, folder map, entry points, execution flow, and setup instructions
- **GitHub_API**: GitHub's REST API for accessing repository data
- **Bedrock_Service**: Amazon Bedrock AI service using the Nova Lite model
- **Cache**: DynamoDB storage for previously analyzed repositories
- **Frontend**: The S3-hosted static web interface
- **Backend**: The AWS Lambda function handling API requests
- **API_Gateway**: AWS API Gateway exposing the backend Lambda function

## Requirements

### Requirement 1: Repository URL Input

**User Story:** As a developer, I want to submit a GitHub repository URL, so that I can receive an analysis of that repository.

#### Acceptance Criteria

1. WHEN a user submits a valid GitHub repository URL, THE Frontend SHALL send the URL to the Backend via API_Gateway
2. WHEN a user submits an invalid URL format, THE Frontend SHALL display an error message and prevent submission
3. WHEN a user submits a non-GitHub URL, THE Frontend SHALL display an error message indicating only GitHub repositories are supported
4. THE Frontend SHALL accept repository URLs in formats: `https://github.com/owner/repo` and `github.com/owner/repo`

### Requirement 2: Repository Data Fetching

**User Story:** As a developer, I want the system to fetch repository structure automatically, so that I don't have to manually provide repository details.

#### Acceptance Criteria

1. WHEN the Backend receives a repository URL, THE Backend SHALL extract the owner and repository name from the URL
2. WHEN the Backend has extracted repository identifiers, THE Backend SHALL fetch the repository structure using GitHub_API
3. IF the repository does not exist, THEN THE Backend SHALL return an error indicating the repository was not found
4. IF the repository is private and inaccessible, THEN THE Backend SHALL return an error indicating access is denied
5. WHEN fetching repository data, THE Backend SHALL retrieve file structure, directory tree, and README content

### Requirement 3: Cache Management

**User Story:** As a system operator, I want to cache analysis results, so that repeated requests for the same repository don't incur unnecessary AI processing costs.

#### Acceptance Criteria

1. WHEN the Backend receives a repository URL, THE Backend SHALL check the Cache for existing analysis results
2. WHEN a cached result exists and is less than 24 hours old, THE Backend SHALL return the cached Analysis_Result without calling Bedrock_Service
3. WHEN a cached result does not exist or is older than 24 hours, THE Backend SHALL proceed with fresh analysis
4. WHEN the Backend completes a new analysis, THE Backend SHALL store the Analysis_Result in the Cache with a timestamp
5. THE Cache SHALL store repository URL, analysis timestamp, and complete Analysis_Result

### Requirement 4: AI-Powered Repository Analysis

**User Story:** As a developer, I want the system to analyze the repository using AI, so that I receive intelligent insights about the codebase structure.

#### Acceptance Criteria

1. WHEN the Backend has repository structure data, THE Backend SHALL send the data to Bedrock_Service for analysis
2. WHEN calling Bedrock_Service, THE Backend SHALL use the Nova Lite model
3. WHEN Bedrock_Service processes the request, THE System SHALL generate a project summary describing the repository's purpose
4. WHEN Bedrock_Service processes the request, THE System SHALL detect and list the technology stack used
5. WHEN Bedrock_Service processes the request, THE System SHALL identify important folders and explain their purposes
6. WHEN Bedrock_Service processes the request, THE System SHALL identify the application entry point
7. WHEN Bedrock_Service processes the request, THE System SHALL describe the execution flow of the application
8. WHEN Bedrock_Service processes the request, THE System SHALL recommend the first files a developer should read
9. WHEN Bedrock_Service processes the request, THE System SHALL extract or generate setup instructions
10. IF Bedrock_Service fails or times out, THEN THE Backend SHALL return an error indicating analysis failed

### Requirement 5: Analysis Result Presentation

**User Story:** As a developer, I want to view the analysis results in a clear format, so that I can quickly understand the repository structure.

#### Acceptance Criteria

1. WHEN the Backend returns an Analysis_Result, THE Frontend SHALL display the project summary prominently
2. WHEN displaying results, THE Frontend SHALL show the detected tech stack as a list
3. WHEN displaying results, THE Frontend SHALL present the folder map with descriptions
4. WHEN displaying results, THE Frontend SHALL highlight the application entry point
5. WHEN displaying results, THE Frontend SHALL show the execution flow as a structured explanation
6. WHEN displaying results, THE Frontend SHALL list recommended files to read first
7. WHEN displaying results, THE Frontend SHALL display setup instructions clearly
8. WHEN displaying results, THE Frontend SHALL maintain a clean, readable layout

### Requirement 6: Error Handling

**User Story:** As a developer, I want clear error messages when something goes wrong, so that I understand what happened and can take corrective action.

#### Acceptance Criteria

1. WHEN any error occurs in the Backend, THE Backend SHALL return a structured error response with an error message
2. WHEN the Frontend receives an error response, THE Frontend SHALL display the error message to the user
3. WHEN GitHub_API rate limits are exceeded, THE Backend SHALL return an error indicating rate limit exceeded
4. WHEN network errors occur, THE Frontend SHALL display a message indicating connection issues
5. WHEN the Backend times out, THE Frontend SHALL display a timeout error message

### Requirement 7: Frontend Hosting

**User Story:** As a system operator, I want the frontend hosted on AWS S3, so that it's cost-effective and scalable.

#### Acceptance Criteria

1. THE Frontend SHALL be deployed as a static website on AWS S3
2. THE Frontend SHALL be accessible via a public URL
3. THE Frontend SHALL serve HTML, CSS, and JavaScript files
4. THE Frontend SHALL make API calls to API_Gateway endpoints

### Requirement 8: Backend API

**User Story:** As a system architect, I want the backend exposed via API Gateway, so that the frontend can communicate with the Lambda function securely.

#### Acceptance Criteria

1. THE API_Gateway SHALL expose a POST endpoint for repository analysis requests
2. WHEN API_Gateway receives a request, THE API_Gateway SHALL invoke the Backend Lambda function
3. THE API_Gateway SHALL handle CORS configuration to allow frontend requests
4. WHEN the Backend completes processing, THE API_Gateway SHALL return the response to the Frontend
5. THE API_Gateway SHALL enforce request validation for required parameters

### Requirement 9: Performance and Scalability

**User Story:** As a system operator, I want the system to handle multiple concurrent requests efficiently, so that users experience minimal wait times.

#### Acceptance Criteria

1. WHEN multiple users submit requests simultaneously, THE System SHALL process each request independently
2. WHEN processing a cached repository, THE Backend SHALL respond within 2 seconds
3. WHEN processing a new repository analysis, THE Backend SHALL respond within 30 seconds
4. THE Backend SHALL handle at least 10 concurrent requests without degradation
5. THE Cache SHALL support concurrent read and write operations

### Requirement 10: Data Storage Schema

**User Story:** As a system architect, I want a well-defined data storage schema, so that cached data is consistent and queryable.

#### Acceptance Criteria

1. THE Cache SHALL use the repository URL as the primary key
2. THE Cache SHALL store analysis results as a JSON document
3. THE Cache SHALL store a timestamp indicating when the analysis was performed
4. THE Cache SHALL support querying by repository URL
5. THE Cache SHALL automatically handle item expiration after 24 hours
