import { useState } from 'react';
import { AlertTriangle, Search, Filter, ArrowUpDown, Eye, Trash2, Check, X } from 'lucide-react';
import { incidentsApi } from '../utils/api';
import { usePolling } from '../hooks/useApi';

const SEVERITY_OPTIONS = ['', 'low', 'medium', 'high', 'critical'];
const STATUS_OPTIONS = ['', 'active', 'resolved', 'false_positive'];
const TYPE_OPTIONS = ['', 'accident', 'collision', 'vehicle_breakdown', 'congestion', 'pedestrian_incident', 'wrong_way', 'fire', 'unknown'];

export default function IncidentsPage() {
  const [page, setPage] = useState(1);
  const [filters, setFilters] = useState({
    severity: '',
    status: '',
    incident_type: '',
  });
  const [selectedId, setSelectedId] = useState(null);

  const queryParams = {
    page,
    per_page: 15,
    ...(filters.severity && { severity: filters.severity }),
    ...(filters.status && { status: filters.status }),
    ...(filters.incident_type && { incident_type: filters.incident_type }),
  };

  const { data, refresh } = usePolling(
    () => incidentsApi.list(queryParams),
    5000,
    [page, filters.severity, filters.status, filters.incident_type]
  );

  const incidents = data?.incidents || [];
  const total = data?.total || 0;
  const totalPages = data?.pages || 1;

  const handleUpdateStatus = async (id, status) => {
    try {
      await incidentsApi.update(id, { status });
      refresh();
    } catch (err) {
      alert('Failed to update: ' + err.message);
    }
  };

  const handleDelete = async (id) => {
    if (!confirm('Delete this incident?')) return;
    try {
      await incidentsApi.delete(id);
      refresh();
    } catch (err) {
      alert('Failed to delete: ' + err.message);
    }
  };

  return (
    <div className="animate-fadeIn">
      <div className="page-header">
        <div>
          <h2 className="page-title">Incidents</h2>
          <p className="page-subtitle">
            {total} total incidents detected
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="filter-bar">
        <select
          value={filters.severity}
          onChange={(e) => { setFilters({ ...filters, severity: e.target.value }); setPage(1); }}
        >
          <option value="">All Severities</option>
          {SEVERITY_OPTIONS.filter(Boolean).map((s) => (
            <option key={s} value={s}>{s.charAt(0).toUpperCase() + s.slice(1)}</option>
          ))}
        </select>

        <select
          value={filters.status}
          onChange={(e) => { setFilters({ ...filters, status: e.target.value }); setPage(1); }}
        >
          <option value="">All Statuses</option>
          {STATUS_OPTIONS.filter(Boolean).map((s) => (
            <option key={s} value={s}>{s.replace('_', ' ').charAt(0).toUpperCase() + s.replace('_', ' ').slice(1)}</option>
          ))}
        </select>

        <select
          value={filters.incident_type}
          onChange={(e) => { setFilters({ ...filters, incident_type: e.target.value }); setPage(1); }}
        >
          <option value="">All Types</option>
          {TYPE_OPTIONS.filter(Boolean).map((t) => (
            <option key={t} value={t}>{t.replace('_', ' ').charAt(0).toUpperCase() + t.replace('_', ' ').slice(1)}</option>
          ))}
        </select>

        <button className="btn btn-secondary btn-sm" onClick={refresh}>
          <ArrowUpDown size={12} /> Refresh
        </button>
      </div>

      {/* Table */}
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        {incidents.length > 0 ? (
          <div style={{ overflowX: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Type</th>
                  <th>Severity</th>
                  <th>Status</th>
                  <th>Confidence</th>
                  <th>Vehicles</th>
                  <th>Timestamp</th>
                  <th>Description</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {incidents.map((inc) => (
                  <tr key={inc.id}>
                    <td>
                      <span className="badge badge-type">
                        {inc.incident_type.replace(/_/g, ' ')}
                      </span>
                    </td>
                    <td>
                      <span className={`badge badge-severity-${inc.severity}`}>
                        {inc.severity}
                      </span>
                    </td>
                    <td>
                      <span className={`badge badge-status-${inc.status}`}>
                        {inc.status.replace(/_/g, ' ')}
                      </span>
                    </td>
                    <td style={{ fontFamily: 'monospace' }}>
                      {(inc.confidence * 100).toFixed(1)}%
                    </td>
                    <td style={{ textAlign: 'center' }}>
                      {inc.vehicle_count}
                    </td>
                    <td style={{ fontSize: 12, whiteSpace: 'nowrap' }}>
                      {new Date(inc.created_at).toLocaleString()}
                    </td>
                    <td style={{ maxWidth: 250, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {inc.description || '—'}
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: 4 }}>
                        {inc.status === 'active' && (
                          <button
                            className="btn btn-secondary btn-sm"
                            onClick={() => handleUpdateStatus(inc.id, 'resolved')}
                            title="Resolve"
                          >
                            <Check size={12} />
                          </button>
                        )}
                        {inc.status === 'active' && (
                          <button
                            className="btn btn-secondary btn-sm"
                            onClick={() => handleUpdateStatus(inc.id, 'false_positive')}
                            title="Mark False Positive"
                          >
                            <X size={12} />
                          </button>
                        )}
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() => handleDelete(inc.id)}
                          title="Delete"
                          style={{ color: 'var(--color-danger)' }}
                        >
                          <Trash2 size={12} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="empty-state">
            <AlertTriangle size={32} />
            <p>No incidents found</p>
            <p style={{ fontSize: 12 }}>
              {total > 0
                ? 'Try adjusting your filters'
                : 'Upload a video and start processing to detect incidents'}
            </p>
          </div>
        )}
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="pagination">
          <button
            disabled={page <= 1}
            onClick={() => setPage(page - 1)}
          >
            ← Prev
          </button>
          {Array.from({ length: Math.min(totalPages, 7) }, (_, i) => i + 1).map((p) => (
            <button
              key={p}
              className={p === page ? 'active' : ''}
              onClick={() => setPage(p)}
            >
              {p}
            </button>
          ))}
          <button
            disabled={page >= totalPages}
            onClick={() => setPage(page + 1)}
          >
            Next →
          </button>
        </div>
      )}
    </div>
  );
}
