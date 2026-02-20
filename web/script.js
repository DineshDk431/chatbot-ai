// Web Matrimonial Chat JavaScript
class MatrimonialChatApp {
    constructor() {
        this.websocket = null;
        this.currentUser = null;
        this.onlineUsers = new Map();
        this.currentChatPartner = null;
        this.messages = new Map(); // Store messages by conversation
        this.conversationHistory = []; // Store conversation history
        this.isConnected = false;

        this.init();
    }

    init() {
        this.setupEventListeners();
        this.showScreen('registrationScreen');
        // Don't connect WebSocket until user registers
        // this.connectWebSocket(); // Moved to handleRegistration
    }

    setupEventListeners() {
        // Registration form
        document.getElementById('registrationForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.handleRegistration();
        });

        // Message input
        document.getElementById('messageInput').addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });

        // Message input for engagement calculation and live AI suggestions (debounced)
        document.getElementById('messageInput').addEventListener('input', (e) => {
            const text = e.target.value;
            this.calculateEngagementPreview(text);
            this.requestAISuggestionsDebounced(text);
        });

        // Send button
        document.getElementById('sendBtn').addEventListener('click', () => {
            this.sendMessage();
        });

        // Close AI suggestions
        document.getElementById('closeSuggestions').addEventListener('click', () => {
            this.hideAISuggestions();
        });

        // Logout button
        document.getElementById('logoutBtn').addEventListener('click', () => {
            this.logout();
        });

        // Profile editing - click on user avatar
        document.addEventListener('click', (e) => {
            if (e.target.closest('.user-avatar') || e.target.closest('.user-info')) {
                this.openProfileEditor();
            }
        });
    }

    async connectWebSocket() {
        const ports = [8765, 8766, 8767, 8768, 8769];
        let connected = false;

        for (const port of ports) {
            try {
                console.log(`Trying to connect to ws://localhost:${port}`);
                this.websocket = new WebSocket(`ws://localhost:${port}`);

                // Wait for connection
                await new Promise((resolve, reject) => {
                    const timeout = setTimeout(() => reject(new Error('Timeout')), 3000);
                    
                    this.websocket.onopen = () => {
                        clearTimeout(timeout);
                        console.log('✅ Connected to matrimonial server');
                        this.isConnected = true;
                        connected = true;
                        resolve();
                    };

                    this.websocket.onerror = (error) => {
                        clearTimeout(timeout);
                        console.error('WebSocket error:', error);
                        reject(error);
                    };
                });

                // Set up message handlers after successful connection
                this.websocket.onmessage = (event) => {
                    this.handleWebSocketMessage(JSON.parse(event.data));
                };

                this.websocket.onclose = () => {
                    console.log('❌ Disconnected from server');
                    this.isConnected = false;
                    this.showNotification('Connection lost. Please refresh the page.', 'error');
                };

                break; // Successfully connected

            } catch (error) {
                console.log(`Failed to connect to port ${port}:`, error);
                if (port === ports[ports.length - 1]) {
                    // Last port failed
                    this.showConnectionError();
                    console.error('❌ All connection attempts failed. Please start the server with: python start_web_matrimonial.py');
                }
            }
        }

        if (!connected) {
            this.showConnectionError();
        }
    }
    
    showConnectionError() {
        // Show error message on loading screen
        const loadingScreen = document.getElementById('loadingScreen');
        if (loadingScreen) {
            loadingScreen.innerHTML = `
                <div class="loading-content" style="text-align: center; padding: 40px;">
                    <div style="font-size: 60px; margin-bottom: 20px;">⚠️</div>
                    <h2 style="color: #f44336; margin-bottom: 20px;">Connection Failed</h2>
                    <p style="color: #666; margin-bottom: 30px;">Could not connect to the server.</p>
                    <div style="background: #f5f5f5; padding: 20px; border-radius: 12px; margin-bottom: 20px;">
                        <p style="font-weight: 600; margin-bottom: 10px;">Please make sure:</p>
                        <ul style="text-align: left; display: inline-block; color: #666;">
                            <li>Server is running: <code>python start_web_matrimonial.py</code></li>
                            <li>You see: "✅ WebSocket server running on ws://localhost:8765"</li>
                            <li>Firewall is not blocking ports 8080 or 8765</li>
                        </ul>
                    </div>
                    <button onclick="location.reload()" style="
                        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                        color: white;
                        border: none;
                        padding: 14px 32px;
                        border-radius: 8px;
                        font-size: 16px;
                        font-weight: 600;
                        cursor: pointer;
                        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
                    ">
                        🔄 Retry Connection
                    </button>
                </div>
            `;
            loadingScreen.classList.add('active');
        }
    }

    handleWebSocketMessage(data) {
        console.log('Received message:', data);

        switch (data.type) {
            case 'registration_success':
                this.handleRegistrationSuccess(data);
                break;
            case 'online_users':
                this.updateOnlineUsers(data.users);
                break;
            case 'user_status':
                this.handleUserStatus(data);
                break;
            case 'message':
                this.handleIncomingMessage(data);
                break;
            case 'message_sent':
                this.handleMessageSent(data);
                break;
            case 'ai_suggestions':
                this.handleAISuggestions(data);
                break;
            case 'conversation_history':
                this.handleConversationHistory(data);
                break;
            case 'conversation_messages':
                this.handleConversationMessages(data);
                break;
            case 'profile_updated':
                this.handleProfileUpdated(data);
                break;
            case 'message_edited':
                this.handleMessageEdited(data);
                break;
            case 'message_deleted':
                this.handleMessageDeleted(data);
                break;
            case 'error':
                this.showNotification(data.message, 'error');
                break;
        }
    }

    async handleRegistration() {
        const formData = new FormData(document.getElementById('registrationForm'));
        const username = formData.get('username');
        const userId = formData.get('userId');

        if (!username || !userId) {
            this.showNotification('Please enter both name and user ID', 'error');
            return;
        }

        // Show notification
        this.showNotification('Connecting to server...', 'info');

        // Connect to WebSocket first
        if (!this.websocket || this.websocket.readyState !== WebSocket.OPEN) {
            await this.connectWebSocket();
        }

        // Check if connected
        if (!this.isConnected) {
            this.showNotification('Could not connect to server. Please make sure server is running.', 'error');
            return;
        }

        // Simulate backend profile loading based on user ID
        const profileData = this.loadProfileFromBackend(userId, username);

        const userData = {
            type: 'register',
            username: profileData.username,
            user_id: userId,
            age: profileData.age,
            location: profileData.location,
            profession: profileData.profession,
            education: profileData.education,
            interests: profileData.interests,
            looking_for: profileData.looking_for,
            family_type: profileData.family_type,
            bio: profileData.bio
        };

        // Send registration immediately after connection
        if (this.websocket && this.websocket.readyState === WebSocket.OPEN) {
            this.showNotification('Registering your profile...', 'info');
            this.websocket.send(JSON.stringify(userData));
        } else {
            this.showNotification('Connection lost. Please try again.', 'error');
        }
    }

    loadProfileFromBackend(userId, username) {
        /**
         * Simulate backend profile loading
         * In a real application, this would make an API call to your backend
         * to fetch user profile data based on the user ID
         */

        // Sample profiles based on user ID patterns
        const sampleProfiles = {
            // Male profiles
            'M001': {
                username: username,
                age: 28,
                location: 'Mumbai',
                profession: 'Software Engineer',
                education: 'Post Graduate',
                interests: ['technology', 'traveling', 'reading', 'music'],
                looking_for: 'bride',
                family_type: 'Nuclear',
                bio: 'Tech professional looking for a life partner who shares similar values and interests.'
            },
            'M002': {
                username: username,
                age: 30,
                location: 'Delhi',
                profession: 'Doctor',
                education: 'Professional',
                interests: ['healthcare', 'sports', 'cooking', 'movies'],
                looking_for: 'bride',
                family_type: 'Joint',
                bio: 'Medical professional with strong family values seeking a caring and understanding partner.'
            },
            'M003': {
                username: username,
                age: 26,
                location: 'Bangalore',
                profession: 'Business Analyst',
                education: 'Graduate',
                interests: ['business', 'fitness', 'photography', 'travel'],
                looking_for: 'bride',
                family_type: 'Nuclear',
                bio: 'Ambitious professional looking for someone to share life\'s journey with.'
            },
            // Female profiles
            'F001': {
                username: username,
                age: 25,
                location: 'Chennai',
                profession: 'Teacher',
                education: 'Post Graduate',
                interests: ['education', 'classical music', 'cooking', 'reading'],
                looking_for: 'groom',
                family_type: 'Joint',
                bio: 'Educator with traditional values looking for a respectful and caring life partner.'
            },
            'F002': {
                username: username,
                age: 27,
                location: 'Pune',
                profession: 'Marketing Manager',
                education: 'Post Graduate',
                interests: ['marketing', 'dancing', 'traveling', 'fashion'],
                looking_for: 'groom',
                family_type: 'Nuclear',
                bio: 'Creative professional seeking a partner who appreciates both career and family.'
            },
            'F003': {
                username: username,
                age: 24,
                location: 'Hyderabad',
                profession: 'Graphic Designer',
                education: 'Graduate',
                interests: ['design', 'art', 'music', 'nature'],
                looking_for: 'groom',
                family_type: 'Extended',
                bio: 'Creative soul looking for someone who appreciates art and has a good sense of humor.'
            }
        };

        // Return profile based on user ID, or generate a default one
        if (sampleProfiles[userId]) {
            console.log(`✓ Loaded profile for user ID: ${userId}`);
            return sampleProfiles[userId];
        } else {
            // Generate a default profile based on user ID pattern
            const isFemaleid = userId.toLowerCase().startsWith('f');
            const defaultProfile = {
                username: username,
                age: 25 + Math.floor(Math.random() * 8), // 25-32
                location: ['Mumbai', 'Delhi', 'Bangalore', 'Chennai', 'Pune'][Math.floor(Math.random() * 5)],
                profession: isFemaleid ?
                    ['Teacher', 'Software Engineer', 'Doctor', 'Designer', 'Manager'][Math.floor(Math.random() * 5)] :
                    ['Engineer', 'Doctor', 'Manager', 'Consultant', 'Analyst'][Math.floor(Math.random() * 5)],
                education: ['Graduate', 'Post Graduate', 'Professional'][Math.floor(Math.random() * 3)],
                interests: ['reading', 'traveling', 'music', 'cooking', 'sports'].slice(0, 3 + Math.floor(Math.random() * 2)),
                looking_for: isFemaleid ? 'groom' : 'bride',
                family_type: ['Nuclear', 'Joint', 'Extended'][Math.floor(Math.random() * 3)],
                bio: `Professional looking for a compatible life partner with similar values and interests.`
            };

            console.log(`✓ Generated default profile for user ID: ${userId}`);
            return defaultProfile;
        }
    }

    handleRegistrationSuccess(data) {
        this.currentUser = data.user_profile;
        this.showScreen('chatScreen');
        this.updateCurrentUserInfo();
        this.showNotification(`Welcome ${this.currentUser.username}! 💑`, 'success');
    }

    updateCurrentUserInfo() {
        document.getElementById('currentUserName').textContent = this.currentUser.username;
        document.getElementById('currentUserStatus').textContent = 'Online';
    }

    updateOnlineUsers(users) {
        this.onlineUsers.clear();
        users.forEach(user => {
            this.onlineUsers.set(user.user_id, user);
        });

        this.renderOnlineUsers();
        document.getElementById('onlineCount').textContent = users.length;
    }

    renderOnlineUsers() {
        const usersList = document.getElementById('usersList');
        usersList.innerHTML = '';

        if (this.onlineUsers.size === 0) {
            usersList.innerHTML = `
                <div class="no-users">
                    <p>No other users online</p>
                    <p>Invite friends to join! 💕</p>
                </div>
            `;
            return;
        }

        this.onlineUsers.forEach(user => {
            const userElement = this.createUserElement(user);
            usersList.appendChild(userElement);
        });
    }

    createUserElement(user) {
        const userDiv = document.createElement('div');
        userDiv.className = 'user-item';
        userDiv.dataset.userId = user.user_id;

        const compatibilityScore = user.compatibility_score || 0.5;
        const compatibilityPercentage = Math.round(compatibilityScore * 100);

        userDiv.innerHTML = `
            <div class="user-item-header">
                <h5>${user.username}</h5>
                <div class="compatibility-badge">
                    <i class="fas fa-heart"></i>
                    ${compatibilityPercentage}%
                </div>
            </div>
            <div class="user-details">
                ${user.age} years, ${user.location}
                ${user.profession ? `• ${user.profession}` : ''}
            </div>
            ${user.interests && user.interests.length > 0 ?
                `<div class="user-interests">
                    <i class="fas fa-tags"></i> ${user.interests.slice(0, 3).join(', ')}
                </div>` : ''
            }
        `;

        userDiv.addEventListener('click', () => {
            this.selectChatPartner(user);
        });

        return userDiv;
    }

    selectChatPartner(user) {
        // Update UI
        document.querySelectorAll('.user-item').forEach(item => {
            item.classList.remove('active');
        });
        document.querySelector(`[data-user-id="${user.user_id}"]`).classList.add('active');

        this.currentChatPartner = user;
        this.updateChatHeader(user);
        this.enableMessageInput();

        // Load conversation history from server
        this.requestConversationHistory(user.user_id);

        // Also load from local storage as fallback
        this.loadConversationHistory(user.user_id);
    }

    updateChatHeader(user) {
        document.getElementById('chatPartnerName').textContent = user.username;
        document.getElementById('chatPartnerStatus').textContent =
            `${user.age} years, ${user.location} • ${user.profession || 'Professional'}`;

        const compatibilityScore = user.compatibility_score || 0.5;
        const compatibilityPercentage = Math.round(compatibilityScore * 100);
        document.getElementById('compatibilityScore').textContent = `${compatibilityPercentage}%`;
    }

    enableMessageInput() {
        document.getElementById('messageInput').disabled = false;
        document.getElementById('sendBtn').disabled = false;
        document.getElementById('messageInput').placeholder =
            `Type a message to ${this.currentChatPartner.username}...`;

        // Hide welcome message
        const welcomeMessage = document.querySelector('.welcome-message');
        if (welcomeMessage) {
            welcomeMessage.style.display = 'none';
        }
    }

    loadConversationHistory(partnerId) {
        const conversationKey = this.getConversationKey(this.currentUser.user_id, partnerId);
        const messages = this.messages.get(conversationKey) || [];

        this.renderMessages(messages);
    }

    getConversationKey(userId1, userId2) {
        return [userId1, userId2].sort().join('_');
    }

    // Collect recent messages (last N) to provide as lightweight context
    getRecentConversationContext(partnerId, numMessages = 6) {
        const conversationKey = this.getConversationKey(this.currentUser.user_id, partnerId);
        const history = this.messages.get(conversationKey) || [];
        const recent = history.slice(-numMessages).map(m => ({
            sender_id: m.senderId,
            sender_name: m.senderName,
            type: m.type,
            content: m.content,
            timestamp: m.timestamp instanceof Date ? m.timestamp.toISOString() : m.timestamp
        }));
        return {
            conversation_key: conversationKey,
            recent_messages: recent
        };
    }

    // Build a compact rolling summary to guide suggestions
    buildConversationSummary(partnerId) {
        const ctx = this.getRecentConversationContext(partnerId, 12);
        const texts = ctx.recent_messages.map(m => `${m.type === 'sent' ? 'You' : 'Partner'}: ${m.content}`);
        const combined = texts.join(' | ');
        // Trim to a sensible length for transport
        return combined.length > 600 ? combined.slice(-600) : combined;
    }

    // Lightweight intent/keyword extraction for on-device hinting
    analyzeTextIntent(text) {
        const lc = text.toLowerCase();
        const intents = [];
        if (/[?¿]$/.test(lc) || lc.includes('?')) intents.push('question');
        if (/(sorry|apolog|mistake)/.test(lc)) intents.push('apology');
        if (/(plan|meet|call|date|tomorrow|today|weekend)/.test(lc)) intents.push('planning');
        if (/(music|movie|book|travel|food|sport|family|career|goals|values)/.test(lc)) intents.push('interests');
        if (/(work|engineer|doctor|study|student|degree|college)/.test(lc)) intents.push('profile');
        const keywords = lc
            .replace(/[^a-z0-9\s]/g, ' ')
            .split(/\s+/)
            .filter(w => w && w.length > 2)
            .slice(0, 20);
        return { intents, keywords };
    }

    // Debounced AI suggestion requester
    requestAISuggestionsDebounced(text) {
        clearTimeout(this._suggestionsTimer);
        // Avoid spamming on very short inputs
        if (!text || text.trim().length < 2) return;
        this._suggestionsTimer = setTimeout(() => {
            this.requestAISuggestions(text);
        }, 450);
    }

    requestAISuggestions(currentText) {
        if (!this.currentChatPartner || !this.websocket || this.websocket.readyState !== WebSocket.OPEN) return;
        const partnerId = this.currentChatPartner.user_id;
        const context = this.getRecentConversationContext(partnerId, 10);
        const summary = this.buildConversationSummary(partnerId);
        const nlpHints = this.analyzeTextIntent(currentText);
        const payload = {
            type: 'get_suggestions',
            partner_id: partnerId,
            draft_text: currentText,
            context,
            summary,
            nlp_hints: nlpHints,
            user_profile: this.currentUser,
            partner_profile: this.currentChatPartner
        };
        this.websocket.send(JSON.stringify(payload));
    }

    sendMessage() {
        const messageInput = document.getElementById('messageInput');
        const content = messageInput.value.trim();

        if (!content || !this.currentChatPartner) return;

        // Capture recent context to help server generate better AI suggestions
        const recentContext = this.getRecentConversationContext(this.currentChatPartner.user_id, 6);

        const messageData = {
            type: 'send_message',
            receiver_id: this.currentChatPartner.user_id,
            content: content,
            context: recentContext
        };

        if (this.websocket && this.websocket.readyState === WebSocket.OPEN) {
            // Preserve last sent content for rendering when server acks
            this.lastSentContent = content;
            this.websocket.send(JSON.stringify(messageData));
            messageInput.value = '';
            this.updateEngagementIndicator('--');

            // Show typing indicator
            this.showTypingIndicator();

            // Also request AI suggestions for follow-ups based on the just-sent text
            this.requestAISuggestions(content);
        } else {
            this.showNotification('Not connected to server', 'error');
        }
    }

    handleIncomingMessage(data) {
        const message = {
            id: data.message_id,
            senderId: data.sender_id,
            senderName: data.sender_name,
            content: data.content,
            timestamp: new Date(data.timestamp),
            engagementScore: data.engagement_score,
            sentimentScore: data.sentiment_score,
            type: 'received'
        };

        this.addMessageToConversation(data.sender_id, message);

        if (this.currentChatPartner && this.currentChatPartner.user_id === data.sender_id) {
            this.renderMessage(message);
            this.scrollToBottom();
        }

        // Show notification if not current chat
        if (!this.currentChatPartner || this.currentChatPartner.user_id !== data.sender_id) {
            this.showNotification(`New message from ${data.sender_name}`, 'info');
        }
    }

    handleMessageSent(data) {
        const message = {
            id: data.message_id,
            senderId: this.currentUser.user_id,
            senderName: this.currentUser.username,
            // Prefer server echoed content, fallback to cached last sent content
            content: (data.content && String(data.content)) || this.lastSentContent || '[Message sent]',
            timestamp: new Date(data.timestamp),
            engagementScore: data.engagement_score,
            sentimentScore: data.sentiment_score,
            type: 'sent'
        };

        this.addMessageToConversation(this.currentChatPartner.user_id, message);
        this.renderMessage(message);
        this.scrollToBottom();
        this.hideTypingIndicator();
        this.lastSentContent = null;

        // Update engagement indicator
        this.updateEngagementIndicator(data.engagement_score);
    }

    handleAISuggestions(data) {
        console.log('AI Suggestions received:', data);
        this.showAISuggestions(data);

        // Show notification for low engagement
        if (data.engagement_score < 0.4) {
            this.showNotification('💡 AI detected low engagement - check suggestions!', 'info');
        }
    }

    handleConversationHistory(data) {
        console.log('Conversation history received:', data);
        this.conversationHistory = data.conversations || [];
        this.updateConversationsList();

        if (this.conversationHistory.length > 0) {
            this.showNotification(`📜 Loaded ${this.conversationHistory.length} conversation histories`, 'info');
        }
    }

    handleConversationMessages(data) {
        console.log('Conversation messages received:', data);

        if (this.currentChatPartner && this.currentChatPartner.user_id === data.partner_id) {
            // Load messages for current chat
            this.loadMessagesFromHistory(data.messages);
        }
    }

    handleProfileUpdated(data) {
        console.log('Profile updated:', data);
        this.currentUser = data.user_profile;
        this.updateCurrentUserInfo();
        this.showNotification('✅ Profile updated successfully!', 'success');
    }

    showAISuggestions(data) {
        const panel = document.getElementById('aiSuggestionsPanel');
        const suggestionsList = document.getElementById('suggestionsList');

        suggestionsList.innerHTML = '';

        if (data.engagement_score < 0.4) {
            const warningDiv = document.createElement('div');
            warningDiv.className = 'engagement-warning';
            warningDiv.innerHTML = `
                <div style="background: rgba(244, 67, 54, 0.1); padding: 12px; border-radius: 8px; margin-bottom: 12px; border-left: 4px solid #f44336;">
                    <strong>⚠️ Low Engagement Detected</strong><br>
                    <small>AI suggests these responses to improve conversation flow:</small>
                </div>
            `;
            suggestionsList.appendChild(warningDiv);
        }

        data.suggestions.forEach((suggestion, index) => {
            const suggestionElement = this.createSuggestionElement(suggestion, index, data);
            suggestionsList.appendChild(suggestionElement);
        });

        panel.classList.add('active');

        // Auto-hide after 30 seconds
        setTimeout(() => {
            if (panel.classList.contains('active')) {
                this.hideAISuggestions();
            }
        }, 30000);
    }

    createSuggestionElement(suggestion, index, sourceData) {
        const suggestionDiv = document.createElement('div');
        suggestionDiv.className = 'suggestion-item';

        const toneClass = `tone-${suggestion.tone}`;
        const engagementPercentage = Math.round(suggestion.engagement_potential * 100);

        suggestionDiv.innerHTML = `
            <div class="suggestion-text">${suggestion.text}</div>
            <div class="suggestion-meta">
                <span>${suggestion.reasoning}</span>
                <div class="suggestion-badges">
                    <span class="suggestion-badge ${toneClass}">${suggestion.tone}</span>
                    <span class="suggestion-badge" style="background: rgba(76, 175, 80, 0.2); color: #4caf50;">
                        ${engagementPercentage}% engagement
                    </span>
                    <button class="suggestion-vote up" title="Helpful" aria-label="Helpful">👍</button>
                    <button class="suggestion-vote down" title="Not helpful" aria-label="Not helpful">👎</button>
                </div>
            </div>
        `;

        suggestionDiv.addEventListener('click', () => {
            this.useSuggestion(suggestion.text);
        });
        suggestionDiv.querySelector('.suggestion-vote.up').addEventListener('click', (e) => {
            e.stopPropagation();
            this.sendSuggestionFeedback('up', suggestion, sourceData);
        });
        suggestionDiv.querySelector('.suggestion-vote.down').addEventListener('click', (e) => {
            e.stopPropagation();
            this.sendSuggestionFeedback('down', suggestion, sourceData);
        });

        return suggestionDiv;
    }

    sendSuggestionFeedback(verdict, suggestion, sourceData) {
        if (!this.websocket || this.websocket.readyState !== WebSocket.OPEN) return;
        const partnerId = this.currentChatPartner?.user_id;
        if (!partnerId) return;
        const payload = {
            type: 'suggestion_feedback',
            partner_id: partnerId,
            suggestion_id: suggestion.id || `s-${Date.now()}`,
            suggestion_text: suggestion.text,
            verdict: verdict
        };
        this.websocket.send(JSON.stringify(payload));
        this.showNotification(verdict === 'up' ? 'Thanks for the feedback!' : 'Feedback noted.', 'info');
    }

    useSuggestion(suggestionText) {
        document.getElementById('messageInput').value = suggestionText;
        this.hideAISuggestions();
        this.calculateEngagementPreview(suggestionText);
        document.getElementById('messageInput').focus();

        this.showNotification('AI suggestion applied! 🤖', 'success');
    }

    hideAISuggestions() {
        document.getElementById('aiSuggestionsPanel').classList.remove('active');
    }

    addMessageToConversation(partnerId, message) {
        const conversationKey = this.getConversationKey(this.currentUser.user_id, partnerId);

        if (!this.messages.has(conversationKey)) {
            this.messages.set(conversationKey, []);
        }

        this.messages.get(conversationKey).push(message);
    }

    renderMessages(messages) {
        const container = document.getElementById('messagesContainer');
        container.innerHTML = '';

        messages.forEach(message => {
            this.renderMessage(message);
        });

        this.scrollToBottom();
    }

    renderMessage(message) {
        const container = document.getElementById('messagesContainer');
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${message.type}`;
        messageDiv.setAttribute('data-message-id', message.id || Date.now());

        const engagementClass = this.getEngagementClass(message.engagementScore);
        const engagementPercentage = Math.round(message.engagementScore * 100);

        // Determine if this is the current user's message
        const isOwnMessage = message.type === 'sent' || (message.senderId === this.currentUser?.user_id);
        const senderName = isOwnMessage
            ? this.currentUser?.username || 'You'
            : (message.senderName || this.currentChatPartner?.username || 'Partner');

        // Message actions (only for own messages)
        const messageActions = isOwnMessage ? `
            <div class="message-actions">
                <button class="action-btn edit-btn" onclick="app.editMessage('${message.id || Date.now()}')">
                    <i class="fas fa-edit"></i>
                </button>
                <button class="action-btn delete-btn" onclick="app.deleteMessage('${message.id || Date.now()}')">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
        ` : `
            <div class="message-actions">
                <button class="action-btn reply-btn" onclick="app.replyToMessage('${message.id || Date.now()}', '${message.content.replace(/'/g, "\\'")}')">
                    <i class="fas fa-reply"></i>
                </button>
            </div>
        `;

        messageDiv.innerHTML = `
            <div class="message-avatar">
                <i class="fas fa-user"></i>
                <span class="sender-name">${senderName}</span>
            </div>
            <div class="message-content">
                <div class="message-text" id="text-${message.id || Date.now()}">${message.content}</div>
                <div class="message-meta">
                    <span>${this.formatTime(message.timestamp)}</span>
                    <span class="engagement-badge ${engagementClass}">
                        <i class="fas fa-chart-line"></i>
                        ${engagementPercentage}%
                    </span>
                </div>
                ${messageActions}
            </div>
        `;

        container.appendChild(messageDiv);

        // Show message with animation
        setTimeout(() => {
            messageDiv.classList.add('message-visible');
        }, 100);
    }

    getEngagementClass(score) {
        if (score >= 0.7) return 'engagement-high';
        if (score >= 0.4) return 'engagement-medium';
        return 'engagement-low';
    }

    formatTime(date) {
        return date.toLocaleTimeString('en-US', {
            hour: '2-digit',
            minute: '2-digit',
            hour12: false
        });
    }

    scrollToBottom() {
        const container = document.getElementById('messagesContainer');
        container.scrollTop = container.scrollHeight;
    }

    calculateEngagementPreview(text) {
        if (!text.trim()) {
            this.updateEngagementIndicator('--');
            return;
        }

        // Simple engagement calculation (matches server logic)
        let score = 0.5;
        const wordCount = text.split(' ').length;

        if (wordCount > 25) score += 0.25;
        else if (wordCount > 15) score += 0.15;
        else if (wordCount > 8) score += 0.1;
        else if (wordCount < 3) score -= 0.3;

        const questionCount = (text.match(/\?/g) || []).length;
        score += Math.min(questionCount * 0.15, 0.3);

        const personalWords = ['i', 'me', 'my', 'myself', 'you', 'your', 'we', 'us', 'our'];
        const personalCount = text.toLowerCase().split(' ')
            .filter(word => personalWords.includes(word)).length;
        score += Math.min(personalCount * 0.05, 0.2);

        const matrimonialKeywords = ['family', 'future', 'dreams', 'goals', 'values', 'traditions'];
        const matrimonialCount = matrimonialKeywords
            .filter(keyword => text.toLowerCase().includes(keyword)).length;
        score += matrimonialCount * 0.1;

        score = Math.min(Math.max(score, 0.0), 1.0);
        this.updateEngagementIndicator(score);
    }

    updateEngagementIndicator(score) {
        const indicator = document.getElementById('engagementScore');

        if (score === '--') {
            indicator.textContent = '--';
            indicator.className = '';
            return;
        }

        const percentage = Math.round(score * 100);
        indicator.textContent = `${percentage}%`;

        const engagementClass = this.getEngagementClass(score);
        indicator.className = engagementClass;
    }

    showTypingIndicator() {
        document.getElementById('typingIndicator').style.display = 'flex';
    }

    hideTypingIndicator() {
        document.getElementById('typingIndicator').style.display = 'none';
    }

    handleUserStatus(data) {
        if (data.status === 'online') {
            if (data.user_profile) {
                this.onlineUsers.set(data.user_id, data.user_profile);
                this.renderOnlineUsers();
                this.showNotification(`${data.username} came online 💚`, 'info');
            }
        } else if (data.status === 'offline') {
            this.onlineUsers.delete(data.user_id);
            this.renderOnlineUsers();

            if (this.currentChatPartner && this.currentChatPartner.user_id === data.user_id) {
                document.getElementById('chatPartnerStatus').textContent += ' (Offline)';
            }
        }

        document.getElementById('onlineCount').textContent = this.onlineUsers.size;
    }

    showScreen(screenId) {
        document.querySelectorAll('.screen').forEach(screen => {
            screen.classList.remove('active');
        });
        document.getElementById(screenId).classList.add('active');
    }

    showNotification(message, type = 'info') {
        const toast = document.getElementById('notificationToast');
        const messageElement = document.getElementById('toastMessage');

        messageElement.textContent = message;

        // Update toast styling based on type
        toast.className = `notification-toast ${type}`;

        toast.classList.add('show');

        setTimeout(() => {
            toast.classList.remove('show');
        }, 4000);
    }

    logout() {
        if (this.websocket) {
            this.websocket.close();
        }

        this.currentUser = null;
        this.currentChatPartner = null;
        this.onlineUsers.clear();
        this.messages.clear();

        this.showScreen('registrationScreen');
        this.showNotification('Logged out successfully', 'info');

        // Reset form
        document.getElementById('registrationForm').reset();

        // Reconnect WebSocket
        setTimeout(() => {
            this.connectWebSocket();
        }, 1000);
    }

    updateConversationsList() {
        // Add conversation history to sidebar if needed
        // This could be implemented as a separate conversations panel
        console.log('Updating conversations list with', this.conversationHistory.length, 'conversations');
    }

    loadMessagesFromHistory(messages) {
        if (!messages || messages.length === 0) return;

        const container = document.getElementById('messagesContainer');
        container.innerHTML = '';

        messages.forEach(msgData => {
            const message = {
                id: msgData.message_id,
                senderId: msgData.sender_id,
                senderName: msgData.sender_id === this.currentUser.user_id ? this.currentUser.username : this.currentChatPartner.username,
                content: msgData.content,
                timestamp: new Date(msgData.timestamp),
                engagementScore: msgData.analysis?.engagement_score || 0.5,
                sentimentScore: msgData.analysis?.sentiment_score || 0.5,
                type: msgData.sender_id === this.currentUser.user_id ? 'sent' : 'received'
            };

            this.renderMessage(message);
        });

        this.scrollToBottom();
        this.showNotification(`📜 Loaded ${messages.length} previous messages`, 'info');
    }

    requestConversationHistory(partnerId) {
        if (this.websocket && this.websocket.readyState === WebSocket.OPEN) {
            this.websocket.send(JSON.stringify({
                type: 'get_conversation',
                partner_id: partnerId
            }));
        }
    }

    openProfileEditor() {
        // Create profile editor modal
        const modal = document.createElement('div');
        modal.className = 'profile-editor-modal';
        modal.innerHTML = `
            <div class="modal-content">
                <div class="modal-header">
                    <h3>Edit Profile</h3>
                    <button class="close-modal">&times;</button>
                </div>
                <form id="profileEditForm" class="profile-edit-form">
                    <div class="form-group">
                        <label>Name</label>
                        <input type="text" name="username" value="${this.currentUser.username}" required>
                    </div>
                    <div class="form-group">
                        <label>Age</label>
                        <input type="number" name="age" value="${this.currentUser.age}" min="18" max="60" required>
                    </div>
                    <div class="form-group">
                        <label>Location</label>
                        <input type="text" name="location" value="${this.currentUser.location}" required>
                    </div>
                    <div class="form-group">
                        <label>Profession</label>
                        <input type="text" name="profession" value="${this.currentUser.profession}" required>
                    </div>
                    <div class="form-group">
                        <label>Interests (comma-separated)</label>
                        <input type="text" name="interests" value="${this.currentUser.interests.join(', ')}" placeholder="reading, traveling, music">
                    </div>
                    <div class="form-group">
                        <label>Bio</label>
                        <textarea name="bio" rows="3">${this.currentUser.bio || ''}</textarea>
                    </div>
                    <div class="form-actions">
                        <button type="submit" class="btn-primary">Update Profile</button>
                        <button type="button" class="btn-secondary cancel-edit">Cancel</button>
                    </div>
                </form>
            </div>
        `;

        document.body.appendChild(modal);

        // Handle form submission
        document.getElementById('profileEditForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.submitProfileUpdate(new FormData(e.target));
            document.body.removeChild(modal);
        });

        // Handle close buttons
        modal.querySelector('.close-modal').addEventListener('click', () => {
            document.body.removeChild(modal);
        });

        modal.querySelector('.cancel-edit').addEventListener('click', () => {
            document.body.removeChild(modal);
        });

        // Close on background click
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                document.body.removeChild(modal);
            }
        });
    }

    submitProfileUpdate(formData) {
        const profileData = {
            username: formData.get('username'),
            age: parseInt(formData.get('age')),
            location: formData.get('location'),
            profession: formData.get('profession'),
            interests: formData.get('interests').split(',').map(i => i.trim()).filter(i => i),
            bio: formData.get('bio')
        };

        if (this.websocket && this.websocket.readyState === WebSocket.OPEN) {
            this.websocket.send(JSON.stringify({
                type: 'update_profile',
                profile_data: profileData
            }));

            this.showNotification('Updating profile...', 'info');
        }
    }

    // Message Management Functions
    replyToMessage(messageId, originalText) {
        const messageInput = document.getElementById('messageInput');
        const truncated = originalText.length > 50 ? originalText.substring(0, 50) + '...' : originalText;
        const replyPrefix = 'Replying to: "' + truncated + '"\n\n';
        messageInput.value = replyPrefix;
        messageInput.focus();
        messageInput.scrollIntoView({ behavior: 'smooth' });
    }

    editMessage(messageId) {
        const messageTextElement = document.getElementById(`text-${messageId}`);
        if (!messageTextElement) return;

        const currentText = messageTextElement.textContent;
        const messageDiv = messageTextElement.closest('.message');

        // Create edit input
        const editInput = document.createElement('textarea');
        editInput.className = 'edit-message-input';
        editInput.value = currentText;
        editInput.rows = 3;

        // Create edit controls
        const editControls = document.createElement('div');
        editControls.className = 'edit-controls';
        editControls.innerHTML = `
            <button class="btn-save" onclick="app.saveMessageEdit('${messageId}', this)">
                <i class="fas fa-check"></i> Save
            </button>
            <button class="btn-cancel" onclick="app.cancelMessageEdit('${messageId}', '${currentText.replace(/'/g, "\\'")}', this)">
                <i class="fas fa-times"></i> Cancel
            </button>
        `;

        // Replace message text with edit input
        messageTextElement.style.display = 'none';
        messageTextElement.parentNode.insertBefore(editInput, messageTextElement.nextSibling);
        messageTextElement.parentNode.insertBefore(editControls, editInput.nextSibling);

        editInput.focus();
        editInput.select();
    }

    saveMessageEdit(messageId, buttonElement) {
        const editInput = buttonElement.closest('.message').querySelector('.edit-message-input');
        const messageTextElement = document.getElementById(`text-${messageId}`);
        const newText = editInput.value.trim();

        if (!newText) {
            alert('Message cannot be empty!');
            return;
        }

        // Send edit request to server
        if (this.websocket && this.websocket.readyState === WebSocket.OPEN) {
            this.websocket.send(JSON.stringify({
                type: 'edit_message',
                message_id: messageId,
                new_content: newText,
                sender_id: this.currentUser.user_id,
                receiver_id: this.currentChatPartner.user_id
            }));
        }

        // Update UI immediately
        messageTextElement.textContent = newText + ' (edited)';
        messageTextElement.style.display = 'block';

        // Remove edit controls
        editInput.remove();
        buttonElement.closest('.edit-controls').remove();
    }

    cancelMessageEdit(messageId, originalText, buttonElement) {
        const editInput = buttonElement.closest('.message').querySelector('.edit-message-input');
        const messageTextElement = document.getElementById(`text-${messageId}`);

        // Restore original text
        messageTextElement.style.display = 'block';

        // Remove edit controls
        editInput.remove();
        buttonElement.closest('.edit-controls').remove();
    }

    deleteMessage(messageId) {
        if (!confirm('Are you sure you want to delete this message?')) {
            return;
        }

        // Send delete request to server
        if (this.websocket && this.websocket.readyState === WebSocket.OPEN) {
            this.websocket.send(JSON.stringify({
                type: 'delete_message',
                message_id: messageId,
                sender_id: this.currentUser.user_id,
                receiver_id: this.currentChatPartner.user_id
            }));
        }

        // Remove from UI immediately
        const messageElement = document.querySelector(`[data-message-id="${messageId}"]`);
        if (messageElement) {
            messageElement.classList.add('message-deleted');
            setTimeout(() => {
                messageElement.remove();
            }, 300);
        }
    }

    // Message Edit/Delete Handlers
    handleMessageEdited(data) {
        const messageElement = document.querySelector(`[data-message-id="${data.message_id}"]`);
        if (messageElement) {
            const textElement = messageElement.querySelector('.message-text');
            if (textElement) {
                textElement.textContent = data.new_content + ' (edited)';
                textElement.classList.add('edited-message');
            }
        }

        // Update local message storage
        if (this.currentChatPartner) {
            const conversationKey = this.getConversationKey(this.currentUser.user_id, this.currentChatPartner.user_id);
            const messages = this.messages.get(conversationKey) || [];
            const messageIndex = messages.findIndex(msg => msg.id === data.message_id);
            if (messageIndex !== -1) {
                messages[messageIndex].content = data.new_content;
                messages[messageIndex].edited = true;
            }
        }

        this.showNotification('Message updated', 'success');
    }

    handleMessageDeleted(data) {
        const messageElement = document.querySelector(`[data-message-id="${data.message_id}"]`);
        if (messageElement) {
            messageElement.classList.add('message-deleted');
            setTimeout(() => {
                messageElement.remove();
            }, 300);
        }

        // Update local message storage
        if (this.currentChatPartner) {
            const conversationKey = this.getConversationKey(this.currentUser.user_id, this.currentChatPartner.user_id);
            const messages = this.messages.get(conversationKey) || [];
            const messageIndex = messages.findIndex(msg => msg.id === data.message_id);
            if (messageIndex !== -1) {
                messages.splice(messageIndex, 1);
            }
        }

        this.showNotification('Message deleted', 'info');
    }
}

// Make app globally accessible for onclick handlers
let app;

// Initialize the app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    console.log('🌐 Initializing Web Matrimonial Chat App...');
    app = new MatrimonialChatApp();
    window.matrimonialApp = app;
});

// Handle page visibility changes
document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
        console.log('Page hidden');
    } else {
        console.log('Page visible');
        // Refresh online users when page becomes visible
        if (window.matrimonialApp && window.matrimonialApp.websocket) {
            window.matrimonialApp.websocket.send(JSON.stringify({
                type: 'get_online_users'
            }));
        }
    }
});

// Handle window beforeunload
window.addEventListener('beforeunload', () => {
    if (window.matrimonialApp && window.matrimonialApp.websocket) {
        window.matrimonialApp.websocket.close();
    }
});
