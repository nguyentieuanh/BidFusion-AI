"use client";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { BarChart3 } from "lucide-react";

export default function PortfolioPage() {
  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Chiến lược</h1>
        <p className="text-muted-foreground">
          Tối ưu danh mục gói thầu và xây dựng chiến lược cạnh tranh.
        </p>
      </div>

      <Card>
        <CardHeader className="text-center">
          <div className="mx-auto mb-2 flex size-12 items-center justify-center rounded-full bg-purple-100 text-purple-600">
            <BarChart3 className="size-6" />
          </div>
          <CardTitle>Sắp ra mắt</CardTitle>
          <CardDescription>
            Tính năng chiến lược đang được phát triển. Bạn sẽ sớm có thể
            phân tích, mô phỏng kịch bản và tối ưu danh mục gói thầu tại đây.
          </CardDescription>
        </CardHeader>
        <CardContent />
      </Card>
    </div>
  );
}
