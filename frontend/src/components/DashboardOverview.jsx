import React, { useState, useEffect } from 'react';
import { 
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, 
  PieChart, Pie, Cell, Legend 
} from 'recharts';
import { 
  Activity, Zap, Plane, AlertTriangle, Building, TrendingUp, CheckCircle 
} from 'lucide-react';

const COLORS = ['#10b981', '#0ea5e9', '#8b5cf6', '#f59e0b', '#ec4899'];

export default function DashboardOverview({ backendUrl }) {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetch(`${backendUrl}/api/dashboard/`)
      .then(res => {
        if (!res.ok) throw new Error("Failed to load dashboard statistics");
        return res.json();
      })
      .then(data => {
        setStats(data);
        setLoading(false);
      })
      .catch(err => {
        setError(err.message);
        setLoading(false);
      });
  }, [backendUrl]);

  if (loading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '300px' }}>
        <p style={{ color: 'var(--text-secondary)' }}>Loading ESG metrics...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="glass-card" style={{ borderLeft: '3px solid var(--danger)', padding: '1.5rem' }}>
        <p style={{ color: 'var(--danger)' }}>Error: {error}</p>
        <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: '0.5rem' }}>
          Please make sure the Django backend server is running on {backendUrl} and migrations are applied.
        </p>
      </div>
    );
  }

  const { total_co2e_kg, scope_breakdown, status_breakdown, categories, facilities, monthly_trend } = stats;

  const scopeData = [
    { name: 'Scope 1 - Direct', value: scope_breakdown.scope1 },
    { name: 'Scope 2 - Grid', value: scope_breakdown.scope2 },
    { name: 'Scope 3 - Travel/Proc', value: scope_breakdown.scope3 }
  ].filter(d => d.value > 0);

  return (
    <div>
      <div className="header-wrapper">
        <div>
          <h1 className="page-title">Sustainability Analytics</h1>
          <p className="page-subtitle">Organization Scope 1, 2 & 3 Carbon Footprint Performance</p>
        </div>
        <div className="glass-card" style={{ padding: '0.5rem 1rem', display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
          <Activity size={16} color="var(--primary)" />
          <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Live Audit Ledger</span>
        </div>
      </div>

      {/* KPI Cards Grid */}
      <div className="kpi-grid">
        <div className="glass-card kpi-card">
          <div className="kpi-header">
            <span>Total Carbon Footprint</span>
            <div className="kpi-icon-wrapper" style={{ color: 'var(--primary)', background: 'rgba(16,185,129,0.06)' }}>
              <TrendingUp size={20} />
            </div>
          </div>
          <div className="kpi-value">
            {(total_co2e_kg / 1000).toFixed(2)}
            <span className="kpi-unit">MT CO₂e</span>
          </div>
          <div className="kpi-footer">
            Total emissions normalized to Metric Tons
          </div>
        </div>

        <div className="glass-card kpi-card">
          <div className="kpi-header">
            <span>Scope 1 (Direct)</span>
            <div className="kpi-icon-wrapper scope1">
              <Zap size={18} />
            </div>
          </div>
          <div className="kpi-value">
            {(scope_breakdown.scope1 / 1000).toFixed(2)}
            <span className="kpi-unit">MT</span>
          </div>
          <div className="kpi-footer">
            Boilers, generators & owned vehicles
          </div>
        </div>

        <div className="glass-card kpi-card">
          <div className="kpi-header">
            <span>Scope 2 (Electricity)</span>
            <div className="kpi-icon-wrapper scope2">
              <Building size={18} />
            </div>
          </div>
          <div className="kpi-value">
            {(scope_breakdown.scope2 / 1000).toFixed(2)}
            <span className="kpi-unit">MT</span>
          </div>
          <div className="kpi-footer">
            Prorated purchased electrical grid
          </div>
        </div>

        <div className="glass-card kpi-card">
          <div className="kpi-header">
            <span>Scope 3 (Supply Chain)</span>
            <div className="kpi-icon-wrapper scope3">
              <Plane size={18} />
            </div>
          </div>
          <div className="kpi-value">
            {(scope_breakdown.scope3 / 1000).toFixed(2)}
            <span className="kpi-unit">MT</span>
          </div>
          <div className="kpi-footer">
            Flights, hotels, taxi & materials
          </div>
        </div>
      </div>

      {/* Second KPI row for validation status */}
      <div className="kpi-grid" style={{ marginBottom: '2.5rem' }}>
        <div className="glass-card kpi-card" style={{ flexDirection: 'row', alignItems: 'center', gap: '1.25rem' }}>
          <div className="kpi-icon-wrapper warning" style={{ width: '48px', height: '48px' }}>
            <AlertTriangle size={24} />
          </div>
          <div>
            <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Flagged Anomalies</div>
            <div style={{ fontSize: '1.5rem', fontWeight: 600, color: 'var(--danger)' }}>
              {status_breakdown.suspicious}
            </div>
          </div>
        </div>

        <div className="glass-card kpi-card" style={{ flexDirection: 'row', alignItems: 'center', gap: '1.25rem' }}>
          <div className="kpi-icon-wrapper" style={{ width: '48px', height: '48px', color: 'var(--warning)', background: 'rgba(245,158,11,0.06)' }}>
            <Activity size={24} />
          </div>
          <div>
            <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Pending Auditor Sign-Off</div>
            <div style={{ fontSize: '1.5rem', fontWeight: 600, color: 'var(--warning)' }}>
              {status_breakdown.pending}
            </div>
          </div>
        </div>

        <div className="glass-card kpi-card" style={{ flexDirection: 'row', alignItems: 'center', gap: '1.25rem' }}>
          <div className="kpi-icon-wrapper" style={{ width: '48px', height: '48px', color: 'var(--success)', background: 'rgba(16,185,129,0.06)' }}>
            <CheckCircle size={24} />
          </div>
          <div>
            <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Approved & Locked</div>
            <div style={{ fontSize: '1.5rem', fontWeight: 600, color: 'var(--success)' }}>
              {status_breakdown.approved}
            </div>
          </div>
        </div>
      </div>

      {/* Recharts trend graphs */}
      <div className="charts-grid">
        <div className="glass-card chart-card">
          <h2 className="chart-title">
            <TrendingUp size={18} color="var(--primary)" />
            Monthly Emissions Trend (kg CO₂e)
          </h2>
          <div style={{ flexGrow: 1, width: '100%', height: '300px' }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={monthly_trend} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                <XAxis dataKey="month" stroke="var(--text-muted)" fontSize={11} tickLine={false} />
                <YAxis stroke="var(--text-muted)" fontSize={11} tickLine={false} />
                <Tooltip 
                  contentStyle={{ backgroundColor: 'var(--bg-secondary)', borderColor: 'var(--border-color)', borderRadius: '6px' }}
                  labelStyle={{ color: 'var(--text-primary)', fontWeight: 600 }}
                  itemStyle={{ color: 'var(--primary)' }}
                />
                <Bar dataKey="co2e" fill="var(--primary)" radius={[4, 4, 0, 0]} maxBarSize={45} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-card chart-card">
          <h2 className="chart-title">
            <Building size={18} color="var(--accent-purple)" />
            Carbon by Scope
          </h2>
          <div style={{ flexGrow: 1, width: '100%', height: '300px', display: 'flex', flexDirection: 'column', justifyItems: 'center', justifyContent: 'center' }}>
            {scopeData.length > 0 ? (
              <ResponsiveContainer width="100%" height={220}>
                <PieChart>
                  <Pie
                    data={scopeData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={80}
                    paddingAngle={5}
                    dataKey="value"
                  >
                    {scopeData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip 
                    contentStyle={{ backgroundColor: 'var(--bg-secondary)', borderColor: 'var(--border-color)', borderRadius: '6px' }}
                    itemStyle={{ color: 'var(--text-primary)' }}
                  />
                  <Legend 
                    verticalAlign="bottom" 
                    iconSize={10} 
                    iconType="circle"
                    wrapperStyle={{ fontSize: '11px', color: 'var(--text-secondary)' }}
                  />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <p style={{ color: 'var(--text-muted)', textAlign: 'center' }}>No scope data available</p>
            )}
          </div>
        </div>
      </div>
      
      {/* Category breakdown table */}
      <div className="glass-card" style={{ marginBottom: '2.5rem' }}>
        <h2 className="chart-title">
          <Zap size={18} color="var(--primary)" />
          Emissions Intensity by Resource Category
        </h2>
        <div className="table-wrapper">
          <table className="custom-table">
            <thead>
              <tr>
                <th>ESG Material Category</th>
                <th>Scope Classification</th>
                <th>Total Ingested Emissions</th>
                <th>Audited Status</th>
              </tr>
            </thead>
            <tbody>
              {categories.map((cat, index) => {
                let scopeLabel = "Scope 3";
                let scopeClass = "scope-3";
                if (cat.category.toLowerCase().includes("electricity")) {
                  scopeLabel = "Scope 2";
                  scopeClass = "scope-2";
                } else if (cat.category.toLowerCase().includes("combustion") || cat.category.toLowerCase().includes("diesel") || cat.category.toLowerCase().includes("gasoline")) {
                  scopeLabel = "Scope 1";
                  scopeClass = "scope-1";
                }
                return (
                  <tr key={index}>
                    <td style={{ fontWeight: 600 }}>{cat.category}</td>
                    <td>
                      <span className={`badge ${scopeClass}`}>{scopeLabel}</span>
                    </td>
                    <td style={{ fontFamily: 'monospace' }}>{cat.co2e.toLocaleString()} kg CO₂e</td>
                    <td>
                      <span className="badge status-approved" style={{ padding: '0.2rem 0.5rem', fontSize: '0.7rem' }}>
                        Auditable
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
