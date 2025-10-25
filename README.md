# RC Telemetry System

A complete OpenTelemetry-based telemetry system for RC/fuel-cell projects with real-time monitoring, animated visualizations, and comprehensive alerting.

## 🎯 Features

### Core Functionality
- **Real-time telemetry ingestion** at 10Hz via OpenTelemetry OTLP/gRPC
- **Time-series storage** with InfluxDB and automated retention policies
- **Dual dashboard experience**: Grafana (ops) + React (presentation)
- **RESTful API** for data access and annotations
- **Smart alerting** for critical conditions (undervoltage, overcurrent, dropouts)
- **CSV export** for data analysis

### Visualizations
- **Battery Voltage** (V) - with undervoltage alerting at 6.6V
- **Fuel Cell Voltage** (V) - load-based variations  
- **Fuel Cell Current** (A) - with overcurrent protection at 45A
- **Fuel Cell Power** (W) - calculated V×A with energy tracking

### Advanced Features
- **Animated monochrome dashboard** with smooth line drawing and real-time streaming
- **EMA smoothing toggle** for noise reduction
- **Anomaly detection** with z-score analysis
- **Run-based data organization** with lap timing
- **Mobile-responsive design** with dark theme
- **Containerized deployment** with Docker Compose

## 🚀 Quick Start (5 Minutes)

```bash
# Clone and setup
git clone <repository-url>
cd telemetryUI

# One-command demo
make setup && make demo

# Or step by step:
make setup    # Copy .env, create volumes
make build    # Build Docker images  
make up       # Start all services
make health   # Check system status
```

**Access URLs:**
- 🎯 **React Dashboard**: http://localhost:3001 (animated, monochrome)
- 📊 **Grafana**: http://localhost:3000 (admin/admin123)
- 🔧 **API Docs**: http://localhost:8000/docs
- 💾 **InfluxDB**: http://localhost:8086

## 📋 Requirements

- Docker & Docker Compose
- 8GB+ RAM recommended
- Ports: 3000, 3001, 4317, 8000, 8086, 13133

## 🏗️ Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Edge Device   │───▶│ OTel Collector   │───▶│    InfluxDB     │
│  (Python SDK)  │    │  (Pipeline)      │    │ (Time Series)   │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                │                        │
┌─────────────────┐             │                        │
│ React Dashboard │◀────────────┼────────────────────────┼───▶┌─────────────────┐
│  (Animated)     │             │                        │    │    Grafana      │
└─────────────────┘             ▼                        │    │  (Operational)  │
                       ┌──────────────────┐               │    └─────────────────┘
                       │   FastAPI        │◀──────────────┘
                       │ (REST + Export)  │
                       └──────────────────┘
```

### Technology Stack
- **Edge**: Python OpenTelemetry SDK → OTLP/gRPC
- **Pipeline**: OpenTelemetry Collector (batch, memory_limiter)
- **Storage**: InfluxDB 2.x with Flux queries and retention policies
- **API**: FastAPI with Pydantic models and CSV export
- **Dashboards**: 
  - Grafana (operational monitoring, alerting)
  - React + ECharts (presentation, animations)
- **Containerization**: Docker Compose with health checks

## 📊 Telemetry Specification

### Metrics (OpenTelemetry Semantic Conventions)
```yaml
battery_voltage_v:     # Battery pack voltage (gauge)
  unit: "V"
  range: [6.0, 13.0]
  alert: <6.6V for 2s

fuelcell_voltage_v:    # Fuel cell stack voltage (gauge)  
  unit: "V"
  range: [0.0, 15.0]

fuelcell_current_a:    # Fuel cell current draw (gauge)
  unit: "A" 
  range: [0.0, 60.0]
  alert: >45A for 1s

fuelcell_power_w:      # Calculated power V×A (gauge)
  unit: "W"
  range: [0.0, 600.0]
```

### Resource Attributes (every metric)
```yaml
device.id:           # Device identifier (e.g., "rc-001")
car.id:              # Car/vehicle ID (e.g., "formula-student-2024") 
firmware.version:    # Firmware version (e.g., "v1.2.3")
team:               # Team name (e.g., "university-racing")
location:           # Track/location (e.g., "silverstone")
```

### Point Attributes (per sample)
```yaml
pack_id:            # Battery pack ID (e.g., "pack-1", "pack-2")
sensor_channel:     # ADC channel (e.g., "ch0", "ch1")  
run_id:            # Run session ID (e.g., "run-20241225-001")
```

## 🔧 Configuration

### Environment Variables (.env)
```bash
# InfluxDB
INFLUXDB_TOKEN=telemetry-token-12345
INFLUXDB_ORG=rc-telemetry
INFLUXDB_BUCKET=telemetry

# Security  
API_TOKEN=demo-api-token
GRAFANA_ADMIN_PASSWORD=admin123

# Alerting
SMTP_HOST=smtp.gmail.com
ALERT_EMAIL_TO=team@racing.com
WEBHOOK_URL=https://hooks.slack.com/...

# Features
ANIMATIONS=on
THEME=mono
```

### Publisher Configuration
```bash
# Real hardware
python telemetry_publisher.py \
  --device-id rc-001 \
  --car-id formula-student-2024 \
  --endpoint http://localhost:4317

# Simulation mode  
python telemetry_publisher.py \
  --device-id rc-001 \
  --simulate \
  --hz 10
