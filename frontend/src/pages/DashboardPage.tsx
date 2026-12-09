import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Sparkles, Upload } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api, formatDate } from '../api/client';
import { historyText } from '../utils/history';
import { useAuth } from '../context/AuthContext';
import { DashboardData } from '../types';

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<DashboardData>('/dashboard')
      .then((res) => setData(res.data))
      .finally(() => setLoading(false));
  }, []);

  const firstName = (user?.full_name || t('common.user')).split(' ')[0];

  if (loading) {
    return <div style={{ padding: 24, color: 'var(--text-muted)' }}>{t('common.loading')}</div>;
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">{t('dashboard.greeting', { name: firstName })}</h1>
          <p className="page-subtitle">{t('dashboard.subtitle')}</p>
        </div>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <button className="btn btn-outline" onClick={() => navigate('/materials')}>
            <Upload size={16} />
            {t('dashboard.uploadMaterial')}
          </button>
          <button className="btn btn-primary" onClick={() => navigate('/generator')}>
            <Sparkles size={16} />
            {t('dashboard.goGenerator')}
          </button>
        </div>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-label">{t('dashboard.totalTests')}</div>
          <div className="stat-value">{data?.total_tests ?? 0}</div>
          <div className="stat-hint" style={{ color: 'var(--primary)' }}>{t('dashboard.createdTests')}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">{t('dashboard.uploadedMaterials')}</div>
          <div className="stat-value">{data?.total_materials ?? 0}</div>
          <div className="stat-hint">PDF, DOCX, PPTX, TXT</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">{t('dashboard.completedTests')}</div>
          <div className="stat-value">{data?.completed_tests ?? 0}</div>
          <div className="stat-hint">{t('dashboard.allSessions')}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">{t('dashboard.averageResult')}</div>
          <div className="stat-value primary">
            {(data?.average_percent ?? 0).toFixed(1).replace('.', ',')}%
          </div>
          <div className="stat-hint" style={{ color: 'var(--success)' }}>
            {(data?.average_percent ?? 0) >= 75 ? t('dashboard.highScore') : t('dashboard.steadyProgress')}
          </div>
        </div>
      </div>

      <div className="two-col-grid">
        <div className="card">
          <div className="card-title">{t('dashboard.recentTests')}</div>
          {!data?.recent_tests.length ? (
            <p style={{ color: 'var(--text-muted)', fontSize: 14 }}>
              {t('dashboard.noTests')}
            </p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {data.recent_tests.map((tst) => (
                <div
                  key={tst.test_id}
                  onClick={() => navigate(`/testing/${tst.test_id}`)}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    padding: '12px 14px',
                    background: 'var(--bg)',
                    borderRadius: 10,
                    cursor: 'pointer',
                  }}
                >
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 14.5 }}>{tst.title}</div>
                    <div style={{ fontSize: 12.5, color: 'var(--text-muted)', marginTop: 2 }}>
                      {t('common.questionsCount', { count: tst.question_count })} • {t(`langs.${tst.language}`)}
                    </div>
                  </div>
                  <span className="badge badge-soft">{t(`difficulty.${tst.difficulty}`)}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-title">{t('dashboard.recentHistory')}</div>
          {!data?.recent_history.length ? (
            <p style={{ color: 'var(--text-muted)', fontSize: 14 }}>{t('dashboard.noHistory')}</p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              {data.recent_history.map((h) => (
                <div key={h.history_id} style={{ display: 'flex', alignItems: 'flex-start', gap: 12 }}>
                  <div
                    style={{
                      width: 9,
                      height: 9,
                      borderRadius: '50%',
                      background: 'var(--primary)',
                      marginTop: 6,
                      flexShrink: 0,
                    }}
                  />
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 14 }}>{historyText(t, h).title}</div>
                    <div style={{ fontSize: 12.5, color: 'var(--text-muted)', marginTop: 2 }}>
                      {formatDate(h.created_at, true)}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
