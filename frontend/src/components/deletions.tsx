"use client";

/** Xoá mềm / khôi phục tiêu chí và việc cần làm của gói thầu. */
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, ChevronDown, ChevronUp, Loader2, RotateCcw, Trash2 } from "lucide-react";

import apiClient from "@/lib/api-client";

export interface Deletion<TRequirement = unknown, TMatching = unknown, TActivity = unknown> {
  id: string;
  requirement_id: string | null;
  activity_id: string | null;
  label: string;
  reason: string;
  deleted_by_name: string;
  created_at: string;
  requirement: TRequirement | null;
  matching: TMatching | null;
  activities: TActivity[];
}

export type DeletionTarget =
  | { kind: "requirement"; requirementId: string }
  | { kind: "activity"; activityId: string; title: string };

export function useDeletions<TRequirement, TMatching, TActivity>(tenderId: string) {
  return useQuery<Deletion<TRequirement, TMatching, TActivity>[]>({
    queryKey: ["tender-deletions", tenderId],
    queryFn: async () => (await apiClient.get(`/tenders/${tenderId}/deletions`)).data,
  });
}

function useRefreshTender(tenderId: string) {
  const queryClient = useQueryClient();
  return () =>
    Promise.all(
      ["tender", "tender-analysis", "tender-deletions", "tender-activities", "tender-activities-progress"].map(
        (key) => queryClient.invalidateQueries({ queryKey: [key, tenderId] }),
      ),
    );
}

const errorMessage = (error: unknown): string => {
  const detail = (error as { response?: { data?: { detail?: unknown } } }).response?.data?.detail;
  return typeof detail === "string" ? detail : "Không thực hiện được. Vui lòng thử lại.";
};

export function DeleteButton({ onClick, className = "" }: { onClick: () => void; className?: string }) {
  return (
    <button
      type="button"
      onClick={(e) => {
        e.stopPropagation();
        onClick();
      }}
      title="Xoá"
      aria-label="Xoá"
      className={`shrink-0 p-1 rounded-full text-[var(--bf-ink3)] hover:text-[var(--bf-redt)] hover:bg-[var(--bf-redbg)] transition-colors cursor-pointer ${className}`}
    >
      <Trash2 className="size-3.5" />
    </button>
  );
}

function Modal({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div role="dialog" aria-modal="true" aria-label={title} className="bg-[var(--bf-card)] rounded-[22px] p-6 w-full max-w-[460px] shadow-2xl space-y-3">
        <h3 className="text-[17px] font-bold flex items-center gap-2">
          <AlertTriangle className="size-5 text-[var(--bf-amt)]" />
          {title}
        </h3>
        {children}
      </div>
    </div>
  );
}

const SECONDARY = "px-4 py-2 rounded-full text-[13px] font-bold bg-[var(--bf-soft)] text-[var(--bf-ink2)] cursor-pointer";
const PRIMARY = "inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-[13px] font-bold bg-[var(--bf-g)] text-white cursor-pointer disabled:opacity-50";

export function DeleteDialog({ tenderId, target, onClose }: { tenderId: string; target: DeletionTarget; onClose: () => void }) {
  const [reason, setReason] = useState("");
  const refresh = useRefreshTender(tenderId);
  const mutation = useMutation({
    mutationFn: async () => {
      const body =
        target.kind === "requirement" ? { requirement_id: target.requirementId } : { activity_id: target.activityId };
      await apiClient.post(`/tenders/${tenderId}/deletions`, { ...body, reason: reason.trim() });
    },
    onSuccess: async () => {
      await refresh();
      onClose();
    },
  });

  const name = target.kind === "requirement" ? target.requirementId : `công việc "${target.title}"`;
  return (
    <Modal title={`Xoá ${name}?`}>
      <p className="text-[13px] font-medium text-[var(--bf-ink2)]">
        {target.kind === "requirement"
          ? "Tiêu chí và việc cần làm liên quan sẽ bị ẩn ở cả 3 tab: Bóc tách AI, Đối chiếu, Việc cần làm. Có thể khôi phục lại."
          : "Công việc này sẽ bị ẩn khỏi tab Việc cần làm. Có thể khôi phục lại."}
      </p>
      <label className="block text-[12.5px] font-semibold">
        Lý do xoá <span className="text-[var(--bf-redt)]">*</span>
        <textarea
          value={reason}
          onChange={(e) => setReason(e.target.value)}
          rows={3}
          maxLength={1000}
          autoFocus
          className="mt-1 w-full rounded-[12px] bg-[var(--bf-soft)] px-3 py-2 text-[13px] font-medium outline-none focus:ring-2 focus:ring-[var(--bf-g)] resize-none"
        />
      </label>
      {mutation.isError && <p role="alert" className="text-[12px] font-semibold text-[var(--bf-redt)]">{errorMessage(mutation.error)}</p>}
      <div className="flex justify-end gap-2">
        <button type="button" onClick={onClose} className={SECONDARY}>Huỷ</button>
        <button type="button" onClick={() => mutation.mutate()} disabled={!reason.trim() || mutation.isPending} className={PRIMARY}>
          {mutation.isPending && <Loader2 className="size-3.5 animate-spin" />}
          Xoá
        </button>
      </div>
    </Modal>
  );
}

