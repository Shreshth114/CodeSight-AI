# CodeSight AI - Deployment Quick Reference

Quick reference for common deployment tasks. For detailed instructions, see [DEPLOYMENT.md](DEPLOYMENT.md).

## Initial Deployment

```bash
# Set environment variables
export AWS_REGION=us-east-1
export GITHUB_TOKEN=your_github_token_here

# Make script executable
chmod +x deploy.sh

# Deploy
./deploy.sh
```

## Update Existing Deployment

```bash
# Make script executable (first time only)
chmod +x update-deployment.sh

# Update both backend and frontend
./update-deployment.sh --all

# Update only backend
./update-deployment.sh --backend

# Update only frontend
./update-deployment.sh --frontend
```

## View Logs

```bash
# Tail logs in real-time
aws logs tail /aws/lambda/codesight-analysis-function --follow

# View last hour of logs
aws logs tail /aws/lambda/codesight-analysis-function --since 1h
```

## Get Deployment URLs

```bash
# Get frontend URL
aws cloudformation describe-stacks \
    --stack-name codesight-ai-stack \
    --query 'Stacks[0].Outputs[?OutputKey==`FrontendURL`].OutputValue' \
    --output text

# Get API endpoint
aws cloudformation describe-stacks \
    --stack-name codesight-ai-stack \
    --query 'Stacks[0].Outputs[?OutputKey==`APIEndpoint`].OutputValue' \
    --output text
```

## Test API Endpoint

```bash
# Replace with your actual API endpoint
curl -X POST https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/prod/analyze \
    -H "Content-Type: application/json" \
    -d '{"repository_url": "https://github.com/octocat/Hello-World"}'
```

## Check Stack Status

```bash
aws cloudformation describe-stacks \
    --stack-name codesight-ai-stack \
    --query 'Stacks[0].StackStatus' \
    --output text
```

## Check Lambda Function

```bash
# Get function info
aws lambda get-function --function-name codesight-analysis-function

# Get function configuration
aws lambda get-function-configuration --function-name codesight-analysis-function
```

## Check DynamoDB Table

```bash
# Describe table
aws dynamodb describe-table --table-name codesight-analysis-cache

# Scan table (view cached items)
aws dynamodb scan --table-name codesight-analysis-cache --max-items 10
```

## List S3 Bucket Contents

```bash
# Replace with your bucket name
aws s3 ls s3://codesight-ai-frontend-YOUR_ACCOUNT_ID/
```

## Update Environment Variables

```bash
# Update GitHub token
aws lambda update-function-configuration \
    --function-name codesight-analysis-function \
    --environment Variables={GITHUB_TOKEN=new_token_here,DYNAMODB_TABLE_NAME=codesight-analysis-cache}
```

## Delete Deployment

```bash
# Empty S3 bucket first
aws s3 rm s3://codesight-ai-frontend-YOUR_ACCOUNT_ID/ --recursive

# Delete stack
aws cloudformation delete-stack --stack-name codesight-ai-stack

# Wait for deletion
aws cloudformation wait stack-delete-complete --stack-name codesight-ai-stack
```

## Troubleshooting

### Lambda Errors

```bash
# View recent errors
aws logs filter-pattern /aws/lambda/codesight-analysis-function --filter-pattern "ERROR"

# View specific time range
aws logs tail /aws/lambda/codesight-analysis-function \
    --since "2024-01-15T10:00:00" \
    --until "2024-01-15T11:00:00"
```

### API Gateway Issues

```bash
# Get API details
aws apigateway get-rest-apis --query 'items[?name==`codesight-analysis-api`]'

# Test API endpoint
aws apigateway test-invoke-method \
    --rest-api-id YOUR_API_ID \
    --resource-id YOUR_RESOURCE_ID \
    --http-method POST \
    --body '{"repository_url": "https://github.com/octocat/Hello-World"}'
```

### Clear DynamoDB Cache

```bash
# Delete all items (use with caution!)
aws dynamodb scan --table-name codesight-analysis-cache \
    --attributes-to-get repository_url \
    --query 'Items[*].repository_url.S' \
    --output text | \
    xargs -I {} aws dynamodb delete-item \
        --table-name codesight-analysis-cache \
        --key '{"repository_url": {"S": "{}"}}'
```

## Monitoring

