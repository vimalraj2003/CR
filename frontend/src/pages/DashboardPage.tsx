import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { reportApi, crApi, approvalApi } from '@/services/api';
import type { DashboardStats, ChangeRequest, ApprovalStage } from '@/types';
import { StatusBadge, PriorityBadge } from '@/components/common/StatusBadge';
import { FileText, CheckCircle, AlertTriangle, Clock } from 'lucide-react';

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [recentCRs, setRecentCRs] = useState<ChangeRequest[]>([]);
  const [queue, setQueue] = useState<ApprovalStage[]>([]);

  useEffect(() => {
    reportApi.dashboard().then(setStats).catch(() => {});
    crApi.list({ limit: 5 }).then((d) => setRecentCRs(d.items)).catch(() => {});
    approvalApi.getQueue().then(setQueue).catch(() => {});
  }, []);

  const statCards = stats
    ? [
        { label: 'My CRs', value: stats.my_crs_total, icon: FileText, color: 'text-blue-600 bg-blue-50' },
        { label: 'Pending Approvals', value: stats.my_pending_approvals, icon: CheckCircle, color: 'text-yellow-600 bg-yellow-50' },
        { label: 'Overdue', value: stats.overdue_stages, icon: AlertTriangle, color: 'text-red-600 bg-red-50' },
        { label: 'In Review', value: stats.by_status?.in_review || 0, icon: Clock, color: 'text-purple-600 bg-purple-50' },
      ]
    : [];

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>

      {/* Stat cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map((s) => (
          <div key={s.label} className="card p-5 flex items-center gap-4">
            <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${s.color}`}>
              <s.icon className="w-6 h-6" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900">{s.value}</p>
              <p className="text-sm text-gray-500">{s.label}</p>
            </div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent CRs */}
        <div className="card">
          <div className="flex items-center justify-between px-5 py-4 border-b border-gray-100">
            <h2 className="font-semibold text-gray-900">Recent Change Requests</h2>
            <Link to="/crs" className="text-sm text-brand-600 hover:text-brand-700">View all</Link>
          </div>
          <div className="divide-y divide-gray-100">
            {recentCRs.map((cr) => (
              <Link
                key={cr.id}
                to={`/crs/${cr.id}`}
                className="flex items-center justify-between px-5 py-3 hover:bg-gray-50 transition-colors"
              >
                <div className="min-w-0">
                  <p className="text-sm font-medium text-gray-900 truncate">
                    <span className="text-gray-400">CR-{cr.cr_number}</span> {cr.title}
                  </p>
                  <p className="text-xs text-gray-500 mt-0.5">{cr.category} / {cr.priority}</p>
                </div>
                <StatusBadge status={cr.status} />
              </Link>
            ))}
            {recentCRs.length === 0 && (
              <p className="text-sm text-gray-500 text-center py-8">No change requests yet</p>
            )}
          </div>
        </div>

        {/* My approval queue */}
        <div className="card">
          <div className="flex items-center justify-between px-5 py-4 border-b border-gray-100">
            <h2 className="font-semibold text-gray-900">My Approval Queue</h2>
            <Link to="/approvals" className="text-sm text-brand-600 hover:text-brand-700">View all</Link>
          </div>
          <div className="divide-y divide-gray-100">
            {queue.map((stage) => (
              <div key={stage.id} className="flex items-center justify-between px-5 py-3">
                <div>
                  <p className="text-sm font-medium text-gray-900">Stage {stage.stage_order}</p>
                  <p className="text-xs text-gray-500">
                    {stage.sla_deadline
                      ? `Due: ${new Date(stage.sla_deadline).toLocaleDateString()}`
                      : 'No SLA'}
                  </p>
                </div>
                <StatusBadge status={stage.status} />
              </div>
            ))}
            {queue.length === 0 && (
              <p className="text-sm text-gray-500 text-center py-8">No pending approvals</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
