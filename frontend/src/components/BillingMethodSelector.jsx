import React, { useEffect } from 'react';
import {
  ShoppingCart,
  UserCheck,
  LayoutGrid,
  ArrowRight,
  ShieldCheck,
  Sparkles
} from 'lucide-react';
import { posSound } from '../utils/sound';

const CARD_THEMES = {
  direct_billing: {
    icon: ShoppingCart,
    badge: 'Method 1',
    gradient: 'from-emerald-500 to-teal-600',
    softBg: 'bg-emerald-50',
    softBorder: 'border-emerald-200 hover:border-emerald-400',
    softText: 'text-emerald-700',
    btnClass: 'bg-emerald-600 hover:bg-emerald-700 text-white shadow-emerald-600/20',
  },
  patient_first: {
    icon: UserCheck,
    badge: 'Method 2',
    gradient: 'from-blue-500 to-indigo-600',
    softBg: 'bg-blue-50',
    softBorder: 'border-blue-200 hover:border-blue-400',
    softText: 'text-blue-700',
    btnClass: 'bg-blue-600 hover:bg-blue-700 text-white shadow-blue-600/20',
  },
  billing_dashboard: {
    icon: LayoutGrid,
    badge: 'Method 3',
    gradient: 'from-violet-500 to-purple-600',
    softBg: 'bg-violet-50',
    softBorder: 'border-violet-200 hover:border-violet-400',
    softText: 'text-violet-700',
    btnClass: 'bg-violet-600 hover:bg-violet-700 text-white shadow-violet-600/20',
  },
};

export default function BillingMethodSelector({
  methods = [],
  role = '',
  onSelectMethod,
  busyMethodId = null
}) {
  useEffect(() => {
    const handleKey = (e) => {
      const tag = document.activeElement?.tagName;
      if (['INPUT', 'TEXTAREA', 'SELECT'].includes(tag)) return;
      const num = Number(e.key);
      if (num >= 1 && num <= methods.length) {
        e.preventDefault();
        posSound.playClick();
        onSelectMethod(methods[num - 1].id);
      }
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [methods, onSelectMethod]);

  return (
    <div className="flex-1 overflow-y-auto p-6 lg:p-10 bg-slate-100/80 select-none animate-fade-in">
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="bg-white rounded-3xl p-6 border border-slate-200 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-emerald-600 to-teal-500 text-white flex items-center justify-center shadow-md">
              <Sparkles className="w-6 h-6" />
            </div>
            <div>
              <h2 className="text-xl font-black text-slate-900 tracking-tight">
                Choose Billing Opening Method
              </h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Select how you would like to begin your billing workflow. Press keys 1–{methods.length} for quick launch.
              </p>
            </div>
          </div>
          {role && (
            <div className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-100 border border-slate-200 text-[11px] font-bold text-slate-700 self-start sm:self-center">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />
              <span>Role: {role}</span>
            </div>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {methods.map((method, idx) => {
            const theme = CARD_THEMES[method.id] || CARD_THEMES.direct_billing;
            const Icon = theme.icon;
            const isBusy = busyMethodId === method.id;

            return (
              <div
                key={method.id}
                onClick={() => {
                  if (busyMethodId) return;
                  posSound.playClick();
                  onSelectMethod(method.id);
                }}
                className={`bg-white rounded-3xl p-6 border-2 ${theme.softBorder} shadow-sm hover:shadow-lg transition-all cursor-pointer flex flex-col justify-between space-y-5 group`}
              >
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <div className={`w-12 h-12 rounded-2xl bg-gradient-to-br ${theme.gradient} text-white flex items-center justify-center shadow-md group-hover:scale-105 transition-transform`}>
                      <Icon className="w-6 h-6" />
                    </div>
                    <div className="flex items-center gap-1.5">
                      <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-extrabold uppercase tracking-wider ${theme.softBg} ${theme.softText}`}>
                        {theme.badge}
                      </span>
                      <span className="px-2 py-0.5 rounded-lg bg-slate-100 border border-slate-200 text-[10px] font-mono font-bold text-slate-600">
                        {idx + 1}
                      </span>
                    </div>
                  </div>

                  <div>
                    <h3 className="text-base font-black text-slate-900">{method.name}</h3>
                    <p className="text-xs text-slate-500 mt-1 leading-relaxed">{method.description}</p>
                  </div>
                </div>

                <button
                  type="button"
                  disabled={Boolean(busyMethodId)}
                  className={`w-full py-2.5 px-4 rounded-xl text-xs font-extrabold transition flex items-center justify-center gap-2 shadow-sm disabled:opacity-60 ${theme.btnClass}`}
                >
                  <span>{isBusy ? 'Verifying Access…' : `Open ${method.shortName || method.name}`}</span>
                  <ArrowRight className="w-4 h-4" />
                </button>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
