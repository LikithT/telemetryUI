#!/usr/bin/env python3
"""
OpenTelemetry-based RC/Fuel Cell Telemetry Publisher
Simulates or reads sensor data and exports via OTLP over gRPC
"""

import asyncio
import csv
import json
import logging
import math
import os
import random
import re
import signal
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional, Tuple, List

import backoff
import click
import numpy as np
import pandas as pd
import serial
import serial.tools.list_ports
from opentelemetry import metrics
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.metrics import set_meter_provider
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import SERVICE_NAME, SERVICE_VERSION, Resource
from pydantic import BaseModel

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class TelemetryConfig(BaseModel):
    """Configuration for telemetry publisher"""
    device_id: str
    car_id: str
    endpoint: str
    hz: float = 10.0
    simulate: bool = True
    firmware_version: str = "1.0.0"
    team: str = "RC-Racing"
    location: str = "test-track"
    pack_id: str = "pack-001"
    sensor_channel: str = "primary"
    run_id: Optional[str] = None
    csv_backup_dir: str = "./csv_backup"

class ComPortReader:
    """Reads telemetry data from COM ports"""
    
    def __init__(self, config: TelemetryConfig):
        self.config = config
        self.serial_connection = None
        self.last_readings = {
            "battery_voltage_v": 0.0,
            "fuelcell_voltage_v": 0.0,
            "fuelcell_current_a": 0.0,
            "fuelcell_power_w": 0.0
        }
        self.scan_and_connect()
    
    def scan_com_ports(self) -> List[str]:
        """Scan for available COM ports"""
        ports = serial.tools.list_ports.comports()
        available_ports = []
        
        logger.info("Scanning for COM ports...")
        for port in ports:
            available_ports.append(port.device)
            logger.info(f"Found COM port: {port.device} - {port.description}")
        
        return available_ports
    
    def test_port_for_data(self, port_name: str, timeout: float = 2.0) -> bool:
        """Test if a port has incoming data"""
        try:
            with serial.Serial(port_name, baudrate=9600, timeout=timeout) as ser:
                logger.info(f"Testing {port_name} for data...")
                start_time = time.time()
                
                while time.time() - start_time < timeout:
                    if ser.in_waiting > 0:
                        data = ser.readline().decode('utf-8', errors='ignore').strip()
                        if data:
                            logger.info(f"Data found on {port_name}: {data[:50]}...")
                            return True
                    time.sleep(0.1)
                
                logger.info(f"No data received on {port_name} within {timeout}s")
                return False
                
        except Exception as e:
            logger.warning(f"Error testing {port_name}: {e}")
            return False
    
    def scan_and_connect(self):
        """Scan COM ports and connect to the first one with data"""
        available_ports = self.scan_com_ports()
        
        if not available_ports:
            logger.warning("No COM ports found!")
            return
        
        # Test each port for incoming data
        for port in available_ports:
            if self.test_port_for_data(port):
                try:
                    self.serial_connection = serial.Serial(
                        port, 
                        baudrate=9600,
                        timeout=1.0,
                        bytesize=serial.EIGHTBITS,
                        parity=serial.PARITY_NONE,
                        stopbits=serial.STOPBITS_ONE
                    )
                    logger.info(f"Connected to {port} for telemetry data")
                    return
                except Exception as e:
                    logger.error(f"Failed to connect to {port}: {e}")
        
        logger.warning("No COM ports with data found. Using default values.")
    
    def parse_data_line(self, line: str) -> Optional[Dict[str, float]]:
        """Parse a line of data from the COM port
        
        Expected formats:
        - CSV: voltage,current,power,temp
        - Key-value: V=12.5,I=10.2,P=128.0,T=25.5
        - JSON: {"voltage": 12.5, "current": 10.2, "power": 128.0}
        """
        line = line.strip()
        if not line:
            return None
        
        try:
            # Try JSON format first
            if line.startswith('{') and line.endswith('}'):
                data = json.loads(line)
                return {
                    "battery_voltage_v": float(data.get('battery_voltage', data.get('voltage', 0))),
                    "fuelcell_voltage_v": float(data.get('fuelcell_voltage', data.get('fc_voltage', 0))),
                    "fuelcell_current_a": float(data.get('fuelcell_current', data.get('current', 0))),
                    "fuelcell_power_w": float(data.get('fuelcell_power', data.get('power', 0)))
                }
            
            # Try key-value format (V=12.5,I=10.2,P=128.0)
            elif '=' in line:
                readings = {}
                pairs = line.split(',')
                for pair in pairs:
                    if '=' in pair:
                        key, value = pair.split('=', 1)
                        key = key.strip().upper()
                        try:
                            val = float(value.strip())
                            if key in ['V', 'VOLTAGE', 'BAT_V', 'BATTERY']:
                                readings['battery_voltage_v'] = val
                            elif key in ['FC_V', 'FUELCELL_V', 'FC_VOLTAGE']:
                                readings['fuelcell_voltage_v'] = val
                            elif key in ['I', 'CURRENT', 'FC_I', 'FUELCELL_I']:
                                readings['fuelcell_current_a'] = val
                            elif key in ['P', 'POWER', 'FC_P', 'FUELCELL_P']:
                                readings['fuelcell_power_w'] = val
                        except ValueError:
                            continue
                
                if readings:
                    # Fill missing values with last known values
                    for key in self.last_readings:
                        if key not in readings:
                            readings[key] = self.last_readings[key]
                    return readings
            
            # Try CSV format (voltage,current,power,temp)
            else:
                values = [float(x.strip()) for x in line.split(',')]
                if len(values) >= 3:
                    return {
                        "battery_voltage_v": values[0] if len(values) > 0 else 0.0,
                        "fuelcell_voltage_v": values[1] if len(values) > 1 else 0.0,
                        "fuelcell_current_a": values[2] if len(values) > 2 else 0.0,
                        "fuelcell_power_w": values[3] if len(values) > 3 else values[1] * values[2]
                    }
        
        except (ValueError, json.JSONDecodeError, IndexError) as e:
            logger.debug(f"Failed to parse line '{line}': {e}")
            return None
        
        return None
    
    def get_sensor_readings(self) -> Dict[str, float]:
        """Get sensor readings from COM port"""
        if not self.serial_connection or not self.serial_connection.is_open:
            logger.warning("No serial connection available, using last known values")
            return self.last_readings.copy()
        
        try:
            # Check if data is available
            if self.serial_connection.in_waiting > 0:
                line = self.serial_connection.readline().decode('utf-8', errors='ignore').strip()
                
                if line:
                    logger.debug(f"Raw data: {line}")
                    parsed_data = self.parse_data_line(line)
                    
                    if parsed_data:
                        self.last_readings.update(parsed_data)
                        logger.debug(f"Parsed readings: {parsed_data}")
                    else:
                        logger.debug(f"Could not parse: {line}")
            
            return self.last_readings.copy()
            
        except Exception as e:
            logger.error(f"Error reading from COM port: {e}")
            # Try to reconnect
            try:
                if self.serial_connection:
                    self.serial_connection.close()
                self.scan_and_connect()
            except:
                pass
            
            return self.last_readings.copy()
    
    def close(self):
        """Close the serial connection"""
        if self.serial_connection and self.serial_connection.is_open:
            self.serial_connection.close()
            logger.info("Serial connection closed")

