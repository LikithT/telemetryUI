import React, { useState, useEffect } from 'react';
import styled, { createGlobalStyle } from 'styled-components';
import { motion, AnimatePresence } from 'framer-motion';
import MonoChart from './components/MonoChart';
import { TelemetryService } from './services/TelemetryService';
import { MetricDataPoint, TimeSeriesData } from './types/telemetry';

// Global styles with monochrome theme
const GlobalStyle = createGlobalStyle`
  :root {
    --bg: #0a0a0a;
    --panel: #111;
    --ink: #fff;
    --muted: #bbb;
    --grid: #2a2a2a;
    --line1: #eaeaea;
    --line2: #cfcfcf;
    --line3: #a8a8a8;
    --accent: #fff;
  }

  * {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
  }

  body {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Oxygen',
      'Ubuntu', 'Cantarell', 'Fira Sans', 'Droid Sans', 'Helvetica Neue',
      sans-serif, monospace;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
    background: var(--bg);
    color: var(--ink);
    overflow-x: hidden;
  }

  code {
    font-family: source-code-pro, Menlo, Monaco, Consolas, 'Courier New',
      monospace;
  }

  /* Custom scrollbar */
  ::-webkit-scrollbar {
    width: 8px;
  }

  ::-webkit-scrollbar-track {
    background: var(--panel);
  }

  ::-webkit-scrollbar-thumb {
    background: var(--muted);
    border-radius: 4px;
  }

  ::-webkit-scrollbar-thumb:hover {
    background: var(--ink);
  }
`;

const AppContainer = styled.div`
  min-height: 100vh;
  background: var(--bg);
  padding: 20px;
`;

const Header = styled(motion.header)`
  text-align: center;
  margin-bottom: 40px;
`;

const Title = styled(motion.h1)`
  font-size: 2.5rem;
  font-weight: 300;
  color: var(--ink);
  margin-bottom: 10px;
  letter-spacing: 2px;
`;

const Subtitle = styled(motion.p)`
  color: var(--muted);
  font-size: 1rem;
  font-weight: 300;
`;

const DashboardGrid = styled(motion.div)`
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(600px, 1fr));
  gap: 30px;
  max-width: 1400px;
  margin: 0 auto;

  @media (max-width: 768px) {
    grid-template-columns: 1fr;
    gap: 20px;
  }
`;

const ChartPanel = styled(motion.div)`
  background: var(--panel);
  border: 1px solid var(--grid);
  border-radius: 12px;
  padding: 24px;
  min-height: 400px;
  position: relative;
  overflow: hidden;

  &::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 1px;
    background: linear-gradient(90deg, transparent, var(--accent), transparent);
    opacity: 0.3;
  }
`;

const ChartTitle = styled.h3`
  font-size: 1.2rem;
  font-weight: 400;
  color: var(--ink);
  margin-bottom: 20px;
  text-align: center;
  letter-spacing: 1px;
`;

const StatusBar = styled(motion.div)`
  position: fixed;
  bottom: 20px;
  right: 20px;
  background: var(--panel);
  border: 1px solid var(--grid);
  border-radius: 8px;
  padding: 12px 20px;
  font-family: monospace;
  font-size: 0.9rem;
  color: var(--muted);
`;

const LoadingOverlay = styled(motion.div)`
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100vh;
  background: var(--bg);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
`;

const LoadingSpinner = styled(motion.div)`
  width: 60px;
  height: 60px;
  border: 2px solid var(--grid);
  border-top: 2px solid var(--ink);
  border-radius: 50%;
`;

const Controls = styled(motion.div)`
  display: flex;
  justify-content: center;
  gap: 20px;
  margin-bottom: 30px;
  flex-wrap: wrap;
`;

const Button = styled(motion.button)<{ active?: boolean }>`
  background: ${props => props.active ? 'var(--ink)' : 'transparent'};
  color: ${props => props.active ? 'var(--bg)' : 'var(--ink)'};
  border: 1px solid var(--ink);
  padding: 10px 20px;
  border-radius: 6px;
  font-family: inherit;
  font-size: 0.9rem;
  cursor: pointer;
  transition: all 0.2s ease;

  &:hover {
    background: var(--ink);
    color: var(--bg);
  }
`;

// Animation variants
const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.1,
      duration: 0.6
    }
  }
};

const itemVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: {
    opacity: 1,
    y: 0,
    transition: {
      duration: 0.6,
      ease: "easeOut"
    }
  }
};

const chartVariants = {
  hidden: { opacity: 0, y: 30 },
  visible: {
    opacity: 1,
    y: 0,
    transition: {
      duration: 0.8,
      ease: "easeOut"
    }
  }
};

