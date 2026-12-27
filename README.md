# Stock Market Anomaly Detection System

A learning project building toward real-time stock anomaly detection. The current system analyzes historical data; the roadmap stages reliable daily NSE batch processing before intraday streaming.

## 📊 What It Does

This system detects abnormal trading patterns in stock market data by:
1. Fetching historical stock data from Yahoo Finance
2. Engineering statistical features (volatility, momentum, price changes)
3. Comparing unsupervised anomaly detectors against known event dates
4. Simulating a Redis stream producer as preparation for a later intraday stage
5. Exposing results via a REST API with comprehensive endpoints

**Use Case**: Identify unusual market behavior for regulatory monitoring, risk management, or trading signal generation.

**Project roadmap**: See [ROADMAP.md](ROADMAP.md) for milestones through May 2028, June 2027 acceptance criteria for Indian equities, and the study plan.

---

## 🏗️ System Architecture

```
Data Layer → Processing Layer → Output Layer
     ↓              ↓                  ↓
  yfinance    Anomaly Detection    FastAPI
  (historical)   (ML model)         (REST)
     ↓              ↓                  ↓
 DataFrame      Redis Streams     Log File
                                   + API
```

**Data Flow**:
1. **Data Fetcher** (`data/fetcher.py`): Downloads OHLCV data with retry logic
2. **Feature Engineering** (`detector/anomaly.py`): Computes rolling statistics and z-scores
3. **Anomaly Detection**: Runs the configured detector; compare candidates with `detector.compare_models`
4. **Stream Producer** (`stream/producer.py`): Sends data to Redis Streams (simulation)
5. **REST API** (`api/main.py`): Serves anomalies via HTTP endpoints with pagination/filtering

---

## 📁 Project Structure

```
.
├── config.py                 # Configuration management (env vars)
├── .env.example              # Environment variable template
├── requirements.txt          # Production dependencies (cleaned)
│
├── data/
│   └── fetcher.py           # Yahoo Finance integration with error handling
│
├── detector/
│   └── anomaly.py           # ML model training and inference
│
├── stream/
│   └── producer.py          # Redis Streams producer with exponential backoff
│
├── api/
│   └── main.py              # FastAPI endpoints with validation
│
├── tests/
│   ├── test_detector.py     # Detector and feature tests
│   ├── test_compare_models.py
│   └── test_data_validation.py
│
└── .gitignore               # Local/generated files excluded from Git
```

---



## Quickstart
-git clone https://github.com/25je1158-droid/draft
-cd draft
-pip install -r requirements.txt
-python -m detector.anomaly
-python -m uvicorn api.main:app --reload



## 🚀 How to run?

### Prerequisites
- Python 3.8+
- Redis server (local or remote)
- ~50MB disk space for dependencies

### 1. Clone and Setup

```bash
git clone <repo-url>
cd stock-anomaly-detector

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy example config
cp .env.example .env

# Edit .env for your setup (optional, defaults work)
# STOCK_TICKER=AAPL
# REDIS_HOST=localhost
# REDIS_PORT=6379
```

### 3. Start Redis

```bash
# macOS/Linux
redis-server

# Docker
docker run -d -p 6379:6379 redis:latest

# Windows (if using Memurai)
memurai-server
```

### 4. Run the System

**Option A: Simple Detection (no streaming)**
```bash
# Fetch historical data and detect anomalies
python -m detector.anomaly
```

**Option B: With Real-time Streaming**
```bash
# Terminal 1: Start stream producer
python -m stream.producer

# Terminal 2: Start anomaly detection
python -m detector.anomaly

# Terminal 3: Start API server
python -m uvicorn api.main:app --reload
```

### 5. Access Results

```bash
# Via API
curl http://localhost:8000/anomalies
curl http://localhost:8000/anomalies/count
curl http://localhost:8000/status

# Interactive docs
open http://localhost:8000/docs
```

---

## 🔧 Configuration

All settings are environment-based (12-factor app compliance):

