#!/bin/bash
set -e

# CodeSight AI Deployment Script
# This script automates the deployment of the CodeSight AI application to AWS

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
STACK_NAME="codesight-ai-stack"
REGION="${AWS_REGION:-us-east-1}"
LAMBDA_PACKAGE="lambda-deployment-package.zip"

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}CodeSight AI Deployment Script${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# Check prerequisites
echo -e "${YELLOW}Checking prerequisites...${NC}"

if ! command -v aws &> /dev/null; then
    echo -e "${RED}Error: AWS CLI is not installed${NC}"
    echo "Please install AWS CLI: https://aws.amazon.com/cli/"
    exit 1
fi

if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is not installed${NC}"
    exit 1
fi

# Check AWS credentials
if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}Error: AWS credentials are not configured${NC}"
    echo "Please run: aws configure"
    exit 1
fi

echo -e "${GREEN}✓ Prerequisites check passed${NC}"
echo ""

# Get GitHub token
if [ -z "$GITHUB_TOKEN" ]; then
    echo -e "${YELLOW}GitHub token not found in environment${NC}"
    read -sp "Enter your GitHub Personal Access Token: " GITHUB_TOKEN
    echo ""
fi

if [ -z "$GITHUB_TOKEN" ]; then
    echo -e "${RED}Error: GitHub token is required${NC}"
    exit 1
fi

# Step 1: Package Lambda function
echo -e "${YELLOW}Step 1: Packaging Lambda function...${NC}"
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

# Clean up
rm -rf package

echo -e "${GREEN}✓ Lambda package created: backend/${LAMBDA_PACKAGE}${NC}"
cd ..
echo ""

# Step 2: Deploy CloudFormation stack
echo -e "${YELLOW}Step 2: Deploying CloudFormation stack...${NC}"
echo "This may take several minutes..."

aws cloudformation deploy \
    --template-file infrastructure/cloudformation.yaml \
    --stack-name ${STACK_NAME} \
    --parameter-overrides GitHubToken=${GITHUB_TOKEN} \
    --capabilities CAPABILITY_NAMED_IAM \
    --region ${REGION}

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ CloudFormation stack deployed successfully${NC}"
else
    echo -e "${RED}Error: CloudFormation deployment failed${NC}"
    exit 1
fi
echo ""

# Step 3: Get stack outputs
echo -e "${YELLOW}Step 3: Retrieving stack outputs...${NC}"

API_ENDPOINT=$(aws cloudformation describe-stacks \
    --stack-name ${STACK_NAME} \
    --query 'Stacks[0].Outputs[?OutputKey==`APIEndpoint`].OutputValue' \
    --output text \
    --region ${REGION})

FRONTEND_BUCKET=$(aws cloudformation describe-stacks \
    --stack-name ${STACK_NAME} \
    --query 'Stacks[0].Outputs[?OutputKey==`FrontendURL`].OutputValue' \
    --output text \
    --region ${REGION} | sed 's|http://\(.*\)\.s3-website.*|\1|')

LAMBDA_FUNCTION_NAME="codesight-analysis-function"

echo "API Endpoint: ${API_ENDPOINT}"
echo "Frontend Bucket: ${FRONTEND_BUCKET}"
echo ""

# Step 4: Update Lambda function code
echo -e "${YELLOW}Step 4: Updating Lambda function code...${NC}"

aws lambda update-function-code \
    --function-name ${LAMBDA_FUNCTION_NAME} \
    --zip-file fileb://backend/${LAMBDA_PACKAGE} \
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
echo ""

# Step 5: Update frontend configuration
echo -e "${YELLOW}Step 5: Updating frontend configuration...${NC}"

# Create a temporary config file with the actual API endpoint
cat > frontend/config.js << EOF
// Configuration file for CodeSight AI Frontend
// Auto-generated during deployment

const CONFIG = {
    // API Gateway endpoint URL
    API_ENDPOINT: '${API_ENDPOINT}',
    
    // Request timeout in milliseconds (35 seconds)
    REQUEST_TIMEOUT: 35000
};

// Export for use in app.js
if (typeof module !== 'undefined' && module.exports) {
    module.exports = CONFIG;
}
EOF

echo -e "${GREEN}✓ Frontend configuration updated${NC}"
echo ""

# Step 6: Upload frontend files to S3
echo -e "${YELLOW}Step 6: Uploading frontend files to S3...${NC}"

aws s3 sync frontend/ s3://${FRONTEND_BUCKET}/ \
    --exclude "*.md" \
    --exclude "package.json" \
    --exclude ".gitkeep" \
    --exclude "node_modules/*" \
    --region ${REGION}

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Frontend files uploaded to S3${NC}"
else
    echo -e "${RED}Error: Frontend upload failed${NC}"
    exit 1
fi
echo ""

# Step 7: Get frontend URL
FRONTEND_URL=$(aws cloudformation describe-stacks \
    --stack-name ${STACK_NAME} \
    --query 'Stacks[0].Outputs[?OutputKey==`FrontendURL`].OutputValue' \
    --output text \
    --region ${REGION})

# Deployment complete
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Deployment Complete!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "${GREEN}Frontend URL:${NC} ${FRONTEND_URL}"
echo -e "${GREEN}API Endpoint:${NC} ${API_ENDPOINT}"
echo ""
echo -e "${YELLOW}Next steps:${NC}"
echo "1. Open the frontend URL in your browser"
echo "2. Test the application by submitting a GitHub repository URL"
echo "3. Monitor Lambda logs in CloudWatch if needed"
echo ""
echo -e "${YELLOW}To view logs:${NC}"
echo "aws logs tail /aws/lambda/${LAMBDA_FUNCTION_NAME} --follow --region ${REGION}"
echo ""
echo -e "${YELLOW}To update the application:${NC}"
echo "Run this script again to deploy changes"
echo ""

# Clean up deployment package
rm -f backend/${LAMBDA_PACKAGE}
