// WebSocket Manager v2.0 – channel subscriptions, catch-up replay, heartbeat
class WebSocketManager {
    constructor() {
        this.socket = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectInterval = 5000;
        this.isConnected = false;
        this.messageHandlers = new Map();
        this.heartbeatInterval = null;
        this.isReconnecting = false;
        this._subscriptions = new Set();              // v2 channel tracking
        this._messageLog = [];                        // v2 recent messages for debug

        this.init();
        this.setupEventListeners();
    }

    init() {
        if (!CONFIG.FEATURES.REAL_TIME_UPDATES) { console.log('Real-time updates disabled'); return; }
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

    // ── Lifecycle callbacks ─────────────────────────────────────────────
    onOpen() {
        console.log('WebSocket connected');
        this.isConnected = true;
        this.reconnectAttempts = 0;
        this.isReconnecting = false;
        this.updateConnectionStatus(true);
        this.startHeartbeat();
        Utils.showToast('Real-time updates connected', 'success');
        this.notifyHandlers('connection', { connected: true });

        // Re-subscribe to previously active channels after reconnect
        this._subscriptions.forEach(ch => this._sendSubscribe(ch));
    }

    onMessage(event) {
        try {
            const message = JSON.parse(event.data);
            this._messageLog.push({ ts: Date.now(), ...message });
            if (this._messageLog.length > 200) this._messageLog.shift();

            switch (message.type) {
                case 'catch_up':       this._handleCatchUp(message); break;
                case 'subscribed':     break; // ack
                case 'unsubscribed':   break;
                case 'alert':          this.handleAlertMessage(message); break;
                case 'alert_acknowledged':
                case 'alert_resolved': this.handleAlertMessage(message); break;
                case 'transaction_update': this.handleTransactionUpdate(message); break;
                case 'network_update': this.handleNetworkUpdate(message); break;
                case 'ml_prediction':  this.handleMLPrediction(message); break;
                case 'system_status':  this.handleSystemStatus(message); break;
                case 'heartbeat':      this.handleHeartbeat(message); break;
                default:               console.log('Unknown WS type:', message.type);
            }
            this.notifyHandlers(message.type, message);
        } catch (error) {
            console.error('Error parsing WS message:', error);
        }
    }

    onClose(event) {
        console.log('WebSocket disconnected', event.code, event.reason);
        this.isConnected = false;
        this.updateConnectionStatus(false);
        this.stopHeartbeat();
        if (!this.isReconnecting && event.code !== 1000) {
            Utils.showToast('Real-time connection lost. Reconnecting...', 'warning');
            this.scheduleReconnect();
        }
        this.notifyHandlers('connection', { connected: false });
    }

    onError(error) {
        console.error('WebSocket error:', error);
        Utils.showToast(CONFIG.ERRORS.WEBSOCKET_ERROR, 'error');
    }

    // ── v2 Channel management ───────────────────────────────────────────
    subscribe(channel) {
        this._subscriptions.add(channel);
        if (this.isConnected) this._sendSubscribe(channel);
    }

    unsubscribe(channel) {
        this._subscriptions.delete(channel);
        this.send({ action: 'unsubscribe', channel });
    }

    _sendSubscribe(channel) {
        this.send({ action: 'subscribe', channel });
    }

    _handleCatchUp(message) {
        const msgs = message.messages || [];
        console.log(`Catch-up: ${msgs.length} messages for channel ${message.channel}`);
        msgs.forEach(m => this.notifyHandlers(m.type, m));
    }

    // ── Message Handlers ────────────────────────────────────────────────
    handleAlertMessage(message) {
        const alertBadge = document.getElementById('alert-count');
        if (alertBadge) {
            const c = parseInt(alertBadge.textContent) || 0;
            alertBadge.textContent = c + 1;
        }
        this.showNotification(message);
    }

    handleTransactionUpdate(message) {
        const dashSection = document.getElementById('dashboard-section');
        if (dashSection && dashSection.classList.contains('active')) {
            // trigger dashboard refresh if visible
            this.notifyHandlers('refresh_dashboard', message);
        }
    }

    handleNetworkUpdate(message) {
        this.notifyHandlers('refresh_network', message.data || message);
    }

    handleMLPrediction(message) {
        this.notifyHandlers('refresh_ml', message.data || message);
    }

    handleSystemStatus(message) {
        this.updateSystemHealth(message.data || message);
    }

    handleHeartbeat() {
        this.send({ action: 'heartbeat', timestamp: Date.now() });
    }

    // ── Transport ───────────────────────────────────────────────────────
    send(data) {
        if (this.isConnected && this.socket) {
            this.socket.send(JSON.stringify(data));
        } else {
            console.warn('Cannot send: WS not connected');
        }
    }

    scheduleReconnect() {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            Utils.showToast('Failed to reconnect. Please refresh.', 'error');
            return;
        }
        this.isReconnecting = true;
        this.reconnectAttempts++;
        console.log(`Reconnecting in ${this.reconnectInterval}ms (${this.reconnectAttempts}/${this.maxReconnectAttempts})`);
        setTimeout(() => this.connect(), this.reconnectInterval);
        this.reconnectInterval = Math.min(this.reconnectInterval * 1.5, 30000);
    }

