"use client";

import { useQuery, useQueries } from "@tanstack/react-query";
import { useAuth } from "@/hooks/use-auth";
import apiClient from "@/lib/api-client";
import { Loader2, Sparkles, Upload, AlertTriangle, ChevronRight } from "lucide-react";
import Link from "next/link";

interface TenderItem {
  id: string;
  title: string;
  tender_code: string | null;
  estimated_value: number | null;
  procuring_entity: string | null;
  submission_deadline: string | null;
  status: string;
}

function fmt(val: number | null): string {
  if (!val) return "0";
  if (val >= 1e9) return `${(val / 1e9).toFixed(1)}`;
  if (val >= 1e6) return `${(val / 1e6).toFixed(0)}`;
  return val.toLocaleString("vi-VN");
}

function daysUntil(iso: string | null): number | null {
  if (!iso) return null;
  return Math.ceil((new Date(iso).getTime() - Date.now()) / (1000 * 60 * 60 * 24));
}

interface AnalysisInfo {
  win_probability: number | null;
  status: string;
}

function ProgressCell({ tenderId, status }: { tenderId: string; status: string }) {
  const analyzedStatuses = ["analyzed", "matched", "bid", "preparing"];
  const isAnalyzed = analyzedStatuses.includes(status?.toLowerCase());

  const analysisQuery = useQuery<AnalysisInfo>({
    queryKey: ["tender-analysis-brief", tenderId],
    queryFn: async () => (await apiClient.get(`/tenders/${tenderId}/analysis`)).data,
    enabled: isAnalyzed,
  });

  if (!isAnalyzed) {
    return (
      <span className="text-[12.5px] font-medium text-[var(--bf-ink3)]">Chưa phân tích</span>
    );
  }

  if (analysisQuery.isLoading) {
    return <Loader2 className="size-3.5 animate-spin text-[var(--bf-ink3)]" />;
  }

  const wp = analysisQuery.data?.win_probability;
  const rate = wp != null ? Math.round(wp * 100) : 0;
  const color = rate >= 60 ? "var(--bf-g)" : rate >= 30 ? "var(--bf-amt)" : "var(--bf-redt)";
  const textColor = rate >= 60 ? "var(--bf-gd)" : rate >= 30 ? "var(--bf-amt)" : "var(--bf-redt)";

  return (
    <div className="flex items-center gap-2 min-w-[100px]">
      <div className="flex-1 h-[6px] rounded-full bg-[var(--bf-line)] overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-300"
          style={{ width: `${Math.max(rate, 3)}%`, backgroundColor: color }}
        />
      </div>
      <span className="text-[12px] font-bold whitespace-nowrap" style={{ color: textColor }}>{rate}%</span>
    </div>
  );
}

function statusTag(status: string) {
  const map: Record<string, { label: string; cls: string }> = {
    open: { label: "Đang mở", cls: "bg-[var(--bf-g2)] text-[var(--bf-gd)]" },
    analyzing: { label: "Đang phân tích", cls: "bg-[var(--bf-g2)] text-[var(--bf-gd)]" },
    analyzed: { label: "Đã phân tích", cls: "bg-[var(--bf-vibg)] text-[var(--bf-vit)]" },
  };
  const cfg = map[status?.toLowerCase()] || { label: status, cls: "bg-[var(--bf-n1)] text-[var(--bf-n1t)]" };
  return (
    <span className={`inline-flex items-center text-[12.5px] font-bold rounded-full px-[11px] py-[3px] whitespace-nowrap ${cfg.cls}`}>
      {cfg.label}
    </span>
  );
}

