#!/bin/bash
set -e

# Wait for InfluxDB to be ready
until curl -f http://localhost:8086/health > /dev/null 2>&1; do
    echo "Waiting for InfluxDB to be ready..."
    sleep 2
done

echo "InfluxDB is ready, setting up database..."

# Create additional buckets for different retention policies
influx bucket create \
    --org rc-telemetry \
    --name telemetry-raw \
    --retention 7d \
    --token telemetry-token-12345 || echo "Raw bucket already exists"

influx bucket create \
    --org rc-telemetry \
    --name telemetry-1min \
    --retention 90d \
    --token telemetry-token-12345 || echo "1min bucket already exists"

influx bucket create \
    --org rc-telemetry \
    --name telemetry-1hour \
    --retention 1y \
    --token telemetry-token-12345 || echo "1hour bucket already exists"

# Create downsampling tasks
cat <<EOF > /tmp/downsample-1min.flux
option task = {name: "downsample-1min", every: 1m}

from(bucket: "telemetry")
    |> range(start: -2m)
    |> filter(fn: (r) => r._measurement == "battery_voltage_v" or 
                        r._measurement == "fuelcell_voltage_v" or 
                        r._measurement == "fuelcell_current_a" or 
                        r._measurement == "fuelcell_power_w")
    |> aggregateWindow(every: 1m, fn: mean, createEmpty: false)
    |> to(bucket: "telemetry-1min", org: "rc-telemetry")
EOF

cat <<EOF > /tmp/downsample-1hour.flux
option task = {name: "downsample-1hour", every: 1h}

from(bucket: "telemetry-1min")
    |> range(start: -2h)
    |> filter(fn: (r) => r._measurement == "battery_voltage_v" or 
                        r._measurement == "fuelcell_voltage_v" or 
                        r._measurement == "fuelcell_current_a" or 
                        r._measurement == "fuelcell_power_w")
    |> aggregateWindow(every: 1h, fn: mean, createEmpty: false)
    |> to(bucket: "telemetry-1hour", org: "rc-telemetry")
EOF

# Create downsampling tasks
influx task create \
    --org rc-telemetry \
    --token telemetry-token-12345 \
    --file /tmp/downsample-1min.flux || echo "1min downsampling task already exists"

influx task create \
    --org rc-telemetry \
    --token telemetry-token-12345 \
    --file /tmp/downsample-1hour.flux || echo "1hour downsampling task already exists"

echo "InfluxDB setup completed successfully!"
