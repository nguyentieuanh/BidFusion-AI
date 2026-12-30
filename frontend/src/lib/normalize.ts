/**
 * Text normalization — tránh so sánh tuyệt đối.
 * Tất cả comparisons status, conclusion, search phải qua đây.
 */

export function normalize(text: string | null | undefined): string {
  if (!text) return "";
  return text.trim().toLowerCase().normalize("NFC");
}

/** Remove Vietnamese diacritics for fuzzy comparison */
export function removeDiacritics(text: string): string {
  return text
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D");
}

/** Compare two strings case + diacritics insensitively */
export function fuzzyEquals(a: string | null | undefined, b: string): boolean {
  const na = removeDiacritics(normalize(a));
  const nb = removeDiacritics(normalize(b));
  return na === nb;
}

/** Check if haystack contains needle (case + diacritics insensitive) */
export function fuzzyContains(haystack: string | null | undefined, needle: string): boolean {
  if (!haystack) return false;
  const h = removeDiacritics(normalize(haystack));
  const n = removeDiacritics(normalize(needle));
  return h.includes(n);
}

// --- Status helpers ---

export function statusEq(status: string | null | undefined, target: string): boolean {
  return normalize(status) === normalize(target);
}

export function statusIn(status: string | null | undefined, targets: string[]): boolean {
  const n = normalize(status);
  return targets.some(t => normalize(t) === n);
}

export function isAnalyzing(status: string | null | undefined): boolean {
  return statusEq(status, "analyzing");
}

export function isAnalyzed(status: string | null | undefined): boolean {
  return statusEq(status, "analyzed");
}

export function isOpen(status: string | null | undefined): boolean {
  return statusEq(status, "open");
}

// --- Conclusion helpers ---

export function isPass(conclusion: string | null | undefined): boolean {
  const c = normalize(conclusion);
  const ca = removeDiacritics(c);
  return c === "đạt" || ca === "dat";
}

export function isFail(conclusion: string | null | undefined): boolean {
  const c = normalize(conclusion);
  return c.includes("không đạt") || removeDiacritics(c).includes("khong dat");
}

export function isInsufficient(conclusion: string | null | undefined): boolean {
  const c = normalize(conclusion);
  return c.includes("chưa đủ") || removeDiacritics(c).includes("chua du");
}

/** Get conclusion display class */
export function conclusionCls(conclusion: string | null | undefined): string {
  if (isPass(conclusion)) return "bg-[var(--bf-g2)] text-[var(--bf-gd)]";
  if (isFail(conclusion)) return "bg-[var(--bf-redbg)] text-[var(--bf-redt)]";
  if (isInsufficient(conclusion)) return "bg-[var(--bf-ambg)] text-[var(--bf-amt)]";
  return "bg-[var(--bf-n1)] text-[var(--bf-n1t)]";
}

/** Get status display class */
export function statusCls(status: string | null | undefined): string {
  const s = normalize(status);
  if (s === "open") return "bg-[var(--bf-g2)] text-[var(--bf-gd)]";
  if (s === "analyzing") return "bg-[var(--bf-vibg)] text-[var(--bf-vit)]";
  if (s === "analyzed") return "bg-[var(--bf-g2)] text-[var(--bf-gd)]";
  if (s === "draft") return "bg-[var(--bf-n1)] text-[var(--bf-n1t)]";
  return "bg-[var(--bf-n1)] text-[var(--bf-n1t)]";
}

/** Get status display label */
export function statusLabel(status: string | null | undefined): string {
  const s = normalize(status);
  const map: Record<string, string> = {
    open: "Đang mở", draft: "Nháp", analyzing: "Đang phân tích",
    analyzed: "Đã phân tích", matched: "Đã matching",
    bid: "Tham gia", no_bid: "Không tham gia",
    won: "Trúng thầu", lost: "Trượt thầu",
  };
  return map[s] || status || "";
}
