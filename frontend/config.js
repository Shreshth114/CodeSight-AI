// Configuration file for CodeSight AI Frontend
// Update the API_ENDPOINT after deploying the CloudFormation stack

const CONFIG = {
    API_ENDPOINT: 'https://o2at4nxi56.execute-api.us-east-1.amazonaws.com/prod/analyze',
    REQUEST_TIMEOUT: 35000
};

// Export for use in app.js
if (typeof module !== 'undefined' && module.exports) {
    module.exports = CONFIG;
}
