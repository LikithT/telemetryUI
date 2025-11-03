#!/usr/bin/env python3
"""
ESP32 Telemetry Monitor
A desktop GUI application that captures CSV serial data from ESP32 and displays real-time graphs
for Battery Voltage, Battery Current, Fuel Cell Voltage, Fuel Cell Current, Purge Interval, and Purge Duration.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import serial
import serial.tools.list_ports
import threading
import queue
import time
import csv
from datetime import datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.animation import FuncAnimation
import numpy as np
from collections import deque
import os

class ESP32TelemetryMonitor:
    def __init__(self, root):
        self.root = root
        self.root.title("ESP32 Telemetry Monitor")
        self.root.geometry("1200x800")
        
        # Serial connection variables
        self.serial_connection = None
        self.is_connected = False
        self.data_queue = queue.Queue()
        
        # Data storage (keep last 1000 points for smooth graphing)
        self.max_points = 1000
        self.timestamps = deque(maxlen=self.max_points)
        self.battery_voltage = deque(maxlen=self.max_points)
        self.battery_current = deque(maxlen=self.max_points)
        self.fuel_cell_voltage = deque(maxlen=self.max_points)
        self.fuel_cell_current = deque(maxlen=self.max_points)
        self.purge_interval = deque(maxlen=self.max_points)
        self.purge_duration = deque(maxlen=self.max_points)
        
        # Current values for display
        self.current_values = {
            'battery_voltage': 0.0,
            'battery_current': 0.0,
            'fuel_cell_voltage': 0.0,
            'fuel_cell_current': 0.0,
            'purge_interval': 0,
            'purge_duration': 0
        }
        
        # Setup GUI
        self.setup_gui()
        
        # Setup matplotlib
        self.setup_plots()
        
        # Start data processing
        self.root.after(100, self.process_data)
        
    def setup_gui(self):
        """Setup the GUI components"""
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        # Connection frame
        conn_frame = ttk.LabelFrame(main_frame, text="Serial Connection", padding="5")
        conn_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Port selection
        ttk.Label(conn_frame, text="Port:").grid(row=0, column=0, padx=(0, 5))
        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(conn_frame, textvariable=self.port_var, width=15)
        self.port_combo.grid(row=0, column=1, padx=(0, 10))
        
        # Refresh ports button
        ttk.Button(conn_frame, text="Refresh", command=self.refresh_ports).grid(row=0, column=2, padx=(0, 10))
        
        # Baud rate
        ttk.Label(conn_frame, text="Baud Rate:").grid(row=0, column=3, padx=(0, 5))
        self.baud_var = tk.StringVar(value="115200")
        baud_combo = ttk.Combobox(conn_frame, textvariable=self.baud_var, values=["9600", "19200", "38400", "57600", "115200"], width=10)
        baud_combo.grid(row=0, column=4, padx=(0, 10))
        
        # Connect button
        self.connect_btn = ttk.Button(conn_frame, text="Connect", command=self.toggle_connection)
        self.connect_btn.grid(row=0, column=5, padx=(0, 10))
        
        # Status label
        self.status_var = tk.StringVar(value="Disconnected")
        self.status_label = ttk.Label(conn_frame, textvariable=self.status_var, foreground="red")
        self.status_label.grid(row=0, column=6, padx=(0, 10))
        
        # Save data button
        ttk.Button(conn_frame, text="Save Data", command=self.save_data).grid(row=0, column=7)
        
        # Values display frame
        values_frame = ttk.LabelFrame(main_frame, text="Current Values", padding="5")
        values_frame.grid(row=0, column=2, sticky=(tk.W, tk.E, tk.N), padx=(10, 0), pady=(0, 10))
        
        # Create value displays
        self.value_labels = {}
        values = [
            ("Battery Voltage", "V"),
            ("Battery Current", "A"),
            ("Fuel Cell Voltage", "V"),
            ("Fuel Cell Current", "A"),
            ("Purge Interval", "s"),
            ("Purge Duration", "ms")
        ]
        
        for i, (name, unit) in enumerate(values):
            ttk.Label(values_frame, text=f"{name}:").grid(row=i, column=0, sticky=tk.W, pady=2)
            label = ttk.Label(values_frame, text=f"0.00 {unit}", font=("Arial", 12, "bold"))
            label.grid(row=i, column=1, sticky=tk.E, pady=2, padx=(10, 0))
            self.value_labels[name.lower().replace(" ", "_")] = label
        
        # Plots frame
        plots_frame = ttk.Frame(main_frame)
        plots_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S))
        plots_frame.columnconfigure(0, weight=1)
        plots_frame.rowconfigure(0, weight=1)
        
        self.plots_frame = plots_frame
        
        # Initialize ports
        self.refresh_ports()
        
    def setup_plots(self):
        """Setup matplotlib plots"""
        # Create figure with subplots
        self.fig, ((self.ax1, self.ax2), (self.ax3, self.ax4), (self.ax5, self.ax6)) = plt.subplots(3, 2, figsize=(12, 8))
        self.fig.suptitle("ESP32 Telemetry Data", fontsize=16)
        
        # Configure subplots
        plots_config = [
            (self.ax1, "Battery Voltage (V)", "blue"),
            (self.ax2, "Battery Current (A)", "green"),
            (self.ax3, "Fuel Cell Voltage (V)", "red"),
            (self.ax4, "Fuel Cell Current (A)", "orange"),
            (self.ax5, "Purge Interval (s)", "purple"),
            (self.ax6, "Purge Duration (ms)", "brown")
        ]
        
        self.lines = []
        for ax, title, color in plots_config:
            ax.set_title(title)
            ax.set_xlabel("Time")
            ax.set_ylabel("Value")
            ax.grid(True, alpha=0.3)
            line, = ax.plot([], [], color=color, linewidth=2)
            self.lines.append(line)
        
        plt.tight_layout()
        
        # Embed in tkinter
        self.canvas = FigureCanvasTkAgg(self.fig, self.plots_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # Start animation
        self.animation = FuncAnimation(self.fig, self.update_plots, interval=100, blit=False)
        
    def refresh_ports(self):
        """Refresh available serial ports"""
        ports = [port.device for port in serial.tools.list_ports.comports()]
        self.port_combo['values'] = ports
        if ports:
            self.port_combo.set(ports[0])
        
    def toggle_connection(self):
        """Toggle serial connection"""
        if not self.is_connected:
            self.connect_serial()
        else:
            self.disconnect_serial()
            
    def connect_serial(self):
        """Connect to serial port"""
        try:
            port = self.port_var.get()
            baud = int(self.baud_var.get())
            
            if not port:
                messagebox.showerror("Error", "Please select a serial port")
                return
                
            self.serial_connection = serial.Serial(port, baud, timeout=1)
            self.is_connected = True
            
            # Start reading thread
            self.read_thread = threading.Thread(target=self.read_serial_data, daemon=True)
            self.read_thread.start()
            
            # Update UI
            self.connect_btn.config(text="Disconnect")
            self.status_var.set("Connected")
            self.status_label.config(foreground="green")
            
        except Exception as e:
            messagebox.showerror("Connection Error", f"Failed to connect: {str(e)}")
            
    def disconnect_serial(self):
        """Disconnect from serial port"""
        self.is_connected = False
        if self.serial_connection:
            self.serial_connection.close()
            self.serial_connection = None
            
        # Update UI
        self.connect_btn.config(text="Connect")
        self.status_var.set("Disconnected")
        self.status_label.config(foreground="red")
        
    def read_serial_data(self):
        """Read data from serial port in separate thread"""
        while self.is_connected and self.serial_connection:
            try:
                line = self.serial_connection.readline().decode('utf-8').strip()
                if line:
                    self.data_queue.put(line)
            except Exception as e:
                print(f"Serial read error: {e}")
                break
                
    def parse_csv_data(self, line):
        """Parse CSV data from ESP32"""
        try:
            # Assume CSV format: battery_voltage,battery_current,fuel_cell_voltage,fuel_cell_current,purge_interval,purge_duration
            parts = line.split(',')
            if len(parts) >= 6:
                timestamp = time.time()
                
                # Parse values
                battery_voltage = float(parts[0])
                battery_current = float(parts[1])
                fuel_cell_voltage = float(parts[2])
                fuel_cell_current = float(parts[3])
                purge_interval = int(float(parts[4]))
                purge_duration = int(float(parts[5]))
                
                # Store data
                self.timestamps.append(timestamp)
                self.battery_voltage.append(battery_voltage)
                self.battery_current.append(battery_current)
                self.fuel_cell_voltage.append(fuel_cell_voltage)
                self.fuel_cell_current.append(fuel_cell_current)
                self.purge_interval.append(purge_interval)
                self.purge_duration.append(purge_duration)
                
                # Update current values
                self.current_values = {
                    'battery_voltage': battery_voltage,
                    'battery_current': battery_current,
                    'fuel_cell_voltage': fuel_cell_voltage,
                    'fuel_cell_current': fuel_cell_current,
                    'purge_interval': purge_interval,
                    'purge_duration': purge_duration
                }
                
                return True
        except Exception as e:
            print(f"Parse error: {e}")
            return False
            
    def process_data(self):
        """Process incoming data from queue"""
        while not self.data_queue.empty():
            try:
                line = self.data_queue.get_nowait()
                self.parse_csv_data(line)
            except queue.Empty:
                break
                
        # Update value displays
        self.update_value_displays()
        
        # Schedule next processing
        self.root.after(100, self.process_data)
        
    def update_value_displays(self):
        """Update current value displays"""
        updates = [
            ("battery_voltage", f"{self.current_values['battery_voltage']:.2f} V"),
            ("battery_current", f"{self.current_values['battery_current']:.2f} A"),
            ("fuel_cell_voltage", f"{self.current_values['fuel_cell_voltage']:.2f} V"),
            ("fuel_cell_current", f"{self.current_values['fuel_cell_current']:.2f} A"),
            ("purge_interval", f"{self.current_values['purge_interval']} s"),
            ("purge_duration", f"{self.current_values['purge_duration']} ms")
        ]
        
        for key, text in updates:
            if key in self.value_labels:
                self.value_labels[key].config(text=text)
                
    def update_plots(self, frame):
        """Update matplotlib plots"""
        if len(self.timestamps) < 2:
            return self.lines
            
        # Convert timestamps to relative time (seconds from start)
        if self.timestamps:
            start_time = self.timestamps[0]
            x_data = [(t - start_time) for t in self.timestamps]
            
            # Update each plot
            data_sets = [
                self.battery_voltage,
                self.battery_current,
                self.fuel_cell_voltage,
                self.fuel_cell_current,
                self.purge_interval,
                self.purge_duration
            ]
            
            for i, (line, y_data) in enumerate(zip(self.lines, data_sets)):
                if len(x_data) == len(y_data) and len(x_data) > 0:
                    line.set_data(x_data, y_data)
                    
                    # Update axis limits
                    ax = self.fig.axes[i]
                    if x_data:
                        ax.set_xlim(min(x_data), max(x_data))
                    if y_data:
                        y_min, y_max = min(y_data), max(y_data)
                        y_range = y_max - y_min
                        if y_range == 0:
                            y_range = 1
                        ax.set_ylim(y_min - y_range * 0.1, y_max + y_range * 0.1)
                        
        return self.lines
        
    def save_data(self):
        """Save collected data to CSV file"""
        if not self.timestamps:
            messagebox.showwarning("Warning", "No data to save")
            return
            
        filename = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            initialname=f"esp32_telemetry_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )
        
        if filename:
            try:
                with open(filename, 'w', newline='') as csvfile:
                    writer = csv.writer(csvfile)
                    
                    # Write header
                    writer.writerow([
                        "Timestamp",
                        "Battery Voltage (V)",
                        "Battery Current (A)",
                        "Fuel Cell Voltage (V)",
                        "Fuel Cell Current (A)",
                        "Purge Interval (s)",
                        "Purge Duration (ms)"
                    ])
                    
                    # Write data
                    for i in range(len(self.timestamps)):
                        writer.writerow([
                            datetime.fromtimestamp(self.timestamps[i]).strftime('%Y-%m-%d %H:%M:%S.%f')[:-3],
                            self.battery_voltage[i],
                            self.battery_current[i],
                            self.fuel_cell_voltage[i],
                            self.fuel_cell_current[i],
                            self.purge_interval[i],
                            self.purge_duration[i]
                        ])
                        
                messagebox.showinfo("Success", f"Data saved to {filename}")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save data: {str(e)}")

def main():
    """Main function"""
    root = tk.Tk()
    app = ESP32TelemetryMonitor(root)
    
    def on_closing():
        """Handle application closing"""
        if app.is_connected:
            app.disconnect_serial()
        root.quit()
        root.destroy()
        
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()
