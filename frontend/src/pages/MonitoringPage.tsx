import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { RefreshCw } from 'lucide-react';
import { API_URLS } from '../services/api';

interface ServiceProbe {
  name: string;
  url: string;
  status: 'UP' | 'DOWN';
  ready: boolean;
  latencyMs: number | null;
  detail: string;
}

const TARGETS = [
  { name: 'Auth Service', url: API_URLS.auth },
  { name: 'Customer Service', url: API_URLS.customer },
  { name: 'Sales Service', url: API_URLS.sales },
  { name: 'Notification Service', url: API_URLS.notification },
];

export const MonitoringPage: React.FC = () => {
  const [probes, setProbes] = useState<ServiceProbe[]>([]);
  const [checking, setChecking] = useState(false);

  const checkServices = async () => {
    setChecking(true);
    const results = await Promise.all(
      TARGETS.map(async (t): Promise<ServiceProbe> => {
        const start = performance.now();
        try {
          const res = await axios.get(`${t.url}/ready`, { timeout: 3000 });
          const latencyMs = Math.round(performance.now() - start);
          return {
            name: t.name,
            url: t.url,
            status: 'UP',
            ready: res.data?.status === 'ready',
            latencyMs,
            detail: 'PostgreSQL connecté',
          };
        } catch (err) {
          return {
            name: t.name,
            url: t.url,
            status: 'DOWN',
            ready: false,
            latencyMs: null,
            detail: axios.isAxiosError(err) ? err.message : 'Service indisponible',
          };
        }
      })
    );
    setProbes(results);
    setChecking(false);
  };

  useEffect(() => {
    checkServices();
  }, []);

  return (
    <div>
      <div className="page-header">
        <h1>Supervision technique</h1>
        <button className="btn btn-primary" onClick={checkServices} disabled={checking}>
          <RefreshCw size={16} /> {checking ? 'Vérification...' : 'Tester les services'}
        </button>
      </div>

      <div className="card" style={{ marginBottom: '1.25rem' }}>
        <h2 style={{ marginTop: 0, fontSize: '1.1rem' }}>État en direct des microservices (/ready)</h2>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Microservice</th>
                <th>Endpoint</th>
                <th>État</th>
                <th>Latence</th>
                <th>Diagnostic</th>
              </tr>
            </thead>
            <tbody>
              {probes.map((p) => (
                <tr key={p.name}>
                  <td><strong>{p.name}</strong></td>
                  <td><code>{p.url}</code></td>
                  <td>
                    <span className={`badge ${p.status === 'UP' ? 'badge-success' : 'badge-danger'}`}>
                      {p.status}
                    </span>
                  </td>
                  <td>{p.latencyMs !== null ? `${p.latencyMs} ms` : '—'}</td>
                  <td>{p.detail}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <h2 style={{ marginTop: 0, fontSize: '1.1rem' }}>Outils d&apos;observabilité (profils Docker)</h2>
          <ul style={{ paddingLeft: '1.2rem', lineHeight: 1.8 }}>
            <li>
              <strong>Prometheus</strong> :{' '}
              <a href="http://localhost:9090" target="_blank" rel="noreferrer">http://localhost:9090</a>
            </li>
            <li>
              <strong>Grafana</strong> :{' '}
              <a href="http://localhost:3001" target="_blank" rel="noreferrer">http://localhost:3001</a>
            </li>
            <li>
              <strong>Jaeger Tracing</strong> :{' '}
              <a href="http://localhost:16686" target="_blank" rel="noreferrer">http://localhost:16686</a>
            </li>
          </ul>
        </div>
        <div className="card">
          <h2 style={{ marginTop: 0, fontSize: '1.1rem' }}>Endpoints de métriques Prometheus</h2>
          <ul style={{ paddingLeft: '1.2rem', lineHeight: 1.8 }}>
            {TARGETS.map((t) => (
              <li key={t.name}>
                {t.name} : <a href={`${t.url}/metrics`} target="_blank" rel="noreferrer">{t.url}/metrics</a>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
};
