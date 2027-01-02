"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Loader2, Send } from "lucide-react";
import apiClient from "@/lib/api-client";
import { Ring } from "@/components/charts";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog";

export const DUE_SOON_DAYS = 7;
export const URGENT_DAYS = 3;
export const LOW_MATCH_PERCENT = 70;

const CARD_CLS = "bg-[var(--bf-card)] rounded-[22px] p-5 flex flex-col gap-3";
const TITLE_CLS = "text-[15px] font-bold tracking-[-0.01em]";
const MUTED_CLS = "text-[12.5px] font-medium text-[var(--bf-ink3)]";

/** "loading" và "error" để không vẽ nhầm số 0 khi chưa có dữ liệu. */
export type LoadState = "loading" | "error" | "ready";

function Pending({ state }: { state: LoadState }) {
  return <p className={MUTED_CLS}>{state === "error" ? "Không tải được dữ liệu." : "Đang tải…"}</p>;
}

function BarRow({ label, value, max, color, text, href }: {
  label: string; value: number; max: number; color: string; text: string; href?: string;
}) {
  const body = (
    <>
      <div className="flex justify-between gap-3 text-[12.5px]">
        <span className="font-bold truncate">{label}</span>
        <span className="font-medium text-[var(--bf-ink2)] whitespace-nowrap">{text}</span>
      </div>
      <div className="h-[8px] rounded-full bg-[var(--bf-n1)] overflow-hidden mt-1">
        <div className="h-full rounded-full" style={{ width: `${max > 0 ? (value / max) * 100 : 0}%`, backgroundColor: color }} />
      </div>
    </>
  );
  return href ? <Link href={href} className="block hover:opacity-70">{body}</Link> : <div>{body}</div>;
}

