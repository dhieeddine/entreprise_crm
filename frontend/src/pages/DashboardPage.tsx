import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { customerApi, extractErrorMessage, notificationApi, salesApi } from '../services/api';
import { CustomerStats, NotificationItem, Opportunity, SalesStats } from '../types';

const STATUS_LABELS: Record<string, { label: string; color: string }> = {
  NOUVEAU: { label: 'Nouveau', color: '#3b82f6' },
  EN_COURS: { label: 'En cours', color: '#f59e0b' },
  EN_NEGOCIATION: { label: 'En négociation', color: '#8b5cf6' },
  GAGNE: { label: 'Gagné', color: '#16a34a' },
  PERDU: { label: 'Perdu', color: '#dc2626' },
};

export const DashboardPage: React.FC = () => {
  const [customerStats, setCustomerStats] = useState<CustomerStats | null>(null);
  const [salesStats, setSalesStats] = useState<SalesStats | null>(null);
  const [recentOpps, setRecentOpps] = useState<Opportunity[]>([]);
  const [recentNotifs, setRecentNotifs] = useState<NotificationItem[]>([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      customerApi.get<CustomerStats>('/api/customers/stats'),
      salesApi.get<SalesStats>('/api/opportunities/stats'),
      salesApi.get<Opportunity[]>('/api/opportunities'),
      notificationApi.get<NotificationItem[]>('/api/notifications?limit=5'),
    ])
      .then(([custRes, salesRes, oppsRes, notifRes]) => {
        setCustomerStats(custRes.data);
        setSalesStats(salesRes.data);
        setRecentOpps(oppsRes.data.slice(0, 5));
        setRecentNotifs(notifRes.data);
      })
      .catch((err) => setError(extractErrorMessage(err, 'Erreur lors du chargement du tableau de bord.')))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="page-loading">Chargement des indicateurs réels...</div>;

  const totalOpps = salesStats?.total_opportunities || 0;

  return (
    <div>
      <div className="page-header">
        <h1>Tableau de bord</h1>
        <div className="toolbar" style={{ marginBottom: 0 }}>
          <Link to="/customers/new" className="btn btn-primary btn-sm">+ Nouveau client</Link>
          <Link to="/opportunities" className="btn btn-outline btn-sm">Voir les opportunités</Link>
        </div>
      </div>

      {error && <div className="error-banner">{error}</div>}

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-label">Total clients</div>
          <div className="stat-value">{customerStats?.total_customers ?? 0}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Total opportunités</div>
          <div className="stat-value">{totalOpps}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Opportunités gagnées</div>
          <div className="stat-value" style={{ color: 'var(--success)' }}>{salesStats?.won_opportunities ?? 0}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Opportunités perdues</div>
          <div className="stat-value" style={{ color: 'var(--danger)' }}>{salesStats?.lost_opportunities ?? 0}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Chiffre d&apos;affaires estimé</div>
          <div className="stat-value">{(salesStats?.estimated_revenue ?? 0).toLocaleString('fr-FR')} €</div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <h2 style={{ marginTop: 0, fontSize: '1.1rem' }}>Répartition des opportunités par statut</h2>
          {Object.entries(STATUS_LABELS).map(([key, meta]) => {
            const count = salesStats?.by_status?.[key] ?? 0;
            const pct = totalOpps > 0 ? Math.round((count / totalOpps) * 100) : 0;
            return (
              <div className="bar-row" key={key}>
                <div className="bar-label">{meta.label}</div>
                <div className="bar-track">
                  <div className="bar-fill" style={{ width: `${pct}%`, background: meta.color }} />
                </div>
                <div className="bar-count">{count}</div>
              </div>
            );
          })}
        </div>

        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
            <h2 style={{ margin: 0, fontSize: '1.1rem' }}>Notifications récentes</h2>
            <Link to="/notifications" style={{ fontSize: '0.85rem' }}>Tout voir</Link>
          </div>
          {recentNotifs.length === 0 ? (
            <p style={{ color: 'var(--muted)' }}>Aucune notification enregistrée.</p>
          ) : (
            <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
              {recentNotifs.map((n) => (
                <li key={n.id} style={{ padding: '0.55rem 0', borderBottom: '1px solid var(--border)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: '0.5rem' }}>
                    <strong>{n.title}</strong>
                    {!n.is_read && <span className="badge badge-info">Nouveau</span>}
                  </div>
                  <div style={{ fontSize: '0.86rem', color: 'var(--muted)' }}>{n.message}</div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div className="card" style={{ marginTop: '1.25rem' }}>
        <h2 style={{ marginTop: 0, fontSize: '1.1rem' }}>Activité commerciale récente</h2>
        {recentOpps.length === 0 ? (
          <p style={{ color: 'var(--muted)' }}>Aucune opportunité récente.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Opportunité</th>
                  <th>Montant</th>
                  <th>Statut</th>
                  <th>Date</th>
                </tr>
              </thead>
              <tbody>
                {recentOpps.map((o) => (
                  <tr key={o.id}>
                    <td><Link to={`/opportunities/${o.id}`}>{o.title}</Link></td>
                    <td>{o.amount.toLocaleString('fr-FR')} €</td>
                    <td><span className="badge badge-info">{STATUS_LABELS[o.status]?.label ?? o.status}</span></td>
                    <td>{new Date(o.created_at).toLocaleDateString('fr-FR')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
