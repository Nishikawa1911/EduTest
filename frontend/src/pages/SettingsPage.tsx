import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { LogOut, Save, Camera, Trash2 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api, apiErrorMessage, formatDate } from '../api/client';
import { Avatar } from '../components/Avatar';
import { isLang } from '../i18n';
import { useAuth } from '../context/AuthContext';
import { ProfileData, User } from '../types';

const AVATAR_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
const AVATAR_MAX = 2 * 1024 * 1024;

export const SettingsPage: React.FC = () => {
  const { logout, refreshUser } = useAuth();
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const fileRef = useRef<HTMLInputElement>(null);
  const [avatarBusy, setAvatarBusy] = useState(false);

  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get<ProfileData>('/profile')
      .then((res) => {
        setProfile(res.data);
        setFullName(res.data.user.full_name);
        setEmail(res.data.user.email);
      })
      .catch((err) => setError(apiErrorMessage(err)));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setMessage('');
    setError('');
    try {
      await api.put('/profile', {
        full_name: fullName,
        email,
        new_password: newPassword.trim() ? newPassword : null,
        interface_lang: isLang(i18n.language) ? i18n.language : 'kk',
      });
      setNewPassword('');
      await refreshUser();
      const fresh = await api.get<ProfileData>('/profile');
      setProfile(fresh.data);
      setMessage(t('settings.saved'));
    } catch (err: any) {
      setError(apiErrorMessage(err, 'settings.saveFailed'));
    } finally {
      setSaving(false);
    }
  };

  const applyUser = (u: User) => {
    localStorage.setItem('edutest_user', JSON.stringify(u));
    setProfile((p) => (p ? { ...p, user: u } : p));
    return refreshUser();
  };

  const handleAvatarPick = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    setError('');
    setMessage('');
    if (!AVATAR_TYPES.includes(file.type)) {
      setError(t('errors.avatar_type_not_allowed'));
      return;
    }
    if (file.size > AVATAR_MAX) {
      setError(t('errors.avatar_too_large', { mb: 2 }));
      return;
    }
    const fd = new FormData();
    fd.append('file', file);
    setAvatarBusy(true);
    try {
      const res = await api.post<User>('/profile/avatar', fd, { headers: { 'Content-Type': 'multipart/form-data' } });
      await applyUser(res.data);
      setMessage(t('settings.avatarSaved'));
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setAvatarBusy(false);
    }
  };

  const handleAvatarRemove = async () => {
    setAvatarBusy(true);
    setError('');
    try {
      const res = await api.delete<User>('/profile/avatar');
      await applyUser(res.data);
      setMessage(t('settings.avatarRemoved'));
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setAvatarBusy(false);
    }
  };

  if (!profile) {
    return <div style={{ padding: 24, color: error ? 'var(--danger)' : 'var(--text-muted)' }}>{error || t('common.loading')}</div>;
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">{t('settings.title')}</h1>
          <p className="page-subtitle">{t('settings.subtitle')}</p>
        </div>
        <button
          className="btn btn-outline"
          onClick={() => { logout(); navigate('/auth'); }}
        >
          <LogOut size={16} /> {t('nav.logout')}
        </button>
      </div>

      {message && <div className="alert alert-success">{message}</div>}
      {error && <div className="alert alert-error">{error}</div>}

      <div className="two-col-grid" style={{ marginBottom: 22 }}>
        <div className="card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
            <Avatar name={profile.user.full_name} url={profile.user.avatar_url} size={68} />
            <div>
              <h2 style={{ fontSize: 20, fontWeight: 700 }}>{profile.user.full_name}</h2>
              <div style={{ fontSize: 13.5, color: 'var(--text-muted)', margin: '4px 0 8px' }}>
                {profile.user.email}
              </div>
              <span className="badge badge-soft">{t(`roles.${profile.user.role}`)}</span>
            </div>
          </div>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 16 }}>
            <input ref={fileRef} type="file" accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp" style={{ display: 'none' }} onChange={handleAvatarPick} />
            <button type="button" className="btn btn-soft btn-sm" disabled={avatarBusy} onClick={() => fileRef.current?.click()}>
              <Camera size={14} /> {avatarBusy ? t('common.wait') : t('settings.uploadAvatar')}
            </button>
            {profile.user.avatar_url && (
              <button type="button" className="btn btn-danger-ghost btn-sm" disabled={avatarBusy} onClick={handleAvatarRemove}>
                <Trash2 size={14} /> {t('settings.removeAvatar')}
              </button>
            )}
          </div>
          <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 6 }}>{t('settings.avatarHint')}</div>
          <div style={{ borderTop: '1px solid var(--border)', paddingTop: 14, marginTop: 18, fontSize: 13, color: 'var(--text-muted)' }}>
            {t('settings.registeredOn', { date: formatDate(profile.user.created_at) })} • {t('settings.activeAccount')}
          </div>
        </div>

        <div className="card">
          <div className="card-title">{t('settings.stats')}</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 14 }}>
              <span style={{ color: 'var(--text-muted)' }}>{t('settings.testsCreated')}</span>
              <span style={{ fontWeight: 700 }}>{profile.stats.tests_created}</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 14 }}>
              <span style={{ color: 'var(--text-muted)' }}>{t('settings.materialsUploaded')}</span>
              <span style={{ fontWeight: 700 }}>{profile.stats.materials_uploaded}</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 14 }}>
              <span style={{ color: 'var(--text-muted)' }}>{t('settings.testsTaken')}</span>
              <span style={{ fontWeight: 700 }}>{profile.stats.tests_taken}</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 14 }}>
              <span style={{ color: 'var(--text-muted)' }}>{t('settings.avgProgress')}</span>
              <span style={{ fontWeight: 700, color: 'var(--primary)' }}>
                {profile.stats.average_percent.toFixed(1).replace('.', ',')}%
              </span>
            </div>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-title">{t('settings.accountSettings')}</div>
        <form onSubmit={handleSave}>
          <div className="two-col-grid">
            <div className="form-group">
              <label className="form-label">{t('auth.fullName')}</label>
              <input
                className="form-input"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
              />
            </div>
            <div className="form-group">
              <label className="form-label">{t('auth.email')}</label>
              <input
                className="form-input"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
            <div className="form-group">
              <label className="form-label">{t('settings.newPassword')}</label>
              <input
                className="form-input"
                type="password"
                minLength={8}
                placeholder={t('settings.newPasswordPh')}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
              />
            </div>
            <div className="form-group">
              <label className="form-label">{t('settings.interfaceLang')}</label>
              <select
                className="form-select"
                value={i18n.language}
                onChange={(e) => {
                  i18n.changeLanguage(e.target.value);
                  api.put('/profile', { interface_lang: e.target.value }).catch(() => undefined);
                }}
              >
                <option value="kk">{t('langs.kkFull')}</option>
                <option value="ru">{t('langs.ruFull')}</option>
                <option value="en">{t('langs.enFull')}</option>
              </select>
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: 8 }}>
            <button className="btn btn-primary" type="submit" disabled={saving}>
              <Save size={16} /> {saving ? t('common.saving') : t('settings.saveChanges')}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
