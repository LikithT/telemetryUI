import 'package:flutter/material.dart';
import 'package:fl_chart/fl_chart.dart';
import 'dart:convert';
import 'dart:async';
import 'package:web_socket_channel/web_socket_channel.dart';
import 'package:web_socket_channel/io.dart';
import 'models/fuel_cell_data.dart';

void main() {
  runApp(const FuelCellTelemetryApp());
}

class FuelCellTelemetryApp extends StatelessWidget {
  const FuelCellTelemetryApp({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: '2S Fuel Cell Car Telemetry',
      theme: ThemeData.dark().copyWith(
        scaffoldBackgroundColor: const Color(0xFF0A0E1A),
        cardTheme: CardThemeData(
          color: const Color(0xFF1A1F2E),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
          ),
        ),
        appBarTheme: const AppBarTheme(
          backgroundColor: Color(0xFF1A1F2E),
          elevation: 0,
        ),
      ),
      home: const FuelCellDashboard(),
    );
  }
}

class FuelCellDashboard extends StatefulWidget {
  const FuelCellDashboard({Key? key}) : super(key: key);

  @override
  State<FuelCellDashboard> createState() => _FuelCellDashboardState();
}

class _FuelCellDashboardState extends State<FuelCellDashboard> {
  WebSocketChannel? _channel;
  FuelCellData? _currentData;
  bool _isConnected = false;
  Timer? _reconnectTimer;

  // Data history for graphs (keep last 50 points)
  final List<FlSpot> _fuelCellVoltageHistory = [];
  final List<FlSpot> _fuelCellCurrentHistory = [];
  final List<FlSpot> _batteryVoltageHistory = [];
  final List<FlSpot> _batteryCurrentHistory = [];
  final List<FlSpot> _purgeIntervalHistory = [];
  final int _maxDataPoints = 50;

  @override
  void initState() {
    super.initState();
    _connectToWebSocket();
  }

  void _connectToWebSocket() {
    try {
      _channel = IOWebSocketChannel.connect('ws://10.0.0.203:8765');
      setState(() {
        _isConnected = true;
      });

      _channel!.stream.listen(
        (data) {
          try {
            final jsonData = json.decode(data);
            final fuelCellData = FuelCellData.fromJson(jsonData);
            setState(() {
              _currentData = fuelCellData;
              _updateGraphData(fuelCellData);
            });
          } catch (e) {
            print('Error parsing data: $e');
          }
        },
        onError: (error) {
          print('WebSocket error: $error');
          setState(() {
            _isConnected = false;
          });
          _handleDisconnection();
        },
        onDone: () {
          print('WebSocket connection closed');
          setState(() {
            _isConnected = false;
          });
          _handleDisconnection();
        },
      );
    } catch (e) {
      print('Error connecting to WebSocket: $e');
      setState(() {
        _isConnected = false;
      });
      _handleDisconnection();
    }
  }

  void _updateGraphData(FuelCellData data) {
    // Add new data points
    _fuelCellVoltageHistory.add(FlSpot(data.time, data.fuelCellVoltage));
    _fuelCellCurrentHistory.add(FlSpot(data.time, data.fuelCellCurrent));
    _batteryVoltageHistory.add(FlSpot(data.time, data.batteryVoltage));
    _batteryCurrentHistory.add(FlSpot(data.time, data.batteryCurrent));
    _purgeIntervalHistory.add(FlSpot(data.time, data.purgeInterval));

    // Keep only the last N points
    if (_fuelCellVoltageHistory.length > _maxDataPoints) {
      _fuelCellVoltageHistory.removeAt(0);
      _fuelCellCurrentHistory.removeAt(0);
      _batteryVoltageHistory.removeAt(0);
      _batteryCurrentHistory.removeAt(0);
      _purgeIntervalHistory.removeAt(0);
    }
  }

  void _handleDisconnection() {
    _reconnectTimer?.cancel();
    _reconnectTimer = Timer.periodic(const Duration(seconds: 3), (timer) {
      if (!_isConnected) {
        print('Attempting to reconnect...');
        _connectToWebSocket();
      } else {
        timer.cancel();
      }
    });
  }

  @override
  void dispose() {
    _channel?.sink.close();
    _reconnectTimer?.cancel();
    super.dispose();
  }

