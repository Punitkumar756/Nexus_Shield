// Utility Functions v2.0
class Utils {
    // ── Number / Currency / Percentage ───────────────────────────────────
    static formatNumber(number, options = {}) {
        return new Intl.NumberFormat('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 2, ...options }).format(number);
    }

    static formatCurrency(amount, currency = 'USD') {
        return new Intl.NumberFormat('en-US', { style: 'currency', currency, minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(amount);
    }

    static formatPercentage(value, dp = 1) { return `${(value * 100).toFixed(dp)}%`; }

    static formatRiskScore(score) {
        let level = 'low', color = CONFIG.CHARTS.RISK_COLORS.LOW;
        if (score >= CONFIG.RISK_THRESHOLDS.HIGH)       { level = 'critical'; color = CONFIG.CHARTS.RISK_COLORS.CRITICAL; }
        else if (score >= CONFIG.RISK_THRESHOLDS.MEDIUM) { level = 'high';     color = CONFIG.CHARTS.RISK_COLORS.HIGH; }
        else if (score >= CONFIG.RISK_THRESHOLDS.LOW)    { level = 'medium';   color = CONFIG.CHARTS.RISK_COLORS.MEDIUM; }
        return { value: score.toFixed(3), level, color, percentage: (score * 100).toFixed(1) };
    }

    // ── Date / Time ─────────────────────────────────────────────────────
    static formatDateTime(dateString, format = 'full') {
        const date = new Date(dateString);
        const opts = {
            full:  { year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' },
            short: { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' },
            date:  { year: 'numeric', month: '2-digit', day: '2-digit' },
            time:  { hour: '2-digit', minute: '2-digit', second: '2-digit' }
        };
        return date.toLocaleString('en-US', opts[format] || opts.full);
    }

    static getRelativeTime(dateString) {
        const diff = Date.now() - new Date(dateString).getTime();
        const s = Math.floor(diff / 1000), m = Math.floor(s / 60), h = Math.floor(m / 60), d = Math.floor(h / 24);
        if (d > 0) return `${d} day${d > 1 ? 's' : ''} ago`;
        if (h > 0) return `${h} hour${h > 1 ? 's' : ''} ago`;
        if (m > 0) return `${m} minute${m > 1 ? 's' : ''} ago`;
        return 'Just now';
    }

    // ── Functional helpers ──────────────────────────────────────────────
    static debounce(func, delay) {
        let t;
        return function (...args) { clearTimeout(t); t = setTimeout(() => func.apply(this, args), delay); };
    }

    static throttle(func, delay) {
        let blocked = false;
        return function (...args) {
            if (blocked) return;
            func.apply(this, args);
            blocked = true;
            setTimeout(() => blocked = false, delay);
        };
    }

    // ── Toast notifications ─────────────────────────────────────────────
    static showToast(message, type = 'info', duration = CONFIG.UI.TOAST_DURATION) {
        let container = document.getElementById('toast-container');
        if (!container) {
            container = document.createElement('div');
            container.id = 'toast-container';
            container.style.cssText = 'position:fixed;top:100px;right:20px;z-index:2000;display:flex;flex-direction:column;gap:10px;';
            document.body.appendChild(container);
        }

        const icons = { success: 'fa-check-circle', error: 'fa-exclamation-circle', warning: 'fa-exclamation-triangle', info: 'fa-info-circle' };
        const borderVar = { success: 'success', error: 'error', warning: 'warning', info: 'primary' }[type] || 'primary';

        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.innerHTML = `<i class="fas ${icons[type] || icons.info}"></i><span>${message}</span><button class="toast-close" onclick="this.parentElement.remove()"><i class="fas fa-times"></i></button>`;
        toast.style.cssText = `background:var(--bg-secondary);color:var(--text-primary);padding:12px 16px;border-radius:8px;box-shadow:var(--shadow-lg);border-left:4px solid var(--${borderVar}-color);display:flex;align-items:center;gap:8px;min-width:300px;max-width:500px;transform:translateX(100%);transition:transform .3s ease;`;
        container.appendChild(toast);
        requestAnimationFrame(() => { toast.style.transform = 'translateX(0)'; });
        setTimeout(() => { toast.style.transform = 'translateX(100%)'; setTimeout(() => toast.remove(), 300); }, duration);
        return toast;
    }

    // ── Local storage ───────────────────────────────────────────────────
    static saveToStorage(key, data) { try { localStorage.setItem(key, JSON.stringify(data)); } catch (e) { console.warn('Storage save failed', e); } }
    static getFromStorage(key, def = null) { try { const v = localStorage.getItem(key); return v ? JSON.parse(v) : def; } catch { return def; } }
    static removeFromStorage(key) { try { localStorage.removeItem(key); } catch {} }

    // ── Dark mode helpers ───────────────────────────────────────────────
    static isDarkMode() { return document.body.classList.contains('dark-mode'); }

    static getChartTextColor()  { return this.isDarkMode() ? '#e0e0e0' : '#333'; }
    static getChartGridColor()  { return this.isDarkMode() ? '#444'    : '#eee'; }
    static getChartBgColor()    { return this.isDarkMode() ? '#1e1e2f' : '#fff'; }

    /** Return a Chart.js–compatible options patch for current theme */
    static chartThemePatch() {
        const txt = this.getChartTextColor(), grid = this.getChartGridColor();
        return {
            plugins: { legend: { labels: { color: txt } } },
            scales: {
                x: { ticks: { color: txt }, grid: { color: grid } },
                y: { ticks: { color: txt }, grid: { color: grid } }
            }
        };
    }

    // ── Color utilities ─────────────────────────────────────────────────
    static hexToRgba(hex, alpha = 1) {
        const r = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
        return r ? `rgba(${parseInt(r[1],16)},${parseInt(r[2],16)},${parseInt(r[3],16)},${alpha})` : hex;
    }

    static getRiskColor(riskScore) {
        if (riskScore >= CONFIG.RISK_THRESHOLDS.HIGH)   return CONFIG.CHARTS.RISK_COLORS.CRITICAL;
        if (riskScore >= CONFIG.RISK_THRESHOLDS.MEDIUM) return CONFIG.CHARTS.RISK_COLORS.HIGH;
        if (riskScore >= CONFIG.RISK_THRESHOLDS.LOW)    return CONFIG.CHARTS.RISK_COLORS.MEDIUM;
        return CONFIG.CHARTS.RISK_COLORS.LOW;
    }

    /** Generate a deterministic HSL color for community ID */
    static communityColor(id) {
        const colors = CONFIG.NETWORK?.COMMUNITY_COLORS;
        if (colors?.length) return colors[id % colors.length];
        return `hsl(${(id * 137) % 360}, 65%, 55%)`;
    }

    // ── ID & validation ─────────────────────────────────────────────────
    static generateId(prefix = 'id') { return `${prefix}_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`; }
    static validateEmail(email) { return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email); }
    static validateAccountNumber(n) { return /^[A-Z0-9]{6,20}$/.test((n || '').toUpperCase()); }
    static validateAmount(a) { return !isNaN(parseFloat(a)) && isFinite(a) && parseFloat(a) >= 0; }

    // ── Array helpers ───────────────────────────────────────────────────
    static groupBy(arr, key) { return arr.reduce((g, i) => { (g[i[key]] = g[i[key]] || []).push(i); return g; }, {}); }

    static sortBy(arr, key, dir = 'asc') {
        return [...arr].sort((a, b) => dir === 'asc' ? (a[key] < b[key] ? -1 : a[key] > b[key] ? 1 : 0) : (a[key] > b[key] ? -1 : a[key] < b[key] ? 1 : 0));
    }

    static filterBy(arr, filters) {
        return arr.filter(item => Object.entries(filters).every(([k, v]) => {
            if (v == null || v === '') return true;
            if (typeof v === 'string') return item[k]?.toString().toLowerCase().includes(v.toLowerCase());
            if (Array.isArray(v)) return v.includes(item[k]);
            return item[k] === v;
        }));
    }

    /** Chunk an array into groups of `size` */
    static chunk(arr, size) {
        const out = [];
        for (let i = 0; i < arr.length; i += size) out.push(arr.slice(i, i + size));
        return out;
    }

    /** Return unique values by optional key */
    static unique(arr, key) {
        if (!key) return [...new Set(arr)];
        const seen = new Set();
        return arr.filter(i => { const v = i[key]; if (seen.has(v)) return false; seen.add(v); return true; });
    }

    // ── DOM helpers ─────────────────────────────────────────────────────
    static createElement(tag, className, innerHTML) { const el = document.createElement(tag); if (className) el.className = className; if (innerHTML) el.innerHTML = innerHTML; return el; }
    static removeElement(el) { el?.parentNode?.removeChild(el); }
    static show(el) { if (el) el.style.display = 'block'; }
    static hide(el) { if (el) el.style.display = 'none'; }
    static toggle(el) { if (el) el.style.display = el.style.display === 'none' ? 'block' : 'none'; }

    // ── Animation ───────────────────────────────────────────────────────
    static fadeIn(el, dur = 300) {
        if (!el) return; el.style.opacity = '0'; el.style.display = 'block';
        let start = null;
        const step = (ts) => { if (!start) start = ts; el.style.opacity = Math.min((ts - start) / dur, 1); if (ts - start < dur) requestAnimationFrame(step); };
        requestAnimationFrame(step);
    }

    static fadeOut(el, dur = 300) {
        if (!el) return; const init = parseFloat(getComputedStyle(el).opacity) || 1; let start = null;
        const step = (ts) => { if (!start) start = ts; el.style.opacity = init * (1 - Math.min((ts - start) / dur, 1)); if (ts - start < dur) requestAnimationFrame(step); else el.style.display = 'none'; };
        requestAnimationFrame(step);
    }

    // ── File helpers ────────────────────────────────────────────────────
    static downloadFile(data, filename, type = 'application/json') {
        const url = URL.createObjectURL(new Blob([data], { type }));
        const a = document.createElement('a'); a.href = url; a.download = filename;
        document.body.appendChild(a); a.click(); a.remove(); URL.revokeObjectURL(url);
    }

    static readFileAsText(file) {
        return new Promise((res, rej) => { const r = new FileReader(); r.onload = e => res(e.target.result); r.onerror = rej; r.readAsText(file); });
    }

    // ── URL helpers ─────────────────────────────────────────────────────
    static getQueryParams() { return Object.fromEntries(new URLSearchParams(window.location.search)); }
    static setQueryParam(key, value) { const u = new URL(window.location); u.searchParams.set(key, value); window.history.replaceState({}, '', u); }

    // ── Math / Stats ────────────────────────────────────────────────────
    static clamp(v, min, max) { return Math.min(Math.max(v, min), max); }
    static lerp(a, b, t) { return a + (b - a) * t; }
    static roundTo(v, d) { const f = 10 ** d; return Math.round(v * f) / f; }

    static calculateMean(vals) { return vals.reduce((s, v) => s + v, 0) / vals.length; }
    static calculateMedian(vals) {
        const s = [...vals].sort((a, b) => a - b), m = Math.floor(s.length / 2);
        return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
    }
    static calculateStandardDeviation(vals) {
        const mean = this.calculateMean(vals);
        return Math.sqrt(this.calculateMean(vals.map(v => (v - mean) ** 2)));
    }

    /** Percentile (0–100) of a sorted-or-unsorted array */
    static percentile(vals, p) {
        const s = [...vals].sort((a, b) => a - b);
        const i = (p / 100) * (s.length - 1);
        const lo = Math.floor(i), hi = Math.ceil(i);
        return lo === hi ? s[lo] : s[lo] + (s[hi] - s[lo]) * (i - lo);
    }

    // ── Network / Performance ───────────────────────────────────────────
    static isOnline() { return navigator.onLine; }
    static waitForOnline() { return new Promise(r => navigator.onLine ? r() : window.addEventListener('online', r, { once: true })); }

    static measure(name, fn) { const t = performance.now(); const r = fn(); console.log(`${name}: ${(performance.now() - t).toFixed(2)}ms`); return r; }
    static async measureAsync(name, fn) { const t = performance.now(); const r = await fn(); console.log(`${name}: ${(performance.now() - t).toFixed(2)}ms`); return r; }

    // ── Clipboard ───────────────────────────────────────────────────────
    static async copyToClipboard(text) {
        try { await navigator.clipboard.writeText(text); this.showToast('Copied to clipboard', 'success'); }
        catch { this.showToast('Copy failed', 'error'); }
    }
}

window.Utils = Utils;