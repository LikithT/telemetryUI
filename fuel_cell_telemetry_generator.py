import pandas as pd
import numpy as np
import random

# Generate realistic 2S fuel cell car telemetry data
def generate_fuel_cell_telemetry(num_rows=1000):
    np.random.seed(42)  # For reproducible results
    
    data = []
    
    # Starting values for realistic 2S system
    fc_voltage = 1.8  # 2S fuel cell system (0.9V per cell)
    fc_current = 0.5  # Starting current
    battery_voltage = 7.4  # 2S LiPo battery
    battery_current = 0.0  # Starting battery current
    purge_interval = 60  # Purge every 60 seconds (constant)
    
    time = 0
    last_purge_time = 0
    
    for i in range(num_rows):
        # Simulate time progression (every 0.1 seconds)
        time = i * 0.1
        
        # Fuel Cell Voltage (0.7V to 2.1V for 2S system)
        # Voltage drops slightly under load, fluctuates with purging
        fc_voltage += np.random.normal(0, 0.01)  # Small random fluctuation
        if time - last_purge_time > purge_interval:
            fc_voltage += 0.05  # Voltage boost after purge
            last_purge_time = time
        fc_voltage = np.clip(fc_voltage, 0.7, 2.1)
        
        # Fuel Cell Current (0A to 15A typical for small RC car)
        # Current varies with demand, higher during acceleration
        if i % 100 < 20:  # Acceleration phases
            target_current = 8 + np.random.normal(0, 1)
        elif i % 100 < 80:  # Steady state
            target_current = 3 + np.random.normal(0, 0.5)
        else:  # Deceleration/idle
            target_current = 0.5 + np.random.normal(0, 0.2)
        
        fc_current = 0.9 * fc_current + 0.1 * target_current
        fc_current = np.clip(fc_current, 0, 15)
        
        # Battery Voltage (6.0V to 8.4V for 2S LiPo)
        # Voltage drops under load, recovers when idle
        if fc_current < 2:  # Low load, battery recovers
            battery_voltage += 0.001
        else:  # Under load
            battery_voltage -= 0.002
        battery_voltage += np.random.normal(0, 0.01)
        battery_voltage = np.clip(battery_voltage, 6.0, 8.4)
        
        # Battery Current (-5A to +10A, negative = charging, positive = discharging)
        # When fuel cell current is high, battery assists (positive)
        # When fuel cell current is low, battery may charge (negative)
        if fc_current > 5:
            battery_current = (fc_current - 5) * 0.8 + np.random.normal(0, 0.3)
        elif fc_current < 2:
            battery_current = -1 + np.random.normal(0, 0.2)  # Charging
        else:
            battery_current = np.random.normal(0, 0.5)
        battery_current = np.clip(battery_current, -5, 10)
        
        # Purge Interval (time since last purge)
        purge_time_since = time - last_purge_time
        if purge_time_since >= purge_interval:
            purge_time_since = 0
            # Keep purge interval constant at 60 seconds
        
        data.append({
            'Time': time,
            'Fuel_Cell_Voltage': round(fc_voltage, 3),
            'Fuel_Cell_Current': round(fc_current, 2),
            'Battery_Voltage': round(battery_voltage, 3),
            'Battery_Current': round(battery_current, 2),
            'Purge_Interval': round(purge_time_since, 1)
        })
    
    return pd.DataFrame(data)

# Generate the data
df = generate_fuel_cell_telemetry(1000)

# Save to Excel
df.to_excel('fuel_cell_telemetry_data.xlsx', index=False)
print("Generated fuel_cell_telemetry_data.xlsx with realistic 2S fuel cell car data")
print(f"Data shape: {df.shape}")
print("\nFirst few rows:")
print(df.head())
print("\nData statistics:")
print(df.describe())
