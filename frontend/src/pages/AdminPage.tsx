import React from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export const AdminPage: React.FC = () => {
  const { user } = useAuth();

  return (
    <div>
      <div className="page-header">
        <h1>Administration du CRM</h1>
      </div>

      <div className="grid-2">
        <div className="card">
          <h2 style={{ marginTop: 0, fontSize: '1.1rem' }}>Gouvernance &amp; Accès</h2>
          <p>Session active : <strong>{user?.full_name}</strong> ({user?.email})</p>
          <p>Contrôle d&apos;accès basé sur les rôles (RBAC) actif sur les 4 microservices FastAPI.</p>
          <Link to="/users" className="btn btn-primary btn-sm">Gérer les utilisateurs</Link>
        </div>

        <div className="card">
          <h2 style={{ marginTop: 0, fontSize: '1.1rem' }}>Architecture Cloud Native</h2>
          <ul style={{ paddingLeft: '1.2rem', lineHeight: 1.7 }}>
            <li><strong>Auth Service</strong> (port 8001) — Base <code>auth_db</code></li>
            <li><strong>Customer Service</strong> (port 8002) — Base <code>customer_db</code></li>
            <li><strong>Sales Service</strong> (port 8003) — Base <code>sales_db</code></li>
            <li><strong>Notification Service</strong> (port 8004) — Base <code>notification_db</code></li>
          </ul>
          <Link to="/monitoring" className="btn btn-outline btn-sm">Ouvrir la supervision technique</Link>
        </div>
      </div>
    </div>
  );
};