class SensorSimulator:
    """Simulates realistic RC/fuel cell sensor data with noise and dynamics"""
    
    def __init__(self, config: TelemetryConfig):
        self.config = config
        self.time_start = time.time()
        self.throttle_position = 0.0
        self.load_factor = 1.0
        
        # Battery parameters (3S Li-ion)
        self.battery_nominal_voltage = 11.1  # 3.7V * 3 cells
        self.battery_min_voltage = 9.0       # 3.0V * 3 cells
        
        # Fuel cell parameters
        self.fc_nominal_voltage = 12.0
        self.fc_max_current = 50.0
        
        # State tracking
        self.fuel_cell_temp = 25.0
        self.battery_soc = 1.0  # State of charge
    
    def get_sensor_readings(self) -> Dict[str, float]:
        """Get simulated sensor readings for current timestamp"""
        elapsed_time = time.time() - self.time_start
        
        return {
            "battery_voltage_v": round(11.1 + random.uniform(-0.5, 0.5), 3),
            "fuelcell_voltage_v": round(12.0 + random.uniform(-0.3, 0.3), 3),
            "fuelcell_current_a": round(10.0 + random.uniform(-2.0, 2.0), 3),
            "fuelcell_power_w": round(120.0 + random.uniform(-20.0, 20.0), 3)
        }

