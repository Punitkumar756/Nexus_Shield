# Nexus-Shield Frontend

Modern, responsive web interface for the Nexus-Shield fraud detection system.

## Features

- **Real-time Dashboard**: Live metrics and system health monitoring
- **Interactive Network Visualization**: Cytoscape.js powered graph visualization
- **Machine Learning Interface**: Model training, prediction, and analysis tools
- **Alert Management**: Comprehensive alert handling and resolution
- **Transaction Monitoring**: Real-time transaction tracking and analysis
- **Responsive Design**: Works perfectly on desktop, tablet, and mobile

## Technology Stack

- **Vanilla JavaScript**: No framework dependencies, pure performance
- **CSS3 with CSS Variables**: Modern styling with dark theme support
- **Chart.js**: Beautiful, responsive charts and graphs
- **Cytoscape.js**: Interactive network graph visualization
- **Plotly.js**: Advanced statistical charts and 3D visualizations
- **WebSocket**: Real-time data streaming
- **Service Worker**: Offline capability and performance optimization

## Quick Start

### Prerequisites

- Modern web browser (Chrome 70+, Firefox 65+, Safari 12+)
- Web server (for development: Python's http.server, Node's serve, etc.)

### Development Setup

1. **Clone and navigate**
   ```bash
   git clone <repository-url>
   cd Nexus-Shield/frontend
   ```

2. **Start a local server**
   ```bash
   # Python 3
   python -m http.server 8080
   
   # Python 2
   python -m SimpleHTTPServer 8080
   
   # Node.js (install serve first: npm install -g serve)
   serve -p 8080
   
   # PHP
   php -S localhost:8080
   ```

3. **Open in browser**
   ```
   http://localhost:8080
   ```

### Backend Configuration

Make sure the backend is running on `http://127.0.0.1:8000` or update the API configuration in `js/config.js`:

```javascript
const CONFIG = {
    API_BASE_URL: 'http://your-backend-url/api/v1',
    WS_URL: 'ws://your-backend-url/ws',
    // ... other config
};
```

## Project Structure

```
frontend/
├── index.html              # Main application HTML
├── styles/
│   ├── main.css           # Core styles and layout
│   ├── dashboard.css      # Dashboard specific styles  
│   ├── network.css        # Network visualization styles
│   └── alerts.css         # Alerts and notifications styles
├── js/
│   ├── config.js          # Application configuration
│   ├── api.js             # API service layer
│   ├── websocket.js       # WebSocket connection management
│   ├── utils.js           # Utility functions
│   ├── main.js            # Main application logic
│   ├── dashboard.js       # Dashboard management
│   ├── network.js         # Network visualization
│   ├── ml-analysis.js     # ML analysis interface
│   ├── alerts.js          # Alert management
│   └── transactions.js    # Transaction monitoring
├── assets/
│   ├── icons/             # Application icons
│   ├── images/            # Images and graphics
│   └── fonts/             # Custom fonts (if any)
└── README.md              # This file
```

## Core Features

### 1. Real-time Dashboard

The dashboard provides a comprehensive overview of system status:

- **Key Metrics**: High-risk accounts, suspicious transactions, detected networks, transaction volume
- **Live Charts**: Transaction volume trends, risk distribution, mule detection patterns
- **System Health**: Real-time status of ML models, graph analytics, and database
- **Recent Alerts**: Latest critical alerts with quick action buttons

### 2. Interactive Network Visualization

Advanced graph visualization powered by Cytoscape.js:

- **Dynamic Layout**: Multiple layout algorithms (force-directed, circular, hierarchical)
- **Risk-based Coloring**: Nodes colored by risk score with gradient mapping
- **Interactive Navigation**: Pan, zoom, click, and hover interactions
- **Real-time Updates**: Live network updates via WebSocket
- **Focus Mode**: Center view on specific accounts or subnetworks
- **Export Capabilities**: Save network images and data

### 3. Machine Learning Interface

Comprehensive ML model management:

- **Model Training**: Start LSTM training with custom parameters
- **Batch Prediction**: Analyze multiple accounts simultaneously
- **Individual Analysis**: Deep-dive analysis for specific accounts
- **Feature Importance**: Visualize which features drive predictions
- **Model Performance**: Confusion matrix, ROC curves, accuracy metrics
- **Burst Pattern Detection**: Identify dormancy-to-burst activity patterns

