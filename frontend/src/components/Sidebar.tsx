import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  LayoutGrid,
  FileText,
  Sparkles,
  ListChecks,
  PlayCircle,
  BarChart2,
  Clock,
  Settings,
  LogOut,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import { Avatar } from './Avatar';
import { LanguageSwitcher } from './LanguageSwitcher';

interface SidebarProps {
  open: boolean;
  onClose: () => void;
}

const MENU_ITEMS = [
  { to: '/', key: 'nav.dashboard', icon: LayoutGrid },
  { to: '/materials', key: 'nav.materials', icon: FileText },
  { to: '/generator', key: 'nav.generator', icon: Sparkles },
  { to: '/my-tests', key: 'nav.myTests', icon: ListChecks },
  { to: '/testing', key: 'nav.testing', icon: PlayCircle },
  { to: '/results', key: 'nav.results', icon: BarChart2 },
  { to: '/history', key: 'nav.history', icon: Clock },
  { to: '/settings', key: 'nav.settings', icon: Settings },
];

export const Sidebar: React.FC<SidebarProps> = ({ open, onClose }) => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const { t } = useTranslation();

  const handleLogout = () => {
    logout();
    navigate('/auth');
  };

  return (
    <>
      <div className={`sidebar-backdrop ${open ? 'open' : ''}`} onClick={onClose} />
      <aside className={`sidebar ${open ? 'open' : ''}`}>
        <div>
          <div className="sidebar-logo">
            <div className="logo-badge">AI</div>
            <span className="logo-title">AI Quiz Generator</span>
          </div>

          <nav className="sidebar-nav">
            {MENU_ITEMS.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === '/'}
                  onClick={onClose}
                  className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
                >
                  <Icon size={18} />
                  <span>{t(item.key)}</span>
                </NavLink>
              );
            })}
          </nav>
        </div>

        <div style={{ padding: '0 4px 10px' }}>
          <LanguageSwitcher compact />
        </div>

        <div className="sidebar-user">
          <div className="user-chip" onClick={() => { navigate('/settings'); onClose(); }} style={{ cursor: 'pointer' }}>
            <Avatar name={user?.full_name} url={user?.avatar_url} />
            <div style={{ minWidth: 0 }}>
              <div className="user-name">{user?.full_name || t('common.user')}</div>
              <div className="user-role">{t(`roles.${user?.role || 'student'}`)}</div>
            </div>
          </div>
          <button
            className="btn-danger-ghost"
            onClick={handleLogout}
            title={t('nav.logout')}
            style={{ border: 'none', borderRadius: 8, cursor: 'pointer' }}
          >
            <LogOut size={17} />
          </button>
        </div>
      </aside>
    </>
  );
};
