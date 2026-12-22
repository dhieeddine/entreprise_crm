import React, { useEffect, useState } from 'react';
import { Plus } from 'lucide-react';
import { authApi, extractErrorMessage } from '../services/api';
import { User, UserRole } from '../types';

export const UsersPage: React.FC = () => {
  const [users, setUsers] = useState<User[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState<UserRole>('COMMERCIAL');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const loadUsers = () => {
    setLoading(true);
    authApi
      .get<User[]>('/api/users')
      .then((res) => {
        setUsers(res.data);
        setError('');
      })
      .catch((err) => setError(extractErrorMessage(err)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadUsers();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await authApi.post('/api/users', { email, full_name: fullName, password, role });
      setEmail('');
      setFullName('');
      setPassword('');
      setShowForm(false);
      loadUsers();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const toggleActive = async (u: User) => {
    try {
      const res = await authApi.patch<User>(`/api/users/${u.id}`, { is_active: !u.is_active });
      setUsers((prev) => prev.map((item) => (item.id === u.id ? res.data : item)));
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div>
      <div className="page-header">
        <h1>Gestion des utilisateurs</h1>
        <button className="btn btn-primary" onClick={() => setShowForm((v) => !v)}>
          <Plus size={18} /> Nouvel utilisateur
        </button>
      </div>

      {error && <div className="error-banner">{error}</div>}

      {showForm && (
        <form className="card" style={{ marginBottom: '1.25rem' }} onSubmit={handleCreate}>
          <h2 style={{ marginTop: 0, fontSize: '1.05rem' }}>Créer un compte</h2>
          <div className="form-grid">
            <div className="form-group">
              <label>Nom complet *</label>
              <input className="input" value={fullName} onChange={(e) => setFullName(e.target.value)} required />
            </div>
            <div className="form-group">
              <label>E-mail *</label>
              <input type="email" className="input" value={email} onChange={(e) => setEmail(e.target.value)} required />
            </div>
            <div className="form-group">
              <label>Mot de passe (8+ car.) *</label>
              <input type="password" minLength={8} className="input" value={password} onChange={(e) => setPassword(e.target.value)} required />
            </div>
            <div className="form-group">
              <label>Rôle</label>
              <select className="select" value={role} onChange={(e) => setRole(e.target.value as UserRole)}>
                <option value="COMMERCIAL">COMMERCIAL</option>
                <option value="ADMIN">ADMIN</option>
              </select>
            </div>
          </div>
          <button type="submit" className="btn btn-primary">Créer l&apos;utilisateur</button>
        </form>
      )}

      <div className="card">
        {loading ? (
          <div className="page-loading">Chargement...</div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Nom complet</th>
                  <th>E-mail</th>
                  <th>Rôle</th>
                  <th>Statut</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id}>
                    <td>#{u.id}</td>
                    <td><strong>{u.full_name}</strong></td>
                    <td>{u.email}</td>
                    <td><span className={`role-tag role-${u.role.toLowerCase()}`}>{u.role}</span></td>
                    <td>
                      <span className={`badge ${u.is_active ? 'badge-success' : 'badge-danger'}`}>
                        {u.is_active ? 'Actif' : 'Désactivé'}
                      </span>
                    </td>
                    <td>
                      <button className="btn btn-outline btn-sm" onClick={() => toggleActive(u)}>
                        {u.is_active ? 'Désactiver' : 'Activer'}
                      </button>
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
