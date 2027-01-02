"use client";

/**
 * Chọn nhiều lĩnh vực theo Hệ thống ngành kinh tế Việt Nam (Quyết định 36/2025/QĐ-TTg).
 * Lưu tên ngành; giá trị cũ ngoài danh mục vẫn giữ cho tới khi người dùng bỏ.
 */
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Check, X } from "lucide-react";

import { fold } from "@/components/list-controls";

type Industry = [code: string, name: string];

export function IndustryPicker({ value, onChange }: { value: string[]; onChange: (value: string[]) => void }) {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const { data: industries = [] } = useQuery<Industry[]>({
    queryKey: ["vsic-2025"],
    queryFn: async () => (await import("@/lib/vsic-2025.json")).default as Industry[],
    staleTime: Infinity,
  });

  const needle = fold(query.trim());
  const matches = needle ? industries.filter(([code, name]) => fold(`${code} ${name}`).includes(needle)) : industries;
  const toggle = (name: string) => {
    onChange(value.includes(name) ? value.filter((v) => v !== name) : [...value, name]);
    setQuery("");
  };

  return (
    <div
      className="relative"
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) setOpen(false);
      }}
    >
      {value.length > 0 && (
        <div className="flex flex-wrap gap-1 mb-1.5">
          {value.map((name) => (
            <span key={name} className="inline-flex items-center gap-1 rounded-full pl-[11px] pr-1.5 py-[3px] text-[12.5px] font-bold bg-[var(--bf-g2)] text-[var(--bf-gd)]">
              {name}
              <button type="button" aria-label={`Bỏ ${name}`} onClick={() => toggle(name)} className="cursor-pointer">
                <X className="size-3" />
              </button>
            </span>
          ))}
        </div>
      )}
      <input
        role="combobox"
        aria-expanded={open}
        aria-label="Lĩnh vực"
        className="w-full min-h-[40px] rounded-[12px] bg-[var(--bf-soft)] border-[1.5px] border-transparent px-3 py-2 font-medium outline-none focus:border-[var(--bf-ink)]"
        placeholder="Gõ tên hoặc mã ngành để tìm..."
        value={query}
        required={value.length === 0}
        onFocus={() => setOpen(true)}
        onClick={() => setOpen(true)}
        onChange={(e) => {
          setQuery(e.target.value);
          setOpen(true);
        }}
        onKeyDown={(e) => {
          // Enter chọn kết quả đầu tiên thay vì gửi form
          if (e.key === "Enter") {
            e.preventDefault();
            if (needle && matches[0]) toggle(matches[0][1]);
          }
          if (e.key === "Escape" && open) {
            e.stopPropagation();
            setOpen(false);
          }
        }}
      />
      {open && (
        <ul role="listbox" className="mt-1 max-h-[220px] overflow-y-auto rounded-[12px] bg-[var(--bf-card)] shadow-[inset_0_0_0_1.3px_var(--bf-n2)] p-1">
          {matches.map(([code, name]) => (
            <li key={code} role="option" aria-selected={value.includes(name)}>
              <button
                type="button"
                onClick={() => toggle(name)}
                className="w-full flex items-start gap-2 text-left rounded-[10px] px-2 py-1.5 text-[12.5px] font-medium hover:bg-[var(--bf-soft)] cursor-pointer"
              >
                <span className="w-[46px] shrink-0 font-mono text-[var(--bf-ink3)]">{code}</span>
                <span className="flex-1">{name}</span>
                {value.includes(name) && <Check className="size-3.5 shrink-0 text-[var(--bf-g)]" />}
              </button>
            </li>
          ))}
          {matches.length === 0 && <li className="px-2 py-1.5 text-[12.5px] text-[var(--bf-ink3)]">Không có ngành phù hợp</li>}
        </ul>
      )}
    </div>
  );
}
