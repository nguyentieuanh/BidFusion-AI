"use client";

import { useEffect, useState } from "react";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  const [m, setM] = useState(false);
  useEffect(() => setM(true), []);

  return (
    <div className="fixed inset-0 overflow-hidden flex" style={{ background: "linear-gradient(135deg, #0A1628 0%, #060C1A 40%, #081020 100%)" }}>
      <style>{`
        @keyframes spin-cw{to{transform:rotate(360deg)}}
        @keyframes spin-ccw{to{transform:rotate(-360deg)}}
        @keyframes dash{to{stroke-dashoffset:-120}}
        @keyframes breathe{0%,100%{transform:scale(1);box-shadow:0 0 50px rgba(0,102,204,.5),0 0 100px rgba(0,102,204,.2)}50%{transform:scale(1.14);box-shadow:0 0 70px rgba(0,102,204,.65),0 0 140px rgba(0,102,204,.3)}}
        @keyframes bob1{0%,100%{transform:translateY(0)}50%{transform:translateY(-10px)}}
        @keyframes bob2{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}
        @keyframes scan{0%{top:-2px;opacity:0}8%{opacity:1}92%{opacity:1}100%{top:calc(100% + 2px);opacity:0}}
        @keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}
        @keyframes card-in{from{opacity:0;transform:translateY(20px) scale(.96)}to{opacity:1;transform:none}}
        @keyframes ticker{0%{transform:translateX(0)}100%{transform:translateX(-50%)}}
        @keyframes glow{0%,100%{opacity:.5}50%{opacity:1}}
        .card-enter{animation:card-in .6s cubic-bezier(.3,.9,.3,1) forwards}
        .fc{background:rgba(255,255,255,.05);backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);border:1px solid rgba(255,255,255,.08);border-radius:16px;padding:14px;box-shadow:0 8px 32px rgba(0,0,0,.3)}
      `}</style>

      {/* Grid bg */}
      <div className="absolute inset-0 opacity-[.03]" style={{ backgroundImage:"linear-gradient(rgba(92,173,255,.8) 1px,transparent 1px),linear-gradient(90deg,rgba(92,173,255,.8) 1px,transparent 1px)", backgroundSize:"65px 65px" }}/>

      {/* Gradient blobs */}
      <div className="absolute rounded-full" style={{ width:600,height:600,top:"-10%",right:"10%",background:"radial-gradient(circle,rgba(0,102,204,.15) 0%,transparent 55%)" }}/>
      <div className="absolute rounded-full" style={{ width:500,height:500,bottom:"-5%",left:"30%",background:"radial-gradient(circle,rgba(92,173,255,.08) 0%,transparent 55%)" }}/>

      {/* ============ LEFT: Login form ============ */}
      <div className="relative z-30 w-[46%] flex items-center justify-center">
        <div className={`w-full max-w-[410px] px-6 ${m?"card-enter":"opacity-0"}`}>
          {/* Glow behind */}
          <div className="absolute -inset-8 rounded-[40px] -z-10" style={{ background:"radial-gradient(ellipse,rgba(0,102,204,.08) 0%,transparent 65%)" }}/>

          <div className="bg-white rounded-[22px] px-[36px] py-[32px] relative" style={{ boxShadow:"0 30px 80px rgba(0,0,0,.4),0 0 40px rgba(0,102,204,.06)" }}>
            {children}
          </div>

          <div className="flex items-center justify-center gap-4 mt-5 text-white/20 text-[10px] font-medium">
            <span className="flex items-center gap-1">
              <svg className="w-[10px] h-[10px]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round"><path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/></svg>
              Mã hóa đầu cuối
            </span>
            <span className="w-px h-2 bg-white/10"/>
            <span>ISO 27001</span>
            <span className="w-px h-2 bg-white/10"/>
            <span>VNPT Cloud</span>
          </div>
        </div>
      </div>

      {/* ============ RIGHT: Visual showcase ============ */}
      <div className="relative flex-1 flex items-center justify-center">
        {/* Center glow */}
        <div className="absolute rounded-full" style={{ width:650,height:650,background:"radial-gradient(circle,rgba(0,102,204,.14) 0%,transparent 55%)" }}/>

        {/* Ring 1 — large */}
        <svg className="absolute" width="540" height="540" style={{ left:"calc(50% - 270px)",top:"calc(50% - 270px)",animation:"spin-cw 30s linear infinite" }}>
          <circle cx="270" cy="270" r="260" fill="none" stroke="rgba(0,102,204,.1)" strokeWidth="1"/>
          <circle cx="270" cy="270" r="260" fill="none" stroke="rgba(92,173,255,.2)" strokeWidth="1.5" strokeDasharray="8 13" style={{ animation:"dash 10s linear infinite" }}/>
          <circle cx="530" cy="270" r="4" fill="#5CADFF"><animate attributeName="r" values="3;5.5;3" dur="2s" repeatCount="indefinite"/></circle>
          <circle cx="270" cy="10" r="3.5" fill="#0066CC"><animate attributeName="r" values="2.5;4.5;2.5" dur="2.4s" repeatCount="indefinite"/></circle>
          <circle cx="10" cy="270" r="3.5" fill="#8CC8FF"><animate attributeName="r" values="2.5;5;2.5" dur="2.1s" repeatCount="indefinite"/></circle>
          <circle cx="470" cy="70" r="3" fill="#5CADFF"><animate attributeName="r" values="2;4;2" dur="1.8s" repeatCount="indefinite"/></circle>
        </svg>
        {/* Ring 2 */}
        <svg className="absolute" width="360" height="360" style={{ left:"calc(50% - 180px)",top:"calc(50% - 180px)",animation:"spin-ccw 20s linear infinite" }}>
          <circle cx="180" cy="180" r="170" fill="none" stroke="rgba(0,102,204,.08)" strokeWidth="1"/>
          <circle cx="180" cy="180" r="170" fill="none" stroke="rgba(92,173,255,.16)" strokeWidth="1.5" strokeDasharray="6 10" style={{ animation:"dash 7s linear infinite" }}/>
          <circle cx="350" cy="180" r="3.5" fill="#5CADFF"><animate attributeName="r" values="2.5;4.5;2.5" dur="2s" repeatCount="indefinite"/></circle>
          <circle cx="50" cy="310" r="3" fill="#0066CC"><animate attributeName="r" values="2;4;2" dur="1.7s" repeatCount="indefinite"/></circle>
        </svg>
        {/* Ring 3 */}
        <svg className="absolute" width="180" height="180" style={{ left:"calc(50% - 90px)",top:"calc(50% - 90px)",animation:"spin-cw 14s linear infinite" }}>
          <circle cx="90" cy="90" r="80" fill="none" stroke="rgba(92,173,255,.1)" strokeWidth="1" strokeDasharray="4 8" style={{ animation:"dash 5s linear infinite" }}/>
          <circle cx="170" cy="90" r="2.5" fill="#8CC8FF"><animate attributeName="r" values="1.5;3.5;1.5" dur="1.5s" repeatCount="indefinite"/></circle>
        </svg>

        {/* AI Orb center — bigger */}
        <div className="absolute" style={{ left:"calc(50% - 38px)",top:"calc(50% - 38px)",width:76,height:76,borderRadius:"50%",background:"radial-gradient(circle at 35% 28%,#EAF4FF 0%,#8CC8FF 24%,#5CADFF 46%,#0066CC 100%)",animation:"breathe 3s ease-in-out infinite" }}>
          <div className="absolute" style={{ width:20,height:12,borderRadius:"50%",top:15,left:20,background:"radial-gradient(ellipse,rgba(255,255,255,.75),transparent)" }}/>
        </div>

        {/* ---- Floating cards ---- */}
        {m && <>
          {/* 1: Scan — top right, further out */}
          <div className="fc absolute" style={{ top:"calc(50% - 290px)",left:"calc(50% + 120px)",width:175,animation:"bob1 5.5s ease-in-out infinite" }}>
            <div className="text-[10px] font-bold text-white/40 uppercase tracking-widest mb-2">Đang phân tích</div>
            <div className="relative rounded-lg overflow-hidden h-[55px] mb-2" style={{ background:"rgba(255,255,255,.04)" }}>
              <div className="p-2 space-y-[5px]">
                {[92,70,55,82,48].map((w,i)=>(<div key={i} className="h-[3px] rounded-full" style={{ width:`${w}%`,background:i%2===1?"rgba(92,173,255,.3)":"rgba(255,255,255,.1)" }}/>))}
              </div>
              <div className="absolute left-0 right-0 h-[2px]" style={{ background:"linear-gradient(90deg,transparent,#5CADFF,transparent)",animation:"scan 2.4s ease-in-out infinite" }}/>
            </div>
            <div className="flex items-center gap-[6px]">
              <div className="w-[5px] h-[5px] rounded-full bg-[#5CADFF]" style={{ animation:"glow 1.5s ease-in-out infinite" }}/>
              <span className="text-[10px] font-semibold text-white/50">18 yêu cầu tìm thấy</span>
            </div>
          </div>

          {/* 2: Strategy — top left, further out */}
          <div className="fc absolute" style={{ top:"calc(50% - 260px)",left:"calc(50% - 300px)",width:160,animation:"bob2 5s ease-in-out .4s infinite" }}>
            <div className="text-[10px] font-bold text-white/40 uppercase tracking-widest mb-2">Chiến lược</div>
            {([["1","GT-001 Mạng LAN",true],["2","GT-005 Wi-Fi ĐH",true],["3","GT-003 Camera",false]] as const).map(([n,t,on])=>(
              <div key={n} className="flex items-center gap-[6px] mb-[5px]">
                <div className={`w-[18px] h-[18px] rounded-full grid place-items-center ${on?"bg-[#0066CC]/25":"bg-white/5"}`}>
                  <span className={`text-[8px] font-bold ${on?"text-[#5CADFF]":"text-white/25"}`}>{n}</span>
                </div>
                <span className={`text-[10px] font-semibold ${on?"text-white/60":"text-white/25"}`}>{t}</span>
              </div>
            ))}
          </div>

          {/* 3: Bar chart — bottom left, further out */}
          <div className="fc absolute" style={{ top:"calc(50% + 140px)",left:"calc(50% - 290px)",width:175,animation:"bob1 6s ease-in-out .8s infinite" }}>
            <div className="text-[10px] font-bold text-white/40 uppercase tracking-widest mb-2">Đối chiếu năng lực</div>
            <div className="flex items-end gap-[4px] h-[46px] mb-2">
              {[60,88,40,78,100,65,52,82].map((h,i)=>(
                <div key={i} className="flex-1 rounded-t-[2px] origin-bottom" style={{ height:`${h}%`,background:h>=78?"linear-gradient(to top,#0066CC,#5CADFF)":h>=50?"rgba(92,173,255,.28)":"rgba(255,255,255,.07)",animation:`grow .5s ease-out ${.07*i}s both` }}/>
              ))}
            </div>
            <div className="flex items-center justify-between">
              <span className="text-[18px] font-extrabold text-[#5CADFF] tracking-tight">78%</span>
              <span className="text-[9px] font-semibold text-white/30">khả năng trúng</span>
            </div>
          </div>

          {/* 4: Checklist — far right */}
          <div className="fc absolute" style={{ top:"calc(50% - 10px)",left:"calc(50% + 200px)",width:165,animation:"bob2 4.8s ease-in-out 1.6s infinite" }}>
            <div className="text-[10px] font-bold text-white/40 uppercase tracking-widest mb-2">Yêu cầu bắt buộc</div>
            {([["HĐ tương tự ≥ 10 tỷ",true],["CCNP ≥ 3 người",true],["ISO 27001",false],["Vốn CSH ≥ 5 tỷ",true]] as const).map(([t,ok])=>(
              <div key={t} className="flex items-center gap-[6px] mb-[5px]">
                <div className={`w-[13px] h-[13px] rounded-[3px] grid place-items-center shrink-0 ${ok?"bg-[#0066CC]":"border border-white/20 bg-white/5"}`}>
                  {ok&&<svg width="7" height="7" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="3.5" strokeLinecap="round"><path d="M5 12.5l5 5L20 7"/></svg>}
                </div>
                <span className={`text-[10px] font-medium ${ok?"text-white/60":"text-white/25"}`}>{t}</span>
              </div>
            ))}
          </div>

          {/* 5: Cost — bottom right, further */}
          <div className="fc absolute" style={{ top:"calc(50% + 200px)",left:"calc(50% + 100px)",width:155,animation:"bob1 6.5s ease-in-out 2s infinite" }}>
            <div className="text-[10px] font-bold text-white/40 uppercase tracking-widest mb-1">Chi phí dự thầu</div>
            <div className="text-[20px] font-extrabold text-white/85 tracking-tight leading-none">17.5 <span className="text-[10px] font-semibold text-white/35">tỷ</span></div>
            <div className="mt-[6px] h-[5px] rounded-full overflow-hidden" style={{ background:"rgba(255,255,255,.06)" }}>
              <div className="h-full rounded-full" style={{ width:"72%",background:"linear-gradient(90deg,#0066CC,#5CADFF)" }}/>
            </div>
            <div className="text-[8px] text-white/25 mt-[3px] font-medium">72% ngân sách ước tính</div>
          </div>
        </>}
      </div>

      {/* Ticker */}
      <div className="absolute bottom-0 left-0 right-0 h-[28px] overflow-hidden z-20" style={{ background:"linear-gradient(to top,rgba(0,0,0,.3),transparent)" }}>
        <div className="flex items-center h-full whitespace-nowrap" style={{ animation:"ticker 36s linear infinite" }}>
          {[0,1].map(r=><div key={r} className="flex items-center gap-8 mr-8">
            {["GT-001 Mạng LAN — 18.5 tỷ — Phân tích","GT-002 Data Center — 32 tỷ — Đối chiếu","GT-003 Camera AI — 8.5 tỷ — Mở thầu","GT-004 WAN — 45 tỷ — Đánh giá","GT-005 Wi-Fi ĐH — 12.8 tỷ — Phù hợp cao"].map(t=>
              <span key={t+r} className="text-[10px] font-medium text-white/15 flex items-center gap-2">
                <span className="w-1 h-1 rounded-full bg-[#5CADFF]/40"/>{t}
              </span>
            )}
          </div>)}
        </div>
      </div>
    </div>
  );
}
