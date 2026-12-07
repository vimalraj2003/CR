import { useEffect, useMemo, useState, type FormEvent } from 'react';
import { Pencil, Plus, Search, X } from 'lucide-react';
import { applicationApi, userApi } from '@/services/api';
import type { Application, ApplicationInput, User } from '@/types';

const EMPTY: ApplicationInput = { name: '', code: '', description: '', owner_id: '' };

function errorMessage(err: any, fallback: string) {
  const detail = err?.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg.replace(/^Value error, /, '');
  return fallback;
}

/** Application master: list, search, add, edit and activate/deactivate applications. */
export default function ApplicationsMaster() {
  const [apps, setApps] = useState<Application[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [search, setSearch] = useState('');
  const [showInactive, setShowInactive] = useState(true);

  // Form state: editing === null means the form is closed; '' means "new".
  const [editing, setEditing] = useState<string | null>(null);
  const [form, setForm] = useState<ApplicationInput>(EMPTY);
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setLoadError('');
    try {
      const [a, u] = await Promise.all([applicationApi.list(true), userApi.list()]);
      setApps(a);
      setUsers(u.filter((x) => x.is_active));
    } catch (err) {
      setLoadError(errorMessage(err, 'Could not load applications.'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const visible = useMemo(() => {
    const q = search.trim().toLowerCase();
    return apps.filter(
      (a) =>
        (showInactive || a.is_active) &&
        (!q ||
          a.name.toLowerCase().includes(q) ||
          a.code.toLowerCase().includes(q) ||
          (a.owner_name || '').toLowerCase().includes(q))
    );
  }, [apps, search, showInactive]);

  const openNew = () => {
    setEditing('');
    setForm(EMPTY);
    setFormError('');
  };

  const openEdit = (a: Application) => {
    setEditing(a.id);
    setForm({ name: a.name, code: a.code, description: a.description || '', owner_id: a.owner_id });
    setFormError('');
  };

  const close = () => {
    setEditing(null);
    setFormError('');
  };

  const set = (field: keyof ApplicationInput, value: string) =>
    setForm((f) => ({ ...f, [field]: value }));

  const save = async (e: FormEvent) => {
    e.preventDefault();
    if (!form.name.trim() || !form.code.trim() || !form.owner_id) {
      setFormError('Name, code and owner are required.');
      return;
    }
    setSaving(true);
    setFormError('');
    try {
      const saved = editing
        ? await applicationApi.update(editing, form)
        : await applicationApi.create(form);
      setApps((prev) => {
        const rest = prev.filter((a) => a.id !== saved.id);
        return [...rest, saved].sort((x, y) => x.name.localeCompare(y.name));
      });
      close();
    } catch (err) {
      setFormError(errorMessage(err, 'Could not save the application.'));
    } finally {
      setSaving(false);
    }
  };

  const toggleActive = async (a: Application) => {
    if (a.is_active && !window.confirm(`Deactivate ${a.name}? It will no longer be offered when raising a CR.`)) {
      return;
    }
    setBusyId(a.id);
    try {
      const saved = await applicationApi.update(a.id, { is_active: !a.is_active });
      setApps((prev) => prev.map((x) => (x.id === saved.id ? saved : x)));
    } catch (err) {
      setLoadError(errorMessage(err, 'Could not update the application.'));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[220px] max-w-sm">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input
            className="input-field pl-9"
            placeholder="Search name, code or owner"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <label className="flex items-center gap-2 text-sm text-gray-600">
          <input
            type="checkbox"
            checked={showInactive}
            onChange={(e) => setShowInactive(e.target.checked)}
          />
          Show inactive
        </label>
        <button className="btn-primary ml-auto flex items-center gap-2" onClick={openNew}>
          <Plus className="w-4 h-4" /> Add Application
        </button>
      </div>

      {loadError && <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{loadError}</div>}

      {editing !== null && (
        <form onSubmit={save} className="card p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-medium text-gray-900">{editing ? 'Edit Application' : 'New Application'}</h3>
            <button type="button" onClick={close} className="text-gray-400 hover:text-gray-600" aria-label="Close">
              <X className="w-4 h-4" />
            </button>
          </div>

          {formError && <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{formError}</div>}

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="sm:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">Name *</label>
              <input
                className="input-field"
                value={form.name}
                onChange={(e) => set('name', e.target.value)}
                maxLength={200}
                placeholder="e.g. Billing Service"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Code *</label>
              <input
                className="input-field uppercase"
                value={form.code}
                onChange={(e) => set('code', e.target.value)}
                maxLength={50}
                placeholder="e.g. BILLING"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Owner *</label>
            <select className="input-field" value={form.owner_id} onChange={(e) => set('owner_id', e.target.value)}>
              <option value="">Select an owner</option>
              {users.map((u) => (
                <option key={u.id} value={u.id}>
                  {u.display_name} ({u.email})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
            <textarea
              className="input-field min-h-[80px]"
              value={form.description}
              onChange={(e) => set('description', e.target.value)}
              placeholder="What the application does, who uses it"
            />
          </div>

          <div className="flex justify-end gap-3">
            <button type="button" className="btn-secondary" onClick={close}>Cancel</button>
            <button type="submit" className="btn-primary" disabled={saving}>
              {saving ? 'Saving...' : editing ? 'Save Changes' : 'Create Application'}
            </button>
          </div>
        </form>
      )}

      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gray-200 bg-gray-50">
              <th className="px-5 py-3 text-left font-medium text-gray-500">Code</th>
              <th className="px-5 py-3 text-left font-medium text-gray-500">Name</th>
              <th className="px-5 py-3 text-left font-medium text-gray-500">Owner</th>
              <th className="px-5 py-3 text-left font-medium text-gray-500">CRs</th>
              <th className="px-5 py-3 text-left font-medium text-gray-500">Status</th>
              <th className="px-5 py-3 text-right font-medium text-gray-500">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {visible.map((a) => (
              <tr key={a.id} className={`hover:bg-gray-50 ${a.is_active ? '' : 'opacity-60'}`}>
                <td className="px-5 py-3 font-mono text-xs text-gray-700">{a.code}</td>
                <td className="px-5 py-3">
                  <div className="font-medium text-gray-900">{a.name}</div>
                  {a.description && <div className="text-xs text-gray-500 truncate max-w-xs">{a.description}</div>}
                </td>
                <td className="px-5 py-3 text-gray-600">{a.owner_name || '---'}</td>
                <td className="px-5 py-3 text-gray-600">{a.cr_count}</td>
                <td className="px-5 py-3">
                  <span className={`badge ${a.is_active ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'}`}>
                    {a.is_active ? 'Active' : 'Inactive'}
                  </span>
                </td>
                <td className="px-5 py-3">
                  <div className="flex justify-end gap-3">
                    <button
                      className="flex items-center gap-1 text-brand-600 hover:text-brand-700"
                      onClick={() => openEdit(a)}
                    >
                      <Pencil className="w-3.5 h-3.5" /> Edit
                    </button>
                    <button
                      className={a.is_active ? 'text-red-600 hover:text-red-700' : 'text-green-600 hover:text-green-700'}
                      disabled={busyId === a.id}
                      onClick={() => toggleActive(a)}
                    >
                      {a.is_active ? 'Deactivate' : 'Activate'}
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!loading && visible.length === 0 && (
          <div className="p-10 text-center text-gray-500">
            {apps.length === 0 ? 'No applications yet. Add the first one.' : 'No applications match your search.'}
          </div>
        )}
        {loading && <div className="p-10 text-center text-gray-500">Loading...</div>}
      </div>
    </div>
  );
}
