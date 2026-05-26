export interface AnswerResponse {
  run_id: string;
  question: string;
  status: string;
  route: string | null;
  final_answer: string;
  evidence: EvidenceItem[];
  claims: AnswerClaim[];
  warnings: RunWarning[];
  citations: Citation[];
  trace: AgentTrace | null;
  metadata: Record<string, unknown>;
  created_at: string;
  completed_at: string | null;
}

export interface EvidenceItem {
  evidence_id: string;
  run_id: string;
  source_type: string;
  provider: string;
  title: string | null;
  url_or_uri: string | null;
  published_at: string | null;
  retrieved_at: string;
  excerpt: string;
  raw_payload_hash: string;
  metadata: Record<string, unknown>;
}

export interface RunWarning {
  code: string;
  message: string;
  provider: string | null;
  retryable: boolean;
  metadata: Record<string, unknown>;
}

export interface AnswerClaim {
  claim_id: string;
  claim_text: string;
  claim_type: string;
  evidence_ids: string[];
  confidence: number;
}

export interface Citation {
  citation_id: string;
  claim_id: string;
  evidence_id: string;
  support_level: string;
}

export interface AgentTrace {
  actions?: TraceAction[];
  observations?: TraceObservation[];
  stop_reason?: string | null;
  repair_count?: number;
}

export interface TraceAction {
  action_id: string;
  action_type: string;
  reason: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface TraceObservation {
  observation_id: string;
  action_id: string;
  summary: string;
  evidence_ids: string[];
  warning_codes: string[];
  metadata: Record<string, unknown>;
  created_at: string;
}
