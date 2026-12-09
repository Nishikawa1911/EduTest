import React, { useEffect, useState } from 'react';
import { Clock } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api, formatDate } from '../api/client';
import { historyText } from '../utils/history';
import { HistoryItem, StatisticsData } from '../types';

export const HistoryPage: React.FC = () => {
  const { t, i18n } = useTranslation();
  const i18nLang = i18n.language;
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [stats, setStats] = useState<StatisticsData | null>(null);

  useEffect(() => {
    api.get<HistoryItem[]>('/history').then((res) => setHistory(res.data)).catch(() => undefined);
    api.get<StatisticsData>('/results').then((res) => setStats(res.data)).catch(() => undefined);
  }, [i18nLang]);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">{t('history.title')}</h1>
          <p className="page-subtitle">{t('history.subtitle')}</p>
        </div>
      </div>

      <div className="two-col-grid">
        <div className="card">
          <div className="card-title">{t('history.progress')}</div>
          {!stats?.results_history.length ? (
            <p style={{ color: 'var(--text-muted)', fontSize: 14 }}>{t('history.noProgress')}</p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              {stats.results_history.slice(0, 8).map((r) => (
                <div key={r.result_id}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13.5, marginBottom: 4 }}>
                    <span style={{ fontWeight: 600 }}>{r.test_title}</span>
                    <span style={{ color: 'var(--primary)', fontWeight: 700 }}>{r.percent.toFixed(1)}%</span>
                  </div>
                  <div className="progress-track">
                    <div className="progress-fill" style={{ width: `${Math.min(100, r.percent)}%` }} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-title">{t('history.actionsTitle')}</div>
          {!history.length ? (
            <p style={{ color: 'var(--text-muted)', fontSize: 14 }}>{t('history.empty')}</p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              {history.map((h) => (
                <div
                  key={h.history_id}
                  style={{
                    display: 'flex',
                    alignItems: 'flex-start',
                    gap: 12,
                    paddingBottom: 12,
                    borderBottom: '1px solid var(--border)',
                  }}
                >
                  <Clock size={16} color="var(--primary)" style={{ marginTop: 3, flexShrink: 0 }} />
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 14 }}>{historyText(t, h).title}</div>
                    {historyText(t, h).detail && (
                      <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>{historyText(t, h).detail}</div>
                    )}
                    <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 2 }}>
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
