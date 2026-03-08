# CodeSight AI Deployment Guide

This guide provides step-by-step instructions for deploying the CodeSight AI application to AWS.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Quick Start (Automated Deployment)](#quick-start-automated-deployment)
3. [Manual Deployment](#manual-deployment)
4. [Post-Deployment Configuration](#post-deployment-configuration)
5. [Testing the Deployment](#testing-the-deployment)
6. [Updating the Application](#updating-the-application)
7. [Monitoring and Troubleshooting](#monitoring-and-troubleshooting)
8. [Cleanup](#cleanup)

## Prerequisites

Before deploying CodeSight AI, ensure you have:

### Required Tools

1. **AWS CLI** (version 2.x or later)
   ```bash
   # Install AWS CLI
   # macOS
   brew install awscli
   
   # Linux
   curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
   unzip awscliv2.zip
   sudo ./aws/install
   
   # Windows
   # Download and run: https://awscli.amazonaws.com/AWSCLIV2.msi
   ```

2. **Python 3.11 or later**
   ```bash
   python3 --version
   ```

3. **pip** (Python package manager)
   ```bash
   pip --version
   ```

### AWS Account Setup

1. **AWS Account** with appropriate permissions:
   - CloudFormation (create/update stacks)
   - Lambda (create/update functions)
   - API Gateway (create/configure APIs)
   - DynamoDB (create tables)
   - S3 (create buckets, upload files)
   - IAM (create roles and policies)
   - Bedrock (invoke models)

2. **AWS Credentials** configured locally:
   ```bash
   aws configure
   ```
   
   You'll need:
   - AWS Access Key ID
   - AWS Secret Access Key
   - Default region (e.g., `us-east-1`)
   - Default output format (e.g., `json`)

3. **Amazon Bedrock Access**
   - Ensure your AWS account has access to Amazon Bedrock
   - Request access to the Nova Lite model (`amazon.nova-lite-v1:0`) in your region
   - Go to AWS Console → Bedrock → Model access → Request access

### GitHub Personal Access Token

Create a GitHub Personal Access Token with `repo` scope:

1. Go to GitHub Settings → Developer settings → Personal access tokens → Tokens (classic)
2. Click "Generate new token (classic)"
3. Give it a descriptive name (e.g., "CodeSight AI")
4. Select the `repo` scope (Full control of private repositories)
5. Click "Generate token"
6. **Copy the token** - you won't be able to see it again!

## Quick Start (Automated Deployment)

The easiest way to deploy CodeSight AI is using the automated deployment script:

### 1. Set Environment Variables

```bash
# Set your AWS region (optional, defaults to us-east-1)
export AWS_REGION=us-east-1

# Set your GitHub token
export GITHUB_TOKEN=your_github_token_here
```

### 2. Make the Deployment Script Executable

```bash
chmod +x deploy.sh
```

### 3. Run the Deployment Script

```bash
./deploy.sh
```

The script will:
- ✓ Check prerequisites (AWS CLI, Python, credentials)
- ✓ Package the Lambda function with dependencies
- ✓ Deploy the CloudFormation stack (DynamoDB, Lambda, API Gateway, S3)
- ✓ Update the Lambda function code
- ✓ Update the frontend configuration with the API endpoint
- ✓ Upload frontend files to S3
- ✓ Display the frontend URL and API endpoint

### 4. Access Your Application

After deployment completes, the script will display:
- **Frontend URL**: Open this in your browser to use the application
- **API Endpoint**: The backend API URL (automatically configured in the frontend)

Example output:
```
========================================
Deployment Complete!
========================================

Frontend URL: http://codesight-ai-frontend-123456789012.s3-website-us-east-1.amazonaws.com
API Endpoint: https://abc123xyz.execute-api.us-east-1.amazonaws.com/prod/analyze
```

## Manual Deployment

If you prefer to deploy manually or need more control, follow these steps:

### Step 1: Package Lambda Function

```bash
cd backend

# Create package directory
mkdir -p package

# Install dependencies
pip install -r requirements.txt -t package/

# Copy Lambda code
cp lambda_function.py package/
cp url_parser.py package/
cp cache.py package/
cp github_client.py package/
cp bedrock_client.py package/
cp errors.py package/

# Create deployment package
cd package
zip -r ../lambda-deployment-package.zip .
cd ..

# Clean up
rm -rf package
cd ..
```

### Step 2: Deploy CloudFormation Stack

```bash
aws cloudformation deploy \
    --template-file infrastructure/cloudformation.yaml \
    --stack-name codesight-ai-stack \
    --parameter-overrides GitHubToken=YOUR_GITHUB_TOKEN \
    --capabilities CAPABILITY_NAMED_IAM \
    --region us-east-1
```

This creates:
- DynamoDB table: `codesight-analysis-cache`
- Lambda function: `codesight-analysis-function`
- API Gateway: `codesight-analysis-api`
- S3 bucket: `codesight-ai-frontend-{account-id}`
- IAM roles and permissions

### Step 3: Update Lambda Function Code

```bash
aws lambda update-function-code \
    --function-name codesight-analysis-function \
    --zip-file fileb://backend/lambda-deployment-package.zip \
    --region us-east-1
```

Wait for the function to be ready:
```bash
aws lambda wait function-updated \
    --function-name codesight-analysis-function \
    --region us-east-1
```

### Step 4: Get API Endpoint

```bash
aws cloudformation describe-stacks \
    --stack-name codesight-ai-stack \
    --query 'Stacks[0].Outputs[?OutputKey==`APIEndpoint`].OutputValue' \
    --output text \
    --region us-east-1
```

### Step 5: Update Frontend Configuration

Edit `frontend/config.js` and replace the placeholder with your actual API endpoint:

```javascript
const CONFIG = {
    API_ENDPOINT: 'https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/prod/analyze',
    REQUEST_TIMEOUT: 35000
};
```

### Step 6: Upload Frontend to S3

First, get the bucket name:
```bash
aws cloudformation describe-stacks \
    --stack-name codesight-ai-stack \
    --query 'Stacks[0].Outputs[?OutputKey==`FrontendURL`].OutputValue' \
    --output text \
    --region us-east-1
```

Then upload the files:
```bash
# Extract bucket name from URL
BUCKET_NAME=codesight-ai-frontend-YOUR_ACCOUNT_ID

# Upload files
aws s3 sync frontend/ s3://${BUCKET_NAME}/ \
    --exclude "*.md" \
    --exclude "package.json" \
    --exclude ".gitkeep" \
    --exclude "node_modules/*" \
    --region us-east-1
```

### Step 7: Get Frontend URL

```bash
aws cloudformation describe-stacks \
    --stack-name codesight-ai-stack \
    --query 'Stacks[0].Outputs[?OutputKey==`FrontendURL`].OutputValue' \
    --output text \
    --region us-east-1
```

## Post-Deployment Configuration

### Verify DynamoDB Table

```bash
aws dynamodb describe-table \
    --table-name codesight-analysis-cache \
    --region us-east-1
```

Verify:
- Table status is `ACTIVE`
- TTL is enabled on the `ttl` attribute
- Billing mode is `PAY_PER_REQUEST`

### Verify Lambda Function

```bash
aws lambda get-function \
    --function-name codesight-analysis-function \
    --region us-east-1
```

Check environment variables:
- `DYNAMODB_TABLE_NAME`: Should be `codesight-analysis-cache`
- `GITHUB_TOKEN`: Should be set (value is encrypted)

### Verify API Gateway

```bash
aws apigateway get-rest-apis \
    --query 'items[?name==`codesight-analysis-api`]' \
    --region us-east-1
```

Test the endpoint:
```bash
curl -X POST https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/prod/analyze \
    -H "Content-Type: application/json" \
    -d '{"repository_url": "https://github.com/octocat/Hello-World"}'
```

### Verify S3 Bucket

```bash
aws s3 ls s3://codesight-ai-frontend-YOUR_ACCOUNT_ID/
```

Should show:
- `index.html`
- `app.js`
- `config.js`

## Testing the Deployment

### 1. Open the Frontend

Navigate to the frontend URL in your browser:
```
http://codesight-ai-frontend-YOUR_ACCOUNT_ID.s3-website-us-east-1.amazonaws.com
```

### 2. Test with a Sample Repository

Try analyzing a public GitHub repository:
- Enter: `https://github.com/octocat/Hello-World`
- Click "Analyze Repository"
- Wait for the analysis to complete (15-30 seconds)

### 3. Verify Cache Behavior

Submit the same repository URL again:
- The response should be much faster (< 2 seconds)
- This confirms the cache is working

### 4. Test Error Handling

Try invalid inputs:
- Invalid URL: `not-a-url`
- Non-GitHub URL: `https://gitlab.com/user/repo`
- Non-existent repo: `https://github.com/nonexistent/repo123456789`

## Updating the Application

### Update Backend Code

1. Make changes to the backend code
2. Run the deployment script again:
   ```bash
   ./deploy.sh
   ```

Or manually:
```bash
# Package Lambda function
cd backend
mkdir -p package
pip install -r requirements.txt -t package/
cp *.py package/
cd package
zip -r ../lambda-deployment-package.zip .
cd ..

# Update Lambda function
aws lambda update-function-code \
    --function-name codesight-analysis-function \
    --zip-file fileb://lambda-deployment-package.zip \
    --region us-east-1

# Clean up
rm -rf package lambda-deployment-package.zip
cd ..
```

### Update Frontend Code

1. Make changes to frontend files
2. Upload to S3:
   ```bash
   aws s3 sync frontend/ s3://codesight-ai-frontend-YOUR_ACCOUNT_ID/ \
       --exclude "*.md" \
       --exclude "package.json" \
       --exclude ".gitkeep" \
       --region us-east-1
   ```

### Update Infrastructure

1. Modify `infrastructure/cloudformation.yaml`
2. Deploy the updated stack:
   ```bash
   aws cloudformation deploy \
       --template-file infrastructure/cloudformation.yaml \
       --stack-name codesight-ai-stack \
       --parameter-overrides GitHubToken=YOUR_GITHUB_TOKEN \
       --capabilities CAPABILITY_NAMED_IAM \
       --region us-east-1
   ```

## Monitoring and Troubleshooting

### View Lambda Logs

```bash
# Tail logs in real-time
aws logs tail /aws/lambda/codesight-analysis-function --follow --region us-east-1

# View recent logs
aws logs tail /aws/lambda/codesight-analysis-function --since 1h --region us-east-1
```

### Check Lambda Metrics

```bash
aws cloudwatch get-metric-statistics \
    --namespace AWS/Lambda \
    --metric-name Invocations \
    --dimensions Name=FunctionName,Value=codesight-analysis-function \
    --start-time $(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%S) \
    --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
    --period 300 \
    --statistics Sum \
    --region us-east-1
```

### Check DynamoDB Metrics

```bash
aws cloudwatch get-metric-statistics \
    --namespace AWS/DynamoDB \
    --metric-name ConsumedReadCapacityUnits \
    --dimensions Name=TableName,Value=codesight-analysis-cache \
    --start-time $(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%S) \
    --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
    --period 300 \
    --statistics Sum \
    --region us-east-1
```

### Common Issues

#### Issue: "Repository not found" error

**Cause**: GitHub API cannot access the repository

**Solutions**:
- Verify the repository URL is correct
- Check if the repository is private (requires token with appropriate permissions)
- Verify GitHub token is valid and not expired

#### Issue: "Analysis failed" error

**Cause**: Bedrock invocation failed

**Solutions**:
- Check Lambda logs for detailed error messages
- Verify Bedrock model access is enabled in your AWS account
- Ensure Lambda has the correct IAM permissions for Bedrock

#### Issue: CORS errors in browser console

**Cause**: API Gateway CORS configuration issue

**Solutions**:
- Verify the OPTIONS method is deployed in API Gateway
- Check that CORS headers are configured correctly
- Redeploy the API Gateway stage

#### Issue: Lambda timeout

**Cause**: Function execution exceeds 30 seconds

**Solutions**:
- Check if GitHub API is slow or rate-limited
- Verify Bedrock is responding within expected time
- Review Lambda logs for bottlenecks

### Enable Debug Logging

Add debug logging to Lambda function:

```python
import logging
logger = logging.getLogger()
logger.setLevel(logging.DEBUG)
```

Then check CloudWatch Logs for detailed execution information.

## Cleanup

To remove all deployed resources:

### Delete CloudFormation Stack

```bash
aws cloudformation delete-stack \
    --stack-name codesight-ai-stack \
    --region us-east-1
```

Wait for deletion to complete:
```bash
aws cloudformation wait stack-delete-complete \
    --stack-name codesight-ai-stack \
    --region us-east-1
```

### Empty and Delete S3 Bucket (if needed)

The CloudFormation stack deletion will fail if the S3 bucket contains files:

```bash
# Empty the bucket
aws s3 rm s3://codesight-ai-frontend-YOUR_ACCOUNT_ID/ --recursive --region us-east-1

# Then delete the stack again
aws cloudformation delete-stack \
    --stack-name codesight-ai-stack \
    --region us-east-1
```

### Verify Cleanup

```bash
# Check stack status
aws cloudformation describe-stacks \
    --stack-name codesight-ai-stack \
    --region us-east-1
```

Should return an error indicating the stack doesn't exist.

## Cost Estimation

Approximate monthly costs for moderate usage (100 analyses/day):

- **Lambda**: ~$5-10 (based on execution time and memory)
- **API Gateway**: ~$3-5 (based on requests)
- **DynamoDB**: ~$1-2 (on-demand pricing, cache hits reduce costs)
- **S3**: ~$0.50 (static website hosting)
- **Bedrock**: ~$10-20 (based on Nova Lite pricing and token usage)
- **Data Transfer**: ~$1-2

**Total**: ~$20-40/month

Costs scale with usage. The cache significantly reduces Bedrock costs for repeated analyses.

## Security Best Practices

1. **GitHub Token**: Store securely, rotate regularly
2. **IAM Roles**: Use least-privilege permissions
3. **API Gateway**: Consider adding API keys or authentication
4. **S3 Bucket**: Review public access settings
5. **CloudWatch Logs**: Enable log encryption
6. **Secrets**: Consider using AWS Secrets Manager for the GitHub token

## Support

For issues or questions:
- Check CloudWatch Logs for error details
- Review the [Requirements Document](.kiro/specs/codesight-ai/requirements.md)
- Review the [Design Document](.kiro/specs/codesight-ai/design.md)
- Check AWS service health: https://status.aws.amazon.com/

## Next Steps

After successful deployment:
1. Test the application thoroughly
2. Monitor costs and usage
3. Set up CloudWatch alarms for errors and throttling
4. Consider adding authentication for production use
5. Implement rate limiting if needed
6. Add custom domain name for the frontend (optional)