    // ── UI helpers ──────────────────────────────────────────────────────
    updateConnectionStatus(connected) {
        const dot = document.getElementById('connection-status');
        const txt = document.getElementById('connection-text');
        if (dot) dot.className = connected ? 'status-dot' : 'status-dot disconnected';
        if (txt) txt.textContent = connected ? 'Connected' : 'Disconnected';
    }

    startHeartbeat() {
        this.heartbeatInterval = setInterval(() => {
            this.send({ action: 'heartbeat', timestamp: Date.now() });
        }, 30000);
    }

    stopHeartbeat() {
        if (this.heartbeatInterval) { clearInterval(this.heartbeatInterval); this.heartbeatInterval = null; }
    }

    showNotification(message) {
        if (Notification.permission === 'granted') {
            const n = new Notification(`${CONFIG.APP_NAME} Alert`, {
                body: message.description || message.title || 'New event',
                icon: '/favicon.ico',
                tag: `alert-${message.alert_id || Date.now()}`
            });
            n.onclick = () => { window.focus(); document.querySelector('[data-section="alerts"]')?.click(); };
            setTimeout(() => n.close(), 10000);
        }
        const severity = message.severity || 'INFO';
        Utils.showToast(message.title || 'New Alert', severity === 'CRITICAL' || severity === 'HIGH' ? 'error' : 'warning');
    }

    updateSystemHealth(healthData) {
        if (!healthData) return;
        const map = {
            'lstm-status': healthData.ml_model,
            'graph-status': healthData.graph_analytics,
            'realtime-status': healthData.real_time_processing,
            'db-status': healthData.database
        };
        Object.entries(map).forEach(([id, status]) => {
            const el = document.getElementById(id);
            if (el && status) {
                const ok = status.status === 'healthy' || status.status === 'active';
                el.className = `health-status ${ok ? 'active' : 'inactive'}`;
                el.innerHTML = `<i class="fas ${ok ? 'fa-check-circle' : 'fa-exclamation-circle'}"></i> ${status.message || (ok ? 'Active' : 'Issues')}`;
            }
        });
    }

    // ── Handler registration ────────────────────────────────────────────
    registerHandler(type, cb) {
        if (!this.messageHandlers.has(type)) this.messageHandlers.set(type, []);
        this.messageHandlers.get(type).push(cb);
    }

    unregisterHandler(type, cb) {
        if (this.messageHandlers.has(type)) {
            const h = this.messageHandlers.get(type);
            const i = h.indexOf(cb);
            if (i > -1) h.splice(i, 1);
        }
    }

    notifyHandlers(type, data) {
        (this.messageHandlers.get(type) || []).forEach(cb => { try { cb(data); } catch (e) { console.error('Handler error:', e); } });
    }

    setupEventListeners() {
        document.addEventListener('click', () => {
            if (Notification.permission === 'default') Notification.requestPermission();
        }, { once: true });

        document.addEventListener('visibilitychange', () => {
            document.hidden ? this.stopHeartbeat() : (this.isConnected && this.startHeartbeat());
        });

        window.addEventListener('beforeunload', () => { this.socket?.close(1000, 'Page unload'); });
    }

    // ── Public API ──────────────────────────────────────────────────────
    disconnect() { this.isReconnecting = false; this.socket?.close(1000, 'Manual disconnect'); }

    reconnect() {
        this.disconnect();
        setTimeout(() => { this.reconnectAttempts = 0; this.reconnectInterval = 5000; this.connect(); }, 1000);
    }

    getConnectionState() {
        return { connected: this.isConnected, reconnectAttempts: this.reconnectAttempts, isReconnecting: this.isReconnecting, subscriptions: [...this._subscriptions] };
    }
}

document.addEventListener('DOMContentLoaded', () => { window.WebSocketMgr = new WebSocketManager(); });