import React, { useState, useEffect } from 'react';
import {
  Receipt,
  History,
  RotateCcw,
  ArrowRight,
  LayoutGrid,
  TrendingUp,
  IndianRupee,
  Clock,
  Lock
} from 'lucide-react';
import { api } from '../api';
import { posSound } from '../utils/sound';

export default function BillingDashboardView({
  capabilities = {},
  onNewBilling,
  onExistingBills,
  onReturnRefund,
  onSwitchMethod,
  canSwitchMethod = false
}) {
  const [stats, setStats] = useState(null);

  useEffect(() => {
    let active = true;
    api.getBillingStats()
      .then((res) => {
        if (active && res?.success) {
          setStats(res.stats || res.metrics || null);
        }
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const canNewBilling = capabilities.canCreateBill !== false;
  const canExistingBills = capabilities.canViewBills !== false;
  const canReturns = capabilities.canAccessReturns !== false;

  const cards = [
    {
      id: 'new_billing',
      title: 'New Billing',
      subtitle: 'Launch POS counter to search medicines, compute GST & discounts, accept payment, and print invoice.',
      icon: Receipt,
      allowed: canNewBilling,
      onClick: onNewBilling,
      accentBg: 'bg-emerald-50 text-emerald-700',
      btnBg: 'bg-emerald-600 hover:bg-emerald-700 text-white',
      cta: 'Start New Bill',
    },
    {
      id: 'existing_bills',
      title: 'Existing Bills',
      subtitle: 'Search past sales invoices, reprint thermal/A4 receipts, collect due balances, or link walk-in bills.',
      icon: History,
      allowed: canExistingBills,
      onClick: onExistingBills,
      accentBg: 'bg-blue-50 text-blue-700',
      btnBg: 'bg-slate-900 hover:bg-slate-800 text-white',
      cta: 'Browse Invoices',
    },
    {
      id: 'return_refund',
      title: 'Return / Refund',
      subtitle: 'Process full bill, partial bill, or standalone patient medicine returns and issue refunds or credit notes.',
      icon: RotateCcw,
      allowed: canReturns,
      onClick: onReturnRefund,
      accentBg: 'bg-amber-50 text-amber-700',
      btnBg: 'bg-amber-600 hover:bg-amber-700 text-white',
      cta: 'Open Returns & Refunds',
    },
  ];

  return (
    <div className="flex-1 overflow-y-auto p-6 lg:p-8 bg-slate-100/80 select-none animate-fade-in">
      <div className="max-w-5xl mx-auto space-y-6">
        {/* Header Banner */}
        <div className="bg-white rounded-3xl p-6 border border-slate-200 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-violet-600 to-purple-600 text-white flex items-center justify-center shadow-md">
              <LayoutGrid className="w-6 h-6" />
            </div>
            <div>
              <span className="px-2 py-0.5 rounded-full bg-violet-50 text-violet-700 border border-violet-200 text-[10px] font-extrabold uppercase">
                Method 3 • Billing Dashboard
              </span>
              <h2 className="text-xl font-black text-slate-900 tracking-tight mt-1">
                Billing Operations Hub
              </h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Choose a billing operation to create an invoice, review existing bills, or handle returns &amp; refunds.
              </p>
            </div>
          </div>

          {canSwitchMethod && (
            <button
              type="button"
              onClick={() => {
                posSound.playClick();
                onSwitchMethod && onSwitchMethod();
              }}
              className="px-3.5 py-2 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-xs font-bold text-slate-700 transition self-start sm:self-center"
            >
              Switch Opening Method
            </button>
          )}
        </div>

        {/* Optional Live KPIs */}
        {stats && (
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="bg-white rounded-2xl p-4 border border-slate-200 shadow-2xs flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center">
                <TrendingUp className="w-5 h-5" />
              </div>
              <div>
                <div className="text-[11px] font-bold text-slate-400 uppercase">Today&apos;s Revenue</div>
                <div className="text-lg font-black text-slate-900 font-mono">
                  ₹{Number(stats.todaySales || stats.todayRevenue || 0).toFixed(2)}
                </div>
              </div>
            </div>
            <div className="bg-white rounded-2xl p-4 border border-slate-200 shadow-2xs flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center">
                <Receipt className="w-5 h-5" />
              </div>
              <div>
                <div className="text-[11px] font-bold text-slate-400 uppercase">Today&apos;s Bills</div>
                <div className="text-lg font-black text-slate-900 font-mono">
                  {stats.todayBillsCount ?? stats.todayCount ?? 0}
                </div>
              </div>
            </div>
            <div className="bg-white rounded-2xl p-4 border border-slate-200 shadow-2xs flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center">
                <Clock className="w-5 h-5" />
              </div>
              <div>
                <div className="text-[11px] font-bold text-slate-400 uppercase">Pending Dues</div>
                <div className="text-lg font-black text-slate-900 font-mono">
                  ₹{Number(stats.totalDueAmount || stats.pendingDues || 0).toFixed(2)}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Three Required Options */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {cards.map((c) => {
            const Icon = c.icon;
            return (
              <div
                key={c.id}
                className={`bg-white rounded-3xl p-6 border border-slate-200 shadow-sm flex flex-col justify-between space-y-5 ${
                  !c.allowed ? 'opacity-65' : 'hover:shadow-md transition-shadow'
                }`}
              >
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <div className={`w-11 h-11 rounded-2xl flex items-center justify-center ${c.accentBg}`}>
                      <Icon className="w-5 h-5" />
                    </div>
                    {!c.allowed && (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-slate-100 text-slate-500 text-[10px] font-bold">
                        <Lock className="w-3 h-3" />
                        Restricted
                      </span>
                    )}
                  </div>
                  <div>
                    <h3 className="text-base font-black text-slate-900">{c.title}</h3>
                    <p className="text-xs text-slate-500 mt-1 leading-relaxed">{c.subtitle}</p>
                  </div>
                </div>

                <button
                  type="button"
                  disabled={!c.allowed}
                  onClick={() => {
                    if (!c.allowed) return;
                    posSound.playClick();
                    c.onClick && c.onClick();
                  }}
                  className={`w-full py-2.5 px-4 rounded-xl text-xs font-extrabold transition flex items-center justify-center gap-2 disabled:opacity-40 disabled:cursor-not-allowed ${c.btnBg}`}
                >
                  <span>{c.allowed ? c.cta : 'Not Permitted for Role'}</span>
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
