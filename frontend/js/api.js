// API Service Module
class APIService {
    constructor() {
        this.baseURL = CONFIG.API_BASE_URL;
        this.defaultHeaders = {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        };
        this.requestQueue = [];
        this.isOnline = navigator.onLine;
        
        // Setup offline/online event listeners
        window.addEventListener('online', () => {
            this.isOnline = true;
            this.processQueue();
        });
        
        window.addEventListener('offline', () => {
            this.isOnline = false;
        });
    }

    // Generic request method with error handling and retry logic
    async request(endpoint, options = {}) {
        const url = `${this.baseURL}${endpoint}`;
        const config = {
            method: 'GET',
            headers: { ...this.defaultHeaders },
            ...options
        };

        // Add request to queue if offline
        if (!this.isOnline) {
            return this.queueRequest(url, config);
        }

        try {
            this.showLoading();
            const response = await fetch(url, config);
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
            
            const data = await response.json();
            this.hideLoading();
            return { success: true, data };
            
        } catch (error) {
            this.hideLoading();
            console.error(`API Request failed: ${url}`, error);
            
            // Handle specific error types
            if (error.name === 'TypeError' && error.message.includes('fetch')) {
                Utils.showToast(CONFIG.ERRORS.NETWORK_ERROR, 'error');
            } else if (error.message.includes('401')) {
                Utils.showToast(CONFIG.ERRORS.UNAUTHORIZED, 'error');
            } else if (error.message.includes('500')) {
                Utils.showToast(CONFIG.ERRORS.SERVER_ERROR, 'error');
            } else {
                Utils.showToast(error.message || CONFIG.ERRORS.NETWORK_ERROR, 'error');
            }
            
            return { success: false, error: error.message };
        }
    }

    // Queue requests when offline
    queueRequest(url, config) {
        return new Promise((resolve) => {
            this.requestQueue.push({ url, config, resolve });
            Utils.showToast('Request queued - will process when online', 'warning');
        });
    }

