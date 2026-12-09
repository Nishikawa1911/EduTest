import React from 'react';
import { useTranslation } from 'react-i18next';
import { LANGS } from '../i18n';
import { api } from '../api/client';

/** ҚАЗ / РУС / ENG ауыстырғышы: бірден ауысады, localStorage-та сақталады, кірген болса профильге де жазылады */
export const LanguageSwitcher: React.FC<{ compact?: boolean }> = ({ compact }) => {
  const { i18n, t } = useTranslation();
  const labels: Record<string, string> = { kk: 'ҚАЗ', ru: 'РУС', en: 'ENG' };

  const change = (lng: string) => {
    if (lng === i18n.language) return;
    i18n.changeLanguage(lng);
    if (localStorage.getItem('edutest_token')) {
      api.put('/profile', { interface_lang: lng }).catch(() => undefined);
      try {
        const u = JSON.parse(localStorage.getItem('edutest_user') || 'null');
        if (u) localStorage.setItem('edutest_user', JSON.stringify({ ...u, interface_lang: lng }));
      } catch {
        /* ignore */
      }
    }
  };

  return (
    <div className="pill-group lang-switcher" role="group" aria-label={t('common.language')} style={compact ? { width: '100%' } : undefined}>
      {LANGS.map((lng) => (
        <button
          key={lng}
          type="button"
          className={`pill-btn ${i18n.language === lng ? 'active' : ''}`}
          style={{ flex: 1, padding: '5px 8px', fontSize: 12 }}
          onClick={() => change(lng)}
          aria-pressed={i18n.language === lng}
        >
          {labels[lng]}
        </button>
      ))}
    </div>
  );
};
