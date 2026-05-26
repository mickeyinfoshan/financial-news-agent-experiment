import {
  Activity,
  AlertTriangle,
  Braces,
  ExternalLink,
  FileText,
  GitBranch,
  ListChecks,
  LoaderCircle,
  RefreshCw,
  Send,
} from "lucide-react";
import { useMemo, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import ReactMarkdown from "react-markdown";

import { ApiError, requestAnswer } from "./api";
import type {
  AgentTrace,
  AnswerClaim,
  AnswerResponse,
  Citation,
  EvidenceItem,
  RunWarning,
  TraceAction,
  TraceObservation,
} from "./types";
import "./App.css";

const DEFAULT_QUESTION = "What happened to Nvidia over the last month?";
const EVIDENCE_MARKER_PATTERN = /\[(ev_[A-Za-z0-9_-]+)\]/g;

function App() {
  const [question, setQuestion] = useState(DEFAULT_QUESTION);
  const [answer, setAnswer] = useState<AnswerResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  async function submitQuestion(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedQuestion = question.trim();
    if (!trimmedQuestion) {
      setError("Question cannot be blank.");
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const response = await requestAnswer(trimmedQuestion);
      setAnswer(response);
    } catch (requestError) {
      setError(
        requestError instanceof ApiError
          ? requestError.message
          : "The API could not be reached.",
      );
    } finally {
      setIsLoading(false);
    }
  }

  const routeLabel = answer?.route ?? answer?.status ?? "ready";
  const actionCount = answer?.trace?.actions?.length ?? 0;
  const observationCount = answer?.trace?.observations?.length ?? 0;

  return (
    <main className="app-shell">
      <section className="query-band" aria-label="Financial news query">
        <div className="brand-block">
          <div className="brand-mark" aria-hidden="true">
            <Activity size={22} />
          </div>
          <div>
            <h1>Financial News Agent</h1>
            <p>Live research console</p>
          </div>
        </div>

        <form className="query-form" onSubmit={submitQuestion}>
          <label htmlFor="question">Question</label>
          <div className="question-row">
            <textarea
              id="question"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              rows={4}
              disabled={isLoading}
            />
            <button className="icon-button" type="submit" disabled={isLoading} title="Submit">
              {isLoading ? <LoaderCircle className="spin" size={20} /> : <Send size={20} />}
              <span>Run</span>
            </button>
          </div>
        </form>

        <div className="status-strip">
          <StatusPill status={routeLabel} />
          <Metric label="Sources" value={String(answer?.evidence.length ?? 0)} />
          <Metric label="Claims" value={String(answer?.claims.length ?? 0)} />
          <Metric label="Citations" value={String(answer?.citations.length ?? 0)} />
          <Metric label="Warnings" value={String(answer?.warnings.length ?? 0)} />
          <Metric label="Trace" value={`${actionCount}/${observationCount}`} />
          <button
            className="ghost-button"
            type="button"
            onClick={() => {
              setQuestion(DEFAULT_QUESTION);
              setError(null);
            }}
            disabled={isLoading}
            title="Reset question"
          >
            <RefreshCw size={16} />
            <span>Reset</span>
          </button>
        </div>
      </section>

      {error ? (
        <section className="error-band" role="alert">
          <AlertTriangle size={18} />
          <span>{error}</span>
        </section>
      ) : null}

      <section className="workspace-grid">
        <article className="answer-pane">
          <PanelHeader icon={<FileText size={18} />} title="Answer" detail={answer?.run_id} />
          <div className="answer-body">
            {isLoading ? <LoadingRows /> : <AnswerMarkdown answer={answer} />}
          </div>
        </article>

        <aside className="side-pane">
          <RunPanel answer={answer} />
          <SourcesPanel evidence={answer?.evidence ?? []} />
          <WarningsPanel warnings={answer?.warnings ?? []} />
          <ClaimsPanel claims={answer?.claims ?? []} evidence={answer?.evidence ?? []} />
          <CitationsPanel citations={answer?.citations ?? []} evidence={answer?.evidence ?? []} />
          <TracePanel trace={answer?.trace ?? null} />
          <MetadataPanel metadata={answer?.metadata ?? null} />
        </aside>
      </section>
    </main>
  );
}

function StatusPill({ status }: { status: string }) {
  return <span className={`status-pill status-${normalizeClass(status)}`}>{status}</span>;
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <span className="metric">
      <strong>{value}</strong>
      <span>{label}</span>
    </span>
  );
}

