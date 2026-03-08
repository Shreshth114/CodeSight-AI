# CodeSight AI Frontend

Static web application for analyzing GitHub repositories using AI.

## Configuration

Before deploying, update the API endpoint in `config.js`:

1. Deploy the CloudFormation stack (see `infrastructure/cloudformation.yaml`)
2. Get the API Gateway endpoint URL from CloudFormation outputs
3. Update `config.js` with your API endpoint:

```javascript
const CONFIG = {
    API_ENDPOINT: 'https://YOUR_API_ID.execute-api.YOUR_REGION.amazonaws.com/prod/analyze',
    REQUEST_TIMEOUT: 35000
};
```

## Deployment

Upload the following files to your S3 bucket:
- `index.html`
- `app.js`
- `config.js`

### Using AWS CLI

```bash
# Replace BUCKET_NAME with your S3 bucket name
aws s3 sync . s3://BUCKET_NAME/ --exclude ".*" --exclude "node_modules/*" --exclude "package*.json" --exclude "README.md"
```

## Local Development

To test locally, you can use a simple HTTP server:

```bash
# Python 3
python -m http.server 8000

# Node.js (requires http-server package)
npx http-server -p 8000
```

Then open http://localhost:8000 in your browser.

## Features

- Client-side URL validation for GitHub repositories
- Real-time analysis with loading indicators
- Comprehensive error handling with user-friendly messages
- 35-second request timeout
- Displays all analysis components:
  - Project summary
  - Tech stack
  - Folder map with purposes
  - Entry point
  - Execution flow
  - Recommended files to read
  - Setup instructions

## Browser Support

Works in all modern browsers that support:
- ES6+ JavaScript
- Fetch API
- AbortController (for request timeouts)