  Widget _buildStatusCard() {
    return Container(
      margin: const EdgeInsets.all(16),
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: const Color(0xFF1A1F2E),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: _isConnected ? const Color(0xFF00D4AA) : const Color(0xFFFF6B6B),
          width: 1,
        ),
      ),
      child: Row(
        children: [
          Container(
            width: 12,
            height: 12,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              color: _isConnected ? const Color(0xFF00D4AA) : const Color(0xFFFF6B6B),
              boxShadow: [
                BoxShadow(
                  color: _isConnected ? const Color(0xFF00D4AA) : const Color(0xFFFF6B6B),
                  blurRadius: 6,
                  spreadRadius: 1,
                ),
              ],
            ),
          ),
          const SizedBox(width: 12),
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                _isConnected ? 'Connected to Fuel Cell System' : 'Connection Lost',
                style: TextStyle(
                  color: _isConnected ? const Color(0xFF00D4AA) : const Color(0xFFFF6B6B),
                  fontWeight: FontWeight.w600,
                  fontSize: 16,
                ),
              ),
              if (_currentData != null) ...[
                const SizedBox(height: 4),
                Text(
                  'Time: ${_currentData!.time.toStringAsFixed(1)}s • Progress: ${_currentData!.progress.toStringAsFixed(1)}%',
                  style: const TextStyle(
                    color: Color(0xFF8B9DC3),
                    fontSize: 14,
                  ),
                ),
              ],
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildDarkChart(String title, String subtitle, List<FlSpot> data, Color lineColor, double minY, double maxY, String unit) {
    return Container(
      margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      padding: const EdgeInsets.all(24),
      decoration: BoxDecoration(
        color: const Color(0xFF1A1F2E),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: const Color(0xFF2A3441),
          width: 1,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 18,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    subtitle,
                    style: const TextStyle(
                      color: Color(0xFF8B9DC3),
                      fontSize: 14,
                    ),
                  ),
                ],
              ),
              if (_currentData != null)
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                  decoration: BoxDecoration(
                    color: lineColor.withOpacity(0.1),
                    borderRadius: BorderRadius.circular(20),
                    border: Border.all(
                      color: lineColor.withOpacity(0.3),
                      width: 1,
                    ),
                  ),
                  child: Text(
                    '${_getCurrentValue(title).toStringAsFixed(3)} $unit',
                    style: TextStyle(
                      color: lineColor,
                      fontWeight: FontWeight.w600,
                      fontSize: 14,
                    ),
                  ),
                ),
            ],
          ),
          const SizedBox(height: 24),
          SizedBox(
            height: 280,
            child: data.isEmpty
                ? Center(
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Container(
                          width: 40,
                          height: 40,
                          decoration: BoxDecoration(
                            shape: BoxShape.circle,
                            border: Border.all(
                              color: const Color(0xFF8B9DC3),
                              width: 2,
                            ),
                          ),
                          child: const CircularProgressIndicator(
                            color: Color(0xFF8B9DC3),
                            strokeWidth: 2,
                          ),
                        ),
                        const SizedBox(height: 16),
                        const Text(
                          'Waiting for telemetry data...',
                          style: TextStyle(
                            color: Color(0xFF8B9DC3),
                            fontSize: 14,
                          ),
                        ),
                      ],
                    ),
                  )
                : LineChart(
                    LineChartData(
                      gridData: FlGridData(
                        show: true,
                        drawVerticalLine: true,
                        drawHorizontalLine: true,
                        verticalInterval: (data.isNotEmpty && data.length > 1) 
                            ? (data.last.x - data.first.x) / 5 
                            : 10,
                        horizontalInterval: (maxY - minY) / 5,
                        getDrawingVerticalLine: (value) {
                          return FlLine(
                            color: const Color(0xFF2A3441),
                            strokeWidth: 1,
                            dashArray: [5, 5],
                          );
                        },
                        getDrawingHorizontalLine: (value) {
                          return FlLine(
                            color: const Color(0xFF2A3441),
                            strokeWidth: 1,
                            dashArray: [5, 5],
                          );
                        },
                      ),
                      titlesData: FlTitlesData(
                        leftTitles: AxisTitles(
                          sideTitles: SideTitles(
                            showTitles: true,
                            reservedSize: 55,
                            interval: (maxY - minY) / 4,
                            getTitlesWidget: (value, meta) {
                              return Padding(
                                padding: const EdgeInsets.only(right: 8),
                                child: Text(
                                  '${value.toStringAsFixed(2)}$unit',
                                  style: const TextStyle(
                                    color: Color(0xFF8B9DC3),
                                    fontSize: 10,
                                  ),
                                ),
                              );
                            },
                          ),
                        ),
                        bottomTitles: AxisTitles(
                          sideTitles: SideTitles(
                            showTitles: true,
                            reservedSize: 35,
                            interval: data.isNotEmpty && data.length > 1 
                                ? (data.last.x - data.first.x) / 4
                                : 5,
                            getTitlesWidget: (value, meta) {
                              return Padding(
                                padding: const EdgeInsets.only(top: 8),
                                child: Text(
                                  '${value.toInt()}s',
                                  style: const TextStyle(
                                    color: Color(0xFF8B9DC3),
                                    fontSize: 11,
                                  ),
                                ),
                              );
                            },
                          ),
                        ),
                        rightTitles: AxisTitles(
                          sideTitles: SideTitles(showTitles: false),
                        ),
                        topTitles: AxisTitles(
                          sideTitles: SideTitles(showTitles: false),
                        ),
                      ),
                      borderData: FlBorderData(
                        show: true,
                        border: const Border(
                          left: BorderSide(color: Color(0xFF2A3441), width: 1),
                          bottom: BorderSide(color: Color(0xFF2A3441), width: 1),
                        ),
                      ),
                      minX: data.isNotEmpty ? data.first.x : 0,
                      maxX: data.isNotEmpty ? data.last.x : 100,
                      minY: minY,
                      maxY: maxY,
                      lineBarsData: [
                        LineChartBarData(
                          spots: data,
                          isCurved: true,
                          curveSmoothness: 0.4,
                          color: lineColor,
                          barWidth: 3,
                          dotData: FlDotData(
                            show: true,
                            getDotPainter: (spot, percent, barData, index) {
                              if (index == data.length - 1) {
                                return FlDotCirclePainter(
                                  radius: 6,
                                  color: lineColor,
                                  strokeWidth: 3,
                                  strokeColor: const Color(0xFF1A1F2E),
                                );
                              }
                              return FlDotCirclePainter(
                                radius: 0,
                                color: Colors.transparent,
                              );
                            },
                          ),
                          belowBarData: BarAreaData(
                            show: true,
                            gradient: LinearGradient(
                              begin: Alignment.topCenter,
                              end: Alignment.bottomCenter,
                              colors: [
                                lineColor.withOpacity(0.3),
                                lineColor.withOpacity(0.1),
                                lineColor.withOpacity(0.0),
                              ],
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
          ),
        ],
      ),
    );
  }

  double _getCurrentValue(String title) {
    if (_currentData == null) return 0.0;
    switch (title) {
      case 'Fuel Cell Voltage':
        return _currentData!.fuelCellVoltage;
      case 'Fuel Cell Current':
        return _currentData!.fuelCellCurrent;
      case 'Battery Voltage':
        return _currentData!.batteryVoltage;
      case 'Battery Current':
        return _currentData!.batteryCurrent;
      case 'Purge Interval':
        return _currentData!.purgeInterval;
      default:
        return 0.0;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0A0E1A),
      appBar: AppBar(
        backgroundColor: const Color(0xFF0A0E1A),
        elevation: 0,
        title: const Text(
          '2S Fuel Cell Car Telemetry',
          style: TextStyle(
            color: Colors.white,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      body: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Status Card
            _buildStatusCard(),
            const SizedBox(height: 8),

            // Charts
            _buildDarkChart(
              'Fuel Cell Voltage',
              'Real-time voltage monitoring',
              _fuelCellVoltageHistory,
              const Color(0xFF00D4AA),
              0.5,
              2.5,
              'V',
            ),
            _buildDarkChart(
              'Fuel Cell Current',
              'Current draw from fuel cell',
              _fuelCellCurrentHistory,
              const Color(0xFF4ECDC4),
              0,
              15,
              'A',
            ),
            _buildDarkChart(
              'Battery Voltage',
              '2S LiPo battery voltage',
              _batteryVoltageHistory,
              const Color(0xFF45B7D1),
              6,
              9,
              'V',
            ),
            _buildDarkChart(
              'Battery Current',
              'Battery charge/discharge current',
              _batteryCurrentHistory,
              const Color(0xFF96CEB4),
              -3,
              5,
              'A',
            ),
            _buildDarkChart(
              'Purge Interval',
              'Time since last purge cycle',
              _purgeIntervalHistory,
              const Color(0xFFFECEA8),
              0,
              60,
              's',
            ),
            const SizedBox(height: 32),
          ],
        ),
      ),
    );
  }
}
