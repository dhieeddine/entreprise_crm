import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { authApi, extractErrorMessage, salesApi } from '../services/api';
import { Commercial, Opportunity, OpportunityStatus } from '../types';

export const OpportunityDetailPage: React.FC = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [opp, setOpp] = useState<Opportunity | null>(null);
  const [commercials, setCommercials] = useState<Commercial[]>([]);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [amount, setAmount] = useState('0');
  const [status, setStatus] = useState<OpportunityStatus>('NOUVEAU');
  const [assignedTo, setAssignedTo] = useState('');
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');

  useEffect(() => {
    if (!id) return;
    salesApi
      .get<Opportunity>(`/api/opportunities/${id}`)
      .then((res) => {
        setOpp(res.data);
        setTitle(res.data.title);
        setDescription(res.data.description);
        setAmount(String(res.data.amount));
        setStatus(res.data.status);
        setAssignedTo(res.data.assigned_to ? String(res.data.assigned_to) : '');
      })
      .catch((err) => setError(extractErrorMessage(err)));

    authApi
      .get<Commercial[]>('/api/users/commercials')
      .then((res) => setCommercials(res.data))
      .catch(() => {});
  }, [id]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!id) return;
    setError('');
    setMessage('');
    try {
      const res = await salesApi.put<Opportunity>(`/api/opportunities/${id}`, {
        title,
        description,
        amount: Number(amount),
        status,
        assigned_to: user?.role === 'ADMIN' && assignedTo ? Number(assignedTo) : undefined,
      });
      setOpp(res.data);
      setMessage('Opportunité mise à jour avec succès.');
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (!opp && !error) return <div className="page-loading">Chargement...</div>;

  return (
    <div>
      <div className="page-header">
        <h1>Opportunité #{opp?.id} — {opp?.title}</h1>
        <button className="btn btn-outline" onClick={() => navigate('/opportunities')}>Retour</button>
      </div>

      {error && <div className="error-banner">{error}</div>}
      {message && <div className="success-banner">{message}</div>}

      {opp && (
        <form className="card" onSubmit={handleSave}>
          <div className="form-grid">
            <div className="form-group">
              <label>Titre</label>
              <input className="input" value={title} onChange={(e) => setTitle(e.target.value)} required />
            </div>
            <div className="form-group">
              <label>Montant estimé (€)</label>
              <input type="number" min="0" step="0.01" className="input" value={amount} onChange={(e) => setAmount(e.target.value)} required />
            </div>
            <div className="form-group">
              <label>Statut</label>
              <select className="select" value={status} onChange={(e) => setStatus(e.target.value as OpportunityStatus)}>
                <option value="NOUVEAU">Nouveau</option>
                <option value="EN_COURS">En cours</option>
                <option value="EN_NEGOCIATION">En négociation</option>
                <option value="GAGNE">Gagné</option>
                <option value="PERDU">Perdu</option>
              </select>
            </div>
            {user?.role === 'ADMIN' && (
              <div className="form-group">
                <label>Commercial attribué</label>
                <select className="select" value={assignedTo} onChange={(e) => setAssignedTo(e.target.value)}>
                  {commercials.map((c) => (
                    <option key={c.id} value={c.id}>{c.full_name}</option>
                  ))}
                </select>
              </div>
            )}
          </div>
          <div className="form-group">
            <label>Description</label>
            <textarea className="textarea" rows={3} value={description} onChange={(e) => setDescription(e.target.value)} />
          </div>
          <p style={{ fontSize: '0.88rem', color: 'var(--muted)' }}>
            Client associé : <Link to={`/customers/${opp.customer_id}`}>Voir la fiche client #{opp.customer_id}</Link>
          </p>
          <button type="submit" className="btn btn-primary">Enregistrer</button>
        </form>
      )}
    </div>
  );
};
