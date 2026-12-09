import React, { useEffect, useState } from 'react';
import { X, UserPlus, Trash2 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api, apiErrorMessage, formatDate } from '../api/client';
import { ParticipantResult, TestShare, TestSummary } from '../types';
import { ExportMenu, ExportKind } from './ExportMenu';

interface Props {
  test: TestSummary;
  onClose: () => void;
  onChanged: () => void;
  onExport: (test: TestSummary, kind: ExportKind) => void;
}

/** Тестпен бөлісу: email арқылы қолжетімділік беру/жабу және тапсырғандардың нәтижелері. */
export const ShareTestModal: React.FC<Props> = ({ test, onClose, onChanged, onExport }) => {
  const { t } = useTranslation();
  const [shares, setShares] = useState<TestShare[]>([]);
  const [results, setResults] = useState<ParticipantResult[]>([]);
  const [email, setEmail] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');

  const load = async () => {
    try {
      const [s, r] = await Promise.all([
        api.get<TestShare[]>(`/tests/${test.test_id}/shares`),
        api.get<ParticipantResult[]>(`/tests/${test.test_id}/participants`),
      ]);
      setShares(s.data);
      setResults(r.data);
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  };

  useEffect(() => {
    load();
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [test.test_id]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email.trim()) return;
    setBusy(true);
    setError('');
    setInfo('');
    try {
      const res = await api.post<TestShare>(`/tests/${test.test_id}/shares`, { email: email.trim() });
      setShares((prev) => [...prev, res.data]);
      setInfo(t('share.added', { email: res.data.email }));
      setEmail('');
      onChanged();
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleRevoke = async (s: TestShare) => {
    if (!window.confirm(t('share.confirmRevoke', { email: s.email }))) return;
    setError('');
    setInfo('');
    try {
      await api.delete(`/tests/${test.test_id}/shares/${s.user_id}`);
      setShares((prev) => prev.filter((x) => x.user_id !== s.user_id));
      onChanged();
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={t('share.title')}
      onClick={onClose}
      style={{
        position: 'fixed', inset: 0, background: 'rgba(20, 18, 40, 0.45)', zIndex: 1000,
        display: 'flex', alignItems: 'flex-start', justifyContent: 'center', padding: '6vh 16px', overflowY: 'auto',
      }}
    >
      <div className="card" onClick={(e) => e.stopPropagation()} style={{ width: '100%', maxWidth: 560 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12 }}>
          <div>
            <h2 style={{ fontSize: 19, fontWeight: 700 }}>{t('share.title')}</h2>
            <div style={{ fontSize: 14, color: 'var(--text-muted)', marginTop: 4 }}>{test.title}</div>
          </div>
          <button className="btn btn-outline btn-sm" onClick={onClose} aria-label={t('common.close')}>
            <X size={16} />
          </button>
        </div>

        <p style={{ fontSize: 13.5, color: 'var(--text-muted)', margin: '14px 0' }}>{t('share.hint')}</p>

        <form onSubmit={handleAdd} style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <input
            className="form-input"
            type="email"
            required
            style={{ flex: '1 1 220px' }}
            placeholder={t('share.emailPh')}
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
          <button className="btn btn-primary" type="submit" disabled={busy}>
            <UserPlus size={16} /> {t('share.add')}
          </button>
        </form>

        {error && <div className="alert alert-error" style={{ marginTop: 12 }}>{error}</div>}
        {info && <div className="alert alert-success" style={{ marginTop: 12 }}>{info}</div>}

        <div style={{ fontWeight: 700, margin: '20px 0 8px' }}>{t('share.access')}</div>
        {!shares.length ? (
          <div style={{ fontSize: 13.5, color: 'var(--text-muted)' }}>{t('share.none')}</div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
            {shares.map((s) => (
              <div key={s.share_id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 10, padding: '8px 10px', border: '1px solid var(--border)', borderRadius: 10 }}>
                <div style={{ minWidth: 0 }}>
                  <div style={{ fontWeight: 600, fontSize: 14 }}>{s.full_name}</div>
                  <div style={{ fontSize: 12.5, color: 'var(--text-muted)', overflow: 'hidden', textOverflow: 'ellipsis' }}>{s.email}</div>
                </div>
                <button className="btn btn-danger-ghost btn-sm" onClick={() => handleRevoke(s)}>
                  <Trash2 size={14} /> {t('share.revoke')}
                </button>
              </div>
            ))}
          </div>
        )}

        <div style={{ fontWeight: 700, margin: '20px 0 8px' }}>{t('share.results')}</div>
        {!results.length ? (
          <div style={{ fontSize: 13.5, color: 'var(--text-muted)' }}>{t('share.noResults')}</div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
            {results.map((r) => (
              <div key={r.result_id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 10, fontSize: 13.5, padding: '6px 10px', background: 'var(--primary-soft)', borderRadius: 10 }}>
                <div style={{ minWidth: 0 }}>
                  <span style={{ fontWeight: 600 }}>{r.full_name}</span>
                  <span style={{ color: 'var(--text-muted)' }}> • {formatDate(r.finished_at, true)}</span>
                </div>
                <span className={`badge ${r.percent >= 50 ? 'badge-success' : 'badge-danger'}`}>
                  {Math.round(r.percent)}% ({r.score}/{r.max_score})
                </span>
              </div>
            ))}
          </div>
        )}

        <div style={{ borderTop: '1px solid var(--border)', marginTop: 20, paddingTop: 14, display: 'flex', gap: 12, alignItems: 'center', flexWrap: 'wrap' }}>
          <p style={{ fontSize: 13, color: 'var(--text-muted)', flex: '1 1 260px', margin: 0 }}>{t('share.exportHint')}</p>
          <ExportMenu className="btn btn-soft btn-sm" onSelect={(kind) => onExport(test, kind)} />
        </div>
      </div>
    </div>
  );
};
