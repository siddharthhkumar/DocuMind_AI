// DocuMind AI — TypeScript Type Definitions

// ── Document Types ────────────────────────────────────────────

export type DocumentStatus = "processing" | "ready" | "failed";
export type DocumentType = "pdf" | "docx" | "txt";

export interface DocumentMetadata {
  id: string;
  filename: string;
  original_filename: string;
  document_type: DocumentType;
  title: string | null;
  description: string | null;
  tags: string[];
  file_size_bytes: number;
  chunk_count: number;
  status: DocumentStatus;
  created_at: string;
  updated_at: string;

  // DB rich metadata
  author?: string | null;
  subject?: string | null;
  keywords?: string | null;
  page_count?: number;
  language?: string | null;

  // AI Generated Summary fields
  summary_executive?: string | null;
  summary_topics?: string[];
  summary_findings?: string[];
  summary_action_items?: string[];
  summary_terms?: string[];
}

export interface DocumentListResponse {
  documents: DocumentMetadata[];
  total: number;
  page: number;
  page_size: number;
}

export interface DocumentUploadResponse {
  document: DocumentMetadata;
  message: string;
}

export interface DocumentDeleteResponse {
  id: string;
  message: string;
}

// ── Query Types ───────────────────────────────────────────────

export interface QueryRequest {
  question: string;
  document_ids?: string[];
  top_k?: number;
  stream?: boolean;
}

export interface SourceChunk {
  document_id: string;
  document_filename: string;
  chunk_index: number;
  content: string;
  relevance_score: number;
  page_number: number | null;
}

export interface QueryResponse {
  question: string;
  answer: string;
  sources: SourceChunk[];
  model_used: string;
  tokens_used: number | null;
  processing_time_ms: number;
}

// ── Stream Types ──────────────────────────────────────────────

export type StreamChunkType = "token" | "sources" | "done" | "error";

export interface StreamChunk {
  type: StreamChunkType;
  content?: string;
  sources?: SourceChunk[];
  error?: string;
}

// ── Chat Message ──────────────────────────────────────────────

export type MessageRole = "user" | "assistant" | "system";

export interface ChatMessage {
  id: string;
  role: MessageRole;
  content: string;
  sources?: SourceChunk[];
  timestamp: Date;
  isStreaming?: boolean;
}

// ── Health ────────────────────────────────────────────────────

export interface HealthResponse {
  status: string;
  version: string;
  environment: string;
  timestamp: string;
  services: Record<string, string>;
}

// ── UI State ──────────────────────────────────────────────────

export interface UploadState {
  isUploading: boolean;
  progress: number;
  error: string | null;
}

export interface QueryState {
  isLoading: boolean;
  isStreaming: boolean;
  error: string | null;
}

export interface ResearchAnalysisResponse {
  document_id: string;
  title: string;
  authors: string;
  abstract: string;
  keywords: string[];
  methodology: string;
  dataset: string;
  sample_size: string;
  models_used: string[];
  evaluation_metrics: string[];
  results: string;
  limitations: string;
  future_work: string;
  analyzed_at: string;
}
