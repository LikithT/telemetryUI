#!/bin/bash

echo "🚀 Starting Live Excel Data Streamer"
echo "====================================="

# Check if websockets is installed
python -c "import websockets" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "📦 Installing websockets package..."
    pip install websockets==11.0.3
fi

echo "🔄 Starting WebSocket server on localhost:8765..."
echo "📊 Broadcasting live Excel-like data..."
echo ""
echo "💡 To test the Flutter app:"
echo "   1. Open a new terminal"
echo "   2. Run: cd my_first_app && flutter run"
echo ""
echo "🛑 Press Ctrl+C to stop the server"
echo "====================================="

cd data_streamer
python data_generator.py
