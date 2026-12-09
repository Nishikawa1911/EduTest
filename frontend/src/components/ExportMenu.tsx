import React, { useEffect, useRef, useState } from 'react';
import { Download, ChevronDown } from 'lucide-react';
import { useTranslation } from 'react-i18next';

export type ExportKind = 'docx' | 'docx-key' | 'json';

interface Props {
  onSelect: (kind: ExportKind) => void;
  className?: string;
}

/** «Экспорт» батырмасы: Word (жауапсыз), Word (жауап кілтімен) немесе JSON (импорт үшін). */
export const ExportMenu: React.FC<Props> = ({ onSelect, className = 'btn btn-outline btn-sm' }) => {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener('mousedown', close);
    return () => document.removeEventListener('mousedown', close);
  }, [open]);

  const items: { kind: ExportKind; label: string; hint: string }[] = [
    { kind: 'docx', label: t('export.docx'), hint: t('export.docxHint') },
    { kind: 'docx-key', label: t('export.docxKey'), hint: t('export.docxKeyHint') },
    { kind: 'json', label: t('export.json'), hint: t('export.jsonHint') },
  ];

  return (
    <div ref={ref} style={{ position: 'relative', display: 'inline-block' }}>
      <button type="button" className={className} onClick={() => setOpen((v) => !v)} aria-haspopup="menu" aria-expanded={open}>
        <Download size={14} /> {t('myTests.export')} <ChevronDown size={13} />
      </button>
      {open && (
        <div
          role="menu"
          style={{
            position: 'absolute', top: 'calc(100% + 6px)', left: 0, zIndex: 1100, minWidth: 260,
            background: '#fff', border: '1px solid var(--border)', borderRadius: 12,
            boxShadow: '0 10px 30px rgba(30, 25, 70, 0.15)', padding: 6,
          }}
        >
          {items.map((it) => (
            <button
              key={it.kind}
              role="menuitem"
              type="button"
              onClick={() => { setOpen(false); onSelect(it.kind); }}
              style={{ display: 'block', width: '100%', textAlign: 'left', padding: '8px 10px', border: 0, background: 'transparent', borderRadius: 8, cursor: 'pointer' }}
              onMouseEnter={(e) => (e.currentTarget.style.background = 'var(--primary-soft)')}
              onMouseLeave={(e) => (e.currentTarget.style.background = 'transparent')}
            >
              <div style={{ fontWeight: 600, fontSize: 13.5 }}>{it.label}</div>
              <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>{it.hint}</div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
};
