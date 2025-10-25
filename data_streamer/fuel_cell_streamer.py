import asyncio
import websockets
import json
import pandas as pd
import numpy as np
from datetime import datetime
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FuelCellTelemetryStreamer:
    def __init__(self, excel_file='../fuel_cell_telemetry_data.xlsx'):
        self.excel_file = excel_file
        self.df = None
        self.current_row = 0
        self.connected_clients = set()
        self.load_data()
        
    def load_data(self):
        """Load Excel data"""
        try:
            self.df = pd.read_excel(self.excel_file)
            logger.info(f"Loaded {len(self.df)} rows from {self.excel_file}")
            logger.info(f"Columns: {list(self.df.columns)}")
        except Exception as e:
            logger.error(f"Error loading Excel file: {e}")
            
    def get_current_data(self):
        """Get current row data"""
        if self.df is None or self.current_row >= len(self.df):
            return None
            
        row = self.df.iloc[self.current_row]
        
        # Prepare telemetry data
        telemetry_data = {
            'timestamp': datetime.now().isoformat(),
            'time': float(row['Time']),
            'fuel_cell_voltage': float(row['Fuel_Cell_Voltage']),
            'fuel_cell_current': float(row['Fuel_Cell_Current']),
            'battery_voltage': float(row['Battery_Voltage']),
            'battery_current': float(row['Battery_Current']),
            'purge_interval': float(row['Purge_Interval']),
            'row_number': self.current_row + 1,
            'total_rows': len(self.df),
            'progress': round((self.current_row + 1) / len(self.df) * 100, 1)
        }
        
        # Calculate derived metrics
        telemetry_data['fuel_cell_power'] = telemetry_data['fuel_cell_voltage'] * telemetry_data['fuel_cell_current']
        telemetry_data['battery_power'] = telemetry_data['battery_voltage'] * abs(telemetry_data['battery_current'])
        telemetry_data['total_power'] = telemetry_data['fuel_cell_power'] + telemetry_data['battery_power']
        
        # Battery state
        if telemetry_data['battery_current'] < 0:
            telemetry_data['battery_state'] = 'Charging'
        elif telemetry_data['battery_current'] > 1:
            telemetry_data['battery_state'] = 'Discharging'
        else:
            telemetry_data['battery_state'] = 'Idle'
            
        # Purge status
        telemetry_data['purge_status'] = 'Active' if telemetry_data['purge_interval'] < 1 else 'Idle'
        
        self.current_row += 1
        
        # Reset to beginning when we reach the end
        if self.current_row >= len(self.df):
            self.current_row = 0
            logger.info("Reached end of data, restarting from beginning")
            
        return telemetry_data
        
    async def register_client(self, websocket, path):
        """Register a new client"""
        self.connected_clients.add(websocket)
        logger.info(f"Client connected. Total clients: {len(self.connected_clients)}")
        
        try:
            await websocket.wait_closed()
        finally:
            self.connected_clients.remove(websocket)
            logger.info(f"Client disconnected. Total clients: {len(self.connected_clients)}")
            
    async def broadcast_data(self):
        """Broadcast data to all connected clients"""
        while True:
            try:
                if self.connected_clients:
                    data = self.get_current_data()
                    if data:
                        message = json.dumps(data)
                        # Send to all connected clients
                        disconnected_clients = set()
                        for client in self.connected_clients:
                            try:
                                await client.send(message)
                            except websockets.exceptions.ConnectionClosed:
                                disconnected_clients.add(client)
                                
                        # Remove disconnected clients
                        self.connected_clients -= disconnected_clients
                        
                        logger.info(f"Broadcasted fuel cell data to {len(self.connected_clients)} clients")
                        logger.info(f"Time: {data['time']:.1f}s, FC: {data['fuel_cell_voltage']:.3f}V/{data['fuel_cell_current']:.2f}A, Battery: {data['battery_voltage']:.3f}V/{data['battery_current']:.2f}A")
                        
                await asyncio.sleep(0.5)  # Send data every 500ms
                
            except Exception as e:
                logger.error(f"Error in broadcast_data: {e}")
                await asyncio.sleep(1)
                
    async def start_server(self):
        """Start the WebSocket server"""
        logger.info("Starting Fuel Cell Telemetry WebSocket server on localhost:8765")
        
        # Start the broadcast task
        broadcast_task = asyncio.create_task(self.broadcast_data())
        
        # Start the WebSocket server
        async with websockets.serve(self.register_client, "0.0.0.0", 8765):
            logger.info("Fuel Cell Telemetry server is running. Press Ctrl+C to stop.")
            await broadcast_task

if __name__ == "__main__":
    streamer = FuelCellTelemetryStreamer()
    try:
        asyncio.run(streamer.start_server())
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
