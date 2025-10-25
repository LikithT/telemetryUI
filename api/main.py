#!/usr/bin/env python3
"""
FastAPI backend for RC Telemetry system
Provides REST APIs for telemetry data access and annotations
"""

import json
import os
import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional, Union
from pathlib import Path

import pandas as pd
import numpy as np
from fastapi import FastAPI, HTTPException, Depends, Query, Security
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# OpenTelemetry imports
from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import SERVICE_NAME, SERVICE_VERSION, Resource
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.logging import LoggingInstrumentor

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# OpenTelemetry configuration
OTEL_COLLECTOR_ENDPOINT = os.getenv("OTEL_COLLECTOR_ENDPOINT", "http://otel-collector:4317")

def setup_opentelemetry():
    """Setup OpenTelemetry tracing and metrics"""
    # Create resource with service information
    resource = Resource.create({
        SERVICE_NAME: "rc-telemetry-api",
        SERVICE_VERSION: "1.0.0",
        "deployment.environment": os.getenv("ENVIRONMENT", "production"),
        "service.instance.id": os.getenv("HOSTNAME", "api-instance-1"),
    })
    
    # Setup tracing
    trace_provider = TracerProvider(resource=resource)
    trace_exporter = OTLPSpanExporter(
        endpoint=OTEL_COLLECTOR_ENDPOINT,
        insecure=True,
    )
    trace_provider.add_span_processor(BatchSpanProcessor(trace_exporter))
    trace.set_tracer_provider(trace_provider)
    
    # Setup metrics
    metric_exporter = OTLPMetricExporter(
        endpoint=OTEL_COLLECTOR_ENDPOINT,
        insecure=True,
    )
    metric_reader = PeriodicExportingMetricReader(
        exporter=metric_exporter,
        export_interval_millis=10000,  # 10 seconds
    )
    meter_provider = MeterProvider(
        resource=resource,
        metric_readers=[metric_reader],
    )
    metrics.set_meter_provider(meter_provider)
    
    # Instrument logging
    LoggingInstrumentor().instrument(set_logging_format=True)
    
    logger.info(f"OpenTelemetry configured with endpoint: {OTEL_COLLECTOR_ENDPOINT}")
    
    return trace.get_tracer(__name__), metrics.get_meter(__name__)

# Initialize OpenTelemetry
tracer, meter = setup_opentelemetry()

# Create custom metrics
api_request_counter = meter.create_counter(
    name="api_requests_total",
    description="Total number of API requests",
    unit="1",
)

api_request_duration = meter.create_histogram(
    name="api_request_duration_seconds",
    description="API request duration in seconds",
    unit="s",
)

influxdb_query_duration = meter.create_histogram(
    name="influxdb_query_duration_seconds",
    description="InfluxDB query duration in seconds",
    unit="s",
)

