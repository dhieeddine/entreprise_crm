import axios, { AxiosInstance } from 'axios';

export const API_URLS = {
  auth: import.meta.env.VITE_AUTH_API_URL || 'http://localhost:8001',
  customer: import.meta.env.VITE_CUSTOMER_API_URL || 'http://localhost:8002',
  sales: import.meta.env.VITE_SALES_API_URL || 'http://localhost:8003',
  notification: import.meta.env.VITE_NOTIFICATION_API_URL || 'http://localhost:8004',
};

const TOKEN_KEY = 'cloud_crm_token';
const USER_KEY = 'cloud_crm_user';

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredAuth(token: string, userJson: string): void {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, userJson);
}

export function clearStoredAuth(): void {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

export function getStoredUserRaw(): string | null {
  return localStorage.getItem(USER_KEY);
}

function createServiceClient(baseURL: string): AxiosInstance {
  const client = axios.create({ baseURL, timeout: 8000 });
  client.interceptors.request.use((config) => {
    const token = getStoredToken();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  });
  return client;
}

export const authApi = createServiceClient(API_URLS.auth);
export const customerApi = createServiceClient(API_URLS.customer);
export const salesApi = createServiceClient(API_URLS.sales);
export const notificationApi = createServiceClient(API_URLS.notification);

export function extractErrorMessage(err: unknown, fallback = 'Une erreur est survenue.'): string {
  if (axios.isAxiosError(err)) {
    const detail = err.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (!err.response) return 'Service momentanément inaccessible. Vérifiez que le microservice est démarré.';
    return `Erreur HTTP ${err.response.status}`;
  }
  return fallback;
}
