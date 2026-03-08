# CodeSight AI

AI-powered GitHub repository analysis tool that generates comprehensive onboarding guides for GitHub repositories.

## Overview

CodeSight AI helps developers quickly understand unfamiliar codebases by analyzing repository structure and generating:
- Project summaries
- Technology stack detection
- Folder structure explanations
- Entry points and execution flow
- Recommended files to read first
- Setup instructions

## Quick Start

### Prerequisites

- AWS CLI configured with credentials
- Python 3.11+
- GitHub Personal Access Token

### Deploy to AWS

```bash
# Set environment variables
export AWS_REGION=us-east-1
export GITHUB_TOKEN=your_github_token_here

# Make script executable
chmod +x deploy.sh

# Deploy
./deploy.sh
```

The script will deploy all infrastructure and provide you with the frontend URL.

**For detailed deployment instructions, see [DEPLOYMENT.md](DEPLOYMENT.md)**

**For quick reference commands, see [DEPLOYMENT-QUICK-REFERENCE.md](DEPLOYMENT-QUICK-REFERENCE.md)**

## Project Structure

```
.
├── backend/                    # Lambda function code
│   ├── lambda_function.py     # Main Lambda handler
│   ├── url_parser.py          # GitHub URL parsing
│   ├── cache.py               # DynamoDB cache operations
│   ├── github_client.py       # GitHub API client
│   ├── bedrock_client.py      # Amazon Bedrock client
│   ├── errors.py              # Error handling
│   └── requirements.txt       # Python dependencies
├── frontend/                   # Static web interface
│   ├── index.html             # Main HTML page
│   ├── app.js                 # Frontend JavaScript
│   └── config.js              # API configuration
├── infrastructure/             # Infrastructure as Code
│   └── cloudformation.yaml    # CloudFormation template
├── deploy.sh                   # Automated deployment script
├── update-deployment.sh        # Update existing deployment
├── DEPLOYMENT.md               # Detailed deployment guide
└── DEPLOYMENT-QUICK-REFERENCE.md  # Quick reference commands
```

## Architecture

- **Frontend**: S3-hosted static website
- **API**: API Gateway + Lambda function (Python)
- **Cache**: DynamoDB with 24-hour TTL
- **AI**: Amazon Bedrock (Nova Lite model)
- **Data Source**: GitHub API

## Development

### Backend Development

```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Run tests
pytest

# Run specific test file
pytest test_lambda_handler_unit.py

# Run with coverage
pytest --cov=. --cov-report=html
```

### Frontend Development

```bash
cd frontend

# Edit files locally
# Test by opening index.html in browser (requires deployed backend)
```

### Update Deployment

After making code changes:

```bash
# Update both backend and frontend
./update-deployment.sh --all

# Update only backend
./update-deployment.sh --backend

# Update only frontend
./update-deployment.sh --frontend
```

## Testing

### Backend Tests

```bash
cd backend
pytest
```

Test coverage includes:
- Unit tests for all modules
- Property-based tests for core logic
- Integration tests for API flow

### Manual Testing

1. Deploy the application
2. Open the frontend URL
3. Enter a GitHub repository URL (e.g., `https://github.com/octocat/Hello-World`)
4. Click "Analyze Repository"
5. Verify the analysis results display correctly

## Monitoring

### View Lambda Logs

```bash
# Real-time logs
aws logs tail /aws/lambda/codesight-analysis-function --follow

# Last hour
aws logs tail /aws/lambda/codesight-analysis-function --since 1h
```

### Check Metrics

```bash
# Get deployment URLs
aws cloudformation describe-stacks \
    --stack-name codesight-ai-stack \
    --query 'Stacks[0].Outputs'
```

## Cleanup

To remove all deployed resources:

```bash
# Empty S3 bucket
aws s3 rm s3://codesight-ai-frontend-YOUR_ACCOUNT_ID/ --recursive

# Delete CloudFormation stack
aws cloudformation delete-stack --stack-name codesight-ai-stack
```

## Documentation

- **[DEPLOYMENT.md](DEPLOYMENT.md)** - Comprehensive deployment guide
- **[DEPLOYMENT-QUICK-REFERENCE.md](DEPLOYMENT-QUICK-REFERENCE.md)** - Quick reference commands
- **[Requirements](.kiro/specs/codesight-ai/requirements.md)** - Detailed requirements
- **[Design](.kiro/specs/codesight-ai/design.md)** - System design and architecture
- **[Tasks](.kiro/specs/codesight-ai/tasks.md)** - Implementation plan

## Cost Estimation

Approximate monthly costs for moderate usage (100 analyses/day):
- Lambda: ~$5-10
- API Gateway: ~$3-5
- DynamoDB: ~$1-2
- S3: ~$0.50
- Bedrock: ~$10-20
- **Total**: ~$20-40/month

Costs scale with usage. The cache significantly reduces Bedrock costs for repeated analyses.

## License

See LICENSE file for details.
