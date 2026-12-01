import React, { useState, useEffect, useCallback } from 'react';
import { AppLayout } from '../layouts/AppLayout';
import { ErrorBoundary } from '../components/ErrorBoundary';
import { OverviewPage } from '../pages/OverviewPage';
import { LiveMonitoringPage } from '../pages/LiveMonitoringPage';
import { DigitalTwinPage } from '../pages/DigitalTwinPage';
import { EngineHealthPage } from '../pages/EngineHealthPage';
import { FaultDiagnosisPage } from '../pages/FaultDiagnosisPage';
import { PredictiveAnalysisPage } from '../pages/PredictiveAnalysisPage';
import { MissionReliabilityPage } from '../pages/MissionReliabilityPage';
import { HistoricalDataPage } from '../pages/HistoricalDataPage';
import { ReportsPage } from '../pages/ReportsPage';
import { SettingsPage } from '../pages/SettingsPage';
import { VoiceAssistantWidget } from '../components/voice/VoiceAssistantWidget';
import { FlightProvider } from '../context/FlightContext';
import { apiService } from '../services/api';
import { SystemHealthResponse } from '../types/api';

export const App: React.FC = () => {
  const [activeNav, setActiveNav] = useState<string>('overview');
  const [health, setHealth] = useState<SystemHealthResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchSystemHealth = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await apiService.getHealth();
      setHealth(data);
    } catch (err: unknown) {
      setError((err as Error).message || 'Failed to establish connection to SPECTAR backend');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchSystemHealth();
    const interval = setInterval(fetchSystemHealth, 6000);
    return () => clearInterval(interval);
  }, [fetchSystemHealth]);

  const renderActivePage = () => {
    switch (activeNav) {
      case 'overview':
        return <OverviewPage onNavigateToTab={(tabId) => setActiveNav(tabId)} />;
      case 'live-telemetry':
        return <LiveMonitoringPage />;
      case 'digital-twin':
        return <DigitalTwinPage />;
      case 'engine-health':
        return <EngineHealthPage />;
      case 'fault-diagnosis':
        return <FaultDiagnosisPage />;
      case 'predictive-analysis':
        return <PredictiveAnalysisPage />;
      case 'mission-reliability':
        return <MissionReliabilityPage />;
      case 'historical-data':
        return <HistoricalDataPage />;
      case 'reports':
        return <ReportsPage />;
      case 'settings':
        return <SettingsPage />;
      default:
        return <OverviewPage onNavigateToTab={(tabId) => setActiveNav(tabId)} />;
    }
  };

  return (
    <ErrorBoundary>
      <FlightProvider>
        <AppLayout
          activeNav={activeNav}
          onSelectNav={setActiveNav}
          health={health}
          loading={loading}
          error={error}
          onRefresh={fetchSystemHealth}
        >
          <div className="w-full min-h-full transition-opacity duration-200">
            {renderActivePage()}
          </div>
          <VoiceAssistantWidget activeNav={activeNav} onNavigate={(pageId) => setActiveNav(pageId)} />
        </AppLayout>
      </FlightProvider>
    </ErrorBoundary>
  );
};
export default App;
