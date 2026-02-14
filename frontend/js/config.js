// Application Configuration
const CONFIG = {
    // API Configuration
    API_BASE_URL: 'http://127.0.0.1:8000/api/v1',
    WS_URL: 'ws://127.0.0.1:8000/ws',
    
    // Application Settings
    APP_NAME: 'Nexus-Shield',
    VERSION: '1.0.0',
    
    // Feature Flags
    FEATURES: {
        REAL_TIME_UPDATES: true,
        AUTO_REFRESH: true,
        NETWORK_VISUALIZATION: true,
        EXPORT_FUNCTIONALITY: true,
        ADVANCED_FILTERS: true
    },
    
    // UI Configuration
    UI: {
        AUTO_REFRESH_INTERVAL: 30000, // 30 seconds
        TOAST_DURATION: 5000, // 5 seconds
        CHART_ANIMATION_DURATION: 750,
        NETWORK_LAYOUT_ANIMATION: 1000,
        PAGINATION_SIZE: 25,
        MAX_NETWORK_NODES: 200
    },
    
    // Chart Configuration
    CHARTS: {
        DEFAULT_COLORS: [
            '#2563eb', '#dc2626', '#f59e0b', '#10b981', 
            '#8b5cf6', '#ef4444', '#06b6d4', '#84cc16'
        ],
        RISK_COLORS: {
            LOW: '#10b981',
            MEDIUM: '#f59e0b', 
            HIGH: '#ef4444',
            CRITICAL: '#dc2626'
        }
    },
    
    // Network Visualization
    NETWORK: {
        DEFAULT_LAYOUT: 'force-directed',
        NODE_SIZE_RANGE: [20, 60],
        EDGE_WIDTH_RANGE: [1, 8],
        ANIMATION_DURATION: 1000,
        PHYSICS: {
            ENABLED: true,
            GRAVITY: 0.1,
            REPULSION: 1000
        }
    },
    
    // Alert Configuration
    ALERTS: {
        SEVERITIES: ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'],
        STATUSES: ['OPEN', 'INVESTIGATING', 'RESOLVED', 'FALSE_POSITIVE'],
        AUTO_ACKNOWLEDGE_TIMEOUT: 300000 // 5 minutes
    },
    
    // API Endpoints
    ENDPOINTS: {
        // Authentication
        AUTH: '/auth',
        LOGIN: '/auth/login',
        LOGOUT: '/auth/logout',
        
        // Dashboard
        DASHBOARD_SUMMARY: '/dashboard/summary',
        REAL_TIME_METRICS: '/dashboard/metrics/real-time',
        
        // Transactions
        TRANSACTIONS: '/transactions',
        TRANSACTION_ANALYZE: '/transactions/analyze',
        SUSPICIOUS_TRANSACTIONS: '/transactions/suspicious/recent',
        
        // Analytics
        NETWORK_BUILD: '/analytics/network/build',
        NETWORK_STATS: '/analytics/network/statistics',
        NETWORK_VISUALIZATION: '/analytics/network/visualization',
        MULE_DETECTION: '/analytics/mule-detection/scan',
        MULE_RESULTS: '/analytics/mule-detection/results',
        ACCOUNT_ANALYSIS: '/analytics/account/{account_number}/analysis',
        MONEY_FLOW_TRACE: '/analytics/money-flow/trace',
        
        // Machine Learning
        ML_TRAIN: '/ml/train-lstm',
        ML_PREDICT: '/ml/predict/account-mule-probability',
        ML_BATCH_PREDICT: '/ml/predict/batch',
        ML_MODEL_STATUS: '/ml/model-status',
        ML_BURST_ANALYSIS: '/ml/analyze/burst-patterns',
        
        // Alerts
        ALERTS: '/dashboard/alerts/recent',
        ALERT_ACKNOWLEDGE: '/dashboard/alerts/{alert_id}/acknowledge',
        ALERT_RESOLVE: '/dashboard/alerts/{alert_id}/resolve',
        
        // Export
        EXPORT_ALERTS: '/dashboard/export/alerts',
        EXPORT_NETWORK: '/analytics/network/export'
    },
    
    // Local Storage Keys
    STORAGE: {
        USER_PREFERENCES: 'nexus_shield_preferences',
        DASHBOARD_CONFIG: 'nexus_shield_dashboard',
        NETWORK_SETTINGS: 'nexus_shield_network',
        ALERT_FILTERS: 'nexus_shield_alert_filters',
        AUTO_REFRESH_STATE: 'nexus_shield_auto_refresh'
    },
    
    // Error Messages
    ERRORS: {
        NETWORK_ERROR: 'Network connection failed. Please check your connection.',
        UNAUTHORIZED: 'Unauthorized access. Please log in again.',
        SERVER_ERROR: 'Server error occurred. Please try again later.',
        VALIDATION_ERROR: 'Invalid data provided. Please check your input.',
        NOT_FOUND: 'Requested resource not found.',
        TIMEOUT: 'Request timeout. Please try again.',
        WEBSOCKET_ERROR: 'Real-time connection failed. Some features may not work properly.'
    },
    
    // Success Messages
    SUCCESS: {
        DATA_SAVED: 'Data saved successfully',
        EXPORT_COMPLETE: 'Export completed successfully',
        ALERT_ACKNOWLEDGED: 'Alert acknowledged',
        ALERT_RESOLVED: 'Alert resolved',
        MODEL_TRAINING_STARTED: 'Model training initiated',
        NETWORK_REBUILD_STARTED: 'Network rebuild initiated'
    },
    
    // Risk Score Thresholds
    RISK_THRESHOLDS: {
        LOW: 0.3,
        MEDIUM: 0.7,
        HIGH: 0.9
    },
    
    // Date/Time Formats
    DATETIME_FORMATS: {
        DISPLAY: 'YYYY-MM-DD HH:mm:ss',
        SHORT: 'MM/DD HH:mm',
        DATE_ONLY: 'YYYY-MM-DD',
        TIME_ONLY: 'HH:mm:ss'
    },
    
    // Number Formats
    NUMBER_FORMATS: {
        CURRENCY: {
            SYMBOL: '$',
            DECIMAL_PLACES: 2,
            THOUSANDS_SEPARATOR: ','
        },
        PERCENTAGE: {
            DECIMAL_PLACES: 1,
            SYMBOL: '%'
        },
        RISK_SCORE: {
            DECIMAL_PLACES: 3,
            MIN: 0,
            MAX: 1
        }
    }
};

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = CONFIG;
}

// Make available globally
window.CONFIG = CONFIG;