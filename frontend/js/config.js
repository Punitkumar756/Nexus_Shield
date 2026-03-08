// Application Configuration v2.0
const CONFIG = {
    // API Configuration
    API_BASE_URL: 'http://127.0.0.1:8000/api/v1',
    WS_URL: 'ws://127.0.0.1:8000/ws',
    
    // Application Settings
    APP_NAME: 'Nexus-Shield',
    VERSION: '2.0.0',
    
    // Feature Flags
    FEATURES: {
        REAL_TIME_UPDATES: true,
        AUTO_REFRESH: true,
        NETWORK_VISUALIZATION: true,
        EXPORT_FUNCTIONALITY: true,
        ADVANCED_FILTERS: true,
        DARK_MODE: true,
        COMMUNITY_DETECTION: true,
        TEMPORAL_ANALYSIS: true,
        LAYERING_DETECTION: true,
        PREDICTION_CACHE: true
    },
    
    // UI Configuration
    UI: {
        AUTO_REFRESH_INTERVAL: 30000,
        TOAST_DURATION: 5000,
        CHART_ANIMATION_DURATION: 750,
        NETWORK_LAYOUT_ANIMATION: 1000,
        PAGINATION_SIZE: 25,
        MAX_NETWORK_NODES: 200,
        SIDEBAR_COLLAPSED_KEY: 'nexus_sidebar_collapsed',
        DARK_MODE_KEY: 'nexus_dark_mode'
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
        },
        DARK_THEME: {
            gridColor: 'rgba(255,255,255,0.08)',
            textColor: '#94a3b8',
            tooltipBg: '#1e293b'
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
        },
        COMMUNITY_COLORS: [
            '#2563eb', '#dc2626', '#10b981', '#f59e0b',
            '#8b5cf6', '#06b6d4', '#ec4899', '#84cc16'
        ]
    },
    
    // Alert Configuration
    ALERTS: {
        SEVERITIES: ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'],
        STATUSES: ['active', 'acknowledged', 'investigating', 'resolved', 'false_positive'],
        AUTO_ACKNOWLEDGE_TIMEOUT: 300000
    },
    
    // API Endpoints
    ENDPOINTS: {
        // Dashboard
        DASHBOARD_SUMMARY: '/dashboard/summary',
        REAL_TIME_METRICS: '/dashboard/metrics/real-time',
        SYSTEM_STATUS: '/dashboard/system-status',
        MODEL_PERFORMANCE: '/dashboard/model-performance',
        WS_STATS: '/dashboard/ws-stats',
        TOP_RISK_ACCOUNTS: '/dashboard/top-risk-accounts',
        
        // Charts
        CHART_VOLUME: '/dashboard/charts/transaction-volume',
        CHART_RISK: '/dashboard/charts/risk-distribution',
        CHART_MULE_TRENDS: '/dashboard/charts/mule-detection-trends',
        
        // Transactions
        TRANSACTIONS: '/transactions',
        TRANSACTION_STATS: '/transactions/stats',
        SUSPICIOUS_TRANSACTIONS: '/transactions/suspicious/recent',
        
        // Analytics
        NETWORK_BUILD: '/analytics/network/build',
        NETWORK_STATS: '/analytics/network/statistics',
        NETWORK_EXPORT: '/analytics/network/export',
        MULE_DETECTION: '/analytics/mule-detection/scan',
        ACCOUNT_ANALYSIS: '/analytics/account/{account_number}/analysis',
        MONEY_FLOW_TRACE: '/analytics/money-flow/trace',
        CENTRALITY_TOP: '/analytics/centrality/top-accounts',
        COMMUNITY_DETECTION: '/analytics/community-detection',
        LAYERING_DETECTION: '/analytics/layering-detection',
        TEMPORAL_SNAPSHOTS: '/analytics/temporal-snapshots',
        
        // Machine Learning
        ML_LOAD_MODEL: '/ml/load-model',
        ML_MODEL_STATUS: '/ml/model-status',
        ML_PREDICT: '/ml/predict/transaction',
        ML_BATCH_PREDICT: '/ml/predict/batch',
        ML_FEATURE_IMPORTANCE: '/ml/feature-importance',
        ML_UPLOAD_CSV: '/ml/upload-csv',
        ML_PREDICTION_ANALYTICS: '/ml/prediction-analytics',
        ML_TRAINING_HISTORY: '/ml/training-history',
        ML_HEALTH: '/ml/health',
        ML_METRICS: '/ml/model-metrics',
        
        // Alerts
        ALERTS: '/dashboard/alerts/recent',
        ALERT_ACKNOWLEDGE: '/dashboard/alerts/{alert_id}/acknowledge',
        ALERT_RESOLVE: '/dashboard/alerts/{alert_id}/resolve'
    },
    
    // Local Storage Keys
    STORAGE: {
        USER_PREFERENCES: 'nexus_shield_preferences',
        DASHBOARD_CONFIG: 'nexus_shield_dashboard',
        NETWORK_SETTINGS: 'nexus_shield_network',
        ALERT_FILTERS: 'nexus_shield_alert_filters',
        AUTO_REFRESH_STATE: 'nexus_shield_auto_refresh',
        DARK_MODE: 'nexus_dark_mode'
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
        MODEL_LOADED: 'ML model loaded successfully',
        NETWORK_BUILT: 'Transaction network built'
    },
    
    // Risk Score Thresholds
    RISK_THRESHOLDS: {
        LOW: 0.3,
        MEDIUM: 0.5,
        HIGH: 0.8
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