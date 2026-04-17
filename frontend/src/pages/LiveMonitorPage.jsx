import { useState, useRef } from 'react';
import { Upload, Video, Camera, Play, Square, Wifi } from 'lucide-react';
import { videoApi } from '../utils/api';
import { usePolling } from '../hooks/useApi';

export default function LiveMonitorPage({ events }) {
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const [streamUrl, setStreamUrl] = useState('');
  const fileInputRef = useRef(null);

  const { data: sourcesData, refresh } = usePolling(
    () => videoApi.listSources(),
    3000
  );

  const sources = sourcesData?.sources || [];

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploading(true);
    try {
      const result = await videoApi.upload(file, file.name);
      setUploadResult(result);
      refresh();
    } catch (err) {
      alert('Upload failed: ' + err.message);
    } finally {
      setUploading(false);
    }
  };

  const handleStartStream = async () => {
    if (!streamUrl.trim()) return;
    try {
      await videoApi.startStream({
        name: 'RTSP Stream',
        source_type: 'rtsp',
        source_url: streamUrl,
      });
      setStreamUrl('');
      refresh();
    } catch (err) {
      alert('Failed to start stream: ' + err.message);
    }
  };

  const handleStartWebcam = async () => {
    try {
      await videoApi.startStream({
        name: 'Webcam Feed',
        source_type: 'webcam',
        source_url: '0',
      });
      refresh();
    } catch (err) {
      alert('Failed to start webcam: ' + err.message);
    }
  };

  const handleStopSource = async (id) => {
    try {
      await videoApi.stopSource(id);
      refresh();
    } catch (err) {
      alert('Failed to stop: ' + err.message);
    }
  };

  // Track detection events per source
  const recentDetections = (events || [])
    .filter((e) => e.type === 'tracking_update')
    .slice(0, 4);

  return (
    <div className="animate-fadeIn">
      <div className="page-header">
        <div>
          <h2 className="page-title">Live Monitor</h2>
          <p className="page-subtitle">
            Video feed management and real-time detection
          </p>
        </div>
      </div>

      {/* Input Controls */}
      <div className="grid-2" style={{ marginBottom: 24 }}>
        {/* Upload Video */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">📂 Upload Video</span>
          </div>
          <div
            className="upload-zone"
            onClick={() => fileInputRef.current?.click()}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".mp4,.avi,.mkv,.mov"
              onChange={handleUpload}
              style={{ display: 'none' }}
            />
            <div className="upload-zone-icon">
              <Upload size={32} />
            </div>
            <div className="upload-zone-text">
              {uploading ? 'Uploading...' : 'Click to upload traffic video'}
            </div>
            <div className="upload-zone-hint">
              Supports .mp4, .avi, .mkv, .mov files
            </div>
          </div>
          {uploadResult && (
            <div style={{ marginTop: 12, padding: 12, borderRadius: 'var(--radius-md)', background: 'rgba(16, 185, 129, 0.1)', border: '1px solid rgba(16, 185, 129, 0.2)', fontSize: 13 }}>
              ✅ <strong>{uploadResult.filename}</strong> uploaded — Processing started
            </div>
          )}
        </div>

        {/* Stream / Webcam */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">📡 Live Stream</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {/* RTSP Input */}
            <div style={{ display: 'flex', gap: 8 }}>
              <input
                type="text"
                placeholder="rtsp://camera-ip:554/stream"
                value={streamUrl}
                onChange={(e) => setStreamUrl(e.target.value)}
                style={{ flex: 1 }}
              />
              <button className="btn btn-primary" onClick={handleStartStream}>
                <Play size={14} /> Connect
              </button>
            </div>

            {/* Webcam button */}
            <button
              className="btn btn-secondary"
              style={{ width: '100%', justifyContent: 'center' }}
              onClick={handleStartWebcam}
            >
              <Camera size={14} /> Start Webcam Feed
            </button>
          </div>
        </div>
      </div>

      {/* Active Sources */}
      <div className="card" style={{ marginBottom: 24 }}>
        <div className="card-header">
          <span className="card-title">
            Active Sources ({sources.length})
          </span>
          <button className="btn btn-secondary btn-sm" onClick={refresh}>
            Refresh
          </button>
        </div>

        {sources.length > 0 ? (
          <table className="data-table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Status</th>
                <th>Progress</th>
                <th>FPS</th>
                <th>Frames</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {sources.map((src) => {
                const progress = src.total_frames > 0
                  ? Math.round((src.processed_frames / src.total_frames) * 100)
                  : 0;
                return (
                  <tr key={src.source_id}>
                    <td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>
                      {src.name}
                    </td>
                    <td>
                      <span className={`badge badge-status-${src.status === 'processing' ? 'active' : src.status === 'completed' ? 'resolved' : 'false_positive'}`}>
                        {src.status}
                      </span>
                    </td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <div style={{ flex: 1, height: 6, background: 'var(--border-color)', borderRadius: 3, overflow: 'hidden' }}>
                          <div style={{ width: `${progress}%`, height: '100%', background: 'var(--accent-blue)', transition: 'width 0.3s', borderRadius: 3 }} />
                        </div>
                        <span style={{ fontSize: 12, color: 'var(--text-muted)', minWidth: 36 }}>
                          {progress}%
                        </span>
                      </div>
                    </td>
                    <td>{src.fps?.toFixed(1) || '—'}</td>
                    <td>{src.processed_frames} / {src.total_frames || '∞'}</td>
                    <td>
                      {src.status === 'processing' && (
                        <button
                          className="btn btn-danger btn-sm"
                          onClick={() => handleStopSource(src.source_id)}
                        >
                          <Square size={12} /> Stop
                        </button>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        ) : (
          <div className="empty-state">
            <Video size={32} />
            <p>No active video sources</p>
            <p style={{ fontSize: 12 }}>Upload a video or connect a stream above</p>
          </div>
        )}
      </div>

      {/* Live Detection Preview */}
      <div className="card">
        <div className="card-header">
          <span className="card-title">🔍 Live Detection Feed</span>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12, color: 'var(--text-muted)' }}>
            <Wifi size={14} /> Real-time via WebSocket
          </div>
        </div>
        <div style={{ maxHeight: 300, overflowY: 'auto' }}>
          {recentDetections.length > 0 ? (
            recentDetections.map((evt, i) => (
              <div
                key={evt.event_id || i}
                style={{
                  padding: '10px 14px',
                  borderBottom: '1px solid var(--border-color)',
                  fontSize: 13,
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ color: 'var(--text-primary)', fontWeight: 500 }}>
                    Frame #{evt.data?.frame_number || '?'} — {evt.data?.active_tracks || 0} tracked objects
                  </span>
                  <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                    {new Date(evt.timestamp).toLocaleTimeString()}
                  </span>
                </div>
              </div>
            ))
          ) : (
            <div className="empty-state" style={{ padding: 32 }}>
              <p>Waiting for detection data...</p>
              <p style={{ fontSize: 12 }}>Start processing a video to see live results</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
