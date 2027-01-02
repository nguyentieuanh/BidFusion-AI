"use client";

/** Tìm kiếm và sắp xếp phía client cho danh sách. */
import { ChevronDown, Search } from "lucide-react";

export interface SortOption<T> {
  value: string;
  label: string;
  compare: (a: T, b: T) => number;
}

/** Bỏ dấu và chữ hoa để gõ "ha noi" vẫn tìm được "Hà Nội". */
const fold = (text: string): string =>
  text.normalize("NFD").replace(/\p{Diacritic}/gu, "").replace(/đ/gi, "d").toLowerCase();

export function arrange<T>(
  items: readonly T[],
  query: string,
  searchText: (item: T) => (string | number | null | undefined)[],
  sorts: readonly SortOption<T>[],
  sort: string,
): T[] {
  const needle = fold(query.trim());
  const found = needle ? items.filter((item) => fold(searchText(item).join(" ")).includes(needle)) : [...items];
  const option = sorts.find((s) => s.value === sort);
  return option ? found.sort(option.compare) : found;
}

export const byText = <T,>(pick: (item: T) => string | null) => (a: T, b: T): number =>
  (pick(a) ?? "").localeCompare(pick(b) ?? "", "vi");

/** Mục thiếu giá trị luôn nằm cuối, dù sắp tăng hay giảm. */
export const byValue = <T,>(pick: (item: T) => number | string | null, direction: "asc" | "desc") =>
  (a: T, b: T): number => {
    const x = pick(a);
    const y = pick(b);
    if (x === null || y === null) return x === y ? 0 : x === null ? 1 : -1;
    const order = x < y ? -1 : x > y ? 1 : 0;
    return direction === "asc" ? order : -order;
  };

export function SortSelect({ value, options, onChange }: {
  value: string;
  options: readonly { value: string; label: string }[];
  onChange: (value: string) => void;
}) {
  return (
    <div className="relative">
      <select
        aria-label="Sắp xếp"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className={`h-[42px] appearance-none rounded-full pl-[16px] pr-[38px] font-medium text-[13px] outline-none cursor-pointer border-[1.5px] bg-[var(--bf-soft)] focus:border-[var(--bf-ink)] ${value ? "border-[var(--bf-ink)]" : "border-transparent"}`}
      >
        <option value="">Sắp xếp: Mặc định</option>
        {options.map((o) => (
          <option key={o.value} value={o.value}>{o.label}</option>
        ))}
      </select>
      <ChevronDown aria-hidden className="pointer-events-none absolute right-[14px] top-1/2 -translate-y-1/2 size-[15px] text-[var(--bf-ink3)]" />
    </div>
  );
}

export function SearchBox({ value, placeholder, onChange }: {
  value: string;
  placeholder: string;
  onChange: (value: string) => void;
}) {
  return (
    <div className="max-w-[320px] min-w-[200px] flex items-center gap-2 bg-[var(--bf-soft)] rounded-full px-[14px] h-[42px] flex-1">
      <Search className="size-[18px] text-[var(--bf-ink3)] flex-shrink-0" />
      <input
        aria-label={placeholder}
        className="border-0 bg-transparent outline-none w-full font-medium text-[13px]"
        placeholder={placeholder}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
    </div>
  );
}
