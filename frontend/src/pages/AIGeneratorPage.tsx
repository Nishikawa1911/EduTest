import React, { useEffect, useRef, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Sparkles, Eye, Check, Loader2 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api, apiErrorMessage } from '../api/client';
import { Material, GenerationJob } from '../types';

const QUESTION_COUNTS = [5, 10, 15, 20, 30] as const;
const DIFFICULTIES = ['easy', 'medium', 'hard'] as const;
const LANGUAGES = ['kk', 'ru', 'en'] as const;
const QUESTION_TYPES = ['single', 'multiple', 'true_false', 'open'] as const;

export const AIGeneratorPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();

  const [materials, setMaterials] = useState<Material[]>([]);
  const [sourceMode, setSourceMode] = useState<'existing' | 'new'>('existing');
  const [selectedMaterialId, setSelectedMaterialId] = useState<number | ''>('');
  const [questionCount, setQuestionCount] = useState<number>(15);
  const [difficulty, setDifficulty] = useState<'easy' | 'medium' | 'hard'>('medium');
  // Генерация тілі интерфейс тілінен тәуелсіз: бастапқыда интерфейс тіліне тең, бірақ бөлек таңдалады
  const [language, setLanguage] = useState<'kk' | 'ru' | 'en'>(() => (i18n.language as 'kk' | 'ru' | 'en') || 'kk');
  const [topics, setTopics] = useState<string[]>([]);
  const [materialLang, setMaterialLang] = useState('');
  const pollRef = useRef<number | null>(null);
  const [questionTypes, setQuestionTypes] = useState<string[]>(['single', 'multiple', 'true_false']);
  const [topic, setTopic] = useState('');
  const [error, setError] = useState('');
  const [previewText, setPreviewText] = useState<string | null>(null);

  // Генерация процесі (Сурет 2.7)
  const [generating, setGenerating] = useState(false);
  const [genStep, setGenStep] = useState(1);
  const [genProgress, setGenProgress] = useState(0);

  const loadMaterials = async (selectId?: number) => {
    try {
      const res = await api.get<Material[]>('/materials');
      setMaterials(res.data);
      if (selectId) {
        setSelectedMaterialId(selectId);
      } else if (res.data.length > 0 && !selectedMaterialId) {
        setSelectedMaterialId(res.data[0].material_id);
      }
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  };

  useEffect(() => {
    const paramId = Number(searchParams.get('materialId'));
    loadMaterials(paramId || undefined);
    return () => {
      if (pollRef.current) window.clearTimeout(pollRef.current);
    };
  }, []);

  // Таңдалған материалдың тақырыптары (чиптер) — материал өзгерген сайын жаңарады
  useEffect(() => {
    setTopics([]);
    setMaterialLang('');
    if (!selectedMaterialId) return;
    api
      .get<{ topics: string[]; material_language: string }>(`/ai-generator/topics/${selectedMaterialId}`)
      .then((res) => {
        setTopics(res.data.topics);
        setMaterialLang(res.data.material_language);
      })
      .catch(() => undefined);
  }, [selectedMaterialId]);

  const toggleType = (key: string) => {
    setQuestionTypes((prev) => {
      if (prev.includes(key)) {
        return prev.length > 1 ? prev.filter((k) => k !== key) : prev;
      }
      return [...prev, key];
    });
  };

  const handleNewFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError('');
    const formData = new FormData();
    formData.append('file', file);
    try {
      const res = await api.post<Material>('/materials/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      await loadMaterials(res.data.material_id);
      setSourceMode('existing');
    } catch (err: any) {
      setError(apiErrorMessage(err, 'materials.uploadFailed'));
    }
  };

  const handlePreview = async () => {
    if (!selectedMaterialId) return;
    try {
      const res = await api.get<Material>(`/materials/${selectedMaterialId}`);
      setPreviewText(res.data.extracted_text || '');
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  };

  const handleGenerate = async () => {
    if (!selectedMaterialId) {
      setError(t('generator.selectMaterialFirst'));
      return;
    }
    setError('');
    try {
      // 422 (тақырып табылмады, материал тым қысқа) бірден формада көрсетіледі
      const res = await api.post<GenerationJob>('/ai-generator/generate', {
        material_id: Number(selectedMaterialId),
        topic: topic.trim(),
        question_count: questionCount,
        difficulty,
        language,
        question_types: questionTypes,
        time_limit_min: Math.max(5, questionCount),
      });
      setGenerating(true);
      setGenStep(1);
      setGenProgress(res.data.progress);
      pollJob(res.data.job_id);
    } catch (err: any) {
      setGenerating(false);
      setError(apiErrorMessage(err, 'generator.failed'));
    }
  };

  // Нақты прогресс: серверден әр 0.7 с сайын оқылады (кезеңдер мен пайыз — backend-тен)
  const pollJob = (jobId: string) => {
    const tick = async () => {
      try {
        const res = await api.get<GenerationJob>(`/ai-generator/jobs/${jobId}`);
        const job = res.data;
        setGenStep(job.stage);
        setGenProgress(job.progress);
        if (job.status === 'done' && job.test_id) {
          setGenStep(5);
          setGenProgress(100);
          window.setTimeout(
            () => navigate(`/tests/${job.test_id}/edit`, { state: { warnings: job.warnings } }),
            500
          );
          return;
        }
        if (job.status === 'failed') {
          setGenerating(false);
          setError(job.error_message || t('generator.failed'));
          return;
        }
      } catch (err) {
        setGenerating(false);
        setError(apiErrorMessage(err, 'generator.failed'));
        return;
      }
      pollRef.current = window.setTimeout(tick, 700);
    };
    pollRef.current = window.setTimeout(tick, 400);
  };

  const selectedMaterial = materials.find((m) => m.material_id === Number(selectedMaterialId));

  if (generating) {
    const steps = [
      t('generator.step1'),
      t('generator.step2'),
      t('generator.step3', { count: questionCount }),
      t('generator.step4'),
      t('generator.step5'),
    ];
    const progressPct = Math.min(100, genProgress);

    return (
      <div>
        <div className="page-header">
          <div>
            <h1 className="page-title">{t('generator.processTitle')}</h1>
            <p className="page-subtitle">{t('generator.processSubtitle')}</p>
          </div>
        </div>

        <div className="card" style={{ maxWidth: 680, margin: '28px auto', padding: 32 }}>
          <div style={{ textAlign: 'center', marginBottom: 24 }}>
            <div
              style={{
                width: 56,
                height: 56,
                borderRadius: 16,
                background: 'var(--primary-soft)',
                color: 'var(--primary)',
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                marginBottom: 14,
              }}
            >
              <Sparkles size={26} />
            </div>
            <h2 style={{ fontSize: 20, fontWeight: 700, marginBottom: 4 }}>
              {t('generator.building')}
            </h2>
            <p style={{ fontSize: 13.5, color: 'var(--text-muted)' }}>
              {selectedMaterial?.file_name} • {t('common.questionsCount', { count: questionCount })} •{' '}
              {t(`difficulty.${difficulty}`)} • {t(`langs.${language}`)}
            </p>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginBottom: 22 }}>
            {steps.map((label, idx) => {
              const stepNum = idx + 1;
              const isDone = genStep > stepNum || (stepNum === 5 && genStep === 5);
              const isCurrent = genStep === stepNum && stepNum < 5;
              return (
                <div
                  key={label}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    padding: '12px 16px',
                    borderRadius: 10,
                    background: isCurrent ? '#fff' : 'var(--bg)',
                    border: isCurrent ? '1.5px solid var(--primary)' : '1px solid var(--border)',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10, fontSize: 14, fontWeight: 500 }}>
                    {isDone ? (
                      <Check size={16} color="var(--primary)" />
                    ) : isCurrent ? (
                      <Loader2 size={16} color="var(--primary)" />
                    ) : (
                      <span style={{ width: 16, textAlign: 'center', color: 'var(--text-muted)' }}>•</span>
                    )}
                    <span style={{ color: !isDone && !isCurrent ? 'var(--text-muted)' : 'var(--text)' }}>
                      {label}
                    </span>
                  </div>
                  <span style={{ fontSize: 12.5, fontWeight: 600, color: isDone || isCurrent ? 'var(--primary)' : 'var(--text-muted)' }}>
                    {isDone ? t('generator.stDone') : isCurrent ? t('generator.stRunning') : t('generator.stWaiting')}
                  </span>
                </div>
              );
            })}
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13, marginBottom: 6 }}>
            <span style={{ color: 'var(--text-muted)' }}>{t('generator.totalProgress')}</span>
            <span style={{ fontWeight: 700, color: 'var(--primary)' }}>{progressPct}%</span>
          </div>
          <div className="progress-track">
            <div className="progress-fill" style={{ width: `${progressPct}%` }} />
          </div>
        </div>
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">{t('generator.title')}</h1>
          <p className="page-subtitle">{t('generator.subtitle')}</p>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="card">
        <div className="two-col-grid" style={{ gap: 28 }}>
          <div>
            <div className="form-group">
              <label className="form-label">{t('generator.s1')}</label>
              <div className="pill-group" style={{ marginBottom: 12 }}>
                <button
                  type="button"
                  className={`pill-btn ${sourceMode === 'existing' ? 'active' : ''}`}
                  onClick={() => setSourceMode('existing')}
                >
                  {t('generator.existing')}
                </button>
                <button
                  type="button"
                  className={`pill-btn ${sourceMode === 'new' ? 'active' : ''}`}
                  onClick={() => setSourceMode('new')}
                >
                  {t('generator.newFile')}
                </button>
              </div>

              {sourceMode === 'existing' ? (
                <div style={{ display: 'flex', gap: 10 }}>
                  <select
                    className="form-select"
                    value={selectedMaterialId}
                    onChange={(e) => setSelectedMaterialId(Number(e.target.value))}
                  >
                    <option value="">{t('generator.chooseMaterial')}</option>
                    {materials.map((m) => (
                      <option key={m.material_id} value={m.material_id}>
                        {m.file_name} ({m.file_type})
                      </option>
                    ))}
                  </select>
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    onClick={handlePreview}
                    disabled={!selectedMaterialId}
                    style={{ whiteSpace: 'nowrap' }}
                  >
                    <Eye size={14} /> {t('generator.preview')}
                  </button>
                </div>
              ) : (
                <input
                  type="file"
                  accept=".pdf,.docx,.pptx,.txt"
                  className="form-input"
                  onChange={handleNewFileUpload}
                />
              )}
            </div>

            <div className="form-group">
              <label className="form-label">{t('generator.s2')}</label>
              <div className="pill-group">
                {QUESTION_COUNTS.map((cnt) => (
                  <button
                    key={cnt}
                    type="button"
                    className={`pill-btn ${questionCount === cnt ? 'active' : ''}`}
                    onClick={() => setQuestionCount(cnt)}
                  >
                    {cnt}
                  </button>
                ))}
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">{t('generator.s3')}</label>
              <div className="pill-group">
                {DIFFICULTIES.map((d) => (
                  <button
                    key={d}
                    type="button"
                    className={`pill-btn ${difficulty === d ? 'active' : ''}`}
                    onClick={() => setDifficulty(d)}
                  >
                    {t(`difficulty.${d}`)}
                  </button>
                ))}
              </div>
            </div>

            <div className="form-group" style={{ marginBottom: 0 }}>
              <label className="form-label">{t('generator.s4')}</label>
              <div className="pill-group">
                {LANGUAGES.map((l) => (
                  <button
                    key={l}
                    type="button"
                    className={`pill-btn ${language === l ? 'active' : ''}`}
                    onClick={() => setLanguage(l)}
                  >
                    {t(`langs.${l}`)}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
            <div>
              <div className="form-group">
                <label className="form-label">{t('generator.s5')}</label>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginTop: 6 }}>
                  {QUESTION_TYPES.map((qt) => {
                    const checked = questionTypes.includes(qt);
                    return (
                      <label
                        key={qt}
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          gap: 10,
                          cursor: 'pointer',
                          fontSize: 14.5,
                        }}
                      >
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => toggleType(qt)}
                          style={{ width: 17, height: 17, accentColor: 'var(--primary)' }}
                        />
                        <span>{t(`qtypes.${qt}`)}</span>
                      </label>
                    );
                  })}
                </div>
              </div>

              <div className="form-group">
                <label className="form-label">{t('generator.s6')}</label>
                <input
                  className="form-input"
                  type="text"
                  placeholder={t('generator.topicPh')}
                  value={topic}
                  onChange={(e) => setTopic(e.target.value)}
                />
                <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 6 }}>{t('generator.topicHint')}</div>
                {topics.length > 0 && (
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 8 }}>
                    {topics.map((tp) => (
                      <button
                        key={tp}
                        type="button"
                        className={`pill-btn ${topic === tp ? 'active' : ''}`}
                        style={{ fontSize: 12, padding: '4px 10px', border: '1px solid var(--border)', borderRadius: 999 }}
                        onClick={() => setTopic(topic === tp ? '' : tp)}
                      >
                        {tp}
                      </button>
                    ))}
                  </div>
                )}
                {materialLang && materialLang !== language && (
                  <div className="alert" style={{ marginTop: 10, fontSize: 12.5, padding: '8px 12px' }}>
                    {t('generator.langNote', { material: t(`langs.${materialLang}`), test: t(`langs.${language}`) })}
                  </div>
                )}
              </div>
            </div>

            <button
              type="button"
              className="btn btn-primary"
              style={{ width: '100%', padding: '13px 20px', fontSize: 15 }}
              onClick={handleGenerate}
            >
              <Sparkles size={18} />
              {t('generator.generateBtn')}
            </button>
          </div>
        </div>
      </div>

      {previewText !== null && (
        <div className="card" style={{ marginTop: 20 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
            <div className="card-title" style={{ marginBottom: 0 }}>{t('generator.previewTitle')}</div>
            <button className="btn btn-outline btn-sm" onClick={() => setPreviewText(null)}>
              {t('common.close')}
            </button>
          </div>
          <div
            style={{
              background: 'var(--bg)',
              padding: 14,
              borderRadius: 10,
              maxHeight: 240,
              overflowY: 'auto',
              whiteSpace: 'pre-wrap',
              fontSize: 13.5,
            }}
          >
            {previewText}
          </div>
        </div>
      )}
    </div>
  );
};
