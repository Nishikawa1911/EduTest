import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate, useParams } from 'react-router-dom';
import { Plus, Save, Edit3, Trash2, ArrowUp, ArrowDown, CheckCircle2, Play, RefreshCw, Copy, GripVertical, X } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api, apiErrorMessage } from '../api/client';
import { TestDetail, Question } from '../types';

export const TestEditorPage: React.FC = () => {
  const { testId } = useParams<{ testId: string }>();
  const navigate = useNavigate();
  const location = useLocation();
  const { t } = useTranslation();
  const [warnings, setWarnings] = useState<{ code: string; message: string }[]>(
    ((location.state as any)?.warnings as { code: string; message: string }[]) || []
  );
  const [dragIdx, setDragIdx] = useState<number | null>(null);
  const [regenIdx, setRegenIdx] = useState<number | null>(null);
  const [dirty, setDirty] = useState(false);

  const [test, setTest] = useState<TestDetail | null>(null);
  const [title, setTitle] = useState('');
  const [timeLimit, setTimeLimit] = useState(15);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [editingIdx, setEditingIdx] = useState<number | null>(null);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    if (!testId) return;
    api
      .get<TestDetail>(`/tests/${testId}`)
      .then((res) => {
        setTest(res.data);
        setTitle(res.data.title);
        setTimeLimit(res.data.time_limit_min);
        setQuestions(res.data.questions);
      })
      .catch((err) => setError(apiErrorMessage(err, 'editor.loadFailed')));
  }, [testId]);

  // Сақталмаған өзгерістер туралы ескерту
  useEffect(() => {
    const handler = (e: BeforeUnloadEvent) => {
      if (dirty) {
        e.preventDefault();
        e.returnValue = '';
      }
    };
    window.addEventListener('beforeunload', handler);
    return () => window.removeEventListener('beforeunload', handler);
  }, [dirty]);

  // Клиенттік валидация (сервер де тексереді)
  const validate = (): string | null => {
    if (!questions.length) return t('errors.test_empty');
    for (let i = 0; i < questions.length; i++) {
      const q = questions[i];
      const n = i + 1;
      const answers = q.answers.filter((a) => a.answer_text.trim());
      const correct = answers.filter((a) => a.is_correct).length;
      if (!q.question_text.trim()) return t('errors.question_text_empty', { n });
      if (q.question_type === 'open') {
        if (!answers.length) return t('errors.question_need_correct', { n });
        continue;
      }
      if (answers.length < 2) return t('errors.question_need_options', { n });
      if (correct < 1) return t('errors.question_need_correct', { n });
      if ((q.question_type === 'single' || q.question_type === 'true_false') && correct !== 1)
        return t('errors.question_single_one_correct', { n });
    }
    return null;
  };

  const handleSave = async () => {
    if (!testId) return;
    setMessage('');
    setError('');
    const problem = validate();
    if (problem) {
      setError(problem);
      return;
    }
    setSaving(true);
    try {
      const payload = {
        title: title.trim() || t('editor.untitled'),
        time_limit_min: timeLimit,
        questions: questions.map((q, idx) => ({
          question_id: q.question_id ?? null,
          question_text: q.question_text,
          question_type: q.question_type,
          order_no: idx + 1,
          points: q.points || 1,
          source_fragment: q.source_fragment || '',
          source_page: q.source_page || '',
          topic: q.topic || '',
          bloom_level: q.bloom_level || '',
          key_terms: q.key_terms || '',
          explanation: q.explanation || '',
          answers: q.answers.filter((a) => a.answer_text.trim()).map((a) => ({
            answer_text: a.answer_text,
            is_correct: a.is_correct,
          })),
        })),
      };
      const res = await api.put<TestDetail>(`/tests/${testId}`, payload);
      setTest(res.data);
      setQuestions(res.data.questions);
      setEditingIdx(null);
      setDirty(false);
      setMessage(t('editor.saved'));
    } catch (err: any) {
      setError(apiErrorMessage(err, 'editor.saveFailed'));
    } finally {
      setSaving(false);
    }
  };

  const markDirty = () => setDirty(true);

  const addQuestion = () => {
    markDirty();
    const newQ: Question = {
      question_text: t('editor.newQuestionText'),
      question_type: 'single',
      order_no: questions.length + 1,
      points: 1,
      source_fragment: '',
      explanation: '',
      answers: [
        { answer_text: t('editor.optCorrect'), is_correct: true },
        { answer_text: t('editor.optWrong', { n: 1 }), is_correct: false },
        { answer_text: t('editor.optWrong', { n: 2 }), is_correct: false },
        { answer_text: t('editor.optWrong', { n: 3 }), is_correct: false },
      ],
    };
    setQuestions((prev) => [...prev, newQ]);
    setEditingIdx(questions.length);
  };

  const deleteQuestion = (idx: number) => {
    markDirty();
    setQuestions((prev) => prev.filter((_, i) => i !== idx));
    if (editingIdx === idx) setEditingIdx(null);
  };

  const moveQuestion = (idx: number, dir: -1 | 1) => {
    markDirty();
    const target = idx + dir;
    if (target < 0 || target >= questions.length) return;
    const copy = [...questions];
    const [item] = copy.splice(idx, 1);
    copy.splice(target, 0, item);
    setQuestions(copy);
  };

  const updateQuestionField = (idx: number, patch: Partial<Question>) => {
    markDirty();
    setQuestions((prev) => prev.map((q, i) => (i === idx ? { ...q, ...patch } : q)));
  };

  const updateAnswer = (qIdx: number, aIdx: number, text: string, isCorrect?: boolean) => {
    markDirty();
    setQuestions((prev) =>
      prev.map((q, i) => {
        if (i !== qIdx) return q;
        const nextAnswers = q.answers.map((a, j) => {
          if (isCorrect !== undefined && (q.question_type === 'single' || q.question_type === 'true_false')) {
            return { ...a, is_correct: j === aIdx ? isCorrect : false };
          }
          if (j !== aIdx) return a;
          return {
            ...a,
            answer_text: text,
            is_correct: isCorrect !== undefined ? isCorrect : a.is_correct,
          };
        });
        return { ...q, answers: nextAnswers };
      })
    );
  };

  const addOption = (qIdx: number) => {
    markDirty();
    setQuestions((prev) =>
      prev.map((q, i) =>
        i === qIdx && q.answers.length < 6
          ? { ...q, answers: [...q.answers, { answer_text: t('editor.optWrong', { n: q.answers.length }), is_correct: false }] }
          : q
      )
    );
  };

  const removeOption = (qIdx: number, aIdx: number) => {
    markDirty();
    setQuestions((prev) =>
      prev.map((q, i) => (i === qIdx && q.answers.length > 2 ? { ...q, answers: q.answers.filter((_, j) => j !== aIdx) } : q))
    );
  };

  const duplicateQuestion = (idx: number) => {
    markDirty();
    setQuestions((prev) => {
      const copy = JSON.parse(JSON.stringify(prev[idx])) as Question;
      delete copy.question_id;
      const next = [...prev];
      next.splice(idx + 1, 0, copy);
      return next;
    });
  };

  const handleDrop = (target: number) => {
    if (dragIdx === null || dragIdx === target) return;
    markDirty();
    setQuestions((prev) => {
      const copy = [...prev];
      const [item] = copy.splice(dragIdx, 1);
      copy.splice(target, 0, item);
      return copy;
    });
    setDragIdx(null);
  };

  // Тек осы бір сұрақты қайта генерациялау (қалған сұрақтар өзгермейді)
  const regenerateQuestion = async (idx: number) => {
    if (!testId) return;
    setRegenIdx(idx);
    setError('');
    try {
      const q = questions[idx];
      const res = await api.post<Question>(`/ai-generator/tests/${testId}/regenerate-question`, {
        question_type: q.question_type,
        avoid_texts: questions.map((x) => x.question_text),
      });
      markDirty();
      setQuestions((prev) =>
        prev.map((old, i) => (i === idx ? { ...res.data, order_no: old.order_no, question_id: old.question_id } : old))
      );
    } catch (err) {
      setError(apiErrorMessage(err, 'generator.failed'));
    } finally {
      setRegenIdx(null);
    }
  };

  if (!test) {
    return <div style={{ padding: 24, color: 'var(--text-muted)' }}>{error || t('common.loading')}</div>;
  }

  return (
    <div>
      <div className="page-header">
        <div style={{ flex: 1, minWidth: 260 }}>
          <h1 className="page-title">{t('editor.title', { title })}</h1>
          <p className="page-subtitle">{t('editor.subtitle')}</p>
        </div>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <button className="btn btn-outline" onClick={addQuestion}>
            <Plus size={16} /> {t('editor.addQuestion')}
          </button>
          <button className="btn btn-soft" onClick={() => navigate(`/testing/${test.test_id}`)}>
            <Play size={16} /> {t('editor.takeTest')}
          </button>
          <button className="btn btn-primary" onClick={handleSave} disabled={saving}>
            <Save size={16} /> {saving ? t('common.saving') : t('editor.saveTest')}
          </button>
        </div>
      </div>

      {warnings.map((w) => (
        <div key={w.code} className="alert" style={{ display: 'flex', justifyContent: 'space-between', gap: 10 }}>
          <span>{w.message}</span>
          <button className="btn btn-outline btn-sm" onClick={() => setWarnings((ws) => ws.filter((x) => x.code !== w.code))}>
            <X size={14} />
          </button>
        </div>
      ))}
      {message && <div className="alert alert-success">{message}</div>}
      {error && <div className="alert alert-error">{error}</div>}

      <div className="card" style={{ marginBottom: 20 }}>
        <div className="two-col-grid">
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label">{t('editor.testTitle')}</label>
            <input
              className="form-input"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label">{t('editor.timeLimit')}</label>
            <input
              className="form-input"
              type="number"
              min={1}
              max={180}
              value={timeLimit}
              onChange={(e) => setTimeLimit(Number(e.target.value))}
            />
          </div>
        </div>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
        {questions.map((q, idx) => {
          const isEditing = editingIdx === idx;
          return (
            <div
              key={q.question_id ?? `new-${idx}`}
              className="card"
              draggable={!isEditing}
              onDragStart={() => setDragIdx(idx)}
              onDragOver={(e) => e.preventDefault()}
              onDrop={() => handleDrop(idx)}
              onDragEnd={() => setDragIdx(null)}
              style={{ opacity: dragIdx === idx ? 0.5 : 1 }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12, flexWrap: 'wrap', gap: 8 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <span title={t('editor.dragHint')} style={{ cursor: 'grab', color: 'var(--text-muted)', display: 'inline-flex' }}>
                    <GripVertical size={16} />
                  </span>
                  <span style={{ fontWeight: 700, color: 'var(--primary)', fontSize: 13.5 }}>
                    {t('editor.questionNo', { n: idx + 1 })} • {t(`qtypes.${q.question_type}`)}
                  </span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                  <button className="btn btn-outline btn-sm" onClick={() => moveQuestion(idx, -1)} disabled={idx === 0}>
                    <ArrowUp size={14} />
                  </button>
                  <button className="btn btn-outline btn-sm" onClick={() => moveQuestion(idx, 1)} disabled={idx === questions.length - 1}>
                    <ArrowDown size={14} />
                  </button>
                  <button
                    className="btn btn-outline btn-sm"
                    onClick={() => regenerateQuestion(idx)}
                    disabled={regenIdx !== null || !test.material_id}
                    title={t('editor.regenerate')}
                  >
                    <RefreshCw size={14} /> {regenIdx === idx ? t('common.wait') : t('editor.regenerate')}
                  </button>
                  <button className="btn btn-outline btn-sm" onClick={() => duplicateQuestion(idx)} title={t('editor.duplicate')}>
                    <Copy size={14} />
                  </button>
                  <button className="btn btn-outline btn-sm" onClick={() => setEditingIdx(isEditing ? null : idx)}>
                    <Edit3 size={14} /> {isEditing ? t('editor.done') : t('common.edit')}
                  </button>
                  <button className="btn btn-danger-ghost btn-sm" onClick={() => deleteQuestion(idx)}>
                    <Trash2 size={14} /> {t('common.delete')}
                  </button>
                </div>
              </div>

              {isEditing ? (
                <div style={{ background: 'var(--bg)', padding: 16, borderRadius: 12 }}>
                  <div className="two-col-grid" style={{ marginBottom: 12 }}>
                    <div>
                      <label className="form-label">{t('editor.questionType')}</label>
                      <select
                        className="form-select"
                        value={q.question_type}
                        onChange={(e) => {
                          const nextType = e.target.value as Question['question_type'];
                          let nextAnswers = q.answers;
                          if (nextType === 'true_false') {
                            nextAnswers = [
                              { answer_text: t('tf.true', { lng: test.language }), is_correct: true },
                              { answer_text: t('tf.false', { lng: test.language }), is_correct: false },
                            ];
                          } else if (nextType === 'open') {
                            nextAnswers = [{ answer_text: q.answers[0]?.answer_text || t('editor.referenceAnswer'), is_correct: true }];
                          }
                          updateQuestionField(idx, { question_type: nextType, answers: nextAnswers });
                        }}
                      >
                        <option value="single">{t('qtypes.single')}</option>
                        <option value="multiple">{t('qtypes.multiple')}</option>
                        <option value="true_false">{t('qtypes.true_false')}</option>
                        <option value="open">{t('qtypes.open')}</option>
                      </select>
                    </div>
                    <div>
                      <label className="form-label">{t('editor.points')}</label>
                      <input
                        className="form-input"
                        type="number"
                        min={1}
                        max={10}
                        value={q.points}
                        onChange={(e) => updateQuestionField(idx, { points: Number(e.target.value) })}
                      />
                    </div>
                  </div>

                  <div className="form-group">
                    <label className="form-label">{t('editor.questionText')}</label>
                    <textarea
                      className="form-textarea"
                      rows={2}
                      value={q.question_text}
                      onChange={(e) => updateQuestionField(idx, { question_text: e.target.value })}
                    />
                  </div>

                  <div className="form-group">
                    <label className="form-label">
                      {q.question_type === 'open' ? t('editor.referenceAnswer') : t('editor.optionsHint')}
                    </label>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                      {q.answers.map((a, aIdx) => (
                        <div key={aIdx} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                          {q.question_type !== 'open' && (
                            <input
                              type={q.question_type === 'multiple' ? 'checkbox' : 'radio'}
                              name={`q_${idx}_correct`}
                              checked={a.is_correct}
                              onChange={(e) => updateAnswer(idx, aIdx, a.answer_text, e.target.checked)}
                              style={{ width: 17, height: 17, accentColor: 'var(--primary)' }}
                            />
                          )}
                          <input
                            className="form-input"
                            value={a.answer_text}
                            onChange={(e) => updateAnswer(idx, aIdx, e.target.value)}
                          />
                          {q.question_type !== 'open' && q.question_type !== 'true_false' && q.answers.length > 2 && (
                            <button className="btn btn-danger-ghost btn-sm" onClick={() => removeOption(idx, aIdx)} title={t('editor.removeOption')}>
                              <X size={14} />
                            </button>
                          )}
                        </div>
                      ))}
                    </div>
                    {(q.question_type === 'single' || q.question_type === 'multiple') && q.answers.length < 6 && (
                      <button className="btn btn-soft btn-sm" style={{ marginTop: 8 }} onClick={() => addOption(idx)}>
                        <Plus size={14} /> {t('editor.addOption')}
                      </button>
                    )}
                  </div>

                  <div className="form-group">
                    <label className="form-label">{t('editor.source')}</label>
                    <textarea
                      className="form-textarea"
                      rows={2}
                      value={q.source_fragment || ''}
                      onChange={(e) => updateQuestionField(idx, { source_fragment: e.target.value })}
                    />
                  </div>

                  <div className="form-group" style={{ marginBottom: 0 }}>
                    <label className="form-label">{t('editor.explanation')}</label>
                    <input
                      className="form-input"
                      value={q.explanation || ''}
                      onChange={(e) => updateQuestionField(idx, { explanation: e.target.value })}
                    />
                  </div>
                </div>
              ) : (
                <>
                  <div style={{ fontWeight: 600, fontSize: 15.5, marginBottom: 14 }}>{q.question_text}</div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                    {q.answers.map((a, aIdx) => (
                      <div
                        key={aIdx}
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          padding: '10px 14px',
                          borderRadius: 10,
                          border: a.is_correct ? '1.5px solid var(--primary)' : '1px solid var(--border)',
                          background: a.is_correct ? 'var(--primary-soft)' : '#fff',
                        }}
                      >
                        <div style={{ display: 'flex', alignItems: 'center', gap: 10, fontSize: 14 }}>
                          {a.is_correct ? (
                            <CheckCircle2 size={17} color="var(--primary)" />
                          ) : (
                            <span
                              style={{
                                width: 16,
                                height: 16,
                                borderRadius: '50%',
                                border: '1.5px solid #CBD5E1',
                                display: 'inline-block',
                              }}
                            />
                          )}
                          <span>{a.answer_text}</span>
                        </div>
                        {a.is_correct && (
                          <span style={{ fontSize: 12.5, fontWeight: 600, color: 'var(--primary)' }}>
                            {t('editor.correctAnswer')}
                          </span>
                        )}
                      </div>
                    ))}
                  </div>
                  {(q.bloom_level || q.topic) && (
                    <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginTop: 12 }}>
                      {q.bloom_level && <span className="badge badge-soft">{t(`bloom.${q.bloom_level}`, { defaultValue: q.bloom_level })}</span>}
                      {q.topic && <span className="badge badge-soft">{q.topic}</span>}
                    </div>
                  )}
                  {q.source_fragment && (
                    <div style={{ marginTop: 12, fontSize: 12.5, color: 'var(--text-muted)' }}>
                      <b>{t('editor.source')}{q.source_page ? ` (${q.source_page})` : ''}:</b> {q.source_fragment}
                    </div>
                  )}
                </>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
