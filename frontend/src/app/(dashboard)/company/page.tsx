"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useAuth } from "@/hooks/use-auth";
import apiClient from "@/lib/api-client";
import {
  Building2,
  FileText,
  Users,
  DollarSign,
  Award,
  Handshake,
  Wrench,
  Loader2,
  History,
  ArrowUpCircle,
  FileUp,
  Plus,
  RefreshCw,
  Pencil,
  Sparkles,
  Check,
  X,
  Eye,
  ChevronDown,
  ChevronUp,
} from "lucide-react";
import type { CapabilitySuggestion } from "@/lib/types";
import { CapabilityDialog, CompanyDialog, BUTTON_PRIMARY, CAPABILITY, CapabilityActions, type CapabilityKind } from "@/components/capability";
import { Paginated } from "@/components/paginated";
import {
  applyFilters, arrange, byText, byValue, distinct, FilterSelect, ranges, SearchBox, SortSelect,
  type FilterDef, type FilterValues, type SortOption,
} from "@/components/list-controls";

interface CompanyCapability {
  company: {
    id: string;
    name: string;
    short_name: string | null;
    tax_code: string | null;
    address: string | null;
    representative: string | null;
    representative_title: string | null;
    charter_capital: number | null;
    industry: string[] | null;
    parent_company: string | null;
    website: string | null;
  };
  contracts: Array<{
    id: string;
    contract_name: string;
    contract_number: string | null;
    client_name: string | null;
    contract_value: number | null;
    signed_date: string | null;
    completion_date: string | null;
    status: string | null;
  }>;
  personnel: Array<{
    id: string;
    full_name: string;
    position: string | null;
    certifications: string[] | null;
    years_experience: number | null;
    education: string | null;
    availability: string | null;
  }>;
  financials: Array<{
    id: string;
    year: number;
    revenue: number | null;
    equity: number | null;
    total_assets: number | null;
    audited: boolean | null;
    auditor: string | null;
  }>;
  certifications: Array<{
    id: string;
    cert_name: string;
    issuer: string | null;
    expiry_date: string | null;
    scope: string | null;
    status: string | null;
  }>;
  partners: Array<{
    id: string;
    partner_name: string;
    partnership_type: string | null;
    capability: string | null;
    cooperation_since: string | null;
  }>;
  equipment: Array<{
    id: string;
    equipment_name: string;
    quantity: number | null;
    status_label: string | null;
    description: string | null;
  }>;
}

interface CapabilityEvent {
  id: string;
  company_id: string;
  event_type: string;
  category: string | null;
  description: string;
  source: string;
  source_tender_id: string | null;
  source_activity_id: string | null;
  evidence_summary: {
    file_name?: string | null;
    evidence_text?: string | null;
    completion_type?: string | null;
  } | null;
  reevaluation_result: {
    tenders_checked?: number;
    requirements_reevaluated?: number;
    upgraded?: number;
    details?: Array<{
      tender_id: string;
      title: string;
      upgraded: number;
      changes: Array<{
        requirement_id: string;
        raw_text: string;
        old_conclusion: string;
        new_conclusion: string;
      }>;
    }>;
  } | null;
  created_at: string;
}

function fmt(val: number | null): string {
  if (!val) return "\u2014";
  if (val >= 1e12) return `${(val / 1e12).toFixed(1)} nghìn tỷ`;
  if (val >= 1e9) return `${(val / 1e9).toFixed(1)} tỷ`;
  if (val >= 1e6) return `${(val / 1e6).toFixed(0)} triệu`;
  return val.toLocaleString("vi-VN");
}

function statusTag(status: string | null, type: "good" | "warn" | "neutral" = "good") {
  const cls = {
    good: "bg-[var(--bf-g2)] text-[var(--bf-gd)]",
    warn: "bg-[var(--bf-ambg)] text-[var(--bf-amt)]",
    neutral: "bg-[var(--bf-n1)] text-[var(--bf-n1t)]",
  }[type];
  return (
    <span className={`inline-flex items-center text-[12.5px] font-bold rounded-full px-[11px] py-[3px] whitespace-nowrap ${cls}`}>
      {status || "\u2014"}
    </span>
  );
}

const tabs = [
  { key: "contracts", label: "HĐ tương tự", icon: <FileText className="size-3.5" /> },
  { key: "personnel", label: "Nhân sự", icon: <Users className="size-3.5" /> },
  { key: "financials", label: "Tài chính", icon: <DollarSign className="size-3.5" /> },
  { key: "certifications", label: "Chứng chỉ", icon: <Award className="size-3.5" /> },
  { key: "partners", label: "Đối tác", icon: <Handshake className="size-3.5" /> },
  { key: "equipment", label: "Thiết bị", icon: <Wrench className="size-3.5" /> },
  { key: "suggestions", label: "Đề xuất AI", icon: <Sparkles className="size-3.5" /> },
  { key: "changelog", label: "Cập nhật & Đánh giá", icon: <History className="size-3.5" /> },
];

type Row<K extends CapabilityKind> = CompanyCapability[K][number];

const SORTS: { [K in CapabilityKind]: SortOption<Row<K>>[] } = {
  contracts: [
    { value: "newest", label: "Hoàn thành mới nhất", compare: byValue((c) => c.completion_date, "desc") },
    { value: "oldest", label: "Hoàn thành cũ nhất", compare: byValue((c) => c.completion_date, "asc") },
    { value: "value-desc", label: "Giá trị cao nhất", compare: byValue((c) => c.contract_value, "desc") },
    { value: "value-asc", label: "Giá trị thấp nhất", compare: byValue((c) => c.contract_value, "asc") },
    { value: "name", label: "Tên A → Z", compare: byText((c) => c.contract_name) },
  ],
  personnel: [
    { value: "name", label: "Họ tên A → Z", compare: byText((p) => p.full_name) },
    { value: "exp-desc", label: "Kinh nghiệm nhiều nhất", compare: byValue((p) => p.years_experience, "desc") },
    { value: "exp-asc", label: "Kinh nghiệm ít nhất", compare: byValue((p) => p.years_experience, "asc") },
  ],
  financials: [
    { value: "year-desc", label: "Năm mới nhất", compare: byValue((f) => f.year, "desc") },
    { value: "year-asc", label: "Năm cũ nhất", compare: byValue((f) => f.year, "asc") },
    { value: "revenue-desc", label: "Doanh thu cao nhất", compare: byValue((f) => f.revenue, "desc") },
  ],
  certifications: [
    { value: "name", label: "Tên A → Z", compare: byText((c) => c.cert_name) },
    { value: "expiry", label: "Sắp hết hạn trước", compare: byValue((c) => c.expiry_date, "asc") },
  ],
  partners: [
    { value: "name", label: "Tên A → Z", compare: byText((p) => p.partner_name) },
    { value: "since", label: "Hợp tác lâu nhất", compare: byValue((p) => p.cooperation_since, "asc") },
  ],
  equipment: [
    { value: "name", label: "Tên A → Z", compare: byText((e) => e.equipment_name) },
    { value: "quantity", label: "Số lượng nhiều nhất", compare: byValue((e) => e.quantity, "desc") },
  ],
};

