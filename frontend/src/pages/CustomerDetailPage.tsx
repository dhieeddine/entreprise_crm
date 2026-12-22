import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { customerApi, extractErrorMessage } from '../services/api';
import { CustomerDetail } from '../types';

export const CustomerDetailPage: React.FC = () => {
  const { id } = useParams();
  const [customer, setCustomer] = useState<CustomerDetail | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    customerApi
      .get<CustomerDetail>(`/api/customers/${id}`)
      .then((res) => setCustomer(res.data))
      .catch((err) => setError(extractErrorMessage(err)))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return <div className="page-loading">Chargement de la fiche client...</div>;
  if (error) return <div className="error-banner">{error}</div>;
  if (!customer) return null;

  return (
    <div>
      <div className="page-header">
        <h1>{customer.first_name} {customer.last_name} — {customer.company}</h1>
        <div className="toolbar" style={{ marginBottom: 0 }}>
          <Link to={`/customers/${customer.id}/edit`} className="btn btn-primary btn-sm">Modifier</Link>
          <Link to="/customers" className="btn btn-outline btn-sm">Retour</Link>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <h2 style={{ marginTop: 0, fontSize: '1.1rem' }}>Informations générales</h2>
          <p><strong>Identifiant :</strong> #{customer.id}</p>
          <p><strong>E-mail :</strong> {customer.email}</p>
          <p><strong>Téléphone :</strong> {customer.phone || '—'}</p>
          <p><strong>Adresse :</strong> {customer.address || '—'}</p>
          <p><strong>Ville / Pays :</strong> {customer.city || '—'}, {customer.country}</p>
          <p><strong>Statut :</strong> <span className="badge badge-info">{customer.status}</span></p>
          <p><strong>Commercial ID :</strong> {customer.assigned_to ?? 'Non attribué'}</p>
          <p><strong>Créé le :</strong> {new Date(customer.created_at).toLocaleString('fr-FR')}</p>
        </div>

        <div className="card">
          <h2 style={{ marginTop: 0, fontSize: '1.1rem' }}>
            Opportunités associées <small style={{ color: 'var(--muted)' }}>(via Dapr Service Invocation)</small>
          </h2>
          {!customer.sales_service_available && (
            <div className="warning-banner">
              <strong>Mode dégradé Dapr :</strong> {customer.sales_service_error || 'sales-service est actuellement indisponible.'}
            </div>
          )}
          {customer.opportunities.length === 0 ? (
            <p style={{ color: 'var(--muted)' }}>Aucune opportunité associée à ce client.</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Titre</th>
                    <th>Montant</th>
                    <th>Statut</th>
                  </tr>
                </thead>
                <tbody>
                  {customer.opportunities.map((o) => (
                    <tr key={o.id}>
                      <td><Link to={`/opportunities/${o.id}`}>{o.title}</Link></td>
                      <td>{o.amount.toLocaleString('fr-FR')} €</td>
                      <td><span className="badge badge-info">{o.status}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
