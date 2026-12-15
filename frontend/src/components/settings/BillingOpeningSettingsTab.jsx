import React, { useState, useEffect } from 'react';
import {
  Save,
  ArrowUp,
  ArrowDown,
  ShieldCheck,
  AlertTriangle,
  CheckCircle2,
  SlidersHorizontal,
  Users,
  ShoppingCart,
  UserCheck,
  LayoutGrid,
  RefreshCw
} from 'lucide-react';
import { api } from '../../api';
import { useAuth } from '../../context/AuthContext';
import { posSound } from '../../utils/sound';

const METHOD_DISPLAY = {
  direct_billing: {
    id: 'direct_billing',
    badge: 'Method 1',
    name: 'Direct Billing',
    desc: 'Open POS screen immediately with medicine search, patient/walk-in selection, discounts, GST & checkout.',
    icon: ShoppingCart,
    color: 'text-emerald-700 bg-emerald-50 border-emerald-200',
  },
  patient_first: {
    id: 'patient_first',
    badge: 'Method 2',
    name: 'Patient First',
    desc: 'Search & select an existing patient or register a new patient first, then open billing linked to that patient.',
    icon: UserCheck,
    color: 'text-blue-700 bg-blue-50 border-blue-200',
  },
  billing_dashboard: {
    id: 'billing_dashboard',
    badge: 'Method 3',
    name: 'Billing Dashboard',
    desc: 'Open Billing Hub with New Billing, Existing Bills, and Return / Refund options.',
    icon: LayoutGrid,
    color: 'text-violet-700 bg-violet-50 border-violet-200',
  },
};

const DEFAULT_CONFIG = {
  methods: {
    direct_billing: { enabled: true, order: 1 },
    patient_first: { enabled: true, order: 2 },
    billing_dashboard: { enabled: true, order: 3 },
  },
  defaultMethod: 'direct_billing',
  methodOrder: ['direct_billing', 'patient_first', 'billing_dashboard'],
  rolePolicies: {},
};

function computePreviewSummary(enabledList, defaultVal) {
  if (enabledList.length === 0) {
    return { label: 'Blocked — 0 methods enabled', tone: 'bg-rose-50 text-rose-700 border-rose-200' };
  }
  if (enabledList.length === 1) {
    const only = METHOD_DISPLAY[enabledList[0]]?.name || enabledList[0];
    return { label: `Opens "${only}" directly`, tone: 'bg-emerald-50 text-emerald-700 border-emerald-200' };
  }
  if (defaultVal && enabledList.includes(defaultVal)) {
    const defName = METHOD_DISPLAY[defaultVal]?.name || defaultVal;
    return { label: `Default: "${defName}" (${enabledList.length} allowed)`, tone: 'bg-teal-50 text-teal-700 border-teal-200' };
  }
  return { label: `Shows Method Selection (${enabledList.length} options)`, tone: 'bg-amber-50 text-amber-800 border-amber-200' };
}