export default function DashboardPage() {
  const { user } = useAuth();

  const tendersQuery = useQuery<TenderItem[]>({
    queryKey: ["tenders"],
    queryFn: async () => (await apiClient.get("/tenders")).data,
  });

  const companiesQuery = useQuery<Array<{ id: string }>>({
    queryKey: ["companies"],
    queryFn: async () => (await apiClient.get("/companies")).data,
  });

  const companyId = companiesQuery.data?.[0]?.id;
  const capQuery = useQuery({
    queryKey: ["company-capabilities", companyId],
    queryFn: async () => (await apiClient.get(`/companies/${companyId}/capabilities`)).data,
    enabled: !!companyId,
  });

  const tenders = tendersQuery.data || [];
  const totalValue = tenders.reduce((s, t) => s + (t.estimated_value || 0), 0);
  const preparingStatuses = ["analyzed", "matched", "bid", "preparing"];
  const preparingCount = tenders.filter(t => preparingStatuses.includes(t.status?.toLowerCase())).length;
  const preparingValue = tenders.filter(t => preparingStatuses.includes(t.status?.toLowerCase())).reduce((s, t) => s + (t.estimated_value || 0), 0);

  // Fake tasks for demo
  const tasks = [
    { icon: <Upload className="size-[18px]" />, iconCls: "bg-[var(--bf-g2)] text-[var(--bf-gd)]", text: "Hồ sơ gói GT-001 đã được duyệt, bạn cần nộp và ghi nhận", sub: "Còn 2 ngày", href: "/tenders" },
    { icon: <AlertTriangle className="size-[18px]" />, iconCls: "bg-[var(--bf-ambg)] text-[var(--bf-amt)]", text: "Chứng chỉ ISO 27001 sắp hết hạn, cần gia hạn", sub: "Còn 30 ngày", href: "/company" },
    { icon: <Sparkles className="size-[18px]" />, iconCls: "bg-[var(--bf-vibg)] text-[var(--bf-vit)]", text: "AI phát hiện 2 gói thầu mới phù hợp năng lực doanh nghiệp", sub: "Hôm nay", href: "/tenders" },
  ];

  const firstName = user?.full_name?.split(" ").pop() || "bạn";

  return (
    <div className="flex flex-col gap-[14px]">
      {/* Header */}
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div className="flex-1 min-w-[300px]">
          <h1 className="text-[28px] font-semibold tracking-[-0.03em] leading-[1.25]">
            Chào {firstName}, hôm nay<br />bạn có <strong>{tasks.length + tenders.length} việc</strong> cần xử lý
          </h1>
          <p className="text-[var(--bf-ink2)] font-medium text-[13px] mt-[9px] max-w-[86ch]">
            Trang này tổng hợp việc cần làm và tình hình các gói thầu.
          </p>
        </div>
        <Link
          href="/tenders"
          className="inline-flex items-center justify-center gap-2 min-h-[42px] px-[18px] rounded-full font-bold text-[13.5px] bg-[var(--bf-card)] text-[var(--bf-ink)] shadow-[inset_0_0_0_1.3px_var(--bf-n2)] hover:bg-[var(--bf-inv)] hover:text-white hover:shadow-none transition-all duration-200"
        >
          <Sparkles className="size-[16px]" />
          Chạy thử luồng đầy
        </Link>
      </div>

      {/* 3 KPI cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-[14px]">
        {/* Gói thầu */}
        <div className="bg-[var(--bf-card)] rounded-[22px] p-[18px]">
          <span className="font-semibold text-[13px] text-[var(--bf-ink2)]">Gói thầu đang theo dõi</span>
          <strong className="block text-[30px] font-semibold tracking-[-0.04em] mt-1 leading-none">
            {tenders.length} <small className="text-[15px] font-semibold tracking-normal">gói</small>
          </strong>
          <p className="text-[12.5px] text-[var(--bf-ink3)] font-medium mt-2">
            Trong đó có {preparingCount} gói đang chuẩn bị hồ sơ
          </p>
        </div>

        {/* Tổng giá trị */}
        <div className="bg-[var(--bf-card)] rounded-[22px] p-[18px]">
          <span className="font-semibold text-[13px] text-[var(--bf-ink2)]">Tổng giá trị theo dõi</span>
          <strong className="block text-[30px] font-semibold tracking-[-0.04em] mt-1 leading-none">
            {fmt(totalValue)} <small className="text-[15px] font-semibold tracking-normal">tỷ đồng</small>
          </strong>
          <p className="text-[12.5px] text-[var(--bf-ink3)] font-medium mt-2">
            Trong đó có {fmt(preparingValue)} tỷ đồng đang chuẩn bị hồ sơ
          </p>
        </div>

        {/* Giờ công */}
        <div className="bg-[var(--bf-card)] rounded-[22px] p-[18px]">
          <span className="font-semibold text-[13px] text-[var(--bf-ink2)]">Giờ công đang làm hồ sơ thầu</span>
          <strong className="block text-[30px] font-semibold tracking-[-0.04em] mt-1 leading-none">
            320 <small className="text-[15px] font-semibold tracking-normal">giờ</small>
          </strong>
          <div className="bf-ticks mt-2">
            <i style={{ width: "40%" }} />
          </div>
          <p className="text-[12.5px] text-[var(--bf-ink3)] font-medium mt-1">
            Còn 480 giờ trong quỹ 800 giờ của quý
          </p>
        </div>
      </div>

      {/* Việc cần xử lý */}
      <div className="bg-[var(--bf-card)] rounded-[22px] p-5">
        <h2 className="text-[17px] font-bold tracking-[-0.015em] mb-[14px]">Việc cần bạn xử lý</h2>
        <div className="space-y-[2px]">
          {tasks.map((task, i) => (
            <Link
              key={i}
              href={task.href}
              className="flex items-center gap-3 p-[13px_12px] rounded-[16px] hover:bg-[var(--bf-inv)] hover:text-white transition-colors group"
            >
              <div className={`w-[38px] h-[38px] rounded-full grid place-items-center shrink-0 ${task.iconCls}`}>
                {task.icon}
              </div>
              <div className="flex-1 min-w-0">
                <span className="font-bold text-[13.5px] block">{task.text}</span>
                <span className="text-[12.5px] font-medium text-[var(--bf-ink3)] group-hover:text-white/60">{task.sub}</span>
              </div>
              <ChevronRight className="size-[18px] text-[var(--bf-n2)] shrink-0 group-hover:text-white/40" />
            </Link>
          ))}
        </div>
      </div>

      {/* Gói thầu đang theo dõi */}
      <div className="bg-[var(--bf-card)] rounded-[22px] p-5">
        <header className="flex items-center gap-2 mb-[14px]">
          <h2 className="text-[17px] font-bold tracking-[-0.015em] flex-1">Gói thầu đang theo dõi</h2>
          <Link
            href="/tenders"
            className="inline-flex items-center justify-center gap-2 min-h-[34px] px-[13px] rounded-full font-bold text-[12.5px] bg-[var(--bf-card)] text-[var(--bf-ink)] shadow-[inset_0_0_0_1.3px_var(--bf-n2)] hover:bg-[var(--bf-inv)] hover:text-white hover:shadow-none transition-all duration-200"
          >
            Xem tất cả
          </Link>
        </header>

        {tendersQuery.isLoading ? (
          <div className="flex items-center justify-center py-8">
            <Loader2 className="size-5 animate-spin text-[var(--bf-ink3)]" />
          </div>
        ) : tenders.length === 0 ? (
          <div className="text-center py-[44px] px-5">
            <div className="bf-orb mx-auto mb-4" />
            <h2 className="text-[17px] font-bold tracking-[-0.015em] mb-[6px]">Chưa có gói thầu</h2>
            <p className="text-[var(--bf-ink2)] max-w-[46ch] mx-auto">Tải lên hồ sơ mời thầu để bắt đầu.</p>
          </div>
        ) : (
          <div className="overflow-x-auto -mx-2">
            <table className="w-full border-collapse">
              <thead>
                <tr>
                  <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px] whitespace-nowrap">Tên gói thầu</th>
                  <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px] whitespace-nowrap">Chủ đầu tư</th>
                  <th className="text-right text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px] whitespace-nowrap">Giá trị</th>
                  <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px] whitespace-nowrap">Hạn nộp</th>
                  <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px] whitespace-nowrap">Trạng thái</th>
                  <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px] whitespace-nowrap">Win %</th>
                </tr>
              </thead>
              <tbody>
                {tenders.slice(0, 5).map((t) => {
                  const days = daysUntil(t.submission_deadline);
                  return (
                    <tr key={t.id} className="cursor-pointer group" onClick={() => window.location.href = `/tenders/${t.id}`}>
                      <td className="px-3 py-[13px] border-t border-[var(--bf-line)] font-bold text-[13px] rounded-l-[12px] group-hover:bg-[var(--bf-soft)] transition-colors">
                        {t.title}
                      </td>
                      <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-[13px] font-medium text-[var(--bf-ink2)] group-hover:bg-[var(--bf-soft)] transition-colors">
                        {t.procuring_entity || "—"}
                      </td>
                      <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-[13px] font-semibold text-right group-hover:bg-[var(--bf-soft)] transition-colors whitespace-nowrap">
                        {t.estimated_value ? `${(t.estimated_value / 1e9).toFixed(1)} tỷ` : "—"}
                      </td>
                      <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-[13px] font-medium group-hover:bg-[var(--bf-soft)] transition-colors whitespace-nowrap">
                        {days != null ? `${days} ngày` : "—"}
                      </td>
                      <td className="px-3 py-[13px] border-t border-[var(--bf-line)] group-hover:bg-[var(--bf-soft)] transition-colors">
                        {statusTag(t.status)}
                      </td>
                      <td className="px-3 py-[13px] border-t border-[var(--bf-line)] rounded-r-[12px] group-hover:bg-[var(--bf-soft)] transition-colors">
                        <ProgressCell tenderId={t.id} status={t.status} />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
