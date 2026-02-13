import React, { useState, useMemo } from 'react';
import './App.css';

// Simple Sparkline Component 
const Sparkline = ({ data }) => {
  if (!data || !data.length) return null;
  const min = Math.min(...data);
  const max = Math.max(...data);
  const range = max - min || 1;
  const width = 100;
  const height = 30;
  const points = data.map((v, i) => `${(i / (data.length - 1)) * width},${height - ((v - min) / range) * height}`).join(' ');
  return (
    <svg width={width} height={height} style={{ stroke: '#22d3ee', strokeWidth: 2, fill: 'none' }}>
      <polyline points={points} />
    </svg>
  );
};

// Simple Map View using SVG
const GridMap = ({ layout }) => {
  if (!layout || !layout.meters.length) return null;

  const allPoints = [
    ...layout.meters.map(m => ({ x: m.Lon, y: m.Lat })),
    ...layout.transformers.map(t => ({ x: t.Longitude, y: t.Latitude }))
  ];

  const minX = Math.min(...allPoints.map(p => p.x));
  const maxX = Math.max(...allPoints.map(p => p.x));
  const minY = Math.min(...allPoints.map(p => p.y));
  const maxY = Math.max(...allPoints.map(p => p.y));

  const padding = 20;
  const width = 450;
  const height = 350;

  const scale = (val, min, max, size) => padding + ((val - min) / (max - min)) * (size - 2 * padding);

  return (
    <div className="card map-card">
      <h3>Geospatial Grid Layout</h3>
      <div className="svg-container">
        <svg viewBox={`0 0 ${width} ${height}`} style={{ background: 'rgba(0,0,0,0.3)', borderRadius: '16px', width: '100%', height: 'auto' }}>
          {layout.meters.map((m, i) => {
            const tx = layout.transformers.find(t => t.TransformerID === m.MappedTransformerID);
            if (!tx) return null;
            return (
              <line
                key={`line-${i}`}
                x1={scale(m.Lon, minX, maxX, width)}
                y1={height - scale(m.Lat, minY, maxY, height)}
                x2={scale(tx.Longitude, minX, maxX, width)}
                y2={height - scale(tx.Latitude, minY, maxY, height)}
                stroke="rgba(255, 255, 255, 0.15)"
                strokeWidth="1"
                strokeDasharray="4 2"
              />
            );
          })}
          {layout.meters.map((m, i) => (
            <circle
              key={`m-${i}`}
              cx={scale(m.Lon, minX, maxX, width)}
              cy={height - scale(m.Lat, minY, maxY, height)}
              r="4"
              className={`phase-dot phase-${m.Phase}`}
            >
              <title>{m.MeterID} (Phase {m.Phase})</title>
            </circle>
          ))}
          {layout.transformers.map((t, i) => (
            <rect
              key={`t-${i}`}
              x={scale(t.Longitude, minX, maxX, width) - 8}
              y={height - scale(t.Latitude, minY, maxY, height) - 8}
              width="16"
              height="16"
              rx="4"
              fill="#f59e0b"
            >
              <title>{t.TransformerID}</title>
            </rect>
          ))}
        </svg>
      </div>
      <div className="legend row">
        <span><span className="dot phase-A"></span> Phase A</span>
        <span><span className="dot phase-B"></span> Phase B</span>
        <span><span className="dot phase-C"></span> Phase C</span>
        <span><span className="dot tx"></span> DTR</span>
      </div>
    </div>
  );
};

