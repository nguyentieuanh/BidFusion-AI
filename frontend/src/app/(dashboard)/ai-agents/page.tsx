"use client";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Layers } from "lucide-react";

export default function AIAgentsPage() {
  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Công nghệ AI</h1>
        <p className="text-muted-foreground">
          Các agent AI hỗ trợ phân tích và xử lý hồ sơ đấu thầu.
        </p>
      </div>

      <Card>
        <CardHeader className="text-center">
          <div className="mx-auto mb-2 flex size-12 items-center justify-center rounded-full bg-indigo-100 text-indigo-600">
            <Layers className="size-6" />
          </div>
          <CardTitle>Sắp ra mắt</CardTitle>
          <CardDescription>
            Tính năng quản lý và theo dõi các agent AI đang được phát triển.
            Bạn sẽ sớm có thể xem trạng thái, cấu hình và kết quả xử lý của từng agent tại đây.
          </CardDescription>
        </CardHeader>
        <CardContent />
      </Card>
    </div>
  );
}
