import { useState } from 'react';
import { FileText, Download, RefreshCw, Loader } from 'lucide-react';
import { reportsApi, incidentsApi } from '../utils/api';
import { usePolling, useApi } from '../hooks/useApi';

export default function ReportsPage() {
  const { data: reportsData, refresh: refreshReports } = usePolling(
    () => reportsApi.list(),
    10000
  );
  const { data: incidentsData } = usePolling(
    () => incidentsApi.list({ per_page: 50 }),
    15000
  );

  const [generating, setGenerating] = useState(null);
  const reports = reportsData?.reports || [];
  const incidents = incidentsData?.incidents || [];

  const handleGenerate = async (incidentId) => {
    setGenerating(incidentId);
    try {
      await reportsApi.generate(incidentId);
      refreshReports();
    } catch (err) {
      alert('Report generation failed: ' + err.message);
    } finally {
      setGenerating(null);
    }
  };

  return (
    <div className="animate-fadeIn">
      <div className="page-header">
        <div>
          <h2 className="page-title">Reports</h2>
          <p className="page-subtitle">
            Generate and download incident reports (PDF)
          </p>
        </div>
        <button className="btn btn-secondary btn-sm" onClick={refreshReports}>
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {/* Generate Reports Section */}
      <div className="card" style={{ marginBottom: 24 }}>
        <div className="card-header">
          <span className="card-title">Generate Report</span>
        </div>
        <p style={{ fontSize: 13, color: 'var(--text-secondary)', marginBottom: 16 }}>
          Select an incident to generate a detailed PDF report.
        </p>

        {incidents.length > 0 ? (
          <div style={{ maxHeight: 300, overflowY: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Type</th>
                  <th>Severity</th>
                  <th>Confidence</th>
                  <th>Date</th>
                  <th>Action</th>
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
                    <td style={{ fontFamily: 'monospace' }}>
                      {(inc.confidence * 100).toFixed(1)}%
                    </td>
                    <td style={{ fontSize: 12 }}>
                      {new Date(inc.created_at).toLocaleString()}
                    </td>
                    <td>
                      <button
                        className="btn btn-primary btn-sm"
                        onClick={() => handleGenerate(inc.id)}
                        disabled={generating === inc.id}
                      >
                        {generating === inc.id ? (
                          <><Loader size={12} className="loading-spinner" style={{ width: 12, height: 12, border: 'none' }} /> Generating...</>
                        ) : (
                          <><FileText size={12} /> Generate PDF</>
                        )}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="empty-state">
            <FileText size={32} />
            <p>No incidents available for report generation</p>
          </div>
        )}
      </div>

      {/* Existing Reports */}
      <div className="card">
        <div className="card-header">
          <span className="card-title">
            Generated Reports ({reports.length})
          </span>
        </div>

        {reports.length > 0 ? (
          <table className="data-table">
            <thead>
              <tr>
                <th>Report ID</th>
                <th>Created</th>
                <th>Size</th>
                <th>Download</th>
              </tr>
            </thead>
            <tbody>
              {reports.map((report) => (
                <tr key={report.report_id}>
                  <td style={{ fontFamily: 'monospace', color: 'var(--text-primary)' }}>
                    {report.report_id}
                  </td>
                  <td style={{ fontSize: 12 }}>
                    {new Date(report.created_at).toLocaleString()}
                  </td>
                  <td style={{ fontSize: 12 }}>
                    {(report.size_bytes / 1024).toFixed(1)} KB
                  </td>
                  <td>
                    <a
                      href={reportsApi.downloadUrl(report.report_id)}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="btn btn-secondary btn-sm"
                    >
                      <Download size={12} /> Download PDF
                    </a>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div className="empty-state">
            <Download size={32} />
            <p>No reports generated yet</p>
            <p style={{ fontSize: 12 }}>Generate a report from an incident above</p>
          </div>
        )}
      </div>
    </div>
  );
}
