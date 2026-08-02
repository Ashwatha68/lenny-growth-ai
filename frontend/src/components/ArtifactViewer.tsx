import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { X, Play, Code2, Eye, Copy, Check, Download, Maximize2, Minimize2 } from 'lucide-react';
import type { Artifact } from '../services/api';

interface ArtifactViewerProps {
  artifact: Artifact | null;
  onClose: () => void;
}

export const ArtifactViewer: React.FC<ArtifactViewerProps> = ({ artifact, onClose }) => {
  if (!artifact) return null;

  const [activeTab, setActiveTab] = useState<'preview' | 'code' | 'markdown'>(
    artifact.type === 'html' ? 'preview' : artifact.type === 'markdown' ? 'markdown' : 'code'
  );
  const [copied, setCopied] = useState<boolean>(false);
  const [isFullScreen, setIsFullScreen] = useState<boolean>(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(artifact.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownload = () => {
    const ext = artifact.type === 'html' ? 'html' : artifact.type === 'markdown' ? 'md' : 'txt';
    const blob = new Blob([artifact.content], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${artifact.title.replace(/\s+/g, '_').toLowerCase()}.${ext}`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const tabsToShow = [
    ...(artifact.type === 'html' ? [{ id: 'preview' as const, label: 'Live Preview', icon: Play, iconColor: '#34d399' }] : []),
    { id: 'code' as const, label: 'Code', icon: Code2, iconColor: 'var(--violet-300)' },
    { id: 'markdown' as const, label: 'Reader', icon: Eye, iconColor: 'var(--accent-sky)' },
  ];

  const typeToLabel: Record<string, string> = {
    html: 'HTML',
    markdown: 'Markdown',
    code: 'Code',
  };

  return (
    <div
      className="bg-textured-drawer glass-drawer theme-transition"
      style={{
        ...(isFullScreen
          ? { position: 'fixed', inset: 0, zIndex: 50 }
          : { width: '50%', minWidth: '380px', maxWidth: '760px', height: '100%' }),
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden',
      }}
    >
      {/* Decorative top glow */}
      <div style={{
        position: 'absolute', top: 0, left: 0, right: 0,
        height: '180px',
        background: 'radial-gradient(ellipse 80% 100% at 50% 0%, rgba(139,92,246,0.12) 0%, transparent 80%)',
        pointerEvents: 'none',
        zIndex: 0,
      }} />

      {/* ── HEADER ── */}
      <div
        className="glass-panel theme-transition"
        style={{
          padding: '12px 16px',
          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          flexShrink: 0,
          position: 'relative', zIndex: 2,
          borderLeft: 'none', borderRight: 'none', borderTop: 'none',
          borderBottom: '1px solid var(--border-subtle)',
          borderRadius: 0,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', overflow: 'hidden', flex: 1 }}>
          <div style={{
            width: 32, height: 32, borderRadius: '9px', flexShrink: 0,
            background: 'rgba(245,158,11,0.15)',
            border: '1px solid rgba(245,158,11,0.28)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
          }}>
            <Code2 style={{ width: 15, height: 15, color: '#fbbf24' }} />
          </div>
          <div style={{ overflow: 'hidden' }}>
            <h3 style={{
              margin: 0, fontSize: '13px', fontWeight: 700,
              color: 'var(--text-heading)',
              overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
            }}>
              {artifact.title}
            </h3>
            <span style={{
              fontSize: '10px', color: 'var(--text-faint)',
              textTransform: 'uppercase', letterSpacing: '0.06em',
              fontFamily: 'JetBrains Mono, monospace',
            }}>
              {typeToLabel[artifact.type] || artifact.type} Artifact
            </span>
          </div>
        </div>

        {/* Action buttons */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '4px', flexShrink: 0 }}>
          {[
            { onClick: handleCopy, title: 'Copy', icon: copied ? <Check style={{ width: 14, height: 14, color: '#34d399' }} /> : <Copy style={{ width: 14, height: 14 }} /> },
            { onClick: handleDownload, title: 'Download', icon: <Download style={{ width: 14, height: 14 }} /> },
            { onClick: () => setIsFullScreen(!isFullScreen), title: isFullScreen ? 'Exit Fullscreen' : 'Fullscreen', icon: isFullScreen ? <Minimize2 style={{ width: 14, height: 14 }} /> : <Maximize2 style={{ width: 14, height: 14 }} /> },
          ].map((btn, i) => (
            <button
              key={i}
              type="button"
              onClick={btn.onClick}
              title={btn.title}
              className="btn-ghost"
              style={{
                width: 32, height: 32,
                borderRadius: 'var(--radius-sm)',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                cursor: 'pointer', padding: 0,
                fontSize: '12px',
              }}
            >
              {btn.icon}
            </button>
          ))}

          <button
            type="button"
            id="btn-close-artifact"
            onClick={onClose}
            title="Close"
            style={{
              width: 32, height: 32,
              borderRadius: 'var(--radius-sm)',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              cursor: 'pointer',
              background: 'transparent',
              border: '1px solid var(--border-glass)',
              color: 'var(--text-muted)',
              marginLeft: '2px',
              transition: 'all 0.18s ease',
            }}
            onMouseEnter={e => {
              (e.currentTarget as HTMLButtonElement).style.background = 'rgba(244,63,94,0.12)';
              (e.currentTarget as HTMLButtonElement).style.color = '#f87171';
              (e.currentTarget as HTMLButtonElement).style.borderColor = 'rgba(244,63,94,0.30)';
            }}
            onMouseLeave={e => {
              (e.currentTarget as HTMLButtonElement).style.background = 'transparent';
              (e.currentTarget as HTMLButtonElement).style.color = 'var(--text-muted)';
              (e.currentTarget as HTMLButtonElement).style.borderColor = 'var(--border-glass)';
            }}
          >
            <X style={{ width: 14, height: 14 }} />
          </button>
        </div>
      </div>

      {/* ── TAB SELECTOR ── */}
      <div
        style={{
          padding: '8px 16px',
          display: 'flex', alignItems: 'center', gap: '4px',
          background: 'var(--bg-input)',
          borderBottom: '1px solid var(--border-subtle)',
          flexShrink: 0,
          position: 'relative', zIndex: 2,
        }}
      >
        {tabsToShow.map(tab => {
          const IconComp = tab.icon;
          return (
            <button
              key={tab.id}
              type="button"
              id={`artifact-tab-${tab.id}`}
              onClick={() => setActiveTab(tab.id)}
              className={`artifact-tab${activeTab === tab.id ? ' active' : ''}`}
            >
              <IconComp style={{ width: 13, height: 13, color: activeTab === tab.id ? '#fff' : tab.iconColor }} />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* ── CONTENT ── */}
      <div style={{ flex: 1, overflow: 'auto', position: 'relative', zIndex: 1 }}>
        {activeTab === 'preview' && (
          <iframe
            title={artifact.title}
            srcDoc={artifact.content}
            sandbox="allow-scripts allow-forms allow-same-origin"
            style={{ width: '100%', height: '100%', border: 'none', background: '#fff', display: 'block' }}
          />
        )}

        {activeTab === 'code' && (
          <pre style={{
            margin: 0,
            padding: '20px',
            fontSize: '12px',
            fontFamily: 'JetBrains Mono, monospace',
            color: 'var(--violet-200)',
            lineHeight: 1.65,
            overflowX: 'auto',
            whiteSpace: 'pre-wrap',
            wordBreak: 'break-word',
          }}>
            <code>{artifact.content}</code>
          </pre>
        )}

        {activeTab === 'markdown' && (
          <div style={{ padding: '24px', maxWidth: '720px', margin: '0 auto' }}>
            <div className="markdown-body">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {artifact.content}
              </ReactMarkdown>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