### 4. Alert Management System

Full-featured alert handling:

- **Severity Filtering**: Filter by Critical, High, Medium, Low severity
- **Status Management**: Open, Investigating, Resolved workflows
- **Quick Actions**: Acknowledge, resolve, and dismiss alerts
- **Search and Export**: Find specific alerts and export data
- **Real-time Notifications**: Browser notifications for critical alerts
- **Alert Details**: Comprehensive alert information with evidence

### 5. Transaction Monitoring

Real-time transaction oversight:

- **Live Feed**: Stream of incoming transactions
- **Risk Scoring**: Real-time risk assessment and highlighting  
- **Advanced Filtering**: Filter by amount, type, risk score, date range
- **Transaction Details**: Drill down into individual transactions
- **Suspicious Pattern Detection**: Automated flagging of irregular patterns
- **Export Functionality**: Export transaction data in multiple formats

## User Interface Design

### Design System

The interface follows a clean, professional design system optimized for financial data:

- **Color Palette**: 
  - Primary: Professional blue (#2563eb)
  - Success: Green (#10b981) 
  - Warning: Amber (#f59e0b)
  - Error: Red (#ef4444)
  - Critical: Dark red (#dc2626)

- **Typography**: 
  - Font Family: Inter (web font)
  - Hierarchy: Clear heading and body text sizing
  - Readability: Optimized contrast ratios

- **Layout**:
  - Header: Fixed navigation with search and status
  - Sidebar: Collapsible navigation (future enhancement)
  - Main: Dynamic content area with smooth transitions
  - Footer: Status information and links

### Responsive Breakpoints

```css
/* Mobile */
@media (max-width: 768px) { ... }

/* Tablet */
@media (max-width: 1024px) { ... }

/* Desktop */
@media (min-width: 1025px) { ... }
```

## JavaScript Architecture  

### Module Pattern

The application uses a modular architecture with clear separation of concerns:

```javascript
// Core modules
- CONFIG: Application configuration
- API: Service layer for backend communication  
- WebSocketManager: Real-time connection management
- Utils: Shared utility functions

// Feature modules  
- DashboardManager: Dashboard functionality
- NetworkManager: Network visualization
- AlertsManager: Alert system
- TransactionManager: Transaction monitoring
- MLAnalysisManager: ML interface
```

### Event System

Custom event system for loose coupling between components:

```javascript
// Register for updates
WebSocketManager.registerHandler('alert', handleNewAlert);

// Broadcast updates
WebSocketManager.broadcast({ type: 'network_update', data: {...} });
```

### State Management

Local storage based state persistence:

```javascript
// Save user preferences
Utils.saveToStorage('nexus_shield_preferences', preferences);

// Restore state on reload
const preferences = Utils.getFromStorage('nexus_shield_preferences', {});
```

## Performance Optimizations

### Code Optimizations
- **Debounced Search**: Prevents excessive API calls during typing
- **Throttled Scroll**: Optimizes scroll event handling
- **Lazy Loading**: Charts and visualizations load on demand
- **Connection Pooling**: Reuses WebSocket connections
- **Caching Strategy**: Local storage caching for reference data

### Network Optimizations
- **Request Batching**: Combines multiple API calls
- **Compression**: Gzip compression for all assets
- **CDN Assets**: External libraries loaded from CDN
- **Resource Hints**: Preload and prefetch optimization
- **Service Worker**: Future PWA capabilities

### Rendering Optimizations
- **Virtual Scrolling**: For large transaction lists
- **Animation Frame**: Smooth 60fps animations
- **CSS Transforms**: Hardware-accelerated animations
- **Chart Optimization**: Efficient data point rendering
- **Network Sampling**: Large networks sampled for performance

## Customization

### Themes

The application supports theme customization through CSS variables:

```css
:root {
    --primary-color: #2563eb;
    --bg-primary: #f8fafc;
    --text-primary: #1e293b;
    /* ... other variables */
}

/* Dark theme (future) */
[data-theme="dark"] {
    --bg-primary: #1e293b;
    --text-primary: #f8fafc;
    /* ... dark theme variables */
}
```

### Configuration

Key settings in `js/config.js`:

```javascript
const CONFIG = {
    // Feature flags
    FEATURES: {
        REAL_TIME_UPDATES: true,
        AUTO_REFRESH: true,
        NETWORK_VISUALIZATION: true,
        EXPORT_FUNCTIONALITY: true
    },
    
    // UI settings  
    UI: {
        AUTO_REFRESH_INTERVAL: 30000,
        MAX_NETWORK_NODES: 200,
        PAGINATION_SIZE: 25
    },
    
    // Chart settings
    CHARTS: {
        DEFAULT_COLORS: [...],
        RISK_COLORS: {...}
    }
};
```

## Browser Support

### Minimum Requirements
- Chrome 70+ (2018)
- Firefox 65+ (2019)  
- Safari 12+ (2018)
- Edge 79+ (2020)

### Progressive Enhancement
- Core functionality works without JavaScript
- Enhanced features require modern JavaScript
- Fallbacks provided for older browsers
- Graceful degradation for missing features

### Required Features
- ES6+ JavaScript (classes, arrow functions, modules)
- CSS Grid and Flexbox
- WebSocket support  
- localStorage and sessionStorage
- Fetch API
- Canvas and WebGL (for visualizations)

## Accessibility

### WCAG 2.1 Compliance
- **Level AA** compliance targeted
- **Keyboard Navigation**: Full keyboard accessibility
- **Screen Readers**: ARIA labels and descriptions
- **Color Contrast**: 4.5:1 minimum contrast ratio
- **Focus Management**: Clear focus indicators
- **Semantic HTML**: Proper heading hierarchy and landmarks

### Keyboard Shortcuts
- `Ctrl+1-5`: Navigate between sections
- `Ctrl+R`: Refresh current section
- `Ctrl+F`: Focus search box
- `Escape`: Close modals and dropdowns
- `Tab/Shift+Tab`: Navigate interactive elements

## Development Guidelines

### Code Style
```javascript
// Use camelCase for variables and functions
const userName = 'john_doe';

// Use PascalCase for classes
class NetworkManager { ... }

// Use UPPER_SNAKE_CASE for constants  
const API_BASE_URL = 'http://localhost:8000';

// Use descriptive names
function calculateRiskScore() { ... }
```

### Error Handling
```javascript
// Always handle async errors
try {
    const result = await API.getData();
} catch (error) {
    console.error('Operation failed:', error);
    Utils.showToast('Failed to load data', 'error');
}
```

### Performance Guidelines
- Minimize DOM queries (cache references)
- Use event delegation for dynamic content
- Debounce user input handlers
- Use requestAnimationFrame for animations
- Avoid memory leaks in event listeners

## Deployment

### Production Build
1. **Minify JavaScript** (using tools like UglifyJS or Terser)
2. **Optimize CSS** (using cssnano or similar)
3. **Compress Images** (using imagemin or similar) 
4. **Enable Gzip** compression on web server
5. **Set Cache Headers** for static assets
6. **Configure CSP** (Content Security Policy)

### CDN Configuration
```html
<!-- External libraries from CDN -->
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script src="https://unpkg.com/cytoscape@3.26.0/dist/cytoscape.min.js"></script>
<script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
```

### Security Headers
```nginx
# Nginx security headers example
add_header X-Frame-Options "SAMEORIGIN" always;
add_header X-Content-Type-Options "nosniff" always;  
add_header X-XSS-Protection "1; mode=block" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
```

## Future Enhancements

### Planned Features
- **Progressive Web App** (PWA) with offline capability
- **Dark Mode** theme support
- **Advanced Filtering** with saved filter sets
- **Dashboard Customization** with drag-and-drop widgets
- **Multi-language Support** with i18n framework
- **Advanced Visualizations** including 3D network graphs
- **Mobile App** using React Native or Flutter

### Technical Improvements  
- **TypeScript Migration** for better type safety
- **Module Bundling** with Webpack or Vite
- **Unit Testing** with Jest or Vitest
- **E2E Testing** with Cypress or Playwright
- **Performance Monitoring** with web vitals tracking
- **A11y Testing** automated accessibility checks

## License

This project is licensed under the MIT License.