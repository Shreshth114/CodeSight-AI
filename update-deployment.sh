#!/bin/bash
set -e

# CodeSight AI Update Script
# Use this script to update an existing deployment with code changes

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
STACK_NAME="codesight-ai-stack"
REGION="${AWS_REGION:-us-east-1}"
LAMBDA_PACKAGE="lambda-deployment-package.zip"
LAMBDA_FUNCTION_NAME="codesight-analysis-function"

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}CodeSight AI Update Script${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Parse command line arguments
UPDATE_BACKEND=false
UPDATE_FRONTEND=false
UPDATE_ALL=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --backend)
            UPDATE_BACKEND=true
            shift
            ;;
        --frontend)
            UPDATE_FRONTEND=true
            shift
            ;;
        --all)
            UPDATE_ALL=true
            shift
            ;;
        --help)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --backend    Update only the backend Lambda function"
            echo "  --frontend   Update only the frontend files in S3"
            echo "  --all        Update both backend and frontend (default)"
            echo "  --help       Show this help message"
            echo ""
            exit 0
            ;;
        *)
            echo -e "${RED}Unknown option: $1${NC}"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# If no options specified, update all
if [ "$UPDATE_BACKEND" = false ] && [ "$UPDATE_FRONTEND" = false ]; then
    UPDATE_ALL=true
fi

if [ "$UPDATE_ALL" = true ]; then
    UPDATE_BACKEND=true
    UPDATE_FRONTEND=true
fi

# Check prerequisites
echo -e "${YELLOW}Checking prerequisites...${NC}"

if ! command -v aws &> /dev/null; then
    echo -e "${RED}Error: AWS CLI is not installed${NC}"
    exit 1
fi

if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}Error: AWS credentials are not configured${NC}"
    exit 1
fi

# Check if stack exists
if ! aws cloudformation describe-stacks --stack-name ${STACK_NAME} --region ${REGION} &> /dev/null; then
    echo -e "${RED}Error: Stack '${STACK_NAME}' not found${NC}"
    echo "Please run ./deploy.sh first to create the initial deployment"
    exit 1
fi

echo -e "${GREEN}✓ Prerequisites check passed${NC}"
echo ""

# Update backend
if [ "$UPDATE_BACKEND" = true ]; then
    echo -e "${YELLOW}Updating backend Lambda function...${NC}"
    
    cd backend
    
    # Create a clean package directory
    rm -rf package
    mkdir -p package
    
    # Install dependencies
    echo "Installing Python dependencies..."
    pip install -r requirements.txt -t package/ --quiet
    
    # Copy Lambda function code
    echo "Copying Lambda function code..."
    cp lambda_function.py package/
    cp url_parser.py package/
    cp cache.py package/
    cp github_client.py package/
    cp bedrock_client.py package/
    cp errors.py package/
    
    # Create deployment package
    echo "Creating deployment package..."
    cd package
    zip -r ../${LAMBDA_PACKAGE} . -q
    cd ..
    
    # Update Lambda function
    echo "Uploading to Lambda..."
    aws lambda update-function-code \
        --function-name ${LAMBDA_FUNCTION_NAME} \
        --zip-file fileb://${LAMBDA_PACKAGE} \
        --region ${REGION} \
        --no-cli-pager > /dev/null
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Lambda function code updated${NC}"
    else
        echo -e "${RED}Error: Lambda function update failed${NC}"
        exit 1
    fi
    
    # Wait for Lambda function to be ready
    echo "Waiting for Lambda function to be ready..."
    aws lambda wait function-updated \
        --function-name ${LAMBDA_FUNCTION_NAME} \
        --region ${REGION}
    
    echo -e "${GREEN}✓ Lambda function is ready${NC}"
    
    # Clean up
    rm -rf package ${LAMBDA_PACKAGE}
    
    cd ..
    echo ""
fi

# Update frontend
if [ "$UPDATE_FRONTEND" = true ]; then
    echo -e "${YELLOW}Updating frontend files...${NC}"
    
    # Get bucket name from stack outputs
    FRONTEND_BUCKET=$(aws cloudformation describe-stacks \
        --stack-name ${STACK_NAME} \
        --query 'Stacks[0].Outputs[?OutputKey==`FrontendURL`].OutputValue' \
        --output text \
        --region ${REGION} | sed 's|http://\(.*\)\.s3-website.*|\1|')
    
    if [ -z "$FRONTEND_BUCKET" ]; then
        echo -e "${RED}Error: Could not determine S3 bucket name${NC}"
        exit 1
    fi
    
    echo "Uploading to S3 bucket: ${FRONTEND_BUCKET}"
    
    # Upload frontend files
    aws s3 sync frontend/ s3://${FRONTEND_BUCKET}/ \
        --exclude "*.md" \
        --exclude "package.json" \
        --exclude ".gitkeep" \
        --exclude "node_modules/*" \
        --region ${REGION}
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Frontend files updated${NC}"
    else
        echo -e "${RED}Error: Frontend upload failed${NC}"
        exit 1
    fi
    echo ""
fi

# Get deployment info
echo -e "${YELLOW}Retrieving deployment information...${NC}"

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

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Update Complete!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "${GREEN}Frontend URL:${NC} ${FRONTEND_URL}"
echo -e "${GREEN}API Endpoint:${NC} ${API_ENDPOINT}"
echo ""

if [ "$UPDATE_BACKEND" = true ]; then
    echo -e "${YELLOW}Backend updated:${NC}"
    echo "  - Lambda function code refreshed"
    echo "  - Changes are live immediately"
    echo ""
fi

if [ "$UPDATE_FRONTEND" = true ]; then
    echo -e "${YELLOW}Frontend updated:${NC}"
    echo "  - Files uploaded to S3"
    echo "  - You may need to clear browser cache to see changes"
    echo ""
fi

echo -e "${YELLOW}To view logs:${NC}"
echo "aws logs tail /aws/lambda/${LAMBDA_FUNCTION_NAME} --follow --region ${REGION}"
echo ""
