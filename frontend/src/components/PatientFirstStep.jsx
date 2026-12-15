import React, { useState, useEffect, useRef } from 'react';
import {
  Search,
  UserPlus,
  UserCheck,
  Phone,
  MapPin,
  ArrowRight,
  Stethoscope,
  AlertCircle,
  Users
} from 'lucide-react';
import { posSound } from '../utils/sound';

export default function PatientFirstStep({
  customers = [],
  canAddPatient = true,
  onSelectPatient,
  onOpenNewPatient,
  onSwitchMethod,
  canSwitchMethod = false
}) {
  const [query, setQuery] = useState('');
  const [selectedIndex, setSelectedIndex] = useState(0);
  const inputRef = useRef(null);
  const rowRefs = useRef([]);

  useEffect(() => {
    setTimeout(() => inputRef.current?.focus(), 60);
  }, []);

  const q = query.trim().toLowerCase();
  const filtered = q
    ? customers.filter(
        (c) =>
          c.name?.toLowerCase().includes(q) ||
          c.mobile?.includes(q) ||
          c.alternatePhone?.includes(q) ||
          c.customerId?.toLowerCase().includes(q) ||
          (c.id && String(c.id).toLowerCase().includes(q)) ||
          c.address?.toLowerCase().includes(q)
      )
    : customers.slice(0, 25);

  useEffect(() => {
    setSelectedIndex(0);
  }, [query]);

  const handleKeyDown = (e) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (filtered.length > 0) {
        setSelectedIndex((prev) => {
          const next = (prev + 1) % filtered.length;
          rowRefs.current[next]?.scrollIntoView({ block: 'nearest' });
          return next;
        });
      }
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      if (filtered.length > 0) {
        setSelectedIndex((prev) => {
          const next = (prev - 1 + filtered.length) % filtered.length;
          rowRefs.current[next]?.scrollIntoView({ block: 'nearest' });
          return next;
        });
      }
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (filtered[selectedIndex]) {
        posSound.playClick();
        onSelectPatient(filtered[selectedIndex]);
      } else if (canAddPatient) {
        posSound.playClick();
        onOpenNewPatient(query.trim());
      }
    }
  };

  return (
    <div className="flex-1 overflow-y-auto p-6 lg:p-8 bg-slate-100/80 select-none animate-fade-in">
      <div className="max-w-4xl mx-auto space-y-5">
        {/* Header Card */}
        <div className="bg-white rounded-3xl p-6 border border-slate-200 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-blue-600 to-indigo-600 text-white flex items-center justify-center shadow-md">
              <UserCheck className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-200 text-[10px] font-extrabold uppercase">
                  Method 2 • Patient First
                </span>
              </div>
              <h2 className="text-xl font-black text-slate-900 tracking-tight mt-1">
                Select or Register Patient Before Billing
              </h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Choose an existing patient or add a new patient profile. The bill will be automatically linked to them.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 self-start sm:self-center">
            {canSwitchMethod && (
              <button
                type="button"
                onClick={() => {
                  posSound.playClick();
                  onSwitchMethod && onSwitchMethod();
                }}
                className="px-3.5 py-2 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-xs font-bold text-slate-700 transition"
              >
                Switch Method
              </button>
            )}
            <button
              type="button"
              disabled={!canAddPatient}
              onClick={() => {
                posSound.playClick();
                onOpenNewPatient(query.trim());
              }}
              title={!canAddPatient ? 'You do not have permission to add patients' : 'Register a new patient'}
              className="px-4 py-2.5 bg-blue-600 hover:bg-blue-700 disabled:opacity-40 disabled:cursor-not-allowed text-white text-xs font-extrabold rounded-xl shadow-sm transition flex items-center gap-2"
            >
              <UserPlus className="w-4 h-4" />
              <span>Add New Patient</span>
            </button>
          </div>
        </div>

        {/* Search & Results Panel */}
        <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="p-4 border-b border-slate-200 bg-slate-50/70">
            <div className="relative">
              <Search className="w-4 h-4 text-blue-600 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                ref={inputRef}
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Search patient by name, mobile number, patient ID, or address..."
                className="w-full pl-10 pr-4 py-3 bg-white border border-slate-300 rounded-2xl text-sm font-semibold text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
              />
            </div>
          </div>

          <div className="max-h-[52vh] overflow-y-auto divide-y divide-slate-100">
            {filtered.length === 0 ? (
              <div className="py-12 px-6 text-center space-y-3">
                <div className="w-12 h-12 rounded-2xl bg-slate-100 text-slate-400 flex items-center justify-center mx-auto">
                  <Users className="w-6 h-6" />
                </div>
                <div>
                  <p className="text-sm font-bold text-slate-800">
                    {query.trim() ? `No patients matching "${query}"` : 'No registered patients found'}
                  </p>
                  <p className="text-xs text-slate-500 mt-0.5">
                    {canAddPatient
                      ? 'Create a new patient profile to immediately proceed with billing.'
                      : 'Contact an administrator or receptionist to register new patients.'}
                  </p>
                </div>
                {canAddPatient && (
                  <button
                    type="button"
                    onClick={() => {
                      posSound.playClick();
                      onOpenNewPatient(query.trim());
                    }}
                    className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white text-xs font-extrabold rounded-xl transition"
                  >
                    <UserPlus className="w-4 h-4" />
                    <span>Register "{query.trim() || 'New Patient'}" &amp; Open Billing</span>
                  </button>
                )}
              </div>
            ) : (
              filtered.map((c, idx) => {
                const isSelected = idx === selectedIndex;
                const due = Number(c.outstandingBalance || 0);
                return (
                  <div
                    key={c.id || c.customerId || idx}
                    ref={(el) => (rowRefs.current[idx] = el)}
                    onMouseEnter={() => setSelectedIndex(idx)}
                    onClick={() => {
                      posSound.playClick();
                      onSelectPatient(c);
                    }}
                    className={`px-5 py-3.5 cursor-pointer transition flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${
                      isSelected ? 'bg-blue-50/80 border-l-4 border-blue-600' : 'hover:bg-slate-50'
                    }`}
                  >
                    <div className="flex items-start gap-3 min-w-0">
                      <div
                        className={`w-10 h-10 rounded-xl font-black text-sm flex items-center justify-center uppercase shrink-0 ${
                          isSelected ? 'bg-blue-600 text-white' : 'bg-blue-100 text-blue-700'
                        }`}
                      >
                        {c.name?.charAt(0) || 'P'}
                      </div>
                      <div className="min-w-0 space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-sm font-extrabold text-slate-900 truncate">{c.name}</span>
                          <span className="text-[11px] font-mono text-slate-500 bg-slate-100 px-1.5 py-0.5 rounded">
                            {c.customerId || c.id}
                          </span>
                          {c.customerType && (
                            <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-700">
                              {c.customerType}
                            </span>
                          )}
                        </div>
                        <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500">
                          {c.mobile && (
                            <span className="flex items-center gap-1 font-mono">
                              <Phone className="w-3 h-3 text-slate-400" />
                              {c.mobile}
                            </span>
                          )}
                          {c.address && (
                            <span className="flex items-center gap-1 truncate max-w-xs">
                              <MapPin className="w-3 h-3 text-slate-400 shrink-0" />
                              {c.address}
                            </span>
                          )}
                          {c.doctorName && (
                            <span className="flex items-center gap-1 text-blue-700 font-medium">
                              <Stethoscope className="w-3 h-3" />
                              {c.doctorName}
                            </span>
                          )}
                        </div>
                        {c.allergies && (
                          <div className="text-[11px] text-rose-700 font-semibold flex items-center gap-1">
                            <AlertCircle className="w-3 h-3" />
                            <span>Allergies: {c.allergies}</span>
                          </div>
                        )}
                      </div>
                    </div>

                    <div className="flex items-center gap-3 self-end sm:self-center shrink-0">
                      {due > 0 && (
                        <span className="text-xs font-mono font-bold text-amber-800 bg-amber-100 px-2.5 py-1 rounded-lg border border-amber-200">
                          Due: ₹{due.toFixed(2)}
                        </span>
                      )}
                      <span className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-900 group-hover:bg-blue-600 text-white text-xs font-bold">
                        <span>Start Billing</span>
                        <ArrowRight className="w-3.5 h-3.5" />
                      </span>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
