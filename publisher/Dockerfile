FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY telemetry_publisher.py .

# Create CSV backup directory
RUN mkdir -p /app/csv_backup

# Create non-root user
RUN useradd -m -u 1000 telemetry && chown -R telemetry:telemetry /app
USER telemetry

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import sys; sys.exit(0)"

# Default command
CMD ["python", "telemetry_publisher.py", "--device-id", "rc-001", "--car-id", "formula-e-01", "--simulate", "--endpoint", "http://otel-collector:4317"]
