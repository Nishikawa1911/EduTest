import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Play, Edit3, Copy, Trash2, Sparkles, Share2, Upload, Users } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api, apiErrorMessage } from '../api/client';
import { TestSummary } from '../types';
import { ShareTestModal } from '../components/ShareTestModal';
import { ExportMenu, ExportKind } from '../components/ExportMenu';

export const MyTestsPage: React.FC = () => {
  const [tests, setTests] = useState<TestSummary[]>([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();
  const { t } = useTranslation();
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');
  const [shareTarget, setShareTarget] = useState<TestSummary | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const loadTests = async () => {
    setLoading(true);
    try {
      const res = await api.get<TestSummary[]>('/tests', { params: { scope: 'own' } });
      setTests(res.data);
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const handleExport = async (tst: TestSummary, kind: ExportKind = 'docx') => {
    setError('');
    try {
      const params = kind === 'json' ? { format: 'json' } : { format: 'docx', answers: kind === 'docx-key' };
      const res = await api.get(`/tests/${tst.test_id}/export`, { params, responseType: 'blob' });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement('a');
      a.href = url;
      const safe = tst.title.replace(/[\\/:*?"<>|]+/g, '_').trim() || 'test';
      a.download = kind === 'json' ? `${safe}.edutest.json` : `${safe}${kind === 'docx-key' ? ` (${t('export.keySuffix')})` : ''}.docx`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  };

  const handleImport = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    setError('');
    setInfo('');
    const form = new FormData();
    form.append('file', file);
    try {
      const res = await api.post<TestSummary>('/tests/import', form);
      setInfo(t('myTests.imported', { title: res.data.title }));
      await loadTests();
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  };

  useEffect(() => {
    loadTests();
  }, []);

  const handleDuplicate = async (testId: number) => {
    try {
      await api.post(`/tests/${testId}/duplicate`);
      await loadTests();
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  };

  const handleDelete = async (testId: number) => {
    if (!window.confirm(t('myTests.confirmDelete'))) return;
    try {
      await api.delete(`/tests/${testId}`);
      setTests((prev) => prev.filter((x) => x.test_id !== testId));
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  };

  const filtered = tests.filter((x) =>
    x.title.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">{t('myTests.title')}</h1>
          <p className="page-subtitle">{t('myTests.subtitle')}</p>
        </div>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <input ref={fileRef} type="file" accept=".json,application/json" style={{ display: 'none' }} onChange={handleImport} data-testid="import-input" />
          <button className="btn btn-outline" onClick={() => fileRef.current?.click()}>
            <Upload size={16} /> {t('myTests.import')}
          </button>
          <button className="btn btn-primary" onClick={() => navigate('/generator')}>
            <Sparkles size={16} /> {t('myTests.newTest')}
          </button>
        </div>
      </div>

      <div className="card" style={{ marginBottom: 20 }}>
        <input
          className="form-input"
          type="text"
          placeholder={t('myTests.searchPh')}
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {info && <div className="alert alert-success">{info}</div>}

      {loading ? (
        <div style={{ color: 'var(--text-muted)' }}>{t('common.loading')}</div>
      ) : !filtered.length ? (
        <div className="card" style={{ textAlign: 'center', padding: 40 }}>
          <p style={{ color: 'var(--text-muted)', marginBottom: 14 }}>{t('myTests.notFound')}</p>
          <button className="btn btn-primary" onClick={() => navigate('/generator')}>
            {t('myTests.createWithAi')}
          </button>
        </div>
      ) : (
        <div className="two-col-grid">
          {filtered.map((tst) => (
            <div key={tst.test_id} className="card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: 16 }}>
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 10 }}>
                  <h3 style={{ fontSize: 17, fontWeight: 700 }}>{tst.title}</h3>
                  <span className="badge badge-soft">{t(`difficulty.${tst.difficulty}`)}</span>
                </div>
                <div style={{ fontSize: 13, color: 'var(--text-muted)', marginTop: 6 }}>
                  {t('common.questionsCount', { count: tst.question_count })} • {t(`langs.${tst.language}`)} • {tst.time_limit_min} {t('units.min')}
                </div>
                {tst.material_name && (
                  <div style={{ fontSize: 12.5, color: 'var(--text-muted)', marginTop: 4 }}>
                    {t('myTests.material')}: {tst.material_name}
                  </div>
                )}
                {!!tst.share_count && (
                  <div style={{ fontSize: 12.5, color: 'var(--primary)', marginTop: 4, display: 'flex', alignItems: 'center', gap: 4 }}>
                    <Users size={13} /> {t('myTests.sharedWith', { count: tst.share_count })}
                  </div>
                )}
              </div>

              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', borderTop: '1px solid var(--border)', paddingTop: 14 }}>
                <button className="btn btn-primary btn-sm" onClick={() => navigate(`/testing/${tst.test_id}`)}>
                  <Play size={14} /> {t('myTests.take')}
                </button>
                <button className="btn btn-outline btn-sm" onClick={() => navigate(`/tests/${tst.test_id}/edit`)}>
                  <Edit3 size={14} /> {t('common.edit')}
                </button>
                <button className="btn btn-outline btn-sm" onClick={() => setShareTarget(tst)}>
                  <Share2 size={14} /> {t('myTests.share')}
                </button>
                <ExportMenu onSelect={(kind) => handleExport(tst, kind)} />
                <button className="btn btn-soft btn-sm" onClick={() => handleDuplicate(tst.test_id)}>
                  <Copy size={14} /> {t('myTests.reuse')}
                </button>
                <button className="btn btn-danger-ghost btn-sm" onClick={() => handleDelete(tst.test_id)}>
                  <Trash2 size={14} /> {t('common.delete')}
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {shareTarget && (
        <ShareTestModal
          test={shareTarget}
          onClose={() => setShareTarget(null)}
          onChanged={loadTests}
          onExport={handleExport}
        />
      )}
    </div>
  );
};
