import React, { useState, useRef, useEffect } from 'react';
import { Send, Sparkles, BookOpen, Feather, Code2, Sun, Moon } from 'lucide-react';
import type { Message, Artifact } from '../services/api';
import { ChatMessage } from './ChatMessage';
import { ModelSelector } from './ModelSelector';

interface ChatWorkspaceProps {
  activeSessionTitle: string;
  messages: Message[];
  artifacts: Artifact[];
  isStreaming: boolean;
  activeProvider: string;
  activeModel: string;
  skillMode: string;
  theme?: 'dark' | 'light';
  onToggleTheme?: () => void;
  onProviderChange: (p: string) => void;
  onModelChange: (m: string) => void;
  onSkillModeChange: (s: string) => void;
  onSendMessage: (query: string, overrideSkillMode?: string) => void;
  onOpenArtifact: (art: Artifact) => void;
}

export const ChatWorkspace: React.FC<ChatWorkspaceProps> = ({
  activeSessionTitle,
  messages,
  artifacts,
  isStreaming,
  activeProvider,
  activeModel,
  skillMode,
  theme = 'dark',
  onToggleTheme,
  onProviderChange,
  onModelChange,
  onSkillModeChange,
  onSendMessage,
  onOpenArtifact, // Destructured correctly!
}) => {
  const [inputQuery, setInputQuery] = useState('');
  const chatEndRef = useRef<HTMLDivElement>(null);
  const scrollContainerRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (scrollContainerRef.current) {
      scrollContainerRef.current.scrollTop = scrollContainerRef.current.scrollHeight;
    }
  }, [messages, isStreaming]);

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 140) + 'px';
    }
  }, [inputQuery]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputQuery.trim() || isStreaming) return;
    onSendMessage(inputQuery.trim());
    setInputQuery('');
    if (textareaRef.current) textareaRef.current.style.height = 'auto';
  };

  const starterPrompts = [
    {
      title: 'Podcast Q&A',
      prompt: "What was Brian Chesky's new product management playbook at Airbnb?",
      skill: 'qa',
      icon: BookOpen,
      badgeClass: 'badge-sky',
      iconColor: 'var(--accent-sky)',
      label: 'Q&A',
    },
    {
      title: 'Ship30for30 Essay',
      prompt: 'Write a Ship30for30 atomic essay on PLG growth loops based on Elena Verna\'s frameworks.',
      skill: 'ship30',
      icon: Feather,
      badgeClass: 'badge-amber',
      iconColor: 'var(--accent-amber)',
      label: 'Ship30',
    },
    {
      title: 'UI Artifact Generator',
      prompt: 'Generate an interactive HTML/CSS Growth Retention Metric Calculator component.',
      skill: 'artifact',
      icon: Code2,
      badgeClass: 'badge-violet',
      iconColor: 'var(--violet-400)',
      label: 'Artifact',
    },
  ];

  const skillTabConfig: Record<string, { label: string; icon: typeof BookOpen; activeClass: string }> = {
    qa:       { label: 'Q&A', icon: BookOpen, activeClass: 'active-qa' },
    ship30:   { label: 'Ship30', icon: Feather, activeClass: 'active-ship30' },
    artifact: { label: 'Artifact', icon: Code2, activeClass: 'active-artifact' },
  };

  return (
    <div
      className="bg-textured-main theme-transition"
      style={{
        flex: 1,
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden',
        position: 'relative',
      }}
    >
      {/* Decorative ambient orbs */}
      <div className="orb orb-violet" style={{ width: 500, height: 500, top: -200, right: -150, opacity: 0.18 }} />
      <div className="orb orb-fuchsia" style={{ width: 300, height: 300, bottom: -100, left: -100, opacity: 0.12 }} />

      {/* ── TOP HEADER BAR ── */}
      <header
        className="glass-panel theme-transition"
        style={{
          padding: '10px 20px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '10px',
          flexShrink: 0,
          position: 'sticky',
          top: 0,
          zIndex: 20,
          borderTop: 'none',
          borderLeft: 'none',
          borderRight: 'none',
          borderRadius: 0,
          borderBottomColor: 'var(--border-subtle)',
        }}
      >
        {/* Session Title */}
        <h2 style={{
          margin: 0, fontSize: '14px', fontWeight: 700,
          color: 'var(--text-heading)',
          maxWidth: '220px',
          overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
        }}>
          {activeSessionTitle}
        </h2>

        {/* ── SKILL TABS ── */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '4px',
          padding: '4px',
          borderRadius: 'var(--radius-lg)',
          background: 'var(--bg-input)',
          border: '1px solid var(--border-subtle)',
        }}>
          {(['qa', 'ship30', 'artifact'] as const).map(sk => {
            const cfg = skillTabConfig[sk];
            const IconComp = cfg.icon;
            const isActive = skillMode === sk;
            return (
              <button
                key={sk}
                type="button"
                id={`skill-tab-${sk}`}
                onClick={() => onSkillModeChange(sk)}
                className={`skill-tab${isActive ? ` ${cfg.activeClass}` : ''}`}
              >
                <IconComp style={{ width: 13, height: 13 }} />
                <span>{cfg.label}</span>
              </button>
            );
          })}
        </div>

        {/* ── RIGHT CONTROLS ── */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <ModelSelector
            activeProvider={activeProvider}
            activeModel={activeModel}
            onProviderChange={onProviderChange}
            onModelChange={onModelChange}
          />


        </div>
      </header>

      {/* ── MESSAGES ── */}
      <div
        ref={scrollContainerRef}
        style={{
          flex: 1,
          overflowY: 'auto',
          minHeight: 0, // Enforce minHeight: 0 to allow flex column child scrolling rather than vertical expansion
          padding: '16px 0',
          display: 'flex',
          flexDirection: 'column',
          position: 'relative',
          zIndex: 1,
        }}
      >
        <div style={{ maxWidth: '800px', width: '100%', margin: '0 auto', padding: '0 16px' }}>
          {messages.length === 0 ? (
            /* ── EMPTY STATE ── */
            <div style={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center', justifyContent: 'center',
              textAlign: 'center',
              padding: '48px 24px',
              gap: '24px',
              minHeight: '60vh',
            }}>
              {/* Hero Icon */}
              <div style={{ position: 'relative' }}>
                <div style={{
                  width: 72, height: 72,
                  borderRadius: '20px',
                  background: 'linear-gradient(135deg, var(--violet-600) 0%, #a855f7 50%, var(--accent-fuchsia) 100%)',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  boxShadow: '0 8px 32px rgba(139,92,246,0.45), 0 0 0 1px rgba(139,92,246,0.30)',
                }}>
                  <Sparkles style={{ width: 34, height: 34, color: '#fff' }} />
                </div>
                {/* Ping ring */}
                <div style={{
                  position: 'absolute', inset: -6,
                  borderRadius: '26px',
                  border: '1.5px solid rgba(139,92,246,0.25)',
                  animation: 'violetPulse 3s infinite',
                }} />
              </div>

              <div>
                <h3 style={{
                  margin: 0, fontSize: '22px', fontWeight: 800,
                  color: 'var(--text-heading)',
                  letterSpacing: '-0.02em',
                }}>
                  The Lenny Growth Assistant
                </h3>
                <p style={{
                  margin: '10px 0 0',
                  fontSize: '14px', lineHeight: 1.65,
                  color: 'var(--text-muted)',
                  maxWidth: '460px',
                }}>
                  Ask product growth &amp; strategy questions grounded in Lenny's Podcast, synthesize 1,250-word Ship30for30 essays, or generate live side-by-side UI artifacts.
                </p>
              </div>

              {/* Starter Cards */}
              <div style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(3, 1fr)',
                gap: '12px',
                width: '100%',
                maxWidth: '680px',
                textAlign: 'left',
              }}>
                {starterPrompts.map((sp, idx) => {
                  const IconComp = sp.icon;
                  return (
                    <button
                      key={idx}
                      type="button"
                      id={`starter-${sp.skill}`}
                      onClick={() => {
                        onSkillModeChange(sp.skill);
                        onSendMessage(sp.prompt, sp.skill);
                      }}
                      className="starter-card"
                    >
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '10px' }}>
                        <div style={{
                          width: 30, height: 30, borderRadius: '8px',
                          background: 'var(--bg-hover)',
                          border: '1px solid var(--border-glass)',
                          display: 'flex', alignItems: 'center', justifyContent: 'center',
                        }}>
                          <IconComp style={{ width: 14, height: 14, color: sp.iconColor }} />
                        </div>
                        <span className={`badge ${sp.badgeClass}`}>{sp.label}</span>
                      </div>
                      <p style={{
                        margin: 0, fontSize: '12px', lineHeight: 1.55,
                        color: 'var(--text-body)',
                        display: '-webkit-box',
                        WebkitLineClamp: 3,
                        WebkitBoxOrient: 'vertical',
                        overflow: 'hidden',
                      }}>
                        "{sp.prompt}"
                      </p>
                    </button>
                  );
                })}
              </div>
            </div>
          ) : (
            messages.map(m => (
              <ChatMessage
                key={m.id}
                message={m}
                artifacts={artifacts.filter(a => a.message_id === m.id || (!a.message_id && m.role === 'assistant'))}
                onOpenArtifact={onOpenArtifact} // Correctly passed!
              />
            ))
          )}

          {/* Streaming indicator */}
          {isStreaming && (
            <div style={{
              display: 'flex', alignItems: 'center', gap: '12px',
              padding: '10px 14px',
              background: 'rgba(139,92,246,0.08)',
              border: '1px solid rgba(139,92,246,0.20)',
              borderRadius: 'var(--radius-lg)',
              maxWidth: '200px',
              marginTop: '8px',
            }}>
              <div style={{ display: 'flex', gap: '4px', alignItems: 'center' }}>
                <span className="typing-dot" />
                <span className="typing-dot" />
                <span className="typing-dot" />
              </div>
              <span style={{ fontSize: '12px', color: 'var(--violet-300)', fontWeight: 500 }}>
                Generating...
              </span>
            </div>
          )}

          <div ref={chatEndRef} />
        </div>
      </div>

      {/* ── INPUT AREA ── */}
      <div
        className="glass-panel theme-transition"
        style={{
          padding: '12px 20px 16px',
          flexShrink: 0,
          zIndex: 10,
          borderTop: '1px solid var(--border-subtle)',
          borderLeft: 'none', borderRight: 'none', borderBottom: 'none',
          borderRadius: 0,
        }}
      >
        <form
          onSubmit={handleSubmit}
          style={{ maxWidth: '800px', margin: '0 auto', display: 'flex', alignItems: 'flex-end', gap: '10px' }}
        >
          <div
            className="glass-input"
            style={{
              flex: 1,
              borderRadius: 'var(--radius-xl)',
              display: 'flex', alignItems: 'flex-end',
              padding: '10px 16px',
              gap: '8px',
            }}
          >
            <textarea
              ref={textareaRef}
              id="chat-input"
              value={inputQuery}
              onChange={e => setInputQuery(e.target.value)}
              onKeyDown={e => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  handleSubmit(e);
                }
              }}
              placeholder={`Ask a growth question, request an essay, or generate an artifact… (${skillMode.toUpperCase()} mode)`}
              rows={1}
              style={{
                flex: 1,
                background: 'transparent',
                border: 'none',
                outline: 'none',
                resize: 'none',
                fontSize: '13.5px',
                lineHeight: 1.6,
                color: 'var(--text-main)',
                fontFamily: 'inherit',
                maxHeight: '140px',
                overflow: 'auto',
              }}
            />
          </div>

          <button
            type="submit"
            id="btn-send"
            disabled={!inputQuery.trim() || isStreaming}
            className="btn-violet send-button"
            style={{
              borderRadius: 'var(--radius-lg)',
              width: 44, height: 44,
              cursor: inputQuery.trim() && !isStreaming ? 'pointer' : 'not-allowed',
            }}
          >
            <Send style={{ width: 16, height: 16, color: '#fff' }} />
          </button>
        </form>

        {/* Hint text */}
        <p style={{
          margin: '6px 0 0',
          textAlign: 'center',
          fontSize: '10.5px',
          color: 'var(--text-faint)',
        }}>
          Press <kbd style={{
            padding: '1px 5px', borderRadius: '4px',
            border: '1px solid var(--border-glass)',
            background: 'var(--bg-input)',
            fontSize: '10px',
            fontFamily: 'JetBrains Mono, monospace',
          }}>Enter</kbd> to send · <kbd style={{
            padding: '1px 5px', borderRadius: '4px',
            border: '1px solid var(--border-glass)',
            background: 'var(--bg-input)',
            fontSize: '10px',
            fontFamily: 'JetBrains Mono, monospace',
          }}>Shift+Enter</kbd> for new line
        </p>
      </div>
    </div>
  );
};