```

## 📈 Data Pipeline

### Ingestion Flow
1. **Edge Publisher** reads sensors at 10Hz
2. **Batch Export** every 1s via OTLP/gRPC  
3. **Collector Processing**: validation, batching, routing
4. **InfluxDB Storage** with nanosecond timestamps
5. **Real-time Queries** via Flux with 1s aggregation

### Retention & Downsampling
```
Raw Data:     10Hz → 30 days retention
Downsampled:  1s   → 1 year retention  
              1m   → 5 years retention
              1h   → permanent
```

### Query Optimization
- Indexed on: `time`, `device.id`, `run_id`
- Continuous queries for downsampling
- Memory limits: 512MB per query

## 🚨 Alerting Rules

### Critical Alerts
```yaml
Battery Undervoltage:
  condition: battery_voltage_v < 6.6V for 2s
  severity: critical
  
Fuel Cell Overcurrent:
  condition: fuelcell_current_a > 45A for 1s  
  severity: warning
  
Data Dropout:
  condition: no samples for >3s
  severity: warning
```

### Notifications
- **Email**: SMTP with HTML templates
- **Webhooks**: Slack, Discord, Teams
- **Dashboard**: Visual alerts with severity colors

## 🎨 React Dashboard Features

### Monochrome Theme
```css
--bg: #0a0a0a        /* Pure black background */
--panel: #111        /* Panel background */  
--ink: #fff          /* Primary text */
--muted: #bbb        /* Secondary text */
--grid: #2a2a2a      /* Grid lines */
--line1: #eaeaea     /* Series 1 (Battery) */
--line2: #cfcfcf     /* Series 2 (FC Voltage) */
--line3: #a8a8a8     /* Series 3 (FC Current) */
--accent: #fff       /* Highlights */
```

### Animations
- **Initial load**: Staggered panel entrance (40ms cascade)
- **Line drawing**: 900ms cubic-out reveal animation
- **Real-time**: 150ms slide-left transitions
- **Hover effects**: 120ms crosshair sweep
- **EMA toggle**: 250ms morph between raw/smoothed

### Responsive Design
- **Desktop**: 2×2 grid, 600px minimum width
- **Tablet**: Single column, optimized spacing
- **Mobile**: Compact layout, touch-friendly controls

## 🔌 API Endpoints

### Data Access
```http
GET /api/runs?device_id=rc-001&from=2024-01-01T00:00:00Z
GET /api/metrics?device_id=rc-001&series=battery_voltage_v,fuelcell_power_w
GET /api/export/csv?device_id=rc-001&series=battery_voltage_v
```

### Annotations
```http
POST /api/annotations
{
  "device_id": "rc-001",
  "run_id": "run-20241225-001", 
  "timestamp": "2024-12-25T10:30:00Z",
  "event_type": "pit_stop",
  "description": "Refueling and tire change",
  "severity": "info"
}
```

### Health Monitoring
```http
GET /health
{
  "status": "healthy",
  "influxdb_ready": true,
  "timestamp": "2024-12-25T10:30:00Z"
}
```

## 🛠️ Development

### Local Development
```bash
# API development
make dev-shell              # Access API container
make dev-logs               # Follow dev logs
make dev-restart            # Restart API + Publisher

# Dashboard development  
cd dashboard
npm install
npm start                   # React dev server on :3000
```

### Testing
```bash
make test                   # Run health checks
make health                 # Detailed service status
make perf                   # Performance monitoring
```

### Customization
```typescript
// Add new metric
interface CustomMetric {
  temperature_c: number;
  pressure_bar: number;
}

// Custom chart component
<MonoChart 
  data={temperatureData}
  unit="°C"
  color="var(--line1)"
  smoothing={true}
  realtime={true}
/>
```

## 📦 Production Deployment

### Security Hardening
- Change default passwords in `.env`
- Enable TLS with reverse proxy (nginx/traefik)
- Use proper secrets management
- Network segmentation with Docker networks
- Resource limits in docker-compose.yml

### Scaling Considerations
- **InfluxDB**: Consider clustering for >100 devices
- **Collector**: Horizontal scaling with load balancer
- **API**: Multiple replicas behind nginx
- **Dashboard**: CDN for static assets

### Monitoring
- **Metrics**: Prometheus + Grafana for infrastructure
- **Logs**: ELK stack for centralized logging  
- **Traces**: Jaeger for request tracing
- **Alerts**: PagerDuty integration for critical issues

## 🐛 Troubleshooting

### Common Issues

**Services won't start:**
```bash
make logs                   # Check container logs
docker system df           # Check disk space
make clean && make setup   # Fresh start
```

**No data in dashboards:**
```bash
make health                 # Check service connectivity
docker exec -it influxdb influx bucket list  # Verify buckets
curl http://localhost:8086/health             # InfluxDB status
```

**Performance issues:**
```bash
make perf                   # Check resource usage
docker stats               # Real-time container stats
```

### Log Locations
- **Application logs**: `docker-compose logs <service>`
- **InfluxDB logs**: `/var/log/influxdb/` in container
- **Grafana logs**: `/var/log/grafana/` in container
- **Collector logs**: stdout with configurable levels

## 📚 Additional Resources

- [OpenTelemetry Documentation](https://opentelemetry.io/docs/)
- [InfluxDB Flux Language](https://docs.influxdata.com/flux/)
- [Grafana Alerting Guide](https://grafana.com/docs/grafana/latest/alerting/)
- [ECharts Animation Examples](https://echarts.apache.org/examples/)

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

**Built with ❤️ for the RC racing community**

*Ready to monitor your fuel cell performance in style? Start with `make demo` and watch those electrons flow!* ⚡