export function ReanalyzeDialog({ onConfirm, onClose }: { onConfirm: () => void; onClose: () => void }) {
  return (
    <Modal title="Bóc tách lại từ đầu?">
      <p className="text-[13px] font-medium text-[var(--bf-ink2)]">
        Các yêu cầu sẽ được bóc tách mới. Những nội dung bạn đã xoá có thể xuất hiện trở lại.
      </p>
      <div className="flex justify-end gap-2">
        <button type="button" onClick={onClose} className={SECONDARY}>Huỷ</button>
        <button
          type="button"
          onClick={() => {
            onClose();
            onConfirm();
          }}
          className={PRIMARY}
        >
          Tiếp tục
        </button>
      </div>
    </Modal>
  );
}

export function DeletedSection<T extends Deletion>({
  tenderId, deletions, canRestore, renderContent,
}: {
  tenderId: string;
  deletions: T[];
  canRestore: boolean;
  renderContent: (deletion: T) => React.ReactNode;
}) {
  const [open, setOpen] = useState(true);
  const refresh = useRefreshTender(tenderId);
  const restore = useMutation({
    mutationFn: async (id: string) => apiClient.post(`/tenders/${tenderId}/deletions/${id}/restore`),
    onSuccess: refresh,
  });
  if (deletions.length === 0) return null;

  return (
    <div className="mt-[14px] bg-[var(--bf-card)] rounded-[22px] p-5">
      <button type="button" onClick={() => setOpen(!open)} className="w-full flex items-center gap-2 cursor-pointer">
        <Trash2 className="size-4 text-[var(--bf-ink3)]" />
        <span className="text-[13px] font-bold tracking-wide flex-1 text-left">ĐÃ XOÁ ({deletions.length})</span>
        {open ? <ChevronUp className="size-4" /> : <ChevronDown className="size-4" />}
      </button>
      {open && (
        <div className="space-y-3 mt-[14px]">
          {restore.isError && <p role="alert" className="text-[12px] font-semibold text-[var(--bf-redt)]">{errorMessage(restore.error)}</p>}
          {deletions.map((d) => (
            <div key={d.id} className="rounded-[14px] bg-[var(--bf-soft)] p-3 space-y-2">
              {renderContent(d)}
              <div className="flex items-end gap-2 border-t border-[var(--bf-line)] pt-2">
                <div className="flex-1 min-w-0 text-[12px] font-medium">
                  <p className="text-[var(--bf-ink2)]">Lý do xoá: {d.reason}</p>
                  <p className="text-[11px] text-[var(--bf-ink3)] mt-0.5">
                    {d.deleted_by_name} xoá lúc {new Date(d.created_at).toLocaleString("vi-VN")}
                  </p>
                </div>
                {canRestore && (
                  <button
                    type="button"
                    onClick={() => restore.mutate(d.id)}
                    disabled={restore.isPending}
                    className="shrink-0 inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11.5px] font-bold bg-[var(--bf-g2)] text-[var(--bf-gd)] cursor-pointer disabled:opacity-50"
                  >
                    <RotateCcw className="size-3" />
                    Khôi phục
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
