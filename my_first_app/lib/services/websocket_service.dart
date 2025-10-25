import 'dart:async';
import 'dart:convert';
import 'package:web_socket_channel/web_socket_channel.dart';
import 'package:web_socket_channel/status.dart' as status;
import '../models/excel_data.dart';

class WebSocketService {
  WebSocketChannel? _channel;
  final StreamController<ExcelData> _dataController = StreamController.broadcast();
  bool _isConnected = false;
  Timer? _reconnectTimer;
  
  Stream<ExcelData> get dataStream => _dataController.stream;
  bool get isConnected => _isConnected;

  Future<void> connect() async {
    try {
      _channel = WebSocketChannel.connect(
        Uri.parse('ws://localhost:8765'),
      );
      
      _isConnected = true;
      
      _channel!.stream.listen(
        (data) {
          try {
            final jsonData = json.decode(data);
            final excelData = ExcelData.fromJson(jsonData);
            _dataController.add(excelData);
          } catch (e) {
            print('Error parsing data: $e');
          }
        },
        onError: (error) {
          print('WebSocket error: $error');
          _handleDisconnection();
        },
        onDone: () {
          print('WebSocket connection closed');
          _handleDisconnection();
        },
      );
      
      print('Connected to WebSocket server');
    } catch (e) {
      print('Failed to connect to WebSocket: $e');
      _handleDisconnection();
    }
  }

  void _handleDisconnection() {
    _isConnected = false;
    _channel = null;
    
    // Attempt to reconnect after 3 seconds
    _reconnectTimer?.cancel();
    _reconnectTimer = Timer(const Duration(seconds: 3), () {
      print('Attempting to reconnect...');
      connect();
    });
  }

  void disconnect() {
    _reconnectTimer?.cancel();
    _channel?.sink.close(status.goingAway);
    _isConnected = false;
    _channel = null;
  }

  void dispose() {
    disconnect();
    _dataController.close();
  }
}
