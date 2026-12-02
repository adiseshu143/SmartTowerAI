import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AppProvider } from './context/AppContext';
import { AppLayout } from './components/Layout';
import { SkeletonGrid } from './components/StateViews';

const LandingPage = lazy(() => import('./pages/LandingPage').then((m) => ({ default: m.LandingPage })));
const OverviewDashboardPage = lazy(() =>
  import('./pages/OverviewDashboardPage').then((m) => ({ default: m.OverviewDashboardPage })),
);
const ElectricityAnalyticsPage = lazy(() =>
  import('./pages/ElectricityAnalyticsPage').then((m) => ({ default: m.ElectricityAnalyticsPage })),
);
const WaterAnalyticsPage = lazy(() =>
  import('./pages/WaterAnalyticsPage').then((m) => ({ default: m.WaterAnalyticsPage })),
);
const EquipmentMonitoringPage = lazy(() =>
  import('./pages/EquipmentMonitoringPage').then((m) => ({ default: m.EquipmentMonitoringPage })),
);
const AnomalyDetectionPage = lazy(() =>
  import('./pages/AnomalyDetectionPage').then((m) => ({ default: m.AnomalyDetectionPage })),
);
const EfficiencyAssessmentPage = lazy(() =>
  import('./pages/EfficiencyAssessmentPage').then((m) => ({ default: m.EfficiencyAssessmentPage })),
);
const OptimisationCentrePage = lazy(() =>
  import('./pages/OptimisationCentrePage').then((m) => ({ default: m.OptimisationCentrePage })),
);
const DataManagementPage = lazy(() =>
  import('./pages/DataManagementPage').then((m) => ({ default: m.DataManagementPage })),
);
const MLInsightsPage = lazy(() => import('./pages/MLInsightsPage').then((m) => ({ default: m.MLInsightsPage })));
const ReportsPage = lazy(() => import('./pages/ReportsPage').then((m) => ({ default: m.ReportsPage })));
const BuildingSetupPage = lazy(() =>
  import('./pages/BuildingSetupPage').then((m) => ({ default: m.BuildingSetupPage })),
);
const SettingsPage = lazy(() => import('./pages/SettingsPage').then((m) => ({ default: m.SettingsPage })));

export function App() {
  return (
    <BrowserRouter>
      <AppProvider>
        <AppLayout>
          <Suspense fallback={<SkeletonGrid count={4} />}>
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route path="/dashboard" element={<OverviewDashboardPage />} />
              <Route path="/electricity" element={<ElectricityAnalyticsPage />} />
              <Route path="/water" element={<WaterAnalyticsPage />} />
              <Route path="/equipment" element={<EquipmentMonitoringPage />} />
              <Route path="/anomalies" element={<AnomalyDetectionPage />} />
              <Route path="/efficiency" element={<EfficiencyAssessmentPage />} />
              <Route path="/optimisation" element={<OptimisationCentrePage />} />
              <Route path="/data-management" element={<DataManagementPage />} />
              <Route path="/ml-insights" element={<MLInsightsPage />} />
              <Route path="/reports" element={<ReportsPage />} />
              <Route path="/building-setup" element={<BuildingSetupPage />} />
              <Route path="/settings" element={<SettingsPage />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Suspense>
        </AppLayout>
      </AppProvider>
    </BrowserRouter>
  );
}

export default App;