function PanelHeader({
  icon,
  title,
  detail,
}: {
  icon: ReactNode;
  title: string;
  detail?: string;
}) {
  return (
    <header className="panel-header">
      <span className="panel-title">
        {icon}
        {title}
      </span>
      {detail ? <span className="panel-detail">{detail}</span> : null}
    </header>
  );
}

function AnswerMarkdown({ answer }: { answer: AnswerResponse | null }) {
  const renderedMarkdown = useMemo(
    () => (answer ? renderCitationMarkdown(answer.final_answer, answer.evidence) : ""),
    [answer],
  );

  if (!answer) {
    return <p className="empty-state">No answer yet.</p>;
  }

  return (
    <ReactMarkdown
      components={{
        a: ({ children, href }) => {
          const isCitation = href?.startsWith("#source-") ?? false;
          const isMissingCitation = href?.startsWith("#missing-source-") ?? false;
          if (isCitation || isMissingCitation) {
            return (
              <a
                className={`citation-link ${isMissingCitation ? "citation-missing" : ""}`}
                href={href}
                title={isMissingCitation ? "Source was not returned" : "Jump to source"}
              >
                {children}
              </a>
            );
          }

          return (
            <a href={href} target="_blank" rel="noreferrer">
              {children}
            </a>
          );
        },
      }}
    >
      {renderedMarkdown}
    </ReactMarkdown>
  );
}

function RunPanel({ answer }: { answer: AnswerResponse | null }) {
  return (
    <section className="side-section">
      <PanelHeader icon={<Activity size={17} />} title="Run" detail={answer?.status} />
      {answer ? (
        <dl className="field-grid">
          <dt>run_id</dt>
          <dd>
            <code>{answer.run_id}</code>
          </dd>
          <dt>question</dt>
          <dd>{answer.question}</dd>
          <dt>status</dt>
          <dd>{answer.status}</dd>
          <dt>route</dt>
          <dd>{answer.route ?? "none"}</dd>
          <dt>created_at</dt>
          <dd>{formatDateTime(answer.created_at)}</dd>
          <dt>completed_at</dt>
          <dd>{answer.completed_at ? formatDateTime(answer.completed_at) : "not reported"}</dd>
        </dl>
      ) : (
        <div className="section-body">
          <p className="empty-state">No run yet.</p>
        </div>
      )}
    </section>
  );
}

function SourcesPanel({ evidence }: { evidence: EvidenceItem[] }) {
  return (
    <section className="side-section">
      <PanelHeader icon={<ExternalLink size={17} />} title="Sources" />
      <div className="source-list">
        {evidence.length ? (
          evidence.map((item, index) => (
            <SourceCard key={item.evidence_id} item={item} citationNumber={index + 1} />
          ))
        ) : (
          <p className="empty-state">No sources returned.</p>
        )}
      </div>
    </section>
  );
}

function SourceCard({ item, citationNumber }: { item: EvidenceItem; citationNumber: number }) {
  const publishedDate = formatDate(item.published_at);
  return (
    <article className="source-card" id={sourceAnchorId(item.evidence_id)}>
      <div className="source-topline">
        <span>
          <span className="source-number">{citationNumber}</span>
          {item.provider}
        </span>
        <span>{publishedDate}</span>
      </div>
      <h3>{item.title ?? item.evidence_id}</h3>
      <p>{item.excerpt}</p>
      <dl className="compact-grid">
        <dt>source_type</dt>
        <dd>{item.source_type}</dd>
        <dt>retrieved_at</dt>
        <dd>{formatDateTime(item.retrieved_at)}</dd>
        <dt>raw_payload_hash</dt>
        <dd>
          <code>{item.raw_payload_hash}</code>
        </dd>
      </dl>
      <JsonDetails title="metadata" value={item.metadata} />
      <footer>
        <code>{item.evidence_id}</code>
        {item.url_or_uri ? (
          <a href={item.url_or_uri} target="_blank" rel="noreferrer" title="Open source">
            <ExternalLink size={15} />
          </a>
        ) : null}
      </footer>
    </article>
  );
}

