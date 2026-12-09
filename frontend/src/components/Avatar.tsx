import React from 'react';
import { avatarSrc } from '../api/client';

interface AvatarProps {
  name?: string;
  url?: string | null;
  size?: number;
}

/** Аватар суреті (бар болса) немесе есімнің бас әріптері; бастапқы .avatar-circle дизайны сақталған */
export const Avatar: React.FC<AvatarProps> = ({ name = '', url, size }) => {
  const initials =
    (name || '?')
      .split(' ')
      .filter(Boolean)
      .map((p) => p[0])
      .join('')
      .slice(0, 2)
      .toUpperCase() || '?';
  const style = size ? { width: size, height: size, fontSize: Math.round(size * 0.38) } : undefined;
  const src = avatarSrc(url);
  return (
    <div className="avatar-circle" style={{ ...style, overflow: 'hidden' }}>
      {src ? (
        <img src={src} alt={name} style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }} />
      ) : (
        initials
      )}
    </div>
  );
};
