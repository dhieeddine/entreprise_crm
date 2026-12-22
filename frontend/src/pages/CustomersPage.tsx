import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Plus, Search } from 'lucide-react';
import { customerApi, extractErrorMessage } from '../services/api';
import { Customer, CustomerStatus } from '../types';

export const CustomersPage: React.FC = () => {
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [query, setQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const loadCustomers = () => {
    setLoading(true);
    const params: Record<string, string> = {};
    if (query.trim()) params.q = query.trim();
    if (statusFilter) params.status = statusFilter;

    customerApi
      .get<Customer[]>('/api/customers', { params })
      .then((res) => {
        setCustomers(res.data);
        setError('');
      })
      .catch((err) => setError(extractErrorMessage(err)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadCustomers();
  }, [statusFilter]);

  const handleDelete = async (id: number, company: string) => {
    if (!window.confirm(`Supprimer le client « ${company} » ?`)) return;
    try {
      await customerApi.delete(`/api/customers/${id}`);
      setCustomers((prev) => prev.filter((c) => c.id !== id));
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const statusBadge = (st: CustomerStatus) => {
    if (st === 'ACTIF') return 'badge-success';
    if (st === 'PROSPECT') return 'badge-info';
    return 'badge-muted';
  };

  return (
    <div>
      <div className="page-header">
        <h1>Clients</h1>
        <Link to="/customers/new" className="btn btn-primary">
          <Plus size={18} /> Ajouter un client
        </Link>
      </div>

      {error && <div className="error-banner">{error}</div>}

      <div className="card">
        <div className="toolbar">
          <input
            className="input"
            placeholder="Rechercher (nom, entreprise, e-mail, ville)..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && loadCustomers()}
            style={{ minWidth: '260px', flex: 1 }}
          />
          <select className="select" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">Tous les statuts</option>
            <option value="ACTIF">Actif</option>
            <option value="PROSPECT">Prospect</option>
            <option value="INACTIF">Inactif</option>
          </select>
          <button className="btn btn-outline" onClick={loadCustomers}>
            <Search size={16} /> Rechercher
          </button>
        </div>

        {loading ? (
          <div className="page-loading">Chargement des clients...</div>
        ) : customers.length === 0 ? (
          <p style={{ color: 'var(--muted)' }}>Aucun client trouvé.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Client</th>
                  <th>Entreprise</th>
                  <th>E-mail</th>
                  <th>Ville</th>
                  <th>Statut</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {customers.map((c) => (
                  <tr key={c.id}>
                    <td>
                      <Link to={`/customers/${c.id}`}>
                        <strong>{c.first_name} {c.last_name}</strong>
                      </Link>
                    </td>
                    <td>{c.company}</td>
                    <td>{c.email}</td>
                    <td>{c.city || '—'}</td>
                    <td><span className={`badge ${statusBadge(c.status)}`}>{c.status}</span></td>
                    <td>
                      <div style={{ display: 'flex', gap: '0.5rem' }}>
                        <Link to={`/customers/${c.id}`} className="btn btn-outline btn-sm">Fiche</Link>
                        <Link to={`/customers/${c.id}/edit`} className="btn btn-outline btn-sm">Modifier</Link>
                        <button className="btn btn-danger btn-sm" onClick={() => handleDelete(c.id, c.company)}>
                          Supprimer
                        </button>
                      </div>
                    </td>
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
