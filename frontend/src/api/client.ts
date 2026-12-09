import axios from 'axios';
import i18n from '../i18n';

export const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';
/** Статикалық файлдар (аватарлар) үшін сервер түбірі */
export const API_ORIGIN = API_BASE.replace(/\/api\/?$/, '');

export const api = axios.create({
  baseURL: API_BASE,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('edutest_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  // Backend қателері мен ұсыныстары интерфейс тілінде қайтуы үшін
  config.headers['Accept-Language'] = i18n.language || 'kk';
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && !window.location.pathname.includes('/auth')) {
      localStorage.removeItem('edutest_token');
      localStorage.removeItem('edutest_user');
      window.location.href = '/auth';
    }
    return Promise.reject(err);
  }
);

/** Backend қатесін локализацияланған мәтінге айналдырады: {code,message} | string | желі қатесі */
export function apiErrorMessage(err: any, fallbackKey = 'errors.generic'): string {
  const t = i18n.t.bind(i18n);
  if (err?.code === 'ERR_NETWORK' || (!err?.response && err?.request)) return t('errors.network');
  const detail = err?.response?.data?.detail;
  if (detail && typeof detail === 'object' && !Array.isArray(detail)) {
    return detail.message || t(fallbackKey);
  }
  if (typeof detail === 'string' && detail) return detail;
  if (Array.isArray(detail)) return t('errors.validation');
  return t(fallbackKey);
}

export function apiErrorCode(err: any): string | undefined {
  const d = err?.response?.data?.detail;
  return d && typeof d === 'object' ? d.code : undefined;
}

export const avatarSrc = (url?: string | null) => (url ? `${API_ORIGIN}${url}` : null);

export const formatDate = (iso: string, withTime = false) =>
  new Date(iso).toLocaleString(
    ({ kk: 'kk-KZ', ru: 'ru-RU', en: 'en-GB' } as Record<string, string>)[i18n.language] || 'kk-KZ',
    withTime
      ? { year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }
      : { year: 'numeric', month: '2-digit', day: '2-digit' }
  );
