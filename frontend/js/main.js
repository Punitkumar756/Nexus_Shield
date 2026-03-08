// Main Application JavaScript v2.0 – dark mode, enhanced shortcuts, version banner
class NexusShieldApp {
    constructor() {
        this.currentSection = 'dashboard';
        this.autoRefreshInterval = null;
        this.isAutoRefreshEnabled = false;
        this._darkMode = false;

        this.init();
    }

    init() {
        this.setupNavigationHandlers();
        this.setupGlobalEventListeners();
        this.loadUserPreferences();
        this.initializeComponents();
        this.showSection('dashboard');
        this._applyDarkMode(localStorage.getItem(CONFIG.UI.DARK_MODE_KEY) === 'true');

        console.log(`${CONFIG.APP_NAME} v${CONFIG.VERSION} initialized`);
    }

    // ── Dark mode ───────────────────────────────────────────────────────
    toggleDarkMode() {
        this._applyDarkMode(!this._darkMode);
    }

    _applyDarkMode(on) {
        this._darkMode = on;
        document.body.classList.toggle('dark-mode', on);
        localStorage.setItem(CONFIG.UI.DARK_MODE_KEY, on);
        const btn = document.getElementById('dark-mode-toggle');
        if (btn) {
            btn.innerHTML = on ? '<i class="fas fa-sun"></i>' : '<i class="fas fa-moon"></i>';
            btn.title = on ? 'Switch to light mode' : 'Switch to dark mode';
        }
    }

