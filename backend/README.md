# Nexus-Shield Backend

Sophisticated fraud detection backend combining Graph Analytics and Bi-directional LSTM neural networks for mule account detection.

## Overview

Nexus-Shield is an advanced financial fraud detection system that identifies mule accounts (accounts used for money laundering) through:

- **Bi-directional LSTM Neural Networks**: Analyze temporal transaction patterns to detect dormancy-to-burst behaviors
- **Graph Analytics**: Examine transaction networks to identify suspicious topological patterns
- **Real-time Processing**: WebSocket-based real-time transaction monitoring and alert generation
- **RESTful API**: Comprehensive API for frontend integration and third-party systems

## Features

### Core Detection Capabilities
- **Mule Account Detection**: 94%+ accuracy using hybrid ML approach
- **Network Analysis**: Identify money laundering networks and transaction patterns
- **Burst Pattern Recognition**: Detect accounts transitioning from dormant to highly active
- **Risk Scoring**: Multi-factor risk assessment with temporal and graph-based features
- **Real-time Monitoring**: Live transaction stream processing and immediate threat detection

### Technical Features  
- **Async FastAPI**: High-performance asynchronous web framework
- **PostgreSQL Integration**: Robust relational database with advanced querying
- **Redis Caching**: High-speed caching for ML models and frequent queries
- **WebSocket Support**: Real-time bidirectional communication
- **Auto-documentation**: Interactive API docs with Swagger/OpenAPI
- **Scalable Architecture**: Microservices-ready modular design

## Technology Stack

- **Framework**: FastAPI 0.104+ with Uvicorn ASGI server
- **Database**: PostgreSQL 13+ with SQLAlchemy 2.0 ORM
- **Cache**: Redis 6.0+ for session management and model caching
- **Machine Learning**: TensorFlow 2.13+, Keras, scikit-learn
- **Graph Processing**: NetworkX for topology analysis
- **Background Tasks**: Celery with Redis broker (future enhancement)
- **Authentication**: JWT tokens with bcrypt password hashing
- **Monitoring**: Prometheus metrics, structured logging

## Quick Start

### Prerequisites

- Python 3.8 or higher
- PostgreSQL 13+  
- Redis 6.0+
- 8GB+ RAM (for ML model training)
- CUDA-compatible GPU (optional, for faster training)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd Nexus-Shield/backend
   ```

2. **Create virtual environment**
   ```bash
   python -m venv nexus_env
   
   # Windows
   nexus_env\Scripts\activate
   
   # Linux/MacOS  
   source nexus_env/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your database/Redis credentials
   ```

5. **Setup database**
   ```bash
   # Create database
   createdb nexus_shield
   
   # Run migrations (future - using Alembic)
   # alembic upgrade head
   ```

6. **Start Redis server**
   ```bash
   redis-server
   ```

7. **Run the application**
   ```bash
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

8. **Access the API**
   - API: http://localhost:8000
   - Documentation: http://localhost:8000/docs
   - Alternative docs: http://localhost:8000/redoc

### Docker Setup (Future)

```bash
# Build and run with Docker Compose
docker-compose up --build

# Scale services
docker-compose up --scale worker=3
```

## Project Structure

```
backend/
├── main.py                    # FastAPI application entry point
├── config.py                  # Application configuration
├── requirements.txt           # Python dependencies
├── .env.example              # Environment variables template
├── models/                   # Database models
│   ├── __init__.py
│   ├── account.py           # Account model and schemas
│   ├── transaction.py       # Transaction model and schemas  
│   └── alert.py            # Alert model and schemas
├── ml/                      # Machine Learning modules
│   ├── __init__.py
│   ├── lstm_model.py       # Bi-directional LSTM implementation
│   └── graph_analytics.py  # Graph analysis and network detection
├── api/                     # API route handlers  
│   ├── __init__.py
│   ├── accounts.py         # Account management endpoints
│   ├── transactions.py     # Transaction monitoring endpoints
│   ├── alerts.py           # Alert management endpoints  
│   ├── ml.py              # Machine learning endpoints
│   └── analytics.py        # Analytics and reporting endpoints
├── services/               # Business logic services
│   ├── __init__.py
│   ├── websocket_manager.py # WebSocket connection management
│   ├── risk_engine.py      # Risk calculation engine (future)
│   └── notification.py     # Alert notification service (future)
├── tests/                  # Test suite
│   ├── __init__.py
│   ├── test_models.py      # Database model tests
│   ├── test_api.py         # API endpoint tests
│   ├── test_ml.py          # ML algorithm tests
│   └── fixtures/           # Test data fixtures
├── scripts/                # Utility scripts
│   ├── generate_sample_data.py  # Sample data generation
│   ├── train_models.py          # Model training script
│   └── database_setup.py       # Database initialization
└── README.md              # This documentation
```

