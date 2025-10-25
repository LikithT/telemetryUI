class LiveData {
  final String timestamp;
  final SalesFigures salesFigures;
  final FinancialMetrics financialMetrics;
  final OperationalData operationalData;
  final SensorReadings sensorReadings;

  LiveData({
    required this.timestamp,
    required this.salesFigures,
    required this.financialMetrics,
    required this.operationalData,
    required this.sensorReadings,
  });

  factory LiveData.fromJson(Map<String, dynamic> json) {
    return LiveData(
      timestamp: json['timestamp'],
      salesFigures: SalesFigures.fromJson(json['sales_figures']),
      financialMetrics: FinancialMetrics.fromJson(json['financial_metrics']),
      operationalData: OperationalData.fromJson(json['operational_data']),
      sensorReadings: SensorReadings.fromJson(json['sensor_readings']),
    );
  }
}

class SalesFigures {
  final double revenue;
  final int unitsSold;
  final double conversionRate;

  SalesFigures({
    required this.revenue,
    required this.unitsSold,
    required this.conversionRate,
  });

  factory SalesFigures.fromJson(Map<String, dynamic> json) {
    return SalesFigures(
      revenue: json['revenue'].toDouble(),
      unitsSold: json['units_sold'],
      conversionRate: json['conversion_rate'].toDouble(),
    );
  }
}

class FinancialMetrics {
  final double stockPrice;
  final double marketCap;
  final double peRatio;

  FinancialMetrics({
    required this.stockPrice,
    required this.marketCap,
    required this.peRatio,
  });

  factory FinancialMetrics.fromJson(Map<String, dynamic> json) {
    return FinancialMetrics(
      stockPrice: json['stock_price'].toDouble(),
      marketCap: json['market_cap'].toDouble(),
      peRatio: json['pe_ratio'].toDouble(),
    );
  }
}

class OperationalData {
  final double cpuUsage;
  final double memoryUsage;
  final double networkThroughput;

  OperationalData({
    required this.cpuUsage,
    required this.memoryUsage,
    required this.networkThroughput,
  });

  factory OperationalData.fromJson(Map<String, dynamic> json) {
    return OperationalData(
      cpuUsage: json['cpu_usage'].toDouble(),
      memoryUsage: json['memory_usage'].toDouble(),
      networkThroughput: json['network_throughput'].toDouble(),
    );
  }
}

class SensorReadings {
  final double temperature;
  final double humidity;
  final double pressure;

  SensorReadings({
    required this.temperature,
    required this.humidity,
    required this.pressure,
  });

  factory SensorReadings.fromJson(Map<String, dynamic> json) {
    return SensorReadings(
      temperature: json['temperature'].toDouble(),
      humidity: json['humidity'].toDouble(),
      pressure: json['pressure'].toDouble(),
    );
  }
}
