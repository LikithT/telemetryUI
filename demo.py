#!/usr/bin/env python3
"""
RC Telemetry System Demonstration Script

This script demonstrates the RC telemetry system without requiring Docker.
It simulates the telemetry data generation and shows what the system would do.
"""

import time
import random
import math
import json
from datetime import datetime, timezone
from typing import Dict, List, Any

class TelemetrySimulator:
    """Simulates RC telemetry data similar to the real publisher"""
    
    def __init__(self, device_id: str = "rc-001", hz: int = 10):
        self.device_id = device_id
        self.hz = hz
        self.interval = 1.0 / hz
        self.start_time = time.time()
        
        # Simulation state
        self.throttle_position = 0.0
        self.battery_cycles = 0
        self.fuel_cell_load = 0.0
        
        # Resource attributes
        self.resource_attributes = {
            "device.id": device_id,
            "car.id": "formula-student-2024",
            "firmware.version": "v1.2.3",
            "team": "university-racing",
            "location": "silverstone"
        }
        
        print(f"🏁 RC Telemetry Simulator Starting")
        print(f"📡 Device ID: {device_id}")
        print(f"🔄 Sampling Rate: {hz} Hz")
        print(f"⚡ Simulating realistic fuel cell and battery data...")
        print()

    def generate_throttle_input(self, elapsed_time: float) -> float:
        """Generate realistic throttle input with acceleration/braking phases"""
        # Create realistic driving pattern
        cycle_time = 30.0  # 30 second cycle
        phase = (elapsed_time % cycle_time) / cycle_time
        
        if phase < 0.3:  # Acceleration phase
            return min(0.9, phase * 3.0)
        elif phase < 0.6:  # Steady state
            return 0.8 + random.uniform(-0.1, 0.1)
        elif phase < 0.8:  # Deceleration
            return max(0.2, 0.8 - (phase - 0.6) * 4.0)
        else:  # Coasting/braking
            return 0.1 + random.uniform(0, 0.1)

    def generate_battery_voltage(self, throttle: float) -> float:
        """Generate realistic battery voltage with sag under load"""
        base_voltage = 11.1  # 3S LiPo nominal
        
        # Voltage sag under load (more sag = higher current draw)
        load_sag = throttle * 0.8
        
        # Battery degradation over time
        cycles = self.battery_cycles
        degradation = min(0.5, cycles * 0.001)
        
        # Add some noise
        noise = random.uniform(-0.05, 0.05)
        
        voltage = base_voltage - load_sag - degradation + noise
        return max(6.0, voltage)  # Don't go below cutoff

    def generate_fuel_cell_voltage(self, throttle: float) -> float:
        """Generate fuel cell voltage based on load"""
        # Fuel cell voltage drops under load
        no_load_voltage = 12.0
        load_drop = throttle * 2.0
        
        # Add some realistic variation
        variation = random.uniform(-0.1, 0.1)
        
        voltage = no_load_voltage - load_drop + variation
        return max(8.0, voltage)

    def generate_fuel_cell_current(self, throttle: float, fc_voltage: float) -> float:
        """Generate fuel cell current based on throttle and voltage"""
        # Current increases with throttle demand
        base_current = throttle * 40.0  # Up to 40A at full throttle
        
        # Add current spikes for realistic behavior
        if random.random() < 0.1:  # 10% chance of spike
            base_current += random.uniform(5, 15)
        
        # Add some noise
        noise = random.uniform(-1, 1)
        
        current = max(0, base_current + noise)
        return min(50.0, current)  # Current limit

    def generate_sample(self) -> Dict[str, Any]:
        """Generate a complete telemetry sample"""
        elapsed_time = time.time() - self.start_time
        
        # Generate throttle input
        self.throttle_position = self.generate_throttle_input(elapsed_time)
        
        # Generate sensor readings
        battery_voltage = self.generate_battery_voltage(self.throttle_position)
        fc_voltage = self.generate_fuel_cell_voltage(self.throttle_position)
        fc_current = self.generate_fuel_cell_current(self.throttle_position, fc_voltage)
        fc_power = fc_voltage * fc_current
        
        # Update state
        self.battery_cycles += 0.0001  # Simulate battery aging
        
        timestamp = datetime.now(timezone.utc).isoformat()
        run_id = f"demo-run-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        
        return {
            "timestamp": timestamp,
            "metrics": {
                "battery_voltage_v": round(battery_voltage, 3),
                "fuelcell_voltage_v": round(fc_voltage, 3),
                "fuelcell_current_a": round(fc_current, 3),
                "fuelcell_power_w": round(fc_power, 3)
            },
            "attributes": {
                **self.resource_attributes,
                "run_id": run_id,
                "pack_id": "pack-1",
                "sensor_channel": "ch0"
            },
            "throttle_debug": round(self.throttle_position, 2)
        }

