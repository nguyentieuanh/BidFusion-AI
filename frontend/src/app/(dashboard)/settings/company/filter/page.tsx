"use client";

import { Filter, X } from "lucide-react";

const demoFilter = {
  fields: ["Công nghệ thông tin", "Viễn thông", "An toàn thông tin"],
  regions: ["Miền Bắc", "Miền Trung"],
  methods: ["Đấu thầu rộng rãi", "Chào hàng cạnh tranh"],
  valueFrom: 1,
  valueTo: 50,
  minDays: 15,
  includeKeywords: ["phần mềm", "hạ tầng", "mạng", "ERP"],
  excludeKeywords: ["xây dựng", "giao thông"],
};

function ChipList({ items, color = "green" }: { items: string[]; color?: "green" | "blue" | "yellow" }) {
  const cls = {
    green: "bg-[var(--bf-g2)] text-[var(--bf-gd)]",
    blue: "bg-[var(--bf-vibg)] text-[var(--bf-vit)]",
    yellow: "bg-[var(--bf-ambg)] text-[var(--bf-amt)]",
  }[color];
  return (
    <div className="flex flex-wrap gap-[6px]">
      {items.map((item) => (
        <span key={item} className={`inline-flex items-center gap-1 text-[12.5px] font-bold rounded-full px-[11px] py-[3px] ${cls}`}>
          {item}
          <X className="size-3 opacity-60" />
        </span>
      ))}
    </div>
  );
}

export default function FilterPage() {
  return (
    <div className="flex flex-col gap-[14px]">
      <div>
        <h1>Bộ lọc cơ hội</h1>
        <p className="text-[var(--bf-ink2)] font-medium text-[13px] mt-2">
          Cấu hình tiêu chí lọc gói thầu phù hợp với năng lực doanh nghiệp.
        </p>
      </div>

      <div className="bg-[var(--bf-card)] rounded-[22px] p-5">
        <div className="flex items-center gap-3 mb-5">
          <div className="w-11 h-11 rounded-[14px] bg-[var(--bf-g2)] grid place-items-center flex-shrink-0">
            <Filter className="size-5 text-[var(--bf-g)]" />
          </div>
          <h2 className="text-[17px] font-bold tracking-[-0.015em]">Hồ sơ bộ lọc</h2>
        </div>

        <div className="flex flex-col gap-6">
          <div>
            <label className="text-[12.5px] font-semibold text-[var(--bf-ink3)] mb-2 block">Lĩnh vực</label>
            <ChipList items={demoFilter.fields} color="green" />
          </div>

          <div>
            <label className="text-[12.5px] font-semibold text-[var(--bf-ink3)] mb-2 block">Khu vực</label>
            <ChipList items={demoFilter.regions} color="blue" />
          </div>

          <div>
            <label className="text-[12.5px] font-semibold text-[var(--bf-ink3)] mb-2 block">Hình thức</label>
            <ChipList items={demoFilter.methods} color="yellow" />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-5">
            <div>
              <label className="text-[12.5px] font-semibold text-[var(--bf-ink3)] mb-2 block">Giá trị từ (tỷ VND)</label>
              <input
                type="number"
                readOnly
                value={demoFilter.valueFrom}
                className="w-full min-h-[44px] rounded-[var(--bf-r2)] bg-[var(--bf-soft)] border-[1.5px] border-transparent px-[14px] py-[10px] font-medium outline-none"
              />
            </div>
            <div>
              <label className="text-[12.5px] font-semibold text-[var(--bf-ink3)] mb-2 block">Giá trị đến (tỷ VND)</label>
              <input
                type="number"
                readOnly
                value={demoFilter.valueTo}
                className="w-full min-h-[44px] rounded-[var(--bf-r2)] bg-[var(--bf-soft)] border-[1.5px] border-transparent px-[14px] py-[10px] font-medium outline-none"
              />
            </div>
            <div>
              <label className="text-[12.5px] font-semibold text-[var(--bf-ink3)] mb-2 block">Hạn nộp tối thiểu (ngày)</label>
              <input
                type="number"
                readOnly
                value={demoFilter.minDays}
                className="w-full min-h-[44px] rounded-[var(--bf-r2)] bg-[var(--bf-soft)] border-[1.5px] border-transparent px-[14px] py-[10px] font-medium outline-none"
              />
            </div>
          </div>

          <div>
            <label className="text-[12.5px] font-semibold text-[var(--bf-ink3)] mb-2 block">Từ khóa bao gồm</label>
            <ChipList items={demoFilter.includeKeywords} color="green" />
          </div>

          <div>
            <label className="text-[12.5px] font-semibold text-[var(--bf-ink3)] mb-2 block">Từ khóa loại trừ</label>
            <div className="flex flex-wrap gap-[6px]">
              {demoFilter.excludeKeywords.map((kw) => (
                <span key={kw} className="inline-flex items-center gap-1 text-[12.5px] font-bold rounded-full px-[11px] py-[3px] bg-[var(--bf-redbg)] text-[var(--bf-redt)]">
                  {kw}
                  <X className="size-3 opacity-60" />
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
