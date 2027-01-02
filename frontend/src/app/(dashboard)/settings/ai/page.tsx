"use client";

import { SelectMenu } from "@/components/select-menu";
import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import apiClient from "@/lib/api-client";
import { Loader2, Sparkles, Save, X, Plus, Trash2, Zap, Server, ArrowRightLeft } from "lucide-react";

interface AITask {
  id: string;
  name: string;
  model_name: string | null;
  reasoning_mode: string | null;
  instructions: string | null;
  requires_approval: boolean | null;
  is_active: boolean | null;
}

interface StepConfig {
  label: string;
  provider: string;
  supports: string[];
  model_alias: string;
  model_name: string;
  max_tokens: number;
}

interface GeminiModelsInfo {
  current_mapping: Record<string, string>;
  default_model: string;
  available_models: Array<{ name: string; input_tokens?: number; output_tokens?: number }>;
}

interface LLMProviderInfo {
  default_provider: string;
  gemini_configured: boolean;
  smartbot_configured: boolean;
  smartbot_context_limit: string;
  gemini_context_limit: string;
  steps: Record<string, StepConfig>;
}

const MODEL_OPTIONS = ["V Flash", "V Swift", "V Pro"];
const REASONING_OPTIONS = ["Không suy luận", "Có suy luận", "Suy luận mức thấp", "Suy luận mức trung bình", "Suy luận mức cao nhất"];

function Toggle({ value, onChange }: { value: boolean; onChange: (v: boolean) => void }) {
  return (
    <button
      type="button"
      onClick={() => onChange(!value)}
      className={`w-[46px] h-[27px] rounded-full relative transition-colors flex-shrink-0 ${value ? "bg-[var(--bf-inv)]" : "bg-[var(--bf-n2)]"}`}
    >
      <span
        className="absolute w-[21px] h-[21px] rounded-full top-[3px] transition-all"
        style={{ left: value ? 22 : 3, background: value ? "var(--bf-g)" : "#fff" }}
      />
    </button>
  );
}

