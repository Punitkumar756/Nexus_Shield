/**
 * Fraud Detection Interface v2.0
 * AI-powered fraud detection with community detection,
 * prediction caching indicators, and enhanced analytics.
 */

class FraudDetectionUI {
    constructor() {
        this.modelLoaded = false;
        this.featureChart = null;
        this.predictionAnalyticsChart = null;
        this.selectedFile = null;
        this.batchData = null;

        this.initializeEventListeners();
        this.checkModelStatus();
    }

    // ── Helpers ──────────────────────────────────────────────────────────
    _btn(id) { return document.getElementById(id); }
    _el(id)  { return document.getElementById(id); }

    _withSpinner(btn, fn) {
        if (!btn) return fn();
        const orig = btn.innerHTML;
        btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Working\u2026';
        btn.disabled = true;
        return fn().finally(() => { btn.innerHTML = orig; btn.disabled = false; });
    }

    // ── Event wiring ────────────────────────────────────────────────────
    initializeEventListeners() {
        this._btn('load-model')?.addEventListener('click', () => this.loadModel());
        this._btn('check-model-status')?.addEventListener('click', () => this.checkModelStatus());
        this._btn('analyze-transaction')?.addEventListener('click', () => this.analyzeSingleTransaction());
        this._btn('browse-csv')?.addEventListener('click', () => this._el('csv-file-input')?.click());
        this._el('csv-file-input')?.addEventListener('change', (e) => this.handleFileSelect(e));
        this._btn('analyze-batch')?.addEventListener('click', () => this.analyzeBatchTransactions());
        this._btn('get-feature-importance')?.addEventListener('click', () => this.getFeatureImportance());
        this._btn('load-prediction-analytics')?.addEventListener('click', () => this.loadPredictionAnalytics());
        this._btn('detect-communities')?.addEventListener('click', () => this.detectCommunities());

        // Drag-and-drop
        const uploadArea = this._el('upload-area');
        if (uploadArea) {
            uploadArea.addEventListener('dragover', (e) => { e.preventDefault(); uploadArea.classList.add('dragover'); });
            uploadArea.addEventListener('dragleave', () => uploadArea.classList.remove('dragover'));
            uploadArea.addEventListener('drop', (e) => {
                e.preventDefault(); uploadArea.classList.remove('dragover');
                if (e.dataTransfer.files.length) this.handleFileSelect({ target: { files: e.dataTransfer.files } });
            });
        }

        // Default datetime
        const dt = this._el('transaction-datetime');
        if (dt) { const n = new Date(); n.setMinutes(n.getMinutes() - n.getTimezoneOffset()); dt.value = n.toISOString().slice(0, 16); }
    }

    // ── Model management ────────────────────────────────────────────────
    async loadModel() {
        await this._withSpinner(this._btn('load-model'), async () => {
            const data = await API.loadModel();
            if (data.status === 'success') {
                this.modelLoaded = true;
                this.updateModelStatus(data);
                Utils.showToast('Model loaded successfully', 'success');
            } else {
                throw new Error(data.detail || 'Failed to load model');
            }
        });
    }

    async checkModelStatus() {
        try {
            const data = await API.getMLHealth();
            this.modelLoaded = data.is_loaded;
            this.updateModelStatus(data);
        } catch (err) {
            console.error('Model status check failed:', err);
        }
    }

    updateModelStatus(modelInfo) {
        const set = (id, txt) => { const el = this._el(id); if (el) el.textContent = txt; };

        const statusEl = this._el('model-status');
        if (statusEl) {
            statusEl.textContent = this.modelLoaded ? 'Loaded' : 'Not Loaded';
            statusEl.className = `status-badge ${this.modelLoaded ? 'active' : 'inactive'}`;
        }

        const info = modelInfo?.model_info;
        if (!info) return;

        set('model-type', info.name || 'N/A');
        set('model-version', info.version || modelInfo.model_version || 'N/A');

        if (info.metrics) {
            set('model-accuracy', info.metrics.test_accuracy ? (info.metrics.test_accuracy * 100).toFixed(2) + '%' : 'N/A');
            set('model-f1', info.metrics.test_f1 ? info.metrics.test_f1.toFixed(4) : 'N/A');
            set('model-auc', info.metrics.test_auc ? info.metrics.test_auc.toFixed(4) : 'N/A');
        }
    }

