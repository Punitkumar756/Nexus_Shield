// WebSocket Manager for Real-time Updates
class WebSocketManager {
    constructor() {
        this.socket = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectInterval = 5000; // 5 seconds
        this.isConnected = false;
        this.messageHandlers = new Map();
        this.heartbeatInterval = null;
        this.isReconnecting = false;
        
        this.init();
        this.setupEventListeners();
    }

    init() {
        if (!CONFIG.FEATURES.REAL_TIME_UPDATES) {
            console.log('Real-time updates disabled');
            return;
        }

        this.connect();
    }

    connect() {
        try {
            console.log('Connecting to WebSocket...');
            this.socket = new WebSocket(CONFIG.WS_URL);
            
            this.socket.onopen = this.onOpen.bind(this);
            this.socket.onmessage = this.onMessage.bind(this);
            this.socket.onclose = this.onClose.bind(this);
            this.socket.onerror = this.onError.bind(this);
            
        } catch (error) {
            console.error('WebSocket connection failed:', error);
            this.scheduleReconnect();
        }
    }

    onOpen(event) {
        console.log('WebSocket connected');
        this.isConnected = true;
        this.reconnectAttempts = 0;
        this.isReconnecting = false;
        
        this.updateConnectionStatus(true);
        this.startHeartbeat();
        
        Utils.showToast('Real-time updates connected', 'success');
        
        // Notify all handlers about connection
        this.notifyHandlers('connection', { connected: true });
    }

    onMessage(event) {
        try {
            const message = JSON.parse(event.data);
            console.log('WebSocket message received:', message);
            
            // Handle different message types
            switch (message.type) {
                case 'alert':
                    this.handleAlertMessage(message);
                    break;
                case 'transaction_update':
                    this.handleTransactionUpdate(message);
                    break;
                case 'network_update':
                    this.handleNetworkUpdate(message);
                    break;
                case 'ml_prediction':
                    this.handleMLPrediction(message);
                    break;
                case 'system_status':
                    this.handleSystemStatus(message);
                    break;
                case 'heartbeat':
                    this.handleHeartbeat(message);
                    break;
                default:
                    console.log('Unknown message type:', message.type);
            }
            
            // Notify registered handlers
            this.notifyHandlers(message.type, message);
            
        } catch (error) {
            console.error('Error parsing WebSocket message:', error);
        }
    }

    onClose(event) {
        console.log('WebSocket disconnected', event.code, event.reason);
        this.isConnected = false;
        this.updateConnectionStatus(false);
        this.stopHeartbeat();
        
        if (!this.isReconnecting && event.code !== 1000) { // Not a normal closure
            Utils.showToast('Real-time connection lost. Attempting to reconnect...', 'warning');
            this.scheduleReconnect();
        }
        
        // Notify all handlers about disconnection
        this.notifyHandlers('connection', { connected: false });
    }

    onError(error) {
        console.error('WebSocket error:', error);
        Utils.showToast(CONFIG.ERRORS.WEBSOCKET_ERROR, 'error');
    }

    // Message Handlers
    handleAlertMessage(message) {
        // Update alert badge count
        const alertBadge = document.getElementById('alert-count');
        if (alertBadge) {
            const currentCount = parseInt(alertBadge.textContent) || 0;
            alertBadge.textContent = currentCount + 1;
        }
        
        // Show notification
        this.showNotification(message);
        
        // Update alerts page if visible
        if (document.getElementById('alerts-section').classList.contains('active')) {
            AlertsManager.refreshAlerts();
        }
    }

    handleTransactionUpdate(message) {
        // Update transaction counter or refresh transaction view
        if (document.getElementById('transactions-section').classList.contains('active')) {
            TransactionManager.refreshTransactions();
        }
        
        // Update dashboard metrics if on dashboard
        if (document.getElementById('dashboard-section').classList.contains('active')) {
            DashboardManager.updateMetrics();
        }
    }

    handleNetworkUpdate(message) {
        // Update network visualization if visible
        if (document.getElementById('network-section').classList.contains('active')) {
            NetworkManager.updateVisualization();
        }
        
        // Update network health status
        this.updateNetworkHealth(message.data);
    }

    handleMLPrediction(message) {
        // Update ML analysis page if visible
        if (document.getElementById('ml-analysis-section').classList.contains('active')) {
            MLAnalysisManager.updatePredictions(message.data);
        }
    }

    handleSystemStatus(message) {
        this.updateSystemHealth(message.data);
    }

    handleHeartbeat(message) {
        // Respond to heartbeat to keep connection alive
        this.send({
            type: 'heartbeat_response',
            timestamp: Date.now()
        });
    }

    // Utility Methods
    send(data) {
        if (this.isConnected && this.socket) {
            this.socket.send(JSON.stringify(data));
        } else {
            console.warn('Cannot send message: WebSocket not connected');
        }
    }

    scheduleReconnect() {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.error('Max reconnection attempts reached');
            Utils.showToast('Failed to reconnect. Please refresh the page.', 'error');
            return;
        }

        this.isReconnecting = true;
        this.reconnectAttempts++;
        
        console.log(`Reconnecting in ${this.reconnectInterval}ms (attempt ${this.reconnectAttempts})`);
        
