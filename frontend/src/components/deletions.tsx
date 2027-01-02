"use client";

/** Xoá mềm / khôi phục tiêu chí và việc cần làm của gói thầu. */
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, ChevronDown, ChevronUp, Loader2, RotateCcw, Trash2 } from "lucide-react";

import apiClient from "@/lib/api-client";

export interface Deletion {
  id: string;
  requirement_id: string | null;
  activity_id: string | null;
  label: string;
  reason: string;
  deleted_by_name: string;
  created_at: string;
  restored_at: string | null;
  restored_by_name: string | null;
  superseded_at: string | null;
}

export type DeletionTarget =
  | { kind: "requirement"; requirementId: string }
  | { kind: "activity"; activityId: string; title: string };

export const isActiveDeletion = (d: Deletion): boolean => !d.restored_at && !d.superseded_at;

export function useDeletions(tenderId: string) {
  return useQuery<Deletion[]>({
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
        Các yêu cầu sẽ được bóc tách mới. Những nội dung bạn đã xoá có thể xuất hiện trở lại. Lịch sử xoá vẫn được giữ.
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

const formatTime = (value: string) => new Date(value).toLocaleString("vi-VN");

export function DeletedSection({ tenderId, deletions, canRestore }: { tenderId: string; deletions: Deletion[]; canRestore: boolean }) {
  const [open, setOpen] = useState(false);
  const refresh = useRefreshTender(tenderId);
  const restore = useMutation({
    mutationFn: async (id: string) => apiClient.post(`/tenders/${tenderId}/deletions/${id}/restore`),
    onSuccess: refresh,
  });
  if (deletions.length === 0) return null;

  const active = deletions.filter(isActiveDeletion);
  const past = deletions.filter((d) => !isActiveDeletion(d));
  return (
    <div className="mt-[14px] bg-[var(--bf-card)] rounded-[22px] p-5">
      <button type="button" onClick={() => setOpen(!open)} className="w-full flex items-center gap-2 cursor-pointer">
        <Trash2 className="size-4 text-[var(--bf-ink3)]" />
        <span className="text-[13px] font-bold tracking-wide flex-1 text-left">ĐÃ XOÁ ({active.length})</span>
        {open ? <ChevronUp className="size-4" /> : <ChevronDown className="size-4" />}
      </button>
      {open && (
        <div className="space-y-2 mt-[14px]">
          {restore.isError && <p role="alert" className="text-[12px] font-semibold text-[var(--bf-redt)]">{errorMessage(restore.error)}</p>}
          {[...active, ...past].map((d) => (
            <div key={d.id} className={`rounded-[14px] bg-[var(--bf-soft)] p-3 text-[12px] font-medium ${isActiveDeletion(d) ? "" : "opacity-60"}`}>
              <div className="flex items-start gap-2">
                <p className="flex-1 min-w-0 line-clamp-2">{d.label}</p>
                {canRestore && isActiveDeletion(d) && (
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
              <p className="text-[var(--bf-ink2)] mt-1">Lý do: {d.reason}</p>
              <p className="text-[11px] text-[var(--bf-ink3)] mt-0.5">
                {d.deleted_by_name} xoá lúc {formatTime(d.created_at)}
                {d.restored_at && ` · ${d.restored_by_name} khôi phục lúc ${formatTime(d.restored_at)}`}
                {d.superseded_at && " · Hết hiệu lực do phân tích lại"}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
