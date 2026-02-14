// Main Application JavaScript
class NexusShieldApp {
    constructor() {
        this.currentSection = 'dashboard';
        this.autoRefreshInterval = null;
        this.isAutoRefreshEnabled = false;
        
        this.init();
    }

    init() {
        this.setupNavigationHandlers();
        this.setupGlobalEventListeners();
        this.loadUserPreferences();
        this.initializeComponents();
        this.showSection('dashboard');
        
        console.log(`${CONFIG.APP_NAME} v${CONFIG.VERSION} initialized`);
    }

    setupNavigationHandlers() {
        const navLinks = document.querySelectorAll('.nav-link');
        
        navLinks.forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                
                const section = link.dataset.section;
                if (section && section !== this.currentSection) {
                    this.showSection(section);
                }
            });
        });
    }

    setupGlobalEventListeners() {
        // Global search functionality
        const globalSearch = document.getElementById('global-search');
        if (globalSearch) {
            globalSearch.addEventListener('input', Utils.debounce((e) => {
                const query = e.target.value.trim();
                if (query.length > 2) {
                    this.performGlobalSearch(query);
                }
            }, 300));
        }

        // Refresh button
        const refreshBtn = document.getElementById('refresh-data');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => {
                this.refreshCurrentSection();
            });
        }

        // Auto-refresh toggle
        const autoRefreshBtn = document.getElementById('auto-refresh-toggle');
        if (autoRefreshBtn) {
            autoRefreshBtn.addEventListener('click', () => {
                this.toggleAutoRefresh();
            });
        }

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            this.handleKeyboardShortcuts(e);
        });

        // Handle modal close buttons
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('close') || e.target.classList.contains('modal')) {
                this.closeModals();
            }
        });

        // Handle escape key for modals
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.closeModals();
            }
        });

        // Handle connection status changes
        if (window.WebSocketManager) {
            window.WebSocketManager.registerHandler('connection', (data) => {
                this.handleConnectionChange(data.connected);
            });
        }
    }

    showSection(sectionName) {
        // Hide all sections
        const sections = document.querySelectorAll('.content-section');
        sections.forEach(section => section.classList.remove('active'));

        // Show target section
        const targetSection = document.getElementById(`${sectionName}-section`);
        if (targetSection) {
            targetSection.classList.add('active');
        }

        // Update navigation
        const navLinks = document.querySelectorAll('.nav-link');
        navLinks.forEach(link => {
            link.classList.remove('active');
            if (link.dataset.section === sectionName) {
                link.classList.add('active');
            }
        });

        // Update current section
        const previousSection = this.currentSection;
        this.currentSection = sectionName;

        // Initialize section-specific components
        this.initializeSectionComponents(sectionName);

        // Handle section-specific logic
        this.handleSectionChange(previousSection, sectionName);

        // Update URL without page refresh
        if (window.history && window.history.pushState) {
            window.history.pushState(null, null, `#${sectionName}`);
        }

        // Save preference
        this.saveUserPreference('lastSection', sectionName);
    }

    initializeComponents() {
        // Initialize global components
        if (typeof DashboardManager !== 'undefined') {
            window.dashboardManager = new DashboardManager();
        }
        
        if (typeof NetworkManager !== 'undefined') {
            window.networkManager = new NetworkManager();
        }
        
        if (typeof AlertsManager !== 'undefined') {
            window.alertsManager = new AlertsManager();
        }
        
        if (typeof TransactionManager !== 'undefined') {
            window.transactionManager = new TransactionManager();
        }
        
        if (typeof MLAnalysisManager !== 'undefined') {
            window.mlAnalysisManager = new MLAnalysisManager();
        }
    }

    initializeSectionComponents(sectionName) {
        switch (sectionName) {
            case 'dashboard':
                if (window.dashboardManager) {
                    window.dashboardManager.initialize();
                }
                break;
            case 'network':
                if (window.networkManager) {
                    window.networkManager.initialize();
                }
                break;
            case 'ml-analysis':
                if (window.mlAnalysisManager) {
                    window.mlAnalysisManager.initialize();
                }
                break;
            case 'alerts':
                if (window.alertsManager) {
                    window.alertsManager.initialize();
                }
                break;
            case 'transactions':
                if (window.transactionManager) {
                    window.transactionManager.initialize();
                }
                break;
        }
    }

    handleSectionChange(previousSection, newSection) {
        // Stop any section-specific intervals or processes
        if (previousSection === 'dashboard' && this.isAutoRefreshEnabled) {
            // Keep auto-refresh running for real-time data
        }

        // Load section-specific data
        switch (newSection) {
            case 'dashboard':
                this.loadDashboardData();
                break;
            case 'network':
                this.loadNetworkData();
                break;
            case 'alerts':
                this.loadAlertsData();
                break;
            case 'transactions':
                this.loadTransactionsData();
                break;
            case 'ml-analysis':
                this.loadMLAnalysisData();
                break;
        }
    }

    async loadDashboardData() {
        if (window.dashboardManager) {
            await window.dashboardManager.loadData();
        }
    }

    async loadNetworkData() {
        if (window.networkManager) {
            await window.networkManager.loadData();
        }
    }

    async loadAlertsData() {
        if (window.alertsManager) {
            await window.alertsManager.loadData();
        }
    }

    async loadTransactionsData() {
        if (window.transactionManager) {
            await window.transactionManager.loadData();
        }
    }

    async loadMLAnalysisData() {
        if (window.mlAnalysisManager) {
            await window.mlAnalysisManager.loadData();
        }
    }

    async performGlobalSearch(query) {
        try {
            const results = await API.get('/dashboard/search', { 
                query, 
                search_type: 'all' 
            });

            if (results.success) {
                this.displaySearchResults(results.data);
            }
        } catch (error) {
            console.error('Search failed:', error);
        }
    }

    displaySearchResults(results) {
        // Create or update search results dropdown
        let searchResults = document.getElementById('search-results');
        if (!searchResults) {
            searchResults = document.createElement('div');
            searchResults.id = 'search-results';
            searchResults.className = 'search-results-dropdown';
            
            const searchContainer = document.querySelector('.search-container');
            searchContainer.appendChild(searchResults);
        }

        // Clear previous results
        searchResults.innerHTML = '';

        if (results.length === 0) {
            searchResults.innerHTML = '<div class="search-no-results">No results found</div>';
        } else {
            results.forEach(result => {
                const resultItem = document.createElement('div');
                resultItem.className = 'search-result-item';
                resultItem.innerHTML = `
                    <div class="search-result-type">${result.type}</div>
                    <div class="search-result-title">${result.title}</div>
                    <div class="search-result-description">${result.description}</div>
                `;
                
                resultItem.addEventListener('click', () => {
                    this.navigateToSearchResult(result);
                    searchResults.style.display = 'none';
                });
                
                searchResults.appendChild(resultItem);
            });
        }

        searchResults.style.display = 'block';

        // Hide results when clicking outside
        setTimeout(() => {
            document.addEventListener('click', (e) => {
                if (!e.target.closest('.search-container')) {
                    searchResults.style.display = 'none';
                }
            }, { once: true });
        }, 100);
    }

    navigateToSearchResult(result) {
        switch (result.type) {
            case 'account':
                this.showSection('network');
                // Focus on the specific account
                if (window.networkManager) {
                    window.networkManager.focusOnAccount(result.id);
                }
                break;
            case 'alert':
                this.showSection('alerts');
                // Highlight the specific alert
                if (window.alertsManager) {
                    window.alertsManager.highlightAlert(result.id);
                }
                break;
            case 'transaction':
                this.showSection('transactions');
                // Show the specific transaction
                if (window.transactionManager) {
                    window.transactionManager.showTransaction(result.id);
                }
                break;
        }
    }

    toggleAutoRefresh() {
        const btn = document.getElementById('auto-refresh-toggle');
        if (!btn) return;

        this.isAutoRefreshEnabled = !this.isAutoRefreshEnabled;

        if (this.isAutoRefreshEnabled) {
            this.startAutoRefresh();
            btn.innerHTML = '<i class="fas fa-pause"></i> Auto-refresh';
            btn.classList.add('active');
            Utils.showToast('Auto-refresh enabled', 'success');
        } else {
            this.stopAutoRefresh();
            btn.innerHTML = '<i class="fas fa-play"></i> Auto-refresh';
            btn.classList.remove('active');
            Utils.showToast('Auto-refresh disabled', 'info');
        }

        this.saveUserPreference('autoRefreshEnabled', this.isAutoRefreshEnabled);
    }

    startAutoRefresh() {
        this.stopAutoRefresh(); // Clear any existing interval

        this.autoRefreshInterval = setInterval(() => {
            this.refreshCurrentSection();
        }, CONFIG.UI.AUTO_REFRESH_INTERVAL);

        // Show visual indicator
        this.showAutoRefreshIndicator();
    }

    stopAutoRefresh() {
        if (this.autoRefreshInterval) {
            clearInterval(this.autoRefreshInterval);
            this.autoRefreshInterval = null;
        }

        this.hideAutoRefreshIndicator();
    }

    showAutoRefreshIndicator() {
        let indicator = document.querySelector('.auto-refresh-indicator');
        if (!indicator) {
            indicator = document.createElement('div');
            indicator.className = 'auto-refresh-indicator';
            indicator.innerHTML = '<i class="fas fa-sync fa-spin"></i> Auto-refreshing';
            document.body.appendChild(indicator);
        }
        indicator.style.display = 'block';
    }

    hideAutoRefreshIndicator() {
        const indicator = document.querySelector('.auto-refresh-indicator');
        if (indicator) {
            indicator.style.display = 'none';
        }
    }

    refreshCurrentSection() {
        const refreshBtn = document.getElementById('refresh-data');
        if (refreshBtn) {
            refreshBtn.classList.add('refreshing');
            const icon = refreshBtn.querySelector('i');
            if (icon) {
                icon.style.animation = 'spin 1s linear infinite';
            }
        }

        // Refresh current section data
        switch (this.currentSection) {
            case 'dashboard':
                this.loadDashboardData();
                break;
            case 'network':
                this.loadNetworkData();
                break;
            case 'alerts':
                this.loadAlertsData();
                break;
            case 'transactions':
                this.loadTransactionsData();
                break;
            case 'ml-analysis':
                this.loadMLAnalysisData();
                break;
        }

        // Remove refresh animation after delay
        setTimeout(() => {
            if (refreshBtn) {
                refreshBtn.classList.remove('refreshing');
                const icon = refreshBtn.querySelector('i');
                if (icon) {
                    icon.style.animation = '';
                }
            }
        }, 1000);
    }

    handleKeyboardShortcuts(e) {
        // Ctrl/Cmd + shortcuts
        if (e.ctrlKey || e.metaKey) {
            switch (e.key) {
                case '1':
                    e.preventDefault();
                    this.showSection('dashboard');
                    break;
                case '2':
                    e.preventDefault();
                    this.showSection('network');
                    break;
                case '3':
                    e.preventDefault();
                    this.showSection('ml-analysis');
                    break;
                case '4':
                    e.preventDefault();
                    this.showSection('alerts');
                    break;
                case '5':
                    e.preventDefault();
                    this.showSection('transactions');
                    break;
                case 'r':
                    e.preventDefault();
                    this.refreshCurrentSection();
                    break;
                case 'f':
                    e.preventDefault();
                    const searchInput = document.getElementById('global-search');
                    if (searchInput) {
                        searchInput.focus();
                    }
                    break;
            }
        }

        // Function keys
        switch (e.key) {
            case 'F5':
                e.preventDefault();
                this.refreshCurrentSection();
                break;
        }
    }

    handleConnectionChange(connected) {
        if (connected) {
            Utils.showToast('Real-time connection restored', 'success');
        } else {
            Utils.showToast('Real-time connection lost', 'warning');
        }
    }

    closeModals() {
        const modals = document.querySelectorAll('.modal');
        modals.forEach(modal => {
            modal.style.display = 'none';
        });
    }

    // User Preferences Management
    loadUserPreferences() {
        const preferences = Utils.getFromStorage(CONFIG.STORAGE.USER_PREFERENCES, {});
        
        if (preferences.autoRefreshEnabled) {
            this.toggleAutoRefresh();
        }
        
        if (preferences.lastSection && window.location.hash === '') {
            this.showSection(preferences.lastSection);
        }
        
        // Handle URL hash navigation
        if (window.location.hash) {
            const section = window.location.hash.substring(1);
            if (document.getElementById(`${section}-section`)) {
                this.showSection(section);
            }
        }
    }

    saveUserPreference(key, value) {
        const preferences = Utils.getFromStorage(CONFIG.STORAGE.USER_PREFERENCES, {});
        preferences[key] = value;
        Utils.saveToStorage(CONFIG.STORAGE.USER_PREFERENCES, preferences);
    }

    // Application lifecycle methods
    onBeforeUnload() {
        // Save current state
        this.saveUserPreference('lastActiveTime', Date.now());
        
        // Stop auto-refresh
        this.stopAutoRefresh();
        
        // Disconnect WebSocket gracefully
        if (window.WebSocketManager) {
            window.WebSocketManager.disconnect();
        }
    }

    onPageShow() {
        // Restore connection and refresh data when page becomes visible
        if (document.visibilityState === 'visible') {
            if (window.WebSocketManager && !window.WebSocketManager.isConnected) {
                window.WebSocketManager.reconnect();
            }
            
            this.refreshCurrentSection();
        }
    }
}

// Initialize application when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.app = new NexusShieldApp();
    
    // Handle browser navigation
    window.addEventListener('popstate', (e) => {
        if (window.location.hash) {
            const section = window.location.hash.substring(1);
            if (document.getElementById(`${section}-section`)) {
                window.app.showSection(section);
            }
        }
    });
    
    // Handle page lifecycle events
    window.addEventListener('beforeunload', () => {
        window.app.onBeforeUnload();
    });
    
    document.addEventListener('visibilitychange', () => {
        window.app.onPageShow();
    });
});

// Handle service worker registration for future PWA features
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        navigator.serviceWorker.register('/sw.js')
            .then(registration => {
                console.log('SW registered: ', registration);
            })
            .catch(registrationError => {
                console.log('SW registration failed: ', registrationError);
            });
    });
}