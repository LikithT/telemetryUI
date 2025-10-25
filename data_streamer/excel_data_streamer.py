import asyncio
import websockets
import json
import time
from datetime import datetime
import pandas as pd
import random

class ExcelDataStreamer:
    def __init__(self, excel_file_path):
        self.clients = set()
        self.running = False
        self.excel_data = None
        self.current_row = 0
        self.excel_file_path = excel_file_path
        self.load_excel_data()
        
    def load_excel_data(self):
        """Load Excel data from the file"""
        try:
            self.excel_data = pd.read_excel(self.excel_file_path)
            print(f"📊 Loaded {len(self.excel_data)} rows from Excel file")
            print(f"📋 Columns: {list(self.excel_data.columns)}")
        except Exception as e:
            print(f"❌ Error loading Excel file: {e}")
            # Fallback to sample data
            self.excel_data = pd.DataFrame({
                'Column1': range(1, 101),
                'Column2': range(1001, 1101)
            })
        
    async def register(self, websocket):
        """Register a new client"""
        self.clients.add(websocket)
        print(f"Client connected. Total clients: {len(self.clients)}")
        
    async def unregister(self, websocket):
        """Unregister a client"""
        self.clients.discard(websocket)
        print(f"Client disconnected. Total clients: {len(self.clients)}")
        
    async def broadcast(self, message):
        """Broadcast message to all connected clients"""
        if self.clients:
            await asyncio.gather(
                *[client.send(message) for client in self.clients],
                return_exceptions=True
            )
            
    def get_next_excel_row(self):
        """Get the next row from Excel data"""
        if self.excel_data is None or len(self.excel_data) == 0:
            return {'Column1': 0, 'Column2': 0}
            
        # Get current row
        row = self.excel_data.iloc[self.current_row]
        
        # Move to next row, cycle back to beginning if at end
        self.current_row = (self.current_row + 1) % len(self.excel_data)
        
        return row.to_dict()
    
    def generate_live_data_with_excel(self):
        """Generate live data using Excel numbers"""
        current_time = datetime.now().isoformat()
        excel_row = self.get_next_excel_row()
        
        # Use Excel data as base values and add some variation
        col1_base = float(excel_row.get('Column1', 0))
        col2_base = float(excel_row.get('Column2', 0))
        
        data = {
            "timestamp": current_time,
            "excel_data": {
                "row_number": self.current_row,
                "column1": col1_base,
                "column2": col2_base,
                "column1_variation": col1_base + random.uniform(-5, 5),
                "column2_variation": col2_base + random.uniform(-10, 10)
            },
            "derived_metrics": {
                "sum": col1_base + col2_base,
                "difference": col2_base - col1_base,
                "ratio": round(col2_base / col1_base if col1_base != 0 else 0, 2),
                "percentage": round((col2_base / col1_base * 100) if col1_base != 0 else 0, 2)
            },
            "trend_analysis": {
                "moving_average": round((col1_base + col2_base) / 2, 2),
                "volatility": round(abs(col2_base - col1_base) / col1_base * 100 if col1_base != 0 else 0, 2),
                "growth_rate": round(((col2_base - col1_base) / col1_base * 100) if col1_base != 0 else 0, 2)
            },
            "real_time_stats": {
                "current_time": datetime.now().strftime("%H:%M:%S"),
                "data_point": self.current_row + 1,
                "total_points": len(self.excel_data) if self.excel_data is not None else 0,
                "completion_percentage": round(((self.current_row + 1) / len(self.excel_data) * 100) if self.excel_data is not None else 0, 1)
            }
        }
        
        return data
        
    async def data_producer(self):
        """Continuously generate and broadcast Excel data"""
        while self.running:
            try:
                data = self.generate_live_data_with_excel()
                message = json.dumps(data)
                await self.broadcast(message)
                await asyncio.sleep(1)  # Send data every second
            except Exception as e:
                print(f"Error in data producer: {e}")
                await asyncio.sleep(1)
                
    async def handle_client(self, websocket, path):
        """Handle individual client connections"""
        await self.register(websocket)
        try:
            async for message in websocket:
                # Handle any messages from clients if needed
                print(f"Received message: {message}")
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            await self.unregister(websocket)
            
    async def start_server(self):
        """Start the WebSocket server"""
        self.running = True
        
        # Start the data producer
        data_task = asyncio.create_task(self.data_producer())
        
        # Start the WebSocket server
        server = await websockets.serve(
            self.handle_client,
            "localhost",
            8765
        )
        
        print("🚀 Excel Data WebSocket server started on ws://localhost:8765")
        print(f"📊 Streaming live data from Excel file with {len(self.excel_data) if self.excel_data is not None else 0} rows")
        print("🔄 Broadcasting Excel numbers with live variations...")
        
        # Keep the server running
        await server.wait_closed()

if __name__ == "__main__":
    # Use the Excel file
    excel_file = "../two_columns_1000_numbers.xlsx"
    streamer = ExcelDataStreamer(excel_file)
    try:
        asyncio.run(streamer.start_server())
    except KeyboardInterrupt:
        print("\n🛑 Excel Data Server stopped by user")
