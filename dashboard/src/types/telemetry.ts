export interface MetricDataPoint {
  timestamp: string;
  value: number;
  device_id: string;
  run_id: string;
  pack_id?: string;
}

export interface TimeSeriesData {
  series_name: string;
  unit: string;
  data_points: MetricDataPoint[];
  statistics: {
    count: number;
    min: number;
    max: number;
    mean: number;
    std: number;
    median: number;
  };
}

export interface RunInfo {
  run_id: string;
  device_id: string;
  car_id: string;
  start_time: string;
  end_time?: string;
  duration_seconds?: number;
  total_samples: number;
  avg_battery_voltage?: number;
  avg_fuelcell_voltage?: number;
  avg_fuelcell_current?: number;
  avg_fuelcell_power?: number;
  max_fuelcell_power?: number;
  energy_consumed_wh?: number;
}

export interface Annotation {
  id: string;
  device_id: string;
  run_id: string;
  timestamp: string;
  event_type: string;
  description: string;
  severity: string;
  tags: Record<string, string>;
  created_at: string;
}

export interface MetricsQuery {
  device_id: string;
  series: string;
  run_id?: string;
  from_time?: Date;
  to_time?: Date;
  aggregation_window?: string;
}
