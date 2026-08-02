import React from 'react';
import { Plus, MessageSquare, Trash2, Database, Sparkles, BookOpen, Sun, Moon } from 'lucide-react';
import type { Session } from '../services/api';

interface SidebarProps {
  sessions: Session[];
  activeSessionId: string | null;
  onSelectSession: (id: string) => void;
  onNewChat: () => void;
  onDeleteSession: (id: string) => void;
  ingestStatus: { indexed: boolean; total_chunks: number };
  theme?: 'dark' | 'light';
  onToggleTheme?: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  sessions,
  activeSessionId,
  onSelectSession,
  onNewChat,
  onDeleteSession,
  ingestStatus,
  theme = 'dark',
  onToggleTheme
}) => {
  return (
    <aside
      className="bg-textured-sidebar glass-sidebar theme-transition"
      style={{
        width: '260px',
        minWidth: '260px',
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        padding: '16px 12px',
        gap: '12px',
        position: 'relative',
        overflow: 'hidden',
      }}
    >
      {/* Decorative orbs */}
      <div
        className="orb orb-violet"
        style={{ width: 200, height: 200, top: -60, left: -60, opacity: 0.5 }}
      />
      <div
        className="orb orb-fuchsia"
        style={{ width: 140, height: 140, bottom: 60, right: -40, opacity: 0.35 }}
      />

      {/* ── BRAND HEADER ── */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '4px 6px', position: 'relative', zIndex: 1 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div
            className="brand-icon"
            style={{
              width: 36, height: 36,
              borderRadius: '10px',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              flexShrink: 0,
            }}
          >
            <Sparkles style={{ width: 18, height: 18, color: '#fff' }} />
          </div>
          <div>
            <h1 style={{
              margin: 0, fontSize: '13px', fontWeight: 800,
              color: 'var(--text-heading)', letterSpacing: '-0.01em',
              lineHeight: 1.2,
            }}>
              Lenny Growth AI
            </h1>
            <p style={{
              margin: 0, fontSize: '10px',
              color: 'var(--text-muted)',
              display: 'flex', alignItems: 'center', gap: '4px',
              marginTop: '2px',
            }}>
              <BookOpen style={{ width: 10, height: 10, color: 'var(--accent-sky)' }} />
              Podcast Knowledge Engine
            </p>
          </div>
        </div>

        {onToggleTheme && (
          <button
            type="button"
            onClick={onToggleTheme}
            title={`Switch to ${theme === 'dark' ? 'Light' : 'Dark'} Mode`}
            style={{
              padding: '6px',
              borderRadius: '10px',
              border: '1px solid var(--border-glass)',
              background: 'var(--bg-input)',
              color: theme === 'dark' ? '#fbbf24' : 'var(--violet-400)',
              cursor: 'pointer',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              transition: 'all 0.2s ease',
              flexShrink: 0,
            }}
          >
            {theme === 'dark'
              ? <Sun style={{ width: 14, height: 14 }} />
              : <Moon style={{ width: 14, height: 14 }} />
            }
          </button>
        )}
      </div>

      {/* ── DIVIDER ── */}
      <div className="sidebar-divider" />

      {/* ── NEW CHAT ── */}
      <button
        type="button"
        id="btn-new-chat"
        onClick={onNewChat}
        className="btn-violet"
        style={{
          width: '100%',
          padding: '9px 14px',
          borderRadius: 'var(--radius-lg)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          gap: '8px',
          fontSize: '13px', fontWeight: 600,
          cursor: 'pointer',
          border: 'none',
          position: 'relative', zIndex: 1,
        }}
      >
        <Plus style={{ width: 15, height: 15 }} />
        New Chat
      </button>

      {/* ── SESSIONS LIST ── */}
      <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '2px', position: 'relative', zIndex: 1 }}>
        <div style={{
          fontSize: '10px', fontWeight: 700, textTransform: 'uppercase',
          letterSpacing: '0.08em', color: 'var(--text-faint)',
          padding: '4px 8px 8px',
        }}>
          Conversations
        </div>

        {sessions.length === 0 ? (
          <div style={{
            padding: '28px 12px', textAlign: 'center',
            color: 'var(--text-faint)', fontSize: '12px',
            fontStyle: 'italic', lineHeight: 1.6,
          }}>
            No recent chats.<br />Start a new conversation!
          </div>
        ) : (
          sessions.map(s => {
            const isActive = s.id === activeSessionId;
            return (
              <div
                key={s.id}
                onClick={() => onSelectSession(s.id)}
                className={`session-item${isActive ? ' active' : ''}`}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', overflow: 'hidden', flex: 1, paddingRight: '28px' }}>
                  <MessageSquare style={{
                    width: 13, height: 13, flexShrink: 0,
                    color: isActive ? 'var(--violet-400)' : 'var(--text-faint)',
                  }} />
                  <span style={{
                    fontSize: '12.5px', fontWeight: isActive ? 600 : 400,
                    color: isActive ? 'var(--text-heading)' : 'var(--text-muted)',
                    overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
                  }}>
                    {s.title || 'Untitled Conversation'}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={e => { e.stopPropagation(); onDeleteSession(s.id); }}
                  title="Delete Chat"
                  className="delete-session-btn"
                  style={{
                    opacity: 0,
                    padding: '4px',
                    borderRadius: '6px',
                    border: 'none',
                    background: 'transparent',
                    color: 'var(--text-muted)',
                    cursor: 'pointer',
                    display: 'flex', alignItems: 'center',
                    transition: 'all 0.15s ease',
                    position: 'absolute', right: '8px',
                  }}
                  onMouseEnter={e => {
                    (e.currentTarget as HTMLButtonElement).style.opacity = '1';
                    (e.currentTarget as HTMLButtonElement).style.color = '#f87171';
                    (e.currentTarget as HTMLButtonElement).style.background = 'rgba(239,68,68,0.12)';
                  }}
                  onMouseLeave={e => {
                    (e.currentTarget as HTMLButtonElement).style.opacity = '0';
                    (e.currentTarget as HTMLButtonElement).style.color = 'var(--text-muted)';
                    (e.currentTarget as HTMLButtonElement).style.background = 'transparent';
                  }}
                >
                  <Trash2 style={{ width: 12, height: 12 }} />
                </button>
              </div>
            );
          })
        )}
      </div>

      {/* ── INGEST STATUS ── */}
      <div className="sidebar-divider" />
      <div className="ingest-bar" style={{ position: 'relative', zIndex: 1 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <div style={{
              width: 28, height: 28, borderRadius: '8px',
              background: 'rgba(16,185,129,0.15)',
              border: '1px solid rgba(16,185,129,0.25)',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
            }}>
              <Database style={{ width: 13, height: 13, color: '#34d399' }} />
            </div>
            <div>
              <div style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-heading)' }}>
                Lenny's Transcripts
              </div>
              <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginTop: '1px' }}>
                {ingestStatus.indexed
                  ? `${ingestStatus.total_chunks.toLocaleString()} chunks indexed`
                  : 'Indexing...'}
              </div>
            </div>
          </div>
          <span
            className={ingestStatus.indexed ? 'pulse-emerald' : ''}
            style={{
              width: 8, height: 8, borderRadius: '50%', flexShrink: 0,
              background: ingestStatus.indexed ? '#34d399' : '#fbbf24',
              display: 'block',
            }}
          />
        </div>
      </div>
    </aside>
  );
};
