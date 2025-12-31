// DOM Elements
const chatMessages = document.getElementById('chatMessages');
const userInput = document.getElementById('userInput');
const sendButton = document.getElementById('sendButton');
const typingIndicator = document.getElementById('typingIndicator');
const configPanel = document.getElementById('configPanel');
const connectBtn = document.getElementById('connectBtn');
const toggleConfigBtn = document.getElementById('toggleConfigBtn');
const configStatus = document.getElementById('configStatus');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    loadCurrentConfig();
    loadMCPInfo();
    setupEventListeners();
    userInput.focus();
});

// Setup Event Listeners
function setupEventListeners() {
    sendButton.addEventListener('click', sendMessage);
    userInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
    
    connectBtn.addEventListener('click', updateMCPConfig);
    toggleConfigBtn.addEventListener('click', toggleConfigPanel);
}

// Toggle Configuration Panel
function toggleConfigPanel() {
    configPanel.classList.toggle('hidden');
    toggleConfigBtn.textContent = configPanel.classList.contains('hidden') 
        ? 'Show Config' 
        : 'Hide Config';
}

// Load Current Configuration
async function loadCurrentConfig() {
    try {
        const response = await fetch('/api/config');
        const config = await response.json();
        
        document.getElementById('serverPath').value = config.server;
        document.getElementById('dbPath').value = config.db;
        document.getElementById('modelName').value = config.model;
        document.getElementById('ollamaUrl').value = config.ollama_url;
        
    } catch (error) {
        console.error('Failed to load config:', error);
    }
}

// Update MCP Configuration
async function updateMCPConfig() {
    const newConfig = {
        server: document.getElementById('serverPath').value,
        db: document.getElementById('dbPath').value,
        model: document.getElementById('modelName').value,
        ollama_url: document.getElementById('ollamaUrl').value
    };
    
    connectBtn.disabled = true;
    connectBtn.textContent = 'Connecting...';
    
    // Update status to show connecting
    updateMCPStatusBox({ status: 'initializing', mcp_connected: false });
    
    try {
        const response = await fetch('/api/config', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(newConfig)
        });
        
        const data = await response.json();
        
        if (data.success) {
            // Reload MCP info
            await loadMCPInfo();
            // Immediately check status to update the display
            await checkStatus();
        } else {
            updateMCPStatusBox({ status: 'error', mcp_connected: false });
        }
        
    } catch (error) {
        updateMCPStatusBox({ status: 'error', mcp_connected: false });
    } finally {
        connectBtn.disabled = false;
        connectBtn.textContent = 'Connect to MCP';
    }
}

// Load MCP Information
async function loadMCPInfo() {
    try {
        const response = await fetch('/api/info');
        const data = await response.json();
        
        // Update capabilities
        const capabilitiesList = document.getElementById('capabilities');
        capabilitiesList.innerHTML = data.capabilities
            .map(cap => `<li>${cap}</li>`)
            .join('');
        
        // Update examples
        const examplesDiv = document.getElementById('examples');
        examplesDiv.innerHTML = data.example_questions
            .map(q => `<button class="example-btn" onclick="askExample('${q.replace(/'/g, "\\'")}')">${q}</button>`)
            .join('');
        
        // Update MCP info
        document.getElementById('mcp-server').textContent = data.mcp_server;
        document.getElementById('mcp-db').textContent = data.database;
        document.getElementById('mcp-model').textContent = data.model;
        
    } catch (error) {
        console.error('Failed to load MCP info:', error);
    }
}

// Ask Example Question
function askExample(question) {
    userInput.value = question;
    sendMessage();
}

// Send Message
async function sendMessage() {
    const message = userInput.value.trim();
    if (!message) return;
    
    // Add user message
    addMessage(message, 'user');
    userInput.value = '';
    
    // Disable input while processing
    setInputState(false);
    showTypingIndicator();
    
    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ message })
        });
        
        const data = await response.json();
        
        hideTypingIndicator();
        
        if (data.success) {
            addMessage(data.response, 'bot');
        } else {
            addMessage('Sorry, I encountered an error: ' + (data.error || 'Unknown error'), 'bot');
        }
        
    } catch (error) {
        hideTypingIndicator();
        
        // Check if it's a connection error
        if (error.message && error.message.includes('Failed to fetch')) {
            addMessage('⚠️ Lost connection to MCP server. Attempting to reconnect... Please try again in a moment.', 'bot');
        } else {
            addMessage('Sorry, I encountered an error. Please check the connection status and try again.', 'bot');
        }
        
        console.error('Error:', error);
        
        // Trigger immediate status check
        checkStatus();
    } finally {
        setInputState(true);
        userInput.focus();
    }
}

