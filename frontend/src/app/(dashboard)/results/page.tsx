"use client";

import { useState } from "react";
import { Search, Trophy, TrendingDown } from "lucide-react";

const data = [
  { id: "KQ1", name: "Mạng nội bộ Trường Đại học K", entity: "Trường Đại học K", result: "won" as const, bidPrice: 9.8, winPrice: 9.8, hours: 190, actualHours: 205, reason: "Giải pháp kỹ thuật đạt điểm cao nhất.", date: "08/12/2026" },
  { id: "KQ2", name: "Phần mềm lưu trữ hồ sơ", entity: "Sở Nội vụ tỉnh T", result: "lost" as const, bidPrice: 11.4, winPrice: 10.2, hours: 230, actualHours: 260, reason: "Giá dự thầu cao hơn giá trúng thầu.", date: "26/11/2026" },
  { id: "KQ3", name: "Hạ tầng mạng Bệnh viện V", entity: "Bệnh viện V", result: "won" as const, bidPrice: 13.1, winPrice: 13.1, hours: 260, actualHours: 240, reason: "Có hợp đồng tương tự trong ngành y tế.", date: "30/10/2026" },
  { id: "KQ4", name: "Giám sát an toàn thông tin", entity: "Ngân hàng P", result: "lost" as const, bidPrice: 16.5, winPrice: 15.9, hours: 210, actualHours: 215, reason: "Hồ sơ thiếu chứng chỉ ISO 27001.", date: "12/10/2026" },
];

function resultTag(result: "won" | "lost") {
  if (result === "won") {
    return (
      <span className="inline-flex items-center gap-1 text-[12.5px] font-bold rounded-full px-[11px] py-[3px] whitespace-nowrap bg-[var(--bf-g2)] text-[var(--bf-gd)]">
        <Trophy className="size-3" /> Trúng thầu
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 text-[12.5px] font-bold rounded-full px-[11px] py-[3px] whitespace-nowrap bg-[var(--bf-redbg)] text-[var(--bf-redt)]">
      <TrendingDown className="size-3" /> Trượt thầu
    </span>
  );
}

export default function ResultsPage() {
  const [search, setSearch] = useState("");
  const filtered = data.filter(
    (d) =>
      !search ||
      d.name.toLowerCase().includes(search.toLowerCase()) ||
      d.entity.toLowerCase().includes(search.toLowerCase())
  );

  const wonCount = data.filter((d) => d.result === "won").length;

  return (
    <div className="flex flex-col gap-[14px]">
      <div className="flex items-end gap-[14px] flex-wrap">
        <div className="flex-1 min-w-[280px]">
          <h1>Kết quả đấu thầu</h1>
          <p className="text-[var(--bf-ink2)] font-medium text-[13px] mt-2">
            Theo dõi kết quả các gói thầu đã tham gia.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-[14px]">
        {[
          { label: "Tổng gói thầu", value: data.length },
          { label: "Trúng thầu", value: wonCount },
          { label: "Trượt thầu", value: data.length - wonCount },
          { label: "Tỷ lệ trúng", value: `${Math.round((wonCount / data.length) * 100)}%` },
        ].map((kpi) => (
          <div key={kpi.label} className="bg-[var(--bf-card)] rounded-[22px] p-[18px] transition-all duration-250 hover:bg-[var(--bf-inv)] hover:text-white">
            <span className="font-semibold text-[13px] opacity-75">{kpi.label}</span>
            <strong className="block text-[30px] font-semibold tracking-[-0.04em] my-1 leading-[1.15]">{kpi.value}</strong>
          </div>
        ))}
      </div>

      <div className="bg-[var(--bf-card)] rounded-[22px] p-5">
        <header className="flex items-center gap-2 mb-[14px] flex-wrap">
          <h2 className="text-[17px] font-bold tracking-[-0.015em]">Chi tiết kết quả</h2>
          <div className="flex-1" />
          <div className="max-w-[320px] flex items-center gap-2 bg-[var(--bf-soft)] rounded-full px-[14px] h-[42px] flex-1">
            <Search className="size-[18px] text-[var(--bf-ink3)] flex-shrink-0" />
            <input
              className="border-0 bg-transparent outline-none w-full font-medium text-[13px]"
              placeholder="Tìm kiếm..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
        </header>

        <div className="overflow-x-auto -mx-2">
          <table className="w-full border-collapse">
            <thead>
              <tr>
                <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px] whitespace-nowrap">Tên gói thầu</th>
                <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px] whitespace-nowrap">Chủ đầu tư</th>
                <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px] whitespace-nowrap">Kết quả</th>
                <th className="text-right text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px] whitespace-nowrap">Giá dự thầu (tỷ)</th>
                <th className="text-right text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px] whitespace-nowrap">Giá trúng (tỷ)</th>
                <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px] whitespace-nowrap">Lý do</th>
                <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px] whitespace-nowrap">Ngày</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((r) => (
                <tr key={r.id} className="group">
                  <td className="px-3 py-[13px] border-t border-[var(--bf-line)] font-bold text-[13px] rounded-l-[12px] group-hover:bg-[var(--bf-soft)] transition-colors max-w-[260px] truncate">
                    {r.name}
                  </td>
                  <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-[13px] font-medium text-[var(--bf-ink2)] group-hover:bg-[var(--bf-soft)] transition-colors">
                    {r.entity}
                  </td>
                  <td className="px-3 py-[13px] border-t border-[var(--bf-line)] group-hover:bg-[var(--bf-soft)] transition-colors">
                    {resultTag(r.result)}
                  </td>
                  <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-right font-bold text-[13px] group-hover:bg-[var(--bf-soft)] transition-colors">
                    {r.bidPrice}
                  </td>
                  <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-right font-bold text-[13px] group-hover:bg-[var(--bf-soft)] transition-colors">
                    {r.winPrice}
                  </td>
                  <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-[13px] font-medium text-[var(--bf-ink2)] max-w-[280px] group-hover:bg-[var(--bf-soft)] transition-colors">
                    {r.reason}
                  </td>
                  <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-[13px] font-medium rounded-r-[12px] group-hover:bg-[var(--bf-soft)] transition-colors whitespace-nowrap">
                    {r.date}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
