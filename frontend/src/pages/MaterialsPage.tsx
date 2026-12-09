import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { UploadCloud, Eye, Trash2, FileText, Sparkles, X } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api, apiErrorMessage, formatDate } from '../api/client';
import { Material } from '../types';

function formatBytes(bytes: number, t: (k: string) => string): string {
  if (bytes < 1024) return `${bytes} ${t('units.b')}`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} ${t('units.kb')}`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} ${t('units.mb')}`;
}

export const MaterialsPage: React.FC = () => {
  const [materials, setMaterials] = useState<Material[]>([]);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const [previewMaterial, setPreviewMaterial] = useState<Material | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();
  const { t } = useTranslation();

  const loadMaterials = async () => {
    try {
      const res = await api.get<Material[]>('/materials');
      setMaterials(res.data);
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  };

  useEffect(() => {
    loadMaterials();
  }, []);

  const handleUpload = async (file: File) => {
    setError('');
    if (file.size > 25 * 1024 * 1024) {
      setError(t('errors.file_too_large', { mb: 25 }));
      return;
    }

    const formData = new FormData();
    formData.append('file', file);
    setUploading(true);
    try {
      await api.post('/materials/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      await loadMaterials();
    } catch (err: any) {
      setError(apiErrorMessage(err, 'materials.uploadFailed'));
    } finally {
      setUploading(false);
    }
  };

  const handleView = async (id: number) => {
    try {
      const res = await api.get<Material>(`/materials/${id}`);
      setPreviewMaterial(res.data);
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm(t('materials.confirmDelete'))) return;
    try {
      await api.delete(`/materials/${id}`);
      setMaterials((prev) => prev.filter((m) => m.material_id !== id));
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">{t('materials.title')}</h1>
          <p className="page-subtitle">{t('materials.subtitle')}</p>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="card" style={{ marginBottom: 24 }}>
        <div
          className={`dropzone ${dragging ? 'dragging' : ''}`}
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            const f = e.dataTransfer.files?.[0];
            if (f) handleUpload(f);
          }}
          onClick={() => fileInputRef.current?.click()}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.docx,.pptx,.txt"
            style={{ display: 'none' }}
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) handleUpload(f);
              e.target.value = '';
            }}
          />
          <div
            style={{
              width: 52,
              height: 52,
              borderRadius: '50%',
              background: 'var(--primary-soft)',
              color: 'var(--primary)',
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              marginBottom: 12,
            }}
          >
            <UploadCloud size={24} />
          </div>
          <div style={{ fontWeight: 600, fontSize: 16, marginBottom: 4 }}>
            {t('materials.dropHere')}
          </div>
          <div style={{ fontSize: 13, color: 'var(--text-muted)', marginBottom: 16 }}>
            {t('materials.formats')}
          </div>
          <button type="button" className="btn btn-primary" disabled={uploading}>
            {uploading ? t('materials.uploading') : t('materials.chooseFile')}
          </button>
        </div>
      </div>

      <div className="card">
        <div className="card-title">{t('materials.listTitle')}</div>
        {!materials.length ? (
          <p style={{ color: 'var(--text-muted)', fontSize: 14 }}>{t('materials.empty')}</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>{t('materials.colName')}</th>
                  <th>{t('materials.colFormat')}</th>
                  <th>{t('materials.colSize')}</th>
                  <th>{t('materials.colDate')}</th>
                  <th>{t('common.actions')}</th>
                </tr>
              </thead>
              <tbody>
                {materials.map((m) => (
                  <tr key={m.material_id}>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 10, fontWeight: 500 }}>
                        <FileText size={16} color="var(--primary)" />
                        <span>{m.file_name}</span>
                      </div>
                    </td>
                    <td>
                      <span className="badge badge-soft">{m.file_type}</span>
                    </td>
                    <td>{formatBytes(m.file_size, t)}</td>
                    <td>{formatDate(m.uploaded_at)}</td>
                    <td>
                      <div style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap' }}>
                        <button
                          className="btn btn-outline btn-sm"
                          onClick={() => handleView(m.material_id)}
                        >
                          <Eye size={14} /> {t('common.view')}
                        </button>
                        <button
                          className="btn btn-soft btn-sm"
                          onClick={() => navigate(`/generator?materialId=${m.material_id}`)}
                        >
                          <Sparkles size={14} /> {t('materials.aiGenerator')}
                        </button>
                        <button
                          className="btn btn-danger-ghost btn-sm"
                          onClick={() => handleDelete(m.material_id)}
                        >
                          <Trash2 size={14} /> {t('common.delete')}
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

      {previewMaterial && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(37, 37, 56, 0.45)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            padding: 20,
            zIndex: 60,
          }}
          onClick={() => setPreviewMaterial(null)}
        >
          <div
            className="card"
            style={{ width: '100%', maxWidth: 680, maxHeight: '80vh', display: 'flex', flexDirection: 'column' }}
            onClick={(e) => e.stopPropagation()}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
              <div>
                <h3 style={{ fontSize: 17, fontWeight: 700 }}>{previewMaterial.file_name}</h3>
                <span style={{ fontSize: 12.5, color: 'var(--text-muted)' }}>
                  {t('materials.extractedText', { type: previewMaterial.file_type })}
                </span>
              </div>
              <button className="btn btn-outline btn-sm" onClick={() => setPreviewMaterial(null)}>
                <X size={16} />
              </button>
            </div>
            <div
              style={{
                background: 'var(--bg)',
                padding: 16,
                borderRadius: 10,
                overflowY: 'auto',
                whiteSpace: 'pre-wrap',
                fontSize: 13.5,
                lineHeight: 1.65,
              }}
            >
              {previewMaterial.extracted_text || previewMaterial.text_preview}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
