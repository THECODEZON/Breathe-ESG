import React, { useState, useEffect } from 'react';
import { Upload, Cpu, CheckCircle, AlertTriangle, XCircle, FileText } from 'lucide-react';

const SAMPLE_TRAVEL_PAYLOAD = [
  {
    "service_type": "FLIGHT",
    "origin": "JFK",
    "destination": "LHR",
    "cabin_class": "ECONOMY",
    "booking_date": "2026-05-15"
  },
  {
    "service_type": "FLIGHT",
    "origin": "JFK",
    "destination": "LAX",
    "cabin_class": "FIRST",
    "booking_date": "2026-05-18"
  },
  {
    "service_type": "FLIGHT",
    "origin": "LHR",
    "destination": "XYZ",
    "cabin_class": "BUSINESS",
    "booking_date": "2026-05-20"
  },
  {
    "service_type": "GROUND",
    "distance": "620",
    "unit": "KM",
    "vehicle_type": "TAXI",
    "booking_date": "2026-05-21"
  },
  {
    "service_type": "HOTEL",
    "country": "GB",
    "city": "London",
    "rooms": 1,
    "nights": 4,
    "booking_date": "2026-05-15"
  }
];

export default function DataIngestion({ backendUrl }) {
  const [sourceType, setSourceType] = useState('SAP');
  const [file, setFile] = useState(null);
  const [apiPayload, setApiPayload] = useState(JSON.stringify(SAMPLE_TRAVEL_PAYLOAD, null, 2));
  const [jobs, setJobs] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [message, setMessage] = useState(null);

  const fetchJobs = () => {
    fetch(`${backendUrl}/api/jobs/`)
      .then(res => res.json())
      .then(data => setJobs(data))
      .catch(err => console.error("Error loading jobs:", err));
  };

  useEffect(() => {
    fetchJobs();
  }, [backendUrl]);

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
    }
  };

  const handleUploadSubmit = async (e) => {
    e.preventDefault();
    if (!file) return;

    setUploading(true);
    setMessage(null);

    const formData = new FormData();
    formData.append('source_type', sourceType);
    formData.append('file', file);

    try {
      const response = await fetch(`${backendUrl}/api/ingest/`, {
        method: 'POST',
        body: formData,
      });

      const data = await response.json();
      if (response.ok) {
        setMessage({ type: 'success', text: `Successfully ingested job. Status: ${data.status}. Count: ${data.records_count} records.` });
        setFile(null);
        // Clear input element
        document.getElementById('file-input').value = '';
        fetchJobs();
      } else {
        setMessage({ type: 'error', text: data.error || 'Failed to ingest file.' });
      }
    } catch (err) {
      setMessage({ type: 'error', text: 'Network connection failed.' });
    } finally {
      setUploading(false);
    }
  };

  const handleApiSync = async () => {
    setSyncing(true);
    setMessage(null);

    try {
      const parsedPayload = JSON.parse(apiPayload);
      const response = await fetch(`${backendUrl}/api/ingest/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          source_type: 'TRAVEL',
          payload: parsedPayload
        }),
      });

      const data = await response.json();
      if (response.ok) {
        setMessage({ type: 'success', text: `API sync successful. Ingested ${data.records_count} travel logs. Job Status: ${data.status}.` });
        fetchJobs();
      } else {
        setMessage({ type: 'error', text: data.error || 'Failed to sync travel API.' });
      }
    } catch (err) {
      setMessage({ type: 'error', text: err.message || 'Invalid JSON format in payload.' });
    } finally {
      setSyncing(false);
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'SUCCESS':
        return <CheckCircle size={16} color="var(--success)" />;
      case 'WARNING':
        return <AlertTriangle size={16} color="var(--warning)" />;
      case 'FAILED':
        return <XCircle size={16} color="var(--danger)" />;
      default:
        return null;
    }
  };

  return (
    <div>
      <div className="header-wrapper">
        <div>
          <h1 className="page-title">Data Ingestion Hub</h1>
          <p className="page-subtitle">Ingest fuel, electricity utility invoices, and corporate travel data feeds</p>
        </div>
      </div>

      {message && (
        <div 
          className="glass-card" 
          style={{ 
            borderLeft: `4px solid ${message.type === 'success' ? 'var(--success)' : 'var(--danger)'}`, 
            marginBottom: '1.5rem',
            padding: '1.25rem' 
          }}
        >
          <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
            {message.type === 'success' ? (
              <CheckCircle size={20} color="var(--success)" />
            ) : (
              <XCircle size={20} color="var(--danger)" />
            )}
            <span style={{ fontWeight: 500 }}>{message.text}</span>
          </div>
        </div>
      )}

      <div className="charts-grid" style={{ gridTemplateColumns: '1.2fr 1fr' }}>
        {/* Left Side: Upload Files */}
        <div className="glass-card">
          <h2 className="chart-title">
            <Upload size={18} color="var(--primary)" />
            Ingest Source File (CSV)
          </h2>
          
          <form onSubmit={handleUploadSubmit}>
            <div className="form-group">
              <label className="form-label">Data Source System</label>
              <div className="tab-group" style={{ width: '100%' }}>
                <button 
                  type="button" 
                  className={`tab-btn ${sourceType === 'SAP' ? 'active' : ''}`}
                  onClick={() => setSourceType('SAP')}
                  style={{ flex: 1 }}
                >
                  SAP (Fuel & Materials)
                </button>
                <button 
                  type="button" 
                  className={`tab-btn ${sourceType === 'UTILITY' ? 'active' : ''}`}
                  onClick={() => setSourceType('UTILITY')}
                  style={{ flex: 1 }}
                >
                  Utility Invoice (Electricity)
                </button>
              </div>
            </div>

            <div className="form-group" style={{ marginTop: '1.5rem' }}>
              <label className="form-label">Upload File</label>
              <div 
                className="uploader-container"
                onClick={() => document.getElementById('file-input').click()}
              >
                <Upload className="upload-icon" />
                <p style={{ fontWeight: 500, fontSize: '0.95rem', marginBottom: '0.25rem' }}>
                  {file ? file.name : 'Click to select ESG export file'}
                </p>
                <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                  Supports standard CSV exports
                </p>
                <input 
                  id="file-input"
                  type="file" 
                  accept=".csv"
                  onChange={handleFileChange}
                  style={{ display: 'none' }}
                />
              </div>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '1.5rem' }}>
              <button 
                type="submit" 
                className="btn btn-primary"
                disabled={!file || uploading}
                style={{ width: '100%' }}
              >
                {uploading ? 'Processing File...' : 'Upload and Normalize Data'}
              </button>
            </div>
          </form>
        </div>

        {/* Right Side: Travel API Simulator */}
        <div className="glass-card">
          <h2 className="chart-title">
            <Cpu size={18} color="var(--accent-purple)" />
            Corporate Travel Feed Simulator (JSON)
          </h2>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginBottom: '1rem' }}>
            Simulate an automated REST API fetch from Concur or travel booking systems.
          </p>

          <div className="form-group">
            <textarea
              className="form-input"
              rows={8}
              style={{ fontFamily: 'monospace', fontSize: '0.8rem', lineHeight: '1.4' }}
              value={apiPayload}
              onChange={(e) => setApiPayload(e.target.value)}
            />
          </div>

          <button 
            type="button" 
            className="btn btn-secondary"
            onClick={handleApiSync}
            disabled={syncing}
            style={{ width: '100%', borderColor: 'rgba(139, 92, 246, 0.4)', color: 'var(--text-primary)' }}
          >
            {syncing ? 'Connecting to Travel API...' : 'Trigger Live Corporate Sync'}
          </button>
        </div>
      </div>

      {/* Ingestion Runs Log */}
      <div className="glass-card">
        <h2 className="chart-title">
          <FileText size={18} color="var(--primary)" />
          Data Ingestion Ledger History
        </h2>
        <div className="table-wrapper">
          {jobs.length > 0 ? (
            <table className="custom-table">
              <thead>
                <tr>
                  <th>Job ID</th>
                  <th>Source Feed</th>
                  <th>Filename / Description</th>
                  <th>Records</th>
                  <th>Status</th>
                  <th>Synced Time</th>
                </tr>
              </thead>
              <tbody>
                {jobs.map((job) => (
                  <tr key={job.id}>
                    <td style={{ fontFamily: 'monospace', fontSize: '0.8rem' }}>#{job.id}</td>
                    <td>
                      <span className={`badge scope-${job.source_type === 'SAP' ? '1' : job.source_type === 'UTILITY' ? '2' : '3'}`}>
                        {job.source_type}
                      </span>
                    </td>
                    <td>{job.filename}</td>
                    <td>{job.records_count}</td>
                    <td>
                      <span className="badge" style={{ display: 'inline-flex', gap: '0.4rem', alignItems: 'center' }}>
                        {getStatusIcon(job.status)}
                        <span style={{ fontSize: '0.75rem', fontWeight: 600 }}>{job.status}</span>
                      </span>
                    </td>
                    <td style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>
                      {new Date(job.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <p style={{ color: 'var(--text-muted)', textAlign: 'center', padding: '2rem 0' }}>
              No ingestion jobs registered in this environment.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