### CloudWatch Metrics

```bash
# Lambda invocations (last hour)
aws cloudwatch get-metric-statistics \
    --namespace AWS/Lambda \
    --metric-name Invocations \
    --dimensions Name=FunctionName,Value=codesight-analysis-function \
    --start-time $(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%S) \
    --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
    --period 300 \
    --statistics Sum

# Lambda errors (last hour)
aws cloudwatch get-metric-statistics \
    --namespace AWS/Lambda \
    --metric-name Errors \
    --dimensions Name=FunctionName,Value=codesight-analysis-function \
    --start-time $(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%S) \
    --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
    --period 300 \
    --statistics Sum

# Lambda duration (last hour)
aws cloudwatch get-metric-statistics \
    --namespace AWS/Lambda \
    --metric-name Duration \
    --dimensions Name=FunctionName,Value=codesight-analysis-function \
    --start-time $(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%S) \
    --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
    --period 300 \
    --statistics Average,Maximum
```

## Cost Monitoring

```bash
# Get cost and usage (requires Cost Explorer API enabled)
aws ce get-cost-and-usage \
    --time-period Start=$(date -d '7 days ago' +%Y-%m-%d),End=$(date +%Y-%m-%d) \
    --granularity DAILY \
    --metrics BlendedCost \
    --filter file://cost-filter.json

# cost-filter.json:
# {
#   "Tags": {
#     "Key": "Application",
#     "Values": ["CodeSight-AI"]
#   }
# }
```

## Useful Aliases

Add these to your `~/.bashrc` or `~/.zshrc`:

```bash
# CodeSight AI aliases
alias cs-deploy='./deploy.sh'
alias cs-update='./update-deployment.sh --all'
alias cs-logs='aws logs tail /aws/lambda/codesight-analysis-function --follow'
alias cs-url='aws cloudformation describe-stacks --stack-name codesight-ai-stack --query "Stacks[0].Outputs[?OutputKey==\`FrontendURL\`].OutputValue" --output text'
alias cs-api='aws cloudformation describe-stacks --stack-name codesight-ai-stack --query "Stacks[0].Outputs[?OutputKey==\`APIEndpoint\`].OutputValue" --output text'
alias cs-status='aws cloudformation describe-stacks --stack-name codesight-ai-stack --query "Stacks[0].StackStatus" --output text'
```

## Environment Variables Reference

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `AWS_REGION` | AWS region for deployment | No | `us-east-1` |
| `GITHUB_TOKEN` | GitHub Personal Access Token | Yes | - |
| `AWS_ACCESS_KEY_ID` | AWS access key | Yes* | From `aws configure` |
| `AWS_SECRET_ACCESS_KEY` | AWS secret key | Yes* | From `aws configure` |

*Required if not configured via `aws configure`

## Stack Resources

| Resource | Name | Type |
|----------|------|------|
| DynamoDB Table | `codesight-analysis-cache` | Cache storage |
| Lambda Function | `codesight-analysis-function` | Backend API |
| API Gateway | `codesight-analysis-api` | REST API |
| S3 Bucket | `codesight-ai-frontend-{account-id}` | Frontend hosting |
| IAM Role | `codesight-lambda-execution-role` | Lambda permissions |

## Common Error Messages

| Error | Cause | Solution |
|-------|-------|----------|
| "Stack does not exist" | Stack not deployed | Run `./deploy.sh` |
| "Access Denied" | Insufficient IAM permissions | Check AWS credentials and permissions |
| "Rate limit exceeded" | GitHub API rate limit | Wait or use authenticated token |
| "Model not found" | Bedrock model not available | Request access to Nova Lite in AWS Console |
| "CORS error" | API Gateway CORS issue | Redeploy API Gateway stage |
| "Timeout" | Lambda execution > 30s | Check logs for bottlenecks |

## Support Resources

- **Full Documentation**: [DEPLOYMENT.md](DEPLOYMENT.md)
- **Requirements**: [.kiro/specs/codesight-ai/requirements.md](.kiro/specs/codesight-ai/requirements.md)
- **Design**: [.kiro/specs/codesight-ai/design.md](.kiro/specs/codesight-ai/design.md)
- **AWS Status**: https://status.aws.amazon.com/
- **AWS CLI Docs**: https://docs.aws.amazon.com/cli/
