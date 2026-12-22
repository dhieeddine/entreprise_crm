import React, { useEffect, useState } from 'react';
import { CheckCheck } from 'lucide-react';
import { extractErrorMessage, notificationApi } from '../services/api';
import { NotificationItem } from '../types';

export const NotificationsPage: React.FC = () => {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const loadNotifications = () => {
    setLoading(true);
    notificationApi
      .get<NotificationItem[]>('/api/notifications?limit=100')
      .then((res) => {
        setItems(res.data);
        setError('');
      })
      .catch((err) => setError(extractErrorMessage(err)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadNotifications();
  }, []);

  const markRead = async (id: number) => {
    try {
      const res = await notificationApi.patch<NotificationItem>(`/api/notifications/${id}/read`);
      setItems((prev) => prev.map((n) => (n.id === id ? res.data : n)));
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const markAllRead = async () => {
    try {
      await notificationApi.patch('/api/notifications/read-all');
      setItems((prev) => prev.map((n) => ({ ...n, is_read: true })));
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div>
      <div className="page-header">
        <h1>Notifications (Dapr Pub/Sub)</h1>
        <button className="btn btn-outline" onClick={markAllRead}>
          <CheckCheck size={16} /> Tout marquer comme lu
        </button>
      </div>

      {error && <div className="error-banner">{error}</div>}

      <div className="card">
        {loading ? (
          <div className="page-loading">Chargement des notifications...</div>
        ) : items.length === 0 ? (
          <p style={{ color: 'var(--muted)' }}>Aucune notification pour le moment.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Événement</th>
                  <th>Message</th>
                  <th>Corrélation</th>
                  <th>Date</th>
                  <th>État</th>
                </tr>
              </thead>
              <tbody>
                {items.map((n) => (
                  <tr key={n.id}>
                    <td>
                      <strong>{n.title}</strong>
                      <div style={{ fontSize: '0.78rem', color: 'var(--muted)' }}>{n.event_type}</div>
                    </td>
                    <td>{n.message}</td>
                    <td><code style={{ fontSize: '0.78rem' }}>{n.correlation_id.slice(0, 12)}</code></td>
                    <td>{new Date(n.created_at).toLocaleString('fr-FR')}</td>
                    <td>
                      {n.is_read ? (
                        <span className="badge badge-muted">Lu</span>
                      ) : (
                        <button className="btn btn-primary btn-sm" onClick={() => markRead(n.id)}>
                          Marquer lu
                        </button>
                      )}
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
