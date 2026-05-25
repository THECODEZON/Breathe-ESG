import React, { useState } from 'react';
import DashboardOverview from './components/DashboardOverview';
import DataIngestion from './components/DataIngestion';
import AnalystReview from './components/AnalystReview';
import AuditLog from './components/AuditLog';
import { 
  BarChart3, Upload, ShieldCheck, ListChecks, LogOut, Lock, User, Leaf 
} from 'lucide-react';

const BACKEND_URL = 'http://localhost:8000';

function App() {
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [loginError, setLoginError] = useState('');
  const [activeTab, setActiveTab] = useState('dashboard'); // dashboard, ingestion, review, audit

  const handleLogin = async (e) => {
    e.preventDefault();
    setLoginError('');

    try {
      const response = await fetch(`${BACKEND_URL}/api/auth/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'login', username, password })
      });

      const data = await response.json();
      if (response.ok && data.status === 'success') {
        setIsLoggedIn(true);
      } else {
        setLoginError(data.error || 'Invalid credentials');
      }
    } catch (err) {
      setLoginError('Could not connect to authentication service.');
    }
  };

  const handleLogout = () => {
    setIsLoggedIn(false);
    setUsername('');
    setPassword('');
    setActiveTab('dashboard');
  };

  // If not logged in, show the styled dark glass login card
  if (!isLoggedIn) {
    return (
      <div className="login-wrapper">
        <div className="glass-card login-card">
          <div className="login-header">
            <div className="logo-container" style={{ marginBottom: '0.5rem' }}>
              <Leaf className="logo-icon" size={32} />
              <span className="logo-text" style={{ fontSize: '1.75rem' }}>Breathe ESG</span>
            </div>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
              Audit-Ready Carbon Accounting & Ingestion Platform
            </p>
          </div>

          {loginError && (
            <div style={{ color: 'var(--danger)', fontSize: '0.85rem', textAlign: 'center', background: 'var(--danger-glow)', padding: '0.5rem', borderRadius: '4px', border: '1px solid rgba(244,63,94,0.2)' }}>
              {loginError}
            </div>
          )}

          <form onSubmit={handleLogin} style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
            <div className="form-group" style={{ margin: 0 }}>
              <label className="form-label" style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                <User size={14} /> Analyst Username
              </label>
              <input
                className="form-input"
                type="text"
                placeholder="e.g. analyst"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
              />
            </div>

            <div className="form-group" style={{ margin: 0 }}>
              <label className="form-label" style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                <Lock size={14} /> Security Password
              </label>
              <input
                className="form-input"
                type="password"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>

            <button type="submit" className="btn btn-primary" style={{ width: '100%', marginTop: '0.5rem' }}>
              Access Audit Workspace
            </button>
          </form>

          <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textAlign: 'center' }}>
            Prototype Credentials: <code style={{ color: 'var(--primary)' }}>analyst</code> / <code style={{ color: 'var(--primary)' }}>breatheesg</code>
          </p>
        </div>
      </div>
    );
  }

  // Logged In Dashboard Layout
  return (
    <div className="app-container">
      {/* Sidebar Navigation */}
      <aside className="sidebar">
        <div className="logo-container">
          <Leaf className="logo-icon" size={24} />
          <span className="logo-text">Breathe ESG</span>
        </div>

        <nav className="sidebar-nav">
          <button 
            className={`nav-item ${activeTab === 'dashboard' ? 'active' : ''}`}
            onClick={() => setActiveTab('dashboard')}
          >
            <BarChart3 className="nav-icon" />
            <span>Dashboard</span>
          </button>

          <button 
            className={`nav-item ${activeTab === 'ingestion' ? 'active' : ''}`}
            onClick={() => setActiveTab('ingestion')}
          >
            <Upload className="nav-icon" />
            <span>Data Ingestion</span>
          </button>

          <button 
            className={`nav-item ${activeTab === 'review' ? 'active' : ''}`}
            onClick={() => setActiveTab('review')}
          >
            <ListChecks className="nav-icon" />
            <span>Analyst Review</span>
          </button>

          <button 
            className={`nav-item ${activeTab === 'audit' ? 'active' : ''}`}
            onClick={() => setActiveTab('audit')}
          >
            <ShieldCheck className="nav-icon" />
            <span>Audit Ledger</span>
          </button>
        </nav>

        <div className="sidebar-footer">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div className="user-badge">
              <div className="user-avatar">A</div>
              <div className="user-info">
                <span style={{ fontWeight: 600 }}>analyst</span>
                <span className="user-role">Lead Auditor</span>
              </div>
            </div>
            <button 
              onClick={handleLogout} 
              style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-muted)' }}
              title="Logout"
            >
              <LogOut size={18} />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Workspace Frame */}
      <main className="main-content">
        {activeTab === 'dashboard' && <DashboardOverview backendUrl={BACKEND_URL} />}
        {activeTab === 'ingestion' && <DataIngestion backendUrl={BACKEND_URL} />}
        {activeTab === 'review' && <AnalystReview backendUrl={BACKEND_URL} />}
        {activeTab === 'audit' && <AuditLog backendUrl={BACKEND_URL} />}
      </main>
    </div>
  );
}

export default App;