    // ── Single transaction analysis ─────────────────────────────────────
    async analyzeSingleTransaction() {
        if (!this.modelLoaded) return Utils.showToast('Please load the model first', 'warning');

        const val = (id) => this._el(id)?.value?.trim();
        const accountId = val('account-id');
        const amount = parseFloat(val('transaction-amount'));
        const transactionType = val('transaction-type');
        if (!accountId || !amount || !transactionType) return Utils.showToast('Please fill in all required fields', 'warning');

        await this._withSpinner(this._btn('analyze-transaction'), async () => {
            const txn = {
                account_id: accountId,
                from_account_id: val('from-account-id') || accountId,
                to_account_id: val('to-account-id') || accountId,
                amount,
                transaction_type: transactionType,
                timestamp: val('transaction-datetime') || new Date().toISOString()
            };
            const data = await API.predictTransaction(txn);
            if (data.status === 'success') {
                this.displaySingleTransactionResult(data);
            } else {
                throw new Error(data.detail || 'Analysis failed');
            }
        });
    }

    displaySingleTransactionResult(data) {
        const container = this._el('single-analysis-results');
        if (!container) return;
        const p = data.prediction;
        const riskCls = this.getRiskClass(p.risk_level);
        const prob = (p.mule_probability * 100).toFixed(2);
        const cachedBadge = p.from_cache
            ? '<span class="cache-badge cached"><i class="fas fa-bolt"></i> Cached</span>'
            : '<span class="cache-badge fresh"><i class="fas fa-microchip"></i> Computed</span>';

        container.innerHTML = `
            <div class="analysis-result-card">
                <div class="result-header">
                    <h4>Transaction Analysis Result ${cachedBadge}</h4>
                    <div class="risk-badge ${riskCls}">${p.risk_level} RISK</div>
                </div>
                <div class="result-metrics">
                    <div class="metric">
                        <label>Fraud Probability:</label>
                        <div class="probability-bar">
                            <div class="probability-fill ${riskCls}" style="width:${prob}%"></div>
                            <span class="probability-text">${prob}%</span>
                        </div>
                    </div>
                    <div class="metric">
                        <label>Classification:</label>
                        <span class="${p.is_mule ? 'fraud-positive' : 'fraud-negative'}">
                            ${p.is_mule ? 'POTENTIAL MULE ACCOUNT' : 'NORMAL TRANSACTION'}
                        </span>
                    </div>
                    <div class="metric">
                        <label>Confidence:</label>
                        <span>${(p.confidence * 100).toFixed(2)}%</span>
                    </div>
                </div>
                <div class="feature-contributions">
                    <h5>Key Factors:</h5>
                    <div class="features-list">
                        ${this.renderFeatureContributions(p.feature_contributions)}
                    </div>
                </div>
                <div class="recommendation">
                    <h5>Recommendation:</h5>
                    <p>${this.getRecommendation(p.risk_level, p.mule_probability)}</p>
                </div>
            </div>`;
        container.style.display = 'block';
    }

    renderFeatureContributions(contributions) {
        if (!contributions) return '<p>No feature data available</p>';
        return Object.entries(contributions)
            .sort(([, a], [, b]) => b.importance - a.importance)
            .slice(0, 5)
            .map(([f, d]) => `
                <div class="feature-item">
                    <span class="feature-name">${this.formatFeatureName(f)}</span>
                    <span class="feature-importance">${(d.importance * 100).toFixed(1)}%</span>
                    <span class="feature-value">${typeof d.value === 'number' ? d.value.toFixed(4) : d.value}</span>
                </div>`).join('');
    }

