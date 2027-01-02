"use client";

import { use, useState, useEffect, useCallback, useRef } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useAuth } from "@/hooks/use-auth";
import {
  DeleteButton, DeleteDialog, DeletedSection, ReanalyzeDialog, useDeletions,
  type Deletion, type DeletionTarget,
} from "@/components/deletions";
import apiClient from "@/lib/api-client";
import {
  normalize,
  isPass,
  isFail,
  isInsufficient,
  isAnalyzing as isAnalyzingStatus,
  statusCls,
  statusLabel,
} from "@/lib/normalize";
import {
  ArrowLeft,
  FileText,
  Brain,
  CheckCircle2,
  AlertTriangle,
  Loader2,
  Sparkles,
  ChevronDown,
  ChevronUp,
  XCircle,
  MinusCircle,
  TrendingUp,
  TrendingDown,
  Scale,
  Target,
  Zap,
  Clock,
  DollarSign,
  Hash,
  BookOpen,
  CheckSquare,
  Square,
  Plus,
  Upload,
  PenLine,
  Check,
  Undo2,
  RefreshCw,
  X,
} from "lucide-react";

/* ------------------------------------------------------------------ */
/*  Types (matching the REAL backend API response)                     */
/* ------------------------------------------------------------------ */

interface TenderDetail {
  id: string;
  title: string;
  tender_code: string | null;
  description: string | null;
  estimated_value: number | null;
  procuring_entity: string | null;
  procurement_method: string | null;
  evaluation_method: string | null;
  funding_source: string | null;
  publish_date: string | null;
  submission_deadline: string | null;
  contract_duration_days: number | null;
  bid_security_amount: number | null;
  technical_weight: number | null;
  price_weight: number | null;
  minimum_technical_score: number | null;
  warranty_period: string | null;
  status: string;
  win_probability: number | null;
  decision: string | null;
  decision_reason: string | null;
  raw_data: Record<string, unknown> | null;
  ai_analysis_result: Record<string, unknown> | null;
}

interface ParsedParams {
  [key: string]: unknown;
}

interface AIRequirement {
  id: string;
  raw_text: string;
  group: string;
  type: string;
  source_page: number;
  source_bbox?: number[];
  source_section?: string;
  confidence: number;
  max_score: number | null;
  parsed_params?: ParsedParams | null;
}

interface MatchingResult {
  requirement_id: string;
  conclusion: string;
  reasoning: string;
  evidence_used: string[];
  gap: string | null;
  source_page: number;
  category: string;
  type: string;
  raw_text: string;
  reevaluated_at?: string | null;
  previous_conclusion?: string | null;
  concluded_by?: string | null;
  ai_conclusion?: string | null;
  conclusion_note?: string | null;
  canonical_key?: string | null;
}

interface MatchingSummary {
  total: number;
  passed: number;
  failed: number;
  insufficient: number;
  gaps: number;
}

type EligibilityStatus = "eligible" | "needs_documents" | "not_eligible";

interface WinProbability {
  win_probability: number;
  eligibility_status?: EligibilityStatus | null;
  failed_mandatory?: number;
  insufficient_mandatory?: number;
  confidence_level: string;
  strengths: string[];
  weaknesses: string[];
  reasoning: string;
}

interface CostByModel {
  calls: number;
  cost_usd: number;
}

interface CostInfo {
  total_calls: number;
  total_tokens: number;
  total_cost_usd: number;
  elapsed_s?: number;
  total_duration_s?: number;
  by_model?: Record<string, CostByModel>;
}

interface AIAnalysis {
  status?: string;
  description_stale?: boolean;
  errors?: string[];
  requirements?: AIRequirement[];
  node_timings?: Record<string, number>;
  matching?: {
    matching_results: MatchingResult[];
    summary: MatchingSummary;
    last_reevaluated_at?: string | null;
  };
  win_probability?: WinProbability;
  cost?: CostInfo;
}

interface AnalysisResponse {
  status: string;
  win_probability: number | null;
  analysis: AIAnalysis | null;
}

interface Activity {
  id: string;
  tender_id: string;
  requirement_id: string | null;
  requirement_text: string | null;
  requirement_group: string | null;
  activity_type: string;
  title: string;
  description: string | null;
  evidence_needed: string | null;
  priority: string;
  weight: number;
  status: string;
  source_page: number | null;
  ai_generated: boolean;
  ai_reasoning: string | null;
  completion_type: string | null;
  completion_note: string | null;
  attachment_path: string | null;
  attachment_name: string | null;
  ai_suggested_description: string | null;
  ai_validation_result: string | null;
}

interface SuggestResponse {
  is_relevant: boolean | null;
  relevance_reason: string | null;
  mismatch_warning: string | null;
  description: string;
  document_type: string | null;
  confidence: number;
  preview_text: string | null;
}

interface ActivityProgress {
  total: number;
  done: number;
  pending: number;
  progress_percent: number;
  weighted_progress: number;
}

/* ------------------------------------------------------------------ */
/*  Helpers                                                            */
/* ------------------------------------------------------------------ */

function fmt(val: number | null | undefined): string {
  if (val == null) return "\u2014";
  if (val >= 1e9) return `${(val / 1e9).toFixed(1)} tỷ VND`;
  if (val >= 1e6) return `${(val / 1e6).toFixed(0)} triệu VND`;
  return val.toLocaleString("vi-VN") + " VND";
}

/* Requirement group definitions */
const REQUIREMENT_GROUPS = ["Tư cách", "Năng lực", "Tài chính", "Kỹ thuật", "Biểu mẫu", "Hợp đồng"] as const;
type RequirementGroup = (typeof REQUIREMENT_GROUPS)[number];
type ActivityPriority = "critical" | "high" | "medium" | "low";

interface CreateActivityPayload {
  title: string;
  priority: ActivityPriority;
  requirement_group: RequirementGroup | null;
}

type GroupConfig = { title: string; icon: React.ReactNode; order: number };

const GROUP_CONFIG: Record<RequirementGroup, GroupConfig> = {
  "Tư cách": { title: "TƯ CÁCH HỢP LỆ", icon: <BookOpen className="size-4" />, order: 0 },
  "Năng lực": { title: "NĂNG LỰC KINH NGHIỆM", icon: <Target className="size-4" />, order: 1 },
  "Tài chính": { title: "NĂNG LỰC TÀI CHÍNH", icon: <DollarSign className="size-4" />, order: 2 },
  "Kỹ thuật": { title: "YÊU CẦU KỸ THUẬT", icon: <Brain className="size-4" />, order: 3 },
  "Biểu mẫu": { title: "BIỂU MẪU", icon: <FileText className="size-4" />, order: 4 },
  "Hợp đồng": { title: "ĐIỀU KIỆN HỢP ĐỒNG", icon: <AlertTriangle className="size-4" />, order: 5 },
};

function getGroupConfig(group: string) {
  return (GROUP_CONFIG as Partial<Record<string, GroupConfig>>)[group] || { title: group.toUpperCase(), icon: <FileText className="size-4" />, order: 99 };
}

/* ------------------------------------------------------------------ */
/*  Status tag                                                         */
/* ------------------------------------------------------------------ */

function statusTag(status: string) {
  return (
    <span className={`inline-flex items-center gap-1 text-[12.5px] font-bold rounded-full px-[11px] py-[3px] whitespace-nowrap ${statusCls(status)}`}>
      {statusLabel(status)}
    </span>
  );
}

/* ------------------------------------------------------------------ */
/*  Conclusion tag                                                     */
/* ------------------------------------------------------------------ */

function eligibilityLabel(result: WinProbability | undefined): string | null {
  switch (result?.eligibility_status) {
    case "eligible":
      return "Đủ điều kiện dự thầu";
    case "needs_documents":
      return `Cần bổ sung hồ sơ (${result.insufficient_mandatory} tiêu chí bắt buộc chưa đủ căn cứ)`;
    case "not_eligible":
      return `Không đủ điều kiện (${result.failed_mandatory} tiêu chí bắt buộc không đạt)`;
    default:
      return null;
  }
}

