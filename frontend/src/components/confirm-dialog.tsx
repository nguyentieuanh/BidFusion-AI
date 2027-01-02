"use client";

/** Popup xác nhận dùng chung, thay cho confirm() của trình duyệt. */
import type { ReactNode } from "react";
import { AlertTriangle } from "lucide-react";

export const DIALOG_SECONDARY =
  "px-4 py-2 rounded-full text-[13px] font-bold bg-[var(--bf-soft)] text-[var(--bf-ink2)] cursor-pointer";
export const DIALOG_PRIMARY =
  "inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-[13px] font-bold bg-[var(--bf-g)] text-white cursor-pointer disabled:opacity-50";

export function Modal({ title, children }: { title: string; children: ReactNode }) {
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

export function ConfirmDialog({ title, message, confirmLabel, onConfirm, onClose }: {
  title: string;
  message: string;
  confirmLabel: string;
  onConfirm: () => void;
  onClose: () => void;
}) {
  return (
    <Modal title={title}>
      <p className="text-[13px] font-medium text-[var(--bf-ink2)]">{message}</p>
      <div className="flex justify-end gap-2">
        <button type="button" onClick={onClose} className={DIALOG_SECONDARY}>Huỷ</button>
        <button
          type="button"
          onClick={() => {
            onClose();
            onConfirm();
          }}
          className={DIALOG_PRIMARY}
        >
          {confirmLabel}
        </button>
      </div>
    </Modal>
  );
}
