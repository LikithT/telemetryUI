#!/bin/bash

# ESP32 Telemetry Monitor Startup Script

echo "ESP32 Telemetry Monitor"
echo "======================"

# Check if virtual environment exists
if [ ! -d "esp32_env_new" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv esp32_env_new
fi

# Activate virtual environment and install dependencies
echo "Setting up environment..."
source esp32_env_new/bin/activate

# Install dependencies if needed
pip install -q -r requirements.txt

echo "Starting ESP32 Telemetry Monitor..."
echo ""
echo "Instructions:"
echo "1. Connect your ESP32 via USB"
echo "2. Select the correct serial port in the application"
echo "3. Set baud rate to 115200"
echo "4. Click Connect to start monitoring"
echo ""
echo "Expected ESP32 data format (CSV):"
echo "battery_voltage,battery_current,fuel_cell_voltage,fuel_cell_current,purge_interval,purge_duration"
echo ""

# Try to run with the Python that has tkinter support
if command -v /opt/homebrew/bin/python3.14 >/dev/null 2>&1; then
    echo "Using Python 3.14 with tkinter support..."
    echo "Installing dependencies for Python 3.14..."
    /opt/homebrew/bin/python3.14 -m pip install --user -q -r requirements.txt
    /opt/homebrew/bin/python3.14 esp32_telemetry_monitor.py
elif command -v /usr/bin/python3 >/dev/null 2>&1; then
    echo "Using system Python..."
    /usr/bin/python3 esp32_telemetry_monitor.py
else
    echo "Using default Python..."
    python3 esp32_telemetry_monitor.py
fi
