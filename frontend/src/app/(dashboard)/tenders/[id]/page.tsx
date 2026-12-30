"use client";

import { use, useState, useEffect, useCallback, useRef } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useAuth } from "@/hooks/use-auth";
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
}

interface MatchingSummary {
  total: number;
  passed: number;
  failed: number;
  gaps: number;
}

interface WinProbability {
  win_probability: number;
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
  elapsed_s: number;
  by_model: Record<string, CostByModel>;
}

interface AIAnalysis {
  status?: string;
  requirements?: AIRequirement[];
  matching?: {
    matching_results: MatchingResult[];
    summary: MatchingSummary;
  };
  win_probability?: WinProbability;
  cost?: CostInfo;
}

interface AnalysisResponse {
  status: string;
  win_probability: number | null;
  analysis: AIAnalysis | null;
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
const GROUP_CONFIG: Record<string, { title: string; icon: React.ReactNode; order: number }> = {
  "Tư cách": { title: "TƯ CÁCH HỢP LỆ", icon: <BookOpen className="size-4" />, order: 0 },
  "Năng lực": { title: "NĂNG LỰC KINH NGHIỆM", icon: <Target className="size-4" />, order: 1 },
  "Tài chính": { title: "NĂNG LỰC TÀI CHÍNH", icon: <DollarSign className="size-4" />, order: 2 },
  "Kỹ thuật": { title: "YÊU CẦU KỸ THUẬT", icon: <Brain className="size-4" />, order: 3 },
  "Biểu mẫu": { title: "BIỂU MẪU", icon: <FileText className="size-4" />, order: 4 },
  "Hợp đồng": { title: "ĐIỀU KIỆN HỢP ĐỒNG", icon: <AlertTriangle className="size-4" />, order: 5 },
};

function getGroupConfig(group: string) {
  return GROUP_CONFIG[group] || { title: group.toUpperCase(), icon: <FileText className="size-4" />, order: 99 };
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
        <span className="text-[10px] font-medium text-[var(--bf-ink3)]">khả năng</span>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Analyzing Overlay                                                  */
/* ------------------------------------------------------------------ */

const ANALYSIS_STEPS = [
  "Đọc và phân tích PDF...",
  "Bóc tách yêu cầu gói thầu...",
  "Phân loại nhóm điều kiện...",
  "Đối chiếu hồ sơ năng lực...",
  "Tính toán khả năng trúng thầu...",
];

function AnalyzingOverlay() {
  const [step, setStep] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setStep((s) => (s + 1) % ANALYSIS_STEPS.length);
    }, 3000);
    return () => clearInterval(timer);
  }, []);

  return (
    <div className="absolute inset-0 z-10 bg-[var(--bf-card)]/95 backdrop-blur-sm rounded-[22px] flex flex-col items-center justify-center text-center p-8">
      <div className="bf-orb mx-auto mb-4 animate-pulse" />
      <p className="text-[15px] font-bold mb-3">AI đang phân tích...</p>
      <div className="space-y-2 w-full max-w-[280px]">
        {ANALYSIS_STEPS.map((label, i) => (
          <div key={label} className="flex items-center gap-2">
            {i < step ? (
              <CheckCircle2 className="size-4 text-[var(--bf-g)] shrink-0" />
            ) : i === step ? (
              <Loader2 className="size-4 animate-spin text-[var(--bf-g)] shrink-0" />
            ) : (
              <div className="size-4 rounded-full border-2 border-dashed border-[var(--bf-n2)] shrink-0" />
            )}
            <span className={`text-[12.5px] font-medium ${i <= step ? "text-[var(--bf-ink)]" : "text-[var(--bf-ink3)]"}`}>{label}</span>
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

function SourceButton({ page, onClick }: { page: number; onClick: (page: number) => void }) {
  return (
    <button
      onClick={() => onClick(page)}
      className="text-[12px] font-bold text-[var(--bf-g)] bg-[var(--bf-n1)] rounded-[7px] px-2 py-[1px] hover:bg-[var(--bf-inv)] hover:text-white transition-colors cursor-pointer shrink-0"
    >
      p.{page}
    </button>
  );
}

/* ------------------------------------------------------------------ */
/*  Tab: Bóc tách AI                                                   */
/* ------------------------------------------------------------------ */

function ExtractionTab({
  analysis,
  onSourceClick,
}: {
  analysis: AIAnalysis | null;
  onSourceClick: (page: number) => void;
}) {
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
    return (
      <div className="space-y-[14px]">
        {Object.entries(GROUP_CONFIG).slice(0, 4).map(([key, cfg]) => (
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
        ))}
      </div>
    );
  }

  return (
    <div className="space-y-[14px]">
      {sortedGroups.map(([group, reqs]) => {
        const cfg = getGroupConfig(group);
        return (
          <div key={group} className="bg-[var(--bf-card)] rounded-[22px] p-5">
            <header className="flex items-center gap-2 mb-[14px]">
              <span className="text-[var(--bf-g)]">{cfg.icon}</span>
              <h2 className="text-[13px] font-bold tracking-wide">{cfg.title}</h2>
              <span className="ml-auto text-[11px] font-bold text-[var(--bf-ink3)] bg-[var(--bf-soft)] rounded-full px-2 py-[2px]">
                {reqs.length}
              </span>
            </header>
            <div className="space-y-2">
              {reqs.map((req) => (
                <div key={req.id} className="rounded-[14px] bg-[var(--bf-soft)] p-3">
                  <div className="flex items-start gap-3">
                    <div className="flex-1 min-w-0">
                      {/* Header: ID + type badge + source */}
                      <div className="flex items-center gap-2 flex-wrap mb-1">
                        <span className="text-[11px] font-mono font-bold text-[var(--bf-ink3)]">{req.id}</span>
                        {typeBadge(req.type)}
                        {req.source_page > 0 && (
                          <SourceButton page={req.source_page} onClick={onSourceClick} />
                        )}
                        {req.source_section && (
                          <span className="text-[11px] font-medium text-[var(--bf-ink3)]">{req.source_section}</span>
                        )}
                      </div>
                      {/* Raw text */}
                      <p className="text-[12.5px] text-[var(--bf-ink2)] leading-relaxed font-medium">{req.raw_text}</p>
                      {/* Parsed params */}
                      {req.parsed_params && Object.keys(req.parsed_params).length > 0 && (
                        <ParsedParamsTags params={req.parsed_params} />
                      )}
                      {/* Confidence */}
                      {req.confidence > 0 && (
                        <div className="mt-2 max-w-[180px]">
                          <ConfidenceBar value={req.confidence} />
                        </div>
                      )}
                      {/* Max score */}
                      {req.max_score != null && (
                        <span className="inline-flex items-center rounded-full px-2 py-[2px] text-[11px] font-semibold bg-[var(--bf-vibg)] text-[var(--bf-vit)] mt-1.5">
                          Điểm tối đa: {req.max_score}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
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
}: {
  analysis: AIAnalysis | null;
  onSourceClick: (page: number) => void;
}) {
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const matchingResults = analysis?.matching?.matching_results || [];
  const summary = analysis?.matching?.summary;
  const winProb = analysis?.win_probability;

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
            <p className="text-[13px] font-bold text-[var(--bf-gd)]">Khả năng trúng thầu</p>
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
          <div className="flex items-center justify-between gap-3">
            <div className="text-center flex-1">
              <p className="text-[20px] font-bold">{summary.total}</p>
              <p className="text-[11px] font-semibold text-[var(--bf-ink3)]">Tổng</p>
            </div>
            <div className="text-center flex-1">
              <p className="text-[20px] font-bold text-[var(--bf-gd)]">{summary.passed}</p>
              <p className="text-[11px] font-semibold text-[var(--bf-gd)]">Đạt</p>
            </div>
            <div className="text-center flex-1">
              <p className="text-[20px] font-bold text-[var(--bf-redt)]">{summary.failed}</p>
              <p className="text-[11px] font-semibold text-[var(--bf-redt)]">Không đạt</p>
            </div>
            <div className="text-center flex-1">
              <p className="text-[20px] font-bold text-[var(--bf-amt)]">{summary.gaps}</p>
              <p className="text-[11px] font-semibold text-[var(--bf-amt)]">Chưa đủ</p>
            </div>
          </div>
        </div>
      )}

      {/* Matching results */}
      <div className="bg-[var(--bf-card)] rounded-[22px] p-5">
        <header className="flex items-center gap-2 mb-[14px]">
          <span className="text-[var(--bf-g)]"><Target className="size-4" /></span>
          <h2 className="text-[13px] font-bold tracking-wide">KẾT QUẢ ĐỐI CHIẾU ({matchingResults.length} yêu cầu)</h2>
        </header>
        <div className="space-y-2">
          {matchingResults.map((mr) => {
            const isExpanded = expandedId === mr.requirement_id;
            return (
              <div key={mr.requirement_id} className="rounded-[14px] bg-[var(--bf-soft)] overflow-hidden">
                <button
                  onClick={() => setExpandedId(isExpanded ? null : mr.requirement_id)}
                  className="w-full flex items-center gap-3 p-3 text-left hover:bg-white/40 transition-colors"
                >
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-[11px] font-mono font-bold text-[var(--bf-ink3)]">{mr.requirement_id}</span>
                      {conclusionTag(mr.conclusion)}
                      {typeBadge(mr.type)}
                      {mr.source_page > 0 && (
                        <SourceButton page={mr.source_page} onClick={onSourceClick} />
                      )}
                    </div>
                    <p className="text-[12.5px] text-[var(--bf-ink2)] mt-1 line-clamp-2 font-medium">{mr.raw_text}</p>
                  </div>
                  {isExpanded ? <ChevronUp className="size-4 text-[var(--bf-ink3)] shrink-0" /> : <ChevronDown className="size-4 text-[var(--bf-ink3)] shrink-0" />}
                </button>

                {isExpanded && (
                  <div className="px-3 pb-3 space-y-3">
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
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Win Probability */}
      {winProb && (
        <div className="bg-[var(--bf-card)] rounded-[22px] p-5">
          <header className="flex items-center gap-2 mb-[14px]">
            <span className="text-[var(--bf-g)]"><Scale className="size-4" /></span>
            <h2 className="text-[13px] font-bold tracking-wide">KHẢ NĂNG TRÚNG THẦU</h2>
          </header>

          <div className="flex items-center justify-center mb-4">
            <WinRing probability={winProb.win_probability} />
          </div>

          {/* Confidence level */}
          {winProb.confidence_level && (
            <div className="flex justify-center mb-3">
              <span className="inline-flex items-center rounded-full px-[11px] py-[3px] text-[12.5px] font-bold bg-[var(--bf-soft)] text-[var(--bf-ink2)]">
                Độ tin cậy: {winProb.confidence_level}
              </span>
            </div>
          )}

          {/* Reasoning */}
          <div className="bg-[var(--bf-soft)] rounded-[14px] p-3 mb-3">
            <p className="text-[12px] text-[var(--bf-ink2)] leading-relaxed font-medium">{winProb.reasoning}</p>
          </div>

          {/* Strengths */}
          {winProb.strengths.length > 0 && (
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
          {winProb.weaknesses.length > 0 && (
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

function CostFooter({ cost }: { cost: CostInfo }) {
  return (
    <div className="flex items-center gap-4 px-4 py-2 bg-[var(--bf-card)] rounded-full text-[11px] font-medium text-[var(--bf-ink3)]">
      <span className="inline-flex items-center gap-1">
        <Zap className="size-3" />
        {cost.total_calls} calls
      </span>
      <span className="inline-flex items-center gap-1">
        <Hash className="size-3" />
        {cost.total_tokens.toLocaleString()} tokens
      </span>
      <span className="inline-flex items-center gap-1">
        <DollarSign className="size-3" />
        ${cost.total_cost_usd.toFixed(4)}
      </span>
      <span className="inline-flex items-center gap-1">
        <Clock className="size-3" />
        {cost.elapsed_s.toFixed(1)}s
      </span>
    </div>
  );
}

/* ================================================================== */
/*  MAIN PAGE                                                          */
/* ================================================================== */

export default function TenderDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const router = useRouter();
  const { token } = useAuth();
  const queryClient = useQueryClient();

  const [activeTab, setActiveTab] = useState("extraction");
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

  const { data: analysisData, refetch: refetchAnalysis } = useQuery<AnalysisResponse>({
    queryKey: ["tender-analysis", id],
    queryFn: async () => (await apiClient.get(`/tenders/${id}/analysis`)).data,
    refetchInterval: isPolling ? 3000 : false,
  });

  /* Stop polling when status is no longer "analyzing" */
  useEffect(() => {
    if (analysisData && !isAnalyzingStatus(analysisData.status)) {
      setIsPolling(false);
    }
  }, [analysisData]);

  /* ---- Trigger AI analysis ---- */
  const analyzeMutation = useMutation({
    mutationFn: async () => (await apiClient.post(`/tenders/${id}/analyze`)).data,
    onSuccess: () => {
      setIsPolling(true);
      refetchAnalysis();
      queryClient.invalidateQueries({ queryKey: ["tender", id] });
    },
  });

  /* ---- Navigate PDF to page ---- */
  const navigatePdfToPage = useCallback((page: number) => {
    setPdfPage(page);
  }, []);

  /* Build PDF URL with page fragment */
  const basePdfUrl = mounted && token
    ? `${process.env.NEXT_PUBLIC_API_URL}/tenders/${id}/pdf?token=${token}`
    : null;
  const pdfUrl = basePdfUrl ? (pdfPage ? `${basePdfUrl}#page=${pdfPage}` : basePdfUrl) : null;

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
                  {Math.round(analysisData.win_probability * 100)}% khả năng trúng
                </span>
              </>
            )}
          </div>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <button
            onClick={() => analyzeMutation.mutate()}
            disabled={isAnalyzing}
            className="inline-flex items-center justify-center gap-2 min-h-[42px] px-[18px] rounded-full font-bold text-[13.5px] bg-[var(--bf-g)] text-white hover:bg-[var(--bf-inv)] transition-all duration-200 active:scale-[0.96] disabled:opacity-60"
          >
            {isAnalyzing ? (
              <Loader2 className="size-[18px] animate-spin" />
            ) : (
              <Brain className="size-[18px]" />
            )}
            {isAnalyzing ? "AI đang phân tích..." : "Chạy AI phân tích"}
          </button>
        </div>
      </div>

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
              <Sparkles className="size-3.5" />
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
          </div>

          {/* Scrollable content area */}
          <div className="flex-1 overflow-y-auto min-h-0 relative">
            {/* Analyzing overlay */}
            {isAnalyzing && <AnalyzingOverlay />}

            {activeTab === "extraction" && (
              <ExtractionTab
                analysis={analysis}
                onSourceClick={navigatePdfToPage}
              />
            )}

            {activeTab === "matching" && (
              <MatchingTab
                analysis={analysis}
                onSourceClick={navigatePdfToPage}
              />
            )}
          </div>

          {/* Cost footer */}
          {analysis?.cost && (
            <div className="mt-[14px] shrink-0 flex justify-center">
              <CostFooter cost={analysis.cost} />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
