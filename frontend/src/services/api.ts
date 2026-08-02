const API_BASE = "http://localhost:8000/api";

export interface Session {
  id: string;
  title: string;
  active_llm: string;
  model_name: string;
  skill_mode: string;
  created_at: string;
  updated_at: string;
}

export interface Message {
  id: string;
  session_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  sources?: CitationSource[];
  created_at: string;
}

export interface CitationSource {
  id: string;
  guest: string;
  title: string;
  publish_date: string;
  slug: string;
  excerpt: string;
}

export interface Artifact {
  id: string;
  session_id: string;
  message_id?: string;
  type: 'html' | 'markdown' | 'code';
  title: string;
  content: string;
  created_at: string;
}

export interface SessionDetail extends Session {
  messages: Message[];
  artifacts: Artifact[];
}

export interface Settings {
  default_llm_provider: string;
  ollama_base_url: string;
  ollama_model: string;
  claude_available: boolean;
  openai_available: boolean;
}

export async function fetchSessions(): Promise<Session[]> {
  const res = await fetch(`${API_BASE}/sessions`);
  if (!res.ok) throw new Error("Failed to fetch sessions");
  return res.json();
}

export async function createSession(params?: { title?: string; active_llm?: string; model_name?: string; skill_mode?: string }): Promise<Session> {
  const res = await fetch(`${API_BASE}/sessions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params || {})
  });
  if (!res.ok) throw new Error("Failed to create session");
  return res.json();
}

export async function fetchSessionDetail(sessionId: string): Promise<SessionDetail> {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}`);
  if (!res.ok) throw new Error("Failed to fetch session detail");
  return res.json();
}

export async function deleteSession(sessionId: string): Promise<void> {
  await fetch(`${API_BASE}/sessions/${sessionId}`, { method: "DELETE" });
}

export async function fetchSettings(): Promise<Settings> {
  const res = await fetch(`${API_BASE}/settings`);
  if (!res.ok) throw new Error("Failed to fetch settings");
  return res.json();
}

export async function updateSettings(data: { llm_provider?: string; ollama_model?: string }): Promise<void> {
  await fetch(`${API_BASE}/settings`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data)
  });
}

export async function fetchOllamaModels(): Promise<{ online: boolean; models: string[] }> {
  try {
    const res = await fetch(`${API_BASE}/settings/ollama/models`);
    if (res.ok) return res.json();
  } catch (e) {
    console.error(e);
  }
  return { online: false, models: ["llama3:latest", "mistral", "qwen2.5"] };
}

export async function fetchIngestStatus(): Promise<{ indexed: boolean; total_chunks: number }> {
  try {
    const res = await fetch(`${API_BASE}/ingest/status`);
    if (res.ok) return res.json();
  } catch (e) {
    console.error(e);
  }
  return { indexed: false, total_chunks: 0 };
}

export interface StreamCallbacks {
  onMetadata?: (meta: { skill_mode: string; sources: CitationSource[] }) => void;
  onToken?: (token: string) => void;
  onArtifact?: (artifact: Artifact) => void;
  onDone?: () => void;
  onError?: (err: any) => void;
}

export async function streamChatResponse(
  params: {
    session_id: string;
    message: string;
    llm_provider: string;
    model_name: string;
    skill_mode: string;
  },
  callbacks: StreamCallbacks
) {
  try {
    const response = await fetch(`${API_BASE}/chat/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(params)
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const reader = response.body?.getReader();
    if (!reader) throw new Error("No response body stream available");

    const decoder = new TextDecoder("utf-8");
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n\n");
      buffer = lines.pop() || "";

      for (const line of lines) {
        const trimmed = line.trim();
        if (trimmed.startsWith("data: ")) {
          const jsonStr = trimmed.replace("data: ", "");
          try {
            const data = JSON.parse(jsonStr);
            if (data.type === "metadata") {
              callbacks.onMetadata?.({ skill_mode: data.skill_mode, sources: data.sources || [] });
            } else if (data.type === "token") {
              callbacks.onToken?.(data.content || "");
            } else if (data.type === "artifact") {
              callbacks.onArtifact?.(data.artifact);
            } else if (data.type === "done") {
              callbacks.onDone?.();
            }
          } catch (e) {
            console.error("Error parsing SSE line:", e);
          }
        }
      }
    }
  } catch (err) {
    callbacks.onError?.(err);
  }
}
