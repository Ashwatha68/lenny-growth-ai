import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Bot, BookOpen, Code2, User, ChevronDown, ChevronUp } from 'lucide-react';
import type { Message, Artifact } from '../services/api';

interface ChatMessageProps {
  message: Message;
  artifacts?: Artifact[];
  onOpenArtifact: (artifact: Artifact) => void;
}

export const ChatMessage: React.FC<ChatMessageProps> = React.memo(({
  message,
  artifacts = [],
  onOpenArtifact,
}) => {
  const isUser = message.role === 'user';
  const [sourcesOpen, setSourcesOpen] = useState<boolean>(false);

  const cleanContent = (text: string) => {
    let cleaned = text.replace(/<artifact\s+[^>]*>[\s\S]*?<\/artifact>/gi, '');
    cleaned = cleaned.replace(/<artifact\s+[^>]*>[\s\S]*/gi, '');
    return cleaned.trim();
  };

  const textToRender = isUser ? message.content : cleanContent(message.content);

  return (
    <div style={{
      display: 'flex',
      gap: '10px',
      padding: '10px 0',
      justifyContent: isUser ? 'flex-end' : 'flex-start',
      alignItems: 'flex-start',
    }}>
      {/* AI Avatar */}
      {!isUser && (
        <div
          className="avatar-ai"
          style={{
            width: 32, height: 32,
            borderRadius: '10px',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            flexShrink: 0,
          }}
        >
          <Bot style={{ width: 16, height: 16, color: '#fff' }} />
        </div>
      )}

      <div style={{
        maxWidth: '82%',
        display: 'flex', flexDirection: 'column',
        gap: '8px',
        alignItems: isUser ? 'flex-end' : 'flex-start',
      }}>
        {/* Message Bubble */}
        {isUser ? (
          <div style={{
            padding: '10px 16px',
            borderRadius: '18px 18px 4px 18px',
            background: 'linear-gradient(135deg, var(--violet-700) 0%, var(--violet-500) 100%)',
            color: '#fff',
            fontSize: '13.5px',
            lineHeight: 1.65,
            boxShadow: 'var(--shadow-violet)',
          }}>
            <p style={{ margin: 0, whiteSpace: 'pre-wrap' }}>{message.content}</p>
          </div>
        ) : (
          <div
            className="glass-panel"
            style={{
              padding: '12px 16px',
              borderRadius: '4px 18px 18px 18px',
              fontSize: '13.5px',
              color: 'var(--text-main)',
              boxShadow: 'var(--shadow-sm)',
            }}
          >
            <div className="markdown-body">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {textToRender || (artifacts.length > 0 ? (artifacts[0].id.toLowerCase().includes('ship30') ? 'I have synthesized the requested Ship30 Atomic Essay for you.' : 'I have generated the requested artifact for you.') : message.content)}
              </ReactMarkdown>
            </div>
          </div>
        )}

        {/* Source Citations */}
        {!isUser && message.sources && message.sources.length > 0 && artifacts.length === 0 && (
          <div style={{ width: '100%' }}>
            <button
              type="button"
              onClick={() => setSourcesOpen(!sourcesOpen)}
              className="badge badge-emerald"
              style={{
                cursor: 'pointer',
                border: '1px solid rgba(16,185,129,0.25)',
                background: 'rgba(16,185,129,0.10)',
                padding: '5px 10px',
                borderRadius: '99px',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '5px',
                fontSize: '11px',
                transition: 'all 0.18s ease',
              }}
            >
              <BookOpen style={{ width: 12, height: 12 }} />
              <span>{message.sources.length} Podcast Excerpts Referenced</span>
              {sourcesOpen ? <ChevronUp style={{ width: 11, height: 11 }} /> : <ChevronDown style={{ width: 11, height: 11 }} />}
            </button>

            {sourcesOpen && (
              <div style={{
                marginTop: '8px',
                display: 'grid',
                gridTemplateColumns: 'repeat(2, 1fr)',
                gap: '8px',
              }}>
                {message.sources.map((src, idx) => (
                  <div
                    key={src.id || idx}
                    className="glass-panel"
                    style={{
                      padding: '10px 12px',
                      borderRadius: 'var(--radius-md)',
                      display: 'flex', flexDirection: 'column', gap: '4px',
                      transition: 'all 0.18s ease',
                      cursor: 'default',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                      <span style={{ fontSize: '11px', fontWeight: 600, color: '#34d399' }}>{src.guest}</span>
                      <span style={{ fontSize: '10px', color: 'var(--text-faint)' }}>{src.publish_date}</span>
                    </div>
                    <div style={{ fontSize: '11.5px', fontWeight: 600, color: 'var(--text-heading)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {src.title}
                    </div>
                    <p style={{
                      margin: 0, fontSize: '10.5px', color: 'var(--text-muted)',
                      fontStyle: 'italic', lineHeight: 1.5,
                      display: '-webkit-box', WebkitLineClamp: 2,
                      WebkitBoxOrient: 'vertical', overflow: 'hidden',
                    }}>
                      {src.excerpt}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Artifact Buttons */}
        {!isUser && artifacts && artifacts.length > 0 && (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginTop: '2px' }}>
            {artifacts.map(art => (
              <button
                key={art.id}
                type="button"
                onClick={() => onOpenArtifact(art)}
                style={{
                  display: 'flex', alignItems: 'center', gap: '8px',
                  padding: '7px 12px',
                  borderRadius: 'var(--radius-lg)',
                  background: 'linear-gradient(135deg, rgba(139,92,246,0.15) 0%, rgba(217,70,239,0.10) 100%)',
                  border: '1px solid rgba(139,92,246,0.30)',
                  color: 'var(--violet-300)',
                  fontSize: '12px', fontWeight: 500,
                  cursor: 'pointer',
                  transition: 'all 0.2s ease',
                  boxShadow: 'var(--shadow-sm)',
                }}
                onMouseEnter={e => {
                  (e.currentTarget as HTMLButtonElement).style.borderColor = 'var(--violet-500)';
                  (e.currentTarget as HTMLButtonElement).style.boxShadow = 'var(--shadow-violet)';
                  (e.currentTarget as HTMLButtonElement).style.transform = 'translateY(-1px)';
                }}
                onMouseLeave={e => {
                  (e.currentTarget as HTMLButtonElement).style.borderColor = 'rgba(139,92,246,0.30)';
                  (e.currentTarget as HTMLButtonElement).style.boxShadow = 'var(--shadow-sm)';
                  (e.currentTarget as HTMLButtonElement).style.transform = 'none';
                }}
              >
                <Code2 style={{ width: 14, height: 14, color: 'var(--violet-400)' }} />
                <span>{art.id.toLowerCase().includes('ship30') ? 'View Essay' : 'View Artifact'}: <strong>{art.title}</strong></span>
                <span className="badge badge-violet" style={{ fontSize: '9px' }}>{art.type}</span>
              </button>
            ))}
          </div>
        )}
      </div>

      {/* User Avatar */}
      {isUser && (
        <div
          className="avatar-user"
          style={{
            width: 32, height: 32,
            borderRadius: '10px',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            flexShrink: 0,
          }}
        >
          <User style={{ width: 15, height: 15, color: '#fff' }} />
        </div>
      )}
    </div>
  );
}, (prev, next) => {
  return (
    prev.message.id === next.message.id &&
    prev.message.content === next.message.content &&
    prev.artifacts?.length === next.artifacts?.length &&
    (prev.artifacts || []).every((art, idx) => art.id === next.artifacts?.[idx].id && art.content === next.artifacts?.[idx].content)
  );
});
