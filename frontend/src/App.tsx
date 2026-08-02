import { useState, useEffect } from 'react';
import type {
  Session,
  Message,
  Artifact
} from './services/api';
import {
  fetchSessions,
  createSession,
  fetchSessionDetail,
  deleteSession,
  fetchIngestStatus,
  streamChatResponse
} from './services/api';
import { Sidebar } from './components/Sidebar';
import { ChatWorkspace } from './components/ChatWorkspace';
import { ArtifactViewer } from './components/ArtifactViewer';

export function App() {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [activeSessionTitle, setActiveSessionTitle] = useState<string>('New Chat');
  const [messages, setMessages] = useState<Message[]>([]);
  const [artifacts, setArtifacts] = useState<Artifact[]>([]);
  const [activeArtifact, setActiveArtifact] = useState<Artifact | null>(null);

  const [activeProvider, setActiveProvider] = useState<string>('ollama');
  const [activeModel, setActiveModel] = useState<string>('llama3:latest');
  const [skillMode, setSkillMode] = useState<string>('qa');
  const [isStreaming, setIsStreaming] = useState<boolean>(false);
  const [theme, setTheme] = useState<'dark' | 'light'>(() => {
    return (localStorage.getItem('lenny_theme') as 'dark' | 'light') || 'dark';
  });

  const [ingestStatus, setIngestStatus] = useState<{ indexed: boolean; total_chunks: number }>({
    indexed: true,
    total_chunks: 15203
  });

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('lenny_theme', theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme(prev => (prev === 'dark' ? 'light' : 'dark'));
  };

  useEffect(() => {
    loadSessions();
    fetchIngestStatus().then(status => setIngestStatus(status));
  }, []);

  const loadSessions = async () => {
    try {
      const list = await fetchSessions();
      setSessions(list);
      if (list.length > 0 && !activeSessionId) {
        selectSession(list[0].id);
      } else if (list.length === 0) {
        handleNewChat();
      }
    } catch (e) {
      console.error('Error loading sessions:', e);
    }
  };

  const selectSession = async (id: string) => {
    setActiveSessionId(id);
    try {
      const detail = await fetchSessionDetail(id);
      setActiveSessionTitle(detail.title);
      setActiveProvider(detail.active_llm || 'ollama');
      setActiveModel(detail.model_name || 'llama3:latest');
      setSkillMode(detail.skill_mode || 'qa');
      setMessages(detail.messages || []);
      setArtifacts(detail.artifacts || []);
    } catch (e) {
      console.error('Error selecting session:', e);
    }
  };

  const handleNewChat = async () => {
    try {
      const newSess = await createSession({
        title: 'New Chat',
        active_llm: activeProvider,
        model_name: activeModel,
        skill_mode: skillMode
      });
      setSessions(prev => [newSess, ...prev]);
      setActiveSessionId(newSess.id);
      setActiveSessionTitle('New Chat');
      setMessages([]);
      setArtifacts([]);
      setActiveArtifact(null);
    } catch (e) {
      console.error('Error creating new session:', e);
    }
  };

  const handleDeleteSession = async (id: string) => {
    try {
      await deleteSession(id);
      const updated = sessions.filter(s => s.id !== id);
      setSessions(updated);
      if (activeSessionId === id) {
        if (updated.length > 0) {
          selectSession(updated[0].id);
        } else {
          handleNewChat();
        }
      }
    } catch (e) {
      console.error('Error deleting session:', e);
    }
  };

  const handleSendMessage = async (query: string, overrideSkillMode?: string) => {
    const effectiveSkillMode = overrideSkillMode || skillMode;
    let currentSessId = activeSessionId;
    if (!currentSessId) {
      const newSess = await createSession({
        title: query.slice(0, 30),
        active_llm: activeProvider,
        model_name: activeModel,
        skill_mode: effectiveSkillMode
      });
      currentSessId = newSess.id;
      setActiveSessionId(currentSessId);
      setSessions(prev => [newSess, ...prev]);
    }

    const tempUserMsg: Message = {
      id: `usr-${Date.now()}`,
      session_id: currentSessId,
      role: 'user',
      content: query,
      created_at: new Date().toISOString()
    };

    const tempAssistMsgId = `ast-${Date.now()}`;
    const tempAssistMsg: Message = {
      id: tempAssistMsgId,
      session_id: currentSessId,
      role: 'assistant',
      content: '',
      sources: [],
      created_at: new Date().toISOString()
    };

    setMessages(prev => [...prev, tempUserMsg, tempAssistMsg]);
    setIsStreaming(true);

    streamChatResponse(
      {
        session_id: currentSessId,
        message: query,
        llm_provider: activeProvider,
        model_name: activeModel,
        skill_mode: effectiveSkillMode
      },
      {
        onMetadata: (meta) => {
          setMessages(prev =>
            prev.map(m => (m.id === tempAssistMsgId ? { ...m, sources: meta.sources } : m))
          );
        },
        onToken: (token) => {
          setMessages(prev =>
            prev.map(m =>
              m.id === tempAssistMsgId ? { ...m, content: m.content + token } : m
            )
          );
        },
        onArtifact: (art) => {
          setArtifacts(prev => {
            const exists = prev.some(a => a.id === art.id);
            return exists ? prev.map(a => a.id === art.id ? art : a) : [...prev, art];
          });
          if (art.message_id) {
            setMessages(prev =>
              prev.map(m => (m.id === tempAssistMsgId ? { ...m, id: art.message_id! } : m))
            );
          }
          setActiveArtifact(art); // Auto-open side drawer when artifact generated
        },
        onDone: () => {
          setIsStreaming(false);
          loadSessions();
        },
        onError: (err) => {
          console.error('Streaming error:', err);
          setIsStreaming(false);
        }
      }
    );
  };

  return (
    <div className="theme-transition" style={{ display: 'flex', height: '100vh', width: '100vw', overflow: 'hidden', backgroundColor: 'var(--bg-base)', color: 'var(--text-main)' }}>
      {/* Left Sidebar */}
      <Sidebar
        sessions={sessions}
        activeSessionId={activeSessionId}
        onSelectSession={selectSession}
        onNewChat={handleNewChat}
        onDeleteSession={handleDeleteSession}
        ingestStatus={ingestStatus}
        theme={theme}
        onToggleTheme={toggleTheme}
      />

      {/* Main Workspace Area & Side-by-Side Artifact Drawer */}
      <div className="flex-1 flex overflow-hidden" style={{ height: '100%' }}>
        <ChatWorkspace
          activeSessionTitle={activeSessionTitle}
          messages={messages}
          artifacts={artifacts}
          isStreaming={isStreaming}
          activeProvider={activeProvider}
          activeModel={activeModel}
          skillMode={skillMode}
          theme={theme}
          onToggleTheme={toggleTheme}
          onProviderChange={setActiveProvider}
          onModelChange={setActiveModel}
          onSkillModeChange={setSkillMode}
          onSendMessage={handleSendMessage}
          onOpenArtifact={setActiveArtifact}
        />

        {/* Side-by-Side Claude-Style Artifact Drawer */}
        <ArtifactViewer
          key={activeArtifact?.id ?? 'no-artifact'}
          artifact={activeArtifact}
          onClose={() => setActiveArtifact(null)}
        />
      </div>
    </div>
  );
}

export default App;
