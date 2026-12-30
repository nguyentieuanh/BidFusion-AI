"use client";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Settings } from "lucide-react";

export default function SettingsPage() {
  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Cài đặt</h1>
        <p className="text-muted-foreground">
          Cấu hình hệ thống và tùy chỉnh.
        </p>
      </div>

      <Card>
        <CardHeader className="text-center">
          <div className="mx-auto mb-2 flex size-12 items-center justify-center rounded-full bg-gray-100 text-gray-600">
            <Settings className="size-6" />
          </div>
          <CardTitle>Sắp ra mắt</CardTitle>
          <CardDescription>
            Tính năng cài đặt hệ thống đang được phát triển.
          </CardDescription>
        </CardHeader>
        <CardContent />
      </Card>
    </div>
  );
}