const BILLION = 1_000_000_000;
const DAY_MS = 86_400_000;

const AVAILABILITY_LABEL: Record<string, string> = { available: "Sẵn sàng", busy: "Đang bận" };
const CONTRACT_STATUS_LABEL: Record<string, string> = { completed: "Đã nghiệm thu", in_progress: "Đang thực hiện" };
const CERT_STATUS_LABEL: Record<string, string> = { valid: "Còn hiệu lực", expired: "Hết hạn" };

const daysLeft = (date: string): number => (new Date(date).getTime() - Date.now()) / DAY_MS;

const FILTERS: { [K in CapabilityKind]: FilterDef<Row<K>>[] } = {
  contracts: [
    { key: "status", label: "Trạng thái", options: distinct((c) => c.status, (v) => CONTRACT_STATUS_LABEL[v] ?? v) },
    {
      key: "value",
      label: "Giá trị",
      options: ranges((c) => c.contract_value, [
        ["Dưới 1 tỷ", 0, BILLION],
        ["1 – dưới 5 tỷ", BILLION, 5 * BILLION],
        ["5 – dưới 10 tỷ", 5 * BILLION, 10 * BILLION],
        ["Từ 10 tỷ", 10 * BILLION, Infinity],
      ]),
    },
    { key: "year", label: "Năm hoàn thành", options: distinct((c) => c.completion_date?.slice(0, 4) ?? null) },
  ],
  personnel: [
    { key: "position", label: "Vị trí", options: distinct((p) => p.position) },
    {
      key: "experience",
      label: "Kinh nghiệm",
      options: ranges((p) => p.years_experience, [
        ["Dưới 3 năm", 0, 3],
        ["3 – dưới 5 năm", 3, 5],
        ["5 – dưới 10 năm", 5, 10],
        ["Từ 10 năm", 10, Infinity],
      ]),
    },
    { key: "availability", label: "Trạng thái", options: distinct((p) => p.availability, (v) => AVAILABILITY_LABEL[v] ?? v) },
  ],
  financials: [
    { key: "audited", label: "Kiểm toán", options: distinct((f) => (f.audited ? "Đã kiểm toán" : "Chưa kiểm toán")) },
    { key: "auditor", label: "Đơn vị", options: distinct((f) => f.auditor) },
  ],
  certifications: [
    { key: "status", label: "Hiệu lực", options: distinct((c) => c.status, (v) => CERT_STATUS_LABEL[v] ?? v) },
    {
      key: "expiry",
      label: "Thời hạn",
      options: () => [
        { value: "90d", label: "Hết hạn trong 90 ngày", match: (c) => !!c.expiry_date && daysLeft(c.expiry_date) >= 0 && daysLeft(c.expiry_date) <= 90 },
        { value: "later", label: "Còn trên 90 ngày", match: (c) => !!c.expiry_date && daysLeft(c.expiry_date) > 90 },
        { value: "past", label: "Đã quá hạn", match: (c) => !!c.expiry_date && daysLeft(c.expiry_date) < 0 },
      ],
    },
    { key: "issuer", label: "Tổ chức cấp", options: distinct((c) => c.issuer) },
  ],
  partners: [
    { key: "type", label: "Loại quan hệ", options: distinct((p) => p.partnership_type) },
    { key: "since", label: "Hợp tác từ", options: distinct((p) => p.cooperation_since?.slice(0, 4) ?? null) },
  ],
  equipment: [
    { key: "status", label: "Tình trạng", options: distinct((e) => e.status_label) },
    {
      key: "quantity",
      label: "Số lượng",
      options: ranges((e) => e.quantity, [
        ["1", 1, 2],
        ["2 – 5", 2, 6],
        ["6 – 20", 6, 21],
        ["Trên 20", 21, Infinity],
      ]),
    },
  ],
};

/** Lọc trước rồi tìm kiếm, sắp xếp. Lựa chọn của bộ lọc lấy từ toàn bộ dữ liệu của tab. */
function view<K extends CapabilityKind>(
  kind: K,
  items: Row<K>[],
  controls: { query: string; sort: string; filters: FilterValues },
  searchText: (item: Row<K>) => (string | number | null | undefined)[],
): Row<K>[] {
  const filtered = applyFilters<Row<K>>(items, FILTERS[kind], controls.filters);
  return arrange<Row<K>>(filtered, controls.query, searchText, SORTS[kind], controls.sort);
}

function CapabilityFilters<K extends CapabilityKind>({ kind, items, values, onChange }: {
  kind: K;
  items: Row<K>[];
  values: FilterValues;
  onChange: (values: FilterValues) => void;
}) {
  const filters: FilterDef<Row<K>>[] = FILTERS[kind];
  return (
    <>
      {filters.map((f) => (
        <FilterSelect
          key={f.key}
          label={f.label}
          value={values[f.key] ?? ""}
          options={f.options(items)}
          onChange={(value) => onChange({ ...values, [f.key]: value })}
        />
      ))}
    </>
  );
}