export function DueSoonCard({ state, tenders }: {
  state: LoadState;
  tenders: { id: string; title: string; daysLeft: number }[];
}) {
  const urgent = tenders.filter((t) => t.daysLeft <= URGENT_DAYS).length;

  return (
    <div className={CARD_CLS}>
      <h2 className={TITLE_CLS}>Gói sắp tới hạn ({DUE_SOON_DAYS} ngày)</h2>
      {state !== "ready" ? <Pending state={state} /> : (
        <>
          <strong className="text-[34px] font-semibold tracking-[-0.04em] leading-none">
            {tenders.length} <small className="text-[15px] font-semibold tracking-normal">gói</small>
          </strong>
          <BarRow label={`Còn tối đa ${URGENT_DAYS} ngày`} value={urgent} max={tenders.length} color="var(--bf-red)" text={`${urgent} gói`} />
          <BarRow label={`Còn ${URGENT_DAYS + 1}–${DUE_SOON_DAYS} ngày`} value={tenders.length - urgent} max={tenders.length} color="#eb6834" text={`${tenders.length - urgent} gói`} />
          {tenders.length > 0 && (
            <ul className="border-t border-[var(--bf-line)] pt-3 flex flex-col gap-2">
              {tenders.slice(0, 3).map((t) => (
                <li key={t.id}>
                  <Link href={`/tenders/${t.id}`} className="flex justify-between gap-3 text-[12.5px] hover:underline">
                    <span className="font-bold truncate">{t.title}</span>
                    <span className={`font-bold whitespace-nowrap ${t.daysLeft <= URGENT_DAYS ? "text-[var(--bf-redt)]" : "text-[var(--bf-amt)]"}`}>
                      còn {t.daysLeft} ngày
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </div>
  );
}

export function LowMatchCard({ state, tenders }: {
  state: LoadState;
  tenders: { id: string; title: string; percent: number }[];
}) {
  const [showAll, setShowAll] = useState(false);
  const row = (t: (typeof tenders)[number]) => (
    <BarRow key={t.id} href={`/tenders/${t.id}`} label={t.title} value={t.percent} max={100} color="var(--bf-red)"
      text={`${t.percent}%`} />
  );

  return (
    <div className={CARD_CLS}>
      <h2 className={TITLE_CLS}>Điều kiện dự thầu dưới {LOW_MATCH_PERCENT}%</h2>
      {state !== "ready" ? <Pending state={state} /> : (
        <>
          <strong className="text-[34px] font-semibold tracking-[-0.04em] leading-none">
            {tenders.length} <small className="text-[15px] font-semibold tracking-normal">gói</small>
          </strong>
          {tenders.slice(0, 3).map(row)}
          {tenders.length > 3 && (
            <button type="button" onClick={() => setShowAll(true)} className="self-start text-[12.5px] font-bold text-[var(--bf-gd)] hover:underline cursor-pointer">
              Xem cả {tenders.length} gói cần cải thiện
            </button>
          )}
          <Dialog open={showAll} onOpenChange={setShowAll}>
            <DialogContent className="sm:max-w-lg">
              <DialogTitle>Gói cần cải thiện điều kiện dự thầu</DialogTitle>
              <div className="flex flex-col gap-3 max-h-[60vh] overflow-y-auto">{tenders.map(row)}</div>
            </DialogContent>
          </Dialog>
        </>
      )}
    </div>
  );
}

function progressColor(pct: number): string {
  if (pct >= 100) return "var(--bf-g)";
  if (pct >= 50) return "#3b82f6";
  return "#ef4444";
}

function matchColor(pct: number): string {
  if (pct >= 75) return "var(--bf-g)";
  if (pct >= 50) return "#3b82f6";
  return "#ef4444";
}

function matchBg(pct: number): string {
  if (pct >= 75) return "var(--bf-g2)";
  if (pct >= 50) return "#eff6ff";
  return "#fef2f2";
}

type WinFilter = "all" | "high" | "low";

function ScorePill({ percent }: { percent: number }) {
  return (
    <span
      className="inline-flex items-center min-w-[44px] justify-center rounded-full px-2.5 py-[3px] text-[12px] font-bold"
      style={{ backgroundColor: matchBg(percent), color: matchColor(percent) }}
    >
      {percent}%
    </span>
  );
}

type CardView = "score" | "progress";

export function WinProbabilityCard({ state, tenders, progressState, progressTenders }: {
  state: LoadState;
  tenders: { id: string; title: string; percent: number }[];
  progressState?: LoadState;
  progressTenders?: TenderProgress[];
}) {
  const queryClient = useQueryClient();
  const [showAll, setShowAll] = useState(false);
  const [filter, setFilter] = useState<WinFilter>("all");
  const [view, setView] = useState<CardView>("score");
  const [submittingId, setSubmittingId] = useState<string | null>(null);

  const submitMutation = useMutation({
    mutationFn: async (tenderId: string) => {
      setSubmittingId(tenderId);
      return (await apiClient.patch(`/tenders/${tenderId}/status`, { status: "SUBMITTED" })).data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tenders"] });
      setSubmittingId(null);
    },
    onError: () => setSubmittingId(null),
  });

  const sorted = [...tenders].sort((a, b) => b.percent - a.percent);
  const highCount = sorted.filter(t => t.percent >= 75).length;
  const lowCount = sorted.filter(t => t.percent < 75).length;

  const filtered = filter === "high" ? sorted.filter(t => t.percent >= 75)
    : filter === "low" ? sorted.filter(t => t.percent < 75)
      : sorted;

  const filterBtn = (key: WinFilter, label: string, count: number) => (
    <button
      key={key}
      onClick={() => setFilter(key)}
      className={`px-3 py-1 rounded-full text-[12px] font-bold transition-all cursor-pointer ${
        filter === key
          ? "bg-[var(--bf-g)] text-white"
          : "text-[var(--bf-ink3)] hover:text-[var(--bf-ink)] hover:bg-[var(--bf-n1)]"
      }`}
    >
      {label} ({count})
    </button>
  );

  const scoreRow = (t: (typeof sorted)[number]) => (
    <Link key={t.id} href={`/tenders/${t.id}`} className="flex items-center gap-3 py-2 border-b border-[var(--bf-line)] last:border-0 hover:opacity-70">
      <ScorePill percent={t.percent} />
      <span className="text-[12.5px] font-bold truncate flex-1">{t.title}</span>
    </Link>
  );

  // Progress view data
  const progData = progressTenders || [];
  const progActive = [...progData].filter(t => t.status.toLowerCase() !== "submitted").sort((a, b) => b.progress - a.progress);
  const progSubmitted = progData.filter(t => t.status.toLowerCase() === "submitted");

  const progressRow = (t: TenderProgress) => (
    <div key={t.id} className="py-2 border-b border-[var(--bf-line)] last:border-0">
      <div className="flex items-center gap-2">
        <Link href={`/tenders/${t.id}`} className="flex-1 min-w-0 hover:underline">
          <span className="text-[12.5px] font-bold truncate block">{t.title}</span>
        </Link>
        <span className="text-[11px] font-medium text-[var(--bf-ink3)] shrink-0">{t.done}/{t.total}</span>
        {t.progress >= 100 && (
          <button
            onClick={() => submitMutation.mutate(t.id)}
            disabled={submittingId === t.id}
            className="shrink-0 inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-[var(--bf-g)] text-white hover:bg-[var(--bf-inv)] transition-all disabled:opacity-50 cursor-pointer"
          >
            {submittingId === t.id ? <Loader2 className="size-2.5 animate-spin" /> : <Send className="size-2.5" />}
            Nộp
          </button>
        )}
      </div>
      <div className="h-[5px] rounded-full bg-[var(--bf-line)] overflow-hidden mt-1.5">
        <div className="h-full rounded-full transition-all duration-500"
          style={{ width: `${t.progress}%`, backgroundColor: progressColor(t.progress) }}
        />
      </div>
    </div>
  );

  const hasProgress = progData.length > 0;

  return (
    <div className={CARD_CLS}>
      {/* Header — fixed title + small toggle */}
      <div className="flex items-center justify-between">
        <h2 className={TITLE_CLS}>{view === "score" ? "Điều kiện dự thầu" : "Tiến độ chuẩn bị"}</h2>
        {hasProgress && (
          <button
            onClick={() => { setView(view === "score" ? "progress" : "score"); setShowAll(false); }}
            className="text-[12px] font-bold text-[var(--bf-gd)] hover:underline cursor-pointer"
          >
            {view === "score" ? "Xem tiến độ →" : "← Điều kiện"}
          </button>
        )}
      </div>
      {/* Filter row — score view only */}
      {view === "score" && (
        <div className="inline-flex gap-[1px] bg-[var(--bf-soft)] rounded-full p-0.5 self-start -mt-1">
          {filterBtn("all", "Tất cả", sorted.length)}
          {filterBtn("high", "≥75%", highCount)}
          {filterBtn("low", "<75%", lowCount)}
        </div>
      )}

      {/* Score view */}
      {view === "score" && (
        state !== "ready" ? <Pending state={state} /> : filtered.length === 0 ? (
          <p className={MUTED_CLS}>
            {filter === "high" ? "Chưa có gói nào đạt ≥ 75%" : filter === "low" ? "Không có gói nào dưới 75%" : "Chưa có gói nào được AI đánh giá"}
          </p>
        ) : (
          <>
            <div>{filtered.slice(0, 4).map(scoreRow)}</div>
            {filtered.length > 4 && (
              <button type="button" onClick={() => setShowAll(true)} className="self-start text-[12.5px] font-bold text-[var(--bf-gd)] hover:underline cursor-pointer">
                Xem cả {filtered.length} gói
              </button>
            )}
            <Dialog open={showAll} onOpenChange={setShowAll}>
              <DialogContent className="sm:max-w-lg">
                <DialogTitle>{view === "score" ? "Điều kiện dự thầu" : "Tiến độ chuẩn bị"}</DialogTitle>
                <div className="max-h-[60vh] overflow-y-auto">{filtered.map(scoreRow)}</div>
              </DialogContent>
            </Dialog>
          </>
        )
      )}

      {/* Progress view */}
      {view === "progress" && (
        (progressState && progressState !== "ready") ? <Pending state={progressState} /> : progActive.length === 0 && progSubmitted.length === 0 ? (
          <p className={MUTED_CLS}>Chưa có gói thầu nào có việc cần làm.</p>
        ) : (
          <>
            <div>{progActive.slice(0, 4).map(progressRow)}</div>
            {progActive.length > 4 && (
              <button type="button" onClick={() => setShowAll(true)} className="self-start text-[12.5px] font-bold text-[var(--bf-gd)] hover:underline cursor-pointer">
                Xem cả {progActive.length} gói
              </button>
            )}
            {progSubmitted.length > 0 && (
              <div className="border-t border-[var(--bf-line)] pt-2 mt-1">
                <p className="text-[11px] font-semibold text-[var(--bf-ink3)] mb-1">Đã nộp ({progSubmitted.length})</p>
                {progSubmitted.slice(0, 2).map(t => (
                  <Link key={t.id} href={`/tenders/${t.id}`} className="flex items-center gap-2 py-1 text-[12px] hover:underline">
                    <CheckCircle2 className="size-3.5 text-[var(--bf-g)] shrink-0" />
                    <span className="font-bold truncate">{t.title}</span>
                  </Link>
                ))}
              </div>
            )}
            <Dialog open={showAll} onOpenChange={setShowAll}>
              <DialogContent className="sm:max-w-lg">
                <DialogTitle>Tiến độ chuẩn bị hồ sơ</DialogTitle>
                <div className="max-h-[60vh] overflow-y-auto">
                  {progActive.map(progressRow)}
                  {progSubmitted.length > 0 && (
                    <>
                      <p className="text-[11px] font-semibold text-[var(--bf-ink3)] mt-3 mb-1">Đã nộp</p>
                      {progSubmitted.map(t => (
                        <Link key={t.id} href={`/tenders/${t.id}`} className="flex items-center gap-2 py-1.5 text-[12px] hover:underline">
                          <CheckCircle2 className="size-3.5 text-[var(--bf-g)] shrink-0" />
                          <span className="font-bold truncate">{t.title}</span>
                        </Link>
                      ))}
                    </>
                  )}
                </div>
              </DialogContent>
            </Dialog>
          </>
        )
      )}
    </div>
  );
}

export function AnalyzedCard({ state, analyzed, total, notAnalyzed }: {
  state: LoadState;
  analyzed: number;
  total: number;
  notAnalyzed: { id: string; title: string; reason: string; failed: boolean }[];
}) {
  return (
    <div className={CARD_CLS}>
      <h2 className={TITLE_CLS}>Tỷ lệ hồ sơ được phân tích</h2>
      {state !== "ready" ? <Pending state={state} /> : (
        <>
          <div className="flex items-center gap-5">
            <Ring
              segments={[{ label: "Đã phân tích", value: analyzed, color: "var(--bf-g)" }]}
              total={total}
              center={total > 0 ? `${Math.round((analyzed / total) * 100)}%` : "—"}
              label={`Đã phân tích ${analyzed} trên ${total} gói`}
            />
            <p className="text-[13px] font-medium">
              <strong>{analyzed}/{total}</strong> gói đã được AI phân tích
            </p>
          </div>
          {notAnalyzed.length > 0 && (
            <div className="border-t border-[var(--bf-line)] pt-3">
              <p className={`${MUTED_CLS} mb-2`}>{notAnalyzed.length} gói chưa được phân tích</p>
              <ul className="flex flex-col gap-2 max-h-[180px] overflow-y-auto">
                {notAnalyzed.map((t) => (
                  <li key={t.id}>
                    <Link href={`/tenders/${t.id}`} className="block text-[12.5px] hover:underline">
                      <span className="block font-bold truncate">{t.title}</span>
                      <span title={t.reason} className={`block font-medium truncate ${t.failed ? "text-[var(--bf-redt)]" : "text-[var(--bf-ink3)]"}`}>
                        {t.reason}
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
    </div>
  );
}

export interface TenderProgress {
  id: string;
  title: string;
  status: string;
  progress: number; // 0-100 activity completion
  done: number;
  total: number;
}

