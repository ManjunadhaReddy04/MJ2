import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Video,
  AlertTriangle,
  FileText,
  Activity,
  ChevronLeft,
  ChevronRight,
  Shield
} from 'lucide-react';

const navItems = [
  { path: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { path: '/monitor', icon: Video, label: 'Live Monitor' },
  { path: '/incidents', icon: AlertTriangle, label: 'Incidents' },
  { path: '/reports', icon: FileText, label: 'Reports' },
];

export default function Sidebar({ collapsed, onToggle }) {
  return (
    <aside className={`sidebar ${collapsed ? 'collapsed' : ''}`}>
      {/* Brand */}
      <div className="sidebar-brand">
        <div className="sidebar-brand-icon">
          <Shield size={20} color="white" />
        </div>
        <div className="sidebar-brand-text">TrafficAI</div>
      </div>

      {/* Navigation */}
      <nav className="sidebar-nav">
        {navItems.map(({ path, icon: Icon, label }) => (
          <NavLink
            key={path}
            to={path}
            className={({ isActive }) =>
              `sidebar-link ${isActive ? 'active' : ''}`
            }
          >
            <Icon className="sidebar-link-icon" size={20} />
            <span>{label}</span>
          </NavLink>
        ))}

        <div style={{ flex: 1 }} />

        {/* System status indicator */}
        <div className="sidebar-link" style={{ cursor: 'default' }}>
          <Activity className="sidebar-link-icon" size={20} />
          <span style={{ fontSize: '12px', color: 'var(--color-success)' }}>
            System Online
          </span>
        </div>
      </nav>

      {/* Toggle */}
      <div className="sidebar-toggle">
        <button onClick={onToggle}>
          {collapsed ? <ChevronRight size={18} /> : <ChevronLeft size={18} />}
        </button>
      </div>
    </aside>
  );
}
