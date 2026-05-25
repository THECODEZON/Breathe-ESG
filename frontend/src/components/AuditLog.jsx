import React, { useState, useEffect } from 'react';
import { Shield, Clock, User, FileText, ArrowRight } from 'lucide-react';

export default function AuditLog({ backendUrl }) {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [actionFilter, setActionFilter] = useState('ALL'); // ALL, UPDATE, APPROVE, REJECT

  const fetchLogs = () => {
    setLoading(true);
    fetch(`${backendUrl}/api/audit-log/`)
      .then(res => res.json())
      .then(data => {
        setLogs(data);
        setLoading(false);
      })
      .catch(err => {
        console.error("Error loading audit log:", err);
        setLoading(false);
      });
  };

  useEffect(() => {
    fetchLogs();
  }, [backendUrl]);

  const filteredLogs = logs.filter(log => {
    if (actionFilter === 'ALL') return true;
    return log.action === actionFilter;
  });

  const getActionClass = (action) => {
    switch (action) {
      case 'UPDATE':
        return 'update';
      case 'APPROVE':
        return 'approve';
      case 'REJECT':
        return 'reject';
      case 'CREATE':
        return 'create';
      default:
        return '';
    }
  };

  const renderChanges = (changes) => {
    if (!changes || Object.keys(changes).length === 0) return null;
    return (
      <div className="audit-changes">
        {Object.entries(changes).map(([field, delta]) => {
          // delta can be { old: X, new: Y } or value
          const oldVal = delta && typeof delta === 'object' && 'old' in delta ? delta.old : null;
          const newVal = delta && typeof delta === 'object' && 'new' in delta ? delta.new : delta;
          
          return (
            <div key={field} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.25rem' }}>
              <span style={{ fontWeight: 600, color: 'var(--text-secondary)' }}>{field}:</span>
              {oldVal !== null && (
                <span className="diff-remove" style={{ textDecoration: 'line-through' }}>{String(oldVal)}</span>
              )}
              {oldVal !== null && <ArrowRight size={12} color="var(--text-muted)" />}
              <span className="diff-add">{String(newVal)}</span>
            </div>
          );
        })}
      </div>
    );
  };

  return (
    <div>
      <div className="header-wrapper">
        <div>
          <h1 className="page-title">Compliance Audit Ledger</h1>
          <p className="page-subtitle">Historical log of calculations, updates, and sign-offs for SOC2 and ESG disclosures</p>
        </div>
      </div>

      <div className="filter-bar">
        <div className="filter-group">
          <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
            <Shield size={16} /> Filter Actions:
          </span>
          <div className="tab-group">
            <button className={`tab-btn ${actionFilter === 'ALL' ? 'active' : ''}`} onClick={() => setActionFilter('ALL')}>All Actions</button>
            <button className={`tab-btn ${actionFilter === 'UPDATE' ? 'active' : ''}`} onClick={() => setActionFilter('UPDATE')}>Updates</button>
            <button className={`tab-btn ${actionFilter === 'APPROVE' ? 'active' : ''}`} onClick={() => setActionFilter('APPROVE')}>Approvals</button>
            <button className={`tab-btn ${actionFilter === 'REJECT' ? 'active' : ''}`} onClick={() => setActionFilter('REJECT')}>Rejections</button>
          </div>
        </div>
        <button className="btn btn-secondary" onClick={fetchLogs} style={{ height: '36px' }}>
          Refresh Ledger
        </button>
      </div>

      <div className="glass-card" style={{ padding: '2rem' }}>
        {loading ? (
          <p style={{ color: 'var(--text-secondary)', textAlign: 'center' }}>Loading ledger entries...</p>
        ) : filteredLogs.length > 0 ? (
          <div className="audit-list">
            {filteredLogs.map((log) => (
              <div className="audit-item" key={log.id}>
                <div className="audit-timeline">
                  <div className={`audit-dot ${getActionClass(log.action)}`} />
                  <div className="audit-line" />
                </div>
                
                <div className="audit-card">
                  <div className="audit-header">
                    <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                      <span className="badge" style={{ 
                        backgroundColor: log.action === 'APPROVE' ? 'rgba(16, 185, 129, 0.1)' : 
                                         log.action === 'REJECT' ? 'rgba(244, 63, 94, 0.1)' : 
                                         log.action === 'UPDATE' ? 'rgba(14, 165, 233, 0.1)' : 'rgba(255,255,255,0.05)',
                        color: log.action === 'APPROVE' ? 'var(--success)' : 
                               log.action === 'REJECT' ? 'var(--danger)' : 
                               log.action === 'UPDATE' ? 'var(--accent-blue)' : 'var(--text-primary)',
                        border: '1px solid rgba(255,255,255,0.1)'
                      }}>
                        {log.action}
                      </span>
                      <span style={{ fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
                        Record ID: <span style={{ fontFamily: 'monospace' }}>#{log.record}</span>
                      </span>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                      <span style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                        <User size={12} /> analyst
                      </span>
                      <span style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                        <Clock size={12} /> {new Date(log.timestamp).toLocaleString()}
                      </span>
                    </div>
                  </div>

                  <p style={{ marginTop: '0.5rem', fontSize: '0.9rem', color: 'var(--text-primary)' }}>
                    {log.action === 'APPROVE' && 'Emissions record was reviewed and formally signed off for compliance reporting.'}
                    {log.action === 'REJECT' && 'Emissions record was reviewed and flagged as rejected / discarded.'}
                    {log.action === 'UPDATE' && 'Record fields were manually adjusted, triggering an automatic recalculation of emissions values.'}
                    {log.action === 'CREATE' && 'New record ingested and calculated via automated pipelines.'}
                  </p>

                  {renderChanges(log.changes)}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p style={{ color: 'var(--text-muted)', textAlign: 'center', padding: '2rem 0' }}>
            No audit events match the active filter.
          </p>
        )}
      </div>
    </div>
  );
}
