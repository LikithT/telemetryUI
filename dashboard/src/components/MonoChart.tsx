import React, { useEffect, useRef, useMemo } from 'react';
import ReactECharts from 'echarts-for-react';
import { motion } from 'framer-motion';
import * as echarts from 'echarts';

interface MonoChartProps {
  data: Array<[string | Date, number]>;
  unit: string;
  title: string;
  realtime?: boolean;
  smoothing?: boolean;
  color?: string;
  yAxisMin?: number;
  yAxisMax?: number;
}

const MonoChart: React.FC<MonoChartProps> = ({
  data,
  unit,
  title,
  realtime = false,
  smoothing = false,
  color = 'var(--line1)',
  yAxisMin,
  yAxisMax
}) => {
  const chartRef = useRef<ReactECharts>(null);
  const prevDataLength = useRef<number>(0);

  // Process data for smoothing if enabled
  const processedData = useMemo(() => {
    if (!data || data.length === 0) return [];
    
    if (!smoothing) return data;
    
    // Simple EMA smoothing
    const alpha = 0.3;
    const smoothedData: Array<[string | Date, number]> = [];
    let ema = data[0][1];
    
    for (let i = 0; i < data.length; i++) {
      if (i === 0) {
        ema = data[i][1];
      } else {
        ema = alpha * data[i][1] + (1 - alpha) * ema;
      }
      smoothedData.push([data[i][0], ema]);
    }
    
    return smoothedData;
  }, [data, smoothing]);

  // Chart options with monochrome styling and animations
  const chartOptions = useMemo(() => {
    const hasNewData = data.length > prevDataLength.current;
    prevDataLength.current = data.length;

    return {
      backgroundColor: 'transparent',
      animation: true,
      animationDuration: hasNewData && realtime ? 200 : 1000,
      animationEasing: 'cubicOut',
      animationDelay: 0,
      
      grid: {
        left: '60',
        right: '20',
        top: '20',
        bottom: '60',
        containLabel: false,
      },
      
      xAxis: {
        type: 'time',
        boundaryGap: false,
        axisLine: {
          show: true,
          lineStyle: {
            color: 'var(--grid)',
            width: 1,
          },
        },
        axisTick: {
          show: false,
        },
        axisLabel: {
          color: 'var(--muted)',
          fontSize: 11,
          fontFamily: 'monospace',
          formatter: (value: number) => {
            const date = new Date(value);
            return date.toLocaleTimeString('en-US', { 
              hour12: false,
              minute: '2-digit',
              second: '2-digit'
            });
          },
        },
        splitLine: {
          show: true,
          lineStyle: {
            color: 'var(--grid)',
            width: 1,
            opacity: 0.3,
          },
        },
      },
      
      yAxis: {
        type: 'value',
        min: yAxisMin,
        max: yAxisMax,
        axisLine: {
          show: true,
          lineStyle: {
            color: 'var(--grid)',
            width: 1,
          },
        },
        axisTick: {
          show: false,
        },
        axisLabel: {
          color: 'var(--muted)',
          fontSize: 11,
          fontFamily: 'monospace',
          formatter: (value: number) => `${value.toFixed(1)}${unit}`,
        },
        splitLine: {
          show: true,
          lineStyle: {
            color: 'var(--grid)',
            width: 1,
            opacity: 0.2,
          },
        },
      },
      
      tooltip: {
        trigger: 'axis',
        backgroundColor: 'var(--panel)',
        borderColor: 'var(--grid)',
        borderWidth: 1,
        textStyle: {
          color: 'var(--ink)',
          fontFamily: 'monospace',
          fontSize: 12,
        },
        axisPointer: {
          type: 'cross',
          crossStyle: {
            color: 'var(--accent)',
            width: 1,
            opacity: 0.8,
          },
          lineStyle: {
            color: 'var(--accent)',
            width: 1,
            opacity: 0.6,
          },
        },
        formatter: (params: any) => {
          if (!params || params.length === 0) return '';
          
          const param = params[0];
          const time = new Date(param.axisValue).toLocaleTimeString();
          const value = param.value[1].toFixed(3);
          
          return `
            <div style="padding: 8px;">
              <div style="color: var(--muted); font-size: 11px;">${time}</div>
              <div style="color: var(--accent); font-weight: bold; margin-top: 4px;">
                ${value} ${unit}
              </div>
            </div>
          `;
        },
      },
      
      series: [
        {
          name: title,
          type: 'line',
          data: processedData,
          smooth: smoothing ? 0.3 : false,
          showSymbol: false,
          lineStyle: {
            color: color,
            width: 2,
          },
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              {
                offset: 0,
                color: color.replace('var(--', 'rgba(234, 234, 234,').replace(')', ', 0.1)'),
              },
              {
                offset: 1,
                color: color.replace('var(--', 'rgba(234, 234, 234,').replace(')', ', 0.01)'),
              },
            ]),
          },
          emphasis: {
            focus: 'series',
            lineStyle: {
              width: 3,
            },
          },
          animation: true,
          animationDuration: hasNewData && realtime ? 150 : 900,
          animationEasing: realtime ? 'linear' : 'cubicOut',
        },
      ],
      
      // Responsive breakpoints
      media: [
        {
          query: { maxWidth: 768 },
          option: {
            grid: {
              left: '50',
              right: '15',
              top: '15',
              bottom: '50',
            },
            xAxis: {
              axisLabel: {
                fontSize: 10,
              },
            },
            yAxis: {
              axisLabel: {
                fontSize: 10,
              },
            },
          },
        },
      ],
    };
  }, [processedData, unit, title, smoothing, color, yAxisMin, yAxisMax, realtime]);

  // Handle real-time streaming animation
  useEffect(() => {
    if (realtime && chartRef.current) {
      const chart = chartRef.current.getEchartsInstance();
      
      // Smooth scroll animation for real-time data
      if (data.length > 50) { // Keep last 50 points visible
        chart.dispatchAction({
          type: 'dataZoom',
          start: Math.max(0, ((data.length - 50) / data.length) * 100),
          end: 100,
        });
      }
    }
  }, [data.length, realtime]);

  return (
    <motion.div
      style={{ height: '300px', width: '100%' }}
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.6, ease: 'easeOut' }}
    >
      <ReactECharts
        ref={chartRef}
        option={chartOptions}
        style={{ height: '100%', width: '100%' }}
        opts={{ renderer: 'canvas' }}
        theme="dark"
        notMerge={false}
        lazyUpdate={true}
      />
    </motion.div>
  );
};

export default MonoChart;
