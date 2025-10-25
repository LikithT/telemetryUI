# OpenTelemetry Integration Guide

## Overview

This telemetry system now includes comprehensive OpenTelemetry (OTel) instrumentation for observability across all components. OpenTelemetry provides:

- **Distributed Tracing**: Track requests across services
- **Metrics Collection**: Monitor system performance and telemetry data
- **Logs Correlation**: Link logs with traces for better debugging

## Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────┐
│  Publisher      │────▶│  OTel Collector  │────▶│  InfluxDB   │
│  (Telemetry)    │     │                  │     │  (Metrics)  │
└─────────────────┘     └──────────────────┘     └─────────────┘
                                │
                                ├────▶ Prometheus (Metrics)
                                │
┌─────────────────┐             ├────▶ Jaeger (Traces)
│  FastAPI        │             │
│  (API)          │────────────▶│
└─────────────────┘             │
                                │
                                ▼
                        ┌──────────────────┐
                        │  Monitoring/     │
                        │  Visualization   │
                        └──────────────────┘
```

## Components

### 1. OpenTelemetry Collector

**Location**: `otel-collector.yaml`

The OTel Collector is the central hub for telemetry data:

- **Receivers**: Accept data via OTLP (gRPC on :4317, HTTP on :4318)
- **Processors**: Transform and enrich data
- **Exporters**: Send data to backends (InfluxDB, Jaeger, Prometheus)

**Key Features**:
- Memory limiting to prevent OOM issues
- Batching for efficient data transfer
- Resource and attribute enrichment
- Health check endpoint on :13133

**Endpoints**:
- OTLP gRPC: `http://localhost:4317`
- OTLP HTTP: `http://localhost:4318`
- Prometheus metrics: `http://localhost:8888/metrics`
- Health check: `http://localhost:13133`

### 2. Telemetry Publisher

**Location**: `publisher/telemetry_publisher.py`

The publisher has built-in OpenTelemetry instrumentation:

**Metrics Exported**:
- `battery_voltage_v` - Battery pack voltage (Gauge)
- `fuelcell_voltage_v` - Fuel cell stack voltage (Gauge)
- `fuelcell_current_a` - Fuel cell current (Gauge)
- `fuelcell_power_w` - Fuel cell power output (Gauge)

**Resource Attributes**:
- `service.name`: "rc-telemetry-publisher"
- `service.version`: Firmware version
- `device.id`: Device identifier
- `car.id`: Car identifier
- `team`: Team name
- `location`: Location

**Point-in-Time Attributes**:
- `pack_id`: Battery pack identifier
- `sensor_channel`: Sensor channel
- `run_id`: Run identifier

### 3. FastAPI Backend

**Location**: `api/main.py`

The API is instrumented with:

**Automatic Instrumentation**:
- FastAPI auto-instrumentation (all HTTP endpoints)
- Logging instrumentation with trace context

**Custom Metrics**:
- `api_requests_total` - Counter for total API requests
- `api_request_duration_seconds` - Histogram of request durations
- `influxdb_query_duration_seconds` - Histogram of database query times

**Traces**:
- Automatic span creation for all HTTP requests
- Custom spans can be added for complex operations

**Resource Attributes**:
- `service.name`: "rc-telemetry-api"
- `service.version`: "1.0.0"
- `deployment.environment`: Production/staging/dev
- `service.instance.id`: API instance identifier

### 4. Jaeger (Distributed Tracing)

**Location**: Docker service `jaeger`

Jaeger provides distributed tracing visualization:

**Access**: `http://localhost:16686`

**Features**:
- View request traces across services
- Analyze request latency
- Identify bottlenecks
- Trace error propagation

### 5. Prometheus (Metrics)

The OTel Collector exposes metrics in Prometheus format:

**Access**: `http://localhost:8888/metrics`

Can be scraped by Prometheus or viewed directly.

## Setup and Configuration

### Environment Variables

#### Publisher
```bash
OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4317
DEVICE_ID=rc-001
CAR_ID=formula-e-01
```

#### API
```bash
OTEL_COLLECTOR_ENDPOINT=http://otel-collector:4317
ENVIRONMENT=production
INFLUXDB_URL=http://influxdb:8086
INFLUXDB_TOKEN=telemetry-token-12345
```

### Docker Compose

Start all services:
```bash
docker-compose up -d
```

This will start:
- InfluxDB (metrics storage)
- OTel Collector (telemetry hub)
- Jaeger (trace visualization)
- Grafana (dashboards)
- FastAPI API (backend)
- React Dashboard (frontend)
- Publisher (telemetry generator)

### Service Health Checks

Check if services are healthy:
```bash
# OTel Collector
curl http://localhost:13133

# API
curl http://localhost:8000/health

# Jaeger
curl http://localhost:16686
```

## Monitoring and Observability

### 1. View Traces (Jaeger)

1. Open `http://localhost:16686`
2. Select service: "rc-telemetry-api"
3. Click "Find Traces"
4. Explore request flows and latencies

### 2. View Metrics (Prometheus)

1. Open `http://localhost:8888/metrics`
2. Search for metrics:
   - `battery_voltage_v`
   - `fuelcell_power_w`
   - `api_requests_total`
   - `api_request_duration_seconds`

### 3. Grafana Dashboards