export default function BillingOpeningSettingsTab() {
  const { refreshBillingOpeningPolicy } = useAuth();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [config, setConfig] = useState(DEFAULT_CONFIG);
  const [roles, setRoles] = useState([]);
  const [feedback, setFeedback] = useState(null);

  const loadData = async () => {
    try {
      setLoading(true);
      const res = await api.getAdminBillingOpeningSettings();
      if (res?.success) {
        setConfig(res.config || DEFAULT_CONFIG);
        setRoles(res.roles || []);
      }
    } catch (err) {
      setFeedback({ type: 'error', msg: err.message || 'Failed to load billing opening settings.' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const enabledGlobalMethods = (config.methodOrder || []).filter(
    (id) => config.methods?.[id]?.enabled
  );

  const toggleGlobalMethod = (methodId) => {
    posSound.playClick();
    setConfig((prev) => {
      const nextEnabled = !prev.methods?.[methodId]?.enabled;
      const nextMethods = {
        ...prev.methods,
        [methodId]: { ...(prev.methods?.[methodId] || {}), enabled: nextEnabled },
      };
      let nextDefault = prev.defaultMethod;
      if (!nextEnabled && nextDefault === methodId) {
        nextDefault = null;
      }

      // Keep custom role policies consistent if a globally disabled method was set as role default
      const nextRolePolicies = { ...(prev.rolePolicies || {}) };
      if (!nextEnabled) {
        Object.keys(nextRolePolicies).forEach((roleId) => {
          const rp = nextRolePolicies[roleId];
          if (rp && rp.defaultMethod === methodId) {
            nextRolePolicies[roleId] = { ...rp, defaultMethod: 'inherit' };
          }
        });
      }

      return {
        ...prev,
        methods: nextMethods,
        defaultMethod: nextDefault,
        rolePolicies: nextRolePolicies,
      };
    });
  };

  const moveGlobalOrder = (idx, delta) => {
    const targetIdx = idx + delta;
    if (targetIdx < 0 || targetIdx >= config.methodOrder.length) return;
    posSound.playClick();
    setConfig((prev) => {
      const nextOrder = [...prev.methodOrder];
      const [moved] = nextOrder.splice(idx, 1);
      nextOrder.splice(targetIdx, 0, moved);
      const nextMethods = { ...prev.methods };
      nextOrder.forEach((mid, i) => {
        nextMethods[mid] = { ...(nextMethods[mid] || { enabled: true }), order: i + 1 };
      });
      return { ...prev, methodOrder: nextOrder, methods: nextMethods };
    });
  };

  const getRolePolicy = (roleId) => {
    const existing = config.rolePolicies?.[roleId];
    if (existing) return existing;
    return {
      useGlobal: true,
      allowedMethods: [...enabledGlobalMethods],
      defaultMethod: 'inherit',
      methodOrder: [...(config.methodOrder || DEFAULT_CONFIG.methodOrder)],
    };
  };

  const updateRolePolicy = (roleId, updater) => {
    setConfig((prev) => {
      const cur = prev.rolePolicies?.[roleId] || {
        useGlobal: true,
        allowedMethods: (prev.methodOrder || []).filter((m) => prev.methods?.[m]?.enabled),
        defaultMethod: 'inherit',
        methodOrder: [...(prev.methodOrder || DEFAULT_CONFIG.methodOrder)],
      };
      const updated = typeof updater === 'function' ? updater(cur, prev) : { ...cur, ...updater };
      return {
        ...prev,
        rolePolicies: {
          ...(prev.rolePolicies || {}),
          [roleId]: updated,
        },
      };
    });
  };

  const toggleRoleMethod = (roleId, methodId) => {
    posSound.playClick();
    updateRolePolicy(roleId, (cur) => {
      const allowedSet = new Set(cur.allowedMethods || []);
      if (allowedSet.has(methodId)) {
        allowedSet.delete(methodId);
      } else {
        allowedSet.add(methodId);
      }
      const nextAllowed = (cur.methodOrder || config.methodOrder).filter((m) => allowedSet.has(m));
      let nextDefault = cur.defaultMethod;
      if (nextDefault !== 'inherit' && nextDefault && !nextAllowed.includes(nextDefault)) {
        nextDefault = null;
      }
      return { ...cur, allowedMethods: nextAllowed, defaultMethod: nextDefault };
    });
  };

  const moveRoleOrder = (roleId, idx, delta) => {
    posSound.playClick();
    updateRolePolicy(roleId, (cur) => {
      const baseOrder = [...(cur.methodOrder || config.methodOrder)];
      const targetIdx = idx + delta;
      if (targetIdx < 0 || targetIdx >= baseOrder.length) return cur;
      const [moved] = baseOrder.splice(idx, 1);
      baseOrder.splice(targetIdx, 0, moved);
      return { ...cur, methodOrder: baseOrder };
    });
  };

  const handleSave = async () => {
    setSaving(true);
    setFeedback(null);
    try {
      const res = await api.updateAdminBillingOpeningSettings(config);
      if (res?.success) {
        setConfig(res.config || config);
        await refreshBillingOpeningPolicy();
        posSound.playSuccess();
        setFeedback({ type: 'success', msg: 'Billing opening methods & role rules saved and applied.' });
      }
    } catch (err) {
      posSound.playWarning();
      setFeedback({ type: 'error', msg: err.message || 'Failed to save billing opening configuration.' });
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="bg-white rounded-2xl p-10 border border-slate-200 flex items-center justify-center gap-2 text-xs font-bold text-slate-500">
        <RefreshCw className="w-4 h-4 animate-spin text-emerald-600" />
        <span>Loading Billing Opening Configuration...</span>
      </div>
    );
  }

  const globalPreview = computePreviewSummary(enabledGlobalMethods, config.defaultMethod);

  return (
    <div className="space-y-6">
      {feedback && (
        <div
          className={`p-3.5 rounded-2xl border text-xs font-bold flex items-center gap-2.5 animate-fade-in ${
            feedback.type === 'error'
              ? 'bg-rose-50 text-rose-800 border-rose-200'
              : 'bg-emerald-50 text-emerald-800 border-emerald-200'
          }`}
        >
          {feedback.type === 'error' ? (
            <AlertTriangle className="w-4 h-4 text-rose-600 shrink-0" />
          ) : (
            <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
          )}
          <span>{feedback.msg}</span>
        </div>
      )}

      {/* Global Methods Configuration */}
      <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm space-y-5">
        <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-700 flex items-center justify-center">
              <SlidersHorizontal className="w-4 h-4" />
            </div>
            <div>
              <h3 className="font-extrabold text-sm text-slate-900">
                Billing Opening Methods &amp; Display Order
              </h3>
              <p className="text-xs text-slate-500">
                Enable or disable billing entry workflows, control display order, and choose the default opening screen.
              </p>
            </div>
          </div>
          <span className={`px-3 py-1 rounded-full border text-[11px] font-bold ${globalPreview.tone}`}>
            {globalPreview.label}
          </span>
        </div>

        <div className="space-y-3">
          {(config.methodOrder || []).map((mid, idx) => {
            const meta = METHOD_DISPLAY[mid];
            if (!meta) return null;
            const Icon = meta.icon;
            const enabled = Boolean(config.methods?.[mid]?.enabled);
            const isDefault = config.defaultMethod === mid;

            return (
              <div
                key={mid}
                className={`p-4 rounded-2xl border transition flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${
                  enabled
                    ? 'bg-white border-slate-200 shadow-2xs'
                    : 'bg-slate-50/70 border-slate-200/70 opacity-75'
                }`}
              >
                <div className="flex items-start gap-3">
                  <div className="flex flex-col items-center gap-1 pt-0.5">
                    <button
                      type="button"
                      onClick={() => moveGlobalOrder(idx, -1)}
                      disabled={idx === 0}
                      className="p-1 rounded-lg border border-slate-200 bg-slate-50 hover:bg-slate-100 disabled:opacity-30 text-slate-600"
                      title="Move up"
                    >
                      <ArrowUp className="w-3 h-3" />
                    </button>
                    <span className="text-[10px] font-mono font-bold text-slate-400">#{idx + 1}</span>
                    <button
                      type="button"
                      onClick={() => moveGlobalOrder(idx, 1)}
                      disabled={idx === config.methodOrder.length - 1}
                      className="p-1 rounded-lg border border-slate-200 bg-slate-50 hover:bg-slate-100 disabled:opacity-30 text-slate-600"
                      title="Move down"
                    >
                      <ArrowDown className="w-3 h-3" />
                    </button>
                  </div>

                  <div className={`w-10 h-10 rounded-xl border flex items-center justify-center shrink-0 ${meta.color}`}>
                    <Icon className="w-5 h-5" />
                  </div>

                  <div className="space-y-0.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-[10px] font-extrabold uppercase tracking-wider px-2 py-0.5 rounded-full bg-slate-100 text-slate-700">
                        {meta.badge}
                      </span>
                      <span className="text-xs font-extrabold text-slate-900">{meta.name}</span>
                      {isDefault && enabled && (
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 border border-emerald-200">
                          Default
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-slate-500 leading-relaxed">{meta.desc}</p>
                  </div>
                </div>

                <label className="flex items-center gap-2.5 cursor-pointer shrink-0 self-end sm:self-center">
                  <span className={`text-xs font-bold ${enabled ? 'text-emerald-700' : 'text-slate-400'}`}>
                    {enabled ? 'Enabled' : 'Disabled'}
                  </span>
                  <div className="relative">
                    <input
                      type="checkbox"
                      className="sr-only"
                      checked={enabled}
                      onChange={() => toggleGlobalMethod(mid)}
                    />
                    <div className={`w-10 h-5 rounded-full transition-colors ${enabled ? 'bg-emerald-500' : 'bg-slate-300'}`} />
                    <div
                      className={`absolute top-0.5 left-0.5 w-4 h-4 bg-white rounded-full shadow transition-transform ${
                        enabled ? 'translate-x-5' : ''
                      }`}
                    />
                  </div>
                </label>
              </div>
            );
          })}
        </div>

        {/* Default Method Selector */}
        <div className="pt-2 border-t border-slate-100 grid grid-cols-1 sm:grid-cols-2 gap-4 items-center">
          <div>
            <label className="block text-xs font-bold text-slate-800 mb-1">
              Default Opening Method (Global)
            </label>
            <p className="text-[11px] text-slate-500">
              If only 1 method is enabled, it opens automatically. If multiple are enabled and &ldquo;No Default&rdquo; is chosen, users see a selection screen.
            </p>
          </div>
          <select
            value={config.defaultMethod || ''}
            onChange={(e) => setConfig((prev) => ({ ...prev, defaultMethod: e.target.value || null }))}
            className="w-full px-3 py-2 border border-slate-300 rounded-xl bg-white text-xs font-semibold text-slate-800"
          >
            <option value="">No Default — Ask User on Billing Open</option>
            {enabledGlobalMethods.map((mid) => (
              <option key={mid} value={mid}>
                {METHOD_DISPLAY[mid]?.badge}: {METHOD_DISPLAY[mid]?.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Role-Based Overrides */}
      <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm space-y-4">
        <div className="flex items-center gap-2.5 border-b border-slate-100 pb-3">
          <div className="w-9 h-9 rounded-xl bg-indigo-50 border border-indigo-200 text-indigo-700 flex items-center justify-center">
            <Users className="w-4 h-4" />
          </div>
          <div>
            <h3 className="font-extrabold text-sm text-slate-900">
              Role-Based Billing Opening Restrictions
            </h3>
            <p className="text-xs text-slate-500">
              Restrict which billing methods each role may access or assign a different default opening method per role.
            </p>
          </div>
        </div>

        <div className="space-y-3">
          {roles.map((r) => {
            const roleId = (r.id || r.code || '').toUpperCase().trim();
            const rp = getRolePolicy(roleId);
            const useGlobal = rp.useGlobal !== false;
            const roleOrder = rp.methodOrder || config.methodOrder;
            const effectiveAllowedForRole = useGlobal
              ? enabledGlobalMethods
              : roleOrder.filter((m) => config.methods?.[m]?.enabled && (rp.allowedMethods || []).includes(m));
            const effectiveDefaultForRole = useGlobal
              ? config.defaultMethod
              : rp.defaultMethod === 'inherit'
              ? config.defaultMethod
              : rp.defaultMethod;
            const preview = computePreviewSummary(effectiveAllowedForRole, effectiveDefaultForRole);

            return (
              <div key={roleId} className="p-4 rounded-2xl border border-slate-200 bg-slate-50/50 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2">
                      <ShieldCheck className="w-4 h-4 text-slate-700" />
                      <span className="text-xs font-extrabold text-slate-900">{r.name}</span>
                      <span className="text-[10px] font-mono text-slate-400">{roleId}</span>
                    </div>
                    {r.description && (
                      <p className="text-[11px] text-slate-500 mt-0.5 line-clamp-1">{r.description}</p>
                    )}
                  </div>

                  <div className="flex items-center gap-2.5">
                    <span className={`px-2.5 py-0.5 rounded-full border text-[10px] font-bold ${preview.tone}`}>
                      {preview.label}
                    </span>
                    <select
                      value={useGlobal ? 'global' : 'custom'}
                      onChange={(e) => {
                        const nextUseGlobal = e.target.value === 'global';
                        updateRolePolicy(roleId, (cur) => ({
                          ...cur,
                          useGlobal: nextUseGlobal,
                        }));
                      }}
                      className="px-2.5 py-1.5 border border-slate-300 rounded-xl bg-white text-xs font-bold text-slate-800"
                    >
                      <option value="global">Use Global Policy</option>
                      <option value="custom">Custom Role Policy</option>
                    </select>
                  </div>
                </div>

                {!useGlobal && (
                  <div className="pt-2 border-t border-slate-200/80 grid grid-cols-1 lg:grid-cols-3 gap-3 items-start">
                    <div className="lg:col-span-2 space-y-1.5">
                      <span className="text-[11px] font-bold text-slate-600 block">
                        Allowed Methods &amp; Order for {r.name}
                      </span>
                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                        {roleOrder.map((mid, mIdx) => {
                          const meta = METHOD_DISPLAY[mid];
                          const globallyOn = Boolean(config.methods?.[mid]?.enabled);
                          const checked = (rp.allowedMethods || []).includes(mid);
                          return (
                            <div
                              key={mid}
                              className={`p-2.5 rounded-xl border bg-white flex flex-col justify-between gap-2 ${
                                !globallyOn ? 'opacity-50 border-slate-200' : checked ? 'border-emerald-300' : 'border-slate-200'
                              }`}
                            >
                              <label className="flex items-start gap-2 cursor-pointer">
                                <input
                                  type="checkbox"
                                  checked={checked}
                                  disabled={!globallyOn}
                                  onChange={() => toggleRoleMethod(roleId, mid)}
                                  className="mt-0.5 rounded text-emerald-600 focus:ring-emerald-500"
                                />
                                <div>
                                  <div className="text-[11px] font-bold text-slate-900">{meta?.name}</div>
                                  {!globallyOn && (
                                    <div className="text-[10px] text-rose-600 font-semibold">Globally disabled</div>
                                  )}
                                </div>
                              </label>

                              <div className="flex items-center justify-between text-[10px] text-slate-400 pt-1 border-t border-slate-100">
                                <span className="font-mono">Order #{mIdx + 1}</span>
                                <div className="flex items-center gap-1">
                                  <button
                                    type="button"
                                    disabled={mIdx === 0}
                                    onClick={() => moveRoleOrder(roleId, mIdx, -1)}
                                    className="px-1.5 py-0.5 rounded bg-slate-100 hover:bg-slate-200 disabled:opacity-30 text-slate-700 font-bold"
                                  >
                                    ↑
                                  </button>
                                  <button
                                    type="button"
                                    disabled={mIdx === roleOrder.length - 1}
                                    onClick={() => moveRoleOrder(roleId, mIdx, 1)}
                                    className="px-1.5 py-0.5 rounded bg-slate-100 hover:bg-slate-200 disabled:opacity-30 text-slate-700 font-bold"
                                  >
                                    ↓
                                  </button>
                                </div>
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    </div>

                    <div>
                      <label className="text-[11px] font-bold text-slate-600 block mb-1.5">
                        Role Default Method
                      </label>
                      <select
                        value={rp.defaultMethod === null ? '' : rp.defaultMethod || 'inherit'}
                        onChange={(e) => {
                          const v = e.target.value;
                          updateRolePolicy(roleId, {
                            defaultMethod: v === '' ? null : v,
                          });
                        }}
                        className="w-full px-3 py-2 border border-slate-300 rounded-xl bg-white text-xs font-semibold text-slate-800"
                      >
                        <option value="inherit">Inherit Global Default</option>
                        <option value="">No Default — Show Selector</option>
                        {effectiveAllowedForRole.map((mid) => (
                          <option key={mid} value={mid}>
                            {METHOD_DISPLAY[mid]?.badge}: {METHOD_DISPLAY[mid]?.name}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={handleSave}
          disabled={saving}
          className="flex items-center gap-2 px-5 py-2.5 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-60 text-white text-xs font-bold rounded-xl shadow-sm transition"
        >
          <Save className="w-4 h-4" />
          <span>{saving ? 'Saving Configuration…' : 'Save Billing Opening Configuration'}</span>
        </button>
      </div>
    </div>
  );
}
