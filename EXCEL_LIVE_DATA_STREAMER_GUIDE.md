# Live Excel Data Streamer System

## Overview
This system reads Excel files and streams the data live to a beautiful Flutter mobile/desktop application. It demonstrates real-time data visualization with charts, metrics, and progress tracking.

## What You've Built

### 🔧 Components
1. **Excel Data Streamer** (`data_streamer/excel_data_streamer.py`)
   - Reads your Excel file (`two_columns_1000_numbers.xlsx`)
   - Processes data with calculations and analytics
   - Streams data via WebSocket on port 8765

2. **Flutter UI App** (`my_first_app/`)
   - Beautiful dashboard with live charts
   - Real-time metrics and progress tracking
   - Cross-platform (macOS, iOS, Android, Web)

### 📊 Features
- **Live Data Streaming**: Real-time Excel data updates
- **Interactive Charts**: Column values and derived metrics
- **Progress Tracking**: Shows completion percentage and current row
- **Data Analytics**: Moving averages, growth rates, volatility
- **Responsive UI**: Works on mobile and desktop

## 🚀 How to Run

### Prerequisites
- Python 3.7+ with pandas and openpyxl
- Flutter SDK
- macOS (for desktop app)

### Step 1: Start the Excel Data Streamer
```bash
# Navigate to the data streamer directory
cd data_streamer

# Start the Python data streamer
python excel_data_streamer.py
```

### Step 2: Run the Flutter App
```bash
# Navigate to the Flutter app directory
cd my_first_app

# Run on macOS
flutter run -d macos

# Or run on Chrome
flutter run -d chrome

# Or run on mobile device
flutter run
```

## 📱 What You'll See

### Dashboard Features
1. **Connection Status**: Green WiFi icon when connected
2. **Progress Bar**: Shows how much of the Excel file has been processed
3. **Live Metrics Cards**:
   - Column 1 & 2 values with variations
   - Sum and ratio calculations
   - Moving averages and growth rates
4. **Real-time Charts**:
   - Column values trending over time
   - Derived metrics visualization

### Data Flow
1. Python script reads Excel file row by row
2. Calculates derived metrics (sum, ratio, moving averages)
3. Sends JSON data via WebSocket every 0.5 seconds
4. Flutter app receives and displays data in real-time
5. Charts update automatically with smooth animations

## 🗂️ File Structure

```
telemetryUI/
├── data_streamer/
│   ├── excel_data_streamer.py    # Main data streaming script
│   └── requirements.txt          # Python dependencies
├── my_first_app/
│   ├── lib/
│   │   ├── main.dart            # Flutter app entry point
│   │   ├── models/
│   │   │   └── excel_data.dart  # Data models
│   │   └── services/
│   │       └── websocket_service.dart # WebSocket connection
│   └── macos/                   # macOS-specific configuration
└── two_columns_1000_numbers.xlsx # Your Excel data file
```

## 🔧 Customization

### Using Your Own Excel File
1. Replace `two_columns_1000_numbers.xlsx` with your Excel file
2. Update the file path in `excel_data_streamer.py`:
   ```python
   df = pd.read_excel('../your_excel_file.xlsx')
   ```
3. Modify column names and calculations as needed

### Changing Update Speed
In `excel_data_streamer.py`, modify the sleep duration:
```python
await asyncio.sleep(0.5)  # Change to desired interval
```

### Adding New Metrics
1. Add calculations in `excel_data_streamer.py`
2. Update the data models in `excel_data.dart`
3. Add new UI cards in `main.dart`

## 🎯 Key Technical Features

### Data Processing
- **Real-time Analytics**: Moving averages, volatility, growth rates
- **Error Handling**: Graceful handling of missing or invalid data
- **Memory Efficient**: Processes data row by row

### Flutter UI
- **Material Design 3**: Modern, beautiful UI
- **Responsive Charts**: Using fl_chart package
- **Real-time Updates**: Smooth animations and transitions
- **Cross-platform**: Runs on mobile, desktop, and web

### Network Communication
- **WebSocket Protocol**: Low-latency real-time communication
- **JSON Data Format**: Structured, extensible data exchange
- **Auto-reconnection**: Handles network interruptions gracefully

## 🚨 Troubleshooting

### Connection Issues
- Ensure the Python data streamer is running on port 8765
- Check firewall settings on macOS
- Verify network entitlements are properly configured

### Build Issues
- Run `flutter clean` and `flutter pub get`
- Ensure all dependencies are installed
- Check Flutter and Dart SDK versions

### Data Issues
- Verify Excel file format and column structure
- Check Python dependencies (pandas, openpyxl)
- Review console output for error messages

## 🎉 What's Next?

### Possible Enhancements
1. **Multiple Excel Files**: Support for multiple data sources
2. **Data Export**: Save processed data to new Excel files
3. **Real-time Filtering**: Filter data based on criteria
4. **Historical Data**: Store and display historical trends
5. **Alerts & Notifications**: Set thresholds and get alerts
6. **Web Dashboard**: Deploy to web for remote access

### Production Deployment
1. Build release versions of the Flutter app
2. Package Python script as a service
3. Add authentication and security
4. Deploy to cloud platforms
5. Add monitoring and logging

## 📝 Summary

You now have a complete live data streaming system that:
- ✅ Reads Excel files in real-time
- ✅ Processes and analyzes data
- ✅ Displays beautiful visualizations
- ✅ Runs on multiple platforms
- ✅ Handles network issues gracefully
- ✅ Provides real-time insights

This demonstrates modern software architecture combining Python data processing with Flutter mobile/desktop development for real-time data visualization.