function EditModal({ task, onClose, onSaved }: { task: AITask | null; onClose: () => void; onSaved: () => void }) {
  const isNew = !task;
  const [form, setForm] = useState({
    name: task?.name || "",
    model_name: task?.model_name || "V Flash",
    reasoning_mode: task?.reasoning_mode || "Không suy luận",
    instructions: task?.instructions || "",
    requires_approval: task?.requires_approval ?? true,
    is_active: task?.is_active ?? true,
  });

  const saveMutation = useMutation({
    mutationFn: async () => {
      if (isNew) {
        await apiClient.post("/ai-tasks", form);
      } else {
        await apiClient.put(`/ai-tasks/${task!.id}`, form);
      }
    },
    onSuccess: () => { onSaved(); onClose(); },
  });

  const inputCls = "w-full min-h-[44px] rounded-[var(--bf-r2)] bg-[var(--bf-soft)] border-[1.5px] border-transparent px-[14px] py-[10px] font-medium outline-none transition-all hover:border-[var(--bf-n2)] focus:border-[var(--bf-ink)] focus:bg-[var(--bf-card)]";

  return (
    <div className="fixed inset-0 z-50 grid place-items-center p-5" style={{ background: "rgba(0,0,0,0.42)" }} onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <div className="bg-[var(--bf-card)] rounded-[26px] p-[26px] w-full max-w-[540px] max-h-[90vh] overflow-y-auto" style={{ animation: "pop .34s cubic-bezier(.3,.9,.3,1)" }}>
        <style>{`@keyframes pop{from{transform:scale(.9) translateY(16px);opacity:0}}`}</style>

        <div className="flex items-center gap-3 mb-5">
          <div className="w-[38px] h-[38px] rounded-full bg-[var(--bf-g2)] grid place-items-center">
            <Sparkles className="size-[18px] text-[var(--bf-g)]" />
          </div>
          <div className="flex-1">
            <h2 className="text-[17px] font-bold tracking-[-0.015em]">{isNew ? "Thêm nhiệm vụ AI" : "Chỉnh sửa nhiệm vụ AI"}</h2>
          </div>
          <button onClick={onClose} className="w-[34px] h-[34px] rounded-full grid place-items-center hover:bg-[var(--bf-inv)] hover:text-white transition-colors">
            <X className="size-[18px]" />
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-[16px]">
          <div className="sm:col-span-2">
            <label className="font-semibold text-[13px] mb-[7px] block">Tên nhiệm vụ <span className="text-[var(--bf-red)]">*</span></label>
            <input className={inputCls} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="VD: Đọc hồ sơ mời thầu" />
          </div>

          <div>
            <label className="font-semibold text-[13px] mb-[7px] block">Mô hình</label>
            <SelectMenu
              ariaLabel="Mô hình"
              value={form.model_name}
              options={MODEL_OPTIONS.map((m) => ({ value: m, label: m }))}
              onChange={(model_name) => setForm({ ...form, model_name })}
              className="w-full h-[44px] rounded-[var(--bf-r2)] font-medium"
            />
            <p className="text-[11px] text-[var(--bf-ink3)] mt-1">Flash: nhanh, rẻ. Swift: cân bằng. Pro: cao nhất.</p>
          </div>

          <div>
            <label className="font-semibold text-[13px] mb-[7px] block">Cách suy luận</label>
            <SelectMenu
              ariaLabel="Cách suy luận"
              value={form.reasoning_mode}
              options={REASONING_OPTIONS.map((r) => ({ value: r, label: r }))}
              onChange={(reasoning_mode) => setForm({ ...form, reasoning_mode })}
              className="w-full h-[44px] rounded-[var(--bf-r2)] font-medium"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="font-semibold text-[13px] mb-[7px] block">Hướng dẫn cho AI (Prompt) <span className="text-[var(--bf-red)]">*</span></label>
            <textarea
              className={`${inputCls} min-h-[200px] resize-y text-[13px] leading-relaxed`}
              value={form.instructions}
              onChange={(e) => setForm({ ...form, instructions: e.target.value })}
              placeholder="Mô tả chi tiết AI cần làm gì, không được làm gì, format output..."
            />
            <p className="text-[11px] text-[var(--bf-ink3)] mt-1">Prompt được gửi kèm mỗi lần AI thực hiện. Viết rõ ràng, cụ thể.</p>
          </div>

          <div className="flex items-center gap-3">
            <Toggle value={form.requires_approval} onChange={(v) => setForm({ ...form, requires_approval: v })} />
            <span className="font-semibold text-[13px]">Người dùng phải xác nhận kết quả</span>
          </div>

          <div className="flex items-center gap-3">
            <Toggle value={form.is_active} onChange={(v) => setForm({ ...form, is_active: v })} />
            <span className="font-semibold text-[13px]">Đang áp dụng</span>
          </div>
        </div>

        <div className="flex gap-2 justify-end mt-6 pt-[18px] border-t border-[var(--bf-line)]">
          <button onClick={onClose} className="inline-flex items-center justify-center gap-2 min-h-[42px] px-[18px] rounded-full font-bold text-[13.5px] bg-[var(--bf-card)] text-[var(--bf-ink)] shadow-[inset_0_0_0_1.3px_var(--bf-n2)] hover:bg-[var(--bf-inv)] hover:text-white hover:shadow-none transition-all">
            Quay lại
          </button>
          <button
            onClick={() => saveMutation.mutate()}
            disabled={!form.name || !form.instructions || saveMutation.isPending}
            className="inline-flex items-center justify-center gap-2 min-h-[42px] px-[18px] rounded-full font-bold text-[13.5px] bg-[var(--bf-g)] text-white hover:bg-[var(--bf-inv)] transition-all disabled:opacity-45 disabled:pointer-events-none"
          >
            {saveMutation.isPending ? <Loader2 className="size-[16px] animate-spin" /> : <Save className="size-[16px]" />}
            {isNew ? "Thêm mới" : "Lưu thay đổi"}
          </button>
        </div>
      </div>
    </div>
  );
}

