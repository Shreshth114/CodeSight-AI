#!/bin/bash

# CodeSight AI Deployment Validation Script
# This script checks if the deployment is working correctly

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
STACK_NAME="codesight-ai-stack"
REGION="${AWS_REGION:-us-east-1}"

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}CodeSight AI Deployment Validation${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Check if stack exists
echo -e "${YELLOW}Checking CloudFormation stack...${NC}"
if aws cloudformation describe-stacks --stack-name ${STACK_NAME} --region ${REGION} &> /dev/null; then
    STACK_STATUS=$(aws cloudformation describe-stacks \
        --stack-name ${STACK_NAME} \
        --query 'Stacks[0].StackStatus' \
        --output text \
        --region ${REGION})
    
    if [ "$STACK_STATUS" = "CREATE_COMPLETE" ] || [ "$STACK_STATUS" = "UPDATE_COMPLETE" ]; then
        echo -e "${GREEN}✓ Stack exists and is in good state: ${STACK_STATUS}${NC}"
    else
        echo -e "${RED}✗ Stack exists but status is: ${STACK_STATUS}${NC}"
        exit 1
    fi
else
    echo -e "${RED}✗ Stack '${STACK_NAME}' not found${NC}"
    echo "Please run ./deploy.sh first"
    exit 1
fi
echo ""

# Get stack outputs
echo -e "${YELLOW}Retrieving stack outputs...${NC}"
API_ENDPOINT=$(aws cloudformation describe-stacks \
    --stack-name ${STACK_NAME} \
    --query 'Stacks[0].Outputs[?OutputKey==`APIEndpoint`].OutputValue' \
    --output text \
    --region ${REGION})

FRONTEND_URL=$(aws cloudformation describe-stacks \
    --stack-name ${STACK_NAME} \
    --query 'Stacks[0].Outputs[?OutputKey==`FrontendURL`].OutputValue' \
    --output text \
    --region ${REGION})

DYNAMODB_TABLE=$(aws cloudformation describe-stacks \
    --stack-name ${STACK_NAME} \
    --query 'Stacks[0].Outputs[?OutputKey==`DynamoDBTableName`].OutputValue' \
    --output text \
    --region ${REGION})

echo -e "${GREEN}✓ Stack outputs retrieved${NC}"
echo ""

# Check DynamoDB table
echo -e "${YELLOW}Checking DynamoDB table...${NC}"
TABLE_STATUS=$(aws dynamodb describe-table \
    --table-name ${DYNAMODB_TABLE} \
    --query 'Table.TableStatus' \
    --output text \
    --region ${REGION} 2>/dev/null)

if [ "$TABLE_STATUS" = "ACTIVE" ]; then
    echo -e "${GREEN}✓ DynamoDB table is active${NC}"
    
    # Check TTL
    TTL_STATUS=$(aws dynamodb describe-time-to-live \
        --table-name ${DYNAMODB_TABLE} \
        --query 'TimeToLiveDescription.TimeToLiveStatus' \
        --output text \
        --region ${REGION})
    
    if [ "$TTL_STATUS" = "ENABLED" ]; then
        echo -e "${GREEN}✓ TTL is enabled${NC}"
    else
        echo -e "${YELLOW}⚠ TTL status: ${TTL_STATUS}${NC}"
    fi
else
    echo -e "${RED}✗ DynamoDB table status: ${TABLE_STATUS}${NC}"
fi
echo ""

# Check Lambda function
echo -e "${YELLOW}Checking Lambda function...${NC}"
LAMBDA_STATE=$(aws lambda get-function \
    --function-name codesight-analysis-function \
    --query 'Configuration.State' \
    --output text \
    --region ${REGION} 2>/dev/null)

if [ "$LAMBDA_STATE" = "Active" ]; then
    echo -e "${GREEN}✓ Lambda function is active${NC}"
    
    # Check environment variables
    ENV_VARS=$(aws lambda get-function-configuration \
        --function-name codesight-analysis-function \
        --query 'Environment.Variables' \
        --region ${REGION} 2>/dev/null)
    
    if echo "$ENV_VARS" | grep -q "DYNAMODB_TABLE_NAME"; then
        echo -e "${GREEN}✓ Environment variables configured${NC}"
    else
        echo -e "${YELLOW}⚠ Environment variables may not be configured${NC}"
    fi
else
    echo -e "${RED}✗ Lambda function state: ${LAMBDA_STATE}${NC}"
fi
echo ""

# Check S3 bucket
echo -e "${YELLOW}Checking S3 bucket...${NC}"
BUCKET_NAME=$(echo "$FRONTEND_URL" | sed 's|http://\(.*\)\.s3-website.*|\1|')

if aws s3 ls s3://${BUCKET_NAME}/ --region ${REGION} &> /dev/null; then
    echo -e "${GREEN}✓ S3 bucket exists and is accessible${NC}"
    
    # Check for required files
    FILES=$(aws s3 ls s3://${BUCKET_NAME}/ --region ${REGION})
    
    if echo "$FILES" | grep -q "index.html"; then
        echo -e "${GREEN}✓ index.html found${NC}"
    else
        echo -e "${RED}✗ index.html not found${NC}"
    fi
    
    if echo "$FILES" | grep -q "app.js"; then
        echo -e "${GREEN}✓ app.js found${NC}"
    else
        echo -e "${RED}✗ app.js not found${NC}"
    fi
    
    if echo "$FILES" | grep -q "config.js"; then
        echo -e "${GREEN}✓ config.js found${NC}"
    else
        echo -e "${RED}✗ config.js not found${NC}"
    fi
else
    echo -e "${RED}✗ S3 bucket not accessible${NC}"
fi
echo ""

# Test API endpoint
echo -e "${YELLOW}Testing API endpoint...${NC}"
echo "Sending test request to: ${API_ENDPOINT}"

RESPONSE=$(curl -s -w "\n%{http_code}" -X POST ${API_ENDPOINT} \
    -H "Content-Type: application/json" \
    -d '{"repository_url": "https://github.com/octocat/Hello-World"}' \
    --max-time 35)

HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
BODY=$(echo "$RESPONSE" | head -n-1)

if [ "$HTTP_CODE" = "200" ]; then
    echo -e "${GREEN}✓ API endpoint is responding (HTTP ${HTTP_CODE})${NC}"
    
    # Check if response contains expected fields
    if echo "$BODY" | grep -q "project_summary"; then
        echo -e "${GREEN}✓ Response contains analysis data${NC}"
    else
        echo -e "${YELLOW}⚠ Response may not contain expected data${NC}"
    fi
elif [ "$HTTP_CODE" = "000" ]; then
    echo -e "${RED}✗ API endpoint is not reachable (timeout or connection error)${NC}"
else
    echo -e "${YELLOW}⚠ API endpoint returned HTTP ${HTTP_CODE}${NC}"
    echo "Response: ${BODY}"
fi
echo ""

# Test frontend URL
echo -e "${YELLOW}Testing frontend URL...${NC}"
FRONTEND_STATUS=$(curl -s -o /dev/null -w "%{http_code}" ${FRONTEND_URL} --max-time 10)

if [ "$FRONTEND_STATUS" = "200" ]; then
    echo -e "${GREEN}✓ Frontend is accessible (HTTP ${FRONTEND_STATUS})${NC}"
else
    echo -e "${RED}✗ Frontend returned HTTP ${FRONTEND_STATUS}${NC}"
fi
echo ""

# Summary
echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}Validation Summary${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""
echo -e "${GREEN}Frontend URL:${NC} ${FRONTEND_URL}"
echo -e "${GREEN}API Endpoint:${NC} ${API_ENDPOINT}"
echo ""
echo -e "${YELLOW}Next steps:${NC}"
echo "1. Open the frontend URL in your browser"
echo "2. Test with a GitHub repository URL"
echo "3. Monitor logs: aws logs tail /aws/lambda/codesight-analysis-function --follow"
echo ""
