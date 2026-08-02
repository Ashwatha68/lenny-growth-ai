import React, { useState, useEffect } from 'react';
import { Cpu, Cloud, ChevronDown, Check, Zap } from 'lucide-react';
import { fetchOllamaModels } from '../services/api';

interface ModelSelectorProps {
  activeProvider: string;
  activeModel: string;
  onProviderChange: (provider: string) => void;
  onModelChange: (model: string) => void;
}

export const ModelSelector: React.FC<ModelSelectorProps> = ({
  activeProvider,
  activeModel,
  onProviderChange,
  onModelChange,
}) => {
  const [ollamaModels, setOllamaModels] = useState<string[]>(['llama3:latest']);
  const [isOllamaOnline, setIsOllamaOnline] = useState<boolean>(true);
  const [dropdownOpen, setDropdownOpen] = useState<boolean>(false);

  useEffect(() => {
    fetchOllamaModels().then(data => {
      setIsOllamaOnline(data.online);
      if (data.models && data.models.length > 0) {
        setOllamaModels(data.models);
        if (!data.models.includes(activeModel)) {
          onModelChange(data.models[0]);
        }
      }
    });
  }, []);

  // Close dropdown on outside click
  useEffect(() => {
    if (!dropdownOpen) return;
    const handler = () => setDropdownOpen(false);
    document.addEventListener('click', handler);
    return () => document.removeEventListener('click', handler);
  }, [dropdownOpen]);

  return (
    <div
      id="model-selector"
      style={{
        display: 'inline-flex', alignItems: 'center', gap: '4px',
        padding: '4px',
        borderRadius: 'var(--radius-lg)',
        background: 'var(--bg-input)',
        border: '1px solid var(--border-subtle)',
        fontSize: '12px',
        position: 'relative',
      }}
    >
      {/* Ollama Button */}
      <button
        type="button"
        id="provider-ollama"
        onClick={() => onProviderChange('ollama')}
        style={{
          display: 'flex', alignItems: 'center', gap: '5px',
          padding: '5px 10px',
          borderRadius: 'var(--radius-md)',
          border: activeProvider === 'ollama' ? '1px solid rgba(16,185,129,0.30)' : '1px solid transparent',
          background: activeProvider === 'ollama' ? 'rgba(16,185,129,0.12)' : 'transparent',
          color: activeProvider === 'ollama' ? '#34d399' : 'var(--text-muted)',
          cursor: 'pointer', fontWeight: 500, fontSize: '12px',
          transition: 'all 0.18s ease',
        }}
      >
        <Cpu style={{ width: 13, height: 13, color: '#34d399' }} />
        <span>Local</span>
        <span style={{
          width: 6, height: 6, borderRadius: '50%',
          background: isOllamaOnline ? '#34d399' : '#f87171',
          flexShrink: 0,
          ...(isOllamaOnline ? { animation: 'emeraldPulse 2s infinite' } : {}),
        }} />
      </button>

      {/* Claude Button */}
      <button
        type="button"
        id="provider-claude"
        onClick={() => onProviderChange('claude')}
        style={{
          display: 'flex', alignItems: 'center', gap: '5px',
          padding: '5px 10px',
          borderRadius: 'var(--radius-md)',
          border: activeProvider === 'claude' ? '1px solid rgba(139,92,246,0.30)' : '1px solid transparent',
          background: activeProvider === 'claude' ? 'rgba(139,92,246,0.14)' : 'transparent',
          color: activeProvider === 'claude' ? 'var(--violet-300)' : 'var(--text-muted)',
          cursor: 'pointer', fontWeight: 500, fontSize: '12px',
          transition: 'all 0.18s ease',
        }}
      >
        <Cloud style={{ width: 13, height: 13, color: 'var(--violet-400)' }} />
        <span>Claude</span>
        <Zap style={{ width: 10, height: 10, color: '#fbbf24' }} />
      </button>

      {/* Ollama Model Picker */}
      {activeProvider === 'ollama' && (
        <div style={{ position: 'relative' }}>
          <button
            type="button"
            id="model-picker-btn"
            onClick={e => { e.stopPropagation(); setDropdownOpen(!dropdownOpen); }}
            style={{
              display: 'flex', alignItems: 'center', gap: '4px',
              padding: '5px 8px',
              borderRadius: 'var(--radius-md)',
              border: '1px solid var(--border-glass)',
              background: 'var(--bg-card)',
              color: 'var(--text-body)',
              cursor: 'pointer',
              fontFamily: 'JetBrains Mono, monospace',
              fontSize: '11px', fontWeight: 500,
              transition: 'all 0.18s ease',
              maxWidth: '110px',
            }}
          >
            <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {activeModel}
            </span>
            <ChevronDown style={{
              width: 11, height: 11, flexShrink: 0,
              color: 'var(--text-faint)',
              transition: 'transform 0.2s ease',
              transform: dropdownOpen ? 'rotate(180deg)' : 'none',
            }} />
          </button>

          {dropdownOpen && (
            <div
              className="model-dropdown"
              onClick={e => e.stopPropagation()}
            >
              <div style={{
                padding: '8px 12px 6px',
                fontSize: '10px',
                fontWeight: 700,
                textTransform: 'uppercase',
                letterSpacing: '0.06em',
                color: 'var(--text-faint)',
                borderBottom: '1px solid var(--border-subtle)',
              }}>
                Installed Models
              </div>
              {ollamaModels.map(m => (
                <button
                  key={m}
                  type="button"
                  onClick={() => { onModelChange(m); setDropdownOpen(false); }}
                  style={{
                    width: '100%', textAlign: 'left',
                    padding: '8px 12px',
                    display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                    fontSize: '12px',
                    fontFamily: 'JetBrains Mono, monospace',
                    color: activeModel === m ? '#34d399' : 'var(--text-body)',
                    background: activeModel === m ? 'rgba(16,185,129,0.08)' : 'transparent',
                    border: 'none',
                    cursor: 'pointer',
                    transition: 'background 0.15s ease',
                    fontWeight: activeModel === m ? 600 : 400,
                  }}
                  onMouseEnter={e => {
                    if (activeModel !== m) {
                      (e.currentTarget as HTMLButtonElement).style.background = 'var(--bg-hover)';
                    }
                  }}
                  onMouseLeave={e => {
                    if (activeModel !== m) {
                      (e.currentTarget as HTMLButtonElement).style.background = 'transparent';
                    }
                  }}
                >
                  <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', flex: 1 }}>{m}</span>
                  {activeModel === m && <Check style={{ width: 12, height: 12, color: '#34d399', flexShrink: 0 }} />}
                </button>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
