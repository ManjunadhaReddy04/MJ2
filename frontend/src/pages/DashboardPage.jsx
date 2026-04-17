import { useState, useEffect } from 'react';
import {
  AlertTriangle,
  Activity,
  CheckCircle,
  TrendingUp,
  Eye,
  Video
} from 'lucide-react';
import {
  PieChart, Pie, Cell, ResponsiveContainer,
  AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid,
  BarChart, Bar
} from 'recharts';
import { dashboardApi } from '../utils/api';
import { usePolling } from '../hooks/useApi';

const SEVERITY_COLORS = {
  low: '#10b981',
  medium: '#f59e0b',
  high: '#f97316',
  critical: '#ef4444',
};

export default function DashboardPage({ events }) {
  const { data: summary } = usePolling(() => dashboardApi.getSummary(), 5000);
  const { data: severity } = usePolling(() => dashboardApi.getSeverityDistribution(), 10000);
  const { data: timeline } = usePolling(() => dashboardApi.getTimeline(24), 10000);
  const { data: recentAlerts } = usePolling(() => dashboardApi.getRecentAlerts(10), 5000);

  const s = summary || {
    total_incidents: 0,
    active_incidents: 0,
    resolved_incidents: 0,
    high_severity_count: 0,
    active_sources: 0,
    avg_confidence: 0,
  };

  const severityData = severity
    ? [
        { name: 'Low', value: severity.low, color: SEVERITY_COLORS.low },
        { name: 'Medium', value: severity.medium, color: SEVERITY_COLORS.medium },
        { name: 'High', value: severity.high, color: SEVERITY_COLORS.high },
        { name: 'Critical', value: severity.critical, color: SEVERITY_COLORS.critical },
      ].filter((d) => d.value > 0)
    : [];

  const timelineData = (timeline?.timeline || [])
    .slice(0, 20)
    .reverse()
    .map((item, i) => ({
      name: new Date(item.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      confidence: Math.round(item.confidence * 100),
      severity: item.severity,
      type: item.incident_type,
    }));

  // Real-time events from WebSocket for alert feed
  const liveAlerts = (events || [])
    .filter(
      (e) =>
        e.type === 'alert_dispatched' ||
        e.type === 'severity_assessed' ||
        e.type === 'incident_detected'
    )
    .slice(0, 15);

  return (
    <div className="animate-fadeIn">
      <div className="page-header">
        <div>
          <h2 className="page-title">Dashboard</h2>
          <p className="page-subtitle">
            Real-time traffic incident monitoring and analytics
          </p>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <button className="btn btn-secondary btn-sm">
            <Activity size={14} /> System Status
          </button>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="stat-grid">
        <div className="stat-card blue">
          <div className="stat-card-icon">
            <AlertTriangle size={20} />
          </div>
          <div className="stat-card-label">Total Incidents</div>
          <div className="stat-card-value">{s.total_incidents}</div>
        </div>

        <div className="stat-card danger">
          <div className="stat-card-icon">
            <Eye size={20} />
          </div>
          <div className="stat-card-label">Active Incidents</div>
          <div className="stat-card-value">{s.active_incidents}</div>
        </div>

        <div className="stat-card teal">
          <div className="stat-card-icon">
            <CheckCircle size={20} />
          </div>
          <div className="stat-card-label">Resolved</div>
          <div className="stat-card-value">{s.resolved_incidents}</div>
        </div>

        <div className="stat-card purple">
          <div className="stat-card-icon">
            <TrendingUp size={20} />
          </div>
          <div className="stat-card-label">High Severity</div>
          <div className="stat-card-value">{s.high_severity_count}</div>
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid-3" style={{ marginBottom: 20 }}>
        {/* Incident Timeline Chart */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">Incident Timeline</span>
          </div>
          <div className="chart-container">
            {timelineData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={timelineData}>
                  <defs>
                    <linearGradient id="colorConf" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.08)" />
                  <XAxis
                    dataKey="name"
                    tick={{ fill: '#64748b', fontSize: 11 }}
                    axisLine={{ stroke: 'rgba(148,163,184,0.1)' }}
                  />
                  <YAxis
                    tick={{ fill: '#64748b', fontSize: 11 }}
                    axisLine={{ stroke: 'rgba(148,163,184,0.1)' }}
                    domain={[0, 100]}
                    label={{ value: 'Confidence %', angle: -90, position: 'insideLeft', fill: '#64748b', fontSize: 11 }}
                  />
                  <Tooltip
                    contentStyle={{
                      background: '#111a2e',
                      border: '1px solid rgba(148,163,184,0.15)',
                      borderRadius: 8,
                      color: '#f1f5f9',
                      fontSize: 12,
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="confidence"
                    stroke="#3b82f6"
                    strokeWidth={2}
                    fillOpacity={1}
                    fill="url(#colorConf)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div className="empty-state">
                <Activity size={32} />
                <p>No incidents recorded yet</p>
                <p style={{ fontSize: 12 }}>Upload a video to start detection</p>
              </div>
            )}
          </div>
        </div>

        {/* Severity Distribution */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">Severity Distribution</span>
          </div>
          <div className="chart-container" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', flexDirection: 'column' }}>
            {severityData.length > 0 ? (
              <>
                <ResponsiveContainer width="100%" height={200}>
                  <PieChart>
                    <Pie
                      data={severityData}
                      cx="50%"
                      cy="50%"
                      innerRadius={55}
                      outerRadius={80}
                      paddingAngle={4}
                      dataKey="value"
                    >
                      {severityData.map((entry, idx) => (
                        <Cell key={idx} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{
                        background: '#111a2e',
                        border: '1px solid rgba(148,163,184,0.15)',
                        borderRadius: 8,
                        color: '#f1f5f9',
                        fontSize: 12,
                      }}
                    />
                  </PieChart>
                </ResponsiveContainer>
                <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', justifyContent: 'center' }}>
                  {severityData.map((d) => (
                    <div key={d.name} style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12 }}>
                      <div style={{ width: 10, height: 10, borderRadius: 3, background: d.color }} />
                      <span style={{ color: 'var(--text-secondary)' }}>{d.name}: {d.value}</span>
                    </div>
                  ))}
                </div>
              </>
            ) : (
              <div className="empty-state">
                <div style={{ fontSize: 32, opacity: 0.3 }}>📊</div>
                <p>No data available</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Bottom Row: Live Alerts + Recent Incidents */}
      <div className="grid-2">
        {/* Live Alert Feed */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">🔴 Live Alert Feed</span>
            <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>
              {liveAlerts.length} events
            </span>
          </div>
          <div style={{ maxHeight: 300, overflowY: 'auto' }}>
            {liveAlerts.length > 0 ? (
              liveAlerts.map((event, i) => (
                <div
                  key={event.event_id || i}
                  className={`alert-item severity-${event.data?.severity || 'low'}`}
                >
                  <div style={{ flex: 1 }}>
                    <div className="alert-item-type">
                      {(event.data?.classified_type || event.data?.incident_type || event.type || '').replace(/_/g, ' ')}
                    </div>
                    <div className="alert-item-desc">
                      {event.data?.description || event.data?.message || 'Incident detected'}
                    </div>
                  </div>
                  <div className="alert-item-time">
                    {new Date(event.timestamp).toLocaleTimeString()}
                  </div>
                </div>
              ))
            ) : (
              <div className="empty-state" style={{ padding: 32 }}>
                <div style={{ fontSize: 24, opacity: 0.3 }}>🔔</div>
                <p>No live events</p>
                <p style={{ fontSize: 12 }}>Events will appear here in real-time</p>
              </div>
            )}
          </div>
        </div>

        {/* Recent Alerts from DB */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">Recent Alerts</span>
          </div>
          <div style={{ maxHeight: 300, overflowY: 'auto' }}>
            {(recentAlerts?.alerts || []).length > 0 ? (
              recentAlerts.alerts.map((alert) => (
                <div key={alert.id} className="alert-item">
                  <div style={{ flex: 1 }}>
                    <div className="alert-item-type">{alert.alert_type}</div>
                    <div className="alert-item-desc">{alert.message}</div>
                  </div>
                  <div>
                    {alert.acknowledged ? (
                      <span className="badge badge-status-resolved">ACK</span>
                    ) : (
                      <span className="badge badge-status-active">NEW</span>
                    )}
                  </div>
                </div>
              ))
            ) : (
              <div className="empty-state" style={{ padding: 32 }}>
                <p>No alerts in database yet</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
