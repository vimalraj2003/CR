import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { crApi } from '@/services/api';

export default function CRFormPage() {
  const navigate = useNavigate();
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({
    title: '',
    description: '',
    category: 'standard',
    priority: 'medium',
    risk_level: 'low',
    affected_systems: '',
    rollback_plan: '',
    testing_plan: '',
    change_window_start: '',
    change_window_end: '',
    tags: '',
  });

  const set = (field: string, value: string) =>
    setForm((prev) => ({ ...prev, [field]: value }));

  const handleSubmit = async (e: FormEvent, submit = false) => {
    e.preventDefault();
    setSaving(true);
    try {
      const cr = await crApi.create({
        ...form,
        affected_systems: form.affected_systems ? form.affected_systems.split(',').map((s) => s.trim()) : [],
        tags: form.tags ? form.tags.split(',').map((s) => s.trim()) : [],
        change_window_start: form.change_window_start || undefined,
        change_window_end: form.change_window_end || undefined,
        submit,
      } as any);
      navigate(`/crs/${cr.id}`);
    } catch {
      // handle error
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">New Change Request</h1>

      <form onSubmit={(e) => handleSubmit(e, false)} className="card p-6 space-y-5">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Title *</label>
          <input
            className="input-field"
            value={form.title}
            onChange={(e) => set('title', e.target.value)}
            required
            placeholder="Brief summary of the change"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Description *</label>
          <textarea
            className="input-field min-h-[120px]"
            value={form.description}
            onChange={(e) => set('description', e.target.value)}
            required
            placeholder="Detailed description of the change, its purpose and impact"
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Category</label>
            <select className="input-field" value={form.category} onChange={(e) => set('category', e.target.value)}>
              <option value="standard">Standard</option>
              <option value="normal">Normal</option>
              <option value="emergency">Emergency</option>
              <option value="latent">Latent</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Priority</label>
            <select className="input-field" value={form.priority} onChange={(e) => set('priority', e.target.value)}>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="critical">Critical</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Risk Level</label>
            <select className="input-field" value={form.risk_level} onChange={(e) => set('risk_level', e.target.value)}>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
            </select>
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Affected Systems</label>
          <input
            className="input-field"
            value={form.affected_systems}
            onChange={(e) => set('affected_systems', e.target.value)}
            placeholder="Comma-separated list of affected systems"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Rollback Plan</label>
          <textarea
            className="input-field min-h-[80px]"
            value={form.rollback_plan}
            onChange={(e) => set('rollback_plan', e.target.value)}
            placeholder="Steps to revert this change if needed"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Testing Plan</label>
          <textarea
            className="input-field min-h-[80px]"
            value={form.testing_plan}
            onChange={(e) => set('testing_plan', e.target.value)}
            placeholder="How will the change be tested before and after deployment"
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Change Window Start</label>
            <input
              type="datetime-local"
              className="input-field"
              value={form.change_window_start}
              onChange={(e) => set('change_window_start', e.target.value)}
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Change Window End</label>
            <input
              type="datetime-local"
              className="input-field"
              value={form.change_window_end}
              onChange={(e) => set('change_window_end', e.target.value)}
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Tags</label>
          <input
            className="input-field"
            value={form.tags}
            onChange={(e) => set('tags', e.target.value)}
            placeholder="Comma-separated tags (e.g. database, security, ui)"
          />
        </div>

        <div className="flex justify-end gap-3 pt-4 border-t border-gray-100">
          <button type="button" className="btn-secondary" onClick={() => navigate(-1)}>
            Cancel
          </button>
          <button type="submit" className="btn-secondary" disabled={saving}>
            Save Draft
          </button>
          <button
            type="button"
            className="btn-primary"
            disabled={saving}
            onClick={(e) => handleSubmit(e as any, true)}
          >
            Submit for Approval
          </button>
        </div>
      </form>
    </div>
  );
}
