import React from 'react';
import { Activity, ArrowLeft } from 'lucide-react';

export default function FormModalBackButton({ onBack, disabled = false }) {
  return (
    <div className="flex items-center gap-2.5 shrink-0">
      <button
        type="button"
        onClick={onBack}
        disabled={disabled}
        aria-label="Go back"
        title="Back"
        className="w-9 h-9 rounded-xl bg-white/15 hover:bg-white/25 border border-white/20 text-white flex items-center justify-center transition active:scale-95 disabled:opacity-50"
      >
        <ArrowLeft className="w-4 h-4" />
      </button>
      <div className="flex items-center gap-2 pr-2 border-r border-white/20">
        <div className="w-8 h-8 rounded-xl bg-white/15 border border-white/20 flex items-center justify-center">
          <Activity className="w-5 h-5 text-white" />
        </div>
        <span className="hidden sm:inline text-[11px] font-black tracking-wide text-white">AAROGYAM</span>
      </div>
    </div>
  );
}
