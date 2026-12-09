import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Download, RotateCcw, Sparkles, Check, X } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api, apiErrorMessage, formatDate } from '../api/client';
import { StatisticsData, TestResultDetail } from '../types';

export const ResultsPage: React.FC = () => {
  const { resultId } = useParams<{ resultId: string }>();
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const [error, setError] = useState('');

  const [detail, setDetail] = useState<TestResultDetail | null>(null);
  const [stats, setStats] = useState<StatisticsData | null>(null);
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    setError('');
    // тіл ауысқанда ұсыныс пен барлық мәтіндер сол тілде қайта жүктеледі
    if (resultId) {
      api
        .get<TestResultDetail>(`/results/${resultId}`)
        .then((res) => setDetail(res.data))
        .catch((err) => setError(apiErrorMessage(err)));
    } else {
      api
        .get<StatisticsData>('/results')
        .then((res) => setStats(res.data))
        .catch((err) => setError(apiErrorMessage(err)));
    }
  }, [resultId, i18n.language]);

  const handleDownloadPdf = async (id: number) => {
    setDownloading(true);
    try {
      const res = await api.get(`/reports/${id}/pdf`, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `edutest_report_${id}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setDownloading(false);
    }
  };

  if (resultId && !detail) {
    return <div style={{ padding: 24, color: error ? 'var(--danger)' : 'var(--text-muted)' }}>{error || t('common.loading')}</div>;
  }

  if (resultId && detail) {
    const mins = Math.floor(detail.duration_sec / 60);
    const secs = detail.duration_sec % 60;
    const pct = Number(detail.percent);
    const radius = 54;
    const circumference = 2 * Math.PI * radius;
    const strokeDashoffset = circumference - (pct / 100) * circumference;

    return (
      <div>
        <div className="page-header">
          <div>
            <h1 className="page-title">{t('results.detailTitle', { title: detail.test_title })}</h1>
            <p className="page-subtitle">
              {t('results.finishedAt', { date: formatDate(detail.finished_at, true) })}
            </p>
          </div>
          <div style={{ display: 'flex', gap: 10 }}>
            <button className="btn btn-outline" onClick={() => navigate(`/testing/${detail.test_id}`)}>
              <RotateCcw size={16} /> {t('results.retake')}
            </button>
            <button
              className="btn btn-primary"
              disabled={downloading}
              onClick={() => handleDownloadPdf(detail.result_id)}
            >
              <Download size={16} /> {downloading ? t('results.preparing') : t('results.downloadPdf')}
            </button>
          </div>
        </div>

        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-label">{t('results.totalScore')}</div>
            <div className="stat-value primary">{detail.score} / {detail.max_score}</div>
            <div className="stat-hint">{pct >= 75 ? t('results.good') : t('results.average')}</div>
          </div>
          <div className="stat-card">
            <div className="stat-label">{t('results.correctAnswers')}</div>
            <div className="stat-value">{t('common.questionsCount', { count: detail.correct_count })}</div>
            <div className="stat-hint" style={{ color: 'var(--success)' }}>+{t('common.pointsCount', { count: detail.score })}</div>
          </div>
          <div className="stat-card">
            <div className="stat-label">{t('results.wrongAnswers')}</div>
            <div className="stat-value danger">{t('common.questionsCount', { count: detail.wrong_count })}</div>
            <div className="stat-hint">{t('results.needsReview')}</div>
          </div>
          <div className="stat-card">
            <div className="stat-label">{t('results.percentLabel')}</div>
            <div className="stat-value">{pct.toFixed(1).replace('.', ',')}%</div>
            <div className="stat-hint">{t('results.time')}: {String(mins).padStart(2, '0')}:{String(secs).padStart(2, '0')}</div>
          </div>
        </div>

        <div className="two-col-grid">
          <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
            <div className="card">
              <div className="card-title">{t('results.chartTitle')}</div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 28, flexWrap: 'wrap' }}>
                <svg width="140" height="140" viewBox="0 0 140 140">
                  <circle cx="70" cy="70" r={radius} fill="none" stroke="#FEE2E2" strokeWidth="14" />
                  <circle
                    cx="70"
                    cy="70"
                    r={radius}
                    fill="none"
                    stroke="#8B7CF6"
                    strokeWidth="14"
                    strokeDasharray={circumference}
                    strokeDashoffset={strokeDashoffset}
                    strokeLinecap="round"
                    transform="rotate(-90 70 70)"
                  />
                  <text x="70" y="75" textAnchor="middle" fontSize="20" fontWeight="700" fill="#252538">
                    {pct.toFixed(1).replace('.', ',')}%
                  </text>
                </svg>

                <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 14 }}>
                    <span style={{ width: 10, height: 10, borderRadius: '50%', background: 'var(--primary)' }} />
                    <span>{t('results.correctAnswers')}: {detail.correct_count}</span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 14 }}>
                    <span style={{ width: 10, height: 10, borderRadius: '50%', background: 'var(--danger)' }} />
                    <span>{t('results.wrongAnswers')}: {detail.wrong_count}</span>
                  </div>
                </div>
              </div>
            </div>

            <div className="card" style={{ background: 'var(--primary-soft)', borderColor: '#DDD6FE' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 700, color: 'var(--primary)', marginBottom: 8 }}>
                <Sparkles size={17} /> {t('results.aiRecommendation')}
              </div>
              <p style={{ fontSize: 14, lineHeight: 1.6 }}>{detail.ai_recommendation}</p>
            </div>

            {detail.topic_stats.length > 0 && (
              <div className="card">
                <div className="card-title">{t('results.byTopic')}</div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                  {detail.topic_stats.map((ts) => {
                    const p = Math.round((ts.correct / Math.max(ts.total, 1)) * 100);
                    return (
                      <div key={ts.topic}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13.5, marginBottom: 4, gap: 10 }}>
                          <span style={{ fontWeight: 600 }}>{ts.topic}</span>
                          <span style={{ color: p >= 60 ? 'var(--primary)' : 'var(--danger)', fontWeight: 700, whiteSpace: 'nowrap' }}>
                            {ts.correct}/{ts.total}
                          </span>
                        </div>
                        <div className="progress-track">
                          <div className="progress-fill" style={{ width: `${p}%`, background: p >= 60 ? undefined : 'var(--danger)' }} />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>

          <div className="card">
            <div className="card-title">{t('results.perQuestion')}</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {detail.question_details.map((q) => (
                <div
                  key={q.question_id}
                  style={{
                    padding: '12px 14px',
                    borderRadius: 10,
                    background: q.is_correct ? 'var(--bg)' : 'var(--danger-soft)',
                    border: `1px solid ${q.is_correct ? 'var(--border)' : '#FECACA'}`,
                  }}
                >
                  <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 4 }}>
                    {t('results.questionN', { n: q.order_no })}: {q.question_text}
                  </div>
                  <div style={{ fontSize: 13, display: 'flex', alignItems: 'center', gap: 6, color: q.is_correct ? 'var(--primary)' : 'var(--danger)', fontWeight: 600 }}>
                    {q.is_correct ? <Check size={14} /> : <X size={14} />}
                    {q.is_correct
                      ? t('results.correctPts', { pts: q.earned_points })
                      : t('results.wrongDetail', { yours: q.user_answer_text || t('results.noAnswer'), correct: q.correct_answer_text })}
                  </div>
                  {q.question_type === 'open' && q.similarity != null && (
                    <div style={{ fontSize: 12.5, color: 'var(--text-muted)', marginTop: 4 }}>
                      {t('results.similarity', { pct: Math.round(q.similarity * 100) })}
                    </div>
                  )}
                  {!q.is_correct && q.source_fragment && (
                    <div style={{ fontSize: 12.5, color: 'var(--text-muted)', marginTop: 4 }}>
                      {t('editor.source')}{q.source_page ? ` (${q.source_page})` : ''}: {q.source_fragment}
                    </div>
                  )}
                  {q.explanation && (
                    <div style={{ fontSize: 12.5, color: 'var(--text-muted)', marginTop: 4 }}>
                      {t('editor.explanation')}: {q.explanation}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div>
      {error && <div className="alert alert-error">{error}</div>}
      <div className="page-header">
        <div>
          <h1 className="page-title">{t('results.title')}</h1>
          <p className="page-subtitle">{t('results.subtitle')}</p>
        </div>
      </div>

      <div className="stats-grid stats-grid-3">
        <div className="stat-card">
          <div className="stat-label">{t('results.takenCount')}</div>
          <div className="stat-value">{stats?.completed_tests ?? 0}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">{t('dashboard.averageResult')}</div>
          <div className="stat-value primary">{(stats?.average_percent ?? 0).toFixed(1).replace('.', ',')}%</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">{t('results.highest')}</div>
          <div className="stat-value" style={{ color: 'var(--success)' }}>
            {(stats?.highest_percent ?? 0).toFixed(1).replace('.', ',')}%
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-title">{t('results.listTitle')}</div>
        {!stats?.results_history.length ? (
          <p style={{ color: 'var(--text-muted)', fontSize: 14 }}>{t('results.empty')}</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>{t('results.colTest')}</th>
                  <th>{t('results.colScore')}</th>
                  <th>{t('results.colPercent')}</th>
                  <th>{t('results.colDate')}</th>
                  <th>{t('common.actions')}</th>
                </tr>
              </thead>
              <tbody>
                {stats.results_history.map((r) => (
                  <tr key={r.result_id}>
                    <td style={{ fontWeight: 600 }}>{r.test_title}</td>
                    <td>{r.score} / {r.max_score}</td>
                    <td>
                      <span className="badge badge-soft">{r.percent.toFixed(1)}%</span>
                    </td>
                    <td>{formatDate(r.finished_at, true)}</td>
                    <td>
                      <div style={{ display: 'flex', gap: 8 }}>
                        <button className="btn btn-outline btn-sm" onClick={() => navigate(`/results/${r.result_id}`)}>
                          {t('results.analyze')}
                        </button>
                        <button className="btn btn-soft btn-sm" onClick={() => handleDownloadPdf(r.result_id)}>
                          <Download size={14} /> PDF
                        </button>
                      </div>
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