    // Process queued requests when back online
    async processQueue() {
        while (this.requestQueue.length > 0) {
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

    // GET request
    get(endpoint, params = {}) {
        const queryString = Object.keys(params).length 
            ? '?' + new URLSearchParams(params).toString() 
            : '';
        return this.request(endpoint + queryString);
    }

    // POST request
    post(endpoint, data = {}) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    }

    // PUT request
    put(endpoint, data = {}) {
        return this.request(endpoint, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    }

    // DELETE request
    delete(endpoint) {
        return this.request(endpoint, {
            method: 'DELETE'
        });
    }

    // File upload
    async uploadFile(endpoint, file, additionalData = {}) {
        const formData = new FormData();
        formData.append('file', file);
        
        Object.keys(additionalData).forEach(key => {
            formData.append(key, additionalData[key]);
        });

        return this.request(endpoint, {
            method: 'POST',
            body: formData,
            headers: {
                'Accept': 'application/json'
                // Don't set Content-Type for FormData - browser will set it with boundary
            }
        });
    }

    // Show loading indicator
    showLoading() {
        const loadingOverlay = document.getElementById('loading-overlay');
        if (loadingOverlay) {
            loadingOverlay.style.display = 'flex';
        }
    }

    // Hide loading indicator
    hideLoading() {
        const loadingOverlay = document.getElementById('loading-overlay');
        if (loadingOverlay) {
            loadingOverlay.style.display = 'none';
        }
    }

    // Dashboard API methods
    async getDashboardSummary() {
        return this.get(CONFIG.ENDPOINTS.DASHBOARD_SUMMARY);
    }

    async getRealTimeMetrics() {
        return this.get(CONFIG.ENDPOINTS.REAL_TIME_METRICS);
    }

    // Transaction API methods
    async getTransactions(params = {}) {
        return this.get(CONFIG.ENDPOINTS.TRANSACTIONS, params);
    }

    async getAccountTransactions(accountNumber, days = 30) {
        return this.get(`${CONFIG.ENDPOINTS.TRANSACTIONS}/account/${accountNumber}`, { days });
    }

    async analyzeTransaction(transactionId) {
        return this.post(`${CONFIG.ENDPOINTS.TRANSACTION_ANALYZE}`, { transaction_id: transactionId });
    }

    async getSuspiciousTransactions(hours = 24, minRiskScore = 0.7) {
        return this.get(CONFIG.ENDPOINTS.SUSPICIOUS_TRANSACTIONS, { hours, min_risk_score: minRiskScore });
    }

    async bulkImportTransactions(transactions) {
        return this.post(`${CONFIG.ENDPOINTS.TRANSACTIONS}/bulk-import`, transactions);
    }

    // Analytics API methods
    async buildTransactionNetwork(daysBack = 30) {
        return this.post(CONFIG.ENDPOINTS.NETWORK_BUILD, { days_back: daysBack });
    }

    async getNetworkStatistics() {
        return this.get(CONFIG.ENDPOINTS.NETWORK_STATS);
    }

    async getNetworkVisualization(maxNodes = 50, centerAccount = null) {
        const params = { max_nodes: maxNodes };
        if (centerAccount) params.center_account = centerAccount;
        return this.get(CONFIG.ENDPOINTS.NETWORK_VISUALIZATION, params);
    }

    async scanForMuleNetworks(minNetworkSize = 3) {
        return this.post(CONFIG.ENDPOINTS.MULE_DETECTION, { min_network_size: minNetworkSize });
    }

    async getMuleDetectionResults(minRiskScore = 0.5) {
        return this.get(CONFIG.ENDPOINTS.MULE_RESULTS, { min_risk_score: minRiskScore });
    }

    async analyzeAccountNetwork(accountNumber, maxHops = 2) {
        const endpoint = CONFIG.ENDPOINTS.ACCOUNT_ANALYSIS.replace('{account_number}', accountNumber);
        return this.get(endpoint, { max_hops: maxHops });
    }

    async traceMoneyFlow(sourceAccounts, destinationAccounts, maxHops = 5) {
        return this.post(CONFIG.ENDPOINTS.MONEY_FLOW_TRACE, {
            source_accounts: sourceAccounts,
            destination_accounts: destinationAccounts,
            max_hops: maxHops
        });
    }

    // Machine Learning API methods
    async trainLSTMModel(trainingConfig) {
        return this.post(CONFIG.ENDPOINTS.ML_TRAIN, trainingConfig);
    }

    async predictAccountMuleProbability(accountNumber, daysBack = 30) {
        return this.post(CONFIG.ENDPOINTS.ML_PREDICT, {
            account_number: accountNumber,
            days_back: daysBack
        });
    }

    async batchPredictMuleAccounts(accountNumbers, daysBack = 30) {
        return this.post(CONFIG.ENDPOINTS.ML_BATCH_PREDICT, {
            account_numbers: accountNumbers,
            days_back: daysBack
        });
    }

    async getModelStatus() {
        return this.get(CONFIG.ENDPOINTS.ML_MODEL_STATUS);
    }

    async analyzeBurstPatterns(accountNumber) {
        return this.post(CONFIG.ENDPOINTS.ML_BURST_ANALYSIS, { account_number: accountNumber });
    }

    // Alert API methods
    async getRecentAlerts(hours = 24, severity = null) {
        const params = { hours };
        if (severity) params.severity = severity;
        return this.get(CONFIG.ENDPOINTS.ALERTS, params);
    }

    async acknowledgeAlert(alertId) {
        const endpoint = CONFIG.ENDPOINTS.ALERT_ACKNOWLEDGE.replace('{alert_id}', alertId);
        return this.post(endpoint);
    }

    async resolveAlert(alertId, resolutionNotes) {
        const endpoint = CONFIG.ENDPOINTS.ALERT_RESOLVE.replace('{alert_id}', alertId);
        return this.post(endpoint, { resolution_notes: resolutionNotes });
    }

    // Export API methods
    async exportAlerts(days = 7, format = 'csv') {
        return this.get(CONFIG.ENDPOINTS.EXPORT_ALERTS, { days, format });
    }

    async exportNetworkData(format = 'json') {
        return this.get(CONFIG.ENDPOINTS.EXPORT_NETWORK, { format });
    }

    // Chart data methods
    async getTransactionVolumeChart(days = 7) {
        return this.get(`${CONFIG.ENDPOINTS.DASHBOARD_SUMMARY}/charts/transaction-volume`, { days });
    }

    async getRiskDistributionChart() {
        return this.get(`${CONFIG.ENDPOINTS.DASHBOARD_SUMMARY}/charts/risk-distribution`);
    }

    async getMuleDetectionTrends(days = 30) {
        return this.get(`${CONFIG.ENDPOINTS.DASHBOARD_SUMMARY}/charts/mule-detection-trends`, { days });
    }

    async getTopRiskAccounts(limit = 10) {
        return this.get(`${CONFIG.ENDPOINTS.DASHBOARD_SUMMARY}/top-risk-accounts`, { limit });
    }

    // Health check methods
    async getSystemStatus() {
        return this.get(`${CONFIG.ENDPOINTS.DASHBOARD_SUMMARY}/system-status`);
    }

    async getNetworkHealth() {
        return this.get(`${CONFIG.ENDPOINTS.DASHBOARD_SUMMARY}/network-health`);
    }

    async getModelPerformance() {
        return this.get(`${CONFIG.ENDPOINTS.DASHBOARD_SUMMARY}/model-performance`);
    }
}

// Create global API instance
window.API = new APIService();