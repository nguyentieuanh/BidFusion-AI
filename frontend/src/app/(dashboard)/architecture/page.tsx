"use client";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Box } from "lucide-react";

export default function ArchitecturePage() {
  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Kiến trúc</h1>
        <p className="text-muted-foreground">
          Tổng quan kiến trúc hệ thống BidFusion AI.
        </p>
      </div>

      <Card>
        <CardHeader className="text-center">
          <div className="mx-auto mb-2 flex size-12 items-center justify-center rounded-full bg-teal-100 text-teal-600">
            <Box className="size-6" />
          </div>
          <CardTitle>Sắp ra mắt</CardTitle>
          <CardDescription>
            Tính năng hiển thị kiến trúc hệ thống đang được phát triển.
            Bạn sẽ sớm có thể xem sơ đồ kiến trúc, trạng thái hạ tầng và kết nối dữ liệu tại đây.
          </CardDescription>
        </CardHeader>
        <CardContent />
      </Card>
    </div>
  );
}
