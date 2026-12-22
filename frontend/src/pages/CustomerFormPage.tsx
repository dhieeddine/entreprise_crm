import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { authApi, customerApi, extractErrorMessage } from '../services/api';
import { Commercial, Customer, CustomerStatus } from '../types';

export const CustomerFormPage: React.FC = () => {
  const { id } = useParams();
  const isEdit = Boolean(id);
  const navigate = useNavigate();
  const { user } = useAuth();

  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [company, setCompany] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [address, setAddress] = useState('');
  const [city, setCity] = useState('');
  const [country, setCountry] = useState('France');
  const [status, setStatus] = useState<CustomerStatus>('PROSPECT');
  const [assignedTo, setAssignedTo] = useState<string>('');
  const [commercials, setCommercials] = useState<Commercial[]>([]);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    authApi
      .get<Commercial[]>('/api/users/commercials')
      .then((res) => setCommercials(res.data))
      .catch(() => {});

    if (isEdit && id) {
      customerApi
        .get<Customer>(`/api/customers/${id}`)
        .then((res) => {
          const c = res.data;
          setFirstName(c.first_name);
          setLastName(c.last_name);
          setCompany(c.company);
          setEmail(c.email);
          setPhone(c.phone);
          setAddress(c.address);
          setCity(c.city);
          setCountry(c.country);
          setStatus(c.status);
          setAssignedTo(c.assigned_to ? String(c.assigned_to) : '');
        })
        .catch((err) => setError(extractErrorMessage(err)));
    }
  }, [id, isEdit]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSaving(true);
    const payload = {
      first_name: firstName,
      last_name: lastName,
      company,
      email,
      phone,
      address,
      city,
      country,
      status,
      assigned_to: assignedTo ? Number(assignedTo) : undefined,
    };

    try {
      if (isEdit && id) {
        await customerApi.put(`/api/customers/${id}`, payload);
        navigate(`/customers/${id}`);
      } else {
        const res = await customerApi.post<Customer>('/api/customers', payload);
        navigate(`/customers/${res.data.id}`);
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <h1>{isEdit ? 'Modifier le client' : 'Ajouter un client'}</h1>
        <Link to="/customers" className="btn btn-outline">Retour à la liste</Link>
      </div>

      {error && <div className="error-banner">{error}</div>}

      <form className="card" onSubmit={handleSubmit}>
        <div className="form-grid">
          <div className="form-group">
            <label>Prénom *</label>
            <input className="input" value={firstName} onChange={(e) => setFirstName(e.target.value)} required />
          </div>
          <div className="form-group">
            <label>Nom *</label>
            <input className="input" value={lastName} onChange={(e) => setLastName(e.target.value)} required />
          </div>
          <div className="form-group">
            <label>Entreprise *</label>
            <input className="input" value={company} onChange={(e) => setCompany(e.target.value)} required />
          </div>
          <div className="form-group">
            <label>Adresse e-mail *</label>
            <input type="email" className="input" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </div>
          <div className="form-group">
            <label>Téléphone</label>
            <input className="input" value={phone} onChange={(e) => setPhone(e.target.value)} />
          </div>
          <div className="form-group">
            <label>Adresse</label>
            <input className="input" value={address} onChange={(e) => setAddress(e.target.value)} />
          </div>
          <div className="form-group">
            <label>Ville</label>
            <input className="input" value={city} onChange={(e) => setCity(e.target.value)} />
          </div>
          <div className="form-group">
            <label>Pays</label>
            <input className="input" value={country} onChange={(e) => setCountry(e.target.value)} />
          </div>
          <div className="form-group">
            <label>Statut</label>
            <select className="select" value={status} onChange={(e) => setStatus(e.target.value as CustomerStatus)}>
              <option value="PROSPECT">Prospect</option>
              <option value="ACTIF">Actif</option>
              <option value="INACTIF">Inactif</option>
            </select>
          </div>
          {user?.role === 'ADMIN' && (
            <div className="form-group">
              <label>Commercial responsable</label>
              <select className="select" value={assignedTo} onChange={(e) => setAssignedTo(e.target.value)}>
                <option value="">Moi-même (par défaut)</option>
                {commercials.map((c) => (
                  <option key={c.id} value={c.id}>{c.full_name} ({c.email})</option>
                ))}
              </select>
            </div>
          )}
        </div>

        <button type="submit" className="btn btn-primary" disabled={saving}>
          {saving ? 'Enregistrement...' : isEdit ? 'Enregistrer les modifications' : 'Créer le client'}
        </button>
      </form>
    </div>
  );
};
