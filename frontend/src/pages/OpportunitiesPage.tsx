import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Plus } from 'lucide-react';
import { customerApi, extractErrorMessage, salesApi } from '../services/api';
import { Customer, Opportunity, OpportunityStatus } from '../types';

export const OpportunitiesPage: React.FC = () => {
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [statusFilter, setStatusFilter] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [customerId, setCustomerId] = useState('');
  const [amount, setAmount] = useState('5000');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const loadData = () => {
    setLoading(true);
    const params: Record<string, string> = {};
    if (statusFilter) params.status = statusFilter;

    Promise.all([
      salesApi.get<Opportunity[]>('/api/opportunities', { params }),
      customerApi.get<Customer[]>('/api/customers'),
    ])
      .then(([oppRes, custRes]) => {
        setOpportunities(oppRes.data);
        setCustomers(custRes.data);
        if (!customerId && custRes.data.length > 0) {
          setCustomerId(String(custRes.data[0].id));
        }
        setError('');
      })
      .catch((err) => setError(extractErrorMessage(err)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, [statusFilter]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await salesApi.post('/api/opportunities', {
        title,
        description,
        customer_id: Number(customerId),
        amount: Number(amount),
      });
      setTitle('');
      setDescription('');
      setShowForm(false);
      loadData();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleStatusChange = async (id: number, status: OpportunityStatus) => {
    try {
      const res = await salesApi.patch<Opportunity>(`/api/opportunities/${id}/status`, { status });
      setOpportunities((prev) => prev.map((o) => (o.id === id ? res.data : o)));
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm('Supprimer cette opportunité ?')) return;
    try {
      await salesApi.delete(`/api/opportunities/${id}`);
      setOpportunities((prev) => prev.filter((o) => o.id !== id));
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const customerName = (cid: number) => {
    const found = customers.find((c) => c.id === cid);
    return found ? `${found.company}` : `Client #${cid}`;
  };

  return (
    <div>
      <div className="page-header">
        <h1>Opportunités commerciales</h1>
        <button className="btn btn-primary" onClick={() => setShowForm((v) => !v)}>
          <Plus size={18} /> Nouvelle opportunité
        </button>
      </div>

      {error && <div className="error-banner">{error}</div>}

      {showForm && (
        <form className="card" style={{ marginBottom: '1.25rem' }} onSubmit={handleCreate}>
          <h2 style={{ marginTop: 0, fontSize: '1.05rem' }}>Créer une opportunité</h2>
          <div className="form-grid">
            <div className="form-group">
              <label>Titre *</label>
              <input className="input" value={title} onChange={(e) => setTitle(e.target.value)} required />
            </div>
            <div className="form-group">
              <label>Client associé *</label>
              <select className="select" value={customerId} onChange={(e) => setCustomerId(e.target.value)} required>
                {customers.map((c) => (
                  <option key={c.id} value={c.id}>{c.company} ({c.first_name} {c.last_name})</option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label>Montant estimé (€) *</label>
              <input type="number" min="0" step="0.01" className="input" value={amount} onChange={(e) => setAmount(e.target.value)} required />
            </div>
            <div className="form-group">
              <label>Description</label>
              <input className="input" value={description} onChange={(e) => setDescription(e.target.value)} />
            </div>
          </div>
          <button type="submit" className="btn btn-primary">Créer</button>
        </form>
      )}

      <div className="card">
        <div className="toolbar">
          <select className="select" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">Tous les statuts</option>
            <option value="NOUVEAU">Nouveau</option>
            <option value="EN_COURS">En cours</option>
            <option value="EN_NEGOCIATION">En négociation</option>
            <option value="GAGNE">Gagné</option>
            <option value="PERDU">Perdu</option>
          </select>
        </div>

        {loading ? (
          <div className="page-loading">Chargement des opportunités...</div>
        ) : opportunities.length === 0 ? (
          <p style={{ color: 'var(--muted)' }}>Aucune opportunité enregistrée.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Titre</th>
                  <th>Client</th>
                  <th>Montant</th>
                  <th>Statut</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {opportunities.map((o) => (
                  <tr key={o.id}>
                    <td><Link to={`/opportunities/${o.id}`}><strong>{o.title}</strong></Link></td>
                    <td><Link to={`/customers/${o.customer_id}`}>{customerName(o.customer_id)}</Link></td>
                    <td>{o.amount.toLocaleString('fr-FR')} €</td>
                    <td>
                      <select
                        className="select"
                        value={o.status}
                        onChange={(e) => handleStatusChange(o.id, e.target.value as OpportunityStatus)}
                      >
                        <option value="NOUVEAU">Nouveau</option>
                        <option value="EN_COURS">En cours</option>
                        <option value="EN_NEGOCIATION">En négociation</option>
                        <option value="GAGNE">Gagné</option>
                        <option value="PERDU">Perdu</option>
                      </select>
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: '0.5rem' }}>
                        <Link to={`/opportunities/${o.id}`} className="btn btn-outline btn-sm">Détail</Link>
                        <button className="btn btn-danger btn-sm" onClick={() => handleDelete(o.id)}>Supprimer</button>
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
