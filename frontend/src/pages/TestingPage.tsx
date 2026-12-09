import React, { useEffect, useState, useRef } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Clock, ChevronLeft, ChevronRight, Play } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api, apiErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { TestDetail, TestSummary, TestResultDetail } from '../types';

export const TestingPage: React.FC = () => {
  const { testId } = useParams<{ testId: string }>();
  const navigate = useNavigate();
  const { t } = useTranslation();
  const { user } = useAuth();
  const LETTERS = t('testing.letters').split(',');
  const [error, setError] = useState('');
  const [savedAt, setSavedAt] = useState<number | null>(null);
  // Жоба жергілікті жиынтық: жауаптар пайдаланушыға байланған кілтпен сақталады (басқа аккаунтпен араласпайды)
  const draftKey = testId ? `edutest_draft_${user?.user_id ?? 0}_${testId}` : '';
  const startedAtRef = useRef<number>(Date.now());

  const [availableTests, setAvailableTests] = useState<TestSummary[]>([]);
  const [test, setTest] = useState<TestDetail | null>(null);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [selectedMap, setSelectedMap] = useState<Record<number, number[]>>({});
  const [openMap, setOpenMap] = useState<Record<number, string>>({});
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const totalSecondsRef = useRef(0);

  useEffect(() => {
    if (!testId) {
      api.get<TestSummary[]>('/tests', { params: { scope: 'all' } }).then((res) => setAvailableTests(res.data)).catch((err) => setError(apiErrorMessage(err)));
      return;
    }

    api
      .get<TestDetail>(`/testing/${testId}`)
      .then((res) => {
        setTest(res.data);
        const totalSec = (res.data.time_limit_min || 15) * 60;
        totalSecondsRef.current = totalSec;
        let remaining = totalSec;

        // Аралық сақтауды қалпына келтіру: жауаптар + нақты басталу уақыты (бетті жаңартса да таймер жалғасады)
        const draft = localStorage.getItem(draftKey);
        if (draft) {
          try {
            const parsed = JSON.parse(draft);
            if (parsed.selectedMap) setSelectedMap(parsed.selectedMap);
            if (parsed.openMap) setOpenMap(parsed.openMap);
            if (typeof parsed.startedAt === 'number') {
              const elapsed = Math.floor((Date.now() - parsed.startedAt) / 1000);
              if (elapsed < totalSec) {
                startedAtRef.current = parsed.startedAt;
                remaining = totalSec - elapsed;
              }
            }
          } catch {
            // ignore
          }
        }
        setSecondsLeft(remaining);
      })
      .catch((err) => setError(apiErrorMessage(err)));
  }, [testId]);

  // Жауаптарды автоматты сақтау
  useEffect(() => {
    if (!testId || !test) return;
    localStorage.setItem(draftKey, JSON.stringify({ selectedMap, openMap, startedAt: startedAtRef.current }));
    setSavedAt(Date.now());
  }, [selectedMap, openMap, testId, test]);

  // Таймер
  useEffect(() => {
    if (!test || submitting) return;
    if (secondsLeft <= 0) {
      handleFinish();
      return;
    }
    const timer = setInterval(() => {
      setSecondsLeft((s) => s - 1);
    }, 1000);
    return () => clearInterval(timer);
  }, [test, secondsLeft, submitting]);

  const handleFinish = async () => {
    if (!test || submitting) return;
    if (secondsLeft > 0) {
      const unanswered = test.questions.filter((qq) => {
        const id = qq.question_id!;
        return !(selectedMap[id]?.length || openMap[id]?.trim());
      }).length;
      if (unanswered > 0 && !window.confirm(t('testing.confirmFinish', { count: unanswered }))) return;
    }
    setSubmitting(true);
    setError('');
    const spent = Math.max(1, totalSecondsRef.current - secondsLeft);
    const answers = test.questions.map((q) => ({
      question_id: q.question_id!,
      selected_answer_ids: selectedMap[q.question_id!] || [],
      open_text: openMap[q.question_id!] || '',
    }));

    try {
      const res = await api.post<TestResultDetail>(`/testing/${test.test_id}/submit`, {
        duration_sec: spent,
        answers,
      });
      localStorage.removeItem(draftKey);
      navigate(`/results/${res.data.result_id}`);
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  if (!testId) {
    return (
      <div>
        <div className="page-header">
          <div>
            <h1 className="page-title">{t('testing.title')}</h1>
            <p className="page-subtitle">{t('testing.pickTest')}</p>
          </div>
        </div>
        {!availableTests.length ? (
          <div className="card" style={{ textAlign: 'center', padding: 40 }}>
            <p style={{ color: 'var(--text-muted)', marginBottom: 14 }}>{t('testing.noTests')}</p>
            <button className="btn btn-primary" onClick={() => navigate('/generator')}>
              {t('dashboard.goGenerator')}
            </button>
          </div>
        ) : (
          <div className="two-col-grid">
            {availableTests.map((tst) => (
              <div key={tst.test_id} className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12 }}>
                <div>
                  <div style={{ fontWeight: 700, fontSize: 16 }}>
                    {tst.title}
                    {tst.is_owner === false && (
                      <span className="badge badge-soft" style={{ marginLeft: 8, verticalAlign: 'middle' }}>{t('testing.sharedBadge')}</span>
                    )}
                  </div>
                  <div style={{ fontSize: 13, color: 'var(--text-muted)', marginTop: 4 }}>
                    {t('common.questionsCount', { count: tst.question_count })} • {tst.time_limit_min} {t('units.min')}
                    {tst.is_owner === false && tst.owner_name ? ` • ${t('testing.by', { name: tst.owner_name })}` : ''}
                  </div>
                </div>
                <button className="btn btn-primary btn-sm" onClick={() => navigate(`/testing/${tst.test_id}`)}>
                  <Play size={14} /> {t('testing.start')}
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    );
  }

  if (!test) {
    return (
      <div style={{ padding: 24, color: error ? 'var(--danger)' : 'var(--text-muted)' }}>{error || t('testing.loading')}</div>
    );
  }

  const q = test.questions[currentIdx];
  const totalQ = test.questions.length;
  const progressPct = Math.round(((currentIdx + 1) / Math.max(totalQ, 1)) * 100);
  const mins = Math.floor(secondsLeft / 60);
  const secs = secondsLeft % 60;

  const toggleOption = (qId: number, aId: number, isMultiple: boolean) => {
    setSelectedMap((prev) => {
      const curr = prev[qId] || [];
      if (!isMultiple) {
        return { ...prev, [qId]: [aId] };
      }
      if (curr.includes(aId)) {
        return { ...prev, [qId]: curr.filter((id) => id !== aId) };
      }
      return { ...prev, [qId]: [...curr, aId] };
    });
  };

  return (
    <div style={{ maxWidth: 880, margin: '0 auto' }}>
      <div className="page-header" style={{ alignItems: 'center' }}>
        <div>
          <h1 className="page-title" style={{ fontSize: 23 }}>{t('testing.heading', { title: test.title })}</h1>
          <p className="page-subtitle">{t('testing.questionOf', { n: currentIdx + 1, total: totalQ })}</p>
        </div>
        <div
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: 8,
            padding: '8px 14px',
            borderRadius: 10,
            background: 'var(--primary-soft)',
            color: 'var(--primary)',
            fontWeight: 700,
            fontSize: 14,
          }}
        >
          <Clock size={16} />
          {t('testing.timeLeft')}: {String(mins).padStart(2, '0')}:{String(secs).padStart(2, '0')}
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div style={{ marginBottom: 18 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12.5, marginBottom: 6 }}>
          <span style={{ color: 'var(--text-muted)' }}>{t('testing.progress')}</span>
          <span style={{ color: 'var(--primary)', fontWeight: 600 }}>{t('testing.percentDone', { pct: progressPct })}</span>
        </div>
        <div className="progress-track">
          <div className="progress-fill" style={{ width: `${progressPct}%` }} />
        </div>
      </div>

      {/* Сұрақтар нөмірлеу */}
      <div className="pill-group" style={{ marginBottom: 18 }}>
        {test.questions.map((item, idx) => {
          const qId = item.question_id!;
          const answered = (selectedMap[qId]?.length || 0) > 0 || (openMap[qId]?.trim().length || 0) > 0;
          const isCurr = idx === currentIdx;
          return (
            <button
              key={qId}
              type="button"
              onClick={() => setCurrentIdx(idx)}
              style={{
                width: 34,
                height: 34,
                borderRadius: 8,
                border: isCurr ? '2px solid var(--primary)' : '1px solid var(--border)',
                background: isCurr ? 'var(--primary)' : answered ? 'var(--primary-soft)' : '#fff',
                color: isCurr ? '#fff' : answered ? 'var(--primary)' : 'var(--text)',
                fontWeight: 600,
                fontSize: 13,
                cursor: 'pointer',
              }}
            >
              {idx + 1}
            </button>
          );
        })}
      </div>

      {q && (
        <div className="card" style={{ padding: 28, marginBottom: 20 }}>
          <div style={{ fontSize: 18, fontWeight: 700, marginBottom: 20, lineHeight: 1.45 }}>
            {currentIdx + 1}. {q.question_text}
          </div>

          {q.question_type === 'open' ? (
            <textarea
              className="form-textarea"
              rows={5}
              placeholder={t('testing.openPh')}
              value={openMap[q.question_id!] || ''}
              onChange={(e) => setOpenMap((prev) => ({ ...prev, [q.question_id!]: e.target.value }))}
            />
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {q.answers.map((a, aIdx) => {
                const isSelected = (selectedMap[q.question_id!] || []).includes(a.answer_id!);
                return (
                  <button
                    key={a.answer_id}
                    type="button"
                    onClick={() => toggleOption(q.question_id!, a.answer_id!, q.question_type === 'multiple')}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: 12,
                      width: '100%',
                      textAlign: 'left',
                      padding: '15px 18px',
                      borderRadius: 12,
                      border: isSelected ? '2px solid var(--primary)' : '1px solid var(--border)',
                      background: isSelected ? 'var(--primary-soft)' : '#fff',
                      color: 'var(--text)',
                      fontSize: 15,
                      fontWeight: isSelected ? 600 : 400,
                      cursor: 'pointer',
                    }}
                  >
                    <span
                      style={{
                        width: 22,
                        height: 22,
                        borderRadius: q.question_type === 'multiple' ? 6 : '50%',
                        border: isSelected ? '6px solid var(--primary)' : '1.5px solid #CBD5E1',
                        flexShrink: 0,
                      }}
                    />
                    <span>
                      {LETTERS[aIdx] ? `${LETTERS[aIdx]}) ` : ''}
                      {a.answer_text}
                    </span>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      )}

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
        <div style={{ display: 'flex', gap: 10 }}>
          <button
            className="btn btn-outline"
            disabled={currentIdx === 0}
            onClick={() => setCurrentIdx((i) => i - 1)}
          >
            <ChevronLeft size={16} /> {t('testing.prev')}
          </button>
          <button
            className="btn btn-primary"
            disabled={currentIdx >= totalQ - 1}
            onClick={() => setCurrentIdx((i) => i + 1)}
          >
            {t('testing.next')} <ChevronRight size={16} />
          </button>
        </div>

        <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>{savedAt ? t('testing.autosaved') : ''}</span>
        <button className="btn btn-soft" onClick={handleFinish} disabled={submitting}>
          {submitting ? t('testing.checking') : t('testing.finish')}
        </button>
      </div>
    </div>
  );
};