function WarningsPanel({ warnings }: { warnings: RunWarning[] }) {
  return (
    <section className="side-section">
      <PanelHeader icon={<AlertTriangle size={17} />} title="Warnings" />
      <div className="warning-list">
        {warnings.length ? (
          warnings.map((warning) => (
            <div className="warning-row" key={`${warning.code}-${warning.provider ?? "agent"}`}>
              <code>{warning.code}</code>
              <span>{warning.message}</span>
              <dl className="compact-grid">
                <dt>provider</dt>
                <dd>{warning.provider ?? "none"}</dd>
                <dt>retryable</dt>
                <dd>{String(warning.retryable)}</dd>
              </dl>
              <JsonDetails title="metadata" value={warning.metadata} />
            </div>
          ))
        ) : (
          <p className="empty-state">No warnings returned.</p>
        )}
      </div>
    </section>
  );
}

function ClaimsPanel({ claims, evidence }: { claims: AnswerClaim[]; evidence: EvidenceItem[] }) {
  return (
    <section className="side-section">
      <PanelHeader icon={<ListChecks size={17} />} title="Claims" />
      <div className="audit-list">
        {claims.length ? (
          claims.map((claim) => (
            <article className="audit-row" key={claim.claim_id}>
              <div className="audit-row-header">
                <code>{claim.claim_id}</code>
                <span>{claim.claim_type}</span>
              </div>
              <p>{claim.claim_text}</p>
              <dl className="compact-grid">
                <dt>confidence</dt>
                <dd>{claim.confidence.toFixed(2)}</dd>
                <dt>evidence_ids</dt>
                <dd>
                  <EvidenceLinks evidenceIds={claim.evidence_ids} evidence={evidence} />
                </dd>
              </dl>
            </article>
          ))
        ) : (
          <p className="empty-state">No claims returned.</p>
        )}
      </div>
    </section>
  );
}

function CitationsPanel({
  citations,
  evidence,
}: {
  citations: Citation[];
  evidence: EvidenceItem[];
}) {
  return (
    <section className="side-section">
      <PanelHeader icon={<GitBranch size={17} />} title="Citations" />
      <div className="audit-list">
        {citations.length ? (
          citations.map((citation) => (
            <article className="audit-row" key={citation.citation_id}>
              <div className="audit-row-header">
                <code>{citation.citation_id}</code>
                <span>{citation.support_level}</span>
              </div>
              <dl className="compact-grid">
                <dt>claim_id</dt>
                <dd>
                  <code>{citation.claim_id}</code>
                </dd>
                <dt>evidence_id</dt>
                <dd>
                  <EvidenceLinks evidenceIds={[citation.evidence_id]} evidence={evidence} />
                </dd>
              </dl>
            </article>
          ))
        ) : (
          <p className="empty-state">No citations returned.</p>
        )}
      </div>
    </section>
  );
}

function TracePanel({ trace }: { trace: AgentTrace | null }) {
  const actions = useMemo(() => trace?.actions ?? [], [trace]);
  const observations = useMemo(() => trace?.observations ?? [], [trace]);

  return (
    <section className="side-section">
      <PanelHeader
        icon={<Activity size={17} />}
        title="Trace"
        detail={trace?.stop_reason ?? undefined}
      />
      <div className="trace-list">
        {trace ? (
          <dl className="compact-grid">
            <dt>stop_reason</dt>
            <dd>{trace.stop_reason ?? "none"}</dd>
            <dt>repair_count</dt>
            <dd>{String(trace.repair_count ?? 0)}</dd>
          </dl>
        ) : null}
        {actions.length ? (
          actions.map((action) => <TraceRow key={action.action_id} action={action} />)
        ) : (
          <p className="empty-state">No trace actions returned.</p>
        )}
        {observations.length ? (
          <>
            <h3 className="subsection-title">Observations</h3>
            {observations.map((observation) => (
              <ObservationRow key={observation.observation_id} observation={observation} />
            ))}
          </>
        ) : null}
      </div>
    </section>
  );
}