def print_dashboard_header():
    """Print a fancy dashboard header"""
    print("=" * 80)
    print("🏎️  RC TELEMETRY DASHBOARD - LIVE DATA STREAM")
    print("=" * 80)
    print("🔋 Battery Voltage │ ⚡ Fuel Cell V │ 🔌 FC Current │ 💪 FC Power │ 🎮 Throttle")
    print("-" * 80)

def print_sample_row(sample: Dict[str, Any], sample_count: int):
    """Print a sample in dashboard format"""
    metrics = sample["metrics"]
    throttle = sample["throttle_debug"]
    
    # Create visual bars for metrics
    batt_bar = "█" * max(1, int(metrics["battery_voltage_v"]))
    fc_v_bar = "█" * max(1, int(metrics["fuelcell_voltage_v"]))
    fc_a_bar = "█" * max(1, int(metrics["fuelcell_current_a"] / 5))
    fc_p_bar = "█" * max(1, int(metrics["fuelcell_power_w"] / 50))
    throttle_bar = "█" * max(1, int(throttle * 10))
    
    # Format with colors (basic terminal colors)
    print(f"{sample_count:3d} │ "
          f"{metrics['battery_voltage_v']:5.2f}V {batt_bar[:10]:<10} │ "
          f"{metrics['fuelcell_voltage_v']:5.2f}V {fc_v_bar[:8]:<8} │ "
          f"{metrics['fuelcell_current_a']:5.1f}A {fc_a_bar[:8]:<8} │ "
          f"{metrics['fuelcell_power_w']:6.1f}W {fc_p_bar[:8]:<8} │ "
          f"{throttle:4.2f} {throttle_bar[:10]:<10}")
    
    # Check for alerts
    if metrics["battery_voltage_v"] < 6.6:
        print("🚨 BATTERY UNDERVOLTAGE ALERT! 🚨")
    if metrics["fuelcell_current_a"] > 45:
        print("⚠️  FUEL CELL OVERCURRENT WARNING! ⚠️")

def print_system_info():
    """Print system architecture and features"""
    print("\n🏗️  SYSTEM ARCHITECTURE")
    print("=" * 50)
    print("Edge Device (Python) → OpenTelemetry Collector → InfluxDB")
    print("                    ↓")
    print("React Dashboard ← FastAPI ← Time Series DB")
    print("     (Animated)      (REST API)")
    
    print("\n🎨 DASHBOARD FEATURES")
    print("• Monochrome black & white theme")
    print("• Smooth line drawing animations (900ms)")
    print("• Real-time streaming (150ms transitions)")
    print("• EMA smoothing toggle")
    print("• Mobile responsive design")
    print("• CSV export functionality")
    
    print("\n🚨 ALERTING RULES")
    print("• Battery undervoltage: <6.6V for 2s")
    print("• Fuel cell overcurrent: >45A for 1s")
    print("• Data dropout: no samples for >3s")
    
    print("\n📊 TELEMETRY METRICS")
    print("• battery_voltage_v (gauge, V)")
    print("• fuelcell_voltage_v (gauge, V)")
    print("• fuelcell_current_a (gauge, A)")
    print("• fuelcell_power_w (calculated, W)")

def main():
    """Main demonstration function"""
    print("🚀 RC Telemetry System Demonstration")
    print("This shows what the full Docker-based system does.")
    print()
    
    print_system_info()
    print()
    
    # Initialize simulator
    simulator = TelemetrySimulator()
    
    print_dashboard_header()
    
    sample_count = 0
    try:
        while True:
            # Generate and display sample
            sample = simulator.generate_sample()
            sample_count += 1
            
            print_sample_row(sample, sample_count)
            
            # Show sample data occasionally
            if sample_count % 20 == 0:
                print("\n📋 Sample Telemetry Data (JSON):")
                print(json.dumps(sample, indent=2))
                print()
                print_dashboard_header()
            
            # Wait for next sample
            time.sleep(simulator.interval)
            
    except KeyboardInterrupt:
        print("\n\n🛑 Demo stopped by user")
        print(f"Generated {sample_count} samples")
        print("\n🎯 To run the full system with Docker:")
        print("   make setup && make demo")
        print("\n🌐 Full system includes:")
        print("   • React Dashboard: http://localhost:3001")
        print("   • Grafana: http://localhost:3000")
        print("   • API Docs: http://localhost:8000/docs")
        print("   • InfluxDB: http://localhost:8086")

if __name__ == "__main__":
    main()