export default function AITasksPage() {
  const queryClient = useQueryClient();
  const [editing, setEditing] = useState<AITask | "new" | null>(null);

  const { data: tasks, isLoading } = useQuery<AITask[]>({
    queryKey: ["ai-tasks"],
    queryFn: async () => (await apiClient.get("/ai-tasks")).data,
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => apiClient.delete(`/ai-tasks/${id}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["ai-tasks"] }),
  });

  // LLM Provider
  const providerQuery = useQuery<LLMProviderInfo>({
    queryKey: ["llm-provider"],
    queryFn: async () => (await apiClient.get("/monitoring/llm-provider")).data,
  });

  // Local draft state for pending changes
  const [draft, setDraft] = useState<Record<string, { provider?: string; model_alias?: string; max_tokens?: number }>>({});
  const [draftDefault, setDraftDefault] = useState<string | null>(null);
  const hasDraftChanges = Object.keys(draft).length > 0 || draftDefault !== null;

  const saveMutation = useMutation({
    mutationFn: async () => {
      // Save default provider
      if (draftDefault) {
        await apiClient.post("/monitoring/llm-provider/default", { provider: draftDefault });
      }
      // Save per-step changes
      for (const [step, changes] of Object.entries(draft)) {
        if (changes.provider) {
          await apiClient.post("/monitoring/llm-provider", { step, provider: changes.provider });
        }
        if (changes.model_alias || changes.max_tokens) {
          await apiClient.post("/monitoring/llm-provider/model", {
            step,
            model_alias: changes.model_alias || undefined,
            max_tokens: changes.max_tokens || undefined,
          });
        }
      }
    },
    onSuccess: () => {
      setDraft({});
      setDraftDefault(null);
      queryClient.invalidateQueries({ queryKey: ["llm-provider"] });
    },
  });

  const prov = providerQuery.data;

  // Helper: get effective value (draft override or server value)
  function getStepProvider(stepKey: string) {
    return draft[stepKey]?.provider || prov?.steps[stepKey]?.provider || "";
  }
  function getStepModel(stepKey: string) {
    return draft[stepKey]?.model_alias || prov?.steps[stepKey]?.model_alias || "V Flash";
  }
  function getDefaultProvider() {
    return draftDefault || prov?.default_provider || "gemini";
  }
  function getStepMaxTokens(stepKey: string) {
    return draft[stepKey]?.max_tokens || prov?.steps[stepKey]?.max_tokens || 4000;
  }

  return (
    <div className="flex flex-col gap-[14px]">
      {/* Header */}
      <div className="flex items-end gap-[14px] flex-wrap">
        <div className="flex-1 min-w-[280px]">
          <h1>Cấu hình AI</h1>
          <p className="text-[var(--bf-ink2)] font-medium text-[13px] mt-2">
            Chọn nhà cung cấp LLM và cấu hình prompt cho từng bước phân tích.
          </p>
        </div>
        {/* Thêm nhiệm vụ removed — cấu hình qua pipeline steps */}
      </div>

      {/* LLM Provider Card */}
      <div className="bg-[var(--bf-card)] rounded-[22px] p-5">
        <header className="flex items-center gap-2 mb-4">
          <Server className="size-4 text-[var(--bf-g)]" />
          <h2 className="text-[15px] font-bold tracking-[-0.01em]">Nhà cung cấp LLM</h2>
        </header>

        {providerQuery.isLoading ? (
          <Loader2 className="size-5 animate-spin text-[var(--bf-ink3)]" />
        ) : prov ? (
          <div className="space-y-4">
            {/* Default provider */}
            <div className="flex items-center gap-3">
              <span className="text-[13px] font-semibold text-[var(--bf-ink2)]">Mặc định:</span>
              <div className="inline-flex gap-[3px] bg-[var(--bf-soft)] rounded-full p-1">
                {["gemini", "smartbot"].map((p) => (
                  <button
                    key={p}
                    onClick={() => setDraftDefault(p === prov.default_provider ? null : p)}
                    disabled={(p === "gemini" && !prov.gemini_configured) || (p === "smartbot" && !prov.smartbot_configured)}
                    className={`px-4 py-1.5 rounded-full text-[12.5px] font-bold transition-all cursor-pointer disabled:opacity-40 ${
                      getDefaultProvider() === p ? "bg-[var(--bf-g)] text-white" : "text-[var(--bf-ink2)] hover:bg-[var(--bf-inv)] hover:text-white"
                    }`}
                  >
                    {p === "gemini" ? "Gemini" : "SmartBot"}
                  </button>
                ))}
              </div>
              <span className="text-[12px] text-[var(--bf-ink3)] font-medium">
                Gemini: {prov.gemini_context_limit} · SmartBot: {prov.smartbot_context_limit}
              </span>
            </div>

            {/* Per-step config */}
            <div className="rounded-[14px] bg-[var(--bf-soft)] p-4">
              <p className="text-[12px] font-bold text-[var(--bf-ink3)] mb-3">CẤU HÌNH TỪNG BƯỚC</p>
              <div className="space-y-2">
                {Object.entries(prov.steps).map(([stepKey, stepInfo]) => {
                  const effProvider = getStepProvider(stepKey);
                  const effModel = getStepModel(stepKey);
                  return (
                    <div key={stepKey} className="flex items-center gap-3 py-1.5">
                      <span className="text-[13px] font-semibold w-[180px] shrink-0">{stepInfo.label}</span>
                      <div className="inline-flex gap-[2px] bg-[var(--bf-card)] rounded-full p-0.5">
                        {stepInfo.supports.map((p) => (
                          <button
                            key={p}
                            onClick={() => setDraft((d) => ({ ...d, [stepKey]: { ...d[stepKey], provider: p } }))}
                            className={`px-3 py-1 rounded-full text-[11.5px] font-bold transition-all cursor-pointer ${
                              effProvider === p ? "bg-[var(--bf-g)] text-white" : "text-[var(--bf-ink3)] hover:bg-[var(--bf-n1)]"
                            }`}
                          >
                            {p === "gemini" ? "Gemini" : "SmartBot"}
                          </button>
                        ))}
                      </div>
                      {effProvider === "gemini" && (
                        <SelectMenu
                          ariaLabel="Model"
                          value={effModel}
                          options={["V Flash", "V Swift", "V Pro"].map((m) => ({ value: m, label: m }))}
                          onChange={(model_alias) => setDraft((d) => ({ ...d, [stepKey]: { ...d[stepKey], model_alias } }))}
                          className="h-[28px] rounded-[8px] pl-2 pr-1.5 bg-[var(--bf-card)] text-[11px] font-bold text-[var(--bf-vit)]"
                        />
                      )}
                      {effProvider === "gemini" && (
                        <>
                          <span className="text-[10px] text-[var(--bf-ink3)] font-mono">{stepInfo.model_name}</span>
                          <input
                            type="number"
                            value={getStepMaxTokens(stepKey)}
                            onChange={(e) => setDraft((d) => ({ ...d, [stepKey]: { ...d[stepKey], max_tokens: parseInt(e.target.value) || 4000 } }))}
                            className="w-[80px] rounded-[8px] bg-[var(--bf-card)] border border-[var(--bf-line)] px-2 py-1 text-[11px] font-mono text-center"
                            title="Max output tokens"
                          />
                        </>
                      )}
                      <span className="text-[10px] text-[var(--bf-ink3)]">tokens</span>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Save button */}
            <div className="flex items-center gap-3">
              <button
                onClick={() => saveMutation.mutate()}
                disabled={!hasDraftChanges || saveMutation.isPending}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full text-[13px] font-bold bg-[var(--bf-g)] text-white hover:opacity-90 transition-all disabled:opacity-40 cursor-pointer"
              >
                {saveMutation.isPending ? <Loader2 className="size-4 animate-spin" /> : <Save className="size-4" />}
                Lưu cấu hình
              </button>
              {hasDraftChanges && (
                <span className="text-[12px] text-[var(--bf-amt)] font-semibold">Có thay đổi chưa lưu</span>
              )}
              {saveMutation.isSuccess && !hasDraftChanges && (
                <span className="text-[12.5px] font-semibold text-[var(--bf-g)]">
                  Đã lưu. Áp dụng cho phân tích tiếp theo.
                </span>
              )}
            </div>
          </div>
        ) : null}
      </div>

      {/* Gemini Model Config — only show if any step uses Gemini */}
      {prov && Object.values(prov.steps || {}).some((s: any) => s.provider === "gemini") && (
        <GeminiModelConfig />
      )}

    </div>
  );
}


/* ── Gemini Model Config ── */

function GeminiModelConfig() {
  const queryClient = useQueryClient();
  const [customModel, setCustomModel] = useState("");
  const [testResult, setTestResult] = useState<{ success?: boolean; response?: string; error?: string; duration_s?: number } | null>(null);

  const modelsQuery = useQuery<GeminiModelsInfo>({
    queryKey: ["gemini-models"],
    queryFn: async () => (await apiClient.get("/monitoring/gemini-models")).data,
  });

  const setModelMutation = useMutation({
    mutationFn: async ({ alias, model_name }: { alias: string; model_name: string }) =>
      (await apiClient.post("/monitoring/gemini-models", { alias, model_name })).data,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["gemini-models"] }),
  });

  const testMutation = useMutation({
    mutationFn: async (model_name: string) =>
      (await apiClient.post("/monitoring/gemini-models/test", { model_name })).data,
    onSuccess: (data) => setTestResult(data),
  });

  const info = modelsQuery.data;
  if (!info) return null;

  const aliases = ["V Flash", "V Swift", "V Pro"];

  return (
    <div className="bg-[var(--bf-card)] rounded-[22px] p-5">
      <header className="flex items-center gap-2 mb-4">
        <Zap className="size-4 text-[var(--bf-g)]" />
        <h2 className="text-[15px] font-bold tracking-[-0.01em]">Gemini Model</h2>
      </header>

      {/* Alias → Model mapping */}
      <div className="space-y-2.5 mb-4">
        {aliases.map((alias) => {
          const current = info.current_mapping[alias] || "?";
          return (
            <div key={alias} className="flex items-center gap-3">
              <span className="text-[13px] font-bold w-[80px] shrink-0">{alias}</span>
              <SelectMenu
                ariaLabel={alias}
                value={current}
                options={info.available_models.map((m) => ({
                  value: m.name,
                  label: m.input_tokens ? `${m.name} (${Math.round(m.input_tokens / 1000)}K in)` : m.name,
                }))}
                onChange={(model_name) => setModelMutation.mutate({ alias, model_name })}
                className="flex-1 h-[38px] rounded-[10px] text-[12.5px]"
              />
            </div>
          );
        })}
      </div>

      {/* Custom model input + Test */}
      <div className="rounded-[14px] bg-[var(--bf-soft)] p-4">
        <p className="text-[12px] font-bold text-[var(--bf-ink3)] mb-2">THỬ MODEL MỚI</p>
        <div className="flex gap-2">
          <input
            value={customModel}
            onChange={(e) => setCustomModel(e.target.value)}
            placeholder="Nhập tên model, VD: gemini-3.8-flash"
            className="flex-1 rounded-[10px] bg-[var(--bf-card)] border-[1.5px] border-[var(--bf-line)] px-3 py-2 text-[12.5px] font-medium focus:border-[var(--bf-g)] outline-none"
          />
          <button
            onClick={() => customModel && testMutation.mutate(customModel)}
            disabled={!customModel || testMutation.isPending}
            className="px-4 py-2 rounded-full text-[12.5px] font-bold bg-[var(--bf-g)] text-white hover:opacity-90 transition-all disabled:opacity-50 cursor-pointer shrink-0"
          >
            {testMutation.isPending ? <Loader2 className="size-3.5 animate-spin" /> : "Test"}
          </button>
        </div>

        {testResult && (
          <div className={`mt-3 rounded-[10px] p-3 text-[12.5px] font-medium ${
            testResult.success ? "bg-[var(--bf-g2)] text-[var(--bf-gd)]" : "bg-[var(--bf-redbg)] text-[var(--bf-redt)]"
          }`}>
            {testResult.success ? (
              <>
                <span className="font-bold">OK</span> — &quot;{testResult.response}&quot; ({testResult.duration_s}s)
                <div className="flex gap-2 mt-2">
                  {aliases.map((alias) => (
                    <button
                      key={alias}
                      onClick={() => { setModelMutation.mutate({ alias, model_name: customModel }); setTestResult(null); }}
                      className="px-3 py-1 rounded-full text-[11px] font-bold bg-[var(--bf-g)] text-white hover:opacity-90 cursor-pointer"
                    >
                      Apply → {alias}
                    </button>
                  ))}
                </div>
              </>
            ) : (
              <><span className="font-bold">Lỗi</span> — {testResult.error}</>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