1. Open `http://localhost:3000`
2. Login: admin/telemetry123
3. View pre-configured dashboards

### 4. View Raw Data (InfluxDB)

1. Open `http://localhost:8086`
2. Login with credentials
3. Query telemetry data

## Custom Instrumentation

### Adding Custom Spans (Python)

```python
from opentelemetry import trace

tracer = trace.get_tracer(__name__)

@app.get("/my-endpoint")
async def my_endpoint():
    with tracer.start_as_current_span("custom-operation") as span:
        span.set_attribute("custom.attribute", "value")
        # Your code here
        return {"status": "ok"}
```

### Adding Custom Metrics (Python)

```python
from opentelemetry import metrics

meter = metrics.get_meter(__name__)

custom_counter = meter.create_counter(
    name="custom_operations_total",
    description="Total custom operations",
    unit="1",
)

# In your code
custom_counter.add(1, {"operation": "type1"})
```

### Publisher Metrics

The publisher automatically exports metrics to the OTel Collector at the configured frequency (default 10 Hz).

## Troubleshooting

### OTel Collector Not Receiving Data

1. Check collector logs:
   ```bash
   docker logs telemetry-collector
   ```

2. Verify endpoint configuration in publisher/API

3. Check network connectivity:
   ```bash
   docker exec telemetry-publisher ping otel-collector
   ```

### Jaeger Not Showing Traces

1. Verify OTel Collector is exporting to Jaeger:
   ```bash
   docker logs telemetry-collector | grep jaeger
   ```

2. Check Jaeger logs:
   ```bash
   docker logs telemetry-jaeger
   ```

3. Verify trace pipeline in `otel-collector.yaml`:
   ```yaml
   service:
     pipelines:
       traces:
         receivers: [otlp]
         exporters: [jaeger, logging]
   ```

### Metrics Not in InfluxDB

1. Check InfluxDB connection:
   ```bash
   curl http://localhost:8086/health
   ```

2. Verify OTel Collector InfluxDB exporter config

3. Check for authentication issues (token, org, bucket)

### High Memory Usage

The OTel Collector has memory limiting configured:
```yaml
processors:
  memory_limiter:
    limit_mib: 512
    spike_limit_mib: 128
```

Adjust these values in `otel-collector.yaml` if needed.

## Best Practices

### 1. Resource Attributes
Always include:
- `service.name` - Identifies the service
- `service.version` - Tracks deployments
- `deployment.environment` - Separates dev/staging/prod

### 2. Span Naming
Use clear, hierarchical span names:
- Good: `GET /api/metrics`, `database.query`, `cache.lookup`
- Bad: `operation1`, `function`, `task`

### 3. Metric Naming
Follow OpenTelemetry conventions:
- Use underscores, not dots or dashes
- Include unit suffix: `_bytes`, `_seconds`, `_total`
- Use descriptive names: `api_request_duration_seconds`

### 4. Sampling
For high-volume services, consider trace sampling:
```yaml
processors:
  probabilistic_sampler:
    sampling_percentage: 10  # Sample 10% of traces
```

### 5. Cardinality
Avoid high-cardinality attributes:
- ❌ User IDs, request IDs as metric labels
- ✓ Service name, endpoint, status code

## Performance Considerations

### Publisher
- Export interval: 1 second (configurable)
- Batch size: 1024 (configurable)
- Uses efficient gauge metrics

### API
- FastAPI auto-instrumentation adds ~1-2ms overhead
- Traces are batched before export
- Metrics aggregation is lightweight

### OTel Collector
- Batching reduces network overhead
- Memory limiting prevents OOM
- Resource processor adds minimal latency

## Security

### Production Recommendations

1. **Use TLS/SSL**:
   ```yaml
   exporters:
     otlp:
       endpoint: https://collector.example.com:4317
       tls:
         insecure: false
         cert_file: /path/to/cert.pem
   ```

2. **Authentication**:
   - Add API tokens for OTel Collector
   - Secure Jaeger UI with authentication
   - Use InfluxDB authentication tokens

3. **Network Isolation**:
   - Use internal networks for backend communication
   - Expose only necessary ports
   - Use firewall rules

## Scaling

### Horizontal Scaling

1. **Multiple Publishers**:
   - Each device/car runs its own publisher
   - Different `device.id` and `car.id` attributes

2. **API Instances**:
   - Load balance multiple API instances
   - Each reports to OTel Collector
   - Use `service.instance.id` to differentiate

3. **OTel Collector**:
   - Can run multiple collectors
   - Use load balancing for publishers
   - Configure consistent hashing for backends

### Vertical Scaling

Adjust resource limits in `otel-collector.yaml`:
```yaml
processors:
  memory_limiter:
    limit_mib: 1024  # Increase for more data
```

## Additional Resources

- [OpenTelemetry Documentation](https://opentelemetry.io/docs/)
- [OTel Collector Configuration](https://opentelemetry.io/docs/collector/configuration/)
- [Jaeger Documentation](https://www.jaegertracing.io/docs/)
- [InfluxDB Documentation](https://docs.influxdata.com/)

## Support

For issues or questions:
1. Check logs: `docker-compose logs [service-name]`
2. Verify configuration files
3. Review this documentation
4. Check OpenTelemetry community resources