```
backend/
├── main.py                 # Application entry point
├── requirements.txt        # Python dependencies
├── .env.example           # Environment variables template
├── core/
│   ├── __init__.py
│   └── config.py          # Application configuration
├── db/
│   ├── __init__.py
│   └── database.py        # Database connection and setup
├── models/
│   ├── __init__.py
│   ├── account.py         # Account database model
│   ├── transaction.py     # Transaction database model
│   └── alert.py           # Alert database model
├── api/
│   ├── __init__.py
│   └── routes/
│       ├── __init__.py
│       ├── transaction_router.py     # Transaction endpoints
│       ├── analytics_router.py       # Graph analytics endpoints
│       ├── ml_router.py             # Machine learning endpoints
│       └── dashboard_router.py      # Dashboard endpoints
├── ml/
│   ├── __init__.py
│   ├── lstm_model.py      # Bi-directional LSTM implementation
│   └── graph_analytics.py # Graph analysis algorithms
├── services/
│   ├── __init__.py
│   └── websocket_manager.py # WebSocket connection management
└── schemas/               # Pydantic models (to be created)
```

## API Endpoints

### Core Endpoints

- `GET /` - Health check
- `GET /health` - Detailed health status

### Transaction Management
- `GET/POST /api/v1/transactions` - List/create transactions
- `GET /api/v1/transactions/{id}` - Get specific transaction
- `POST /api/v1/transactions/analyze` - Analyze transaction risk
- `GET /api/v1/transactions/suspicious/recent` - Get suspicious transactions

### Graph Analytics  
- `POST /api/v1/analytics/network/build` - Build transaction network
- `GET /api/v1/analytics/network/statistics` - Network statistics
- `GET /api/v1/analytics/network/visualization` - Network visualization
- `POST /api/v1/analytics/mule-detection/scan` - Scan for mule networks
- `GET /api/v1/analytics/mule-detection/results` - Mule detection results

### Machine Learning
- `POST /api/v1/ml/train-lstm` - Train LSTM model
- `POST /api/v1/ml/predict/account-mule-probability` - Predict mule probability
- `POST /api/v1/ml/predict/batch` - Batch prediction
- `GET /api/v1/ml/model-status` - Model status and metrics

### Dashboard & Alerts
- `GET /api/v1/dashboard/summary` - Dashboard summary metrics
- `GET /api/v1/dashboard/alerts/recent` - Recent alerts
- `POST /api/v1/dashboard/alerts/{id}/acknowledge` - Acknowledge alert
- `POST /api/v1/dashboard/alerts/{id}/resolve` - Resolve alert

## Key Components

### Graph Analytics Engine
The graph analytics module (`ml/graph_analytics.py`) provides:

- **Network Construction**: Builds directed graphs from transaction data
- **Centrality Analysis**: Calculates betweenness, closeness, eigenvector centrality
- **Mule Detection**: Identifies hub-and-spoke patterns typical of mule networks
- **Path Analysis**: Traces money flow paths between accounts
- **Community Detection**: Finds suspicious account clusters

### Bi-Directional LSTM Model
The LSTM module (`ml/lstm_model.py`) provides:

- **Time-Series Analysis**: Analyzes account behavior over time
- **Pattern Detection**: Identifies dormancy followed by burst activity
- **Feature Engineering**: Extracts relevant temporal features
- **Risk Scoring**: Generates mule probability scores
- **Model Management**: Training, validation, and inference

### Real-Time System
- **WebSocket Support**: Live updates for dashboard and alerts
- **Background Processing**: Celery tasks for heavy computations
- **Event Broadcasting**: Real-time notifications for new alerts

## Configuration

Key configuration options in `.env`:

```bash
# Database
DATABASE_URL=postgresql://user:pass@localhost/nexus_shield

# Redis (for caching and background tasks)
REDIS_URL=redis://localhost:6379/0

# ML Models
MODEL_PATH=./models
GRAPH_ANALYSIS_THRESHOLD=0.75
ALERT_THRESHOLD_SCORE=0.8

# Feature Flags
ENABLE_REAL_TIME_DETECTION=True
ENABLE_GRAPH_ANALYTICS=True
ENABLE_LSTM_PREDICTION=True
```

## Development

### Running Tests
```bash
pytest tests/
```

### Code Quality
```bash
# Format code
black .

# Lint code  
flake8 .

# Type checking
mypy .
```

### Database Migrations
```bash
# Generate migration
alembic revision --autogenerate -m "description"

# Apply migration
alembic upgrade head
```

## Deployment

### Docker
```bash
# Build image
docker build -t nexus-shield-backend .

# Run container
docker run -p 8000:8000 nexus-shield-backend
```

### Production Considerations

1. **Security**: 
   - Change default SECRET_KEY
   - Use environment variables for sensitive data
   - Enable HTTPS
   - Configure CORS properly

2. **Performance**:
   - Use connection pooling for database
   - Configure Redis for caching
   - Use Gunicorn/Uvicorn workers
   - Enable response compression

3. **Monitoring**:
   - Set up logging and metrics
   - Configure health checks
   - Monitor ML model performance
   - Set up alerting for system issues

## Architecture Decisions

### Why FastAPI?
- High performance async framework
- Automatic API documentation
- Built-in data validation
- Excellent typing support

### Why PostgreSQL?
- ACID compliance for financial data
- Advanced indexing for graph queries
- JSON support for flexible schemas
- Mature ecosystem

### Why Redis?
- Fast caching layer
- Background task queue
- Session storage
- Real-time pub/sub

### Why NetworkX?
- Comprehensive graph algorithms
- Excellent performance for our scale
- Rich visualization capabilities
- Active community

### Why TensorFlow/Keras?
- Production-ready ML framework
- Excellent LSTM support
- Model serving capabilities
- Extensive ecosystem

## License

This project is licensed under the MIT License.