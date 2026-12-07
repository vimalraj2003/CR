import { useEffect, useState } from 'react';
import { userApi, approvalApi, reportApi } from '@/services/api';
import type { User, ApprovalTemplate } from '@/types';
import { Users, Shield, Activity, AppWindow } from 'lucide-react';
import ApplicationsMaster from '@/components/admin/ApplicationsMaster';

export default function AdminPage() {
  const [tab, setTab] = useState<'users' | 'applications' | 'templates' | 'audit'>('users');
  const [users, setUsers] = useState<User[]>([]);
  const [templates, setTemplates] = useState<ApprovalTemplate[]>([]);
  const [auditLog, setAuditLog] = useState<any[]>([]);

  useEffect(() => {
    if (tab === 'users') userApi.list().then(setUsers).catch(() => {});
    if (tab === 'templates') approvalApi.listTemplates().then(setTemplates).catch(() => {});
    if (tab === 'audit') reportApi.auditLog({ limit: 50 }).then((d: any) => setAuditLog(d.items)).catch(() => {});
  }, [tab]);

  const tabs = [
    { key: 'users' as const, label: 'Users', icon: Users },
    { key: 'applications' as const, label: 'Applications', icon: AppWindow },
    { key: 'templates' as const, label: 'Approval Templates', icon: Shield },
    { key: 'audit' as const, label: 'Audit Log', icon: Activity },
  ];

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Administration</h1>

      <div className="border-b border-gray-200">
        <nav className="flex gap-6">
          {tabs.map((t) => (
            <button
              key={t.key}
              onClick={() => setTab(t.key)}
              className={`flex items-center gap-2 pb-3 text-sm font-medium border-b-2 transition-colors ${
                tab === t.key
                  ? 'border-brand-600 text-brand-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700'
              }`}
            >
              <t.icon className="w-4 h-4" />
              {t.label}
            </button>
          ))}
        </nav>
      </div>

      {tab === 'users' && (
        <div className="card overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-200 bg-gray-50">
                <th className="px-5 py-3 text-left font-medium text-gray-500">Name</th>
                <th className="px-5 py-3 text-left font-medium text-gray-500">Email</th>
                <th className="px-5 py-3 text-left font-medium text-gray-500">Role</th>
                <th className="px-5 py-3 text-left font-medium text-gray-500">Department</th>
                <th className="px-5 py-3 text-left font-medium text-gray-500">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {users.map((u) => (
                <tr key={u.id} className="hover:bg-gray-50">
                  <td className="px-5 py-3 font-medium text-gray-900">{u.display_name}</td>
                  <td className="px-5 py-3 text-gray-600">{u.email}</td>
                  <td className="px-5 py-3 text-gray-600">{u.role?.name || '---'}</td>
                  <td className="px-5 py-3 text-gray-600">{u.department?.name || '---'}</td>
                  <td className="px-5 py-3">
                    <span className={`badge ${u.is_active ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'}`}>
                      {u.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'applications' && <ApplicationsMaster />}

      {tab === 'templates' && (
        <div className="space-y-4">
          {templates.map((tpl) => (
            <div key={tpl.id} className="card p-5">
              <div className="flex items-center justify-between mb-3">
                <div>
                  <h3 className="font-medium text-gray-900">{tpl.name}</h3>
                  <p className="text-xs text-gray-500 mt-0.5">
                    {tpl.category || 'Default template'} / {tpl.stages.length} stages
                  </p>
                </div>
                {tpl.is_default && (
                  <span className="badge bg-blue-100 text-blue-700">Default</span>
                )}
              </div>
              <div className="flex gap-2 flex-wrap">
                {tpl.stages.map((s) => (
                  <div key={s.id} className="rounded-lg border border-gray-200 px-3 py-2 text-xs">
                    <span className="font-medium">Stage {s.stage_order}:</span>{' '}
                    {s.stage_name} ({s.approver_type}: {s.approver_value})
                    {s.sla_hours && <span className="text-gray-500"> / {s.sla_hours}h SLA</span>}
                  </div>
                ))}
              </div>
            </div>
          ))}
          {templates.length === 0 && (
            <div className="card p-12 text-center text-gray-500">No approval templates configured</div>
          )}
        </div>
      )}

      {tab === 'audit' && (
        <div className="card overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-200 bg-gray-50">
                <th className="px-5 py-3 text-left font-medium text-gray-500">Timestamp</th>
                <th className="px-5 py-3 text-left font-medium text-gray-500">Action</th>
                <th className="px-5 py-3 text-left font-medium text-gray-500">Entity</th>
                <th className="px-5 py-3 text-left font-medium text-gray-500">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {auditLog.map((entry: any) => (
                <tr key={entry.id} className="hover:bg-gray-50">
                  <td className="px-5 py-3 text-gray-500 whitespace-nowrap">
                    {new Date(entry.created_at).toLocaleString()}
                  </td>
                  <td className="px-5 py-3 font-medium text-gray-900">{entry.action}</td>
                  <td className="px-5 py-3 text-gray-600">{entry.entity_type}</td>
                  <td className="px-5 py-3 text-gray-500 text-xs max-w-xs truncate">
                    {JSON.stringify(entry.payload)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
