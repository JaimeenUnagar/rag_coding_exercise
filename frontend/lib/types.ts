export interface QueryFilters {
  card_ids: string[];
  issuers: string[];
  categories: string[];
  is_comparison: boolean;
}

export interface Citation {
  number: number;
  card_name: string;
  issuer: string;
  section: string | null;
  source_document: string;
  source_url: string;
  chunk_id: string;
}

export interface LatencyMs {
  retrieval?: number;
  rerank?: number;
  llm?: number;
  total?: number;
}

export interface DonePayload {
  query_id: string;
  answer: string;
  citations: Citation[];
  latency_ms: LatencyMs;
  retrieved_chunks: number;
}

export interface CardMetadata {
  card_id: string;
  card_name: string;
  issuer: string;
  category: string;
  effective_date: string | null;
  source_url: string;
  chunk_count: number;
}

export type StreamStatus = "idle" | "streaming" | "done" | "error";
