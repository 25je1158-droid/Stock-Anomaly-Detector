"""
Improved API with error handling, validation, and better data management
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks
from datetime import datetime
import json
import logging
from pathlib import Path
from typing import List, Optional
from pydantic import BaseModel

from config import Config

# Setup logging
Config.ensure_log_dir()
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(Config.LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Stock Anomaly Detector API",
    description="Real-time anomaly detection for stock market data",
    version="1.0.0"
)


# Pydantic models for validation
class AnomalyRecord(BaseModel):
    """Schema for anomaly records"""
    detected_at: str
    timestamp: str
    close: float
    spread: float
    z_score: float
    score: float
    change_pct: float

    class Config:
        json_schema_extra = {
            "example": {
                "detected_at": "2026-06-29 15:35:24",
                "timestamp": "2023-03-14",
                "close": 148.22,
                "spread": 6.42,
                "z_score": -2.85,
                "score": -0.184,
                "change_pct": -0.051
            }
        }


class AnomaliesResponse(BaseModel):
    """Schema for anomalies list response"""
    total: int
    anomalies: List[AnomalyRecord]


class StatusResponse(BaseModel):
    """Schema for status response"""
    status: str
    service: str
    time: str
    config: Optional[dict] = None


def parse_log_safely() -> List[dict]:
    """Read alerts written by stream/consumer.py, skipping malformed lines."""
    path = Path(Config.LOG_DIR) / "anomalies.jsonl"
    if not path.exists():
        return []
    anomalies, skipped = [], 0
    with open(path) as f:
        for line in f:
            try:
                anomalies.append(AnomalyRecord(**json.loads(line)).model_dump())
            except (ValueError, TypeError):
                skipped += 1
    if skipped:
        logger.warning(f"Skipped {skipped} malformed lines")
    return anomalies


@app.get("/", tags=["Health"])
def root():
    """Root endpoint - API alive check"""
    return {
        "message": "Stock Anomaly Detector API",
        "docs": "/docs",
        "version": "1.0.0"
    }


@app.get("/status", response_model=StatusResponse, tags=["Status"])
def status():
    """
    Get service status and configuration
    """
    try:
        return {
            "status": "running",
            "service": "Stock Anomaly Detector",
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "config": {
                "ticker": Config.STOCK_TICKER,
                "contamination": Config.ISOLATION_FOREST_CONTAMINATION,
                "rolling_window": Config.ROLLING_WINDOW
            }
        }
    except Exception as e:
        logger.error(f"Status endpoint error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get status")


@app.get("/health", tags=["Health"])
def health_check():
    """
    Lightweight health check endpoint
    """
    return {"status": "ok", "timestamp": datetime.now().isoformat()}


@app.get("/anomalies", response_model=AnomaliesResponse, tags=["Anomalies"])
def get_anomalies(limit: Optional[int] = None, offset: Optional[int] = 0):
    """
    Get all detected anomalies
    
    Query Parameters:
    - limit: Maximum number of anomalies to return (default: all)
    - offset: Number of anomalies to skip (default: 0)
    """
    try:
        anomalies = parse_log_safely()
        
        # Validate pagination parameters
        if offset and offset < 0:
            raise HTTPException(status_code=400, detail="offset must be non-negative")
        if limit and limit < 1:
            raise HTTPException(status_code=400, detail="limit must be positive")
        
        # Apply pagination
        offset = offset or 0
        if limit:
            paginated = anomalies[offset:offset + limit]
        else:
            paginated = anomalies[offset:]
        
        return {
            "total": len(anomalies),
            "anomalies": paginated
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching anomalies: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch anomalies")


@app.get("/anomalies/count", tags=["Anomalies"])
def get_count():
    """
    Get the count of detected anomalies
    """
    try:
        anomalies = parse_log_safely()
        return {
            "count": len(anomalies),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error getting anomaly count: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get anomaly count")


@app.get("/anomalies/latest", response_model=Optional[AnomalyRecord], tags=["Anomalies"])
def get_latest_anomaly():
    """
    Get the most recently detected anomaly
    """
    try:
        anomalies = parse_log_safely()
        if not anomalies:
            return None
        return anomalies[-1]
    except Exception as e:
        logger.error(f"Error fetching latest anomaly: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch latest anomaly")


@app.get("/anomalies/range", response_model=AnomaliesResponse, tags=["Anomalies"])
def get_anomalies_by_date_range(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
):
    """
    Get anomalies within a date range
    
    Query Parameters:
    - start_date: Start date (YYYY-MM-DD format)
    - end_date: End date (YYYY-MM-DD format)
    """
    try:
        anomalies = parse_log_safely()
        
        if not start_date and not end_date:
            return {"total": len(anomalies), "anomalies": anomalies}
        
        filtered = []
        for anomaly in anomalies:
            timestamp = anomaly["timestamp"]
            if start_date and timestamp < start_date:
                continue
            if end_date and timestamp > end_date:
                continue
            filtered.append(anomaly)
        
        return {
            "total": len(filtered),
            "anomalies": filtered
        }
    except Exception as e:
        logger.error(f"Error filtering anomalies by date: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to filter anomalies")


@app.get("/anomalies/stats", tags=["Analytics"])
def get_anomaly_statistics():
    """
    Get statistical summary of detected anomalies
    """
    try:
        anomalies = parse_log_safely()
        
        if not anomalies:
            return {
                "total_count": 0,
                "message": "No anomalies detected"
            }
        
        import statistics
        
        closes = [a["close"] for a in anomalies]
        spreads = [a["spread"] for a in anomalies]
        scores = [a["score"] for a in anomalies]
        
        return {
            "total_count": len(anomalies),
            "close_price": {
                "mean": statistics.mean(closes),
                "median": statistics.median(closes),
                "stdev": statistics.stdev(closes) if len(closes) > 1 else 0,
                "min": min(closes),
                "max": max(closes)
            },
            "daily_spread": {
                "mean": statistics.mean(spreads),
                "median": statistics.median(spreads),
                "max": max(spreads)
            },
            "anomaly_scores": {
                "mean": statistics.mean(scores),
                "min": min(scores),
                "max": max(scores)
            }
        }
    except Exception as e:
        logger.error(f"Error calculating statistics: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to calculate statistics")


@app.exception_handler(404)
async def not_found_handler(request, exc):
    """Custom 404 handler"""
    return {
        "error": "Not Found",
        "message": "The requested endpoint does not exist",
        "path": request.url.path
    }


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    """Custom 500 handler"""
    logger.error(f"Internal server error: {str(exc)}")
    return {
        "error": "Internal Server Error",
        "message": "An unexpected error occurred"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=Config.API_HOST,
        port=Config.API_PORT,
        reload=Config.API_RELOAD
    )