        setTimeout(() => {
            this.connect();
        }, this.reconnectInterval);
        
        // Exponential backoff
        this.reconnectInterval = Math.min(this.reconnectInterval * 1.5, 30000);
    }

    updateConnectionStatus(connected) {
        const statusDot = document.getElementById('connection-status');
        const statusText = document.getElementById('connection-text');
        
        if (statusDot) {
            statusDot.className = connected ? 'status-dot' : 'status-dot disconnected';
        }
        
        if (statusText) {
            statusText.textContent = connected ? 'Connected' : 'Disconnected';
        }
    }

    startHeartbeat() {
        this.heartbeatInterval = setInterval(() => {
            this.send({
                type: 'heartbeat',
                timestamp: Date.now()
            });
        }, 30000); // Send heartbeat every 30 seconds
    }

    stopHeartbeat() {
        if (this.heartbeatInterval) {
            clearInterval(this.heartbeatInterval);
            this.heartbeatInterval = null;
        }
    }

    showNotification(message) {
        // Create browser notification if permitted
        if (Notification.permission === 'granted') {
            const notification = new Notification(`${CONFIG.APP_NAME} Alert`, {
                body: message.description || message.title,
                icon: '/favicon.ico',
                tag: `alert-${message.alert_id}`
            });
            
            notification.onclick = () => {
                window.focus();
                // Navigate to alerts page
                document.querySelector('[data-section="alerts"]').click();
            };
            
            // Auto-close after 10 seconds
            setTimeout(() => notification.close(), 10000);
        }
        
        // Show in-app toast notification
        const severity = message.severity || 'INFO';
        const toastType = severity === 'CRITICAL' || severity === 'HIGH' ? 'error' : 'warning';
        Utils.showToast(message.title || 'New Alert', toastType);
    }

    updateNetworkHealth(healthData) {
        const networkStatus = document.getElementById('graph-status');
        if (networkStatus && healthData.network_health) {
            const isHealthy = healthData.network_health.status === 'healthy';
            networkStatus.className = `health-status ${isHealthy ? 'active' : 'inactive'}`;
            networkStatus.innerHTML = `<i class="fas ${isHealthy ? 'fa-check-circle' : 'fa-exclamation-circle'}"></i> ${isHealthy ? 'Active' : 'Issues'}`;
        }
    }

    updateSystemHealth(healthData) {
        // Update various system status indicators
        const indicators = {
            'lstm-status': healthData.ml_model,
            'graph-status': healthData.graph_analytics,
            'realtime-status': healthData.real_time_processing,
            'db-status': healthData.database
        };
        
        Object.entries(indicators).forEach(([elementId, status]) => {
            const element = document.getElementById(elementId);
            if (element && status) {
                const isHealthy = status.status === 'healthy' || status.status === 'active';
                element.className = `health-status ${isHealthy ? 'active' : 'inactive'}`;
                element.innerHTML = `<i class="fas ${isHealthy ? 'fa-check-circle' : 'fa-exclamation-circle'}"></i> ${status.message || (isHealthy ? 'Active' : 'Issues')}`;
            }
        });
    }

    // Event Handler Registration
    registerHandler(messageType, callback) {
        if (!this.messageHandlers.has(messageType)) {
            this.messageHandlers.set(messageType, []);
        }
        this.messageHandlers.get(messageType).push(callback);
    }

    unregisterHandler(messageType, callback) {
        if (this.messageHandlers.has(messageType)) {
            const handlers = this.messageHandlers.get(messageType);
            const index = handlers.indexOf(callback);
            if (index > -1) {
                handlers.splice(index, 1);
            }
        }
    }

    notifyHandlers(messageType, data) {
        if (this.messageHandlers.has(messageType)) {
            this.messageHandlers.get(messageType).forEach(callback => {
                try {
                    callback(data);
                } catch (error) {
                    console.error('Error in message handler:', error);
                }
            });
        }
    }

    setupEventListeners() {
        // Request notification permission on first interaction
        document.addEventListener('click', () => {
            if (Notification.permission === 'default') {
                Notification.requestPermission().then(permission => {
                    console.log('Notification permission:', permission);
                });
            }
        }, { once: true });
        
        // Handle page visibility changes
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                // Page is hidden, reduce heartbeat frequency
                this.stopHeartbeat();
            } else {
                // Page is visible, restore heartbeat
                if (this.isConnected) {
                    this.startHeartbeat();
                }
            }
        });
        
        // Handle browser tab close
        window.addEventListener('beforeunload', () => {
            if (this.socket) {
                this.socket.close(1000, 'Page unload');
            }
        });
    }

    // Public API
    disconnect() {
        this.isReconnecting = false;
        if (this.socket) {
            this.socket.close(1000, 'Manual disconnect');
        }
    }

    reconnect() {
        this.disconnect();
        setTimeout(() => {
            this.reconnectAttempts = 0;
            this.reconnectInterval = 5000;
            this.connect();
        }, 1000);
    }

    getConnectionState() {
        return {
            connected: this.isConnected,
            reconnectAttempts: this.reconnectAttempts,
            isReconnecting: this.isReconnecting
        };
    }
}

// Initialize WebSocket manager
document.addEventListener('DOMContentLoaded', () => {
    window.WebSocketManager = new WebSocketManager();
});