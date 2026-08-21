/**
 * api.ts — Backend fetch wrapper
 * ================================
 * All API calls to the FastAPI backend go through here.
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "/api";

async function request<T>(
  endpoint: string,
  options?: RequestInit
): Promise<T> {
  const res = await fetch(`${API_BASE}${endpoint}`, {
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
    ...options,
  });

  if (!res.ok) {
    const errorBody = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errorBody.detail || `API error: ${res.status}`);
  }

  return res.json();
}

// ─── Types ───

export interface HealthResponse {
  status: string;
  api_key_configured: boolean;
  pipeline_ready: boolean;
  document_indexed: boolean;
}

export interface ConfigureResponse {
  status: string;
  message: string;
}

export interface UploadResponse {
  status: string;
  chunks: number;
  filename: string;
}

export interface Source {
  source: string;
  chunk_index: number;
  similarity: number;
  preview: string;
}

export interface AskResponse {
  answer: string;
  sources: Source[];
  retrieved_chunks: number;
  question: string;
}

export interface StatsResponse {
  indexed: boolean;
  total_chunks?: number;
  sources?: string[];
  embedding_model?: string;
  llm_model?: string;
}

// ─── API Functions ───

export const api = {
  health: () => request<HealthResponse>("/health"),

  configure: (apiKey: string) =>
    request<ConfigureResponse>("/configure", {
      method: "POST",
      body: JSON.stringify({ api_key: apiKey }),
    }),

  upload: async (file: File): Promise<UploadResponse> => {
    const formData = new FormData();
    formData.append("file", file);

    const res = await fetch(`${API_BASE}/upload`, {
      method: "POST",
      body: formData,
      // Do NOT set Content-Type header — browser sets it with boundary
    });

    if (!res.ok) {
      const errorBody = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(errorBody.detail || `Upload failed: ${res.status}`);
    }

    return res.json();
  },

  ask: (question: string, topK: number = 5) =>
    request<AskResponse>("/ask", {
      method: "POST",
      body: JSON.stringify({ question, top_k: topK }),
    }),

  stats: () => request<StatsResponse>("/stats"),
};
