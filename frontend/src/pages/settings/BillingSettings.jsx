import React, { useState, useEffect } from 'react';
import { Save, FileText, Upload, Trash2, Eye, SlidersHorizontal } from 'lucide-react';
import { api } from '../../api';
import { useSettings } from '../../context/SettingsContext';
import { posSound } from '../../utils/sound';
import BillingOpeningSettingsTab from '../../components/settings/BillingOpeningSettingsTab';

function Toggle({ label, desc, checked, onChange }) {
  return (
    <label className="flex items-start gap-3 cursor-pointer">
      <div className="relative mt-0.5">
        <input type="checkbox" className="sr-only" checked={checked} onChange={(e) => onChange(e.target.checked)} />
        <div className={`w-10 h-5 rounded-full transition-colors ${checked ? 'bg-emerald-500' : 'bg-slate-300'}`}></div>
        <div className={`absolute top-0.5 left-0.5 w-4 h-4 bg-white rounded-full shadow transition-transform ${checked ? 'translate-x-5' : ''}`}></div>
      </div>
      <div>
        <div className="text-xs font-bold text-slate-800">{label}</div>
        {desc && <div className="text-xs text-slate-500">{desc}</div>}
      </div>
    </label>
  );
}

export default function BillingSettings() {
  const { settings, updateCategory } = useSettings();
  const [activeTab, setActiveTab] = useState('billing'); // 'billing' | 'opening' | 'pdf'
  const [local, setLocal] = useState(() => settings?.billing || {});
  const [pdfLocal, setPdfLocal] = useState(() => settings?.pdf || {});
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (settings?.billing) setLocal(settings.billing);
    if (settings?.pdf) setPdfLocal(settings.pdf);
  }, [settings]);

  const field = (key, label, type = 'text', options = null) => (
    <div>
      <label className="block text-xs font-bold text-slate-700 mb-1">{label}</label>
      {options ? (
        <select value={local[key] ?? ''} onChange={(e) => setLocal({ ...local, [key]: e.target.value })}
          className="w-full px-3 py-2 border border-slate-300 rounded-xl bg-white text-xs font-medium">
          {options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select>
      ) : (
        <input type={type} value={local[key] ?? ''} onChange={(e) => {
          const val = type === 'number' ? (parseFloat(e.target.value) || 0) : e.target.value;
          setLocal({ ...local, [key]: val });
        }} className="w-full px-3 py-2 border border-slate-300 rounded-xl text-xs" />
      )}
    </div>
  );

  const pdfField = (key, label, placeholder = '', options = null) => (
    <div>
      <label className="block text-xs font-bold text-slate-700 mb-1">{label}</label>
      {options ? (
        <select value={pdfLocal[key] ?? ''} onChange={(e) => setPdfLocal({ ...pdfLocal, [key]: e.target.value })}
          className="w-full px-3 py-2 border border-slate-300 rounded-xl bg-white text-xs font-medium">
          {options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select>
      ) : (
        <input type="text" placeholder={placeholder} value={pdfLocal[key] ?? ''}
          onChange={(e) => setPdfLocal({ ...pdfLocal, [key]: e.target.value })}
          className="w-full px-3 py-2 border border-slate-300 rounded-xl text-xs" />
      )}
    </div>
  );

  const toggle = (key, label, desc) => (
    <Toggle key={key} label={label} desc={desc} checked={!!local[key]}
      onChange={(v) => setLocal({ ...local, [key]: v })} />
  );

  const pdfToggle = (key, label, desc) => (
    <Toggle key={key} label={label} desc={desc} checked={pdfLocal[key] !== false}
      onChange={(v) => setPdfLocal({ ...pdfLocal, [key]: v })} />
  );

  const handleLogoUpload = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 1024 * 1024) {
      alert('Logo file must be under 1 MB.');
      return;
    }
    const reader = new FileReader();
    reader.onload = () => setPdfLocal({ ...pdfLocal, logoDataUrl: String(reader.result || '') });
    reader.readAsDataURL(file);
  };

  const patientMethods = Array.isArray(local.patientEntryMethods) ? local.patientEntryMethods : [
    { id: 'existing_patient', name: 'Existing Patient', description: 'Select a registered patient.', flow: 'existing', enabled: true, order: 1 },
    { id: 'walk_in', name: 'Walk-in', description: 'Bill an unregistered walk-in customer.', flow: 'walk_in', enabled: true, order: 2 },
    { id: 'new_patient', name: 'New Patient Entry', description: 'Enter new patient details.', flow: 'new_patient', enabled: true, order: 3 },
    { id: 'appointment_patient', name: 'Appointment Patient', description: 'Use the existing-patient selection workflow for an appointment.', flow: 'existing', enabled: false, order: 4 },
    { id: 'doctor_referred', name: 'Doctor-Referred Patient', description: 'Use the existing-patient selection workflow for a doctor referral.', flow: 'existing', enabled: false, order: 5 },
    { id: 'emergency_patient', name: 'Emergency Patient', description: 'Use the walk-in workflow for an emergency patient.', flow: 'walk_in', enabled: false, order: 6 },
    { id: 'follow_up_patient', name: 'Follow-up Patient', description: 'Use the existing-patient selection workflow for a follow-up visit.', flow: 'existing', enabled: false, order: 7 },
    { id: 'home_visit_patient', name: 'Home-Visit Patient', description: 'Use the walk-in workflow for a home-visit patient.', flow: 'walk_in', enabled: false, order: 8 },
  ];
  const updatePatientMethods = (next) => setLocal((prev) => ({ ...prev, patientEntryMethods: next.map((method, index) => ({ ...method, order: index + 1 })) }));
  const addPatientMethod = () => {
    const id = `custom_${Date.now()}`;
    updatePatientMethods([...patientMethods, { id, name: 'New billing method', description: '', flow: 'existing', enabled: true }]);
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await updateCategory('billing', local);
      await updateCategory('pdf', pdfLocal);
      posSound.playSuccess();
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } catch (err) { alert('Save failed: ' + err.message); }
    finally { setSaving(false); }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-2 bg-white p-1.5 rounded-2xl border border-slate-200 w-fit">
        <button type="button" onClick={() => setActiveTab('billing')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition ${activeTab === 'billing' ? 'bg-slate-900 text-white shadow-xs' : 'text-slate-600 hover:bg-slate-100'}`}>
          Invoice &amp; Tax Rules
        </button>
        <button type="button" onClick={() => setActiveTab('opening')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition flex items-center gap-1.5 ${activeTab === 'opening' ? 'bg-slate-900 text-white shadow-xs' : 'text-slate-600 hover:bg-slate-100'}`}>
          <SlidersHorizontal className="w-3.5 h-3.5" />
          Billing Opening Methods
        </button>
        <button type="button" onClick={() => setActiveTab('pdf')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition flex items-center gap-1.5 ${activeTab === 'pdf' ? 'bg-slate-900 text-white shadow-xs' : 'text-slate-600 hover:bg-slate-100'}`}>
          <FileText className="w-3.5 h-3.5" />
          PDF Design, Logo &amp; Formatting
        </button>
      </div>

      {activeTab === 'opening' ? (
        <BillingOpeningSettingsTab />
      ) : activeTab === 'pdf' ? (
        <div className="space-y-6">
          <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm space-y-4">
            <h3 className="font-extrabold text-sm text-slate-900 border-b border-slate-100 pb-2">Business Branding &amp; Logo (PDF Documents)</h3>
            <p className="text-xs text-slate-500">Leave text fields blank to automatically inherit Store Identity from General Settings.</p>
            <div className="flex flex-wrap items-center gap-4 pb-2">
              <div className="w-16 h-16 rounded-xl border border-slate-200 bg-slate-50 flex items-center justify-center overflow-hidden">
                {pdfLocal.logoDataUrl ? (
                  <img src={pdfLocal.logoDataUrl} alt="Business Logo" className="w-full h-full object-contain" />
                ) : (
                  <FileText className="w-6 h-6 text-slate-300" />
                )}
              </div>
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <label className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-slate-900 hover:bg-slate-800 text-white rounded-xl text-xs font-bold cursor-pointer">
                    <Upload className="w-3.5 h-3.5" />
                    <span>Upload Logo (PNG/JPG)</span>
                    <input type="file" accept="image/png,image/jpeg,image/webp" className="sr-only" onChange={handleLogoUpload} />
                  </label>
                  {pdfLocal.logoDataUrl && (
                    <button type="button" onClick={() => setPdfLocal({ ...pdfLocal, logoDataUrl: '' })}
                      className="inline-flex items-center gap-1 px-3 py-1.5 bg-rose-50 hover:bg-rose-100 text-rose-700 rounded-xl text-xs font-bold">
                      <Trash2 className="w-3.5 h-3.5" />
                      Remove
                    </button>
                  )}
                </div>
                <p className="text-[11px] text-slate-400">Shown on invoices, vouchers, payment receipts, and reports.</p>
              </div>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
              {pdfField('businessName', 'PDF Business Name Override', settings?.general?.shopName || 'Inherit from General Settings')}
              {pdfField('businessTagline', 'PDF Tagline Override', settings?.general?.shopTagline || '')}
              {pdfField('businessPhone', 'PDF Phone Override', settings?.general?.shopPhone || '')}
              {pdfField('businessEmail', 'PDF Email Override', settings?.general?.shopEmail || '')}
              {pdfField('businessGstin', 'GSTIN Override', settings?.general?.shopGstin || '')}
              {pdfField('businessDrugLicense', 'Drug License Override', settings?.general?.shopDrugLicense || '')}
              {pdfField('registrationDetails', 'Extra Registration / FSSAI / CIN')}
              {pdfField('businessAddress', 'Address Override', settings?.general?.shopAddress || '')}
            </div>
          </div>

          <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm space-y-4">
            <h3 className="font-extrabold text-sm text-slate-900 border-b border-slate-100 pb-2">Paper Size, Typography &amp; Locale Formatting</h3>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
              {pdfField('defaultPaperSize', 'Default Paper Size', '', [['A4', 'A4 (210 × 297 mm)'], ['LETTER', 'US Letter'], ['A5', 'A5 Compact']])}
              {pdfField('defaultFontFamily', 'Unicode Font Family', '', [['NirmalaUI', 'Nirmala UI (English + ₹ + Hindi/Marathi)'], ['Arial', 'Arial Unicode (English + ₹)'], ['Calibri', 'Calibri'], ['Helvetica', 'Helvetica (Basic ASCII)']])}
              {pdfField('currencyFormat', 'Number & Currency Format', '', [['indian', 'Indian Numbering (₹1,25,000.00)'], ['standard', 'International (₹125,000.00)']])}
              {pdfField('dateFormat', 'PDF Date Format', '', [['', 'Inherit General Settings'], ['DD/MM/YYYY', 'DD/MM/YYYY'], ['DD-MMM-YYYY', 'DD-MMM-YYYY'], ['YYYY-MM-DD', 'YYYY-MM-DD'], ['MM/DD/YYYY', 'MM/DD/YYYY']])}
              {pdfField('currencySymbol', 'Currency Symbol Override', settings?.general?.currencySymbol || '₹')}
              {pdfField('accentColor', 'Brand Accent Hex Color', '#0F766E')}
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2">
              {pdfToggle('showLogo', 'Display Business Logo', 'Include uploaded logo on PDF header')}
              {pdfToggle('showHeader', 'Running Continuation Header', 'Show title header on page 2+')}
              {pdfToggle('showFooter', 'Display Footer Banner', 'Show footer note and timestamp')}
              {pdfToggle('showPageNumbers', 'Show Page Numbers', 'Render Page X of Y')}
              {pdfToggle('showGstin', 'Show GSTIN When Configured', 'Display GST registration on documents')}
              {pdfToggle('showDrugLicense', 'Show Drug License Number', 'Include D.L. details on documents')}
              {pdfToggle('showSignatureBlock', 'Include Signature Section', 'Render customer & authorized sign blocks')}
            </div>
          </div>

          <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm space-y-4">
            <h3 className="font-extrabold text-sm text-slate-900 border-b border-slate-100 pb-2">Headers, Footers, Signatures &amp; Terms</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
              {pdfField('headerText', 'Top Notice / Header Text (Optional)')}
              {pdfField('footerText', 'Footer Thank-You / Disclaimer Note')}
              {pdfField('authorizedSignatoryLabel', 'Authorized Signatory Title', 'Authorised Pharmacist / Signatory')}
              {pdfField('authorizedSignatoryName', 'Authorized Signatory Name (Optional)')}
              <div className="sm:col-span-2">
                <label className="block text-xs font-bold text-slate-700 mb-1">Invoice Terms &amp; Conditions (blank = default pharmacy terms)</label>
                <textarea rows={3} value={pdfLocal.termsAndConditions ?? ''}
                  onChange={(e) => setPdfLocal({ ...pdfLocal, termsAndConditions: e.target.value })}
                  placeholder="1. Medicines once sold..."
                  className="w-full px-3 py-2 border border-slate-300 rounded-xl text-xs" />
              </div>
            </div>
          </div>
        </div>
      ) : (
        <>
      <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm space-y-4">
        <h3 className="font-extrabold text-sm text-slate-900 border-b border-slate-100 pb-2">Invoice Numbering</h3>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
          {field('invoicePrefix', 'Invoice Prefix')}
          {field('invoiceStartNumber', 'Starting Number', 'number')}
          {field('returnVoucherPrefix', 'Return Voucher Prefix')}
          {field('debitNotePrefix', 'Debit Note Prefix')}
        </div>
      </div>

      <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
          <div>
            <h3 className="font-extrabold text-sm text-slate-900">Patient Billing Entry Methods</h3>
            <p className="text-xs text-slate-500 mt-1">The first three methods stay available by default. Enable any additional method here only when you want it to appear in the Billing screen. Rename, reorder, or add options.</p>
          </div>
          <button type="button" onClick={addPatientMethod} className="px-3 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold">+ Add Method</button>
        </div>
        <div className="space-y-3">
          {patientMethods.map((method, index) => (
            <div key={method.id} className="grid grid-cols-1 lg:grid-cols-[minmax(0,1fr)_180px_auto] gap-3 p-3 rounded-xl border border-slate-200 bg-slate-50">
              <div className="space-y-2">
                <input aria-label="Method name" value={method.name || ''} onChange={(e) => updatePatientMethods(patientMethods.map((item, i) => i === index ? { ...item, name: e.target.value } : item))} className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white text-xs font-semibold" placeholder="Method name" />
                <input aria-label="Method description" value={method.description || ''} onChange={(e) => updatePatientMethods(patientMethods.map((item, i) => i === index ? { ...item, description: e.target.value } : item))} className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white text-xs" placeholder="Short description (optional)" />
              </div>
              <select aria-label="Workflow" value={method.flow || 'existing'} onChange={(e) => updatePatientMethods(patientMethods.map((item, i) => i === index ? { ...item, flow: e.target.value } : item))} className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white text-xs">
                <option value="existing">Existing patient search</option>
                <option value="walk_in">Walk-in details</option>
                <option value="new_patient">New patient entry</option>
              </select>
              <div className="flex items-center gap-1.5">
                <label className="flex items-center gap-1.5 text-xs font-semibold text-slate-700 mr-1"><input type="checkbox" checked={method.enabled !== false} onChange={(e) => updatePatientMethods(patientMethods.map((item, i) => i === index ? { ...item, enabled: e.target.checked } : item))} /> Enabled</label>
                <button type="button" disabled={index === 0} onClick={() => { const next = [...patientMethods]; [next[index - 1], next[index]] = [next[index], next[index - 1]]; updatePatientMethods(next); }} className="px-2 py-1 rounded border bg-white text-xs disabled:opacity-30" title="Move up">↑</button>
                <button type="button" disabled={index === patientMethods.length - 1} onClick={() => { const next = [...patientMethods]; [next[index + 1], next[index]] = [next[index], next[index + 1]]; updatePatientMethods(next); }} className="px-2 py-1 rounded border bg-white text-xs disabled:opacity-30" title="Move down">↓</button>
                <button type="button" disabled={['existing_patient','walk_in','new_patient'].includes(method.id)} onClick={() => updatePatientMethods(patientMethods.filter((item) => item.id !== method.id))} className="px-2 py-1 rounded border border-rose-200 bg-white text-rose-700 text-xs disabled:opacity-30" title="Remove custom method">Remove</button>
              </div>
            </div>
          ))}
        </div>
        <p className="text-[11px] text-slate-500">Additional labels reuse one of the three supported workflows above. They do not create separate appointment, referral, emergency, or home-visit records.</p>
      </div>

      <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm space-y-4">
        <h3 className="font-extrabold text-sm text-slate-900 border-b border-slate-100 pb-2">Tax & Pricing</h3>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
          {field('defaultGstRate', 'Default GST Rate (%)', 'number')}
          {field('defaultDiscount', 'Default Discount (%)', 'number')}
          {field('roundOffMethod', 'Round-off Method', 'text', [
            ['nearest','Round to Nearest'],['up','Always Round Up'],['down','Always Round Down']
          ])}
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2">
          {toggle('enableRoundOff','Enable Round-off','Round the final bill total')}
          {toggle('enableCreditSales','Allow Credit Sales','Let customers pay later')}
          {toggle('enableMultiplePaymentModes','Multiple Payment Modes','Cash + UPI + Card split payments')}
          {toggle('requireDoctorForScheduleH','Require Doctor for Schedule H','Mandate doctor name for restricted medicines')}
          {toggle('requirePrescriptionScan','Require Prescription Scan','Ask for uploaded prescription image')}
          {toggle('printDuplicate','Print Duplicate Copy','Print two copies automatically')}
        </div>
      </div>

      <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm space-y-4">
        <h3 className="font-extrabold text-sm text-slate-900 border-b border-slate-100 pb-2">Credit Limits</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
          {field('maxCreditDays', 'Max Credit Days', 'number')}
          {field('maxCreditAmount', 'Max Credit Amount (₹)', 'number')}
        </div>
      </div>

      <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm space-y-4">
        <h3 className="font-extrabold text-sm text-slate-900 border-b border-slate-100 pb-2">Receipt & Printer</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
          {field('thermalPrinterWidth', 'Thermal Paper Width', 'text', [['80mm','80mm (Standard)'],['58mm','58mm (Compact)']])}
          {field('paperSize', 'Paper Size', 'text', [['A4','A4'],['A5','A5'],['Letter','Letter']])}
          {field('upiVpa', 'UPI VPA (for QR Code)')}
          {toggle('showUpiQr','Show UPI QR on Receipt','')}
          <div className="sm:col-span-2">{field('printHeader', 'Receipt Header (optional)')}</div>
          <div className="sm:col-span-2">{field('printFooter', 'Receipt Footer Note')}</div>
        </div>
      </div>
        </>
      )}

      {activeTab !== 'opening' && (
        <div className="flex items-center gap-3">
          <button onClick={handleSave} disabled={saving}
            className="flex items-center gap-2 px-5 py-2.5 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold rounded-xl shadow-sm transition">
            <Save className="w-4 h-4" />
            {saving ? 'Saving…' : 'Save Billing & PDF Settings'}
          </button>
          {activeTab === 'pdf' && (
            <button
              type="button"
              onClick={() => {
                posSound.playClick();
                api.openPdfDirect(api.getSamplePdfPreviewUrl(), 'Aarogyam_PDF_Preview.pdf').catch((err) => alert('Sample PDF failed: ' + err.message));
              }}
              className="flex items-center gap-2 px-4 py-2.5 bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold rounded-xl shadow-sm transition"
            >
              <Eye className="w-4 h-4" />
              <span>Open Sample PDF</span>
            </button>
          )}
          {saved && <span className="text-xs text-emerald-600 font-bold">✓ Saved!</span>}
        </div>
      )}
    </div>
  );
}
