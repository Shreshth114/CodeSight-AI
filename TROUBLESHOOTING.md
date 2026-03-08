# CodeSight AI - Troubleshooting Guide

Common issues and solutions for CodeSight AI deployment and operation.

## Table of Contents

1. [Deployment Issues](#deployment-issues)
2. [Runtime Errors](#runtime-errors)
3. [Performance Issues](#performance-issues)
4. [AWS Service Issues](#aws-service-issues)
5. [Debugging Tools](#debugging-tools)

## Deployment Issues

### Issue: "Stack does not exist"

**Symptoms**: Error when running `update-deployment.sh`

**Cause**: Initial deployment hasn't been completed

**Solution**:
```bash
# Run initial deployment first
./deploy.sh
```

### Issue: "Access Denied" during deployment

**Symptoms**: CloudFormation deployment fails with access denied errors

**Cause**: Insufficient IAM permissions

**Solution**:
1. Verify AWS credentials:
   ```bash
   aws sts get-caller-identity
   ```

2. Ensure your IAM user/role has these permissions:
   - CloudFormation: Full access
   - Lambda: Full access
   - API Gateway: Full access
   - DynamoDB: Full access
   - S3: Full access
   - IAM: Create/manage roles
   - Bedrock: Invoke model

3. Attach the necessary policies or use an admin account for deployment

### Issue: "Bedrock model not found"

**Symptoms**: Deployment succeeds but API returns "Model not found" errors

**Cause**: Amazon Bedrock model access not enabled

**Solution**:
1. Go to AWS Console → Amazon Bedrock
2. Click "Model access" in the left sidebar
3. Click "Request model access"
4. Enable access to "Nova Lite" model
5. Wait for approval (usually instant)
6. Redeploy: `./update-deployment.sh --backend`

### Issue: Lambda deployment package too large

**Symptoms**: Error about deployment package size exceeding limits

**Cause**: Dependencies are too large for direct upload

**Solution**:
1. Use Lambda layers for large dependencies
2. Or upload to S3 first:
   ```bash
   aws s3 cp backend/lambda-deployment-package.zip s3://YOUR_BUCKET/
   aws lambda update-function-code \
       --function-name codesight-analysis-function \
       --s3-bucket YOUR_BUCKET \
       --s3-key lambda-deployment-package.zip
   ```

### Issue: S3 bucket already exists

**Symptoms**: CloudFormation fails with "Bucket already exists" error

**Cause**: Bucket name collision (bucket names are globally unique)

**Solution**:
1. Delete the existing bucket if it's yours:
   ```bash
   aws s3 rb s3://codesight-ai-frontend-YOUR_ACCOUNT_ID --force
   ```

2. Or modify `infrastructure/cloudformation.yaml` to use a different bucket name

## Runtime Errors

### Issue: "Repository not found"

**Symptoms**: API returns 404 error for valid GitHub repositories

**Cause**: GitHub API authentication or repository access issues

**Solutions**:

1. **Verify GitHub token is valid**:
   ```bash
   curl -H "Authorization: token YOUR_TOKEN" https://api.github.com/user
   ```

2. **Check if repository is private**:
   - Ensure your GitHub token has `repo` scope
   - Verify the repository exists and is accessible

3. **Update Lambda environment variable**:
   ```bash
   aws lambda update-function-configuration \
       --function-name codesight-analysis-function \
       --environment Variables={GITHUB_TOKEN=new_token,DYNAMODB_TABLE_NAME=codesight-analysis-cache}
   ```

### Issue: "Analysis failed"

**Symptoms**: API returns 500 error with "Analysis failed" message

**Cause**: Bedrock invocation failure

**Solutions**:

1. **Check Lambda logs**:
   ```bash
   aws logs tail /aws/lambda/codesight-analysis-function --since 10m
   ```

2. **Verify Bedrock permissions**:
   ```bash
   aws lambda get-function-configuration \
       --function-name codesight-analysis-function \
       --query 'Role'
   ```
   
   Check that the role has `bedrock:InvokeModel` permission

3. **Test Bedrock access manually**:
   ```bash
   aws bedrock-runtime invoke-model \
       --model-id amazon.nova-lite-v1:0 \
       --body '{"prompt":"Hello","max_tokens":10}' \
       --cli-binary-format raw-in-base64-out \
       output.json
   ```

### Issue: CORS errors in browser

**Symptoms**: Browser console shows CORS policy errors

**Cause**: API Gateway CORS configuration issue

**Solutions**:

1. **Verify OPTIONS method exists**:
   ```bash
   aws apigateway get-rest-apis \
       --query 'items[?name==`codesight-analysis-api`]'
   ```

2. **Redeploy API Gateway**:
   ```bash
   aws cloudformation deploy \
       --template-file infrastructure/cloudformation.yaml \
       --stack-name codesight-ai-stack \
       --parameter-overrides GitHubToken=YOUR_TOKEN \
       --capabilities CAPABILITY_NAMED_IAM
   ```

3. **Check browser console for specific CORS error**:
   - Missing `Access-Control-Allow-Origin` header
   - Preflight request failing
   - Method not allowed

### Issue: "Rate limit exceeded"

**Symptoms**: API returns 429 error

**Cause**: GitHub API rate limit reached

**Solutions**:

1. **Check rate limit status**:
   ```bash
   curl -H "Authorization: token YOUR_TOKEN" https://api.github.com/rate_limit
   ```

2. **Wait for rate limit reset** (shown in response)

3. **Use authenticated requests** (5000/hour vs 60/hour for unauthenticated)

4. **Implement request throttling** in your application

### Issue: Lambda timeout

**Symptoms**: API returns 504 Gateway Timeout

**Cause**: Lambda execution exceeds 30 seconds

**Solutions**:

1. **Check Lambda logs for bottlenecks**:
   ```bash
   aws logs tail /aws/lambda/codesight-analysis-function --since 30m | grep Duration
   ```

2. **Increase Lambda timeout** (if needed):
   ```bash
   aws lambda update-function-configuration \
       --function-name codesight-analysis-function \
       --timeout 60
   ```

3. **Optimize code**:
   - Reduce GitHub API calls
   - Optimize Bedrock prompt
   - Check for network issues

### Issue: Cache not working

**Symptoms**: Every request takes 20-30 seconds, even for same repository

**Cause**: DynamoDB cache read/write issues

**Solutions**:

1. **Check DynamoDB table**:
   ```bash
   aws dynamodb describe-table --table-name codesight-analysis-cache
   ```

2. **Verify TTL is enabled**:
   ```bash
   aws dynamodb describe-time-to-live --table-name codesight-analysis-cache
   ```

3. **Check Lambda logs for cache errors**:
   ```bash
   aws logs tail /aws/lambda/codesight-analysis-function --since 1h | grep -i cache
   ```

4. **Manually check cache contents**:
   ```bash
   aws dynamodb scan --table-name codesight-analysis-cache --max-items 5
   ```

## Performance Issues

### Issue: Slow response times

**Symptoms**: Requests take longer than expected

**Diagnosis**:

1. **Check Lambda execution time**:
   ```bash
   aws logs tail /aws/lambda/codesight-analysis-function --since 1h | grep Duration
   ```

2. **Check CloudWatch metrics**:
   ```bash
   aws cloudwatch get-metric-statistics \
       --namespace AWS/Lambda \
       --metric-name Duration \
       --dimensions Name=FunctionName,Value=codesight-analysis-function \
       --start-time $(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%S) \
       --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
       --period 300 \
       --statistics Average,Maximum
   ```

**Solutions**:

1. **Increase Lambda memory** (also increases CPU):
   ```bash
   aws lambda update-function-configuration \
       --function-name codesight-analysis-function \
       --memory-size 1024
   ```

2. **Optimize Bedrock prompt** (reduce token count)

3. **Implement caching** (should already be in place)

4. **Use Lambda provisioned concurrency** for consistent performance

### Issue: High costs

**Symptoms**: AWS bill is higher than expected

**Diagnosis**:

1. **Check Bedrock usage**:
   ```bash
   aws ce get-cost-and-usage \
       --time-period Start=$(date -d '7 days ago' +%Y-%m-%d),End=$(date +%Y-%m-%d) \
       --granularity DAILY \
       --metrics BlendedCost \
       --group-by Type=SERVICE
   ```

2. **Check Lambda invocations**:
   ```bash
   aws cloudwatch get-metric-statistics \
       --namespace AWS/Lambda \
       --metric-name Invocations \
       --dimensions Name=FunctionName,Value=codesight-analysis-function \
       --start-time $(date -u -d '7 days ago' +%Y-%m-%dT%H:%M:%S) \
       --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
       --period 86400 \
       --statistics Sum
   ```

**Solutions**:

1. **Verify cache is working** (reduces Bedrock calls)

2. **Implement rate limiting** on API Gateway

3. **Reduce Lambda memory** if over-provisioned

4. **Monitor and set CloudWatch alarms** for cost thresholds

## AWS Service Issues

### Issue: AWS service outage

**Symptoms**: All requests failing, services unavailable

**Diagnosis**:
1. Check AWS Service Health Dashboard: https://status.aws.amazon.com/
2. Check your specific region

**Solution**:
- Wait for AWS to resolve the issue
- Consider multi-region deployment for critical applications

### Issue: Throttling errors

**Symptoms**: Intermittent 429 or 503 errors

**Cause**: AWS service limits exceeded

**Solutions**:

1. **Check service quotas**:
   ```bash
   aws service-quotas list-service-quotas --service-code lambda
   ```

2. **Request quota increase** through AWS Support

3. **Implement exponential backoff** in code

## Debugging Tools

### View Lambda Logs

```bash
# Real-time logs
aws logs tail /aws/lambda/codesight-analysis-function --follow

# Last hour
aws logs tail /aws/lambda/codesight-analysis-function --since 1h

# Filter for errors
aws logs tail /aws/lambda/codesight-analysis-function --since 1h --filter-pattern "ERROR"

# Specific time range
aws logs tail /aws/lambda/codesight-analysis-function \
    --since "2024-01-15T10:00:00" \
    --until "2024-01-15T11:00:00"
```

### Test API Endpoint

```bash
# Basic test
curl -X POST https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/prod/analyze \
    -H "Content-Type: application/json" \
    -d '{"repository_url": "https://github.com/octocat/Hello-World"}'

# With verbose output
curl -v -X POST https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/prod/analyze \
    -H "Content-Type: application/json" \
    -d '{"repository_url": "https://github.com/octocat/Hello-World"}'

# Save response to file
curl -X POST https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/prod/analyze \
    -H "Content-Type: application/json" \
    -d '{"repository_url": "https://github.com/octocat/Hello-World"}' \
    -o response.json
```

### Invoke Lambda Directly

```bash
# Invoke Lambda function directly (bypass API Gateway)
aws lambda invoke \
    --function-name codesight-analysis-function \
    --payload '{"body": "{\"repository_url\": \"https://github.com/octocat/Hello-World\"}"}' \
    --cli-binary-format raw-in-base64-out \
    response.json

# View response
cat response.json | jq .
```

### Check DynamoDB Cache

```bash
# Scan table
aws dynamodb scan --table-name codesight-analysis-cache

# Get specific item
aws dynamodb get-item \
    --table-name codesight-analysis-cache \
    --key '{"repository_url": {"S": "https://github.com/octocat/Hello-World"}}'

# Delete specific item (clear cache for one repo)
aws dynamodb delete-item \
    --table-name codesight-analysis-cache \
    --key '{"repository_url": {"S": "https://github.com/octocat/Hello-World"}}'
```

### Enable Debug Logging

Add to `lambda_function.py`:

```python
import logging
logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

# Add debug statements
logger.debug(f"Processing repository: {repo_url}")
logger.debug(f"Cache hit: {cache_result is not None}")
```

Then redeploy:
```bash
./update-deployment.sh --backend
```

### Validate Deployment

Run the validation script:

```bash
chmod +x validate-deployment.sh
./validate-deployment.sh
```

This checks:
- CloudFormation stack status
- DynamoDB table status
- Lambda function status
- S3 bucket contents
- API endpoint connectivity
- Frontend accessibility

## Getting Help

If you're still experiencing issues:

1. **Check CloudWatch Logs** for detailed error messages
2. **Review the error response** from the API
3. **Check AWS Service Health Dashboard**
4. **Review the documentation**:
   - [DEPLOYMENT.md](DEPLOYMENT.md)
   - [Requirements](.kiro/specs/codesight-ai/requirements.md)
   - [Design](.kiro/specs/codesight-ai/design.md)

## Common Error Codes

| Error Code | Meaning | Common Cause |
|------------|---------|--------------|
| 400 | Bad Request | Invalid URL format or missing parameters |
| 403 | Forbidden | GitHub repository is private or inaccessible |
| 404 | Not Found | Repository doesn't exist |
| 429 | Too Many Requests | Rate limit exceeded (GitHub or API Gateway) |
| 500 | Internal Server Error | Lambda execution error |
| 502 | Bad Gateway | Lambda returned invalid response |
| 503 | Service Unavailable | AWS service issue or throttling |
| 504 | Gateway Timeout | Lambda execution exceeded 30 seconds |

## Prevention Best Practices

1. **Monitor regularly**: Set up CloudWatch alarms
2. **Test after deployment**: Use `validate-deployment.sh`
3. **Keep tokens fresh**: Rotate GitHub tokens regularly
4. **Review logs**: Check for warnings before they become errors
5. **Stay within limits**: Monitor API usage and quotas
6. **Use caching**: Verify cache is working to reduce costs
7. **Version control**: Keep infrastructure code in git
8. **Document changes**: Note any custom modifications
