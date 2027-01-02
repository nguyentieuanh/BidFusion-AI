"use client";

/** Tìm kiếm và sắp xếp phía client cho danh sách. */
import { ChevronDown, Search } from "lucide-react";

export interface SortOption<T> {
  value: string;
  label: string;
  compare: (a: T, b: T) => number;
}

/** Bỏ dấu và chữ hoa để gõ "ha noi" vẫn tìm được "Hà Nội". */
export const fold = (text: string): string =>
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

export interface FilterOption<T> {
  value: string;
  label: string;
  match: (item: T) => boolean;
}

export interface FilterDef<T> {
  key: string;
  label: string;
  options: (items: readonly T[]) => FilterOption<T>[];
}

export type FilterValues = Record<string, string>;

/** Lựa chọn lấy từ chính dữ liệu đang có. */
export const distinct = <T,>(pick: (item: T) => string | null, label: (value: string) => string = (v) => v) =>
  (items: readonly T[]): FilterOption<T>[] =>
    Array.from(new Set(items.map(pick).filter((v): v is string => !!v)))
      .sort((a, b) => a.localeCompare(b, "vi"))
      .map((value) => ({ value, label: label(value), match: (item) => pick(item) === value }));

/** Khoảng [min, max) trên một trường số. */
export const ranges = <T,>(pick: (item: T) => number | null, buckets: [label: string, min: number, max: number][]) =>
  (): FilterOption<T>[] =>
    buckets.map(([label, min, max], index) => ({
      value: String(index),
      label,
      match: (item) => {
        const v = pick(item);
        return v !== null && v >= min && v < max;
      },
    }));

export function applyFilters<T>(items: readonly T[], filters: readonly FilterDef<T>[], values: FilterValues): T[] {
  const active = filters.flatMap((f) => f.options(items).filter((o) => o.value === values[f.key]));
  return items.filter((item) => active.every((o) => o.match(item)));
}

export function FilterSelect({ label, value, options, onChange }: {
  label: string;
  value: string;
  options: readonly { value: string; label: string }[];
  onChange: (value: string) => void;
}) {
  return (
    <div className="relative">
      <select
        aria-label={label}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className={`h-[42px] max-w-[260px] appearance-none rounded-full pl-[16px] pr-[38px] font-medium text-[13px] outline-none cursor-pointer border-[1.5px] bg-[var(--bf-soft)] focus:border-[var(--bf-ink)] ${value ? "border-[var(--bf-ink)]" : "border-transparent"}`}
      >
        <option value="">{label}: Tất cả</option>
        {options.map((o) => (
          <option key={o.value} value={o.value}>{o.label}</option>
        ))}
      </select>
      <ChevronDown aria-hidden className="pointer-events-none absolute right-[14px] top-1/2 -translate-y-1/2 size-[15px] text-[var(--bf-ink3)]" />
    </div>
  );
}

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
    <div className="w-[260px] flex items-center gap-2 bg-[var(--bf-soft)] rounded-full px-[14px] h-[42px]">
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
