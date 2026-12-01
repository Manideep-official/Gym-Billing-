import React, { useState, useEffect, useCallback } from 'react';
import {
  RefreshCw, Search, CheckCircle, XCircle, Clock, Building2,
  MapPin, IndianRupee, Users, Edit3, Check, X
} from 'lucide-react';

export default function App() {
  const [requests, setRequests] = useState([]);
  const [summary, setSummary] = useState({
    totalClients: 0,
    pendingCount: 0,
    approvedCount: 0,
    rejectedCount: 0,
    collectedRevenue: 0,
    pendingRevenue: 0,
    availableMonths: []
  });
  const [selectedMonth, setSelectedMonth] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(false);
  const [editingClient, setEditingClient] = useState(null);
  const [editPrice, setEditPrice] = useState('');

  const fetchRequests = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        month: selectedMonth,
        status: statusFilter,
        search
      });
      const res = await fetch(`/api/admin/requests?${params.toString()}`);
      if (res.ok) {
        const data = await res.json();
        setRequests(data.requests || []);
        if (data.summary) setSummary(data.summary);
      }
    } catch (err) {
      console.error('Failed to load billing requests:', err);
    } finally {
      setLoading(false);
    }
  }, [selectedMonth, statusFilter, search]);

  useEffect(() => {
    fetchRequests();
    const timer = setInterval(fetchRequests, 10000);
    return () => clearInterval(timer);
  }, [fetchRequests]);

  const handleAction = async (id, action) => {
    try {
      const res = await fetch(`/api/admin/requests/${id}/${action}`, { method: 'POST' });
      if (res.ok) {
        fetchRequests();
      }
    } catch (err) {
      console.error(`Failed to ${action} request:`, err);
    }
  };

  const handleSavePrice = async (customerId) => {
    try {
      const res = await fetch(`/api/admin/clients/${encodeURIComponent(customerId)}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ price: Number(editPrice || 0) })
      });
      if (res.ok) {
        setEditingClient(null);
        fetchRequests();
      }
    } catch (err) {
      console.error('Failed to update price:', err);
    }
  };

  return (
    <div className="container">
      {/* Header */}
      <div className="header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
          <div
            style={{
              background: '#000000',
              borderRadius: '0.65rem',
              padding: '0.3rem 0.55rem',
              border: '1px solid var(--border-color)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}
          >
            <img
              src="/octoide-banner.jpg"
              alt="Octoide Solutions"
              style={{ height: '54px', width: 'auto', objectFit: 'contain', display: 'block' }}
            />
          </div>
          <div>
            <span style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--accent-primary)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>
              Octoide Solutions
            </span>
            <h1 style={{ fontSize: '1.65rem', fontWeight: 800, marginTop: '0.15rem' }}>
              Monthly Billing &amp; Access Dashboard
            </h1>
            <p style={{ fontSize: '0.88rem', color: 'var(--text-muted)' }}>
              Approve or pause monthly gym subscriptions in real time.
            </p>
          </div>
        </div>

        <button className="btn" onClick={fetchRequests} disabled={loading}>
          <RefreshCw size={15} /> {loading ? 'Refreshing...' : 'Refresh'}
        </button>
      </div>

      {/* Summary Stats */}
      <div className="stats-grid">
        <div className="card">
          <div className="stat-label"><Users size={13} style={{ verticalAlign: 'middle' }} /> Registered Gyms</div>
          <div className="stat-value">{summary.totalClients}</div>
        </div>
        <div className="card">
          <div className="stat-label"><Clock size={13} style={{ verticalAlign: 'middle', color: 'var(--accent-warning)' }} /> Pending Approval</div>
          <div className="stat-value" style={{ color: 'var(--accent-warning)' }}>{summary.pendingCount}</div>
        </div>
        <div className="card">
          <div className="stat-label"><CheckCircle size={13} style={{ verticalAlign: 'middle', color: 'var(--accent-success)' }} /> Approved</div>
          <div className="stat-value" style={{ color: 'var(--accent-success)' }}>{summary.approvedCount}</div>
        </div>
        <div className="card">
          <div className="stat-label"><IndianRupee size={13} style={{ verticalAlign: 'middle' }} /> Collected Revenue</div>
          <div className="stat-value">₹{Number(summary.collectedRevenue || 0).toLocaleString('en-IN')}</div>
        </div>
      </div>

      {/* Filters */}
      <div className="card" style={{ marginBottom: '1.25rem', display: 'flex', flexWrap: 'wrap', gap: '0.75rem', alignItems: 'center', justifyContent: 'space-between' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flex: '1 1 260px' }}>
          <Search size={16} style={{ color: 'var(--text-muted)' }} />
          <input
            className="input"
            style={{ width: '100%' }}
            placeholder="Search by ID, Gym Name, or Location..."
            value={search}
            onChange={e => setSearch(e.target.value)}
          />
        </div>

        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', alignItems: 'center' }}>
          <select className="select" value={selectedMonth} onChange={e => setSelectedMonth(e.target.value)}>
            <option value="ALL">All Months</option>
            {(summary.availableMonths || []).map(m => (
              <option key={m} value={m}>{m}</option>
            ))}
          </select>

          {['ALL', 'PENDING', 'APPROVED', 'REJECTED'].map(st => (
            <button
              key={st}
              className={`btn ${statusFilter === st ? 'btn-primary' : ''}`}
              onClick={() => setStatusFilter(st)}
            >
              {st === 'ALL' ? 'All' : st === 'PENDING' ? 'Pending' : st === 'APPROVED' ? 'Approved' : 'Paused'}
            </button>
          ))}
        </div>
      </div>

      {/* Requests Table */}
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Customer ID</th>
                <th>Gym Name</th>
                <th>Location</th>
                <th>Monthly Price</th>
                <th>Month</th>
                <th>Last Request</th>
                <th>Status</th>
                <th style={{ textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {requests.length === 0 ? (
                <tr>
                  <td colSpan="8" style={{ textAlign: 'center', padding: '2.5rem', color: 'var(--text-muted)' }}>
                    No monthly billing requests found yet.
                  </td>
                </tr>
              ) : (
                requests.map(req => (
                  <tr key={req.id}>
                    <td style={{ fontWeight: 700, fontFamily: 'monospace' }}>{req.customerId}</td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', fontWeight: 700 }}>
                        <Building2 size={15} style={{ color: 'var(--accent-primary)' }} />
                        {req.gymName}
                      </div>
                      {req.phone && (
                        <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>{req.phone}</div>
                      )}
                    </td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', color: 'var(--text-muted)' }}>
                        <MapPin size={14} />
                        {req.location || '—'}
                      </div>
                    </td>
                    <td>
                      {editingClient === req.customerId ? (
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
                          <input
                            type="number"
                            className="input"
                            style={{ width: '90px', padding: '0.25rem 0.45rem' }}
                            value={editPrice}
                            onChange={e => setEditPrice(e.target.value)}
                          />
                          <button className="btn btn-success" style={{ padding: '0.25rem 0.45rem' }} onClick={() => handleSavePrice(req.customerId)}>
                            <Check size={13} />
                          </button>
                          <button className="btn" style={{ padding: '0.25rem 0.45rem' }} onClick={() => setEditingClient(null)}>
                            <X size={13} />
                          </button>
                        </div>
                      ) : (
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontWeight: 700 }}>
                          ₹{Number(req.price || 0).toLocaleString('en-IN')}
                          <button
                            className="btn"
                            style={{ padding: '0.2rem 0.4rem' }}
                            title="Edit Price"
                            onClick={() => {
                              setEditingClient(req.customerId);
                              setEditPrice(String(req.price || 0));
                            }}
                          >
                            <Edit3 size={12} />
                          </button>
                        </div>
                      )}
                    </td>
                    <td style={{ fontWeight: 600 }}>{req.billingMonth}</td>
                    <td style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                      {req.lastPingAt ? new Date(req.lastPingAt).toLocaleString() : '—'}
                      <div>({req.requestCount} checks)</div>
                    </td>
                    <td>
                      {req.status === 'APPROVED' && (
                        <span className="badge badge-approved"><CheckCircle size={12} /> Approved</span>
                      )}
                      {req.status === 'PENDING' && (
                        <span className="badge badge-pending"><Clock size={12} /> Pending</span>
                      )}
                      {req.status === 'REJECTED' && (
                        <span className="badge badge-rejected"><XCircle size={12} /> Paused</span>
                      )}
                    </td>
                    <td style={{ textAlign: 'right' }}>
                      <div style={{ display: 'inline-flex', gap: '0.4rem' }}>
                        {req.status !== 'APPROVED' && (
                          <button className="btn btn-success" onClick={() => handleAction(req.id, 'approve')}>
                            <CheckCircle size={14} /> Approve
                          </button>
                        )}
                        {req.status !== 'REJECTED' && (
                          <button className="btn btn-danger-outline" onClick={() => handleAction(req.id, 'reject')}>
                            <XCircle size={14} /> Pause
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
