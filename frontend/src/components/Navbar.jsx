import { Bell, Search, Wifi, WifiOff } from 'lucide-react';

export default function Navbar({ title, collapsed, isConnected, alertCount = 0 }) {
  return (
    <header className={`navbar ${collapsed ? 'sidebar-collapsed' : ''}`}>
      <div>
        <h1 className="navbar-title">{title}</h1>
      </div>

      <div className="navbar-actions">
        {/* Connection status */}
        <div
          className="navbar-badge"
          title={isConnected ? 'Connected to server' : 'Disconnected'}
        >
          {isConnected ? (
            <Wifi size={18} color="var(--color-success)" />
          ) : (
            <WifiOff size={18} color="var(--color-danger)" />
          )}
        </div>

        {/* Search */}
        <button className="navbar-badge" title="Search">
          <Search size={18} />
        </button>

        {/* Alerts */}
        <button className="navbar-badge" title="Alerts">
          <Bell size={18} />
          {alertCount > 0 && <span className="navbar-badge-dot" />}
        </button>

        {/* User avatar placeholder */}
        <div
          style={{
            width: 32,
            height: 32,
            borderRadius: 'var(--radius-md)',
            background: 'var(--gradient-purple)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontSize: '13px',
            fontWeight: 700,
            color: 'white',
            cursor: 'pointer',
          }}
        >
          OP
        </div>
      </div>
    </header>
  );
}