```bash
# Data
STOCK_TICKER=AAPL              # Stock symbol
DATA_PERIOD=2y                 # Historical period (1y, 2y, max, etc)

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_STREAM_NAME=stock_stream

# Streaming
STREAM_DELAY=0.3               # Delay between records (seconds)

# ML Model
ISOLATION_FOREST_CONTAMINATION=0.03  # Expected anomaly rate
ROLLING_WINDOW=20              # Days for rolling statistics

# API
API_HOST=0.0.0.0
API_PORT=8000
API_RELOAD=true

# Logging
LOG_DIR=logs
LOG_FILE=anomalies.log
```

See `.env.example` for full list.

---

## 📊 Features

### Data Processing
- ✅ **Automatic retry with exponential backoff** for network failures
- ✅ **Data validation** (missing values, outliers, schema)
- ✅ **Robust error handling** with detailed logging
- ✅ **Support for multiple tickers**

### Feature Engineering
- ✅ **Daily Spread**: High - Low (intraday volatility)
- ✅ **Rolling Mean/Std**: 20-day moving average
- ✅ **Z-Score**: Deviation from rolling mean (normalized)
- ✅ **Price Change %**: Daily percentage change

**Why These Features?**
- **Daily Spread**: Captures sudden volatility spikes (unusual trading ranges)
- **Z-Score**: Identifies prices far from normal behavior
- **Volume + Price Change**: Multi-dimensional anomaly detection

### ML Models
- **Isolation Forest**, **Local Outlier Factor**, and **One-Class SVM** are compared by `python -m detector.compare_models`.
- The benchmark trains on dates before a chronological cutoff and reports precision, recall, F1, false positives, and missed event dates on later data.
- The production detector remains Isolation Forest by default; change that only after reviewing a fresh comparison and the tradeoffs for the intended use.

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Health check / API info |
| `/health` | GET | Lightweight health check |
| `/status` | GET | Service status + config |
| `/anomalies` | GET | All anomalies (paginated) |
| `/anomalies/count` | GET | Total anomaly count |
| `/anomalies/latest` | GET | Most recent anomaly |
| `/anomalies/range` | GET | Filter by date range |
| `/anomalies/stats` | GET | Statistical summary |

**Example Responses**:

```json
GET /anomalies?limit=2

{
  "total": 15,
  "anomalies": [
    {
      "detected_at": "2026-06-29 15:35:24",
      "timestamp": "2023-03-14",
      "close": 148.22,
      "spread": 6.42,
      "z_score": -2.85,
      "score": -0.184,
      "change_pct": -0.051
    }
  ]
}
```

---

## 🧪 Testing

```bash
# Run full test suite
pytest tests/ -v

# Run specific test class
pytest tests/test_detector.py::TestCalculateFeatures -v

# Run with coverage
pytest tests/ --cov=detector --cov=api --cov=data
```

**Test Coverage**:
- ✅ Feature engineering (edge cases, NaN handling)
- ✅ Model training (reproducibility, parameter validation)
- ✅ Anomaly detection (contamination ratio, decision function)
- ✅ Data integrity (no unexpected data loss)
- ✅ Error handling (missing data, connection failures)

---

## 🔑 Key Design Decisions

### 1. **How the anomaly detector is selected**
- The production path currently uses Isolation Forest as a baseline, not because it has been proven best.
- Run `python -m detector.compare_models` to compare Isolation Forest, Local Outlier Factor, and One-Class SVM on a chronological holdout.
- The report ranks candidates by F1 and includes precision, recall, false positives, and missed event dates. Tune the decision to the cost of missed events versus false alarms rather than recall alone.
- The event CSV contains known event dates, not verified labels for every trading day. Unlisted days are treated as normal, so these metrics are a proxy and should not be presented as definitive market-anomaly accuracy.

### 2. **Redis Streams over Simple Queue**
- **Daily batch stage**: Redis adds little for a few stocks producing one row per market day; use a scheduled script and persistent state.
- **Redis Streams**: Kept as a later intraday preparation path, with persistent entries and replay capability.
- **Tradeoff**: Adds infrastructure that is not required until intraday ingestion.
- **Current status**: The Redis producer is a simulation, not a production real-time pipeline.

