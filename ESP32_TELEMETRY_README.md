# ESP32 Telemetry Monitor

A desktop GUI application that captures CSV serial data from ESP32 and displays real-time graphs for six telemetry values: Battery Voltage, Battery Current, Fuel Cell Voltage, Fuel Cell Current, Purge Interval, and Purge Duration.

## Features

- **Real-time Data Capture**: Continuously reads CSV data from ESP32 via serial port
- **Live Graphing**: Six separate graphs showing real-time telemetry data
- **Current Values Display**: Shows the latest values for all six parameters
- **Data Export**: Save captured data to CSV files for analysis
- **Cross-platform**: Works on Windows, macOS, and Linux

## Installation

### Prerequisites
- Python 3.7 or higher
- pip (Python package installer)

### Setup Instructions

1. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the application**:
   ```bash
   python esp32_telemetry_monitor.py
   ```

## Usage

### ESP32 Data Format
Your ESP32 should send CSV data in the following format over serial:
```
battery_voltage,battery_current,fuel_cell_voltage,fuel_cell_current,purge_interval,purge_duration
```

Example:
```
12.5,2.3,24.1,1.8,30,100
11.8,2.1,23.9,1.7,30,100
12.2,2.4,24.3,1.9,30,100
```

### Application Interface

1. **Serial Connection**:
   - Select your ESP32's COM port from the dropdown
   - Verify baud rate is set to 115200 (or adjust as needed)
   - Click "Connect" to start receiving data

2. **Real-time Monitoring**:
   - View current values in the right panel
   - Monitor six real-time graphs showing data trends
   - Data automatically scrolls to show the latest 1000 points

3. **Data Export**:
   - Click "Save Data" to export collected data to CSV
   - Choose filename and location
   - Data includes timestamps for all captured values

### Troubleshooting

**Port Not Found**:
- Make sure ESP32 is connected via USB
- Click "Refresh" to update available ports
- On Linux/macOS, you may need to add your user to the dialout group

**Connection Failed**:
- Verify correct baud rate (default: 115200)
- Check if another application is using the serial port
- Try different USB cable or port

**No Data Displayed**:
- Verify ESP32 is sending data in correct CSV format
- Check serial monitor to confirm data format
- Ensure no extra spaces or characters in CSV data

## Supported Platforms

- **Windows**: COM ports (COM1, COM2, etc.)
- **macOS**: USB serial ports (/dev/cu.usbserial-*, /dev/cu.usbmodem-*)
- **Linux**: USB serial ports (/dev/ttyUSB*, /dev/ttyACM*)

## Data Parameters

| Parameter | Unit | Description |
|-----------|------|-------------|
| Battery Voltage | V | Current battery voltage |
| Battery Current | A | Current battery current draw |
| Fuel Cell Voltage | V | Fuel cell output voltage |
| Fuel Cell Current | A | Fuel cell output current |
| Purge Interval | s | Time between purge cycles |
| Purge Duration | ms | Duration of each purge cycle |

## Technical Details

- **Data Storage**: Keeps last 1000 data points in memory
- **Update Rate**: Processes data every 100ms
- **Graph Refresh**: Real-time updates at 10 FPS
- **Threading**: Serial reading in separate thread for smooth UI
- **Export Format**: CSV with timestamps and all telemetry values