function TraceRow({ action }: { action: TraceAction }) {
  return (
    <div className="trace-row">
      <span className="trace-dot" aria-hidden="true" />
      <div>
        <strong>{action.action_type}</strong>
        <p>{action.reason}</p>
        <dl className="compact-grid">
          <dt>action_id</dt>
          <dd>
            <code>{action.action_id}</code>
          </dd>
          <dt>created_at</dt>
          <dd>{formatDateTime(action.created_at)}</dd>
        </dl>
        <JsonDetails title="metadata" value={action.metadata} />
      </div>
    </div>
  );
}

function ObservationRow({ observation }: { observation: TraceObservation }) {
  return (
    <div className="observation-row">
      <div className="audit-row-header">
        <code>{observation.observation_id}</code>
        <span>{observation.action_id}</span>
      </div>
      <p>{observation.summary}</p>
      <dl className="compact-grid">
        <dt>created_at</dt>
        <dd>{formatDateTime(observation.created_at)}</dd>
        <dt>evidence_ids</dt>
        <dd>{observation.evidence_ids.length ? observation.evidence_ids.join(", ") : "none"}</dd>
        <dt>warning_codes</dt>
        <dd>{observation.warning_codes.length ? observation.warning_codes.join(", ") : "none"}</dd>
      </dl>
      <JsonDetails title="metadata" value={observation.metadata} />
    </div>
  );
}

function MetadataPanel({ metadata }: { metadata: Record<string, unknown> | null }) {
  return (
    <section className="side-section">
      <PanelHeader icon={<Braces size={17} />} title="Metadata" />
      <div className="section-body">
        {metadata ? (
          <pre className="json-block">{formatJson(metadata)}</pre>
        ) : (
          <p className="empty-state">No metadata returned.</p>
        )}
      </div>
    </section>
  );
}

function EvidenceLinks({
  evidenceIds,
  evidence,
}: {
  evidenceIds: string[];
  evidence: EvidenceItem[];
}) {
  if (!evidenceIds.length) {
    return "none";
  }

  const numbersByEvidenceId = evidenceNumberMap(evidence);
  return (
    <span className="evidence-link-list">
      {evidenceIds.map((evidenceId) => {
        const citationNumber = numbersByEvidenceId.get(evidenceId);
        return (
          <a
            className={`citation-link ${citationNumber ? "" : "citation-missing"}`}
            href={`#${citationNumber ? sourceAnchorId(evidenceId) : `missing-source-${normalizeClass(evidenceId)}`}`}
            key={evidenceId}
            title={citationNumber ? "Jump to source" : "Source was not returned"}
          >
            {citationNumber ?? evidenceId}
          </a>
        );
      })}
    </span>
  );
}

function JsonDetails({ title, value }: { title: string; value: unknown }) {
  return (
    <details className="json-details">
      <summary>{title}</summary>
      <pre>{formatJson(value)}</pre>
    </details>
  );
}

function LoadingRows() {
  return (
    <div className="loading-rows" aria-label="Loading">
      <span />
      <span />
      <span />
      <span />
    </div>
  );
}

function formatDateTime(value: string) {
  return new Intl.DateTimeFormat("en", {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}

function formatDate(value: string | null) {
  if (!value) {
    return "undated";
  }

  return new Intl.DateTimeFormat("en", {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(new Date(value));
}

function renderCitationMarkdown(markdown: string, evidence: EvidenceItem[]) {
  const numbersByEvidenceId = evidenceNumberMap(evidence);

  return markdown.replace(EVIDENCE_MARKER_PATTERN, (_marker, evidenceId: string) => {
    const citationNumber = numbersByEvidenceId.get(evidenceId);
    const label = citationNumber ? String(citationNumber) : evidenceId;
    const anchorId = citationNumber
      ? sourceAnchorId(evidenceId)
      : `missing-source-${normalizeClass(evidenceId)}`;
    return `[${label}](#${anchorId})`;
  });
}

function evidenceNumberMap(evidence: EvidenceItem[]) {
  return new Map(evidence.map((item, index) => [item.evidence_id, index + 1] as const));
}

function sourceAnchorId(evidenceId: string) {
  return `source-${normalizeClass(evidenceId)}`;
}

function formatJson(value: unknown) {
  return JSON.stringify(value, null, 2);
}

function normalizeClass(value: string) {
  return value.toLowerCase().replace(/[^a-z0-9]+/g, "-");
}

export default App;