### 3. **Environment Variables for Configuration**
- **Hardcoded config**: Not portable, security risk, requires code change to adjust parameters
- **Environment variables**: Industry standard (12-factor app), supports Docker/Kubernetes, secrets-friendly
- **Tradeoff**: Slight learning curve for setup but enables CI/CD, multi-environment deployments

### 4. **Exponential Backoff Retry Logic**
- **No retry**: One network blip breaks the system
- **Fixed retry**: Can overwhelm servers if they're struggling
- **Exponential backoff**: Graceful degradation (1s → 2s → 4s delays), gives remote service time to recover
- **Tradeoff**: Slower recovery but prevents cascading failures

### 5. **Default Contamination = 3%**
- This is a configurable starting point, not a measured anomaly prevalence.
- The comparison command accepts `--contamination` so sensitivity can be checked consistently across candidates.
- A fixed rate may not fit every market regime; interpret holdout precision and recall before adjusting production settings.

### 6. **20-Day Rolling Window**
- **Too short (5 days)**: Noise, seasonal patterns not captured
- **Too long (60 days)**: Misses regime changes
- **20 days**: ~1 trading month, balances local + global patterns
- **Tradeoff**: Empirical choice; can validate with backtesting

### 7. **Pydantic Validation in API**
- **String parsing**: Error-prone, no type safety, hard to debug
- **Pydantic models**: Auto-validation, typed responses, OpenAPI documentation
- **Tradeoff**: Slightly more code but prevents bugs, documents API contracts

### 8. **File-Based Logging for Anomalies**
- **Database (PostgreSQL)**: Better for queries but adds deployment complexity
- **Log file**: Simple, works without external services, good for demos
- **Tradeoff**: Doesn't scale past 1M records; upgrade path to DB when needed

### 9. **Comprehensive Test Suite**
- **No tests**: Fast iteration but breaks easily, hard to refactor
- **Comprehensive tests**: Slower initial setup but confident changes, easier onboarding
- **Coverage areas**: Edge cases (NaN, single row), model reproducibility, error handling
- **Tradeoff**: 33 tests take time to write but prevent regressions

### 10. **Separate Config Module**
- **Scattered config**: Hard to change, inconsistent defaults
- **Centralized config.py**: Single source of truth, validates on import, supports inheritance
- **Tradeoff**: Extra file but enables environment switching (dev/test/prod)

### 11. **Model Comparison Methodology**
Run `python -m detector.compare_models` to compare the three detectors. The command uses five years of AAPL history by default so the known 2024–2025 event dates are covered; it fits scalers and models only on dates before the default 2025-01-01 cutoff, then reports metrics on later dates. The report's ranking is reproducible for a given downloaded dataset and parameters, but event-date labels are weak labels: every unlisted trading day is counted as normal, and known events are not guaranteed to be anomalies in the stock data. The comparison is evidence for choosing a candidate, not proof of ground-truth accuracy.
---

## 🔍 Improvements Made

| Issue | Solution | Impact |
|-------|----------|--------|
| Hardcoded configuration | Environment variables + config.py | Portable, secure, flexible |
| No test coverage | 33 unit tests with fixtures | Regression prevention, confidence |
| Poor error handling | Try-except blocks, logging, retries | Production-ready reliability |
| Bloated dependencies | Cleaned from 70 → 12 packages | Smaller images, fewer vulnerabilities |
| Weak API validation | Pydantic models | Type safety, auto-docs |
| No retry logic | Exponential backoff | Resilient to transient failures |
| Unclear design | Comprehensive docs + docstrings | Maintainability, onboarding |
| Single simple endpoint | 8+ endpoints with filtering/stats | Flexible data access |
| String-based log parsing | Structured JSON/models | Robustness, extensibility |

---
## Sample Output

## Anomaly Visualization
![AAPL Anomaly Detection](notebooks/output.png)


## 📚 Tech Stack

- **Language**: Python 3.8+
- **ML**: scikit-learn (Isolation Forest)
- **Data**: pandas, numpy
- **Streaming**: Redis Streams
- **API**: FastAPI + Uvicorn
- **Testing**: pytest + fixtures
- **Config**: python-dotenv
- **Data Source**: yfinance
