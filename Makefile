# RC Telemetry System Makefile

.PHONY: help setup build up down logs clean demo test health

# Default target
help:
	@echo "RC Telemetry System - Available Commands:"
	@echo ""
	@echo "  setup     - Initial setup (copy .env, create volumes)"
	@echo "  build     - Build all Docker images"
	@echo "  up        - Start all services"
	@echo "  down      - Stop all services"
	@echo "  logs      - Show logs from all services"
	@echo "  clean     - Clean up containers, images, and volumes"
	@echo "  demo      - Start system and run demo data"
	@echo "  test      - Run system health checks"
	@echo "  health    - Check service health status"
	@echo ""
	@echo "Quick Start:"
	@echo "  make setup && make demo"

# Initial setup
setup:
	@echo "Setting up RC Telemetry System..."
	@cp .env.example .env 2>/dev/null || true
	@docker network create telemetry-network 2>/dev/null || true
	@mkdir -p data/influxdb data/grafana logs
	@echo "✅ Setup complete! Edit .env file if needed."

# Build all images
build:
	@echo "Building Docker images..."
	@docker compose build --parallel
	@echo "✅ Build complete!"

# Start all services
up:
	@echo "Starting RC Telemetry System..."
	@docker compose up -d
	@echo "✅ Services started!"
	@echo ""
	@echo "🌐 Access URLs:"
	@echo "  Grafana Dashboard: http://localhost:3000 (admin/admin123)"
	@echo "  React Dashboard:   http://localhost:3001"
	@echo "  API Documentation: http://localhost:8000/docs"
	@echo "  InfluxDB UI:       http://localhost:8086"

# Stop all services
down:
	@echo "Stopping RC Telemetry System..."
	@docker compose down
	@echo "✅ Services stopped!"

# Show logs
logs:
	@docker compose logs -f --tail=100

# Clean up everything
clean:
	@echo "Cleaning up RC Telemetry System..."
	@docker compose down -v --remove-orphans
	@docker system prune -f
	@sudo rm -rf data/ logs/ || rm -rf data/ logs/ || true
	@echo "✅ Cleanup complete!"

# Demo mode - start system and simulate data
demo: setup
	@echo "Starting RC Telemetry Demo..."
	@docker compose up -d
	@echo "⏳ Waiting for services to be ready..."
	@sleep 15
	@echo "🚀 Starting telemetry publisher with simulation..."
	@docker compose exec -d publisher python telemetry_publisher.py \
		--device-id rc-001 \
		--car-id formula-student-2024 \
		--simulate \
		--hz 10 \
		--endpoint http://otel-collector:4317
	@echo ""
	@echo "✅ Demo started! Open these URLs:"
	@echo "  🎯 React Dashboard: http://localhost:3001"
	@echo "  📊 Grafana:        http://localhost:3000 (admin/admin123)"
	@echo "  🔧 API Docs:       http://localhost:8000/docs"
	@echo ""
	@echo "📈 Simulated telemetry data is now streaming!"
	@echo "   Battery: 9-12V with realistic sag"
	@echo "   Fuel Cell: 8-12V with load variations"
	@echo "   Current: 0-50A with throttle spikes"
	@echo "   Power: Calculated from V×A"

# Run health checks
test: health

health:
	@echo "🔍 Checking service health..."
	@echo ""
	@echo "InfluxDB:"
	@curl -f http://localhost:8086/health 2>/dev/null && echo "  ✅ Healthy" || echo "  ❌ Unhealthy"
	@echo ""
	@echo "API Backend:"
	@curl -f http://localhost:8000/health 2>/dev/null && echo "  ✅ Healthy" || echo "  ❌ Unhealthy"
	@echo ""
	@echo "Grafana:"
	@curl -f http://localhost:3000/api/health 2>/dev/null && echo "  ✅ Healthy" || echo "  ❌ Unhealthy"
	@echo ""
	@echo "React Dashboard:"
	@curl -f http://localhost:3001/ 2>/dev/null >/dev/null && echo "  ✅ Healthy" || echo "  ❌ Unhealthy"
	@echo ""
	@echo "OpenTelemetry Collector:"
	@curl -f http://localhost:13133/ 2>/dev/null >/dev/null && echo "  ✅ Healthy" || echo "  ❌ Unhealthy"

# Development helpers
dev-logs:
	@docker compose logs -f publisher api dashboard

dev-restart:
	@docker compose restart publisher api

dev-shell:
	@docker compose exec api bash

# Backup and restore
backup:
	@echo "Creating backup..."
	@mkdir -p backups/$(shell date +%Y%m%d_%H%M%S)
	@docker compose exec influxdb influx backup /tmp/backup
	@docker cp $$(docker compose ps -q influxdb):/tmp/backup ./backups/$(shell date +%Y%m%d_%H%M%S)/
	@echo "✅ Backup created in backups/$(shell date +%Y%m%d_%H%M%S)/"

# Performance monitoring
perf:
	@echo "📊 System Performance:"
	@docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}"

# Update images
update:
	@echo "📦 Updating Docker images..."
	@docker compose pull
	@docker compose build --pull
	@echo "✅ Images updated!"
