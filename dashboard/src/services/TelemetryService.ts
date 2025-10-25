import axios, { AxiosInstance } from 'axios';
import { TimeSeriesData, RunInfo, Annotation, MetricsQuery } from '../types/telemetry';

export class TelemetryService {
  private api: AxiosInstance;

  constructor(baseURL: string = 'http://localhost:8000') {
    this.api = axios.create({
      baseURL,
      timeout: 10000,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Add request interceptor for error handling
    this.api.interceptors.response.use(
      (response) => response,
      (error) => {
        console.error('API Error:', error.response?.data || error.message);
        return Promise.reject(error);
      }
    );
  }

  async getMetrics(query: MetricsQuery): Promise<TimeSeriesData[]> {
    try {
      const params: any = {
        device_id: query.device_id,
        series: query.series,
      };

      if (query.run_id) {
        params.run_id = query.run_id;
      }

      if (query.from_time) {
        params.from_time = query.from_time.toISOString();
      }

      if (query.to_time) {
        params.to_time = query.to_time.toISOString();
      }

      if (query.aggregation_window) {
        params.aggregation_window = query.aggregation_window;
      }

      const response = await this.api.get('/api/metrics', { params });
      return response.data;
    } catch (error) {
      console.error('Failed to fetch metrics:', error);
      // Return empty data on error for graceful degradation
      return [];
    }
  }

  async getRuns(deviceId?: string, fromTime?: Date, toTime?: Date, limit: number = 100): Promise<RunInfo[]> {
    try {
      const params: any = { limit };

      if (deviceId) {
        params.device_id = deviceId;
      }

      if (fromTime) {
        params.from_time = fromTime.toISOString();
      }

      if (toTime) {
        params.to_time = toTime.toISOString();
      }

      const response = await this.api.get('/api/runs', { params });
      return response.data;
    } catch (error) {
      console.error('Failed to fetch runs:', error);
      return [];
    }
  }

  async getAnnotations(
    deviceId: string, 
    runId?: string, 
    fromTime?: Date, 
    toTime?: Date, 
    eventType?: string
  ): Promise<Annotation[]> {
    try {
      const params: any = { device_id: deviceId };

      if (runId) {
        params.run_id = runId;
      }

      if (fromTime) {
        params.from_time = fromTime.toISOString();
      }

      if (toTime) {
        params.to_time = toTime.toISOString();
      }

      if (eventType) {
        params.event_type = eventType;
      }

      const response = await this.api.get('/api/annotations', { params });
      return response.data;
    } catch (error) {
      console.error('Failed to fetch annotations:', error);
      return [];
    }
  }

  async createAnnotation(annotation: {
    device_id: string;
    run_id: string;
    timestamp: Date;
    event_type: string;
    description: string;
    severity?: string;
    tags?: Record<string, string>;
  }, token: string): Promise<Annotation | null> {
    try {
      const response = await this.api.post('/api/annotations', 
        {
          ...annotation,
          timestamp: annotation.timestamp.toISOString(),
        },
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );
      return response.data;
    } catch (error) {
      console.error('Failed to create annotation:', error);
      return null;
    }
  }

  async exportCsv(
    deviceId: string,
    series: string,
    runId?: string,
    fromTime?: Date,
    toTime?: Date
  ): Promise<Blob | null> {
    try {
      const params: any = {
        device_id: deviceId,
        series,
      };

      if (runId) {
        params.run_id = runId;
      }

      if (fromTime) {
        params.from_time = fromTime.toISOString();
      }

      if (toTime) {
        params.to_time = toTime.toISOString();
      }

      const response = await this.api.get('/api/export/csv', {
        params,
        responseType: 'blob',
      });

      return response.data;
    } catch (error) {
      console.error('Failed to export CSV:', error);
      return null;
    }
  }

  async healthCheck(): Promise<boolean> {
    try {
      const response = await this.api.get('/health');
      return response.data.status === 'healthy';
    } catch (error) {
      console.error('Health check failed:', error);
      return false;
    }
  }
}
