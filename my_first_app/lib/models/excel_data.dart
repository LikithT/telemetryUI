class ExcelData {
  final String timestamp;
  final ExcelNumbers excelData;
  final DerivedMetrics derivedMetrics;
  final TrendAnalysis trendAnalysis;
  final RealTimeStats realTimeStats;

  ExcelData({
    required this.timestamp,
    required this.excelData,
    required this.derivedMetrics,
    required this.trendAnalysis,
    required this.realTimeStats,
  });

  factory ExcelData.fromJson(Map<String, dynamic> json) {
    return ExcelData(
      timestamp: json['timestamp'],
      excelData: ExcelNumbers.fromJson(json['excel_data']),
      derivedMetrics: DerivedMetrics.fromJson(json['derived_metrics']),
      trendAnalysis: TrendAnalysis.fromJson(json['trend_analysis']),
      realTimeStats: RealTimeStats.fromJson(json['real_time_stats']),
    );
  }
}

class ExcelNumbers {
  final int rowNumber;
  final double column1;
  final double column2;
  final double column1Variation;
  final double column2Variation;

  ExcelNumbers({
    required this.rowNumber,
    required this.column1,
    required this.column2,
    required this.column1Variation,
    required this.column2Variation,
  });

  factory ExcelNumbers.fromJson(Map<String, dynamic> json) {
    return ExcelNumbers(
      rowNumber: json['row_number'],
      column1: json['column1'].toDouble(),
      column2: json['column2'].toDouble(),
      column1Variation: json['column1_variation'].toDouble(),
      column2Variation: json['column2_variation'].toDouble(),
    );
  }
}

class DerivedMetrics {
  final double sum;
  final double difference;
  final double ratio;
  final double percentage;

  DerivedMetrics({
    required this.sum,
    required this.difference,
    required this.ratio,
    required this.percentage,
  });

  factory DerivedMetrics.fromJson(Map<String, dynamic> json) {
    return DerivedMetrics(
      sum: json['sum'].toDouble(),
      difference: json['difference'].toDouble(),
      ratio: json['ratio'].toDouble(),
      percentage: json['percentage'].toDouble(),
    );
  }
}

class TrendAnalysis {
  final double movingAverage;
  final double volatility;
  final double growthRate;

  TrendAnalysis({
    required this.movingAverage,
    required this.volatility,
    required this.growthRate,
  });

  factory TrendAnalysis.fromJson(Map<String, dynamic> json) {
    return TrendAnalysis(
      movingAverage: json['moving_average'].toDouble(),
      volatility: json['volatility'].toDouble(),
      growthRate: json['growth_rate'].toDouble(),
    );
  }
}

class RealTimeStats {
  final String currentTime;
  final int dataPoint;
  final int totalPoints;
  final double completionPercentage;

  RealTimeStats({
    required this.currentTime,
    required this.dataPoint,
    required this.totalPoints,
    required this.completionPercentage,
  });

  factory RealTimeStats.fromJson(Map<String, dynamic> json) {
    return RealTimeStats(
      currentTime: json['current_time'],
      dataPoint: json['data_point'],
      totalPoints: json['total_points'],
      completionPercentage: json['completion_percentage'].toDouble(),
    );
  }
}