    // ── Navigation ──────────────────────────────────────────────────────
    setupNavigationHandlers() {
        document.querySelectorAll('.nav-link').forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                const section = link.dataset.section;
                if (section && section !== this.currentSection) this.showSection(section);
            });
        });
    }

    setupGlobalEventListeners() {
        // Search
        const globalSearch = document.getElementById('global-search');
        if (globalSearch) {
            globalSearch.addEventListener('input', Utils.debounce((e) => {
                const q = e.target.value.trim();
                if (q.length > 2) this.performGlobalSearch(q);
            }, 300));
        }

        // Buttons
        document.getElementById('refresh-data')?.addEventListener('click', () => this.refreshCurrentSection());
        document.getElementById('auto-refresh-toggle')?.addEventListener('click', () => this.toggleAutoRefresh());
        document.getElementById('dark-mode-toggle')?.addEventListener('click', () => this.toggleDarkMode());

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => this.handleKeyboardShortcuts(e));

        // Modals
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('close') || e.target.classList.contains('modal')) this.closeModals();
        });
        document.addEventListener('keydown', (e) => { if (e.key === 'Escape') this.closeModals(); });

        // WS connection
        if (window.WebSocketMgr) {
            window.WebSocketMgr.registerHandler('connection', (d) => this.handleConnectionChange(d.connected));
        }
    }

    showSection(sectionName) {
        document.querySelectorAll('.content-section').forEach(s => s.classList.remove('active'));
        const target = document.getElementById(`${sectionName}-section`);
        if (target) target.classList.add('active');

        document.querySelectorAll('.nav-link').forEach(l => {
            l.classList.toggle('active', l.dataset.section === sectionName);
        });

        this.currentSection = sectionName;
        this.handleSectionChange(sectionName);

        if (window.history?.pushState) window.history.pushState(null, null, `#${sectionName}`);
        this.saveUserPreference('lastSection', sectionName);
    }

    initializeComponents() {
        // Managers are initialized lazily on section show
    }

    handleSectionChange(section) {
        switch (section) {
            case 'dashboard':     this.loadDashboardData(); break;
            case 'network':       this.loadNetworkData(); break;
            case 'alerts':        this.loadAlertsData(); break;
            case 'transactions':  this.loadTransactionsData(); break;
            case 'ml-analysis':   this.loadMLAnalysisData(); break;
        }
    }

    // ── Data loaders (delegates to managers if present) ─────────────────
    async loadDashboardData() { window.dashboardManager?.loadData?.(); }
    async loadNetworkData()   { window.networkManager?.loadData?.(); }
    async loadAlertsData()    { window.alertsManager?.loadData?.(); }
    async loadTransactionsData() { window.transactionManager?.loadData?.(); }
    async loadMLAnalysisData()   { window.mlAnalysisManager?.loadData?.(); }

    // ── Search ──────────────────────────────────────────────────────────
    async performGlobalSearch(query) {
        // Client-side search across visible tables or a backend search endpoint
        console.log('Global search:', query);
    }

    // ── Auto-refresh ────────────────────────────────────────────────────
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
        this.stopAutoRefresh();
        this.autoRefreshInterval = setInterval(() => this.refreshCurrentSection(), CONFIG.UI.AUTO_REFRESH_INTERVAL);
    }

    stopAutoRefresh() {
        if (this.autoRefreshInterval) { clearInterval(this.autoRefreshInterval); this.autoRefreshInterval = null; }
    }

    refreshCurrentSection() {
        const btn = document.getElementById('refresh-data');
        const icon = btn?.querySelector('i');
        if (icon) icon.style.animation = 'spin 1s linear infinite';
        this.handleSectionChange(this.currentSection);
        setTimeout(() => { if (icon) icon.style.animation = ''; }, 1000);
    }

    // ── Keyboard shortcuts ──────────────────────────────────────────────
    handleKeyboardShortcuts(e) {
        if (e.ctrlKey || e.metaKey) {
            switch (e.key) {
                case '1': e.preventDefault(); this.showSection('dashboard'); break;
                case '2': e.preventDefault(); this.showSection('network'); break;
                case '3': e.preventDefault(); this.showSection('ml-analysis'); break;
                case '4': e.preventDefault(); this.showSection('alerts'); break;
                case '5': e.preventDefault(); this.showSection('transactions'); break;
                case 'r': e.preventDefault(); this.refreshCurrentSection(); break;
                case 'f': e.preventDefault(); document.getElementById('global-search')?.focus(); break;
                case 'd': e.preventDefault(); this.toggleDarkMode(); break;
            }
        }
        if (e.key === 'F5') { e.preventDefault(); this.refreshCurrentSection(); }
    }

    handleConnectionChange(connected) {
        Utils.showToast(connected ? 'Real-time connection restored' : 'Real-time connection lost', connected ? 'success' : 'warning');
    }

    closeModals() {
        document.querySelectorAll('.modal').forEach(m => m.style.display = 'none');
    }

    // ── Preferences ─────────────────────────────────────────────────────
    loadUserPreferences() {
        const prefs = Utils.getFromStorage(CONFIG.STORAGE.USER_PREFERENCES, {});
        if (prefs.autoRefreshEnabled) this.toggleAutoRefresh();
        if (window.location.hash) {
            const s = window.location.hash.substring(1);
            if (document.getElementById(`${s}-section`)) this.showSection(s);
        } else if (prefs.lastSection) {
            this.showSection(prefs.lastSection);
        }
    }

    saveUserPreference(key, value) {
        const prefs = Utils.getFromStorage(CONFIG.STORAGE.USER_PREFERENCES, {});
        prefs[key] = value;
        Utils.saveToStorage(CONFIG.STORAGE.USER_PREFERENCES, prefs);
    }

    onBeforeUnload() {
        this.saveUserPreference('lastActiveTime', Date.now());
        this.stopAutoRefresh();
        window.WebSocketMgr?.disconnect();
    }

    onPageShow() {
        if (document.visibilityState === 'visible') {
            if (window.WebSocketMgr && !window.WebSocketMgr.isConnected) window.WebSocketMgr.reconnect();
            this.refreshCurrentSection();
        }
    }
}

// ── Bootstrap ───────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    window.app = new NexusShieldApp();
    window.addEventListener('popstate', () => {
        if (window.location.hash) {
            const s = window.location.hash.substring(1);
            if (document.getElementById(`${s}-section`)) window.app.showSection(s);
        }
    });
    window.addEventListener('beforeunload', () => window.app.onBeforeUnload());
    document.addEventListener('visibilitychange', () => window.app.onPageShow());
});