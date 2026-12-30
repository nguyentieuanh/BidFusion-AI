"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import apiClient from "@/lib/api-client";
import { Loader2, UserPlus, CheckCircle2 } from "lucide-react";

export default function RegisterPage() {
  const [form, setForm] = useState({ email: "", username: "", password: "", full_name: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);

  function updateField(field: string, value: string) {
    setForm((prev) => ({ ...prev, [field]: value }));
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await apiClient.post("/auth/register", form);
      setSuccess(true);
    } catch (err: unknown) {
      const axiosErr = err as { response?: { data?: { detail?: string } } };
      setError(axiosErr.response?.data?.detail || "Đã xảy ra lỗi. Vui lòng thử lại.");
    } finally {
      setLoading(false);
    }
  }

  if (success) {
    return (
      <div className="text-center">
        <div className="mx-auto mb-5 w-[56px] h-[56px] rounded-full bg-[var(--bf-g2)] grid place-items-center shadow-lg shadow-blue-500/15">
          <CheckCircle2 className="size-7 text-[var(--bf-g)]" />
        </div>
        <h1 className="text-[22px] font-bold tracking-[-0.03em] mb-2">Đăng ký thành công!</h1>
        <p className="text-[var(--bf-ink3)] mb-6 text-[14px] font-medium max-w-[32ch] mx-auto leading-relaxed">
          Tài khoản đã được tạo. Vui lòng chờ quản trị viên phê duyệt trước khi đăng nhập.
        </p>
        <Link
          href="/login"
          className="inline-flex items-center justify-center h-[48px] px-8 rounded-full font-bold text-[14px] bg-[var(--bf-g)] text-white hover:bg-[#0054A6] transition-all shadow-lg shadow-blue-500/25 w-full"
        >
          Quay lại đăng nhập
        </Link>
      </div>
    );
  }

  const inputCls = "w-full h-[48px] rounded-[12px] bg-[#F5F7FB] border-[1.5px] border-transparent px-4 font-medium outline-none transition-all hover:border-[#CBD1DB] focus:border-[var(--bf-g)] focus:bg-white focus:shadow-[0_0_0_3px_rgba(0,102,204,0.1)]";

  return (
    <>
      <div className="flex items-center justify-center gap-3 mb-8">
        <div className="w-[40px] h-[40px] rounded-[12px] bg-[var(--bf-g)] grid place-items-center flex-shrink-0 shadow-lg shadow-blue-500/20">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
            <g transform="translate(1 1) scale(.917)" fill="#fff">
              <path opacity=".62" d="M4.5 3h7.75a5 5 0 010 10H4.5z" />
              <path d="M4.5 10.5h9.75a5.25 5.25 0 010 10.5H4.5z" />
            </g>
          </svg>
        </div>
        <span className="font-extrabold text-[22px] tracking-[-0.03em]">BidFusion AI</span>
      </div>

      <div className="text-center mb-7">
        <h1 className="text-[26px] font-bold tracking-[-0.03em] mb-1">Tạo tài khoản</h1>
        <p className="text-[var(--bf-ink3)] text-[14px] font-medium">Đăng ký để sử dụng hệ thống đấu thầu thông minh</p>
      </div>

      <form onSubmit={handleSubmit} className="flex flex-col gap-[14px]">
        {error && (
          <div className="rounded-[14px] p-[12px_14px] font-semibold flex gap-[8px] items-center bg-[var(--bf-redbg)] text-[var(--bf-redt)] text-[13px]">
            {error}
          </div>
        )}

        <div>
          <label className="font-semibold text-[13px] mb-[6px] block">Họ và tên</label>
          <input className={inputCls} placeholder="Nguyễn Văn A" value={form.full_name} onChange={(e) => updateField("full_name", e.target.value)} required />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="font-semibold text-[13px] mb-[6px] block">Tên đăng nhập</label>
            <input className={inputCls} placeholder="nguyenvana" value={form.username} onChange={(e) => updateField("username", e.target.value)} required />
          </div>
          <div>
            <label className="font-semibold text-[13px] mb-[6px] block">Email</label>
            <input type="email" className={inputCls} placeholder="email@congty.vn" value={form.email} onChange={(e) => updateField("email", e.target.value)} required autoComplete="email" />
          </div>
        </div>

        <div>
          <label className="font-semibold text-[13px] mb-[6px] block">Mật khẩu</label>
          <input type="password" className={inputCls} placeholder="Tối thiểu 8 ký tự" value={form.password} onChange={(e) => updateField("password", e.target.value)} required minLength={8} autoComplete="new-password" />
        </div>

        <button
          type="submit"
          disabled={loading}
          className="w-full h-[48px] rounded-full font-bold text-[14px] bg-[var(--bf-g)] text-white hover:bg-[#0054A6] transition-all duration-200 active:scale-[0.98] disabled:opacity-45 disabled:pointer-events-none flex items-center justify-center gap-2 mt-1 shadow-lg shadow-blue-500/25"
        >
          {loading ? <Loader2 className="size-[18px] animate-spin" /> : <UserPlus className="size-[18px]" />}
          Đăng ký
        </button>

        <div className="flex justify-center gap-1 text-[13px] text-[var(--bf-ink3)] mt-1">
          <span>Đã có tài khoản?</span>
          <Link href="/login" className="font-bold text-[var(--bf-g)] hover:underline">Đăng nhập</Link>
        </div>
      </form>
    </>
  );
}