function App() {
  const [isLoading, setIsLoading] = useState(true);
  const [telemetryData, setTelemetryData] = useState<TimeSeriesData[]>([]);
  const [realtime, setRealtime] = useState(true);
  const [smoothing, setSmoothing] = useState(false);
  const [deviceId] = useState('rc-001');
  const [lastUpdate, setLastUpdate] = useState<Date>(new Date());

  const telemetryService = new TelemetryService();

  useEffect(() => {
    // Initial load
    loadData();
    
    // Set up real-time updates
    const interval = setInterval(() => {
      if (realtime) {
        loadData();
      }
    }, 2000);

    return () => clearInterval(interval);
  }, [realtime, deviceId]);

  const loadData = async () => {
    try {
      const now = new Date();
      const fiveMinutesAgo = new Date(now.getTime() - 5 * 60 * 1000);
      
      const data = await telemetryService.getMetrics({
        device_id: deviceId,
        series: 'battery_voltage_v,fuelcell_voltage_v,fuelcell_current_a,fuelcell_power_w',
        from_time: fiveMinutesAgo,
        to_time: now,
        aggregation_window: '1s'
      });
      
      setTelemetryData(data);
      setLastUpdate(new Date());
      
      if (isLoading) {
        setTimeout(() => setIsLoading(false), 1200);
      }
    } catch (error) {
      console.error('Failed to load telemetry data:', error);
      if (isLoading) {
        setIsLoading(false);
      }
    }
  };

  const getChartData = (seriesName: string) => {
    const series = telemetryData.find(s => s.series_name === seriesName);
    if (!series) return [];
    
    return series.data_points.map(point => [
      point.timestamp,
      point.value
    ]);
  };

  const getUnit = (seriesName: string) => {
    const series = telemetryData.find(s => s.series_name === seriesName);
    return series?.unit || '';
  };

  const formatLastUpdate = () => {
    return lastUpdate.toLocaleTimeString();
  };

  return (
    <>
      <GlobalStyle />
      <AnimatePresence>
        {isLoading && (
          <LoadingOverlay
            initial={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.5 }}
          >
            <LoadingSpinner
              animate={{ rotate: 360 }}
              transition={{
                duration: 1,
                repeat: Infinity,
                ease: "linear"
              }}
            />
          </LoadingOverlay>
        )}
      </AnimatePresence>

      <AppContainer>
        <motion.div
          variants={containerVariants}
          initial="hidden"
          animate="visible"
        >
          <Header variants={itemVariants}>
            <Title variants={itemVariants}>
              RC TELEMETRY
            </Title>
            <Subtitle variants={itemVariants}>
              Real-time fuel cell and battery monitoring
            </Subtitle>
          </Header>

          <Controls variants={itemVariants}>
            <Button
              active={realtime}
              onClick={() => setRealtime(!realtime)}
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
            >
              {realtime ? 'LIVE' : 'PAUSED'}
            </Button>
            <Button
              active={smoothing}
              onClick={() => setSmoothing(!smoothing)}
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
            >
              {smoothing ? 'SMOOTH ON' : 'SMOOTH OFF'}
            </Button>
          </Controls>

          <DashboardGrid>
            <ChartPanel variants={chartVariants}>
              <ChartTitle>Battery Voltage</ChartTitle>
              <MonoChart
                data={getChartData('battery_voltage_v')}
                unit={getUnit('battery_voltage_v')}
                title="Battery Voltage"
                realtime={realtime}
                smoothing={smoothing}
                color="var(--line1)"
                yAxisMin={8}
                yAxisMax={13}
              />
            </ChartPanel>

            <ChartPanel variants={chartVariants}>
              <ChartTitle>Fuel Cell Voltage</ChartTitle>
              <MonoChart
                data={getChartData('fuelcell_voltage_v')}
                unit={getUnit('fuelcell_voltage_v')}
                title="Fuel Cell Voltage"
                realtime={realtime}
                smoothing={smoothing}
                color="var(--line2)"
                yAxisMin={8}
                yAxisMax={13}
              />
            </ChartPanel>

            <ChartPanel variants={chartVariants}>
              <ChartTitle>Fuel Cell Current</ChartTitle>
              <MonoChart
                data={getChartData('fuelcell_current_a')}
                unit={getUnit('fuelcell_current_a')}
                title="Fuel Cell Current"
                realtime={realtime}
                smoothing={smoothing}
                color="var(--line3)"
                yAxisMin={0}
                yAxisMax={60}
              />
            </ChartPanel>

            <ChartPanel variants={chartVariants}>
              <ChartTitle>Fuel Cell Power</ChartTitle>
              <MonoChart
                data={getChartData('fuelcell_power_w')}
                unit={getUnit('fuelcell_power_w')}
                title="Fuel Cell Power"
                realtime={realtime}
                smoothing={smoothing}
                color="var(--accent)"
                yAxisMin={0}
                yAxisMax={600}
              />
            </ChartPanel>
          </DashboardGrid>
        </motion.div>

        <StatusBar
          initial={{ opacity: 0, x: 100 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 1, duration: 0.5 }}
        >
          Last Update: {formatLastUpdate()}
        </StatusBar>
      </AppContainer>
    </>
  );
}

export default App;
