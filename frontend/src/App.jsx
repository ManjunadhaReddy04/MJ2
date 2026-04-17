import { useState } from 'react';
import { BrowserRouter as Router, Routes, Route, useLocation } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import Navbar from './components/Navbar';
import DashboardPage from './pages/DashboardPage';
import LiveMonitorPage from './pages/LiveMonitorPage';
import IncidentsPage from './pages/IncidentsPage';
import ReportsPage from './pages/ReportsPage';
import { useWebSocket } from './hooks/useWebSocket';
import './index.css';

const PAGE_TITLES = {
  '/': 'Dashboard',
  '/monitor': 'Live Monitor',
  '/incidents': 'Incidents',
  '/reports': 'Reports',
};

function AppLayout() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const { events, isConnected } = useWebSocket();
  const location = useLocation();

  const title = PAGE_TITLES[location.pathname] || 'Traffic AI';
  const alertCount = events.filter(
    (e) => e.type === 'alert_dispatched'
  ).length;

  return (
    <div className="app-layout">
      <Sidebar
        collapsed={sidebarCollapsed}
        onToggle={() => setSidebarCollapsed(!sidebarCollapsed)}
      />

      <div className={`app-main ${sidebarCollapsed ? 'sidebar-collapsed' : ''}`}>
        <Navbar
          title={title}
          collapsed={sidebarCollapsed}
          isConnected={isConnected}
          alertCount={alertCount}
        />

        <main className="app-content">
          <Routes>
            <Route path="/" element={<DashboardPage events={events} />} />
            <Route path="/monitor" element={<LiveMonitorPage events={events} />} />
            <Route path="/incidents" element={<IncidentsPage />} />
            <Route path="/reports" element={<ReportsPage />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <Router>
      <AppLayout />
    </Router>
  );
}