function App() {
  const [showModal, setShowModal] = useState(false);
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(null);

  const groupedResults = useMemo(() => {
    if (!results) return {};
    const groups = {};
    results.results.forEach(m => {
      const txId = m.MappedTransformerID;
      if (!groups[txId]) groups[txId] = [];
      groups[txId].push(m);
    });
    return groups;
  }, [results]);

  const stats = useMemo(() => {
    if (!results) return { avgR: 0, healthy: 0 };
    const sum = results.results.reduce((acc, curr) => acc + curr.Correlation, 0);
    const healthyCount = results.results.filter(r => r.Status === 'Healthy').length;
    return {
      avgR: (sum / results.results.length).toFixed(4),
      healthy: ((healthyCount / results.results.length) * 100).toFixed(1)
    };
  }, [results]);

  const handleUpload = async () => {
    if (!file) return;
    setLoading(true);
    const formData = new FormData();
    formData.append('file', file);
    try {
      const response = await fetch(`${import.meta.env.VITE_API_BASE_URL}/upload`, {
        method: 'POST',
        body: formData,
      });
      if (!response.ok) {
        const err = await response.json();
        throw new Error(err.detail || 'Upload failed');
      }
      const data = await response.json();
      setResults(data);
      setShowModal(false);
    } catch (error) {
      alert('Upload failed: ' + error.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-container">
      <div className="header">
        <h1>Smart Grid Analytics</h1>
        <p>Hybrid Voltage & Geospatial Based Analysis</p>
      </div>

      {!results ? (
        <button className="map-button" onClick={() => setShowModal(true)}>
          Run System Analysis
        </button>
      ) : (
        <div className="results-wrapper">
          <div className="dashboard-grid">
            <GridMap layout={results.grid_layout} />
            <div className="card stats-card">
              <h3>Grid Intelligence Score</h3>
              <div className="stat-group">
                <div className="stat-item">
                  <span className="label">Analysis Reliability</span>
                  <span className="value" style={{ color: 'var(--accent)' }}>{stats.healthy}%</span>
                </div>
                <div className="stat-item">
                  <span className="label">Mean Phase Correlation</span>
                  <span className="value" style={{ color: '#818cf8' }}>{stats.avgR}</span>
                </div>
              </div>
              <div className="phase-count-grid">
                <div className="p-box A">φ A: {results.results.filter(r => r.Phase === 'A').length}</div>
                <div className="p-box B">φ B: {results.results.filter(r => r.Phase === 'B').length}</div>
                <div className="p-box C">φ C: {results.results.filter(r => r.Phase === 'C').length}</div>
              </div>
            </div>
          </div>

          <div className="card table-card">
            <h2>Hybrid Mapping & Outlier Detection</h2>
            <div className="table-responsive">
              <table className="results-table">
                <thead>
                  <tr>
                    <th>Meter ID</th>
                    <th>Mapped DTR</th>
                    <th>Phase (φ)</th>
                    <th>Hybrid Score</th>
                    <th>Grid Status</th>
                    <th>Voltage Profile</th>
                  </tr>
                </thead>
                <tbody>
                  {results.results.map((r, i) => (
                    <tr key={i}>
                      <td className="meter-cell">{r.MeterID}</td>
                      <td className="tx-cell">{r.MappedTransformerID}</td>
                      <td><span className={`pill phase-${r.Phase}`}>Phase {r.Phase}</span></td>
                      <td>
                        <div className="conf-container">
                          <span className="conf-text" style={{ fontWeight: '700' }}>{r.HybridScore.toFixed(3)}</span>
                          <div className="conf-bar"><div className="conf-fill" style={{ width: `${Math.max(0, r.HybridScore) * 100}%` }}></div></div>
                        </div>
                      </td>
                      <td>
                        <span className={`status-pill ${r.Status.toLowerCase().replace(' ', '-')}`}>
                          {r.Status}
                        </span>
                      </td>
                      <td><Sparkline data={r.VoltageProfile} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="dtr-grouping-section">
            <h2>Topological Grid Hierarchy</h2>
            <div className="dtr-grid">
              {Object.entries(groupedResults).map(([txId, meters]) => (
                <div className="card dtr-group-card" key={txId}>
                  <div className="dtr-group-header">
                    <h3>{txId}</h3>
                    <span className="consumer-count">{meters.length} Assets</span>
                  </div>
                  <div className="meter-list">
                    {meters.sort((a, b) => b.HybridScore - a.HybridScore).map(m => (
                      <div className={`meter-pill phase-border-${m.Phase}`} key={m.MeterID} title={`Hybrid Score: ${m.HybridScore}`}>
                        <span className="m-id">{m.MeterID}</span>
                        <span className={`m-phase phase-text-${m.Phase}`}>s:{m.HybridScore.toFixed(2)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <button className="map-button secondary" onClick={() => setResults(null)}>
            Analyze New Grid Snapshot
          </button>
        </div>
      )}

      {showModal && (
        <div className="modal-overlay" onClick={() => setShowModal(false)}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <h3>Hybrid Grid Analysis</h3>
            <p>Correlate voltage profiles and validate against geospatial proximity.</p>
            <div className="upload-area" onClick={() => document.getElementById('fileInput').click()}>
              {file ? file.name : 'Select Grid Data (.xlsx)'}
              <input id="fileInput" type="file" style={{ display: 'none' }} onChange={e => setFile(e.target.files[0])} accept=".xlsx, .xls" />
            </div>
            <div style={{ display: 'flex', gap: '10px', marginTop: '20px' }}>
              <button className="map-button" style={{ flex: 1, padding: '0.75rem' }} onClick={handleUpload} disabled={!file || loading}>
                {loading ? 'Crunching Data...' : 'Start Global Analysis'}
              </button>
              <button className="map-button" style={{ flex: 1, padding: '0.75rem', background: '#334155' }} onClick={() => setShowModal(false)} >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
