import asyncio
import websockets
import json
import random
import time
from datetime import datetime
import threading

class LiveDataStreamer:
    def __init__(self):
        self.clients = set()
        self.running = False
        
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
            
    def generate_excel_data(self):
        """Generate sample Excel-like numerical data"""
        current_time = datetime.now().isoformat()
        
        # Simulate different types of numerical data you might find in Excel
        data = {
            "timestamp": current_time,
            "sales_figures": {
                "revenue": round(random.uniform(10000, 50000), 2),
                "units_sold": random.randint(100, 500),
                "conversion_rate": round(random.uniform(0.05, 0.25), 4)
            },
            "financial_metrics": {
                "stock_price": round(random.uniform(50, 200), 2),
                "market_cap": round(random.uniform(1000000, 5000000), 2),
                "pe_ratio": round(random.uniform(10, 30), 2)
            },
            "operational_data": {
                "cpu_usage": round(random.uniform(10, 90), 1),
                "memory_usage": round(random.uniform(20, 80), 1),
                "network_throughput": round(random.uniform(100, 1000), 2)
            },
            "sensor_readings": {
                "temperature": round(random.uniform(20, 35), 1),
                "humidity": round(random.uniform(30, 70), 1),
                "pressure": round(random.uniform(990, 1020), 2)
            }
        }
        
        return data
        
    async def data_producer(self):
        """Continuously generate and broadcast data"""
        while self.running:
            try:
                data = self.generate_excel_data()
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
        
        print("WebSocket server started on ws://localhost:8765")
        print("Broadcasting live Excel-like data...")
        
        # Keep the server running
        await server.wait_closed()

if __name__ == "__main__":
    streamer = LiveDataStreamer()
    try:
        asyncio.run(streamer.start_server())
    except KeyboardInterrupt:
        print("\nServer stopped by user")