class CSVBackup:
    """Handles local CSV backup and backfill when network is restored"""
    
    def __init__(self, config: TelemetryConfig):
        self.config = config
        self.backup_dir = Path(config.csv_backup_dir)
        self.backup_dir.mkdir(exist_ok=True)
        self.current_file = None
        self.csv_writer = None
        
    def initialize_csv(self):
        """Initialize CSV file for current run"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"telemetry_{self.config.device_id}_{timestamp}.csv"
        self.current_file = self.backup_dir / filename
        
        # Create CSV with headers
        with open(self.current_file, 'w', newline='') as f:
            fieldnames = [
                'timestamp', 'device_id', 'car_id', 'run_id', 'pack_id',
                'battery_voltage_v', 'fuelcell_voltage_v', 'fuelcell_current_a', 'fuelcell_power_w'
            ]
            self.csv_writer = csv.DictWriter(f, fieldnames=fieldnames)
            self.csv_writer.writeheader()
    
    def log_reading(self, timestamp: float, readings: Dict[str, float]):
        """Log reading to CSV backup"""
        if not self.current_file:
            self.initialize_csv()
        
        with open(self.current_file, 'a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'timestamp', 'device_id', 'car_id', 'run_id', 'pack_id',
                'battery_voltage_v', 'fuelcell_voltage_v', 'fuelcell_current_a', 'fuelcell_power_w'
            ])
            
            row = {
                'timestamp': datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat(),
                'device_id': self.config.device_id,
                'car_id': self.config.car_id,
                'run_id': self.config.run_id or f"run_{int(timestamp)}",
                'pack_id': self.config.pack_id,
                **readings
            }
            writer.writerow(row)

class TelemetryPublisher:
    """Main telemetry publisher class"""
    
    def __init__(self, config: TelemetryConfig):
        self.config = config
        self.running = True
        self.simulator = SensorSimulator(config) if config.simulate else None
        self.com_reader = ComPortReader(config) if not config.simulate else None
        self.csv_backup = CSVBackup(config)
        
        # Initialize OpenTelemetry
        self._setup_telemetry()
        
        # Create meters
        self._create_meters()
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _setup_telemetry(self):
        """Setup OpenTelemetry metrics pipeline"""
        # Create resource with attributes
        resource = Resource.create({
            SERVICE_NAME: "rc-telemetry-publisher",
            SERVICE_VERSION: self.config.firmware_version,
            "device.id": self.config.device_id,
            "car.id": self.config.car_id,
            "team": self.config.team,
            "location": self.config.location,
        })
        
        # Create OTLP exporter
        exporter = OTLPMetricExporter(
            endpoint=self.config.endpoint,
            insecure=True,
        )
        
        # Create metric reader with 1-second export interval
        reader = PeriodicExportingMetricReader(
            exporter=exporter,
            export_interval_millis=1000,
        )
        
        # Setup meter provider
        provider = MeterProvider(resource=resource, metric_readers=[reader])
        set_meter_provider(provider)
        
        # Get meter
        self.meter = metrics.get_meter("rc-telemetry", "1.0.0")
    
    def _create_meters(self):
        """Create OpenTelemetry meters for each metric"""
        # Battery voltage gauge
        self.battery_voltage_gauge = self.meter.create_gauge(
            name="battery_voltage_v",
            description="Battery pack voltage in volts",
            unit="V"
        )
        
        # Fuel cell voltage gauge
        self.fuelcell_voltage_gauge = self.meter.create_gauge(
            name="fuelcell_voltage_v",
            description="Fuel cell stack voltage in volts", 
            unit="V"
        )
        
        # Fuel cell current gauge
        self.fuelcell_current_gauge = self.meter.create_gauge(
            name="fuelcell_current_a",
            description="Fuel cell current in amperes",
            unit="A"
        )
        
        # Fuel cell power gauge
        self.fuelcell_power_gauge = self.meter.create_gauge(
            name="fuelcell_power_w",
            description="Fuel cell power output in watts",
            unit="W"
        )
    
    def _get_point_attributes(self) -> Dict[str, str]:
        """Get point-in-time attributes for metrics"""
        return {
            "pack_id": self.config.pack_id,
            "sensor_channel": self.config.sensor_channel,
            "run_id": self.config.run_id or f"run_{int(time.time())}",
        }
    
    @backoff.on_exception(backoff.expo, Exception, max_tries=3, max_time=30)
    def publish_metrics(self, readings: Dict[str, float]):
        """Publish metrics to OpenTelemetry collector with retry logic"""
        attributes = self._get_point_attributes()
        timestamp_ns = time.time_ns()
        
        # Record all metrics
        self.battery_voltage_gauge.set(readings["battery_voltage_v"], attributes)
        self.fuelcell_voltage_gauge.set(readings["fuelcell_voltage_v"], attributes)
        self.fuelcell_current_gauge.set(readings["fuelcell_current_a"], attributes)
        self.fuelcell_power_gauge.set(readings["fuelcell_power_w"], attributes)
        
        logger.debug(f"Published metrics: {readings}")
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.running = False
        
        # Clean up COM port connection
        if self.com_reader:
            self.com_reader.close()
    
    async def run(self):
        """Main execution loop"""
        logger.info(f"Starting telemetry publisher for device {self.config.device_id}")
        logger.info(f"Publishing to: {self.config.endpoint}")
        logger.info(f"Frequency: {self.config.hz} Hz")
        logger.info(f"Simulation mode: {self.config.simulate}")
        
        # Initialize CSV backup
        self.csv_backup.initialize_csv()
        
        # Calculate sleep interval
        sleep_interval = 1.0 / self.config.hz
        
        # Main data collection loop
        while self.running:
            try:
                start_time = time.time()
                
                # Get sensor readings
                if self.simulator:
                    readings = self.simulator.get_sensor_readings()
                elif self.com_reader:
                    readings = self.com_reader.get_sensor_readings()
                else:
                    # Fallback to default values
                    readings = {
                        "battery_voltage_v": 0.0,
                        "fuelcell_voltage_v": 0.0,
                        "fuelcell_current_a": 0.0,
                        "fuelcell_power_w": 0.0
                    }
                
                # Log to CSV backup
                self.csv_backup.log_reading(start_time, readings)
                
                # Publish to OpenTelemetry
                try:
                    self.publish_metrics(readings)
                except Exception as e:
                    logger.warning(f"Failed to publish metrics: {e}")
                    # Continue running, CSV backup will preserve data
                
                # Log current readings
                logger.info(f"Battery: {readings['battery_voltage_v']}V, "
                           f"FC: {readings['fuelcell_voltage_v']}V, "
                           f"{readings['fuelcell_current_a']}A, "
                           f"{readings['fuelcell_power_w']}W")
                
                # Sleep for remaining time in interval
                elapsed = time.time() - start_time
                sleep_time = max(0, sleep_interval - elapsed)
                if sleep_time > 0:
                    await asyncio.sleep(sleep_time)
                    
            except Exception as e:
                logger.error(f"Error in main loop: {e}")
                await asyncio.sleep(sleep_interval)
        
        logger.info("Telemetry publisher stopped")


@click.command()
@click.option('--device-id', required=True, help='Device identifier')
@click.option('--car-id', required=True, help='Car identifier')
@click.option('--endpoint', default='http://localhost:4317', help='OTLP endpoint')
@click.option('--hz', default=10.0, help='Sampling frequency in Hz')
@click.option('--simulate', is_flag=True, default=False, help='Use simulation mode')
@click.option('--run-id', default=None, help='Run identifier (auto-generated if not provided)')
@click.option('--pack-id', default='pack-001', help='Battery pack identifier')
@click.option('--firmware-version', default='1.0.0', help='Firmware version')
@click.option('--team', default='RC-Racing', help='Team name')
@click.option('--location', default='test-track', help='Location')
def main(device_id: str, car_id: str, endpoint: str, hz: float, simulate: bool,
         run_id: Optional[str], pack_id: str, firmware_version: str, team: str, location: str):
    """OpenTelemetry RC/Fuel Cell Telemetry Publisher"""
    
    # Create configuration
    config = TelemetryConfig(
        device_id=device_id,
        car_id=car_id,
        endpoint=endpoint,
        hz=hz,
        simulate=simulate,
        run_id=run_id,
        pack_id=pack_id,
        firmware_version=firmware_version,
        team=team,
        location=location
    )
    
    # Create and run publisher
    publisher = TelemetryPublisher(config)
    
    try:
        # Use uvloop for better performance if available
        try:
            import uvloop
            uvloop.install()
        except ImportError:
            pass
        
        # Run the publisher
        asyncio.run(publisher.run())
    except KeyboardInterrupt:
        logger.info("Publisher stopped by user")
    except Exception as e:
        logger.error(f"Publisher failed: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
