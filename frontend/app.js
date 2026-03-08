// Configuration is loaded from config.js
// CONFIG object is available globally

// DOM Elements
const form = document.getElementById('analyzeForm');
const repoUrlInput = document.getElementById('repoUrl');
const loadingDiv = document.getElementById('loading');
const errorDiv = document.getElementById('error');
const resultsDiv = document.getElementById('results');
const themeToggle = document.getElementById('themeToggle');
const themeIcon = document.getElementById('themeIcon');
const htmlElement = document.documentElement;

// Initialize theme from localStorage or default to light
const currentTheme = localStorage.getItem('theme') || 'light';
htmlElement.setAttribute('data-theme', currentTheme);
updateThemeIcon(currentTheme);

// Initialize event listeners
form.addEventListener('submit', handleFormSubmit);
themeToggle.addEventListener('click', toggleTheme);

// Add event listeners for example repository buttons
document.addEventListener('DOMContentLoaded', () => {
    const exampleButtons = document.querySelectorAll('.example-btn');
    exampleButtons.forEach(button => {
        button.addEventListener('click', handleExampleClick);
    });
});

/**
 * Handle example repository button click
 * @param {Event} event - Click event
 */
async function handleExampleClick(event) {
    const repoUrl = event.target.getAttribute('data-repo');
    
    // Populate the input field
    repoUrlInput.value = repoUrl;
    
    // Clear previous results and errors
    hideError();
    hideResults();
    showLoading();
    
    try {
        const analysisData = await analyzeRepository(repoUrl);
        hideLoading();
        displayResults(analysisData);
    } catch (error) {
        hideLoading();
        displayError(error.message);
    }
}

/**
 * Toggle between light and dark theme
 */
function toggleTheme() {
    const currentTheme = htmlElement.getAttribute('data-theme');
    const newTheme = currentTheme === 'light' ? 'dark' : 'light';
    
    htmlElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme);
    updateThemeIcon(newTheme);
}

/**
 * Update theme toggle icon
 * @param {string} theme - Current theme ('light' or 'dark')
 */
function updateThemeIcon(theme) {
    themeIcon.textContent = theme === 'light' ? '🌙' : '☀️';
}

/**
 * Handle form submission
 * @param {Event} event - Form submit event
 */
async function handleFormSubmit(event) {
    event.preventDefault();
    
    const repoUrl = repoUrlInput.value.trim();
    
    // Client-side URL validation
    if (!validateGitHubUrl(repoUrl)) {
        displayError('Please enter a valid GitHub repository URL (e.g., https://github.com/owner/repo)');
        return;
    }
    
    // Clear previous results and errors
    hideError();
    hideResults();
    showLoading();
    
    try {
        const analysisData = await analyzeRepository(repoUrl);
        hideLoading();
        displayResults(analysisData);
    } catch (error) {
        hideLoading();
        displayError(error.message);
    }
}

/**
 * Validate GitHub repository URL format
 * @param {string} url - URL to validate
 * @returns {boolean} - True if valid GitHub URL
 */
function validateGitHubUrl(url) {
    if (!url) {
        return false;
    }
    
    // Support formats: https://github.com/owner/repo and github.com/owner/repo
    const githubUrlPattern = /^(https?:\/\/)?(www\.)?github\.com\/[\w-]+\/[\w.-]+\/?$/;
    return githubUrlPattern.test(url);
}

/**
 * Call API Gateway to analyze repository
 * @param {string} repoUrl - GitHub repository URL
 * @returns {Promise<Object>} - Analysis data
 * @throws {Error} - Network or API errors
 */
async function analyzeRepository(repoUrl) {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), CONFIG.REQUEST_TIMEOUT);
    
    try {
        const response = await fetch(CONFIG.API_ENDPOINT, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ repository_url: repoUrl }),
            signal: controller.signal
        });
        
        clearTimeout(timeoutId);
        
        const data = await response.json();
        
        // Handle error responses
        if (!response.ok || data.status === 'error') {
            const errorMessage = data.error?.message || 'An error occurred while analyzing the repository';
            throw new Error(errorMessage);
        }
        
        return data.data;
    } catch (error) {
        clearTimeout(timeoutId);
        
        // Handle timeout
        if (error.name === 'AbortError') {
            throw new Error('Request timed out. The repository analysis is taking longer than expected. Please try again.');
        }
        
        // Handle network errors
        if (error instanceof TypeError && error.message.includes('fetch')) {
            throw new Error('Network error: Unable to connect to the analysis service. Please check your internet connection.');
        }
        
        // Re-throw other errors
        throw error;
    }
}

/**
 * Display analysis results in the UI
 * @param {Object} analysisData - Analysis data from API
 */
