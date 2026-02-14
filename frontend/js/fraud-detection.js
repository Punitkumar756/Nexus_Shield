/**
 * Fraud Detection Interface
 * Handles AI-powered fraud detection functionality
 */

class FraudDetectionUI {
    constructor() {
        this.apiBaseUrl = 'http://localhost:8000/api/v1';
        this.modelLoaded = false;
        this.featureChart = null;
        
        this.initializeEventListeners();
        this.checkModelStatus();
    }

    initializeEventListeners() {
        // Model management
        document.getElementById('load-model')?.addEventListener('click', () => this.loadModel());
        document.getElementById('check-model-status')?.addEventListener('click', () => this.checkModelStatus());
        
        // Single transaction analysis
        document.getElementById('analyze-transaction')?.addEventListener('click', () => this.analyzeSingleTransaction());
        
        // Batch analysis
        document.getElementById('browse-csv')?.addEventListener('click', () => {
            document.getElementById('csv-file-input').click();
        });
        
        document.getElementById('csv-file-input')?.addEventListener('change', (e) => this.handleFileSelect(e));
        document.getElementById('analyze-batch')?.addEventListener('click', () => this.analyzeBatchTransactions());
        
        // Feature importance
        document.getElementById('get-feature-importance')?.addEventListener('click', () => this.getFeatureImportance());
        
        // Upload area drag and drop
        const uploadArea = document.getElementById('upload-area');
        if (uploadArea) {
            uploadArea.addEventListener('dragover', (e) => {
                e.preventDefault();
                uploadArea.classList.add('dragover');
            });
            
            uploadArea.addEventListener('dragleave', () => {
                uploadArea.classList.remove('dragover');
            });
            
            uploadArea.addEventListener('drop', (e) => {
                e.preventDefault();
                uploadArea.classList.remove('dragover');
                const files = e.dataTransfer.files;
                if (files.length > 0) {
                    this.handleFileSelect({ target: { files } });
                }
            });
        }
        
        // Set current datetime as default
        const datetimeInput = document.getElementById('transaction-datetime');
        if (datetimeInput) {
            const now = new Date();
            now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
            datetimeInput.value = now.toISOString().slice(0, 16);
        }
    }

