import React, { useEffect, useMemo, useState } from 'react';
import { BookOpen, Plus, Link2, RefreshCw } from 'lucide-react';
import { api } from '../../api';

const FIELD_TYPES = [
  ['short_text', 'Short text'], ['long_text', 'Long text'], ['integer', 'Integer'], ['decimal', 'Decimal'],
  ['currency', 'Currency'], ['date', 'Date'], ['time', 'Time'], ['datetime', 'Date & time'],
  ['email', 'Email'], ['phone', 'Phone'], ['single_select', 'Dropdown'], ['multi_select', 'Multi-select'],
  ['radio', 'Radio'], ['checkbox', 'Checkbox'], ['toggle', 'Toggle'], ['file_attachment', 'File attachment'],
  ['image_upload', 'Image upload'], ['url', 'URL'], ['auto_number', 'Auto number'], ['calculated', 'Calculated'], ['reference', 'Reference']
];

export default function FormFieldLibraryTab({ notify }) {
  const [fields, setFields] = useState([]);
  const [forms, setForms] = useState([]);
  const [formCode, setFormCode] = useState('patient_form');
  const [sections, setSections] = useState([]);
  const [sectionId, setSectionId] = useState('');
  const [isRequired, setIsRequired] = useState(false);
  const [isVisible, setIsVisible] = useState(true);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [draft, setDraft] = useState({ fieldLabel: '', fieldKey: '', fieldType: 'phone', description: '', placeholder: '', optionsText: '' });

  const loadLibrary = async () => {
    try {
      setLoading(true);
      const [libraryRes, formsRes] = await Promise.all([api.getFieldLibrary({ skipCache: true }), api.getForms({ skipCache: true })]);
      setFields(libraryRes.fields || []);
      setForms(formsRes.forms || []);
    } catch (error) {
      notify(error.message || 'Could not load reusable field library', 'error');
    } finally {
      setLoading(false);
    }
  };

  const loadSections = async (code) => {
    if (!code) return;
    try {
      const result = await api.getFormDetail(code, { skipCache: true });
      const active = (result.form?.sections || []).filter(section => section.isActive !== false);
      setSections(active);
      setSectionId(current => active.some(section => section.id === current) ? current : (active[0]?.id || ''));
    } catch (error) {
      setSections([]);
      setSectionId('');
      notify(error.message || 'Could not load form sections', 'error');
    }
  };

  useEffect(() => { loadLibrary(); }, []);
  useEffect(() => { loadSections(formCode); }, [formCode]);

  const createField = async (event) => {
    event.preventDefault();
    if (!draft.fieldLabel.trim()) return;
    try {
      setSaving(true);
      const options = ['single_select', 'multi_select', 'radio'].includes(draft.fieldType) ? draft.optionsText.split('\\n').map(value => value.trim()).filter(Boolean).map(value => ({ label: value, value })) : [];\n      await api.createFieldLibraryItem({ ...draft, options, fieldLabel: draft.fieldLabel.trim(), fieldKey: draft.fieldKey.trim() || undefined });
      setDraft({ fieldLabel: '', fieldKey: '', fieldType: 'phone', description: '', placeholder: '', optionsText: '' });
      notify('Reusable field added to the central library');
      await loadLibrary();
    } catch (error) {
      notify(error.message || 'Could not create reusable field', 'error');
    } finally {
      setSaving(false);
    }
  };

  const assignField = async (field) => {
    if (!sectionId) return notify('Select a target form section first', 'error');
    try {
      setSaving(true);
      await api.assignLibraryField(formCode, field.id, { sectionId, isRequired, isVisible });
      notify(`${field.fieldLabel} assigned to ${forms.find(item => item.formCode === formCode)?.formName || formCode}`);
      await loadSections(formCode);
    } catch (error) {
      notify(error.message || 'Could not assign reusable field', 'error');
    } finally {
      setSaving(false);
    }
  };

  const formName = useMemo(() => forms.find(item => item.formCode === formCode)?.formName || formCode, [forms, formCode]);

  return (
    <div className="space-y-6">
      <div className="bg-white border border-slate-200 rounded-2xl p-5">
        <div className="flex items-center gap-3 mb-2">
          <div className="w-10 h-10 rounded-xl bg-purple-50 text-purple-700 flex items-center justify-center"><BookOpen className="w-5 h-5" /></div>
          <div><h2 className="font-bold text-sm text-slate-900">Central Reusable Field Library</h2><p className="text-xs text-slate-500">Create a field once, then assign independent copies to multiple forms.</p></div>
        </div>
        <form onSubmit={createField} className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-3 mt-4">
          <input className="border border-slate-300 rounded-lg px-3 py-2 text-xs" placeholder="Field label *" required value={draft.fieldLabel} onChange={e => setDraft({ ...draft, fieldLabel: e.target.value })} />
          <input className="border border-slate-300 rounded-lg px-3 py-2 text-xs" placeholder="Stable field key (optional)" value={draft.fieldKey} onChange={e => setDraft({ ...draft, fieldKey: e.target.value })} />
          <select className="border border-slate-300 rounded-lg px-3 py-2 text-xs" value={draft.fieldType} onChange={e => setDraft({ ...draft, fieldType: e.target.value })}>{FIELD_TYPES.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select>
          <input className="border border-slate-300 rounded-lg px-3 py-2 text-xs" placeholder="Description" value={draft.description} onChange={e => setDraft({ ...draft, description: e.target.value })} />
          {['single_select', 'multi_select', 'radio'].includes(draft.fieldType) && <input className="border border-slate-300 rounded-lg px-3 py-2 text-xs" placeholder="Dropdown options (comma separated)" value={draft.optionsText} onChange={e => setDraft({ ...draft, optionsText: e.target.value })} />}
          <button disabled={saving} className="px-4 py-2 bg-purple-700 hover:bg-purple-800 disabled:opacity-50 text-white text-xs font-bold rounded-lg flex items-center justify-center gap-2"><Plus className="w-4 h-4" /> Add to Library</button>
        </form>
      </div>

      <div className="bg-slate-50 border border-slate-200 rounded-2xl p-4 space-y-3">
        <h3 className="text-xs font-bold text-slate-800">Assignment settings</h3>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3 items-center">
          <select className="border border-slate-300 rounded-lg px-3 py-2 text-xs bg-white" value={formCode} onChange={e => setFormCode(e.target.value)}>{forms.map(form => <option key={form.formCode} value={form.formCode}>{form.formName}</option>)}</select>
          <select className="border border-slate-300 rounded-lg px-3 py-2 text-xs bg-white" value={sectionId} onChange={e => setSectionId(e.target.value)}>{sections.map(section => <option key={section.id} value={section.id}>{section.sectionName}</option>)}</select>
          <label className="flex items-center gap-2 text-xs text-slate-700"><input type="checkbox" checked={isRequired} onChange={e => setIsRequired(e.target.checked)} /> Required in this form</label>
          <label className="flex items-center gap-2 text-xs text-slate-700"><input type="checkbox" checked={isVisible} onChange={e => setIsVisible(e.target.checked)} /> Visible in this form</label>
        </div>
        <p className="text-[11px] text-slate-500">Each assignment is a form-specific field copy. Later template edits do not silently change live forms or historical records.</p>
      </div>

      <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden">
        <div className="px-5 py-3 border-b border-slate-200 flex items-center justify-between">
          <div><h3 className="font-bold text-sm text-slate-900">Available reusable fields</h3><p className="text-xs text-slate-500">{fields.length} templates • Target: {formName}</p></div>
          <button onClick={loadLibrary} disabled={loading} className="p-2 text-slate-500 hover:text-purple-700"><RefreshCw className="w-4 h-4" /></button>
        </div>
        {loading ? <div className="p-8 text-center text-xs text-slate-400">Loading field library…</div> : fields.length === 0 ? <div className="p-8 text-center text-xs text-slate-400">No reusable fields have been created yet.</div> : (
          <div className="divide-y divide-slate-100">{fields.map(field => (
            <div key={field.id} className="px-5 py-3 flex flex-col md:flex-row md:items-center justify-between gap-3">
              <div className="min-w-0"><div className="font-bold text-xs text-slate-900">{field.fieldLabel}</div><div className="text-[11px] text-slate-500 mt-1">{field.description || 'No description'} • <code>{field.fieldKey}</code> • {field.fieldType}</div></div>
              <button onClick={() => assignField(field)} disabled={saving || !sectionId} className="shrink-0 px-3 py-2 bg-teal-700 hover:bg-teal-800 disabled:opacity-50 text-white text-xs font-bold rounded-lg flex items-center gap-2"><Link2 className="w-3.5 h-3.5" /> Assign to {formName}</button>
            </div>
          ))}</div>
        )}
      </div>
    </div>
  );
}
