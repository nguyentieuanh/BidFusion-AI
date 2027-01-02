"use client";

/** Ô chọn một giá trị, danh sách xổ xuống do ứng dụng tự vẽ thay cho <select> của trình duyệt. */
import { Select } from "@base-ui/react/select";
import { Check, ChevronDown } from "lucide-react";
import { cn } from "cn";

export interface SelectOption<V extends string> {
  value: V;
  label: string;
}

export function SelectMenu<V extends string>({ value, options, onChange, ariaLabel, className }: {
  value: V;
  options: readonly SelectOption<V>[];
  onChange: (value: V) => void;
  ariaLabel?: string;
  /** Kiểu của nút bấm: kích thước, nền, cỡ chữ. */
  className?: string;
}) {
  const current = options.find((o) => o.value === value);
  return (
    <Select.Root
      value={value}
      onValueChange={(next) => {
        if (next !== null) onChange(next as V);
      }}
    >
      <Select.Trigger
        aria-label={ariaLabel}
        className={cn(
          "group inline-flex items-center justify-between gap-2 h-[42px] rounded-full pl-4 pr-3 bg-[var(--bf-soft)] border-[1.5px] border-transparent text-[13px] font-medium text-left outline-none cursor-pointer transition-colors hover:border-[var(--bf-n2)] focus-visible:border-[var(--bf-g)] data-[popup-open]:border-[var(--bf-g)] data-[popup-open]:bg-[var(--bf-card)]",
          className,
        )}
      >
        <span className="truncate">{current?.label ?? value}</span>
        <ChevronDown aria-hidden className="size-[15px] shrink-0 text-[var(--bf-ink3)] transition-transform duration-200 group-data-[popup-open]:rotate-180" />
      </Select.Trigger>
      <Select.Portal>
        <Select.Positioner sideOffset={6} align="start" alignItemWithTrigger={false} className="z-[60] outline-none">
          <Select.Popup className="min-w-[var(--anchor-width)] max-w-[360px] max-h-[min(320px,var(--available-height))] overflow-y-auto rounded-[16px] bg-[var(--bf-card)] p-1.5 border border-[var(--bf-line)] shadow-[0_12px_36px_rgba(0,0,0,.14)] outline-none origin-[var(--transform-origin)] transition-[transform,opacity] duration-150 data-[starting-style]:scale-95 data-[starting-style]:opacity-0 data-[ending-style]:scale-95 data-[ending-style]:opacity-0">
            {options.map((o) => (
              <Select.Item
                key={o.value}
                value={o.value}
                className="flex items-center justify-between gap-3 rounded-[10px] px-3 py-2 text-[13px] font-medium text-[var(--bf-ink2)] outline-none cursor-pointer select-none data-[highlighted]:bg-[var(--bf-soft)] data-[highlighted]:text-[var(--bf-ink)] data-[selected]:bg-[var(--bf-g2)] data-[selected]:text-[var(--bf-gd)] data-[selected]:font-bold"
              >
                <Select.ItemText>{o.label}</Select.ItemText>
                <Select.ItemIndicator>
                  <Check className="size-[14px] shrink-0" />
                </Select.ItemIndicator>
              </Select.Item>
            ))}
          </Select.Popup>
        </Select.Positioner>
      </Select.Portal>
    </Select.Root>
  );
}
