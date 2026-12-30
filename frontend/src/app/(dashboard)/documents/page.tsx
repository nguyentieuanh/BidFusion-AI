"use client";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { FileCheck } from "lucide-react";

export default function DocumentsPage() {
  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Chuẩn bị hồ sơ</h1>
        <p className="text-muted-foreground">
          Soạn thảo, kiểm tra chéo và quản lý hồ sơ dự thầu.
        </p>
      </div>

      <Card>
        <CardHeader className="text-center">
          <div className="mx-auto mb-2 flex size-12 items-center justify-center rounded-full bg-orange-100 text-orange-600">
            <FileCheck className="size-6" />
          </div>
          <CardTitle>Sắp ra mắt</CardTitle>
          <CardDescription>
            Tính năng chuẩn bị hồ sơ đang được phát triển. Bạn sẽ sớm có thể
            soạn thảo, kiểm tra chéo và quản lý tài liệu đấu thầu tại đây.
          </CardDescription>
        </CardHeader>
        <CardContent />
      </Card>
    </div>
  );
}
