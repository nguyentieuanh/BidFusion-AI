"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/hooks/use-auth";
import apiClient from "@/lib/api-client";
import type { LoginResponse } from "@/lib/types";
import { Loader2, LogIn } from "lucide-react";

export default function LoginPage() {
  const router = useRouter();
  const { login, setUser } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
      const { data } = await apiClient.post<LoginResponse>("/auth/login", { email, password });
      login(data.access_token);
      const meRes = await apiClient.get("/auth/me", { headers: { Authorization: `Bearer ${data.access_token}` } });
      setUser(meRes.data);
      router.push("/dashboard");
    } catch (err: unknown) {
      const axiosErr = err as { response?: { data?: { detail?: string }; status?: number } };
      if (axiosErr.response?.status === 403) setError("Tài khoản chưa được phê duyệt hoặc đã bị vô hiệu hóa.");
      else if (axiosErr.response?.status === 401) setError("Email hoặc mật khẩu không chính xác.");
      else setError(axiosErr.response?.data?.detail || "Đã xảy ra lỗi. Vui lòng thử lại.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      {/* Logo */}
      <div className="flex items-center justify-center gap-2.5 mb-6">
        <div className="w-[34px] h-[34px] rounded-[10px] bg-[var(--bf-g)] grid place-items-center flex-shrink-0 shadow-md shadow-blue-500/20">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
            <g transform="translate(1 1) scale(.917)" fill="#fff">
              <path opacity=".62" d="M4.5 3h7.75a5 5 0 010 10H4.5z" />
              <path d="M4.5 10.5h9.75a5.25 5.25 0 010 10.5H4.5z" />
            </g>
          </svg>
        </div>
        <span className="font-extrabold text-[18px] tracking-[-0.02em]">BidFusion AI</span>
      </div>

      {/* Title */}
      <div className="text-center mb-5">
        <h1 className="text-[22px] font-bold tracking-[-0.03em] mb-1">Đăng nhập</h1>
        <p className="text-[var(--bf-ink3)] text-[13px] font-medium">Nhập thông tin để truy cập hệ thống</p>
      </div>

      <form onSubmit={handleSubmit} className="flex flex-col gap-[14px]">
        {error && (
          <div className="rounded-[14px] p-[12px_14px] font-semibold flex gap-[8px] items-center bg-[var(--bf-redbg)] text-[var(--bf-redt)] text-[13px]">
            <svg className="size-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round"><path d="M12 3l10 18H2zM12 10v5M12 18v.5" /></svg>
            {error}
          </div>
        )}

        <div>
          <label className="flex items-center gap-[6px] font-semibold text-[13px] mb-[6px]">Email</label>
          <input
            type="email"
            className="w-full h-[44px] rounded-[12px] bg-[#F5F7FB] border-[1.5px] border-transparent px-4 font-medium outline-none transition-all hover:border-[#CBD1DB] focus:border-[var(--bf-g)] focus:bg-white focus:shadow-[0_0_0_3px_rgba(0,102,204,0.1)]"
            placeholder="email@congty.vn"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            autoComplete="email"
          />
        </div>

        <div>
          <label className="flex items-center gap-[6px] font-semibold text-[13px] mb-[6px]">Mật khẩu</label>
          <input
            type="password"
            className="w-full h-[44px] rounded-[12px] bg-[#F5F7FB] border-[1.5px] border-transparent px-4 font-medium outline-none transition-all hover:border-[#CBD1DB] focus:border-[var(--bf-g)] focus:bg-white focus:shadow-[0_0_0_3px_rgba(0,102,204,0.1)]"
            placeholder="Nhập mật khẩu"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            autoComplete="current-password"
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          className="w-full h-[44px] rounded-full font-bold text-[13.5px] bg-[var(--bf-g)] text-white hover:bg-[#0054A6] transition-all duration-200 active:scale-[0.98] disabled:opacity-45 disabled:pointer-events-none flex items-center justify-center gap-2 mt-1 shadow-lg shadow-blue-500/25"
        >
          {loading ? <Loader2 className="size-[18px] animate-spin" /> : <LogIn className="size-[18px]" />}
          Đăng nhập
        </button>

        <div className="flex justify-center gap-1 text-[13px] text-[var(--bf-ink3)] mt-1">
          <span>Chưa có tài khoản?</span>
          <Link href="/register" className="font-bold text-[var(--bf-g)] hover:underline">
            Đăng ký ngay
          </Link>
        </div>
      </form>
    </>
  );
}