function conclusionTag(conclusion: string) {
  if (isPass(conclusion)) {
    return (
      <span className="inline-flex items-center gap-1 text-[12px] font-bold rounded-full px-[10px] py-[2px] bg-[var(--bf-g2)] text-[var(--bf-gd)]">
        <CheckCircle2 className="size-3" />
        {conclusion}
      </span>
    );
  }
  if (isFail(conclusion)) {
    return (
      <span className="inline-flex items-center gap-1 text-[12px] font-bold rounded-full px-[10px] py-[2px] bg-[var(--bf-redbg)] text-[var(--bf-redt)]">
        <XCircle className="size-3" />
        {conclusion}
      </span>
    );
  }
  if (isInsufficient(conclusion)) {
    return (
      <span className="inline-flex items-center gap-1 text-[12px] font-bold rounded-full px-[10px] py-[2px] bg-[var(--bf-ambg)] text-[var(--bf-amt)]">
        <MinusCircle className="size-3" />
        {conclusion}
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 text-[12px] font-bold rounded-full px-[10px] py-[2px] bg-[var(--bf-n1)] text-[var(--bf-n1t)]">
      <MinusCircle className="size-3" />
      {conclusion}
    </span>
  );
}

/* ------------------------------------------------------------------ */
/*  Type badge                                                         */
/* ------------------------------------------------------------------ */

function typeBadge(type: string) {
  const t = normalize(type);
  if (t === "bắt buộc" || t === "bat buoc") {
    return (
      <span className="inline-flex items-center rounded-full px-[11px] py-[3px] text-[12.5px] font-bold bg-[var(--bf-redbg)] text-[var(--bf-redt)]">
        bắt buộc
      </span>
    );
  }
  if (t.includes("chấm điểm") || t.includes("cham diem")) {
    return (
      <span className="inline-flex items-center rounded-full px-[11px] py-[3px] text-[12.5px] font-bold bg-[var(--bf-vibg)] text-[var(--bf-vit)]">
        chấm điểm
      </span>
    );
  }
  return (
    <span className="inline-flex items-center rounded-full px-[11px] py-[3px] text-[12.5px] font-bold bg-[var(--bf-n1)] text-[var(--bf-n1t)]">
      {type}
    </span>
  );
}

/* ------------------------------------------------------------------ */
/*  Confidence bar                                                     */
/* ------------------------------------------------------------------ */

function ConfidenceBar({ value }: { value: number }) {
  const pct = Math.round(value * 100);
  const color = pct >= 80 ? "var(--bf-g)" : pct >= 50 ? "var(--bf-amt)" : "#ef4444";
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-[6px] rounded-full bg-[var(--bf-soft)] overflow-hidden">
        <div className="h-full rounded-full transition-all duration-500" style={{ width: `${pct}%`, backgroundColor: color }} />
      </div>
      <span className="text-[11px] font-bold w-8 text-right" style={{ color }}>{pct}%</span>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Win Probability Ring                                               */
/* ------------------------------------------------------------------ */

function WinRing({ probability }: { probability: number }) {
  const pct = Math.round(probability * 100);
  const circumference = 2 * Math.PI * 42;
  const offset = circumference - (pct / 100) * circumference;
  const color = pct >= 70 ? "var(--bf-g)" : pct >= 40 ? "var(--bf-amt)" : "#ef4444";

  return (
    <div className="relative inline-flex items-center justify-center">
      <svg width="120" height="120" viewBox="0 0 100 100">
        <circle cx="50" cy="50" r="42" fill="none" stroke="var(--bf-soft)" strokeWidth="8" />
        <circle
          cx="50" cy="50" r="42" fill="none"
          stroke={color} strokeWidth="8" strokeLinecap="round"
          strokeDasharray={circumference} strokeDashoffset={offset}
          transform="rotate(-90 50 50)"
          className="transition-all duration-700"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-[28px] font-semibold tracking-[-0.04em]" style={{ color }}>{pct}%</span>
        <span className="text-[10px] font-medium text-[var(--bf-ink3)]">điều kiện</span>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Analyzing Overlay                                                  */
/* ------------------------------------------------------------------ */

const ANALYSIS_STEPS = [
  { key: "load_data", label: "Tải file và phân loại PDF" },
  { key: "extract_pdf", label: "Đọc nội dung PDF → Markdown" },
  { key: "extract_toc", label: "Trích xuất mục lục HSMT" },
  { key: "extract_info", label: "Bóc tách thông tin chung gói thầu" },
  { key: "extract_requirements", label: "Bóc tách tiêu chí đánh giá" },
  { key: "index_capabilities", label: "Chỉ mục hồ sơ năng lực" },
  { key: "match_evidence", label: "Đối chiếu từng tiêu chí" },
  { key: "calculate_win", label: "Tính điều kiện dự thầu" },
];

/* Map backend current_node → step index */
const NODE_TO_STEP: Record<string, number> = {
  load_data: 0,
  extract_pdf: 1, extract_toc: 2,
  extract_info: 3,
  extract_requirements: 4, run_understand: 4,
  index_capabilities: 5, match_evidence: 6,
  calculate_win: 7, run_verify: 7, save_results: 8,
};

function AnalyzingOverlay({ analysisData, elapsedSeconds = 0 }: { analysisData?: AnalysisResponse | null; elapsedSeconds?: number }) {
  /* Read real progress from API response */
  const progress = analysisData?.analysis && typeof analysisData.analysis === "object"
    ? (analysisData.analysis as Record<string, unknown>).progress as { current_node?: string; step?: number } | undefined
    : undefined;

  const currentNode = progress?.current_node || "";
  const realStep = NODE_TO_STEP[currentNode] ?? progress?.step ?? 0;

  return (
    <div className="absolute inset-0 z-10 bg-[var(--bf-card)]/95 backdrop-blur-sm rounded-[22px] flex flex-col items-center justify-center text-center p-8">
      <div className="bf-orb mx-auto mb-4 bf-orb-live" />
      <p className="text-[15px] font-bold mb-1">AI đang phân tích... {elapsedSeconds > 0 && <span className="text-[var(--bf-g)]">{elapsedSeconds}s</span>}</p>
      {currentNode && <p className="text-[12px] text-[var(--bf-ink3)] mb-3 font-medium">{currentNode}</p>}
      <div className="space-y-2 w-full max-w-[300px]">
        {ANALYSIS_STEPS.map((s, i) => (
          <div key={s.key} className="flex items-center gap-2">
            {i < realStep ? (
              <CheckCircle2 className="size-4 text-[var(--bf-g)] shrink-0" />
            ) : i === realStep ? (
              <Loader2 className="size-4 animate-spin text-[var(--bf-g)] shrink-0" />
            ) : (
              <div className="size-4 rounded-full border-2 border-dashed border-[var(--bf-n2)] shrink-0" />
            )}
            <span className={`text-[12.5px] font-medium ${i <= realStep ? "text-[var(--bf-ink)]" : "text-[var(--bf-ink3)]"}`}>
              {s.label}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Parsed params mini tags                                            */
/* ------------------------------------------------------------------ */

function ParsedParamsTags({ params }: { params: ParsedParams }) {
  const entries = Object.entries(params).filter(([, v]) => v != null);
  if (entries.length === 0) return null;

  return (
    <div className="flex flex-wrap gap-1 mt-1.5">
      {entries.map(([key, val]) => (
        <span
          key={key}
          className="inline-flex items-center rounded-full px-2 py-[2px] text-[11px] font-semibold bg-[var(--bf-soft)] text-[var(--bf-ink2)]"
        >
          {key}: {String(val)}
        </span>
      ))}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Source page button                                                  */
/* ------------------------------------------------------------------ */

function SourceButton({ page, searchText, onClick }: { page: number; searchText?: string; onClick: (page: number, searchText?: string) => void }) {
  return (
    <button
      onClick={() => onClick(page, searchText)}
      className="text-[12px] font-bold text-[var(--bf-g)] bg-[var(--bf-n1)] rounded-[7px] px-2 py-[1px] hover:bg-[var(--bf-inv)] hover:text-white transition-colors cursor-pointer shrink-0"
    >
      p.{page}
    </button>
  );
}

/* ------------------------------------------------------------------ */
/*  Tab: Bóc tách AI                                                   */
/* ------------------------------------------------------------------ */
/*  Thân thẻ dùng chung cho mục đang hiển thị và mục đã xoá             */
/* ------------------------------------------------------------------ */

type TenderTab = "extraction" | "matching" | "activities";
type SourceClick = (page: number, searchText?: string) => void;

function RequirementBody({ req, onSourceClick, action }: { req: AIRequirement; onSourceClick: SourceClick; action?: React.ReactNode }) {
  return (
    <div className="flex-1 min-w-0">
      {/* Header: ID + type badge + source */}
      <div className="flex items-center gap-2 flex-wrap mb-1">
        <span className="text-[11px] font-mono font-bold text-[var(--bf-ink3)]">{req.id}</span>
        {typeBadge(req.type)}
        {req.source_page > 0 && (
          <SourceButton page={req.source_page} searchText={req.raw_text} onClick={onSourceClick} />
        )}
        {req.source_section && (
          <span className="text-[11px] font-medium text-[var(--bf-ink3)]">{req.source_section}</span>
        )}
        {action}
      </div>
      {/* Raw text */}
      <p className="text-[12.5px] text-[var(--bf-ink2)] leading-relaxed font-medium">{req.raw_text}</p>
      {/* Parsed params */}
      {req.parsed_params && Object.keys(req.parsed_params).length > 0 && (
        <ParsedParamsTags params={req.parsed_params} />
      )}
      {/* Max score */}
      {req.max_score != null && (
        <span className="inline-flex items-center rounded-full px-2 py-[2px] text-[11px] font-semibold bg-[var(--bf-vibg)] text-[var(--bf-vit)] mt-1.5">
          Điểm tối đa: {req.max_score}
        </span>
      )}
    </div>
  );
}

function MatchingDetails({ mr }: { mr: MatchingResult }) {
  return (
    <>
      {/* Reasoning */}
      <div className="bg-white/60 rounded-[10px] p-3">
        <p className="text-[11px] font-bold text-[var(--bf-ink3)] uppercase tracking-wide mb-1">Lý do đánh giá</p>
        <p className="text-[12px] text-[var(--bf-ink2)] leading-relaxed font-medium">{mr.reasoning}</p>
      </div>

      {/* Evidence used */}
      {mr.evidence_used && mr.evidence_used.length > 0 && (
        <div className="bg-white/60 rounded-[10px] p-3">
          <p className="text-[11px] font-bold text-[var(--bf-ink3)] uppercase tracking-wide mb-1">Bằng chứng sử dụng</p>
          <ul className="space-y-1">
            {mr.evidence_used.map((ev, i) => (
              <li key={i} className="text-[12px] text-[var(--bf-ink2)] font-medium flex items-start gap-1.5">
                <span className="text-[var(--bf-g)] mt-0.5 shrink-0">&bull;</span>
                <span>{ev}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Gap description */}
      {mr.gap && (
        <div className="bg-[var(--bf-redbg)] rounded-[10px] p-3">
          <p className="text-[11px] font-bold text-[var(--bf-redt)] uppercase tracking-wide mb-1">Thiếu sót / Khoảng trống</p>
          <p className="text-[12px] text-[var(--bf-redt)] leading-relaxed font-medium">{mr.gap}</p>
        </div>
      )}
    </>
  );
}

function ActivityBody({
  activity, expanded, onSourceClick, action,
}: {
  activity: Activity;
  expanded: boolean;
  onSourceClick: SourceClick;
  action?: React.ReactNode;
}) {
  const isDone = activity.status.toLowerCase() === "done";
  return (
    <>
      <div className="flex items-center gap-2 flex-wrap mb-0.5">
        {activity.requirement_id && (
          <span className="text-[11px] font-mono font-bold text-[var(--bf-ink3)]">{activity.requirement_id}</span>
        )}
        {priorityBadge(activity.priority)}
        {activity.source_page != null && activity.source_page > 0 && (
          <SourceButton page={activity.source_page} searchText={activity.requirement_text || undefined} onClick={onSourceClick} />
        )}
        {activity.ai_generated && (
          <span className="text-[10px] font-bold text-[var(--bf-vit)] bg-[var(--bf-vibg)] rounded-full px-1.5 py-[1px]">AI</span>
        )}
        {action}
      </div>
      {/* Title — 2 lines collapsed, full when expanded */}
      <p
        className={`text-[12.5px] font-medium leading-relaxed ${isDone ? "line-through text-[var(--bf-ink3)]" : "text-[var(--bf-ink)]"}`}
        style={!expanded ? { display: "-webkit-box", WebkitLineClamp: 2, WebkitBoxOrient: "vertical", overflow: "hidden" } : undefined}
      >
        {activity.title}
      </p>
      {/* Description + evidence — always visible */}
      {activity.description && (
        <p className="text-[12px] text-[var(--bf-ink2)] leading-relaxed font-medium mt-1.5">{activity.description}</p>
      )}
      {activity.evidence_needed && (
        <p className="text-[11.5px] text-[var(--bf-ink3)] font-medium mt-1">
          <span className="font-bold">Hồ sơ:</span> {activity.evidence_needed}
        </p>
      )}
    </>
  );
}

type TenderDeletion = Deletion<AIRequirement, MatchingResult, Activity>;

/** Nội dung mục đã xoá, đúng như tab đang mở hiển thị. */
function DeletedContent({ tab, deletion, onSourceClick }: { tab: TenderTab; deletion: TenderDeletion; onSourceClick: SourceClick }) {
  if (tab === "extraction") {
    return deletion.requirement && <RequirementBody req={deletion.requirement} onSourceClick={onSourceClick} />;
  }
  if (tab === "matching") {
    const mr = deletion.matching;
    return mr && (
      <div className="space-y-3">
        <div>
          <div className="flex items-center gap-2 flex-wrap mb-1">
            <span className="text-[11px] font-mono font-bold text-[var(--bf-ink3)]">{mr.requirement_id}</span>
            {conclusionTag(mr.conclusion)}
            {mr.concluded_by === "user" && (
              <span className="text-[9px] font-bold rounded-full px-1.5 py-0.5 bg-amber-100 text-amber-700">do User</span>
            )}
            {typeBadge(mr.type)}
            {mr.source_page > 0 && <SourceButton page={mr.source_page} searchText={mr.raw_text} onClick={onSourceClick} />}
          </div>
          <p className="text-[12.5px] text-[var(--bf-ink2)] font-medium">{mr.raw_text}</p>
        </div>
        <MatchingDetails mr={mr} />
      </div>
    );
  }
  return (
    <div className="space-y-3">
      {deletion.activities.map((activity) => (
        <div key={activity.id}>
          <ActivityBody activity={activity} expanded onSourceClick={onSourceClick} />
          {activity.ai_reasoning && (
            <div className="bg-[var(--bf-vibg)] rounded-[10px] p-3 mt-2">
              <p className="text-[11px] font-bold text-[var(--bf-vit)] uppercase tracking-wide mb-1">AI Reasoning</p>
              <p className="text-[12px] text-[var(--bf-ink2)] leading-relaxed font-medium">{activity.ai_reasoning}</p>
            </div>
          )}
          {activity.status.toLowerCase() === "done" && (
            <p className="text-[12px] font-semibold text-[var(--bf-gd)] mt-2">
              Đã hoàn thành{activity.completion_note ? `: ${activity.completion_note}` : ""}
              {activity.attachment_name ? ` (${activity.attachment_name})` : ""}
            </p>
          )}
        </div>
      ))}
    </div>
  );
}

const hasContentFor = (tab: TenderTab, d: TenderDeletion): boolean => {
  if (tab === "extraction") return d.requirement !== null;
  if (tab === "matching") return d.matching !== null;
  return d.activities.length > 0;
};

/* ------------------------------------------------------------------ */

function ExtractionTab({
  analysis,
  onSourceClick,
  onDelete,
}: {
  analysis: AIAnalysis | null;
  onSourceClick: (page: number, searchText?: string) => void;
  onDelete?: (target: DeletionTarget) => void;
}) {
  const [collapsedGroups, setCollapsedGroups] = useState<Record<string, boolean>>({});
  const requirements = analysis?.requirements || [];

  /* Group requirements by group field */
  const grouped: Record<string, AIRequirement[]> = {};
  requirements.forEach((r) => {
    const g = r.group || "Khác";
    if (!grouped[g]) grouped[g] = [];
    grouped[g].push(r);
  });

  /* Sort groups by config order */
  const sortedGroups = Object.entries(grouped).sort(([a], [b]) => {
    return (getGroupConfig(a).order) - (getGroupConfig(b).order);
  });

  /* Empty state */
  if (sortedGroups.length === 0) {
    const isCompleted = analysis?.status === "completed" || analysis?.status === "analyzed";
    return (
      <div className="space-y-[14px]">
        {isCompleted ? (
          <div className="bg-[var(--bf-card)] rounded-[22px] p-5">
            <div className="rounded-[14px] bg-[var(--bf-ambg)] p-4 flex items-start gap-3">
              <AlertTriangle className="size-5 text-[var(--bf-amt)] shrink-0 mt-0.5" />
              <div>
                <p className="text-[14px] font-bold text-[var(--bf-amt)]">Không trích xuất được tiêu chí</p>
                <p className="text-[13px] text-[var(--bf-amt)] font-medium mt-1 opacity-80">
                  AI đã phân tích xong nhưng không tìm thấy tiêu chí đánh giá trong HSMT.
                  Có thể do file PDF là bản scan hoặc nội dung không phải HSMT chuẩn.
                  Hãy thử tải lên lại file PDF rõ hơn rồi chạy lại phân tích.
                </p>
              </div>
            </div>
          </div>
        ) : (
          Object.entries(GROUP_CONFIG).slice(0, 4).map(([key, cfg]) => (
            <div key={key} className="bg-[var(--bf-card)] rounded-[22px] p-5">
              <header className="flex items-center gap-2 mb-[14px]">
                <span className="text-[var(--bf-g)]">{cfg.icon}</span>
                <h2 className="text-[13px] font-bold tracking-wide">{cfg.title}</h2>
              </header>
              <div className="rounded-[14px] bg-[var(--bf-soft)] p-4 text-center">
                <p className="text-[13px] text-[var(--bf-ink3)] italic font-medium">
                  Chờ AI bóc tách...
                </p>
              </div>
            </div>
          ))
        )}
      </div>
    );
  }

  return (
    <div className="space-y-[14px]">
      {sortedGroups.map(([group, reqs]) => {
        const cfg = getGroupConfig(group);
        const isCollapsed = collapsedGroups[group] ?? true;
        return (
          <div key={group} className="bg-[var(--bf-card)] rounded-[22px] p-5">
            <header
              className="flex items-center gap-2 cursor-pointer select-none"
              onClick={() => setCollapsedGroups((prev) => ({ ...prev, [group]: !isCollapsed }))}
            >
              <span className="text-[var(--bf-g)]">{cfg.icon}</span>
              <h2 className="text-[13px] font-bold tracking-wide flex-1">{cfg.title}</h2>
              <span className="text-[11px] font-bold text-[var(--bf-ink3)] bg-[var(--bf-soft)] rounded-full px-2 py-[2px]">
                {reqs.length}
              </span>
              {isCollapsed ? <ChevronDown className="size-4 text-[var(--bf-ink3)]" /> : <ChevronUp className="size-4 text-[var(--bf-ink3)]" />}
            </header>
            {!isCollapsed && <div className="space-y-2 mt-[14px]">
              {reqs.map((req) => (
                <div key={req.id} className="rounded-[14px] bg-[var(--bf-soft)] p-3">
                  <RequirementBody
                    req={req}
                    onSourceClick={onSourceClick}
                    action={onDelete && (
                      <DeleteButton className="ml-auto" onClick={() => onDelete({ kind: "requirement", requirementId: req.id })} />
                    )}
                  />
                </div>
              ))}
            </div>}
          </div>
        );
      })}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Tab: Đối chiếu                                                     */
/* ------------------------------------------------------------------ */

function MatchingTab({
  analysis,
  onSourceClick,
  tenderId,
  onDelete,
  confirmReanalyze,
}: {
  analysis: AIAnalysis | null;
  onSourceClick: (page: number, searchText?: string) => void;
  tenderId: string;
  onDelete?: (target: DeletionTarget) => void;
  confirmReanalyze: (run: () => void) => void;
}) {
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [collapsedGroups, setCollapsedGroups] = useState<Record<string, boolean>>({});
  const [conclusionFilter, setConclusionFilter] = useState<string | null>(null);
  const queryClient = useQueryClient();
  const matchingResults = analysis?.matching?.matching_results || [];
  const filteredResults = conclusionFilter
    ? matchingResults.filter((m: MatchingResult) => {
        if (conclusionFilter === "Đạt") return isPass(m.conclusion);
        if (conclusionFilter === "Không đạt") return m.conclusion === "Không đạt";
        if (conclusionFilter === "Chưa đủ căn cứ") return !isPass(m.conclusion) && m.conclusion !== "Không đạt";
        if (conclusionFilter === "gap") return !!m.gap;
        return true;
      })
    : matchingResults;
  const summary = analysis?.matching?.summary;
  const winProb = analysis?.win_probability;

  const [reevaluatingReqId, setReevaluatingReqId] = useState<string | null>(null);

  const [isReevaluating, setIsReevaluating] = useState(false);
  const [isForceRefreshing, setIsForceRefreshing] = useState(false);

  const reevaluateMutation = useMutation({
    mutationFn: async () => (await apiClient.post(`/tenders/${tenderId}/reevaluate`)).data,
    onSuccess: () => {
      setIsReevaluating(true);
      // Poll until results updated
      const poll = setInterval(() => {
        queryClient.invalidateQueries({ queryKey: ["tender-analysis", tenderId] });
      }, 5000);
      setTimeout(() => { clearInterval(poll); setIsReevaluating(false); }, 60000);
      // Also check earlier
      setTimeout(() => {
        queryClient.invalidateQueries({ queryKey: ["tender-analysis", tenderId] }).then(() => {
          setIsReevaluating(false);
        });
      }, 15000);
    },
  });

  const forceRefreshMutation = useMutation({
    mutationFn: async () => (await apiClient.post(`/tenders/${tenderId}/analyze?force_refresh=true`)).data,
    onSuccess: () => {
      setIsForceRefreshing(true);
      const poll = setInterval(() => {
        queryClient.invalidateQueries({ queryKey: ["tender-analysis", tenderId] });
      }, 5000);
      setTimeout(() => { clearInterval(poll); setIsForceRefreshing(false); }, 120000);
    },
  });

  const overrideConclusionMutation = useMutation({
    mutationFn: async ({ reqId, conclusion, note }: { reqId: string; conclusion: string; note?: string }) =>
      (await apiClient.patch(`/tenders/${tenderId}/requirements/${reqId}/conclusion`, { conclusion, note })).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tender-analysis", tenderId] });
    },
  });

  const cycleConclusion = (current: string) => {
    if (isPass(current)) return "Không đạt";
    if (current === "Không đạt") return "Chưa đủ căn cứ";
    return "Đạt";
  };

  const reevaluateReqMutation = useMutation({
    mutationFn: async (requirementId: string) => {
      setReevaluatingReqId(requirementId);
      return (await apiClient.post(`/tenders/${tenderId}/reevaluate/${requirementId}`)).data;
    },
    onSuccess: () => {
      setTimeout(() => {
        queryClient.invalidateQueries({ queryKey: ["tender-analysis", tenderId] });
        setReevaluatingReqId(null);
      }, 6000);
      setTimeout(() => queryClient.invalidateQueries({ queryKey: ["tender-analysis", tenderId] }), 12000);
    },
    onError: () => setReevaluatingReqId(null),
  });

  /* Empty state */
  if (!analysis || matchingResults.length === 0) {
    return (
      <div className="space-y-[14px]">
        <div className="bg-[var(--bf-card)] rounded-[22px] p-5">
          <header className="flex items-center gap-2 mb-[14px]">
            <span className="text-[var(--bf-g)]"><Target className="size-4" /></span>
            <h2 className="text-[13px] font-bold tracking-wide">ĐỐI CHIẾU HỒ SƠ NĂNG LỰC</h2>
          </header>
          <div className="rounded-[14px] bg-[var(--bf-soft)] p-4 text-center">
            <p className="text-[13px] text-[var(--bf-ink3)] italic font-medium">
              Chờ AI đối chiếu...
            </p>
          </div>
          <div className="h-px bg-[var(--bf-line)] my-4" />
          <div className="rounded-[18px] bg-[var(--bf-g2)] p-5 text-center">
            <div className="bf-orb mx-auto mb-3" />
            <p className="text-[13px] font-bold text-[var(--bf-gd)]">Điều kiện dự thầu</p>
            <p className="text-[30px] font-semibold text-[var(--bf-g)] mt-1 tracking-[-0.04em]">&mdash; %</p>
            <p className="text-[12.5px] text-[var(--bf-ink3)] mt-1 font-medium">
              Nhấn &quot;Chạy AI phân tích&quot; để đánh giá
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-[14px]">
      {/* Summary bar */}
      {summary && (
        <div className="bg-[var(--bf-card)] rounded-[22px] p-4">
          <div className="flex items-center justify-between gap-2">
            {[
              { key: null, value: summary.total || 0, label: "Tổng", color: "" },
              { key: "Đạt", value: summary.passed || 0, label: "Đạt", color: "var(--bf-gd)" },
              { key: "Không đạt", value: summary.failed || 0, label: "Không đạt", color: "var(--bf-redt)" },
              { key: "Chưa đủ căn cứ", value: summary.insufficient || 0, label: "Chưa đủ căn cứ", color: "var(--bf-amt)" },
              { key: "gap", value: summary.gaps || 0, label: "Có gap", color: "var(--bf-vit)" },
            ].map(({ key, value, label, color }) => (
              <button
                key={label}
                onClick={() => setConclusionFilter(conclusionFilter === key ? null : key)}
                className={`text-center flex-auto whitespace-nowrap cursor-pointer rounded-xl py-1 transition-all ${conclusionFilter === key ? "bg-[var(--bf-soft)] ring-2 ring-[var(--bf-g)]" : "hover:bg-[var(--bf-bg3)]"}`}
              >
                <p className="text-[20px] font-bold" style={{ color: color || undefined }}>{value}</p>
                <p className="text-[11px] font-semibold" style={{ color: color || "var(--bf-ink3)" }}>{label}</p>
              </button>
            ))}
          </div>
          {conclusionFilter && (
            <div className="flex justify-center mt-2">
              <button onClick={() => setConclusionFilter(null)} className="text-[11px] text-[var(--bf-g)] font-bold hover:underline cursor-pointer">
                Bỏ lọc
              </button>
            </div>
          )}
          {/* Reevaluate + Force refresh buttons */}
          <div className="flex justify-end gap-2 mt-3 pt-3 border-t border-[var(--bf-line)]">
            <button
              onClick={() => confirmReanalyze(() => forceRefreshMutation.mutate())}
              disabled={isForceRefreshing || isReevaluating || forceRefreshMutation.isPending}
              title="Bóc tách lại PDF, không chạy lại đối chiếu"
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-[12.5px] font-bold bg-[var(--bf-bg3)] text-[var(--bf-t2)] hover:opacity-80 transition-all disabled:opacity-50 cursor-pointer"
            >
              {isForceRefreshing ? (
                <Loader2 className="size-3.5 animate-spin" />
              ) : (
                <RefreshCw className="size-3.5" />
              )}
              {isForceRefreshing ? "Đang bóc lại..." : "Bóc lại PDF"}
            </button>
            <button
              onClick={() => reevaluateMutation.mutate()}
              disabled={isReevaluating || isForceRefreshing || reevaluateMutation.isPending}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-[12.5px] font-bold bg-[var(--bf-vibg)] text-[var(--bf-vit)] hover:opacity-80 transition-all disabled:opacity-50 cursor-pointer"
            >
              {isReevaluating ? (
                <Loader2 className="size-3.5 animate-spin" />
              ) : (
                <RefreshCw className="size-3.5" />
              )}
              {isReevaluating ? "Đang đối chiếu lại..." : "Chỉ đối chiếu lại"}
            </button>
          </div>
        </div>
      )}

      {/* Re-evaluation banner */}
      {(() => {
        const reevaluated = matchingResults.filter((m) => m.reevaluated_at);
        const upgraded = reevaluated.filter(
          (m) => m.previous_conclusion && isPass(m.conclusion) && !isPass(m.previous_conclusion),
        );
        if (reevaluated.length === 0) return null;
        return (
          <div className="bg-[var(--bf-g2)] rounded-[18px] p-4 flex items-center gap-3">
            <RefreshCw className="size-5 text-[var(--bf-g)] shrink-0" />
            <div className="flex-1 min-w-0">
              <p className="text-[13px] font-bold text-[var(--bf-gd)]">
                {reevaluated.length} tiêu chí được đánh giá lại sau khi HSNL cập nhật
              </p>
              {upgraded.length > 0 && (
                <p className="text-[12.5px] text-[var(--bf-g)] font-semibold mt-0.5">
                  {upgraded.length} tiêu chí nâng hạng thành &quot;Đạt&quot;
                </p>
              )}
            </div>
            {analysis?.matching?.last_reevaluated_at && (
              <span className="text-[11px] text-[var(--bf-ink3)] font-medium whitespace-nowrap">
                {new Date(analysis.matching.last_reevaluated_at).toLocaleString("vi-VN", {
                  day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit",
                })}
              </span>
            )}
          </div>
        );
      })()}

      {/* Matching results — grouped by category */}
      {(() => {
        const groups: Record<string, MatchingResult[]> = {};
        for (const mr of filteredResults) {
          const g = mr.category || "Khác";
          if (!groups[g]) groups[g] = [];
          groups[g].push(mr);
        }
        const sortedGroups = Object.entries(groups).sort(
          ([a], [b]) => (getGroupConfig(a).order - getGroupConfig(b).order)
        );

        return sortedGroups.map(([group, items]) => {
          const cfg = getGroupConfig(group);
          const isGroupCollapsed = collapsedGroups[group] ?? true;
          return (
            <div key={group} className="bg-[var(--bf-card)] rounded-[22px] p-5">
              <header
                className="flex items-center gap-2 cursor-pointer select-none"
                onClick={() => setCollapsedGroups((prev) => ({ ...prev, [group]: !isGroupCollapsed }))}
              >
                <span className="text-[var(--bf-g)]">{cfg.icon}</span>
                <h2 className="text-[13px] font-bold tracking-wide flex-1">{cfg.title}</h2>
                <span className="text-[12px] font-bold text-[var(--bf-ink3)] bg-[var(--bf-n1)] rounded-full px-2 py-0.5">{items.length}</span>
                {isGroupCollapsed ? <ChevronDown className="size-4 text-[var(--bf-ink3)]" /> : <ChevronUp className="size-4 text-[var(--bf-ink3)]" />}
              </header>
              {!isGroupCollapsed && <div className="space-y-2 mt-[14px]">
          {items.map((mr) => {
            const isExpanded = expandedId === mr.requirement_id;
            return (
              <div key={mr.requirement_id} className="rounded-[14px] bg-[var(--bf-soft)] overflow-hidden">
                <div className="flex items-start">
                <button
                  onClick={() => setExpandedId(isExpanded ? null : mr.requirement_id)}
                  className="flex-1 min-w-0 flex items-center gap-3 p-3 text-left hover:bg-white/40 transition-colors"
                >
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-[11px] font-mono font-bold text-[var(--bf-ink3)]">{mr.requirement_id}</span>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          const next = cycleConclusion(mr.conclusion);
                          overrideConclusionMutation.mutate({ reqId: mr.requirement_id, conclusion: next });
                        }}
                        disabled={overrideConclusionMutation.isPending}
                        className="cursor-pointer hover:opacity-70 transition-opacity"
                        title={`Click để đổi sang: ${cycleConclusion(mr.conclusion)}${mr.ai_conclusion && mr.ai_conclusion !== mr.conclusion ? ` (AI gốc: ${mr.ai_conclusion})` : ""}`}
                      >
                        {conclusionTag(mr.conclusion)}
                      </button>
                      {mr.concluded_by === "user" && (
                        <span className="text-[9px] font-bold rounded-full px-1.5 py-0.5 bg-amber-100 text-amber-700">do User</span>
                      )}
                      {mr.reevaluated_at && mr.previous_conclusion && mr.previous_conclusion !== mr.conclusion && (
                        <span className="text-[10px] font-bold rounded-full px-1.5 py-0.5 bg-blue-100 text-blue-700 flex items-center gap-0.5" title={`Trước: ${mr.previous_conclusion}`}>
                          <RefreshCw className="size-2.5" />
                          {mr.previous_conclusion}→{isPass(mr.conclusion) ? "Đạt" : mr.conclusion}
                        </span>
                      )}
                      {typeBadge(mr.type)}
                      {mr.source_page > 0 && (
                        <SourceButton page={mr.source_page} searchText={mr.raw_text} onClick={onSourceClick} />
                      )}
                    </div>
                    <p className="text-[12.5px] text-[var(--bf-ink2)] mt-1 line-clamp-2 font-medium">{mr.raw_text}</p>
                  </div>
                  {isExpanded ? <ChevronUp className="size-4 text-[var(--bf-ink3)] shrink-0" /> : <ChevronDown className="size-4 text-[var(--bf-ink3)] shrink-0" />}
                </button>
                {onDelete && (
                  <DeleteButton className="mt-2.5 mr-2" onClick={() => onDelete({ kind: "requirement", requirementId: mr.requirement_id })} />
                )}
                </div>

                {isExpanded && (
                  <div className="px-3 pb-3 space-y-3">
                    <MatchingDetails mr={mr} />

                    {/* Per-requirement re-evaluate button — only for non-pass */}
                    {!isPass(mr.conclusion) && (
                      <button
                        onClick={(e) => { e.stopPropagation(); reevaluateReqMutation.mutate(mr.requirement_id); }}
                        disabled={reevaluatingReqId === mr.requirement_id}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-[12px] font-bold bg-[var(--bf-vibg)] text-[var(--bf-vit)] hover:opacity-80 transition-all disabled:opacity-50 cursor-pointer"
                      >
                        {reevaluatingReqId === mr.requirement_id ? (
                          <Loader2 className="size-3 animate-spin" />
                        ) : (
                          <RefreshCw className="size-3" />
                        )}
                        {reevaluatingReqId === mr.requirement_id ? "Đang đánh giá lại..." : "Đánh giá lại tiêu chí này"}
                      </button>
                    )}
                  </div>
                )}
              </div>
            );
          })}
              </div>}
            </div>
          );
        });
      })()}

      {/* Win Probability */}
      {winProb && (
        <div className="bg-[var(--bf-card)] rounded-[22px] p-5">
          <header className="flex items-center gap-2 mb-[14px]">
            <span className="text-[var(--bf-g)]"><Scale className="size-4" /></span>
            <h2 className="text-[13px] font-bold tracking-wide">ĐIỀU KIỆN DỰ THẦU</h2>
          </header>

          <div className="flex items-center justify-center mb-4">
            <WinRing probability={winProb.win_probability} />
          </div>
          {eligibilityLabel(winProb) && (
            <p className="text-center text-[13px] font-bold mb-3">{eligibilityLabel(winProb)}</p>
          )}

          {/* Reasoning */}
          <div className="bg-[var(--bf-soft)] rounded-[14px] p-3 mb-3">
            <p className="text-[12px] text-[var(--bf-ink2)] leading-relaxed font-medium">{winProb.reasoning}</p>
            {analysis?.description_stale && (
              <p className="text-[11px] italic text-[var(--bf-ink3)] mt-2">Mô tả chưa cập nhật</p>
            )}
          </div>

          {/* Strengths */}
          {winProb.strengths && winProb.strengths.length > 0 && (
            <div className="mb-3">
              <div className="flex items-center gap-1.5 mb-2">
                <TrendingUp className="size-3.5 text-[var(--bf-g)]" />
                <p className="text-[12px] font-bold text-[var(--bf-g)]">Điểm mạnh</p>
              </div>
              <div className="space-y-1">
                {winProb.strengths.map((s, i) => (
                  <div key={i} className="flex items-start gap-2 bg-[var(--bf-g2)] rounded-[10px] px-3 py-2">
                    <CheckCircle2 className="size-3 text-[var(--bf-g)] mt-0.5 shrink-0" />
                    <span className="text-[12px] font-medium">{s}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Weaknesses */}
          {winProb.weaknesses && winProb.weaknesses.length > 0 && (
            <div>
              <div className="flex items-center gap-1.5 mb-2">
                <TrendingDown className="size-3.5 text-[var(--bf-redt)]" />
                <p className="text-[12px] font-bold text-[var(--bf-redt)]">Điểm yếu / Rủi ro</p>
              </div>
              <div className="space-y-1">
                {winProb.weaknesses.map((w, i) => (
                  <div key={i} className="flex items-start gap-2 bg-[var(--bf-redbg)] rounded-[10px] px-3 py-2">
                    <AlertTriangle className="size-3 text-[var(--bf-redt)] mt-0.5 shrink-0" />
                    <span className="text-[12px] font-medium">{w}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Cost footer                                                        */
/* ------------------------------------------------------------------ */

function CostFooter({ cost, timings }: { cost: CostInfo; timings?: Record<string, number> }) {
  const [expanded, setExpanded] = useState(false);
  return (
    <div className="bg-[var(--bf-soft)] rounded-[16px] p-3 text-[11px] font-medium text-[var(--bf-ink3)]">
      <button onClick={() => setExpanded(!expanded)} className="flex items-center gap-4 w-full text-left hover:text-[var(--bf-ink)] transition-colors">
        <span className="inline-flex items-center gap-1"><Zap className="size-3" />{cost.total_calls || 0} calls</span>
        <span className="inline-flex items-center gap-1"><Hash className="size-3" />{(cost.total_tokens || 0).toLocaleString()} tokens</span>
        <span className="inline-flex items-center gap-1"><DollarSign className="size-3" />${(cost.total_cost_usd || 0).toFixed(4)}</span>
        <span className="inline-flex items-center gap-1"><Clock className="size-3" />{(cost.total_duration_s || cost.elapsed_s || 0).toFixed(1)}s</span>
        <ChevronDown className={`size-3 ml-auto transition-transform ${expanded ? "rotate-180" : ""}`} />
      </button>
      {expanded && (
        <div className="mt-2 pt-2 border-t border-[var(--bf-line)] space-y-2">
          {/* By model breakdown */}
          {cost.by_model && Object.keys(cost.by_model).length > 0 && (
            <div>
              <span className="text-[10px] font-bold uppercase tracking-wider text-[var(--bf-ink3)]">Chi phí theo model</span>
              <div className="mt-1 space-y-1">
                {Object.entries(cost.by_model).map(([model, stats]: [string, any]) => (
                  <div key={model} className="flex items-center gap-2">
                    <span className="text-[11px] font-semibold text-[var(--bf-ink)] min-w-[140px]">{model}</span>
                    <span>{stats?.calls || 0} calls</span>
                    <span>${(stats?.cost_usd || 0).toFixed(4)}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
          {/* Node timings */}
          {timings && Object.keys(timings).length > 0 && (
            <div>
              <span className="text-[10px] font-bold uppercase tracking-wider text-[var(--bf-ink3)]">Thời gian theo node</span>
              <div className="mt-1 space-y-1">
                {Object.entries(timings).map(([node, sec]) => (
                  <div key={node} className="flex items-center gap-2">
                    <span className="text-[11px] font-semibold text-[var(--bf-ink)] min-w-[140px]">{node}</span>
                    <span>{typeof sec === "number" ? `${sec.toFixed(1)}s` : sec}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Priority badge                                                     */
/* ------------------------------------------------------------------ */

function priorityBadge(priority: string) {
  const p = priority.toLowerCase();
  if (p === "critical") {
    return (
      <span className="inline-flex items-center rounded-full px-[9px] py-[2px] text-[11px] font-bold bg-[#fecaca] text-[#b91c1c]">
        critical
      </span>
    );
  }
  if (p === "high") {
    return (
      <span className="inline-flex items-center rounded-full px-[9px] py-[2px] text-[11px] font-bold bg-[#fed7aa] text-[#c2410c]">
        high
      </span>
    );
  }
  if (p === "medium") {
    return (
      <span className="inline-flex items-center rounded-full px-[9px] py-[2px] text-[11px] font-bold bg-[#fef08a] text-[#a16207]">
        medium
      </span>
    );
  }
  return (
    <span className="inline-flex items-center rounded-full px-[9px] py-[2px] text-[11px] font-bold bg-[var(--bf-n1)] text-[var(--bf-n1t)]">
      {priority}
    </span>
  );
}

/* ------------------------------------------------------------------ */
/*  Tab: Việc cần làm                                                  */
/* ------------------------------------------------------------------ */

function ActivitiesTab({
  tenderId,
  onSourceClick,
  onDelete,
}: {
  tenderId: string;
  onDelete?: (target: DeletionTarget) => void;
  onSourceClick: (page: number, searchText?: string) => void;
}) {
  const queryClient = useQueryClient();
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [collapsedGroups, setCollapsedGroups] = useState<Record<string, boolean>>({});
  const [showAddForm, setShowAddForm] = useState(false);
  const [newTitle, setNewTitle] = useState("");
  const [newPriority, setNewPriority] = useState<ActivityPriority>("medium");
  const [newGroup, setNewGroup] = useState<RequirementGroup | "">("");

  /* Completion mode state */
  const [activeMode, setActiveMode] = useState<Record<string, "upload" | "note" | "simple" | null>>({});
  const [uploadFile, setUploadFile] = useState<Record<string, File | null>>({});
  const [uploadLoading, setUploadLoading] = useState<Record<string, boolean>>({});
  const [uploadResult, setUploadResult] = useState<Record<string, SuggestResponse | null>>({});
  const [uploadError, setUploadError] = useState<Record<string, string | null>>({});
  const [editDesc, setEditDesc] = useState<Record<string, string>>({});
  const [noteText, setNoteText] = useState<Record<string, string>>({});
  const [noteFile, setNoteFile] = useState<Record<string, File | null>>({});
  const [completeLoading, setCompleteLoading] = useState<Record<string, boolean>>({});
  const [completeError, setCompleteError] = useState<Record<string, string | null>>({});
  const [dragOver, setDragOver] = useState<Record<string, boolean>>({});
  const [justCompleted, setJustCompleted] = useState<{ requirementId: string; title: string } | null>(null);

  const fileInputRefs = useRef<Record<string, HTMLInputElement | null>>({});
  const noteFileInputRefs = useRef<Record<string, HTMLInputElement | null>>({});

  /* Fetch activities */
  const { data: activities = [], isLoading: loadingActivities } = useQuery<Activity[]>({
    queryKey: ["tender-activities", tenderId],
    queryFn: async () => (await apiClient.get(`/tenders/${tenderId}/activities`)).data,
  });

  /* Fetch progress */
  const { data: progress } = useQuery<ActivityProgress>({
    queryKey: ["tender-activities-progress", tenderId],
    queryFn: async () => (await apiClient.get(`/tenders/${tenderId}/activities/progress`)).data,
  });

  /* Toggle status (used for undo) */
  const toggleMutation = useMutation({
    mutationFn: async ({ activityId, currentStatus }: { activityId: string; currentStatus: string }) => {
      const newStatus = currentStatus.toLowerCase() === "done" ? "todo" : "done";
      return (await apiClient.patch(`/tenders/${tenderId}/activities/${activityId}`, { status: newStatus })).data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tender-activities", tenderId] });
      queryClient.invalidateQueries({ queryKey: ["tender-activities-progress", tenderId] });
    },
  });

  /* Generate from AI */
  const generateMutation = useMutation({
    mutationFn: async () => (await apiClient.post(`/tenders/${tenderId}/activities/generate`)).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tender-activities", tenderId] });
      queryClient.invalidateQueries({ queryKey: ["tender-activities-progress", tenderId] });
    },
  });

  /* Create manual activity */
  const createMutation = useMutation({
    mutationFn: async (payload: CreateActivityPayload) =>
      (await apiClient.post(`/tenders/${tenderId}/activities`, payload)).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tender-activities", tenderId] });
      queryClient.invalidateQueries({ queryKey: ["tender-activities-progress", tenderId] });
      closeAddForm();
    },
  });

  const closeAddForm = () => {
    setShowAddForm(false);
    setNewTitle("");
    setNewPriority("medium");
    setNewGroup("");
    createMutation.reset();
  };

  /* Invalidate helper */
  const invalidateActivities = useCallback(() => {
    queryClient.invalidateQueries({ queryKey: ["tender-activities", tenderId] });
    queryClient.invalidateQueries({ queryKey: ["tender-activities-progress", tenderId] });
  }, [queryClient, tenderId]);

  /* Upload file for suggestion */
  const handleUpload = useCallback(async (activityId: string, file: File) => {
    setUploadFile((prev) => ({ ...prev, [activityId]: file }));
    setUploadLoading((prev) => ({ ...prev, [activityId]: true }));
    setUploadError((prev) => ({ ...prev, [activityId]: null }));
    setUploadResult((prev) => ({ ...prev, [activityId]: null }));
    try {
      const formData = new FormData();
      formData.append("file", file);
      const res = await apiClient.post(
        `/tenders/${tenderId}/activities/${activityId}/upload`,
        formData,
        { headers: { "Content-Type": "multipart/form-data" } },
      );
      const suggest: SuggestResponse = res.data;
      setUploadResult((prev) => ({ ...prev, [activityId]: suggest }));
      setEditDesc((prev) => ({ ...prev, [activityId]: suggest.description }));
    } catch (err: unknown) {
      const axiosErr = err as { response?: { data?: { detail?: string } }; message?: string };
      setUploadError((prev) => ({
        ...prev,
        [activityId]: axiosErr.response?.data?.detail || axiosErr.message || "Lỗi khi tải file",
      }));
    } finally {
      setUploadLoading((prev) => ({ ...prev, [activityId]: false }));
    }
  }, [tenderId]);

  /* Complete activity */
  const handleComplete = useCallback(async (
    activityId: string,
    completionType: string,
    completionNote?: string,
    skipEmbedding?: boolean,
  ) => {
    setCompleteLoading((prev) => ({ ...prev, [activityId]: true }));
    setCompleteError((prev) => ({ ...prev, [activityId]: null }));
    try {
      const payload: Record<string, unknown> = { completion_type: completionType };
      if (completionNote) payload.completion_note = completionNote;
      if (skipEmbedding) payload.skip_embedding = true;
      await apiClient.post(`/tenders/${tenderId}/activities/${activityId}/complete`, payload);
      invalidateActivities();
      // Find the activity to get its requirement_id for the reevaluate banner
      const completedActivity = activities.find(a => a.id === activityId);
      if (completedActivity?.requirement_id && !skipEmbedding) {
        setJustCompleted({
          requirementId: completedActivity.requirement_id,
          title: completedActivity.title,
        });
      }
      setActiveMode((prev) => ({ ...prev, [activityId]: null }));
      setUploadFile((prev) => ({ ...prev, [activityId]: null }));
      setUploadResult((prev) => ({ ...prev, [activityId]: null }));
      setNoteText((prev) => ({ ...prev, [activityId]: "" }));
      setNoteFile((prev) => ({ ...prev, [activityId]: null }));
    } catch (err: unknown) {
      const axiosErr = err as { response?: { data?: { detail?: string } }; message?: string };
      setCompleteError((prev) => ({
        ...prev,
        [activityId]: axiosErr.response?.data?.detail || axiosErr.message || "Lỗi khi hoàn thành",
      }));
    } finally {
      setCompleteLoading((prev) => ({ ...prev, [activityId]: false }));
    }
  }, [tenderId, invalidateActivities]);

  /* File drop helpers */
  const handleDrop = useCallback((activityId: string, e: React.DragEvent) => {
    e.preventDefault();
    setDragOver((prev) => ({ ...prev, [activityId]: false }));
    const file = e.dataTransfer.files?.[0];
    if (file) handleUpload(activityId, file);
  }, [handleUpload]);

  /* Completion type label */
  const completionTypeLabel = (type: string | null) => {
    if (!type) return "";
    if (type === "file_upload") return "Đính kèm tài liệu";
    if (type === "note_only") return "Ghi nhận kết quả";
    if (type === "simple_check") return "Ghi nhận hoàn thành";
    return type;
  };

  /* Group activities */
  const grouped: Record<string, Activity[]> = {};
  activities.forEach((a) => {
    const g = a.requirement_group || "Khác";
    if (!grouped[g]) grouped[g] = [];
    grouped[g].push(a);
  });
  const sortedGroups = Object.entries(grouped).sort(
    ([a], [b]) => getGroupConfig(a).order - getGroupConfig(b).order,
  );

  if (loadingActivities) {
    return (
      <div className="flex items-center justify-center py-20">
        <Loader2 className="size-6 animate-spin text-[var(--bf-ink3)]" />
      </div>
    );
  }

  return (
    <div className="space-y-[14px]">
      {/* Progress bar */}
      {progress && (
        <div className="bg-[var(--bf-card)] rounded-[22px] p-4">
          <div className="flex items-center justify-between mb-2">
            <span className="text-[13px] font-bold">Tiến độ</span>
            <span className="text-[13px] font-bold text-[var(--bf-g)]">
              {Math.round(progress.weighted_progress)}%
            </span>
          </div>
          <div className="h-[8px] rounded-full bg-[var(--bf-soft)] overflow-hidden">
            <div
              className="h-full rounded-full bg-[var(--bf-g)] transition-all duration-500"
              style={{ width: `${Math.round(progress.weighted_progress)}%` }}
            />
          </div>
          <div className="flex items-center gap-4 mt-2 text-[11px] font-semibold text-[var(--bf-ink3)]">
            <span>{progress.done}/{progress.total} hoàn thành</span>
            <span>{progress.pending} còn lại</span>
          </div>
        </div>
      )}

      {/* Reevaluate suggestion banner — after completing an activity */}
      {justCompleted && (
        <div className="bg-[var(--bf-vibg)] rounded-[18px] p-4 flex items-center gap-3">
          <Sparkles className="size-5 text-[var(--bf-vit)] shrink-0" />
          <div className="flex-1 min-w-0">
            <p className="text-[13px] font-bold text-[var(--bf-vit)]">
              Bạn vừa bổ sung bằng chứng cho {justCompleted.requirementId}
            </p>
            <p className="text-[12px] text-[var(--bf-ink2)] font-medium mt-0.5">
              Chuyển sang tab &quot;Đối chiếu&quot; và bấm &quot;Đánh giá lại&quot; để cập nhật kết quả.
            </p>
          </div>
          <button
            onClick={() => setJustCompleted(null)}
            className="size-6 rounded-full grid place-items-center text-[var(--bf-ink3)] hover:bg-white/30 shrink-0 cursor-pointer"
          >
            <X className="size-3.5" />
          </button>
        </div>
      )}

      {/* Action buttons */}
      <div className="flex items-center gap-2">
        <button
          onClick={() => (showAddForm ? closeAddForm() : setShowAddForm(true))}
          className="inline-flex items-center gap-1.5 px-3 py-[6px] rounded-full font-semibold text-[12.5px] bg-[var(--bf-card)] text-[var(--bf-ink2)] hover:bg-[var(--bf-inv)] hover:text-white transition-all"
        >
          <Plus className="size-3.5" />
          Thêm việc
        </button>
        <button
          onClick={() => {
            if (activities.length > 0 && !confirm("Xóa tất cả việc AI đã tạo và tạo lại?")) return;
            generateMutation.mutate();
          }}
          disabled={generateMutation.isPending}
          className="inline-flex items-center gap-1.5 px-3 py-[6px] rounded-full font-semibold text-[12.5px] bg-[var(--bf-g)] text-white hover:bg-[var(--bf-inv)] transition-all disabled:opacity-60 cursor-pointer"
        >
          {generateMutation.isPending ? (
            <Loader2 className="size-3.5 animate-spin" />
          ) : (
            <Sparkles className="size-3.5" />
          )}
          {activities.length > 0 ? "Tạo lại từ AI" : "Tạo từ AI"}
        </button>
      </div>

      {/* Inline add form */}
      {showAddForm && (
        <div className="bg-[var(--bf-card)] rounded-[22px] p-4 space-y-3">
          <div className="flex items-center justify-between">
            <label htmlFor="new-activity-title" className="text-[12px] font-bold">
              Tiêu đề công việc <span className="text-[var(--bf-redt)]" aria-hidden="true">*</span>
            </label>
            <button
              type="button"
              onClick={closeAddForm}
              aria-label="Đóng"
              className="size-6 rounded-full grid place-items-center text-[var(--bf-ink3)] hover:bg-[var(--bf-soft)] cursor-pointer"
            >
              <X className="size-3.5" />
            </button>
          </div>
          <input
            id="new-activity-title"
            type="text"
            required
            placeholder="Tiêu đề công việc..."
            value={newTitle}
            onChange={(e) => setNewTitle(e.target.value)}
            className="w-full rounded-[10px] bg-[var(--bf-soft)] px-3 py-2 text-[13px] font-medium outline-none focus:ring-2 focus:ring-[var(--bf-g)]"
          />
          <div className="flex items-center gap-2">
            <select
              value={newPriority}
              onChange={(e) => setNewPriority(e.target.value as ActivityPriority)}
              className="rounded-[10px] bg-[var(--bf-soft)] px-3 py-2 text-[12px] font-semibold outline-none"
            >
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
            <select
              value={newGroup}
              onChange={(e) => setNewGroup(e.target.value as RequirementGroup | "")}
              aria-label="Nhóm công việc"
              className="flex-1 rounded-[10px] bg-[var(--bf-soft)] px-3 py-2 text-[12px] font-semibold outline-none focus:ring-2 focus:ring-[var(--bf-g)]"
            >
              <option value="">Khác</option>
              {REQUIREMENT_GROUPS.map((group) => (
                <option key={group} value={group}>{group}</option>
              ))}
            </select>
            <button
              onClick={() => {
                if (!newTitle.trim()) return;
                createMutation.mutate({
                  title: newTitle.trim(),
                  priority: newPriority,
                  requirement_group: newGroup || null,
                });
              }}
              disabled={createMutation.isPending || !newTitle.trim()}
              className="inline-flex items-center gap-1 px-3 py-2 rounded-[10px] font-bold text-[12px] bg-[var(--bf-g)] text-white hover:bg-[var(--bf-inv)] transition-all disabled:opacity-60"
            >
              {createMutation.isPending ? <Loader2 className="size-3 animate-spin" /> : <Plus className="size-3" />}
              Tạo
            </button>
          </div>
          {createMutation.isError && (
            <p role="alert" className="text-[12px] font-semibold text-[var(--bf-redt)]">
              Không thêm được công việc. Vui lòng thử lại.
            </p>
          )}
        </div>
      )}

      {/* Empty state */}
      {sortedGroups.length === 0 && !showAddForm && (
        <div className="bg-[var(--bf-card)] rounded-[22px] p-5 text-center">
          <div className="bf-orb mx-auto mb-3" />
          <p className="text-[13px] font-bold mb-1">Chưa có việc cần làm</p>
          <p className="text-[12.5px] text-[var(--bf-ink3)] font-medium">
            Nhấn &quot;Tạo từ AI&quot; để tự động sinh danh sách công việc
          </p>
        </div>
      )}

      {/* Grouped activities */}
      {sortedGroups.map(([group, items]) => {
        const cfg = getGroupConfig(group);
        const doneCount = items.filter((a) => a.status.toLowerCase() === "done").length;
        const isGroupCollapsed = collapsedGroups[group] ?? true;
        return (
          <div key={group} className="bg-[var(--bf-card)] rounded-[22px] p-5">
            <header
              className="flex items-center gap-2 cursor-pointer select-none"
              onClick={() => setCollapsedGroups((prev) => ({ ...prev, [group]: !isGroupCollapsed }))}
            >
              <span className="text-[var(--bf-g)]">{cfg.icon}</span>
              <h2 className="text-[13px] font-bold tracking-wide flex-1">{cfg.title}</h2>
              <span className="text-[11px] font-bold text-[var(--bf-ink3)] bg-[var(--bf-soft)] rounded-full px-2 py-[2px]">
                {doneCount}/{items.length}
              </span>
              {isGroupCollapsed ? <ChevronDown className="size-4 text-[var(--bf-ink3)]" /> : <ChevronUp className="size-4 text-[var(--bf-ink3)]" />}
            </header>
            {!isGroupCollapsed && <div className="space-y-2 mt-[14px]">
              {items.map((activity) => {
                const isDone = activity.status.toLowerCase() === "done";
                const isExpanded = expandedId === activity.id;
                const mode = activeMode[activity.id] || null;
                const aId = activity.id;
                return (
                  <div key={activity.id} className="rounded-[14px] bg-[var(--bf-soft)] overflow-hidden">
                    <div className="flex items-start gap-3 p-3">
                      {/* Status icon */}
                      <div className="mt-0.5 shrink-0">
                        {isDone ? (
                          <CheckSquare className="size-[18px] text-[var(--bf-g)]" />
                        ) : (
                          <Square className="size-[18px] text-[var(--bf-ink3)]" />
                        )}
                      </div>
                      {/* Content */}
                      <div className="flex-1 min-w-0">
                        <ActivityBody
                          activity={activity}
                          expanded={isExpanded}
                          onSourceClick={onSourceClick}
                          action={onDelete && (
                            <DeleteButton
                              className="ml-auto"
                              onClick={() => onDelete(
                                activity.requirement_id
                                  ? { kind: "requirement", requirementId: activity.requirement_id }
                                  : { kind: "activity", activityId: activity.id, title: activity.title },
                              )}
                            />
                          )}
                        />
                      </div>
                      {/* Expand toggle */}
                      <button
                        onClick={() => setExpandedId(isExpanded ? null : activity.id)}
                        className="shrink-0 mt-0.5"
                      >
                        {isExpanded ? (
                          <ChevronUp className="size-4 text-[var(--bf-ink3)]" />
                        ) : (
                          <ChevronDown className="size-4 text-[var(--bf-ink3)]" />
                        )}
                      </button>
                    </div>

                    {/* Expanded — AI reasoning + completion actions */}
                    {isExpanded && (
                      <div className="px-3 pb-3 pl-[42px] space-y-2">
                        {activity.ai_reasoning && (
                          <div className="bg-[var(--bf-vibg)] rounded-[10px] p-3">
                            <p className="text-[11px] font-bold text-[var(--bf-vit)] uppercase tracking-wide mb-1">AI Reasoning</p>
                            <p className="text-[12px] text-[var(--bf-ink2)] leading-relaxed font-medium">{activity.ai_reasoning}</p>
                          </div>
                        )}

                        {/* --- Already completed state --- */}
                        {isDone && (
                          <div className="bg-[var(--bf-g2)] rounded-[16px] p-3 space-y-2">
                            <div className="flex items-center gap-2">
                              <CheckCircle2 className="size-4 text-[var(--bf-g)]" />
                              <span className="text-[12.5px] font-bold text-[var(--bf-gd)]">
                                {"Đã hoàn thành"}
                              </span>
                              {activity.completion_type && (
                                <span className="text-[11px] font-semibold text-[var(--bf-g)] bg-white/50 rounded-full px-2 py-[1px]">
                                  {completionTypeLabel(activity.completion_type)}
                                </span>
                              )}
                            </div>
                            {activity.completion_note && (
                              <p className="text-[12px] text-[var(--bf-ink2)] font-medium leading-relaxed">
                                {activity.completion_note}
                              </p>
                            )}
                            {activity.attachment_name && (
                              <div className="flex items-center gap-2">
                                <FileText className="size-3.5 text-[var(--bf-g)]" />
                                <a
                                  href={`${process.env.NEXT_PUBLIC_API_URL}/tenders/${tenderId}/activities/${aId}/download`}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="text-[12px] font-semibold text-[var(--bf-g)] underline underline-offset-2 hover:opacity-70"
                                >
                                  {activity.attachment_name}
                                </a>
                              </div>
                            )}
                            <button
                              onClick={() => toggleMutation.mutate({ activityId: aId, currentStatus: activity.status })}
                              disabled={toggleMutation.isPending}
                              className="inline-flex items-center gap-1.5 px-3 py-[5px] rounded-full text-[12px] font-semibold bg-white/60 text-[var(--bf-ink2)] hover:bg-[var(--bf-inv)] hover:text-white transition-all disabled:opacity-60"
                            >
                              {toggleMutation.isPending ? (
                                <Loader2 className="size-3 animate-spin" />
                              ) : (
                                <Undo2 className="size-3" />
                              )}
                              Hoàn tác
                            </button>
                          </div>
                        )}

                        {/* --- Completion modes (only when not done) --- */}
                        {!isDone && (
                          <div className="bg-white/60 rounded-[16px] p-3 space-y-3">
                            <p className="text-[11px] font-bold text-[var(--bf-ink3)] uppercase tracking-wide">
                              Chọn cách hoàn thành
                            </p>

                            {/* Mode selector buttons */}
                            {!mode && (
                              <div className="flex flex-col gap-2">
                                <button
                                  onClick={() => setActiveMode((prev) => ({ ...prev, [aId]: "upload" }))}
                                  className="inline-flex items-center gap-2 px-3 py-[7px] rounded-[10px] text-[12.5px] font-semibold bg-[var(--bf-soft)] text-[var(--bf-ink)] hover:bg-[var(--bf-g2)] hover:text-[var(--bf-gd)] transition-all text-left"
                                >
                                  <Upload className="size-4 shrink-0" />
                                  {"Đính kèm tài liệu"}
                                </button>
                                <button
                                  onClick={() => setActiveMode((prev) => ({ ...prev, [aId]: "note" }))}
                                  className="inline-flex items-center gap-2 px-3 py-[7px] rounded-[10px] text-[12.5px] font-semibold bg-[var(--bf-soft)] text-[var(--bf-ink)] hover:bg-[var(--bf-g2)] hover:text-[var(--bf-gd)] transition-all text-left"
                                >
                                  <PenLine className="size-4 shrink-0" />
                                  {"Ghi nhận kết quả"}
                                </button>
                                <button
                                  onClick={() => handleComplete(aId, "simple_check")}
                                  disabled={completeLoading[aId]}
                                  className="inline-flex items-center gap-2 px-3 py-[7px] rounded-[10px] text-[12.5px] font-semibold bg-[var(--bf-soft)] text-[var(--bf-ink)] hover:bg-[var(--bf-g2)] hover:text-[var(--bf-gd)] transition-all text-left disabled:opacity-60"
                                >
                                  {completeLoading[aId] ? (
                                    <Loader2 className="size-4 shrink-0 animate-spin" />
                                  ) : (
                                    <Check className="size-4 shrink-0" />
                                  )}
                                  {"Ghi nhận hoàn thành"}
                                </button>
                              </div>
                            )}

                            {/* Error from complete */}
                            {completeError[aId] && (
                              <div className="rounded-[10px] p-3 bg-[var(--bf-redbg)] text-[var(--bf-redt)] text-[12px] font-semibold flex items-start gap-2">
                                <AlertTriangle className="size-3.5 shrink-0 mt-0.5" />
                                {completeError[aId]}
                              </div>
                            )}

                            {/* ---- Mode 1: Upload ---- */}
                            {mode === "upload" && (
                              <div className="space-y-3">
                                {/* File picker / drop zone */}
                                {!uploadResult[aId] && !uploadLoading[aId] && (
                                  <div
                                    onDragOver={(e) => { e.preventDefault(); setDragOver((prev) => ({ ...prev, [aId]: true })); }}
                                    onDragLeave={() => setDragOver((prev) => ({ ...prev, [aId]: false }))}
                                    onDrop={(e) => handleDrop(aId, e)}
                                    onClick={() => fileInputRefs.current[aId]?.click()}
                                    className={`border-2 border-dashed rounded-[12px] p-4 text-center cursor-pointer transition-colors ${
                                      dragOver[aId]
                                        ? "border-[var(--bf-g)] bg-[var(--bf-g2)]"
                                        : "border-[var(--bf-line)] hover:border-[var(--bf-g)] hover:bg-[var(--bf-g2)]"
                                    }`}
                                  >
                                    <Upload className="size-5 mx-auto mb-1.5 text-[var(--bf-ink3)]" />
                                    <p className="text-[12px] font-semibold text-[var(--bf-ink2)]">
                                      {"Kéo thả file hoặc bấm để chọn"}
                                    </p>
                                    <p className="text-[11px] text-[var(--bf-ink3)] mt-0.5">
                                      {"Chỉ hỗ trợ định dạng PDF"}
                                    </p>
                                    {uploadFile[aId] && (
                                      <p className="text-[11px] font-medium text-[var(--bf-g)] mt-1">{uploadFile[aId]!.name}</p>
                                    )}
                                    <input
                                      ref={(el) => { fileInputRefs.current[aId] = el; }}
                                      type="file"
                                      accept=".pdf"
                                      className="hidden"
                                      onChange={(e) => {
                                        const f = e.target.files?.[0];
                                        if (f) handleUpload(aId, f);
                                      }}
                                    />
                                  </div>
                                )}

                                {/* Loading state */}
                                {uploadLoading[aId] && (
                                  <div className="flex items-center justify-center gap-2 py-4">
                                    <Loader2 className="size-5 animate-spin text-[var(--bf-g)]" />
                                    <span className="text-[12.5px] font-semibold text-[var(--bf-ink2)]">
                                      {"Đang phân tích tài liệu..."}
                                    </span>
                                  </div>
                                )}

                                {/* Upload error */}
                                {uploadError[aId] && (
                                  <div className="rounded-[10px] p-3 bg-[var(--bf-redbg)] text-[var(--bf-redt)] text-[12px] font-semibold flex items-start gap-2">
                                    <AlertTriangle className="size-3.5 shrink-0 mt-0.5" />
                                    {uploadError[aId]}
                                  </div>
                                )}

                                {/* Suggestion result */}
                                {uploadResult[aId] && (() => {
                                  const suggest = uploadResult[aId]!;
                                  if (suggest.is_relevant === true) {
                                    return (
                                      <div className="space-y-2">
                                        <div className="rounded-[12px] p-3 bg-[var(--bf-g2)] border border-[var(--bf-g)]/20">
                                          <div className="flex items-center gap-2 mb-2">
                                            <CheckCircle2 className="size-4 text-[var(--bf-g)]" />
                                            <span className="text-[12.5px] font-bold text-[var(--bf-gd)]">
                                              {"Tài liệu phù hợp"}
                                            </span>
                                            {suggest.document_type && (
                                              <span className="text-[11px] font-semibold text-[var(--bf-g)] bg-white/50 rounded-full px-2 py-[1px]">
                                                {suggest.document_type}
                                              </span>
                                            )}
                                          </div>
                                          <textarea
                                            value={editDesc[aId] || ""}
                                            onChange={(e) => setEditDesc((prev) => ({ ...prev, [aId]: e.target.value }))}
                                            rows={2}
                                            className="w-full rounded-[8px] bg-white/60 px-3 py-2 text-[12px] font-medium outline-none focus:ring-2 focus:ring-[var(--bf-g)] resize-none"
                                            placeholder="Mô tả bằng chứng..."
                                          />
                                        </div>
                                        <button
                                          onClick={() => handleComplete(aId, "file_upload", editDesc[aId])}
                                          disabled={completeLoading[aId]}
                                          className="inline-flex items-center gap-1.5 px-4 py-[6px] rounded-full text-[12.5px] font-bold bg-[var(--bf-g)] text-white hover:bg-[var(--bf-inv)] transition-all disabled:opacity-60"
                                        >
                                          {completeLoading[aId] ? <Loader2 className="size-3.5 animate-spin" /> : <Check className="size-3.5" />}
                                          {"Xác nhận"}
                                        </button>
                                      </div>
                                    );
                                  }
                                  if (suggest.is_relevant === false) {
                                    return (
                                      <div className="space-y-2">
                                        <div className="rounded-[12px] p-3 bg-[#fff7ed] border border-[#fb923c]/20">
                                          <div className="flex items-center gap-2 mb-2">
                                            <AlertTriangle className="size-4 text-[#ea580c]" />
                                            <span className="text-[12.5px] font-bold text-[#ea580c]">
                                              {"Tài liệu có thể không phù hợp"}
                                            </span>
                                          </div>
                                          {suggest.mismatch_warning && (
                                            <p className="text-[12px] text-[#c2410c] font-medium leading-relaxed mb-2">
                                              {suggest.mismatch_warning}
                                            </p>
                                          )}
                                          {suggest.relevance_reason && (
                                            <p className="text-[11.5px] text-[#9a3412] leading-relaxed mb-1">
                                              <span className="font-semibold">{"Lý do: "}</span>{suggest.relevance_reason}
                                            </p>
                                          )}
                                        </div>
                                        <div className="flex items-center gap-2">
                                          <button
                                            onClick={() => {
                                              setUploadResult((prev) => ({ ...prev, [aId]: null }));
                                              setUploadFile((prev) => ({ ...prev, [aId]: null }));
                                              setUploadError((prev) => ({ ...prev, [aId]: null }));
                                            }}
                                            className="inline-flex items-center gap-1.5 px-3 py-[5px] rounded-full text-[12px] font-semibold bg-[var(--bf-soft)] text-[var(--bf-ink2)] hover:bg-[var(--bf-inv)] hover:text-white transition-all"
                                          >
                                            <Upload className="size-3" />
                                            {"Upload file khác"}
                                          </button>
                                          <button
                                            onClick={() => handleComplete(aId, "file_upload", editDesc[aId] || suggest.description, true)}
                                            disabled={completeLoading[aId]}
                                            className="inline-flex items-center gap-1.5 px-3 py-[5px] rounded-full text-[12px] font-semibold bg-[#fb923c] text-white hover:bg-[var(--bf-inv)] transition-all disabled:opacity-60"
                                          >
                                            {completeLoading[aId] ? <Loader2 className="size-3 animate-spin" /> : <Check className="size-3" />}
                                            {"Vẫn dùng"}
                                          </button>
                                        </div>
                                      </div>
                                    );
                                  }
                                  /* is_relevant === null */
                                  return (
                                    <div className="space-y-2">
                                      <div className="rounded-[12px] p-3 bg-[#fefce8] border border-[#facc15]/30">
                                        <div className="flex items-center gap-2 mb-2">
                                          <AlertTriangle className="size-4 text-[#ca8a04]" />
                                          <span className="text-[12.5px] font-bold text-[#a16207]">
                                            {"Không nhận dạng được"}
                                          </span>
                                        </div>
                                        <p className="text-[11.5px] text-[#a16207] font-medium mb-2">
                                          {"AI không đọc được nội dung file. Vui lòng nhập mô tả thủ công."}
                                        </p>
                                        <textarea
                                          value={editDesc[aId] || ""}
                                          onChange={(e) => setEditDesc((prev) => ({ ...prev, [aId]: e.target.value }))}
                                          rows={2}
                                          className="w-full rounded-[8px] bg-white/80 px-3 py-2 text-[12px] font-medium outline-none focus:ring-2 focus:ring-[#facc15] resize-none"
                                          placeholder="Nhập mô tả thủ công..."
                                        />
                                      </div>
                                      <button
                                        onClick={() => handleComplete(aId, "file_upload", editDesc[aId])}
                                        disabled={completeLoading[aId]}
                                        className="inline-flex items-center gap-1.5 px-4 py-[6px] rounded-full text-[12.5px] font-bold bg-[var(--bf-g)] text-white hover:bg-[var(--bf-inv)] transition-all disabled:opacity-60"
                                      >
                                        {completeLoading[aId] ? <Loader2 className="size-3.5 animate-spin" /> : <Check className="size-3.5" />}
                                        {"Xác nhận"}
                                      </button>
                                    </div>
                                  );
                                })()}

                                {/* Back button */}
                                <button
                                  onClick={() => {
                                    setActiveMode((prev) => ({ ...prev, [aId]: null }));
                                    setUploadResult((prev) => ({ ...prev, [aId]: null }));
                                    setUploadFile((prev) => ({ ...prev, [aId]: null }));
                                    setUploadError((prev) => ({ ...prev, [aId]: null }));
                                  }}
                                  className="text-[11px] font-semibold text-[var(--bf-ink3)] hover:text-[var(--bf-ink)] transition-colors"
                                >
                                  {"Quay lại"}
                                </button>
                              </div>
                            )}

                            {/* ---- Mode 2: Note ---- */}
                            {mode === "note" && (
                              <div className="space-y-3">
                                <textarea
                                  value={noteText[aId] || ""}
                                  onChange={(e) => setNoteText((prev) => ({ ...prev, [aId]: e.target.value }))}
                                  rows={3}
                                  className="w-full rounded-[10px] bg-[var(--bf-soft)] px-3 py-2 text-[12.5px] font-medium outline-none focus:ring-2 focus:ring-[var(--bf-g)] resize-none"
                                  placeholder="Mô tả kết quả..."
                                />
                                {/* Optional file attach */}
                                <button
                                  onClick={() => noteFileInputRefs.current[aId]?.click()}
                                  className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-[var(--bf-ink3)] hover:text-[var(--bf-g)] transition-colors"
                                >
                                  <Upload className="size-3" />
                                  {"Đính kèm tùy chọn"}
                                  {noteFile[aId] && (
                                    <span className="text-[var(--bf-g)] ml-1">{noteFile[aId]!.name}</span>
                                  )}
                                </button>
                                <input
                                  ref={(el) => { noteFileInputRefs.current[aId] = el; }}
                                  type="file"
                                  className="hidden"
                                  onChange={(e) => {
                                    const f = e.target.files?.[0];
                                    if (f) setNoteFile((prev) => ({ ...prev, [aId]: f }));
                                  }}
                                />
                                <div className="flex items-center gap-2">
                                  <button
                                    onClick={() => handleComplete(aId, "note_only", noteText[aId])}
                                    disabled={completeLoading[aId] || !noteText[aId]?.trim()}
                                    className="inline-flex items-center gap-1.5 px-4 py-[6px] rounded-full text-[12.5px] font-bold bg-[var(--bf-g)] text-white hover:bg-[var(--bf-inv)] transition-all disabled:opacity-60"
                                  >
                                    {completeLoading[aId] ? <Loader2 className="size-3.5 animate-spin" /> : <Check className="size-3.5" />}
                                    {"Lưu"}
                                  </button>
                                  <button
                                    onClick={() => {
                                      setActiveMode((prev) => ({ ...prev, [aId]: null }));
                                      setNoteText((prev) => ({ ...prev, [aId]: "" }));
                                      setNoteFile((prev) => ({ ...prev, [aId]: null }));
                                    }}
                                    className="text-[11px] font-semibold text-[var(--bf-ink3)] hover:text-[var(--bf-ink)] transition-colors"
                                  >
                                    {"Quay lại"}
                                  </button>
                                </div>
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>}
          </div>
        );
      })}
    </div>
  );
}

/* ================================================================== */
/*  MAIN PAGE                                                          */
/* ================================================================== */

export default function TenderDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const router = useRouter();
  const { token, user } = useAuth();
  const isAdmin = user?.role === "admin";
  const { data: deletions = [] } = useDeletions<AIRequirement, MatchingResult, Activity>(id);
  const [deleteTarget, setDeleteTarget] = useState<DeletionTarget | null>(null);
  const [pendingReanalyze, setPendingReanalyze] = useState<(() => void) | null>(null);
  /* Bóc tách lại đánh số tiêu chí mới, nên cần xác nhận khi đang có tiêu chí bị xoá */
  const confirmReanalyze = (run: () => void) => {
    if (deletions.some((d) => d.requirement_id)) setPendingReanalyze(() => run);
    else run();
  };
  const queryClient = useQueryClient();

  const [activeTab, setActiveTab] = useState<TenderTab>("extraction");
  const [mounted, setMounted] = useState(false);
  const [pdfPage, setPdfPage] = useState<number | null>(null);
  const iframeRef = useRef<HTMLIFrameElement>(null);

  useEffect(() => { setMounted(true); }, []);

  /* ---- Tender detail ---- */
  const { data: tender, isLoading } = useQuery<TenderDetail>({
    queryKey: ["tender", id],
    queryFn: async () => (await apiClient.get(`/tenders/${id}`)).data,
  });

  /* ---- AI Analysis ---- */
  const [isPolling, setIsPolling] = useState(false);
  const [analyzeStartTime, setAnalyzeStartTime] = useState<number | null>(null);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);

  // Timer for elapsed seconds during analysis
  useEffect(() => {
    if (!analyzeStartTime) { setElapsedSeconds(0); return; }
    const interval = setInterval(() => {
      setElapsedSeconds(Math.floor((Date.now() - analyzeStartTime) / 1000));
    }, 1000);
    return () => clearInterval(interval);
  }, [analyzeStartTime]);

  const { data: analysisData, refetch: refetchAnalysis } = useQuery<AnalysisResponse>({
    queryKey: ["tender-analysis", id],
    queryFn: async () => {
      const res = (await apiClient.get(`/tenders/${id}/analysis`)).data;
      // Detect completion directly in queryFn — no useEffect delay
      if (isPolling && !isAnalyzingStatus(res.status)) {
        setIsPolling(false);
        setAnalyzeStartTime(null);
        // Schedule fresh refetch after state update
        setTimeout(() => {
          queryClient.invalidateQueries({ queryKey: ["tender", id] });
          queryClient.invalidateQueries({ queryKey: ["tender-analysis", id] });
        }, 100);
      }
      // Auto-start polling if page loaded mid-analysis
      if (!isPolling && isAnalyzingStatus(res.status)) {
        setIsPolling(true);
        if (!analyzeStartTime) setAnalyzeStartTime(Date.now());
      }
      return res;
    },
    refetchInterval: isPolling ? 2000 : false,
    staleTime: 0,
    gcTime: 0,
  });

  /* ---- Trigger AI analysis ---- */
  const [analyzeError, setAnalyzeError] = useState<string | null>(null);

  const analyzeMutation = useMutation({
    mutationFn: async () => (await apiClient.post(`/tenders/${id}/analyze`)).data,
    onSuccess: () => {
      setAnalyzeError(null);
      setIsPolling(true);
      setAnalyzeStartTime(Date.now());
      refetchAnalysis();
      queryClient.invalidateQueries({ queryKey: ["tender", id] });
    },
    onError: (err: unknown) => {
      const axiosErr = err as { response?: { data?: { detail?: string }; status?: number }; message?: string };
      const msg = axiosErr.response?.data?.detail || axiosErr.message || "Lỗi khi gọi AI phân tích";
      setAnalyzeError(msg);
    },
  });

  /* ---- Edit tender info ---- */
  const [editOpen, setEditOpen] = useState(false);
  const [editForm, setEditForm] = useState({
    title: "",
    tender_code: "",
    procuring_entity: "",
    estimated_value: "",
    procurement_method: "",
    funding_source: "",
  });

  function openEdit() {
    if (!tender) return;
    setEditForm({
      title: tender.title || "",
      tender_code: tender.tender_code || "",
      procuring_entity: tender.procuring_entity || "",
      estimated_value: tender.estimated_value ? String(tender.estimated_value) : "",
      procurement_method: tender.procurement_method || "",
      funding_source: tender.funding_source || "",
    });
    setEditOpen(true);
  }

  const editMutation = useMutation({
    mutationFn: async () => {
      const payload: Record<string, unknown> = {};
      if (editForm.title) payload.title = editForm.title;
      if (editForm.tender_code) payload.tender_code = editForm.tender_code;
      if (editForm.procuring_entity) payload.procuring_entity = editForm.procuring_entity;
      if (editForm.estimated_value) payload.estimated_value = parseInt(editForm.estimated_value) || null;
      if (editForm.procurement_method) payload.procurement_method = editForm.procurement_method;
      if (editForm.funding_source) payload.funding_source = editForm.funding_source;
      return (await apiClient.patch(`/tenders/${id}`, payload)).data;
    },
    onSuccess: () => {
      setEditOpen(false);
      queryClient.invalidateQueries({ queryKey: ["tender", id] });
    },
  });

  // Check for analysis errors from backend
  const analysisError = analysisData?.analysis && typeof analysisData.analysis === "object"
    ? (analysisData.analysis as Record<string, unknown>).status === "error"
      ? ((analysisData.analysis as Record<string, unknown>).errors as string[] || [(analysisData.analysis as Record<string, unknown>).error as string]).join(", ")
      : null
    : null;

  /* ---- Activities progress (for badge) ---- */
  const { data: activitiesProgress } = useQuery<ActivityProgress>({
    queryKey: ["tender-activities-progress", id],
    queryFn: async () => (await apiClient.get(`/tenders/${id}/activities/progress`)).data,
  });

  /* ---- Navigate PDF to page ---- */
  const [pdfSearch, setPdfSearch] = useState<string | null>(null);

  const navigatePdfToPage = useCallback((page: number, searchText?: string) => {
    setPdfPage(page);
    setPdfSearch(searchText || null);
  }, []);

  /* Build PDF URL with page + search fragment */
  const basePdfUrl = mounted && token
    ? `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1"}/tenders/${id}/pdf?token=${token}`
    : null;
  const pdfFragment = (() => {
    if (!pdfPage) return "";
    let frag = `#page=${pdfPage}`;
    if (pdfSearch) {
      // Extract first 5 words for search highlight
      const words = pdfSearch.replace(/[^\w\sàáạảãăắằặẳẵâấầậẩẫđèéẹẻẽêếềệểễìíịỉĩòóọỏõôốồộổỗơớờợởỡùúụủũưứừựửữỳýỵỷỹ]/gi, "").split(/\s+/).slice(0, 5).join(" ");
      if (words.length > 3) frag += `&search=${encodeURIComponent(words)}`;
    }
    return frag;
  })();
  const pdfUrl = basePdfUrl ? `${basePdfUrl}${pdfFragment}` : null;

  /* Derived state */
  const isAnalyzing = isAnalyzingStatus(analysisData?.status) || analyzeMutation.isPending || isPolling;
  const analysis = analysisData?.analysis || null;

  /* ---- Loading ---- */
  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Loader2 className="size-6 animate-spin text-[var(--bf-ink3)]" />
      </div>
    );
  }

  if (!tender) {
    return (
      <div className="text-center py-[44px] px-5">
        <div className="bf-orb mx-auto mb-4" />
        <h2 className="text-[17px] font-bold tracking-[-0.015em] mb-[6px]">Gói thầu không tồn tại</h2>
        <p className="text-[var(--bf-ink2)] max-w-[46ch] mx-auto mb-[18px]">Vui lòng kiểm tra lại đường dẫn.</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-[14px] h-[calc(100vh-5rem)]">
      {/* Header */}
      <div className="flex items-center gap-3 shrink-0">
        <button
          onClick={() => router.push("/tenders")}
          className="inline-flex items-center gap-[6px] font-semibold text-[13px] text-[var(--bf-ink2)] px-3 py-[5px] rounded-full bg-[var(--bf-card)] hover:bg-[var(--bf-inv)] hover:text-white transition-all"
        >
          <ArrowLeft className="size-[18px]" />
          <span className="hidden sm:inline">Quay lại</span>
        </button>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <h1 className="text-[17px] font-bold tracking-[-0.015em] truncate">{tender.title}</h1>
            {statusTag(isAnalyzing ? "analyzing" : (analysisData?.status || tender.status))}
            {activitiesProgress && activitiesProgress.pending > 0 && (
              <button
                onClick={() => setActiveTab("activities")}
                className="inline-flex items-center gap-1 text-[12px] font-bold rounded-full px-[10px] py-[3px] whitespace-nowrap bg-[var(--bf-redbg)] text-[var(--bf-redt)] hover:opacity-80 transition-opacity"
              >
                <span className="inline-block size-[6px] rounded-full bg-[var(--bf-redt)]" />
                {activitiesProgress.pending} việc cần xử lý
              </button>
            )}
          </div>
          <div className="flex items-center gap-2 text-[13px] text-[var(--bf-ink2)] mt-1 font-medium flex-wrap">
            {tender.tender_code && <span className="font-mono">{tender.tender_code}</span>}
            {tender.procuring_entity && (
              <>
                <span>&middot;</span>
                <span>{tender.procuring_entity}</span>
              </>
            )}
            {tender.estimated_value != null && (
              <>
                <span>&middot;</span>
                <span className="font-bold text-[var(--bf-ink)]">{fmt(tender.estimated_value)}</span>
              </>
            )}
            {analysisData?.win_probability != null && (
              <>
                <span>&middot;</span>
                <span className="font-bold text-[var(--bf-g)]">
                  {Math.round(analysisData.win_probability * 100)}% điều kiện dự thầu
                  {eligibilityLabel(analysis?.win_probability) && ` · ${eligibilityLabel(analysis?.win_probability)}`}
                </span>
              </>
            )}
            <button onClick={openEdit} className="p-1 rounded-full hover:bg-[var(--bf-soft)] text-[var(--bf-ink3)] hover:text-[var(--bf-g)] transition-colors cursor-pointer" title="Sửa thông tin">
              <PenLine className="size-3.5" />
            </button>
          </div>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <button
            onClick={() => confirmReanalyze(() => analyzeMutation.mutate())}
            disabled={isAnalyzing}
            className="inline-flex items-center justify-center gap-2 min-h-[42px] px-[18px] rounded-full font-bold text-[13.5px] bg-[var(--bf-g)] text-white hover:bg-[var(--bf-inv)] transition-all duration-200 active:scale-[0.96] disabled:opacity-60"
          >
            {isAnalyzing ? (
              <Loader2 className="size-[18px] animate-spin" />
            ) : (
              <Brain className="size-[18px]" />
            )}
            {isAnalyzing ? `AI đang phân tích... ${elapsedSeconds > 0 ? `${elapsedSeconds}s` : ""}` : "Chạy AI phân tích"}
          </button>
        </div>
      </div>

      {tender.submission_deadline && new Date(tender.submission_deadline) < new Date() && (
        <div role="alert" className="flex items-center gap-2 shrink-0 rounded-[14px] px-4 py-2.5 text-[13px] font-semibold bg-[var(--bf-ambg)] text-[var(--bf-amt)]">
          <AlertTriangle className="size-4 shrink-0" />
          <p>Gói thầu đã đóng thầu lúc {new Date(tender.submission_deadline).toLocaleString("vi-VN")}.</p>
        </div>
      )}

      {deleteTarget && <DeleteDialog tenderId={id} target={deleteTarget} onClose={() => setDeleteTarget(null)} />}
      {pendingReanalyze && <ReanalyzeDialog onConfirm={pendingReanalyze} onClose={() => setPendingReanalyze(null)} />}

      {/* Edit tender info modal */}
      {editOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40" onClick={() => setEditOpen(false)}>
          <div className="bg-[var(--bf-card)] rounded-[22px] p-6 w-full max-w-[520px] shadow-2xl" onClick={(e) => e.stopPropagation()}>
            <h3 className="text-[17px] font-bold mb-4">Thông tin gói thầu</h3>
            <div className="grid grid-cols-2 gap-3">
              <div className="col-span-2">
                <label className="text-[12.5px] font-semibold text-[var(--bf-ink3)] mb-1 block">Tên gói thầu</label>
                <input className="w-full rounded-[12px] bg-[var(--bf-soft)] border-[1.5px] border-transparent px-3 py-2.5 text-[13px] font-medium focus:border-[var(--bf-g)] focus:bg-white outline-none"
                  value={editForm.title} onChange={(e) => setEditForm({ ...editForm, title: e.target.value })} />
              </div>
              <div>
                <label className="text-[12.5px] font-semibold text-[var(--bf-ink3)] mb-1 block">Mã TBMT</label>
                <input className="w-full rounded-[12px] bg-[var(--bf-soft)] border-[1.5px] border-transparent px-3 py-2.5 text-[13px] font-medium focus:border-[var(--bf-g)] focus:bg-white outline-none"
                  value={editForm.tender_code} onChange={(e) => setEditForm({ ...editForm, tender_code: e.target.value })} placeholder="VD: IB2400523001" />
              </div>
              <div>
                <label className="text-[12.5px] font-semibold text-[var(--bf-ink3)] mb-1 block">Chủ đầu tư</label>
                <input className="w-full rounded-[12px] bg-[var(--bf-soft)] border-[1.5px] border-transparent px-3 py-2.5 text-[13px] font-medium focus:border-[var(--bf-g)] focus:bg-white outline-none"
                  value={editForm.procuring_entity} onChange={(e) => setEditForm({ ...editForm, procuring_entity: e.target.value })} />
              </div>
              <div>
                <label className="text-[12.5px] font-semibold text-[var(--bf-ink3)] mb-1 block">Giá trị (VND)</label>
                <input type="number" className="w-full rounded-[12px] bg-[var(--bf-soft)] border-[1.5px] border-transparent px-3 py-2.5 text-[13px] font-medium focus:border-[var(--bf-g)] focus:bg-white outline-none"
                  value={editForm.estimated_value} onChange={(e) => setEditForm({ ...editForm, estimated_value: e.target.value })} />
              </div>
              <div>
                <label className="text-[12.5px] font-semibold text-[var(--bf-ink3)] mb-1 block">Hình thức</label>
                <input className="w-full rounded-[12px] bg-[var(--bf-soft)] border-[1.5px] border-transparent px-3 py-2.5 text-[13px] font-medium focus:border-[var(--bf-g)] focus:bg-white outline-none"
                  value={editForm.procurement_method} onChange={(e) => setEditForm({ ...editForm, procurement_method: e.target.value })} placeholder="Đấu thầu rộng rãi" />
              </div>
              <div className="col-span-2">
                <label className="text-[12.5px] font-semibold text-[var(--bf-ink3)] mb-1 block">Nguồn vốn</label>
                <input className="w-full rounded-[12px] bg-[var(--bf-soft)] border-[1.5px] border-transparent px-3 py-2.5 text-[13px] font-medium focus:border-[var(--bf-g)] focus:bg-white outline-none"
                  value={editForm.funding_source} onChange={(e) => setEditForm({ ...editForm, funding_source: e.target.value })} />
              </div>
            </div>
            <div className="flex justify-end gap-2 mt-5 pt-4 border-t border-[var(--bf-line)]">
              <button onClick={() => setEditOpen(false)} className="px-4 py-2 rounded-full text-[13px] font-bold text-[var(--bf-ink2)] hover:bg-[var(--bf-soft)] transition-colors cursor-pointer">Hủy</button>
              <button
                onClick={() => editMutation.mutate()}
                disabled={editMutation.isPending}
                className="px-5 py-2 rounded-full text-[13px] font-bold bg-[var(--bf-g)] text-white hover:opacity-90 transition-all disabled:opacity-50 cursor-pointer"
              >
                {editMutation.isPending ? "Đang lưu..." : "Lưu thay đổi"}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Error display */}
      {(analyzeError || analysisError) && (
        <div className="rounded-[14px] p-[12px_16px] bg-[var(--bf-redbg)] text-[var(--bf-redt)] text-[13px] font-semibold flex items-start gap-2">
          <AlertTriangle className="size-4 shrink-0 mt-0.5" />
          <div>
            <span className="font-bold">Lỗi phân tích: </span>
            {analyzeError || analysisError}
          </div>
        </div>
      )}

      {/* Split view: PDF left + Analysis right */}
      <div className="flex gap-[14px] flex-1 min-h-0">
        {/* Left: PDF Viewer */}
        <div className="flex-1 min-w-0 bg-[var(--bf-card)] rounded-[22px] overflow-hidden flex flex-col">
          <div className="flex items-center justify-between px-5 py-3 border-b border-[var(--bf-line)]">
            <div className="flex items-center gap-2 text-[13px] font-bold">
              <FileText className="size-[18px] text-[var(--bf-redt)]" />
              Hồ sơ mời thầu (PDF)
            </div>
            {pdfPage && (
              <span className="text-[12px] font-bold text-[var(--bf-g)] bg-[var(--bf-g2)] rounded-full px-2.5 py-[2px]">
                Trang {pdfPage}
              </span>
            )}
          </div>
          <div className="flex-1 bg-[var(--bf-soft)]">
            {pdfUrl ? (
              <iframe
                ref={iframeRef}
                key={pdfUrl}
                src={pdfUrl}
                className="w-full h-full"
                title="HSMT PDF"
              />
            ) : (
              <div className="flex items-center justify-center h-full">
                <Loader2 className="size-6 animate-spin text-[var(--bf-ink3)]" />
              </div>
            )}
          </div>
        </div>

        {/* Right: Analysis Panel */}
        <div className="w-[480px] shrink-0 flex flex-col gap-0 relative">
          {/* Tabs */}
          <div className="inline-flex gap-[3px] bg-[var(--bf-card)] rounded-full p-1 mb-[14px] self-start shrink-0">
            <button
              onClick={() => setActiveTab("extraction")}
              className={`px-4 py-2 rounded-full font-semibold text-[13px] transition-all duration-200 flex items-center gap-1.5 ${
                activeTab === "extraction"
                  ? "bg-[var(--bf-g)] text-white"
                  : "text-[var(--bf-ink2)] hover:bg-[var(--bf-inv)] hover:text-white"
              }`}
            >
              <FileText className="size-3.5" />
              Bóc tách AI
            </button>
            <button
              onClick={() => setActiveTab("matching")}
              className={`px-4 py-2 rounded-full font-semibold text-[13px] transition-all duration-200 flex items-center gap-1.5 ${
                activeTab === "matching"
                  ? "bg-[var(--bf-g)] text-white"
                  : "text-[var(--bf-ink2)] hover:bg-[var(--bf-inv)] hover:text-white"
              }`}
            >
              <CheckCircle2 className="size-3.5" />
              Đối chiếu
            </button>
            <button
              onClick={() => setActiveTab("activities")}
              className={`px-4 py-2 rounded-full font-semibold text-[13px] transition-all duration-200 flex items-center gap-1.5 ${
                activeTab === "activities"
                  ? "bg-[var(--bf-g)] text-white"
                  : "text-[var(--bf-ink2)] hover:bg-[var(--bf-inv)] hover:text-white"
              }`}
            >
              <CheckSquare className="size-3.5" />
              Việc cần làm
              {activitiesProgress && activitiesProgress.total > 0 && (
                <span className={`text-[11px] font-bold rounded-full px-1.5 py-[1px] ${
                  activeTab === "activities"
                    ? "bg-white/20 text-white"
                    : "bg-[var(--bf-soft)] text-[var(--bf-ink3)]"
                }`}>
                  {activitiesProgress.total}
                </span>
              )}
            </button>
          </div>

          {/* Scrollable content area */}
          <div className="flex-1 overflow-y-auto min-h-0 relative">
            {/* Analyzing overlay */}
            {isAnalyzing && <AnalyzingOverlay analysisData={analysisData} elapsedSeconds={elapsedSeconds} />}

            {activeTab === "extraction" && (
              <ExtractionTab
                analysis={analysis}
                onDelete={isAdmin ? setDeleteTarget : undefined}
                onSourceClick={navigatePdfToPage}
              />
            )}

            {activeTab === "matching" && (
              <MatchingTab
                analysis={analysis}
                onDelete={isAdmin ? setDeleteTarget : undefined}
                confirmReanalyze={confirmReanalyze}
                onSourceClick={navigatePdfToPage}
                tenderId={id}
              />
            )}

            {activeTab === "activities" && (
              <ActivitiesTab
                tenderId={id}
                onDelete={isAdmin ? setDeleteTarget : undefined}
                onSourceClick={navigatePdfToPage}
              />
            )}
            <DeletedSection
              tenderId={id}
              canRestore={isAdmin}
              deletions={deletions.filter((d) => hasContentFor(activeTab, d))}
              renderContent={(d) => <DeletedContent tab={activeTab} deletion={d} onSourceClick={navigatePdfToPage} />}
            />
          </div>

          {/* Cost footer */}
          {analysis?.cost && (
            <div className="mt-[14px] shrink-0 flex justify-center">
              <CostFooter cost={analysis.cost} timings={analysis.node_timings} />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