function displayResults(analysisData) {
    const analysis = analysisData.analysis;
    const repoUrl = analysisData.repository_url;
    
    // Extract repository owner and name from URL
    const repoMatch = repoUrl.match(/github\.com\/([^\/]+)\/([^\/]+)/);
    if (repoMatch) {
        const owner = repoMatch[1];
        const repo = repoMatch[2];
        
        // Display repository header
        const repoNameDiv = document.getElementById('repoName');
        repoNameDiv.textContent = `${owner}/${repo}`;
        
        const repoLink = document.getElementById('repoLink');
        repoLink.href = repoUrl;
    }
    
    // Display project summary
    const projectSummaryDiv = document.getElementById('projectSummary');
    projectSummaryDiv.textContent = analysis.project_summary || 'No summary available';
    
    // Display tech stack
    const techStackDiv = document.getElementById('techStack');
    techStackDiv.innerHTML = '';
    if (analysis.tech_stack && analysis.tech_stack.length > 0) {
        analysis.tech_stack.forEach(tech => {
            const badge = document.createElement('span');
            badge.className = 'tech-badge';
            badge.textContent = tech;
            techStackDiv.appendChild(badge);
        });
    } else {
        techStackDiv.textContent = 'No tech stack information available';
    }
    
    // Display folder map
    const folderMapDiv = document.getElementById('folderMap');
    folderMapDiv.innerHTML = '';
    if (analysis.folder_map && analysis.folder_map.length > 0) {
        analysis.folder_map.forEach(folder => {
            const folderItem = document.createElement('div');
            folderItem.className = 'folder-item';
            
            const folderName = document.createElement('div');
            folderName.className = 'folder-name';
            folderName.textContent = folder.folder;
            
            const folderPurpose = document.createElement('div');
            folderPurpose.className = 'folder-purpose';
            folderPurpose.textContent = folder.purpose;
            
            folderItem.appendChild(folderName);
            folderItem.appendChild(folderPurpose);
            folderMapDiv.appendChild(folderItem);
        });
    } else {
        folderMapDiv.textContent = 'No folder information available';
    }
    
    // Display entry point
    const entryPointDiv = document.getElementById('entryPoint');
    entryPointDiv.textContent = analysis.entry_point || 'No entry point identified';
    
    // Display execution flow
    const executionFlowDiv = document.getElementById('executionFlow');
    executionFlowDiv.textContent = analysis.execution_flow || 'No execution flow information available';
    
    // Display recommended files
    const recommendedFilesList = document.getElementById('recommendedFiles');
    recommendedFilesList.innerHTML = '';
    if (analysis.recommended_files && analysis.recommended_files.length > 0) {
        analysis.recommended_files.forEach(file => {
            const li = document.createElement('li');
            li.textContent = file;
            recommendedFilesList.appendChild(li);
        });
    } else {
        const li = document.createElement('li');
        li.textContent = 'No file recommendations available';
        recommendedFilesList.appendChild(li);
    }
    
    // Display setup instructions
    const setupInstructionsDiv = document.getElementById('setupInstructions');
    setupInstructionsDiv.textContent = analysis.setup_instructions || 'No setup instructions available';
    
    // Show results with staggered animation
    showResults();
    
    // Add staggered animation delay to result sections
    const resultSections = document.querySelectorAll('.result-section');
    resultSections.forEach((section, index) => {
        section.style.animationDelay = `${index * 0.1}s`;
    });
}

/**
 * Display error message
 * @param {string} errorMessage - Error message to display
 */
function displayError(errorMessage) {
    errorDiv.textContent = errorMessage;
    errorDiv.classList.add('show');
}

/**
 * Hide error message
 */
function hideError() {
    errorDiv.textContent = '';
    errorDiv.classList.remove('show');
}

/**
 * Show loading indicator with animated steps
 */
function showLoading() {
    loadingDiv.style.display = 'block';
    form.querySelector('button[type="submit"]').disabled = true;
    
    // Reset all steps
    const steps = document.querySelectorAll('.loading-step');
    steps.forEach(step => {
        step.classList.remove('active', 'completed');
    });
    
    // Animate steps sequentially
    let currentStep = 1;
    const totalSteps = steps.length;
    
    // Activate first step immediately
    steps[0].classList.add('active');
    
    // Animate through steps
    const stepInterval = setInterval(() => {
        if (currentStep < totalSteps) {
            // Mark current step as completed
            steps[currentStep - 1].classList.remove('active');
            steps[currentStep - 1].classList.add('completed');
            
            // Activate next step
            steps[currentStep].classList.add('active');
            currentStep++;
        } else {
            // Keep last step active and loop back
            clearInterval(stepInterval);
            
            // Optional: cycle through steps again if still loading
            setTimeout(() => {
                if (loadingDiv.style.display === 'block') {
                    steps.forEach(step => {
                        step.classList.remove('active', 'completed');
                    });
                    steps[0].classList.add('active');
                    currentStep = 1;
                    
                    // Restart animation
                    const restartInterval = setInterval(() => {
                        if (currentStep < totalSteps && loadingDiv.style.display === 'block') {
                            steps[currentStep - 1].classList.remove('active');
                            steps[currentStep - 1].classList.add('completed');
                            steps[currentStep].classList.add('active');
                            currentStep++;
                        } else {
                            clearInterval(restartInterval);
                        }
                    }, 3000);
                }
            }, 2000);
        }
    }, 3000); // 3 seconds per step
}

/**
 * Hide loading indicator
 */
function hideLoading() {
    loadingDiv.style.display = 'none';
    form.querySelector('button[type="submit"]').disabled = false;
}

/**
 * Show results section
 */
function showResults() {
    resultsDiv.classList.add('show');
    // Scroll to results smoothly
    setTimeout(() => {
        resultsDiv.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 100);
}

/**
 * Hide results section
 */
function hideResults() {
    resultsDiv.classList.remove('show');
}