export default function CompanyPage() {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState("contracts");
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState("");
  const [filters, setFilters] = useState<FilterValues>({});
  const [adding, setAdding] = useState(false);
  const [editingCompany, setEditingCompany] = useState(false);

  const companiesQuery = useQuery<Array<{ id: string }>>({
    queryKey: ["companies"],
    queryFn: async () => (await apiClient.get("/companies")).data,
  });

  const companyId = companiesQuery.data?.[0]?.id;

  const capQuery = useQuery<CompanyCapability>({
    queryKey: ["company-capabilities", companyId],
    queryFn: async () => (await apiClient.get(`/companies/${companyId}/capabilities`)).data,
    enabled: !!companyId,
  });

  const eventsQuery = useQuery<CapabilityEvent[]>({
    queryKey: ["capability-events", companyId],
    queryFn: async () => (await apiClient.get(`/companies/${companyId}/capability-events`)).data,
    enabled: !!companyId,
  });

  const suggestionsQuery = useQuery<CapabilitySuggestion[]>({
    queryKey: ["capability-suggestions", companyId],
    queryFn: async () => (await apiClient.get(`/companies/${companyId}/suggestions`)).data,
    enabled: !!companyId,
  });

  const pendingCount = (suggestionsQuery.data || []).filter(s => s.status === "pending").length;

  if (companiesQuery.isLoading || capQuery.isLoading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Loader2 className="size-6 animate-spin text-[var(--bf-ink3)]" />
      </div>
    );
  }

  if (!capQuery.data) {
    return (
      <div className="text-center py-[44px] px-5">
        <div className="bf-orb mx-auto mb-4" />
        <h2 className="text-[17px] font-bold tracking-[-0.015em] mb-[6px]">Chưa có hồ sơ năng lực</h2>
        <p className="text-[var(--bf-ink2)] max-w-[46ch] mx-auto mb-[18px]">Vui lòng liên hệ quản trị viên.</p>
      </div>
    );
  }

  const { company, contracts, personnel, financials, certifications, partners, equipment } = capQuery.data;
  const controls = { query, sort, filters };
  const shown = {
    contracts: view("contracts", contracts, controls, (c) => [c.contract_name, c.contract_number, c.client_name]),
    personnel: view("personnel", personnel, controls, (p) => [p.full_name, p.position, p.education, ...(p.certifications ?? [])]),
    financials: view("financials", financials, controls, (f) => [f.year, f.auditor]),
    certifications: view("certifications", certifications, controls, (c) => [c.cert_name, c.issuer, c.scope]),
    partners: view("partners", partners, controls, (p) => [p.partner_name, p.partnership_type, p.capability]),
    equipment: view("equipment", equipment, controls, (e) => [e.equipment_name, e.status_label, e.description]),
  };
  const items = { contracts, personnel, financials, certifications, partners, equipment };
  const resetKey = query + sort + JSON.stringify(filters);

  return (
    <div className="flex flex-col gap-[14px]">
      <div className="flex items-end gap-[14px] flex-wrap">
        <div className="flex-1 min-w-[280px]">
          <h1>Hồ sơ năng lực</h1>
          <p className="text-[var(--bf-ink2)] font-medium text-[13px] mt-2">
            Thông tin doanh nghiệp và bằng chứng năng lực dùng để đối chiếu với hồ sơ mời thầu.
          </p>
        </div>
      </div>

      {/* Company header card */}
      <div className="bg-[var(--bf-card)] rounded-[22px] p-5">
        <div className="flex items-start gap-4">
          <div className="w-14 h-14 rounded-[16px] bg-[var(--bf-g2)] grid place-items-center flex-shrink-0">
            <Building2 className="size-7 text-[var(--bf-g)]" />
          </div>
          <div className="flex-1 min-w-0">
            <h2 className="text-[20px] font-bold tracking-[-0.02em]">{company.name}</h2>
            <div className="flex items-center gap-2 mt-1 flex-wrap">
              {company.short_name && (
                <span className="text-[12.5px] font-bold rounded-full px-[11px] py-[3px] bg-[var(--bf-n1)] text-[var(--bf-n1t)]">
                  {company.short_name}
                </span>
              )}
              {company.tax_code && (
                <span className="text-[12.5px] font-medium text-[var(--bf-ink3)]">MST: {company.tax_code}</span>
              )}
            </div>
          </div>
          <button
            type="button"
            onClick={() => setEditingCompany(true)}
            aria-label="Cập nhật thông tin doanh nghiệp"
            title="Cập nhật thông tin doanh nghiệp"
            className="size-[34px] shrink-0 rounded-full grid place-items-center text-[var(--bf-ink3)] hover:bg-[var(--bf-soft)] hover:text-[var(--bf-g)] cursor-pointer"
          >
            <Pencil className="size-4" />
          </button>
          <CompanyDialog open={editingCompany} onClose={() => setEditingCompany(false)} company={company} />
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 mt-5 pt-5 border-t border-[var(--bf-line)]">
          <div>
            <p className="text-[12.5px] font-semibold text-[var(--bf-ink3)]">Người đại diện</p>
            <p className="font-semibold mt-1">{company.representative || "\u2014"}</p>
            <p className="text-[12.5px] text-[var(--bf-ink3)] font-medium">{company.representative_title || ""}</p>
          </div>
          <div>
            <p className="text-[12.5px] font-semibold text-[var(--bf-ink3)]">Vốn điều lệ</p>
            <p className="font-semibold mt-1">{fmt(company.charter_capital)}</p>
          </div>
          <div>
            <p className="text-[12.5px] font-semibold text-[var(--bf-ink3)]">Công ty mẹ</p>
            <p className="font-semibold mt-1">{company.parent_company || "\u2014"}</p>
          </div>
          <div>
            <p className="text-[12.5px] font-semibold text-[var(--bf-ink3)]">Lĩnh vực</p>
            <div className="flex flex-wrap gap-1 mt-1">
              {(company.industry || []).map((i) => (
                <span key={i} className="text-[12.5px] font-bold rounded-full px-[11px] py-[3px] bg-[var(--bf-g2)] text-[var(--bf-gd)]">
                  {i}
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Capability tabs */}
      <div className="inline-flex flex-wrap self-start gap-[2px] bg-[var(--bf-card)] rounded-[22px] p-1 max-w-full">
        {tabs.map((tab) => {
          const count = {
            contracts: contracts.length,
            personnel: personnel.length,
            financials: financials.length,
            certifications: certifications.length,
            partners: partners.length,
            equipment: equipment.length,
            suggestions: suggestionsQuery.data?.length || 0,
            changelog: eventsQuery.data?.length || 0,
          }[tab.key] || 0;
          const isPendingSuggestions = tab.key === "suggestions" && pendingCount > 0;
          return (
            <button
              key={tab.key}
              onClick={() => {
                setActiveTab(tab.key);
                setQuery("");
                setSort("");
                setFilters({});
              }}
              className={`flex-shrink-0 whitespace-nowrap px-[10px] py-2 rounded-full font-semibold text-[13px] transition-all duration-200 flex items-center gap-1 ${
                activeTab === tab.key
                  ? "bg-[var(--bf-g)] text-white"
                  : isPendingSuggestions
                    ? "text-[var(--bf-amt)] bg-[var(--bf-ambg)]"
                    : "text-[var(--bf-ink2)] hover:bg-[var(--bf-inv)] hover:text-white"
              }`}
            >
              {tab.icon}
              {tab.label}
              {isPendingSuggestions ? (
                <span className="ml-0.5 text-[11px] font-bold bg-[var(--bf-amt)] text-white rounded-full min-w-[18px] px-1 text-center">
                  {pendingCount}
                </span>
              ) : (
                <span> ({count})</span>
              )}
            </button>
          );
        })}
      </div>

      {/* Tab content */}
      <div className="bg-[var(--bf-card)] rounded-[22px] p-5">
        {activeTab in CAPABILITY && (
          <header className="flex items-center gap-2 mb-[14px] flex-wrap">
            <CapabilityFilters
              kind={activeTab as CapabilityKind}
              items={items[activeTab as CapabilityKind]}
              values={filters}
              onChange={setFilters}
            />
            <SortSelect value={sort} options={SORTS[activeTab as CapabilityKind]} onChange={setSort} />
            {Object.values(filters).some(Boolean) && (
              <button
                type="button"
                onClick={() => setFilters({})}
                className="inline-flex items-center gap-1 h-[42px] px-2 font-bold text-[13px] text-[var(--bf-ink3)] hover:text-[var(--bf-ink)] cursor-pointer"
              >
                <X className="size-[14px]" />
                Xoá lọc
              </button>
            )}
            <div className="ml-auto flex items-center gap-2">
              <SearchBox value={query} placeholder="Tìm kiếm..." onChange={setQuery} />
              <button type="button" onClick={() => setAdding(true)} className={BUTTON_PRIMARY}>
                <Plus className="size-4" />
                Thêm {CAPABILITY[activeTab as CapabilityKind].label}
              </button>
            </div>
            <CapabilityDialog open={adding} onClose={() => setAdding(false)} companyId={company.id} kind={activeTab as CapabilityKind} />
          </header>
        )}

        {activeTab === "contracts" && (
          <Paginated items={shown.contracts} resetKey={resetKey}>
            {(rows) => (
              <div className="overflow-x-auto -mx-2">
                <table className="w-full border-collapse">
                  <thead>
                    <tr>
                      <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Tên hợp đồng</th>
                      <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Khách hàng</th>
                      <th className="text-right text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Giá trị</th>
                      <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Hoàn thành</th>
                      <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Trạng thái</th>
                      <th className="px-3 pb-[10px]"><span className="sr-only">Thao tác</span></th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((c) => (
                      <tr key={c.id} className="group">
                        <td className="cell-text px-3 py-[13px] border-t border-[var(--bf-line)] font-bold text-[13px] rounded-l-[12px] group-hover:bg-[var(--bf-soft)] transition-colors">
                          {c.contract_name}
                        </td>
                        <td className="cell-text px-3 py-[13px] border-t border-[var(--bf-line)] text-[13px] font-medium text-[var(--bf-ink2)] group-hover:bg-[var(--bf-soft)] transition-colors">
                          {c.client_name || "\u2014"}
                        </td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-right font-bold text-[13px] group-hover:bg-[var(--bf-soft)] transition-colors">
                          {fmt(c.contract_value)}
                        </td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-[13px] font-medium group-hover:bg-[var(--bf-soft)] transition-colors">
                          {c.completion_date || "\u2014"}
                        </td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] group-hover:bg-[var(--bf-soft)] transition-colors">
                          {statusTag(c.status || "completed", "good")}
                        </td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-right rounded-r-[12px] group-hover:bg-[var(--bf-soft)] transition-colors">
                          <CapabilityActions companyId={company.id} kind="contracts" id={c.id} name={String(c.contract_name)} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Paginated>
        )}

        {activeTab === "personnel" && (
          <Paginated items={shown.personnel} resetKey={resetKey}>
            {(rows) => (
              <div className="overflow-x-auto -mx-2">
                <table className="w-full border-collapse">
                  <thead>
                    <tr>
                      <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Họ tên</th>
                      <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Vị trí</th>
                      <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Chứng chỉ</th>
                      <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Kinh nghiệm</th>
                      <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Trạng thái</th>
                      <th className="px-3 pb-[10px]"><span className="sr-only">Thao tác</span></th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((p) => (
                      <tr key={p.id} className="group">
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] font-bold text-[13px] rounded-l-[12px] group-hover:bg-[var(--bf-soft)] transition-colors">
                          {p.full_name}
                        </td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-[13px] font-medium group-hover:bg-[var(--bf-soft)] transition-colors">
                          {p.position || "\u2014"}
                        </td>
                        <td className="cell-text px-3 py-[13px] border-t border-[var(--bf-line)] group-hover:bg-[var(--bf-soft)] transition-colors">
                          <div className="flex flex-wrap gap-1">
                            {(p.certifications || []).map((cert) => (
                              <span key={cert} className="text-[12.5px] font-bold rounded-full px-[11px] py-[3px] bg-[var(--bf-vibg)] text-[var(--bf-vit)]">
                                {cert}
                              </span>
                            ))}
                          </div>
                        </td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-[13px] font-medium group-hover:bg-[var(--bf-soft)] transition-colors">
                          {p.years_experience ? `${p.years_experience} năm` : "\u2014"}
                        </td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] group-hover:bg-[var(--bf-soft)] transition-colors">
                          {statusTag(
                            p.availability === "available" ? "Sẵn sàng" : p.availability || "\u2014",
                            p.availability === "available" ? "good" : "warn"
                          )}
                        </td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-right rounded-r-[12px] group-hover:bg-[var(--bf-soft)] transition-colors">
                          <CapabilityActions companyId={company.id} kind="personnel" id={p.id} name={String(p.full_name)} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Paginated>
        )}

        {activeTab === "financials" && (
          <Paginated items={shown.financials} resetKey={resetKey}>
            {(rows) => (
              <div className="overflow-x-auto -mx-2">
                <table className="w-full border-collapse">
                  <thead>
                    <tr>
                      <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Năm</th>
                      <th className="text-right text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Doanh thu</th>
                      <th className="text-right text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Vốn CSH</th>
                      <th className="text-right text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Tổng tài sản</th>
                      <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Kiểm toán</th>
                      <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Đơn vị</th>
                      <th className="px-3 pb-[10px]"><span className="sr-only">Thao tác</span></th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((f) => (
                      <tr key={f.id} className="group">
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] font-bold text-[13px] rounded-l-[12px] group-hover:bg-[var(--bf-soft)] transition-colors">
                          {f.year}
                        </td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-right font-medium text-[13px] group-hover:bg-[var(--bf-soft)] transition-colors">{fmt(f.revenue)}</td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-right font-bold text-[13px] group-hover:bg-[var(--bf-soft)] transition-colors">{fmt(f.equity)}</td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-right font-medium text-[13px] group-hover:bg-[var(--bf-soft)] transition-colors">{fmt(f.total_assets)}</td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] group-hover:bg-[var(--bf-soft)] transition-colors">
                          {statusTag(f.audited ? "Đã kiểm toán" : "Chưa kiểm toán", f.audited ? "good" : "warn")}
                        </td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-[13px] font-medium group-hover:bg-[var(--bf-soft)] transition-colors">
                          {f.auditor || "\u2014"}
                        </td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-right rounded-r-[12px] group-hover:bg-[var(--bf-soft)] transition-colors">
                          <CapabilityActions companyId={company.id} kind="financials" id={f.id} name={String(f.year)} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Paginated>
        )}

        {activeTab === "certifications" && (
          <div className="grid gap-[14px] sm:grid-cols-2">
            {shown.certifications.map((c) => (
              <div key={c.id} className="bg-[var(--bf-soft)] rounded-[18px] p-[18px]">
                <div className="flex items-center justify-between mb-2">
                  <span className="font-bold text-[14.5px]">{c.cert_name}</span>
                  {statusTag(
                    c.status === "valid" ? "Còn hiệu lực" : c.status || "\u2014",
                    c.status === "valid" ? "good" : "warn"
                  )}
                  <CapabilityActions companyId={company.id} kind="certifications" id={c.id} name={c.cert_name} />
                </div>
                <p className="text-[13px] text-[var(--bf-ink2)] font-medium">Cấp bởi: {c.issuer || "\u2014"}</p>
                <p className="text-[13px] text-[var(--bf-ink2)] font-medium">Hết hạn: {c.expiry_date || "\u2014"}</p>
                {c.scope && <p className="text-[12.5px] text-[var(--bf-ink3)] mt-1 font-medium">{c.scope}</p>}
              </div>
            ))}
          </div>
        )}

        {activeTab === "partners" && (
          <Paginated items={shown.partners} resetKey={resetKey}>
            {(rows) => (
              <div className="overflow-x-auto -mx-2">
                <table className="w-full border-collapse">
                  <thead>
                    <tr>
                      <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Đối tác</th>
                      <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Loại quan hệ</th>
                      <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Năng lực</th>
                      <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Hợp tác từ</th>
                      <th className="px-3 pb-[10px]"><span className="sr-only">Thao tác</span></th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((p) => (
                      <tr key={p.id} className="group">
                        <td className="cell-text px-3 py-[13px] border-t border-[var(--bf-line)] font-bold text-[13px] rounded-l-[12px] group-hover:bg-[var(--bf-soft)] transition-colors">
                          {p.partner_name}
                        </td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] group-hover:bg-[var(--bf-soft)] transition-colors">
                          {statusTag(p.partnership_type || "\u2014", "neutral")}
                        </td>
                        <td className="cell-text px-3 py-[13px] border-t border-[var(--bf-line)] text-[13px] font-medium text-[var(--bf-ink2)] group-hover:bg-[var(--bf-soft)] transition-colors">
                          {p.capability || "\u2014"}
                        </td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-[13px] font-medium group-hover:bg-[var(--bf-soft)] transition-colors">
                          {p.cooperation_since || "\u2014"}
                        </td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-right rounded-r-[12px] group-hover:bg-[var(--bf-soft)] transition-colors">
                          <CapabilityActions companyId={company.id} kind="partners" id={p.id} name={String(p.partner_name)} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Paginated>
        )}

        {activeTab === "equipment" && (
          <Paginated items={shown.equipment} resetKey={resetKey}>
            {(rows) => (
              <div className="overflow-x-auto -mx-2">
                <table className="w-full border-collapse">
                  <thead>
                    <tr>
                      <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Thiết bị</th>
                      <th className="text-right text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Số lượng</th>
                      <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Tình trạng</th>
                      <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Mô tả</th>
                      <th className="px-3 pb-[10px]"><span className="sr-only">Thao tác</span></th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((e) => (
                      <tr key={e.id} className="group">
                        <td className="cell-text px-3 py-[13px] border-t border-[var(--bf-line)] font-bold text-[13px] rounded-l-[12px] group-hover:bg-[var(--bf-soft)] transition-colors">
                          {e.equipment_name}
                        </td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-right font-bold text-[13px] group-hover:bg-[var(--bf-soft)] transition-colors">
                          {e.quantity || "\u2014"}
                        </td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] group-hover:bg-[var(--bf-soft)] transition-colors">
                          {statusTag(e.status_label || "\u2014", "good")}
                        </td>
                        <td className="cell-text px-3 py-[13px] border-t border-[var(--bf-line)] text-[13px] font-medium text-[var(--bf-ink2)] group-hover:bg-[var(--bf-soft)] transition-colors">
                          {e.description || "\u2014"}
                        </td>
                        <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-right rounded-r-[12px] group-hover:bg-[var(--bf-soft)] transition-colors">
                          <CapabilityActions companyId={company.id} kind="equipment" id={e.id} name={String(e.equipment_name)} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Paginated>
        )}

        {activeTab === "suggestions" && (
          <SuggestionsTab
            suggestions={suggestionsQuery.data || []}
            isLoading={suggestionsQuery.isLoading}
            companyId={companyId!}
          />
        )}

        {activeTab === "changelog" && (
          <ChangelogTab events={eventsQuery.data || []} isLoading={eventsQuery.isLoading} companyId={companyId!} />
        )}
      </div>
    </div>
  );
}

/* ── Suggestions Tab ── */

const CAP_TYPE_LABEL: Record<string, string> = {
  contract: "Hợp đồng",
  personnel: "Nhân sự",
  financial: "Tài chính",
  certification: "Chứng chỉ",
  equipment: "Thiết bị",
  partner: "Đối tác",
};

const CAP_TYPE_ICON: Record<string, typeof FileText> = {
  contract: FileText,
  personnel: Users,
  financial: DollarSign,
  certification: Award,
  equipment: Wrench,
  partner: Handshake,
};

function SuggestionsTab({ suggestions, isLoading, companyId }: {
  suggestions: CapabilitySuggestion[];
  isLoading: boolean;
  companyId: string;
}) {
  const queryClient = useQueryClient();
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [editingData, setEditingData] = useState<Record<string, unknown> | null>(null);
  const [reviewNote, setReviewNote] = useState("");
  const [filterStatus, setFilterStatus] = useState<"all" | "pending" | "approved" | "rejected">("pending");

  const approveMutation = useMutation({
    mutationFn: async ({ id, data }: { id: string; data?: Record<string, unknown> }) =>
      (await apiClient.post(`/companies/${companyId}/suggestions/${id}/approve`, {
        suggested_data: data || undefined,
        review_note: reviewNote || undefined,
      })).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["capability-suggestions", companyId] });
      queryClient.invalidateQueries({ queryKey: ["company-capabilities", companyId] });
      queryClient.invalidateQueries({ queryKey: ["capability-events", companyId] });
      setExpandedId(null);
      setEditingData(null);
      setReviewNote("");
    },
  });

  const rejectMutation = useMutation({
    mutationFn: async (id: string) =>
      (await apiClient.post(`/companies/${companyId}/suggestions/${id}/reject`, {
        review_note: reviewNote || undefined,
      })).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["capability-suggestions", companyId] });
      setExpandedId(null);
      setReviewNote("");
    },
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="size-5 animate-spin text-[var(--bf-ink3)]" />
      </div>
    );
  }

  const filtered = filterStatus === "all"
    ? suggestions
    : suggestions.filter(s => s.status === filterStatus);

  const pendingCount = suggestions.filter(s => s.status === "pending").length;

  if (suggestions.length === 0) {
    return (
      <div className="text-center py-12">
        <Sparkles className="size-8 mx-auto mb-3 text-[var(--bf-ink3)] opacity-40" />
        <p className="text-[14px] font-semibold text-[var(--bf-ink2)]">Chưa có đề xuất nào</p>
        <p className="text-[13px] text-[var(--bf-ink3)] mt-1">
          Khi bạn upload tài liệu minh chứng, AI sẽ tự động phân tích và đề xuất bổ sung năng lực.
        </p>
      </div>
    );
  }

  return (
    <div>
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <p className="text-[13px] font-semibold text-[var(--bf-ink3)]">
            {pendingCount > 0 ? `${pendingCount} đề xuất chờ duyệt` : `${suggestions.length} đề xuất`}
          </p>
        </div>
        <div className="inline-flex gap-[2px] bg-[var(--bf-soft)] rounded-full p-0.5">
          {(["pending", "approved", "rejected", "all"] as const).map(s => (
            <button
              key={s}
              onClick={() => setFilterStatus(s)}
              className={`px-3 py-1 rounded-full text-[12.5px] font-semibold transition-all ${
                filterStatus === s ? "bg-[var(--bf-g)] text-white" : "text-[var(--bf-ink3)] hover:text-[var(--bf-ink)]"
              }`}
            >
              {{ pending: "Chờ duyệt", approved: "Đã duyệt", rejected: "Từ chối", all: "Tất cả" }[s]}
            </button>
          ))}
        </div>
      </div>

      {/* Suggestion cards */}
      <div className="flex flex-col gap-3">
        {filtered.map(s => {
          const Icon = CAP_TYPE_ICON[s.capability_type] || Sparkles;
          const isExpanded = expandedId === s.id;
          const isPending = s.status === "pending";
          const confidencePct = Math.round(s.confidence * 100);

          return (
            <div key={s.id} className="bg-[var(--bf-soft)] rounded-[16px] overflow-hidden">
              {/* Card header */}
              <button
                onClick={() => {
                  setExpandedId(isExpanded ? null : s.id);
                  setEditingData(null);
                  setReviewNote("");
                }}
                className="w-full flex items-center gap-3 p-4 text-left hover:bg-[var(--bf-n1)] transition-colors cursor-pointer"
              >
                <div className={`w-10 h-10 rounded-[12px] grid place-items-center flex-shrink-0 ${
                  isPending ? "bg-[var(--bf-ambg)] text-[var(--bf-amt)]"
                    : s.status === "approved" ? "bg-[var(--bf-g2)] text-[var(--bf-g)]"
                      : "bg-red-50 text-red-400"
                }`}>
                  <Icon className="size-5" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-bold text-[14px]">{s.summary}</span>
                    <span className={`text-[11px] font-bold rounded-full px-2 py-0.5 ${
                      isPending ? "bg-[var(--bf-ambg)] text-[var(--bf-amt)]"
                        : s.status === "approved" ? "bg-[var(--bf-g2)] text-[var(--bf-gd)]"
                          : "bg-red-100 text-red-700"
                    }`}>
                      {{ pending: "Chờ duyệt", approved: "Đã duyệt", rejected: "Từ chối" }[s.status]}
                    </span>
                  </div>
                  <div className="flex items-center gap-3 mt-1 text-[12.5px] text-[var(--bf-ink3)] font-medium">
                    <span>{CAP_TYPE_LABEL[s.capability_type] || s.capability_type}</span>
                    <span>Độ tin cậy: {confidencePct}%</span>
                    <span>{new Date(s.created_at).toLocaleDateString("vi-VN")}</span>
                  </div>
                </div>
                {isExpanded ? <ChevronUp className="size-4 text-[var(--bf-ink3)]" /> : <ChevronDown className="size-4 text-[var(--bf-ink3)]" />}
              </button>

              {/* Expanded detail */}
              {isExpanded && (
                <div className="px-4 pb-4 border-t border-[var(--bf-line)]">
                  {/* Evidence text */}
                  {s.evidence_text && (
                    <div className="mt-3 mb-3">
                      <p className="text-[12.5px] font-semibold text-[var(--bf-ink3)] mb-1">Bằng chứng gốc:</p>
                      <p className="text-[13px] text-[var(--bf-ink2)] bg-[var(--bf-card)] rounded-[12px] p-3 font-medium">
                        {s.evidence_text}
                      </p>
                    </div>
                  )}

                  {/* Suggested data */}
                  <div className="mt-3">
                    <p className="text-[12.5px] font-semibold text-[var(--bf-ink3)] mb-1">Dữ liệu AI trích xuất:</p>
                    <div className="bg-[var(--bf-card)] rounded-[12px] p-3">
                      {editingData ? (
                        <div className="flex flex-col gap-2">
                          {Object.entries(editingData).map(([key, val]) => (
                            <label key={key} className="flex flex-col gap-0.5 text-[13px] font-semibold">
                              <span className="text-[var(--bf-ink3)] text-[12px]">{key}</span>
                              <input
                                type="text"
                                value={String(val ?? "")}
                                onChange={e => setEditingData(prev => prev ? { ...prev, [key]: e.target.value } : null)}
                                className="w-full min-h-[36px] rounded-[10px] bg-[var(--bf-soft)] border-[1.5px] border-transparent px-3 py-1.5 font-medium outline-none focus:border-[var(--bf-ink)] text-[13px]"
                              />
                            </label>
                          ))}
                        </div>
                      ) : (
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                          {Object.entries(s.suggested_data).map(([key, val]) => (
                            <div key={key}>
                              <span className="text-[12px] font-semibold text-[var(--bf-ink3)]">{key}: </span>
                              <span className="text-[13px] font-medium">
                                {val === null || val === "" ? "\u2014" : Array.isArray(val) ? val.join(", ") : String(val)}
                              </span>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Actions for pending suggestions */}
                  {isPending && (
                    <div className="mt-4 flex flex-col gap-3">
                      <div>
                        <label className="text-[12.5px] font-semibold text-[var(--bf-ink3)]">Ghi chú (tuỳ chọn):</label>
                        <input
                          type="text"
                          value={reviewNote}
                          onChange={e => setReviewNote(e.target.value)}
                          placeholder="Ghi chú khi duyệt hoặc từ chối..."
                          className="w-full mt-1 min-h-[36px] rounded-[10px] bg-[var(--bf-card)] border-[1.5px] border-[var(--bf-line)] px-3 py-1.5 font-medium outline-none focus:border-[var(--bf-ink)] text-[13px]"
                        />
                      </div>
                      <div className="flex items-center gap-2 flex-wrap">
                        <button
                          onClick={() => approveMutation.mutate({ id: s.id, data: editingData || undefined })}
                          disabled={approveMutation.isPending}
                          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-[12.5px] font-bold bg-[var(--bf-g)] text-white hover:bg-[var(--bf-inv)] transition-all disabled:opacity-50 cursor-pointer"
                        >
                          {approveMutation.isPending ? <Loader2 className="size-3.5 animate-spin" /> : <Check className="size-3.5" />}
                          Duyệt & Thêm vào HSNL
                        </button>
                        {!editingData ? (
                          <button
                            onClick={() => setEditingData({ ...s.suggested_data })}
                            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-[12.5px] font-bold shadow-[inset_0_0_0_1.3px_var(--bf-n2)] hover:bg-[var(--bf-inv)] hover:text-white transition-all cursor-pointer"
                          >
                            <Pencil className="size-3.5" />
                            Chỉnh sửa trước khi duyệt
                          </button>
                        ) : (
                          <button
                            onClick={() => setEditingData(null)}
                            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-[12.5px] font-bold shadow-[inset_0_0_0_1.3px_var(--bf-n2)] hover:bg-[var(--bf-inv)] hover:text-white transition-all cursor-pointer"
                          >
                            <Eye className="size-3.5" />
                            Xem gốc
                          </button>
                        )}
                        <button
                          onClick={() => rejectMutation.mutate(s.id)}
                          disabled={rejectMutation.isPending}
                          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-[12.5px] font-bold text-red-600 shadow-[inset_0_0_0_1.3px_var(--bf-red)] hover:bg-red-600 hover:text-white transition-all cursor-pointer disabled:opacity-50"
                        >
                          {rejectMutation.isPending ? <Loader2 className="size-3.5 animate-spin" /> : <X className="size-3.5" />}
                          Từ chối
                        </button>
                      </div>
                      {approveMutation.isError && (
                        <p className="text-[12.5px] font-bold text-[var(--bf-redt)]">
                          {(approveMutation.error as { response?: { data?: { detail?: string } } }).response?.data?.detail ?? "Không duyệt được."}
                        </p>
                      )}
                    </div>
                  )}

                  {/* Review info for processed suggestions */}
                  {!isPending && s.review_note && (
                    <div className="mt-3 bg-[var(--bf-card)] rounded-[12px] p-3">
                      <p className="text-[12.5px] font-semibold text-[var(--bf-ink3)]">Ghi chú:</p>
                      <p className="text-[13px] font-medium mt-0.5">{s.review_note}</p>
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {filtered.length === 0 && (
        <div className="text-center py-8">
          <p className="text-[13px] text-[var(--bf-ink3)] font-medium">
            Không có đề xuất nào với bộ lọc &ldquo;{filterStatus}&rdquo;
          </p>
        </div>
      )}
    </div>
  );
}

/* ── Changelog Tab ── */

const EVENT_ICON: Record<string, typeof FileUp> = {
  document_uploaded: FileUp,
  evidence_added: Plus,
  contract_added: FileText,
  cert_added: Award,
  personnel_updated: Users,
};

const EVENT_LABEL: Record<string, string> = {
  document_uploaded: "Tải lên tài liệu",
  evidence_added: "Bổ sung bằng chứng",
  contract_added: "Thêm hợp đồng",
  cert_added: "Thêm chứng chỉ",
  personnel_updated: "Cập nhật nhân sự",
};

function ChangelogTab({ events, isLoading, companyId }: { events: CapabilityEvent[]; isLoading: boolean; companyId: string }) {
  const queryClient = useQueryClient();
  const reevaluateAllMutation = useMutation({
    mutationFn: async () => (await apiClient.post(`/companies/${companyId}/reevaluate-all`)).data,
    onSuccess: () => {
      setTimeout(() => {
        queryClient.invalidateQueries({ queryKey: ["capability-events", companyId] });
      }, 10000);
    },
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="size-5 animate-spin text-[var(--bf-ink3)]" />
      </div>
    );
  }

  if (events.length === 0) {
    return (
      <div className="text-center py-12">
        <History className="size-8 mx-auto mb-3 text-[var(--bf-ink3)] opacity-40" />
        <p className="text-[14px] font-semibold text-[var(--bf-ink2)]">Chưa có thay đổi nào</p>
        <p className="text-[13px] text-[var(--bf-ink3)] mt-1">
          Khi bạn hoàn thành activity và bổ sung tài liệu, lịch sử sẽ hiển thị tại đây.
        </p>
      </div>
    );
  }

  return (
    <div>
      {/* Reevaluate all button */}
      <div className="flex items-center justify-between mb-4">
        <p className="text-[13px] font-semibold text-[var(--bf-ink3)]">{events.length} cập nhật</p>
        <button
          onClick={() => reevaluateAllMutation.mutate()}
          disabled={reevaluateAllMutation.isPending}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-[12.5px] font-bold bg-[var(--bf-vibg)] text-[var(--bf-vit)] hover:opacity-80 transition-all disabled:opacity-50 cursor-pointer"
        >
          {reevaluateAllMutation.isPending ? (
            <Loader2 className="size-3.5 animate-spin" />
          ) : (
            <RefreshCw className="size-3.5" />
          )}
          {reevaluateAllMutation.isPending ? "Đang quét..." : "Quét lại tất cả gói thầu"}
        </button>
      </div>
      {reevaluateAllMutation.isSuccess && (
        <div className="bg-[var(--bf-g2)] rounded-[14px] p-3 mb-4 flex items-center gap-2">
          <RefreshCw className="size-4 text-[var(--bf-g)]" />
          <p className="text-[13px] font-semibold text-[var(--bf-gd)]">
            Đang quét lại tất cả gói thầu đã phân tích. Kết quả cập nhật sau vài giây.
          </p>
        </div>
      )}

      <div className="relative">
        {/* Timeline line */}
        <div className="absolute left-[19px] top-6 bottom-6 w-px bg-[var(--bf-line)]" />

      <div className="flex flex-col gap-1">
        {events.map((evt) => {
          const Icon = EVENT_ICON[evt.event_type] || Plus;
          const label = EVENT_LABEL[evt.event_type] || evt.event_type;
          const reeval = evt.reevaluation_result;
          const hasUpgrade = reeval && (reeval.upgraded || 0) > 0;
          const date = new Date(evt.created_at);
          const timeStr = date.toLocaleString("vi-VN", {
            day: "2-digit", month: "2-digit", year: "numeric",
            hour: "2-digit", minute: "2-digit",
          });

          return (
            <div key={evt.id} className="relative pl-12 py-3">
              {/* Timeline dot */}
              <div className={`absolute left-2.5 top-4 w-[22px] h-[22px] rounded-full grid place-items-center ${
                hasUpgrade
                  ? "bg-[var(--bf-g2)] text-[var(--bf-g)]"
                  : "bg-[var(--bf-soft)] text-[var(--bf-ink3)]"
              }`}>
                <Icon className="size-3" />
              </div>

              <div className="bg-[var(--bf-soft)] rounded-[16px] p-4">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-[12.5px] font-bold rounded-full px-[11px] py-[3px] bg-[var(--bf-vibg)] text-[var(--bf-vit)]">
                        {label}
                      </span>
                      {evt.category && (
                        <span className="text-[12.5px] font-bold rounded-full px-[11px] py-[3px] bg-[var(--bf-n1)] text-[var(--bf-n1t)]">
                          {evt.category}
                        </span>
                      )}
                    </div>
                    <p className="text-[14px] font-semibold mt-2">{evt.description}</p>

                    {/* Evidence details */}
                    {evt.evidence_summary?.file_name && (
                      <p className="text-[12.5px] text-[var(--bf-ink3)] mt-1 font-medium">
                        File: {evt.evidence_summary.file_name}
                      </p>
                    )}
                    {evt.evidence_summary?.evidence_text && (
                      <p className="text-[12.5px] text-[var(--bf-ink2)] mt-1 font-medium line-clamp-2">
                        {evt.evidence_summary.evidence_text}
                      </p>
                    )}
                  </div>
                  <span className="text-[12px] text-[var(--bf-ink3)] font-medium whitespace-nowrap flex-shrink-0">
                    {timeStr}
                  </span>
                </div>

                {/* Re-evaluation results */}
                {reeval && reeval.tenders_checked !== undefined && (
                  <div className="mt-3 pt-3 border-t border-[var(--bf-line)]">
                    <div className="flex items-center gap-2 mb-2">
                      <RefreshCw className="size-3.5 text-[var(--bf-ink3)]" />
                      <span className="text-[12.5px] font-semibold text-[var(--bf-ink2)]">
                        Đánh giá lại: {reeval.tenders_checked} gói thầu
                      </span>
                      {hasUpgrade && (
                        <span className="text-[12.5px] font-bold rounded-full px-[11px] py-[3px] bg-[var(--bf-g2)] text-[var(--bf-gd)] flex items-center gap-1">
                          <ArrowUpCircle className="size-3" />
                          {reeval.upgraded} tiêu chí nâng hạng
                        </span>
                      )}
                    </div>

                    {/* Upgrade details */}
                    {reeval.details && reeval.details.length > 0 && (
                      <div className="flex flex-col gap-2 mt-2">
                        {reeval.details.map((d, i) => (
                          <div key={i} className="bg-[var(--bf-card)] rounded-[12px] p-3">
                            <p className="text-[13px] font-bold">{d.title}</p>
                            {d.changes.map((ch, j) => (
                              <div key={j} className="flex items-center gap-2 mt-1.5">
                                <span className="text-[12px] font-bold rounded-full px-2 py-0.5 bg-red-100 text-red-700 line-through">
                                  {ch.old_conclusion}
                                </span>
                                <span className="text-[var(--bf-ink3)]">&rarr;</span>
                                <span className="text-[12px] font-bold rounded-full px-2 py-0.5 bg-[var(--bf-g2)] text-[var(--bf-gd)]">
                                  {ch.new_conclusion}
                                </span>
                                <span className="text-[12.5px] text-[var(--bf-ink2)] font-medium truncate flex-1">
                                  {ch.raw_text}
                                </span>
                              </div>
                            ))}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
      </div>
    </div>
  );
}