// Add Message to Chat
function addMessage(text, sender) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender}-message`;
    
    const avatar = document.createElement('div');
    avatar.className = `message-avatar ${sender}-avatar`;
    avatar.textContent = sender === 'user' ? '👤' : '🤖';
    
    const content = document.createElement('div');
    content.className = 'message-content';
    
    const messageText = document.createElement('div');
    messageText.className = 'message-text';
    
    // Format message with line breaks
    const paragraphs = text.split('\n').filter(p => p.trim());
    messageText.innerHTML = paragraphs.map(p => `<p>${escapeHtml(p)}</p>`).join('');
    
    content.appendChild(messageText);
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(content);
    
    chatMessages.appendChild(messageDiv);
    scrollToBottom();
}

// Helper Functions
function setInputState(enabled) {
    userInput.disabled = !enabled;
    sendButton.disabled = !enabled;
}

function showTypingIndicator() {
    typingIndicator.style.display = 'flex';
}

function hideTypingIndicator() {
    typingIndicator.style.display = 'none';
}

function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Update connection status display
function updateConnectionStatus(data) {
    const statusIndicator = document.getElementById('statusIndicator');
    const statusDot = document.getElementById('statusDot');
    const statusLabel = document.getElementById('statusLabel');
    const statusModel = document.getElementById('statusModel');
    
    if (data.status === 'ready' && data.mcp_connected) {
        statusIndicator.className = 'status-indicator connected';
        statusDot.style.background = '#48bb78';
        statusLabel.textContent = 'Connected';
        statusModel.textContent = data.model || 'gpt-4o-mini';
    } else if (data.status === 'disconnected') {
        statusIndicator.className = 'status-indicator disconnected';
        statusDot.style.background = '#f56565';
        statusLabel.textContent = 'Disconnected';
        statusModel.textContent = 'Reconnecting...';
    } else if (data.status === 'error') {
        statusIndicator.className = 'status-indicator error';
        statusDot.style.background = '#f56565';
        statusLabel.textContent = 'Error';
        statusModel.textContent = 'Check config';
    } else {
        statusIndicator.className = 'status-indicator initializing';
        statusDot.style.background = '#ed8936';
        statusLabel.textContent = 'Initializing';
        statusModel.textContent = '...';
    }
}

// Update MCP Status Box
function updateMCPStatusBox(data) {
    const mcpStatusBox = document.getElementById('mcpStatusBox');
    const mcpStatusDot = document.getElementById('mcpStatusDot');
    const mcpStatusText = document.getElementById('mcpStatusText');
    const mcpStatusDetails = document.getElementById('mcpStatusDetails');
    
    if (data.status === 'ready' && data.mcp_connected) {
        mcpStatusBox.className = 'mcp-status-box connected';
        mcpStatusDot.style.background = '#48bb78';
        mcpStatusText.innerHTML = '🟢 <strong>MCP Connected</strong>';
        mcpStatusDetails.innerHTML = `<small>Server: ${data.server || 'N/A'}<br>Database: ${data.database || 'N/A'}</small>`;
    } else if (data.status === 'disconnected') {
        mcpStatusBox.className = 'mcp-status-box disconnected';
        mcpStatusDot.style.background = '#f56565';
        mcpStatusText.innerHTML = '🔴 <strong>MCP Disconnected</strong>';
        mcpStatusDetails.innerHTML = '<small>Click "Connect to MCP" to reconnect</small>';
    } else if (data.status === 'error') {
        mcpStatusBox.className = 'mcp-status-box error';
        mcpStatusDot.style.background = '#f56565';
        mcpStatusText.innerHTML = '🔴 <strong>Connection Error</strong>';
        mcpStatusDetails.innerHTML = '<small>Please check your configuration</small>';
    } else {
        mcpStatusBox.className = 'mcp-status-box initializing';
        mcpStatusDot.style.background = '#ed8936';
        mcpStatusText.innerHTML = '🟡 <strong>Initializing...</strong>';
        mcpStatusDetails.innerHTML = '<small>Connecting to MCP server...</small>';
    }
}

// Check Status Periodically
async function checkStatus() {
    try {
        const response = await fetch('/api/status');
        const data = await response.json();
        updateConnectionStatus(data);
        updateMCPStatusBox(data);
        
        // Update MCP info display
        if (data.mcp_connected) {
            document.getElementById('mcp-server').textContent = data.server || '-';
            document.getElementById('mcp-db').textContent = data.database || '-';
            document.getElementById('mcp-model').textContent = data.model || '-';
        }
    } catch (error) {
        console.error('Status check failed:', error);
        updateConnectionStatus({ status: 'error', mcp_connected: false });
        updateMCPStatusBox({ status: 'error', mcp_connected: false });
    }
}

// Initial status check
checkStatus();

// Check status every 3 seconds for more responsive UI
setInterval(checkStatus, 3000);

// Load and display recent API calls
async function loadRecentCalls() {
    try {
        const response = await fetch('/api/calls');
        const data = await response.json();
        const callsContainer = document.getElementById('api-calls');
        
        if (data.calls && data.calls.length > 0) {
            callsContainer.innerHTML = data.calls.slice(0, 5).map(call => `
                <div class="api-call-item">
                    <div class="api-call-time">${call.timestamp}</div>
                    <div class="api-call-message">${escapeHtml(call.message.substring(0, 30))}${call.message.length > 30 ? '...' : ''}</div>
                    <div class="api-call-elapsed">${call.elapsed}</div>
                </div>
            `).join('');
        } else {
            callsContainer.innerHTML = '<p class="text-muted">No calls yet</p>';
        }
    } catch (error) {
        console.error('Failed to load API calls:', error);
    }
}

// Refresh API calls every 3 seconds
setInterval(loadRecentCalls, 3000);
loadRecentCalls(); // Initial load

