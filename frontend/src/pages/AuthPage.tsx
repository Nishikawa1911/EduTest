import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import { apiErrorMessage } from '../api/client';
import { LanguageSwitcher } from '../components/LanguageSwitcher';

export const AuthPage: React.FC = () => {
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState<'student' | 'teacher'>('student');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const { t } = useTranslation();
  const { login, register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      if (mode === 'login') {
        await login(email, password);
      } else {
        await register(fullName, email, password, role);
      }
      navigate('/');
    } catch (err: any) {
      setError(apiErrorMessage(err, 'auth.failed'));
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = () => {
    setMode('login');
    setEmail('adilet.kairatuly@edu.kz');
    setPassword('password123');
    setError('');
  };

  return (
    <div
      style={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: 20,
        background: 'var(--bg)',
      }}
    >
      <div className="card" style={{ width: '100%', maxWidth: 430, padding: 32 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10, marginBottom: 20, flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <div className="logo-badge">AI</div>
            <span className="logo-title" style={{ fontSize: 18 }}>AI Quiz Generator</span>
          </div>
          <LanguageSwitcher />
        </div>

        <h1 style={{ fontSize: 22, fontWeight: 700, marginBottom: 6 }}>
          {mode === 'login' ? t('auth.loginTitle') : t('auth.registerTitle')}
        </h1>
        <p style={{ fontSize: 13.5, color: 'var(--text-muted)', marginBottom: 20 }}>
          {t('auth.subtitle')}
        </p>

        <div className="pill-group" style={{ marginBottom: 20 }}>
          <button
            type="button"
            className={`pill-btn ${mode === 'login' ? 'active' : ''}`}
            style={{ flex: 1 }}
            onClick={() => { setMode('login'); setError(''); }}
          >
            {t('auth.signIn')}
          </button>
          <button
            type="button"
            className={`pill-btn ${mode === 'register' ? 'active' : ''}`}
            style={{ flex: 1 }}
            onClick={() => { setMode('register'); setError(''); }}
          >
            {t('auth.signUp')}
          </button>
        </div>

        {error && <div className="alert alert-error">{error}</div>}

        <form onSubmit={handleSubmit}>
          {mode === 'register' && (
            <>
              <div className="form-group">
                <label className="form-label">{t('auth.fullName')}</label>
                <input
                  className="form-input"
                  type="text"
                  required
                  placeholder={t('auth.fullNamePh')}
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                />
              </div>
              <div className="form-group">
                <label className="form-label">{t('auth.role')}</label>
                <select
                  className="form-select"
                  value={role}
                  onChange={(e) => setRole(e.target.value as 'student' | 'teacher')}
                >
                  <option value="student">{t('roles.student')}</option>
                  <option value="teacher">{t('roles.teacher')}</option>
                </select>
              </div>
            </>
          )}

          <div className="form-group">
            <label className="form-label">{t('auth.email')}</label>
            <input
              className="form-input"
              type="email"
              required
              placeholder="name@edu.kz"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>

          <div className="form-group">
            <label className="form-label">{t('auth.password')}</label>
            <input
              className="form-input"
              type="password"
              required
              minLength={8}
              placeholder={t('auth.passwordPh')}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>

          <button
            className="btn btn-primary"
            type="submit"
            disabled={submitting}
            style={{ width: '100%', marginTop: 6 }}
          >
            {submitting ? t('common.wait') : mode === 'login' ? t('auth.signIn') : t('auth.createAccount')}
          </button>
        </form>

        <div style={{ marginTop: 18, paddingTop: 16, borderTop: '1px solid var(--border)', textAlign: 'center' }}>
          <button type="button" className="btn btn-soft btn-sm" onClick={fillDemo} style={{ width: '100%' }}>
            {t('auth.fillDemo')} (adilet.kairatuly@edu.kz)
          </button>
        </div>
      </div>
    </div>
  );
};
