"use client";

import { Clock, DollarSign } from "lucide-react";

const scheduleConfig = [
  { source: "Hộp thư TBMT", frequency: "Mỗi 6 giờ", times: "06:00, 12:00, 18:00, 00:00", costPerScan: 0, monthlyCost: 0 },
  { source: "DauThau.info", frequency: "Mỗi 6 giờ", times: "06:00, 12:00, 18:00, 00:00", costPerScan: 50000, monthlyCost: 6000000 },
  { source: "SAP ERP", frequency: "Mỗi ngày", times: "02:00", costPerScan: 0, monthlyCost: 0 },
  { source: "MISA", frequency: "Mỗi tuần", times: "Chủ nhật 03:00", costPerScan: 0, monthlyCost: 0 },
  { source: "FastWork", frequency: "Mỗi ngày", times: "04:00", costPerScan: 0, monthlyCost: 0 },
];

const monthlySummary = {
  totalScans: 248,
  totalCost: 6000000,
  avgPerDay: 8,
};

function fmt(val: number): string {
  if (val === 0) return "Miễn phí";
  if (val >= 1e6) return `${(val / 1e6).toFixed(1)} triệu`;
  return val.toLocaleString("vi-VN") + " đ";
}

export default function SchedulePage() {
  return (
    <div className="flex flex-col gap-[14px]">
      <div>
        <h1>Lịch quét và chi phí</h1>
        <p className="text-[var(--bf-ink2)] font-medium text-[13px] mt-2">
          Cấu hình lịch quét dữ liệu và theo dõi chi phí.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-[14px]">
        {[
          { label: "Tổng lượt quét/tháng", value: monthlySummary.totalScans, icon: <Clock className="size-5 text-[var(--bf-g)]" /> },
          { label: "Chi phí/tháng", value: fmt(monthlySummary.totalCost), icon: <DollarSign className="size-5 text-[var(--bf-g)]" /> },
          { label: "Trung bình/ngày", value: monthlySummary.avgPerDay, icon: <Clock className="size-5 text-[var(--bf-g)]" /> },
        ].map((kpi) => (
          <div key={kpi.label} className="bg-[var(--bf-card)] rounded-[22px] p-[18px] transition-all duration-250 hover:bg-[var(--bf-inv)] hover:text-white">
            <div className="flex items-center gap-2 mb-2">
              <div className="w-9 h-9 rounded-[12px] bg-[var(--bf-g2)] grid place-items-center flex-shrink-0">{kpi.icon}</div>
              <span className="font-semibold text-[13px] opacity-75">{kpi.label}</span>
            </div>
            <strong className="block text-[26px] font-semibold tracking-[-0.04em] leading-[1.15]">{kpi.value}</strong>
          </div>
        ))}
      </div>

      <div className="bg-[var(--bf-card)] rounded-[22px] p-5">
        <h2 className="text-[17px] font-bold tracking-[-0.015em] mb-[14px]">Lịch quét theo nguồn</h2>
        <div className="overflow-x-auto -mx-2">
          <table className="w-full border-collapse">
            <thead>
              <tr>
                <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Nguồn</th>
                <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Tần suất</th>
                <th className="text-left text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Giờ chạy</th>
                <th className="text-right text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Chi phí/lần</th>
                <th className="text-right text-[12.5px] font-semibold text-[var(--bf-ink3)] px-3 pb-[10px]">Chi phí/tháng</th>
              </tr>
            </thead>
            <tbody>
              {scheduleConfig.map((s) => (
                <tr key={s.source} className="group">
                  <td className="px-3 py-[13px] border-t border-[var(--bf-line)] font-bold text-[13px] rounded-l-[12px] group-hover:bg-[var(--bf-soft)] transition-colors">
                    {s.source}
                  </td>
                  <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-[13px] font-medium group-hover:bg-[var(--bf-soft)] transition-colors">
                    {s.frequency}
                  </td>
                  <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-[13px] font-medium text-[var(--bf-ink2)] group-hover:bg-[var(--bf-soft)] transition-colors">
                    {s.times}
                  </td>
                  <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-right text-[13px] font-medium group-hover:bg-[var(--bf-soft)] transition-colors">
                    {fmt(s.costPerScan)}
                  </td>
                  <td className="px-3 py-[13px] border-t border-[var(--bf-line)] text-right font-bold text-[13px] rounded-r-[12px] group-hover:bg-[var(--bf-soft)] transition-colors">
                    <span className={s.monthlyCost > 0 ? "text-[var(--bf-amt)]" : "text-[var(--bf-gd)]"}>
                      {fmt(s.monthlyCost)}
                    </span>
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
