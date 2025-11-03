# ESP32 Telemetry Monitor - Quick Start Guide

## What You Get

A complete desktop application that captures serial data from your ESP32 and displays 6 telemetry values in real-time graphs:

- **Battery Voltage** (V)
- **Battery Current** (A) 
- **Fuel Cell Voltage** (V)
- **Fuel Cell Current** (A)
- **Purge Interval** (seconds)
- **Purge Duration** (milliseconds)

## Features

✅ **Real-time Graphs**: Six separate live-updating charts  
✅ **Current Values Display**: Shows latest readings prominently  
✅ **Data Export**: Save captured data to CSV files  
✅ **Cross-platform**: Works on Windows, macOS, and Linux  
✅ **Easy Setup**: Simple installation and launch  

## ESP32 Data Format

Your ESP32 should send data in CSV format over serial at 115200 baud:

```
battery_voltage,battery_current,fuel_cell_voltage,fuel_cell_current,purge_interval,purge_duration
```

**Example data:**
```
12.5,2.3,24.1,1.8,30,100
11.8,2.1,23.9,1.7,30,100
12.2,2.4,24.3,1.9,30,100
```

## Installation & Setup

### Option 1: Simple Method (Recommended)

1. **Install dependencies using system package manager:**
   ```bash
   # macOS
   brew install python-tk
   pip3 install --user pyserial matplotlib numpy
   
   # Ubuntu/Debian
   sudo apt-get install python3-tk python3-pip
   pip3 install --user pyserial matplotlib numpy
   
   # Windows
   pip install pyserial matplotlib numpy
   ```

2. **Run the application:**
   ```bash
   python3 esp32_telemetry_monitor.py
   ```

### Option 2: Using Virtual Environment

1. **Create and activate virtual environment:**
   ```bash
   python3 -m venv esp32_env
   source esp32_env/bin/activate  # On Windows: esp32_env\Scripts\activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application:**
   ```bash
   python esp32_telemetry_monitor.py
   ```

### Option 3: Using the Startup Script (macOS/Linux)

```bash
chmod +x run_esp32_monitor.sh
./run_esp32_monitor.sh
```

## How to Use

1. **Connect ESP32**: Plug your ESP32 into your computer via USB

2. **Launch Application**: Use one of the methods above to start the program

3. **Configure Connection**:
   - Select your ESP32's serial port from the dropdown
   - Verify baud rate is set to 115200
   - Click "Connect"

4. **Monitor Data**: 
   - Watch real-time graphs update automatically
   - View current values in the right panel
   - Click "Save Data" to export to CSV

## Troubleshooting

### Port Not Found
- Ensure ESP32 is connected via USB
- Click "Refresh" to update available ports
- Try a different USB cable or port

### Connection Failed
- Check baud rate (should be 115200)
- Close other serial monitor applications
- Restart the ESP32

### No Data Displayed
- Verify ESP32 is sending data in correct CSV format
- Check for extra spaces or characters in data
- Use Arduino Serial Monitor to verify data format

### Python/tkinter Issues
- Install python-tk: `brew install python-tk` (macOS) or `sudo apt-get install python3-tk` (Linux)
- Try using system Python instead of Homebrew Python
- Use virtual environment with proper Python version

## File Overview

- `esp32_telemetry_monitor.py` - Main application
- `requirements.txt` - Python dependencies
- `run_esp32_monitor.sh` - Startup script (macOS/Linux)
- `ESP32_TELEMETRY_README.md` - Detailed documentation

## Support

The application displays helpful status messages and error dialogs. Common issues:

- **Serial Port Issues**: Check device connections and permissions
- **Data Format Issues**: Verify CSV format matches exactly
- **Performance Issues**: Application handles up to 1000 data points smoothly

## Ready to Run!

Just connect your ESP32, run the application, select the port, and start monitoring your telemetry data in real-time! 📈