    formatFeatureName(name) { return name.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()); }

    getRiskClass(level) {
        return { HIGH: 'risk-high', 'MEDIUM-HIGH': 'risk-medium-high', MEDIUM: 'risk-medium', 'LOW-MEDIUM': 'risk-low-medium', LOW: 'risk-low' }[level] || 'risk-low';
    }

    getRecommendation(level, prob) {
        const map = {
            HIGH: '🚨 High fraud risk detected. Immediate investigation recommended. Consider blocking the account pending review.',
            'MEDIUM-HIGH': '⚠️ Elevated fraud risk. Manual review recommended. Monitor account for suspicious activities.',
            MEDIUM: '📋 Moderate risk detected. Enhanced monitoring recommended for this account.',
            'LOW-MEDIUM': '✅ Low-moderate risk. Standard monitoring procedures apply.'
        };
        return map[level] || '✅ Low fraud risk. Transaction appears normal.';
    }

    // ── File select & batch ─────────────────────────────────────────────
    handleFileSelect(event) {
        const file = event.target.files[0];
        if (!file) return;
        if (!file.name.toLowerCase().endsWith('.csv')) return Utils.showToast('Please select a CSV file', 'warning');

        const batchBtn = this._btn('analyze-batch');
        if (batchBtn) batchBtn.disabled = false;

        const area = this._el('upload-area');
        if (area) {
            area.innerHTML = `
                <i class="fas fa-file-csv"></i>
                <h4>File Selected</h4>
                <p><strong>${file.name}</strong> (${(file.size / 1024).toFixed(1)} KB)</p>
                <button class="btn btn-secondary" id="browse-csv-again"><i class="fas fa-folder-open"></i> Choose Different</button>`;
            this._btn('browse-csv-again')?.addEventListener('click', () => this._el('csv-file-input')?.click());
        }
        this.selectedFile = file;
    }

    async analyzeBatchTransactions() {
        if (!this.modelLoaded) return Utils.showToast('Load model first', 'warning');
        if (!this.selectedFile) return Utils.showToast('Select a CSV file first', 'warning');

        const prog = this._el('batch-progress');
        await this._withSpinner(this._btn('analyze-batch'), async () => {
            if (prog) prog.style.display = 'block';
            const data = await API.uploadCSV(this.selectedFile);
            if (data.status === 'success') {
                this.displayBatchResults(data);
            } else {
                throw new Error(data.detail || 'Batch analysis failed');
            }
        });
        if (prog) prog.style.display = 'none';
    }

    displayBatchResults(data) {
        const container = this._el('batch-analysis-results');
        if (!container) return;
        const s = data.summary || {};
        const cached = s.cached || 0;

        container.innerHTML = `
            <div class="batch-results-container">
                <div class="batch-summary">
                    <h4>Batch Analysis Summary</h4>
                    <div class="summary-grid">
                        <div class="summary-item"><div class="summary-number">${data.total_transactions || 0}</div><div class="summary-label">Total</div></div>
                        <div class="summary-item risk-high"><div class="summary-number">${s.high_risk || 0}</div><div class="summary-label">High Risk</div></div>
                        <div class="summary-item risk-medium"><div class="summary-number">${s.medium_risk || 0}</div><div class="summary-label">Medium Risk</div></div>
                        <div class="summary-item risk-low"><div class="summary-number">${s.low_risk || 0}</div><div class="summary-label">Low Risk</div></div>
                        ${cached ? `<div class="summary-item cache-info"><div class="summary-number">${cached}</div><div class="summary-label">Cache Hits</div></div>` : ''}
                    </div>
                </div>
                <div class="batch-details">
                    <h4>Transaction Details</h4>
                    <div class="transaction-list">${this.renderBatchTransactionList(data.predictions)}</div>
                </div>
                <div class="batch-actions">
                    <button class="btn btn-primary" onclick="fraudDetectionUI.exportBatchResults()"><i class="fas fa-download"></i> Export Results</button>
                </div>
            </div>`;
        container.style.display = 'block';
        this.batchData = data;
    }

    renderBatchTransactionList(predictions) {
        if (!predictions?.length) return '<p>No predictions available</p>';
        const order = { HIGH: 0, 'MEDIUM-HIGH': 1, MEDIUM: 2, 'LOW-MEDIUM': 3, LOW: 4 };
        return predictions.filter(p => !p.error)
            .sort((a, b) => (order[a.risk_level] ?? 5) - (order[b.risk_level] ?? 5) || b.mule_probability - a.mule_probability)
            .slice(0, 30)
            .map(p => {
                const cls = this.getRiskClass(p.risk_level);
                const pct = (p.mule_probability * 100).toFixed(1);
                const cacheIcon = p.from_cache ? ' <i class="fas fa-bolt cache-icon" title="Cached"></i>' : '';
                return `<div class="transaction-row ${cls}">
                    <div class="transaction-info">
                        <span class="transaction-id">${p.transaction_id || 'N/A'}${cacheIcon}</span>
                        <span class="risk-badge ${cls}">${p.risk_level}</span>
                    </div>
                    <div class="transaction-probability">
                        <div class="probability-bar-small"><div class="probability-fill" style="width:${pct}%"></div></div>
                        <span class="probability-text">${pct}%</span>
                    </div>
                </div>`;
            }).join('');
    }

    // ── Feature importance ──────────────────────────────────────────────
    async getFeatureImportance() {
        if (!this.modelLoaded) return Utils.showToast('Load model first', 'warning');
        await this._withSpinner(this._btn('get-feature-importance'), async () => {
            const data = await API.getFeatureImportance();
            if (data.status === 'success') {
                this.renderFeatureImportanceChart(data.feature_importance, data.ranked);
            } else {
                throw new Error(data.detail || 'Failed');
            }
        });
    }

    renderFeatureImportanceChart(featureImportance, ranked) {
        const canvas = this._el('feature-importance-chart');
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        if (this.featureChart) this.featureChart.destroy();

        // Use ranked order if available, else fall back to dict
        let labels, values;
        if (ranked?.length) {
            labels = ranked.map(r => this.formatFeatureName(r.feature));
            values = ranked.map(r => r.importance);
        } else {
            const entries = Object.entries(featureImportance).sort(([, a], [, b]) => b - a);
            labels = entries.map(([k]) => this.formatFeatureName(k));
            values = entries.map(([, v]) => v);
        }

        const isDark = document.body.classList.contains('dark-mode');
        const textColor = isDark ? '#e0e0e0' : '#333';

        this.featureChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels,
                datasets: [{
                    label: 'Importance',
                    data: values,
                    backgroundColor: values.map((_, i) => `hsla(${210 + i * 12}, 70%, 55%, 0.7)`),
                    borderColor: values.map((_, i) => `hsla(${210 + i * 12}, 70%, 45%, 1)`),
                    borderWidth: 1
                }]
            },
            options: {
                indexAxis: 'y',
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: { callbacks: { label: (ctx) => `Importance: ${(ctx.raw * 100).toFixed(2)}%` } }
                },
                scales: {
                    x: { beginAtZero: true, ticks: { color: textColor, callback: (v) => (v * 100).toFixed(0) + '%' }, grid: { color: isDark ? '#444' : '#eee' } },
                    y: { ticks: { color: textColor }, grid: { display: false } }
                }
            }
        });
    }

    // ── Prediction analytics ────────────────────────────────────────────
    async loadPredictionAnalytics() {
        if (!CONFIG.FEATURES.PREDICTION_CACHE) return;
        await this._withSpinner(this._btn('load-prediction-analytics'), async () => {
            const data = await API.getPredictionAnalytics();
            this.displayPredictionAnalytics(data);
        });
    }

    displayPredictionAnalytics(data) {
        const container = this._el('prediction-analytics-results');
        if (!container) return;

        const analytics = data.analytics || data;
        const total = analytics.total_predictions || 0;
        const cacheHits = analytics.cache_hits || 0;
        const hitRate = total > 0 ? ((cacheHits / total) * 100).toFixed(1) : '0.0';
        const avgProb = analytics.avg_probability != null ? (analytics.avg_probability * 100).toFixed(2) : 'N/A';

        container.innerHTML = `
            <div class="analytics-card">
                <h4>Prediction Analytics</h4>
                <div class="analytics-grid">
                    <div class="analytics-item"><div class="analytics-value">${total}</div><div class="analytics-label">Total Predictions</div></div>
                    <div class="analytics-item"><div class="analytics-value">${cacheHits}</div><div class="analytics-label">Cache Hits</div></div>
                    <div class="analytics-item"><div class="analytics-value">${hitRate}%</div><div class="analytics-label">Cache Hit Rate</div></div>
                    <div class="analytics-item"><div class="analytics-value">${avgProb}%</div><div class="analytics-label">Avg Probability</div></div>
                </div>
                ${analytics.risk_distribution ? this._renderRiskDistribution(analytics.risk_distribution) : ''}
            </div>`;
        container.style.display = 'block';
    }

    _renderRiskDistribution(dist) {
        const colors = { HIGH: '#e74c3c', 'MEDIUM-HIGH': '#e67e22', MEDIUM: '#f1c40f', 'LOW-MEDIUM': '#2ecc71', LOW: '#3498db' };
        const total = Object.values(dist).reduce((a, b) => a + b, 0) || 1;
        return `<div class="risk-dist-bar">${Object.entries(dist).map(([k, v]) =>
            `<div class="risk-segment" style="width:${(v / total * 100).toFixed(1)}%;background:${colors[k] || '#999'}" title="${k}: ${v}"></div>`
        ).join('')}</div>`;
    }

    // ── Community detection ─────────────────────────────────────────────
    async detectCommunities() {
        if (!CONFIG.FEATURES.COMMUNITY_DETECTION) return Utils.showToast('Community detection is disabled', 'info');
        await this._withSpinner(this._btn('detect-communities'), async () => {
            const data = await API.detectCommunities();
            this.displayCommunityResults(data);
        });
    }

    displayCommunityResults(data) {
        const container = this._el('community-results');
        if (!container) return;
        const communities = data.communities || [];
        const count = data.total_communities || communities.length;

        container.innerHTML = `
            <div class="community-card">
                <h4><i class="fas fa-project-diagram"></i> ${count} Communities Detected</h4>
                <p>Algorithm: ${data.algorithm || 'louvain'} &bull; Modularity: ${data.modularity?.toFixed(4) || 'N/A'}</p>
                <div class="community-list">
                    ${communities.slice(0, 10).map((c, i) => `
                        <div class="community-item" style="border-left:4px solid ${CONFIG.NETWORK?.COMMUNITY_COLORS?.[i % 10] || '#3498db'}">
                            <strong>Community ${c.community_id ?? i}</strong>
                            <span>${c.size || c.members?.length || 0} members</span>
                            ${c.avg_risk != null ? `<span class="risk-badge ${c.avg_risk > 0.7 ? 'risk-high' : c.avg_risk > 0.4 ? 'risk-medium' : 'risk-low'}">${(c.avg_risk * 100).toFixed(0)}% avg risk</span>` : ''}
                        </div>`).join('')}
                </div>
            </div>`;
        container.style.display = 'block';
    }

    // ── Export ───────────────────────────────────────────────────────────
    exportBatchResults() {
        if (!this.batchData) return;
        const csv = this.convertToCSV(this.batchData.predictions);
        const blob = new Blob([csv], { type: 'text/csv' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `fraud_analysis_${new Date().toISOString().slice(0, 10)}.csv`;
        a.click();
        URL.revokeObjectURL(url);
    }

    convertToCSV(data) {
        const headers = ['Transaction ID', 'Is Mule', 'Mule Probability', 'Risk Level', 'Confidence', 'Cached'];
        const rows = [headers.join(',')];
        (data || []).forEach(p => {
            if (!p.error) rows.push([p.transaction_id || 'N/A', p.is_mule || false, p.mule_probability || 0, p.risk_level || 'UNKNOWN', p.confidence || 0, p.from_cache || false].join(','));
        });
        return rows.join('\n');
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.fraudDetectionUI = new FraudDetectionUI();
});