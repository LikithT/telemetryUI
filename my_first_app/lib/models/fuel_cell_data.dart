class FuelCellData {
  final String timestamp;
  final double time;
  final double fuelCellVoltage;
  final double fuelCellCurrent;
  final double batteryVoltage;
  final double batteryCurrent;
  final double purgeInterval;
  final int rowNumber;
  final int totalRows;
  final double progress;
  final double fuelCellPower;
  final double batteryPower;
  final double totalPower;
  final String batteryState;
  final String purgeStatus;

  FuelCellData({
    required this.timestamp,
    required this.time,
    required this.fuelCellVoltage,
    required this.fuelCellCurrent,
    required this.batteryVoltage,
    required this.batteryCurrent,
    required this.purgeInterval,
    required this.rowNumber,
    required this.totalRows,
    required this.progress,
    required this.fuelCellPower,
    required this.batteryPower,
    required this.totalPower,
    required this.batteryState,
    required this.purgeStatus,
  });

  factory FuelCellData.fromJson(Map<String, dynamic> json) {
    return FuelCellData(
      timestamp: json['timestamp'] ?? '',
      time: (json['time'] ?? 0).toDouble(),
      fuelCellVoltage: (json['fuel_cell_voltage'] ?? 0).toDouble(),
      fuelCellCurrent: (json['fuel_cell_current'] ?? 0).toDouble(),
      batteryVoltage: (json['battery_voltage'] ?? 0).toDouble(),
      batteryCurrent: (json['battery_current'] ?? 0).toDouble(),
      purgeInterval: (json['purge_interval'] ?? 0).toDouble(),
      rowNumber: json['row_number'] ?? 0,
      totalRows: json['total_rows'] ?? 0,
      progress: (json['progress'] ?? 0).toDouble(),
      fuelCellPower: (json['fuel_cell_power'] ?? 0).toDouble(),
      batteryPower: (json['battery_power'] ?? 0).toDouble(),
      totalPower: (json['total_power'] ?? 0).toDouble(),
      batteryState: json['battery_state'] ?? 'Unknown',
      purgeStatus: json['purge_status'] ?? 'Unknown',
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'timestamp': timestamp,
      'time': time,
      'fuel_cell_voltage': fuelCellVoltage,
      'fuel_cell_current': fuelCellCurrent,
      'battery_voltage': batteryVoltage,
      'battery_current': batteryCurrent,
      'purge_interval': purgeInterval,
      'row_number': rowNumber,
      'total_rows': totalRows,
      'progress': progress,
      'fuel_cell_power': fuelCellPower,
      'battery_power': batteryPower,
      'total_power': totalPower,
      'battery_state': batteryState,
      'purge_status': purgeStatus,
    };
  }

  @override
  String toString() {
    return 'FuelCellData(time: ${time}s, fcV: ${fuelCellVoltage}V, fcI: ${fuelCellCurrent}A, batV: ${batteryVoltage}V, batI: ${batteryCurrent}A)';
  }
}