# FastAPI app
app = FastAPI(
    title="RC Telemetry API",
    description="REST API for RC/Fuel Cell telemetry data access and management",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3001", "*"],  # Add more origins as needed
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# InfluxDB configuration
INFLUXDB_URL = os.getenv("INFLUXDB_URL", "http://localhost:8086")
INFLUXDB_TOKEN = os.getenv("INFLUXDB_TOKEN", "telemetry-token-12345")
INFLUXDB_ORG = os.getenv("INFLUXDB_ORG", "rc-telemetry")
INFLUXDB_BUCKET = os.getenv("INFLUXDB_BUCKET", "telemetry")

# Security
security = HTTPBearer(auto_error=False)
API_TOKEN = os.getenv("API_TOKEN", "demo-api-token")

# Pydantic models
class RunInfo(BaseModel):
    run_id: str
    device_id: str
    car_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    total_samples: int = 0
    avg_battery_voltage: Optional[float] = None
    avg_fuelcell_voltage: Optional[float] = None
    avg_fuelcell_current: Optional[float] = None
    avg_fuelcell_power: Optional[float] = None
    max_fuelcell_power: Optional[float] = None
    energy_consumed_wh: Optional[float] = None

class MetricDataPoint(BaseModel):
    timestamp: datetime
    value: float
    device_id: str
    run_id: str
    pack_id: Optional[str] = None

class TimeSeriesData(BaseModel):
    series_name: str
    unit: str
    data_points: List[MetricDataPoint]
    statistics: Dict[str, float] = {}

class AnnotationRequest(BaseModel):
    device_id: str
    run_id: str
    timestamp: datetime
    event_type: str = Field(..., description="Event type (e.g., 'start', 'stop', 'pit', 'fault')")
    description: str
    severity: str = Field(default="info", description="Severity level: info, warning, error")
    tags: Dict[str, str] = {}

class Annotation(BaseModel):
    id: str
    device_id: str
    run_id: str
    timestamp: datetime
    event_type: str
    description: str
    severity: str
    tags: Dict[str, str]
    created_at: datetime

# InfluxDB client
def get_influxdb_client() -> InfluxDBClient:
    """Get InfluxDB client instance"""
    return InfluxDBClient(
        url=INFLUXDB_URL,
        token=INFLUXDB_TOKEN,
        org=INFLUXDB_ORG
    )

# Authentication dependency
async def verify_token(credentials: HTTPAuthorizationCredentials = Security(security)):
    """Verify API token for protected endpoints"""
    if not credentials or credentials.credentials != API_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid or missing API token")
    return credentials.credentials

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        with get_influxdb_client() as client:
            # Test InfluxDB connection
            ready = client.ready()
            return {
                "status": "healthy",
                "influxdb_ready": ready.status == "ready",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail=f"Service unhealthy: {str(e)}")

# Get list of runs with basic statistics
@app.get("/api/runs", response_model=List[RunInfo])
async def get_runs(
    device_id: Optional[str] = Query(None, description="Filter by device ID"),
    from_time: Optional[datetime] = Query(None, description="Start time filter"),
    to_time: Optional[datetime] = Query(None, description="End time filter"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of runs to return")
):
    """Get list of runs with basic statistics"""
    try:
        with get_influxdb_client() as client:
            query_api = client.query_api()
            
            # Build Flux query
            time_filter = ""
            if from_time:
                time_filter += f'|> range(start: {from_time.isoformat()}Z'
                if to_time:
                    time_filter += f', stop: {to_time.isoformat()}Z'
                time_filter += ')'
            else:
                time_filter = '|> range(start: -30d)'
            
            device_filter = ""
            if device_id:
                device_filter = f'|> filter(fn: (r) => r["device.id"] == "{device_id}")'
            
            query = f'''
            from(bucket: "{INFLUXDB_BUCKET}")
              {time_filter}
              |> filter(fn: (r) => r["_measurement"] =~ /battery_voltage_v|fuelcell_voltage_v|fuelcell_current_a|fuelcell_power_w/)
              {device_filter}
              |> group(columns: ["run_id", "device.id", "car.id"])
              |> aggregateWindow(every: 1m, fn: mean)
              |> yield()
            '''
            
            result = query_api.query(query=query)
            
            # Process results to extract run information
            runs_data = {}
            
            for table in result:
                for record in table.records:
                    run_id = record.values.get("run_id")
                    device_id = record.values.get("device.id")
                    car_id = record.values.get("car.id")
                    measurement = record.values.get("_measurement")
                    timestamp = record.get_time()
                    value = record.get_value()
                    
                    if run_id not in runs_data:
                        runs_data[run_id] = {
                            "run_id": run_id,
                            "device_id": device_id,
                            "car_id": car_id,
                            "start_time": timestamp,
                            "end_time": timestamp,
                            "total_samples": 0,
                            "measurements": {}
                        }
                    
                    run_info = runs_data[run_id]
                    run_info["end_time"] = max(run_info["end_time"], timestamp)
                    run_info["total_samples"] += 1
                    
                    if measurement not in run_info["measurements"]:
                        run_info["measurements"][measurement] = []
                    run_info["measurements"][measurement].append(value)
            
            # Calculate statistics for each run
            runs = []
            for run_data in runs_data.values():
                measurements = run_data["measurements"]
                
                # Calculate duration
                duration = (run_data["end_time"] - run_data["start_time"]).total_seconds()
                
                # Calculate averages
                avg_battery_voltage = np.mean(measurements.get("battery_voltage_v", [])) if measurements.get("battery_voltage_v") else None
                avg_fuelcell_voltage = np.mean(measurements.get("fuelcell_voltage_v", [])) if measurements.get("fuelcell_voltage_v") else None
                avg_fuelcell_current = np.mean(measurements.get("fuelcell_current_a", [])) if measurements.get("fuelcell_current_a") else None
                avg_fuelcell_power = np.mean(measurements.get("fuelcell_power_w", [])) if measurements.get("fuelcell_power_w") else None
                max_fuelcell_power = np.max(measurements.get("fuelcell_power_w", [])) if measurements.get("fuelcell_power_w") else None
                
                # Estimate energy consumed (simplified calculation)
                energy_consumed_wh = None
                if avg_fuelcell_power and duration:
                    energy_consumed_wh = (avg_fuelcell_power * duration) / 3600  # Convert to Wh
                
                run_info = RunInfo(
                    run_id=run_data["run_id"],
                    device_id=run_data["device_id"],
                    car_id=run_data["car_id"],
                    start_time=run_data["start_time"],
                    end_time=run_data["end_time"],
                    duration_seconds=duration,
                    total_samples=run_data["total_samples"],
                    avg_battery_voltage=avg_battery_voltage,
                    avg_fuelcell_voltage=avg_fuelcell_voltage,
                    avg_fuelcell_current=avg_fuelcell_current,
                    avg_fuelcell_power=avg_fuelcell_power,
                    max_fuelcell_power=max_fuelcell_power,
                    energy_consumed_wh=energy_consumed_wh
                )
                runs.append(run_info)
            
            # Sort by start time (newest first) and limit
            runs.sort(key=lambda x: x.start_time, reverse=True)
            return runs[:limit]
            
    except Exception as e:
        logger.error(f"Error fetching runs: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch runs: {str(e)}")

# Get time series metrics data
@app.get("/api/metrics", response_model=List[TimeSeriesData])
async def get_metrics(
    device_id: str = Query(..., description="Device ID"),
    series: str = Query(..., description="Comma-separated list of series names"),
    run_id: Optional[str] = Query(None, description="Run ID filter"),
    from_time: Optional[datetime] = Query(None, description="Start time"),
    to_time: Optional[datetime] = Query(None, description="End time"),
    aggregation_window: str = Query("1s", description="Aggregation window (e.g., 1s, 10s, 1m)")
):
    """Get time series metrics data"""
    try:
        series_list = [s.strip() for s in series.split(",")]
        valid_series = ["battery_voltage_v", "fuelcell_voltage_v", "fuelcell_current_a", "fuelcell_power_w"]
        
        # Validate series names
        for s in series_list:
            if s not in valid_series:
                raise HTTPException(status_code=400, detail=f"Invalid series name: {s}")
        
        with get_influxdb_client() as client:
            query_api = client.query_api()
            
            result_data = []
            
            for series_name in series_list:
                # Build time filter
                time_filter = ""
                if from_time and to_time:
                    time_filter = f'|> range(start: {from_time.isoformat()}Z, stop: {to_time.isoformat()}Z)'
                elif from_time:
                    time_filter = f'|> range(start: {from_time.isoformat()}Z)'
                else:
                    time_filter = '|> range(start: -1h)'
                
                # Build run filter
                run_filter = ""
                if run_id:
                    run_filter = f'|> filter(fn: (r) => r["run_id"] == "{run_id}")'
                
                query = f'''
                from(bucket: "{INFLUXDB_BUCKET}")
                  {time_filter}
                  |> filter(fn: (r) => r["_measurement"] == "{series_name}")
                  |> filter(fn: (r) => r["device.id"] == "{device_id}")
                  {run_filter}
                  |> aggregateWindow(every: {aggregation_window}, fn: mean, createEmpty: false)
                  |> yield()
                '''
                
                result = query_api.query(query=query)
                
                data_points = []
                values = []
                
                for table in result:
                    for record in table.records:
                        data_point = MetricDataPoint(
                            timestamp=record.get_time(),
                            value=record.get_value(),
                            device_id=record.values.get("device.id"),
                            run_id=record.values.get("run_id", "unknown"),
                            pack_id=record.values.get("pack_id")
                        )
                        data_points.append(data_point)
                        values.append(record.get_value())
                
                # Calculate statistics
                statistics = {}
                if values:
                    statistics = {
                        "count": len(values),
                        "min": float(np.min(values)),
                        "max": float(np.max(values)),
                        "mean": float(np.mean(values)),
                        "std": float(np.std(values)),
                        "median": float(np.median(values))
                    }
                
                # Determine unit
                unit_map = {
                    "battery_voltage_v": "V",
                    "fuelcell_voltage_v": "V", 
                    "fuelcell_current_a": "A",
                    "fuelcell_power_w": "W"
                }
                
                series_data = TimeSeriesData(
                    series_name=series_name,
                    unit=unit_map.get(series_name, "unknown"),
                    data_points=sorted(data_points, key=lambda x: x.timestamp),
                    statistics=statistics
                )
                result_data.append(series_data)
            
            return result_data
            
    except Exception as e:
        logger.error(f"Error fetching metrics: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch metrics: {str(e)}")

# Create annotation
@app.post("/api/annotations", response_model=Annotation)
async def create_annotation(
    annotation: AnnotationRequest,
    token: str = Depends(verify_token)
):
    """Create a new annotation"""
    try:
        annotation_id = f"{annotation.device_id}_{annotation.run_id}_{int(annotation.timestamp.timestamp())}"
        
        with get_influxdb_client() as client:
            write_api = client.write_api(write_options=SYNCHRONOUS)
            
            # Create annotation point
            point = Point("annotations") \
                .tag("annotation_id", annotation_id) \
                .tag("device_id", annotation.device_id) \
                .tag("run_id", annotation.run_id) \
                .tag("event_type", annotation.event_type) \
                .tag("severity", annotation.severity) \
                .field("description", annotation.description) \
                .field("tags", json.dumps(annotation.tags)) \
                .time(annotation.timestamp)
            
            # Add custom tags as individual tag fields
            for key, value in annotation.tags.items():
                point = point.tag(f"tag_{key}", value)
            
            write_api.write(bucket=INFLUXDB_BUCKET, record=point)
            
            created_annotation = Annotation(
                id=annotation_id,
                device_id=annotation.device_id,
                run_id=annotation.run_id,
                timestamp=annotation.timestamp,
                event_type=annotation.event_type,
                description=annotation.description,
                severity=annotation.severity,
                tags=annotation.tags,
                created_at=datetime.now(timezone.utc)
            )
            
            return created_annotation
            
    except Exception as e:
        logger.error(f"Error creating annotation: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create annotation: {str(e)}")

# Get annotations
@app.get("/api/annotations", response_model=List[Annotation])
async def get_annotations(
    device_id: str = Query(..., description="Device ID"),
    run_id: Optional[str] = Query(None, description="Run ID filter"),
    from_time: Optional[datetime] = Query(None, description="Start time"),
    to_time: Optional[datetime] = Query(None, description="End time"),
    event_type: Optional[str] = Query(None, description="Event type filter")
):
    """Get annotations for a device/run"""
    try:
        with get_influxdb_client() as client:
            query_api = client.query_api()
            
            # Build time filter
            time_filter = ""
            if from_time and to_time:
                time_filter = f'|> range(start: {from_time.isoformat()}Z, stop: {to_time.isoformat()}Z)'
            elif from_time:
                time_filter = f'|> range(start: {from_time.isoformat()}Z)'
            else:
                time_filter = '|> range(start: -24h)'
            
            # Build filters
            filters = [f'r["device_id"] == "{device_id}"']
            if run_id:
                filters.append(f'r["run_id"] == "{run_id}"')
            if event_type:
                filters.append(f'r["event_type"] == "{event_type}"')
            
            filter_str = " and ".join(filters)
            
            query = f'''
            from(bucket: "{INFLUXDB_BUCKET}")
              {time_filter}
              |> filter(fn: (r) => r["_measurement"] == "annotations")
              |> filter(fn: (r) => {filter_str})
              |> pivot(rowKey:["_time"], columnKey: ["_field"], valueColumn: "_value")
              |> yield()
            '''
            
            result = query_api.query(query=query)
            
            annotations = []
            for table in result:
                for record in table.records:
                    try:
                        tags_json = record.values.get("tags", "{}")
                        tags = json.loads(tags_json) if tags_json else {}
                    except json.JSONDecodeError:
                        tags = {}
                    
                    annotation = Annotation(
                        id=record.values.get("annotation_id", "unknown"),
                        device_id=record.values.get("device_id"),
                        run_id=record.values.get("run_id"),
                        timestamp=record.get_time(),
                        event_type=record.values.get("event_type"),
                        description=record.values.get("description", ""),
                        severity=record.values.get("severity", "info"),
                        tags=tags,
                        created_at=record.get_time()
                    )
                    annotations.append(annotation)
            
            return sorted(annotations, key=lambda x: x.timestamp)
            
    except Exception as e:
        logger.error(f"Error fetching annotations: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch annotations: {str(e)}")

# Export data to CSV
@app.get("/api/export/csv")
async def export_csv(
    device_id: str = Query(..., description="Device ID"),
    series: str = Query(..., description="Comma-separated list of series names"),
    run_id: Optional[str] = Query(None, description="Run ID filter"),
    from_time: Optional[datetime] = Query(None, description="Start time"),
    to_time: Optional[datetime] = Query(None, description="End time")
):
    """Export metrics data as CSV"""
    try:
        from fastapi.responses import StreamingResponse
        import io
        
        # Get metrics data
        metrics_data = await get_metrics(
            device_id=device_id,
            series=series,
            run_id=run_id,
            from_time=from_time,
            to_time=to_time,
            aggregation_window="1s"
        )
        
        if not metrics_data:
            raise HTTPException(status_code=404, detail="No data found")
        
        # Convert to pandas DataFrame
        all_data = []
        for series_data in metrics_data:
            for point in series_data.data_points:
                all_data.append({
                    "timestamp": point.timestamp.isoformat(),
                    "series": series_data.series_name,
                    "value": point.value,
                    "unit": series_data.unit,
                    "device_id": point.device_id,
                    "run_id": point.run_id,
                    "pack_id": point.pack_id
                })
        
        df = pd.DataFrame(all_data)
        
        # Create CSV in memory
        output = io.StringIO()
        df.to_csv(output, index=False)
        output.seek(0)
        
        # Create filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"telemetry_{device_id}_{timestamp}.csv"
        
        return StreamingResponse(
            io.BytesIO(output.getvalue().encode()),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
        
    except Exception as e:
        logger.error(f"Error exporting CSV: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to export CSV: {str(e)}")

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": "RC Telemetry API",
        "version": "1.0.0",
        "description": "REST API for RC/Fuel Cell telemetry data access and management",
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "runs": "/api/runs",
            "metrics": "/api/metrics",
            "annotations": "/api/annotations",
            "export_csv": "/api/export/csv"
        }
    }

# Instrument FastAPI app with OpenTelemetry
FastAPIInstrumentor.instrument_app(app)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