    async loadModel() {
        const button = document.getElementById('load-model');
        const originalText = button.innerHTML;
        
        try {
            button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Loading...';
            button.disabled = true;
            
            const response = await fetch(`${this.apiBaseUrl}/ml/load-model`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });
            
            const data = await response.json();
            
            if (response.ok && data.status === 'success') {
                this.modelLoaded = true;
                this.updateModelStatus(data.model_info);
                this.showNotification('Model loaded successfully!', 'success');
            } else {
                throw new Error(data.detail || 'Failed to load model');
            }
            
        } catch (error) {
            console.error('Error loading model:', error);
            this.showNotification('Failed to load model: ' + error.message, 'error');
        } finally {
            button.innerHTML = originalText;
            button.disabled = false;
        }
    }

    async checkModelStatus() {
        try {
            const response = await fetch(`${this.apiBaseUrl}/ml/model-status`);
            const data = await response.json();
            
            this.modelLoaded = data.is_loaded;
            this.updateModelStatus(data);
            
        } catch (error) {
            console.error('Error checking model status:', error);
            this.showNotification('Failed to check model status', 'error');
        }
    }

    updateModelStatus(modelInfo) {
        const statusElement = document.getElementById('model-status');
        const typeElement = document.getElementById('model-type');
        const accuracyElement = document.getElementById('model-accuracy');
        const f1Element = document.getElementById('model-f1');
        const aucElement = document.getElementById('model-auc');
        
        if (statusElement) {
            statusElement.textContent = this.modelLoaded ? 'Loaded' : 'Not Loaded';
            statusElement.className = `status-badge ${this.modelLoaded ? 'active' : 'inactive'}`;
        }
        
        if (modelInfo && modelInfo.model_info) {
            const info = modelInfo.model_info;
            
            if (typeElement) {
                typeElement.textContent = info.name || 'N/A';
            }
            
            if (info.metrics) {
                if (accuracyElement) {
                    accuracyElement.textContent = info.metrics.test_accuracy 
                        ? (info.metrics.test_accuracy * 100).toFixed(2) + '%' 
                        : 'N/A';
                }
                
                if (f1Element) {
                    f1Element.textContent = info.metrics.test_f1 
                        ? info.metrics.test_f1.toFixed(4) 
                        : 'N/A';
                }
                
                if (aucElement) {
                    aucElement.textContent = info.metrics.test_auc 
                        ? info.metrics.test_auc.toFixed(4) 
                        : 'N/A';
                }
            }
        }
    }

    async analyzeSingleTransaction() {
        if (!this.modelLoaded) {
            this.showNotification('Please load the model first', 'warning');
            return;
        }

        const accountId = document.getElementById('account-id')?.value?.trim();
        const toAccountId = document.getElementById('to-account-id')?.value?.trim();
        const amount = parseFloat(document.getElementById('transaction-amount')?.value);
        const transactionType = document.getElementById('transaction-type')?.value;
        const datetime = document.getElementById('transaction-datetime')?.value;
        const fromAccountId = document.getElementById('from-account-id')?.value?.trim();

        // Validation
        if (!accountId || !amount || !transactionType) {
            this.showNotification('Please fill in all required fields', 'warning');
            return;
        }

        const button = document.getElementById('analyze-transaction');
        const originalText = button.innerHTML;
        
        try {
            button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Analyzing...';
            button.disabled = true;
            
            const transactionData = {
                account_id: accountId,
                from_account_id: fromAccountId || accountId,
                to_account_id: toAccountId || accountId,
                amount: amount,
                transaction_type: transactionType,
                timestamp: datetime || new Date().toISOString()
            };
            
            const response = await fetch(`${this.apiBaseUrl}/ml/predict/transaction`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(transactionData)
            });
            
            const data = await response.json();
            
            if (response.ok && data.status === 'success') {
                this.displaySingleTransactionResult(data);
            } else {
                throw new Error(data.detail || 'Analysis failed');
            }
            
        } catch (error) {
            console.error('Error analyzing transaction:', error);
            this.showNotification('Analysis failed: ' + error.message, 'error');
        } finally {
            button.innerHTML = originalText;
            button.disabled = false;
        }
    }

    displaySingleTransactionResult(data) {
        const resultsContainer = document.getElementById('single-analysis-results');
        const prediction = data.prediction;
        
        const riskClass = this.getRiskClass(prediction.risk_level);
        const probabilityPercent = (prediction.mule_probability * 100).toFixed(2);
        
        resultsContainer.innerHTML = `
            <div class="analysis-result-card">
                <div class="result-header">
                    <h4>Transaction Analysis Result</h4>
                    <div class="risk-badge ${riskClass}">${prediction.risk_level} RISK</div>
                </div>
                
                <div class="result-metrics">
                    <div class="metric">
                        <label>Fraud Probability:</label>
                        <div class="probability-bar">
                            <div class="probability-fill" style="width: ${probabilityPercent}%"></div>
                            <span class="probability-text">${probabilityPercent}%</span>
                        </div>
                    </div>
                    
                    <div class="metric">
                        <label>Classification:</label>
                        <span class="${prediction.is_mule ? 'fraud-positive' : 'fraud-negative'}">
                            ${prediction.is_mule ? 'POTENTIAL MULE ACCOUNT' : 'NORMAL TRANSACTION'}
                        </span>
                    </div>
                    
                    <div class="metric">
                        <label>Confidence:</label>
                        <span>${(prediction.confidence * 100).toFixed(2)}%</span>
                    </div>
                </div>
                
                <div class="feature-contributions">
                    <h5>Key Factors:</h5>
                    <div class="features-list">
                        ${this.renderFeatureContributions(prediction.feature_contributions)}
                    </div>
                </div>
                
                <div class="recommendation">
                    <h5>Recommendation:</h5>
                    <p>${this.getRecommendation(prediction.risk_level, prediction.mule_probability)}</p>
                </div>
            </div>
        `;
        
        resultsContainer.style.display = 'block';
    }

    renderFeatureContributions(contributions) {
        if (!contributions) return '<p>No feature data available</p>';
        
        // Sort by importance and take top 5
        const sortedFeatures = Object.entries(contributions)
            .sort(([,a], [,b]) => b.importance - a.importance)
            .slice(0, 5);
            
        return sortedFeatures.map(([feature, data]) => `
            <div class="feature-item">
                <span class="feature-name">${this.formatFeatureName(feature)}</span>
                <span class="feature-importance">${(data.importance * 100).toFixed(1)}%</span>
                <span class="feature-value">${data.value}</span>
            </div>
        `).join('');
    }

    formatFeatureName(name) {
        return name.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
    }

    getRiskClass(riskLevel) {
        const riskClasses = {
            'HIGH': 'risk-high',
            'MEDIUM-HIGH': 'risk-medium-high',
            'MEDIUM': 'risk-medium',
            'LOW-MEDIUM': 'risk-low-medium',
            'LOW': 'risk-low'
        };
        return riskClasses[riskLevel] || 'risk-low';
    }

    getRecommendation(riskLevel, probability) {
        if (riskLevel === 'HIGH') {
            return '🚨 High fraud risk detected. Immediate investigation recommended. Consider blocking the account pending review.';
        } else if (riskLevel === 'MEDIUM-HIGH') {
            return '⚠️ Elevated fraud risk. Manual review recommended. Monitor account for suspicious activities.';
        } else if (riskLevel === 'MEDIUM') {
            return '📋 Moderate risk detected. Enhanced monitoring recommended for this account.';
        } else if (riskLevel === 'LOW-MEDIUM') {
            return '✅ Low-moderate risk. Standard monitoring procedures apply.';
        } else {
            return '✅ Low fraud risk. Transaction appears normal.';
        }
    }

    handleFileSelect(event) {
        const file = event.target.files[0];
        if (!file) return;
        
        if (!file.name.toLowerCase().endsWith('.csv')) {
            this.showNotification('Please select a CSV file', 'warning');
            return;
        }
        
        document.getElementById('analyze-batch').disabled = false;
        
        // Update upload area to show selected file
        const uploadArea = document.getElementById('upload-area');
        uploadArea.innerHTML = `
            <i class="fas fa-file-csv"></i>
            <h4>File Selected</h4>
            <p><strong>${file.name}</strong> (${(file.size / 1024).toFixed(1)} KB)</p>
            <button class="btn btn-secondary" id="browse-csv-again">
                <i class="fas fa-folder-open"></i> Choose Different File
            </button>
        `;
        
        document.getElementById('browse-csv-again')?.addEventListener('click', () => {
            document.getElementById('csv-file-input').click();
        });
        
        this.selectedFile = file;
    }

    async analyzeBatchTransactions() {
        if (!this.modelLoaded) {
            this.showNotification('Please load the model first', 'warning');
            return;
        }

        if (!this.selectedFile) {
            this.showNotification('Please select a CSV file first', 'warning');
            return;
        }

        const button = document.getElementById('analyze-batch');
        const progressContainer = document.getElementById('batch-progress');
        const originalText = button.innerHTML;
        
        try {
            button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';
            button.disabled = true;
            progressContainer.style.display = 'block';
            
            const formData = new FormData();
            formData.append('file', this.selectedFile);
            
            const response = await fetch(`${this.apiBaseUrl}/ml/upload-csv`, {
                method: 'POST',
                body: formData
            });
            
            const data = await response.json();
            
            if (response.ok && data.status === 'success') {
                this.displayBatchResults(data);
                progressContainer.style.display = 'none';
            } else {
                throw new Error(data.detail || 'Batch analysis failed');
            }
            
        } catch (error) {
            console.error('Error analyzing batch:', error);
            this.showNotification('Batch analysis failed: ' + error.message, 'error');
            progressContainer.style.display = 'none';
        } finally {
            button.innerHTML = originalText;
            button.disabled = false;
        }
    }

    displayBatchResults(data) {
        const resultsContainer = document.getElementById('batch-analysis-results');
        const summary = data.summary;
        
        // Create summary statistics
        const totalTransactions = data.total_transactions;
        const highRiskCount = summary.high_risk || 0;
        const mediumRiskCount = summary.medium_risk || 0;
        const lowRiskCount = summary.low_risk || 0;
        
        resultsContainer.innerHTML = `
            <div class="batch-results-container">
                <div class="batch-summary">
                    <h4>Batch Analysis Summary</h4>
                    <div class="summary-grid">
                        <div class="summary-item">
                            <div class="summary-number">${totalTransactions}</div>
                            <div class="summary-label">Total Transactions</div>
                        </div>
                        <div class="summary-item risk-high">
                            <div class="summary-number">${highRiskCount}</div>
                            <div class="summary-label">High Risk</div>
                        </div>
                        <div class="summary-item risk-medium">
                            <div class="summary-number">${mediumRiskCount}</div>
                            <div class="summary-label">Medium Risk</div>
                        </div>
                        <div class="summary-item risk-low">
                            <div class="summary-number">${lowRiskCount}</div>
                            <div class="summary-label">Low Risk</div>
                        </div>
                    </div>
                </div>
                
                <div class="batch-details">
                    <h4>Transaction Details</h4>
                    <div class="transaction-list">
                        ${this.renderBatchTransactionList(data.predictions)}
                    </div>
                </div>
                
                <div class="batch-actions">
                    <button class="btn btn-primary" onclick="fraudDetectionUI.exportBatchResults()">
                        <i class="fas fa-download"></i> Export Results
                    </button>
                </div>
            </div>
        `;
        
        resultsContainer.style.display = 'block';
        this.batchData = data; // Store for export
    }

    renderBatchTransactionList(predictions) {
        if (!predictions || predictions.length === 0) return '<p>No predictions available</p>';
        
        // Sort by risk level and probability
        const riskOrder = { 'HIGH': 0, 'MEDIUM-HIGH': 1, 'MEDIUM': 2, 'LOW-MEDIUM': 3, 'LOW': 4 };
        
        const sortedPredictions = predictions
            .filter(p => !p.error)
            .sort((a, b) => {
                const aRisk = riskOrder[a.risk_level] || 5;
                const bRisk = riskOrder[b.risk_level] || 5;
                if (aRisk !== bRisk) return aRisk - bRisk;
                return b.mule_probability - a.mule_probability;
            });
            
        return sortedPredictions.slice(0, 20).map(prediction => {
            const riskClass = this.getRiskClass(prediction.risk_level);
            const probabilityPercent = (prediction.mule_probability * 100).toFixed(1);
            
            return `
                <div class="transaction-row ${riskClass}">
                    <div class="transaction-info">
                        <span class="transaction-id">${prediction.transaction_id || 'N/A'}</span>
                        <span class="risk-badge ${riskClass}">${prediction.risk_level}</span>
                    </div>
                    <div class="transaction-probability">
                        <div class="probability-bar-small">
                            <div class="probability-fill" style="width: ${probabilityPercent}%"></div>
                        </div>
                        <span class="probability-text">${probabilityPercent}%</span>
                    </div>
                </div>
            `;
        }).join('');
    }

    async getFeatureImportance() {
        if (!this.modelLoaded) {
            this.showNotification('Please load the model first', 'warning');
            return;
        }

        const button = document.getElementById('get-feature-importance');
        const originalText = button.innerHTML;
        
        try {
            button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Loading...';
            button.disabled = true;
            
            const response = await fetch(`${this.apiBaseUrl}/ml/feature-importance`);
            const data = await response.json();
            
            if (response.ok && data.status === 'success') {
                this.renderFeatureImportanceChart(data.feature_importance);
            } else {
                throw new Error(data.detail || 'Failed to get feature importance');
            }
            
        } catch (error) {
            console.error('Error getting feature importance:', error);
            this.showNotification('Failed to get feature importance: ' + error.message, 'error');
        } finally {
            button.innerHTML = originalText;
            button.disabled = false;
        }
    }

    renderFeatureImportanceChart(featureImportance) {
        const ctx = document.getElementById('feature-importance-chart').getContext('2d');
        
        if (this.featureChart) {
            this.featureChart.destroy();
        }
        
        const features = Object.keys(featureImportance);
        const importances = Object.values(featureImportance);
        
        this.featureChart = new Chart(ctx, {
            type: 'horizontalBar',
            data: {
                labels: features.map(f => this.formatFeatureName(f)),
                datasets: [{
                    label: 'Feature Importance',
                    data: importances,
                    backgroundColor: 'rgba(54, 162, 235, 0.6)',
                    borderColor: 'rgba(54, 162, 235, 1)',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    xAxes: [{
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return (value * 100).toFixed(1) + '%';
                            }
                        }
                    }]
                },
                tooltips: {
                    callbacks: {
                        label: function(tooltipItem) {
                            return 'Importance: ' + (tooltipItem.xLabel * 100).toFixed(2) + '%';
                        }
                    }
                }
            }
        });
    }

    exportBatchResults() {
        if (!this.batchData) return;
        
        const csvContent = this.convertToCSV(this.batchData.predictions);
        const blob = new Blob([csvContent], { type: 'text/csv' });
        const url = window.URL.createObjectURL(blob);
        
        const a = document.createElement('a');
        a.href = url;
        a.download = `fraud_analysis_results_${new Date().toISOString().slice(0, 10)}.csv`;
        a.click();
        
        window.URL.revokeObjectURL(url);
    }

    convertToCSV(data) {
        const headers = ['Transaction ID', 'Is Mule', 'Mule Probability', 'Risk Level', 'Confidence'];
        const csvRows = [headers.join(',')];
        
        data.forEach(prediction => {
            if (!prediction.error) {
                const row = [
                    prediction.transaction_id || 'N/A',
                    prediction.is_mule || false,
                    prediction.mule_probability || 0,
                    prediction.risk_level || 'UNKNOWN',
                    prediction.confidence || 0
                ];
                csvRows.push(row.join(','));
            }
        });
        
        return csvRows.join('\n');
    }

    showNotification(message, type = 'info') {
        // Create notification element
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.innerHTML = `
            <i class="fas fa-${this.getNotificationIcon(type)}"></i>
            <span>${message}</span>
            <button class="notification-close">&times;</button>
        `;
        
        // Add to page
        document.body.appendChild(notification);
        
        // Auto remove after 5 seconds
        setTimeout(() => {
            if (notification.parentNode) {
                notification.parentNode.removeChild(notification);
            }
        }, 5000);
        
        // Manual close
        notification.querySelector('.notification-close').addEventListener('click', () => {
            if (notification.parentNode) {
                notification.parentNode.removeChild(notification);
            }
        });
    }

    getNotificationIcon(type) {
        const icons = {
            'success': 'check-circle',
            'error': 'exclamation-circle',
            'warning': 'exclamation-triangle',
            'info': 'info-circle'
        };
        return icons[type] || 'info-circle';
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.fraudDetectionUI = new FraudDetectionUI();
});