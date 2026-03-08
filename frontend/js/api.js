// API Service Module v2.0 – new endpoints for community, layering, temporal, prediction analytics
class APIService {
    constructor() {
        this.baseURL = CONFIG.API_BASE_URL;
        this.defaultHeaders = {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        };
        this.requestQueue = [];
        this.isOnline = navigator.onLine;
        this._inflightCount = 0;

        window.addEventListener('online', () => { this.isOnline = true; this.processQueue(); });
        window.addEventListener('offline', () => { this.isOnline = false; });
    }

    // ── Core request with retry ─────────────────────────────────────────
    async request(endpoint, options = {}, retries = 1) {
        const url = `${this.baseURL}${endpoint}`;
        const config = {
            method: 'GET',
            headers: { ...this.defaultHeaders },
            ...options
        };

        if (!this.isOnline) return this.queueRequest(url, config);

        for (let attempt = 0; attempt <= retries; attempt++) {
            try {
                this.showLoading();
                this._inflightCount++;
                const response = await fetch(url, config);
                this._inflightCount--;

                if (!response.ok) {
                    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
                }

                const data = await response.json();
                this.hideLoading();
                return { success: true, data };
            } catch (error) {
                this._inflightCount--;
                if (attempt === retries) {
                    this.hideLoading();
                    console.error(`API Request failed: ${url}`, error);
                    this._handleError(error);
                    return { success: false, error: error.message };
                }
                await new Promise(r => setTimeout(r, 500 * (attempt + 1)));
            }
        }
    }

    _handleError(error) {
        if (error.name === 'TypeError' && error.message.includes('fetch')) {
            Utils.showToast(CONFIG.ERRORS.NETWORK_ERROR, 'error');
        } else if (error.message.includes('401')) {
            Utils.showToast(CONFIG.ERRORS.UNAUTHORIZED, 'error');
        } else if (error.message.includes('500')) {
            Utils.showToast(CONFIG.ERRORS.SERVER_ERROR, 'error');
        } else {
            Utils.showToast(error.message || CONFIG.ERRORS.NETWORK_ERROR, 'error');
        }
    }

    queueRequest(url, config) {
        return new Promise(resolve => {
            this.requestQueue.push({ url, config, resolve });
            Utils.showToast('Request queued – will process when online', 'warning');
        });
    }

    async processQueue() {
        while (this.requestQueue.length) {
            const { url, config, resolve } = this.requestQueue.shift();
            try {
                const response = await fetch(url, config);
                const data = await response.json();
                resolve({ success: true, data });
            } catch (error) {
                resolve({ success: false, error: error.message });
            }
        }
    }

    // ── HTTP helpers ────────────────────────────────────────────────────
    get(endpoint, params = {}) {
        const qs = Object.keys(params).length ? '?' + new URLSearchParams(params).toString() : '';
        return this.request(endpoint + qs);
    }

    post(endpoint, data = {}) {
        return this.request(endpoint, { method: 'POST', body: JSON.stringify(data) });
    }

    put(endpoint, data = {}) {
        return this.request(endpoint, { method: 'PUT', body: JSON.stringify(data) });
    }

    delete(endpoint) {
        return this.request(endpoint, { method: 'DELETE' });
    }

    async uploadFile(endpoint, file, extra = {}) {
        const formData = new FormData();
        formData.append('file', file);
        Object.entries(extra).forEach(([k, v]) => formData.append(k, v));
        return this.request(endpoint, {
            method: 'POST',
            body: formData,
            headers: { 'Accept': 'application/json' }
        });
    }

    showLoading() {
        const el = document.getElementById('loading-overlay');
        if (el) el.style.display = 'flex';
    }

    hideLoading() {
        if (this._inflightCount <= 0) {
            const el = document.getElementById('loading-overlay');
            if (el) el.style.display = 'none';
        }
    }

    // ── Dashboard ───────────────────────────────────────────────────────
    getDashboardSummary() { return this.get(CONFIG.ENDPOINTS.DASHBOARD_SUMMARY); }
    getSystemStatus() { return this.get(CONFIG.ENDPOINTS.SYSTEM_STATUS); }
    getModelPerformance() { return this.get(CONFIG.ENDPOINTS.MODEL_PERFORMANCE); }
    getWsStats() { return this.get(CONFIG.ENDPOINTS.WS_STATS); }
    getTopRiskAccounts(limit = 10) { return this.get(CONFIG.ENDPOINTS.TOP_RISK_ACCOUNTS, { limit }); }

    // ── Charts ──────────────────────────────────────────────────────────
    getTransactionVolumeChart(days = 7) { return this.get(CONFIG.ENDPOINTS.CHART_VOLUME, { days }); }
    getRiskDistributionChart() { return this.get(CONFIG.ENDPOINTS.CHART_RISK); }
    getMuleDetectionTrends(days = 30) { return this.get(CONFIG.ENDPOINTS.CHART_MULE_TRENDS, { days }); }

