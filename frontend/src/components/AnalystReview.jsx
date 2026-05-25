import React, { useState, useEffect } from 'react';
import { 
  Check, X, AlertTriangle, RefreshCw, Search, Eye, Filter, Info 
} from 'lucide-react';

export default function AnalystReview({ backendUrl }) {
  const [records, setRecords] = useState([]);
  const [selectedRecord, setSelectedRecord] = useState(null);
  const [filterStatus, setFilterStatus] = useState('PENDING'); // PENDING, APPROVED, REJECTED, FLAGGED, ALL
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [selectedIds, setSelectedIds] = useState([]);
  
  // Sandbox form fields
  const [editQty, setEditQty] = useState('');
  const [editUnit, setEditUnit] = useState('');
  const [editStartDate, setEditStartDate] = useState('');
  const [editEndDate, setEditEndDate] = useState('');
  const [editActivityDate, setEditActivityDate] = useState('');
  const [isRecalculating, setIsRecalculating] = useState(false);
  const [sandboxMessage, setSandboxMessage] = useState(null);

  const fetchRecords = async () => {
    setLoading(true);
    try {
      let url = `${backendUrl}/api/records/`;
      const params = [];
      if (filterStatus === 'FLAGGED') {
        params.push('flagged_suspicious=true');
      } else if (filterStatus !== 'ALL') {
        params.push(`status=${filterStatus}`);
      }
      if (searchQuery) {
        params.push(`search=${encodeURIComponent(searchQuery)}`);
      }
      if (params.length > 0) {
        url += `?${params.join('&')}`;
      }

      const response = await fetch(url);
      const data = await response.json();
      setRecords(data);
      setSelectedIds([]);
      setLoading(false);
    } catch (err) {
      console.error("Error loading records:", err);
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRecords();
  }, [backendUrl, filterStatus, searchQuery]);

  // Load selected record into editable sandbox form
  useEffect(() => {
    if (selectedRecord) {
      setEditQty(selectedRecord.raw_quantity);
      setEditUnit(selectedRecord.raw_unit);
      setEditStartDate(selectedRecord.start_date || '');
      setEditEndDate(selectedRecord.end_date || '');
      setEditActivityDate(selectedRecord.activity_date || '');
      setSandboxMessage(null);
    }
  }, [selectedRecord]);

  const handleSelectRow = (id) => {
    if (selectedIds.includes(id)) {
      setSelectedIds(selectedIds.filter(item => item !== id));
    } else {
      setSelectedIds([...selectedIds, id]);
    }
  };

  const handleSelectAll = (e) => {
    if (e.target.checked) {
      setSelectedIds(records.map(r => r.id));
    } else {
      setSelectedIds([]);
    }
  };

  const handleRecalculateSandbox = async () => {
    if (!selectedRecord) return;
    setIsRecalculating(true);
    setSandboxMessage(null);

    const payload = {
      raw_quantity: editQty,
      raw_unit: editUnit,
      activity_date: editActivityDate,
    };
    if (selectedRecord.source_type === 'UTILITY') {
      payload.start_date = editStartDate;
      payload.end_date = editEndDate;
    }

    try {
      const response = await fetch(`${backendUrl}/api/records/${selectedRecord.id}/`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      const updated = await response.json();
      if (response.ok) {
        setSelectedRecord(updated);
        setSandboxMessage({ type: 'success', text: 'Recalculation successful. Emissions updated!' });
        // Update item in local list
        setRecords(records.map(r => r.id === updated.id ? updated : r));
      } else {
        setSandboxMessage({ type: 'error', text: updated.error || 'Failed to recalculate emissions.' });
      }
    } catch (err) {
      setSandboxMessage({ type: 'error', text: 'Network connection failed.' });
    } finally {
      setIsRecalculating(false);
    }
  };

  const handleApproveRecord = async (id) => {
    try {
      const response = await fetch(`${backendUrl}/api/records/${id}/`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: 'APPROVED' })
      });
      const updated = await response.json();
      if (response.ok) {
        setSelectedRecord(updated);
        // Refresh list
        fetchRecords();
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleRejectRecord = async (id) => {
    try {
      const response = await fetch(`${backendUrl}/api/records/${id}/`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: 'REJECTED' })
      });
      const updated = await response.json();
      if (response.ok) {
        setSelectedRecord(updated);
        // Refresh list
        fetchRecords();
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleBulkApprove = async () => {
    if (selectedIds.length === 0) return;
    try {
      const response = await fetch(`${backendUrl}/api/records/bulk_approve/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ids: selectedIds })
      });
      if (response.ok) {
        fetchRecords();
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleBulkReject = async () => {
    if (selectedIds.length === 0) return;
    try {
      const response = await fetch(`${backendUrl}/api/records/bulk_reject/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ids: selectedIds })
      });
      if (response.ok) {
        fetchRecords();
      }
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div>
      <div className="header-wrapper">
        <div>
          <h1 className="page-title">Analyst Audit & Review</h1>
          <p className="page-subtitle">Verify, edit, audit, and approve carbon emission records</p>
        </div>
      </div>

      {/* Filter and Bulk Controls */}
      <div className="filter-bar">
        <div className="filter-group">
          <div className="tab-group">
            <button className={`tab-btn ${filterStatus === 'PENDING' ? 'active' : ''}`} onClick={() => setFilterStatus('PENDING')}>Pending</button>
            <button className={`tab-btn ${filterStatus === 'FLAGGED' ? 'active' : ''}`} onClick={() => setFilterStatus('FLAGGED')}>Flagged Anomalies</button>
            <button className={`tab-btn ${filterStatus === 'APPROVED' ? 'active' : ''}`} onClick={() => setFilterStatus('APPROVED')}>Approved</button>
            <button className={`tab-btn ${filterStatus === 'REJECTED' ? 'active' : ''}`} onClick={() => setFilterStatus('REJECTED')}>Rejected</button>
            <button className={`tab-btn ${filterStatus === 'ALL' ? 'active' : ''}`} onClick={() => setFilterStatus('ALL')}>All Records</button>
          </div>

          <div style={{ position: 'relative', display: 'flex', alignItems: 'center' }}>
            <Search size={16} color="var(--text-muted)" style={{ position: 'absolute', left: '10px' }} />
            <input 
              className="form-input" 
              placeholder="Search category/facility..." 
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              style={{ paddingLeft: '2rem', height: '36px', width: '220px' }}
            />
          </div>
        </div>

        {selectedIds.length > 0 && (
          <div className="btn-group" style={{ margin: 0 }}>
            <button className="btn btn-primary" onClick={handleBulkApprove} style={{ height: '36px', padding: '0 1rem' }}>
              <Check size={16} /> Approve Selected ({selectedIds.length})
            </button>
            <button className="btn btn-danger" onClick={handleBulkReject} style={{ height: '36px', padding: '0 1rem' }}>
              <X size={16} /> Reject Selected ({selectedIds.length})
            </button>
          </div>
        )}
      </div>

      <div className="review-container">
        {/* Left Pane: Records List Table */}
        <div className="glass-card review-list">
          <div className="table-wrapper" style={{ margin: 0 }}>
            {loading ? (
              <p style={{ color: 'var(--text-secondary)', textAlign: 'center', padding: '2rem' }}>Loading records...</p>
            ) : records.length > 0 ? (
              <table className="custom-table">
                <thead>
                  <tr>
                    <th style={{ width: '40px' }}>
                      <input 
                        type="checkbox" 
                        onChange={handleSelectAll} 
                        checked={records.length > 0 && selectedIds.length === records.length}
                      />
                    </th>
                    <th>Feed</th>
                    <th>Category</th>
                    <th>Facility</th>
                    <th>Emissions</th>
                    <th>Alerts</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {records.map((rec) => (
                    <tr 
                      key={rec.id} 
                      className={`${selectedRecord?.id === rec.id ? 'selected' : ''}`}
                      onClick={() => setSelectedRecord(rec)}
                    >
                      <td onClick={(e) => e.stopPropagation()}>
                        <input 
                          type="checkbox" 
                          checked={selectedIds.includes(rec.id)} 
                          onChange={() => handleSelectRow(rec.id)}
                        />
                      </td>
                      <td>
                        <span className={`badge scope-${rec.source_type === 'SAP' ? '1' : rec.source_type === 'UTILITY' ? '2' : '3'}`}>
                          {rec.source_type}
                        </span>
                      </td>
                      <td style={{ fontWeight: 600 }}>{rec.category}</td>
                      <td>{rec.facility_name || 'N/A'}</td>
                      <td style={{ fontFamily: 'monospace' }}>
                        {parseFloat(rec.co2e_kg).toLocaleString(undefined, {minimumFractionDigits: 1, maximumFractionDigits: 1})} kg
                      </td>
                      <td>
                        {rec.flagged_suspicious && (
                          <span className="badge warning-tag">
                            <AlertTriangle size={12} /> ANOMALY
                          </span>
                        )}
                      </td>
                      <td>
                        <button className="btn btn-secondary" style={{ padding: '0.25rem 0.5rem', fontSize: '0.75rem', display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                          <Eye size={12} /> Inspect
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <p style={{ color: 'var(--text-muted)', textAlign: 'center', padding: '3rem' }}>
                No records found matching current criteria.
              </p>
            )}
          </div>
        </div>

        {/* Right Pane: Inspector Details Pane */}
        {selectedRecord ? (
          <div className="glass-card review-detail">
            <div className="detail-header">
              <div className="detail-title">
                <span>Record Details Inspector</span>
                <span className={`badge status-${selectedRecord.status.toLowerCase()}`}>
                  {selectedRecord.status}
                </span>
              </div>
              <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>ID: {selectedRecord.id}</span>
            </div>

            {selectedRecord.flagged_suspicious && (
              <div className="suspicious-banner">
                <AlertTriangle className="suspicious-banner-icon" size={18} />
                <div>
                  <div style={{ fontWeight: 600 }}>Anomaly Detected:</div>
                  <div>{selectedRecord.suspicious_reason}</div>
                </div>
              </div>
            )}

            <div>
              <div className="detail-row">
                <span className="detail-label">Source System</span>
                <span className="detail-value">{selectedRecord.source_type}</span>
              </div>
              <div className="detail-row">
                <span className="detail-label">Facility</span>
                <span className="detail-value">{selectedRecord.facility_name || 'N/A'}</span>
              </div>
              <div className="detail-row">
                <span className="detail-label">Calculation Scope</span>
                <span className="detail-value">Scope {selectedRecord.scope}</span>
              </div>
              <div className="detail-row">
                <span className="detail-label">Carbon Footprint</span>
                <span className="detail-value highlight">
                  {parseFloat(selectedRecord.co2e_kg).toLocaleString(undefined, {minimumFractionDigits: 2})} kg CO₂e
                </span>
              </div>
            </div>

            {/* Editable Sandbox Calculator */}
            <div style={{ borderTop: '1px solid var(--border-color)', paddingTop: '1.25rem' }}>
              <h3 style={{ fontSize: '1rem', marginBottom: '1rem', fontFamily: 'var(--font-display)', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                <RefreshCw size={16} color="var(--primary)" />
                Recalculation Sandbox
              </h3>

              {sandboxMessage && (
                <div style={{ 
                  color: sandboxMessage.type === 'success' ? 'var(--success)' : 'var(--danger)',
                  fontSize: '0.8rem',
                  marginBottom: '1rem',
                  padding: '0.5rem',
                  background: 'rgba(255,255,255,0.02)',
                  borderRadius: '4px'
                }}>
                  {sandboxMessage.text}
                </div>
              )}

              <div className="form-group">
                <label className="form-label">Activity Date</label>
                <input 
                  type="date"
                  className="form-input"
                  value={editActivityDate}
                  onChange={(e) => setEditActivityDate(e.target.value)}
                />
              </div>

              {selectedRecord.source_type === 'UTILITY' && (
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem', marginBottom: '1.25rem' }}>
                  <div className="form-group" style={{ margin: 0 }}>
                    <label className="form-label">Start Date</label>
                    <input 
                      type="date"
                      className="form-input"
                      value={editStartDate}
                      onChange={(e) => setEditStartDate(e.target.value)}
                    />
                  </div>
                  <div className="form-group" style={{ margin: 0 }}>
                    <label className="form-label">End Date</label>
                    <input 
                      type="date"
                      className="form-input"
                      value={editEndDate}
                      onChange={(e) => setEditEndDate(e.target.value)}
                    />
                  </div>
                </div>
              )}

              <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '0.75rem' }}>
                <div className="form-group">
                  <label className="form-label">Raw Quantity</label>
                  <input 
                    className="form-input"
                    value={editQty}
                    onChange={(e) => setEditQty(e.target.value)}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Unit</label>
                  <input 
                    className="form-input"
                    value={editUnit}
                    onChange={(e) => setEditUnit(e.target.value)}
                  />
                </div>
              </div>

              <button 
                className="btn btn-secondary" 
                onClick={handleRecalculateSandbox}
                disabled={isRecalculating}
                style={{ width: '100%' }}
              >
                {isRecalculating ? 'Recalculating...' : 'Recalculate & Save Updates'}
              </button>
            </div>

            {/* Calculations math breakdown */}
            <div className="math-sandbox">
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.85rem', fontWeight: 600 }}>
                <Info size={14} color="var(--primary)" />
                Emission Factors Logic
              </div>
              <div className="math-formula">
                CO2e = {selectedRecord.normalized_quantity} {selectedRecord.normalized_unit} * {selectedRecord.emissions_factor} ({selectedRecord.emissions_factor_source})
              </div>
            </div>

            {/* Decisions */}
            <div className="btn-group" style={{ marginTop: '1.5rem' }}>
              <button 
                className="btn btn-primary" 
                onClick={() => handleApproveRecord(selectedRecord.id)}
                disabled={selectedRecord.status === 'APPROVED'}
                style={{ flex: 1 }}
              >
                <Check size={16} /> Approve
              </button>
              <button 
                className="btn btn-danger" 
                onClick={() => handleRejectRecord(selectedRecord.id)}
                disabled={selectedRecord.status === 'REJECTED'}
                style={{ flex: 1 }}
              >
                <X size={16} /> Reject
              </button>
            </div>
          </div>
        ) : (
          <div className="glass-card review-detail" style={{ justifyContent: 'center', alignItems: 'center', color: 'var(--text-muted)', padding: '3rem' }}>
            <Info size={36} style={{ marginBottom: '1rem' }} />
            <p>Select a record row to audit details, edit calculations, or execute sign-off decisions.</p>
          </div>
        )}
      </div>
    </div>
  );
}