    // ── Transactions ────────────────────────────────────────────────────
    getTransactions(params = {}) { return this.get(CONFIG.ENDPOINTS.TRANSACTIONS, params); }
    getTransactionStats(days = 30) { return this.get(CONFIG.ENDPOINTS.TRANSACTION_STATS, { days }); }
    getSuspiciousTransactions(hours = 24, minRiskScore = 0.7) {
        return this.get(CONFIG.ENDPOINTS.SUSPICIOUS_TRANSACTIONS, { hours, min_risk_score: minRiskScore });
    }
    getAccountTransactions(accountNumber, days = 30) {
        return this.get(`${CONFIG.ENDPOINTS.TRANSACTIONS}/account/${accountNumber}`, { days });
    }
    analyzeTransaction(transactionId) {
        return this.post(`${CONFIG.ENDPOINTS.TRANSACTIONS}/analyze/${transactionId}`);
    }
    bulkImportTransactions(transactions) {
        return this.post(`${CONFIG.ENDPOINTS.TRANSACTIONS}/bulk-import`, transactions);
    }

    // ── Analytics / Network ─────────────────────────────────────────────
    buildTransactionNetwork(transactions) {
        return this.post(CONFIG.ENDPOINTS.NETWORK_BUILD, { transactions });
    }
    getNetworkStatistics() { return this.get(CONFIG.ENDPOINTS.NETWORK_STATS); }
    exportNetwork() { return this.get(CONFIG.ENDPOINTS.NETWORK_EXPORT); }
    scanForMuleAccounts(minRisk = 0.5, limit = 50) {
        return this.get(CONFIG.ENDPOINTS.MULE_DETECTION, { min_risk: minRisk, limit });
    }
    analyzeAccountNetwork(accountNumber) {
        return this.get(CONFIG.ENDPOINTS.ACCOUNT_ANALYSIS.replace('{account_number}', accountNumber));
    }
    traceMoneyFlow(sourceAccounts, destinationAccounts, maxHops = 5) {
        return this.post(CONFIG.ENDPOINTS.MONEY_FLOW_TRACE, {
            source_accounts: sourceAccounts,
            destination_accounts: destinationAccounts,
            max_hops: maxHops
        });
    }
    getTopCentralAccounts(metric = 'betweenness', limit = 20) {
        return this.get(CONFIG.ENDPOINTS.CENTRALITY_TOP, { metric, limit });
    }

    // ── v2.0 Analytics endpoints ────────────────────────────────────────
    detectCommunities(algorithm = 'louvain', minSize = 2) {
        return this.get(CONFIG.ENDPOINTS.COMMUNITY_DETECTION, { algorithm, min_size: minSize });
    }
    detectLayering(maxDepth = 6, minAccounts = 3) {
        return this.get(CONFIG.ENDPOINTS.LAYERING_DETECTION, { max_depth: maxDepth, min_accounts: minAccounts });
    }
    getTemporalSnapshots(windowHours = 24) {
        return this.get(CONFIG.ENDPOINTS.TEMPORAL_SNAPSHOTS, { window_hours: windowHours });
    }

    // ── Machine Learning ────────────────────────────────────────────────
    loadModel() { return this.post(CONFIG.ENDPOINTS.ML_LOAD_MODEL); }
    getModelStatus() { return this.get(CONFIG.ENDPOINTS.ML_MODEL_STATUS); }
    predictTransaction(txn) { return this.post(CONFIG.ENDPOINTS.ML_PREDICT, txn); }
    batchPredict(transactions) { return this.post(CONFIG.ENDPOINTS.ML_BATCH_PREDICT, { transactions }); }
    getFeatureImportance() { return this.get(CONFIG.ENDPOINTS.ML_FEATURE_IMPORTANCE); }
    uploadCSV(file) { return this.uploadFile(CONFIG.ENDPOINTS.ML_UPLOAD_CSV, file); }
    getPredictionAnalytics() { return this.get(CONFIG.ENDPOINTS.ML_PREDICTION_ANALYTICS); }
    getTrainingHistory() { return this.get(CONFIG.ENDPOINTS.ML_TRAINING_HISTORY); }
    getMLHealth() { return this.get(CONFIG.ENDPOINTS.ML_HEALTH); }
    getMLMetrics() { return this.get(CONFIG.ENDPOINTS.ML_METRICS); }

    // ── Alerts ──────────────────────────────────────────────────────────
    getRecentAlerts(hours = 24, severity = null) {
        const params = { hours };
        if (severity) params.severity = severity;
        return this.get(CONFIG.ENDPOINTS.ALERTS, params);
    }
    acknowledgeAlert(alertId) {
        return this.post(CONFIG.ENDPOINTS.ALERT_ACKNOWLEDGE.replace('{alert_id}', alertId));
    }
    resolveAlert(alertId, notes = '') {
        return this.post(CONFIG.ENDPOINTS.ALERT_RESOLVE.replace('{alert_id}', alertId), { resolution_notes: notes });
    }
}

// Create global API instance
window.API = new APIService();