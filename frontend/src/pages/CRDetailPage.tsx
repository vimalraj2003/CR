import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { crApi, approvalApi } from '@/services/api';
import type { ChangeRequest, ApprovalInstance, Comment, CRHistory } from '@/types';
import { StatusBadge, PriorityBadge } from '@/components/common/StatusBadge';
import { useAuth } from '@/contexts/AuthContext';
import { Clock, MessageSquare, History, Send } from 'lucide-react';

export default function CRDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [cr, setCR] = useState<ChangeRequest | null>(null);
  const [approval, setApproval] = useState<ApprovalInstance | null>(null);
  const [history, setHistory] = useState<CRHistory[]>([]);
  const [comment, setComment] = useState('');
  const [tab, setTab] = useState<'details' | 'approval' | 'history' | 'comments'>('details');

  useEffect(() => {
    if (!id) return;
    crApi.get(id).then(setCR);
    crApi.getHistory(id).then(setHistory).catch(() => {});
    approvalApi.getInstance(id).then(setApproval).catch(() => {});
  }, [id]);

  if (!cr) return <div className="text-center py-12 text-gray-500">Loading...</div>;

  const isRequester = cr.requester_id === user?.id;
  const canSubmit = isRequester && cr.status === 'draft';
  const canCancel = cr.status !== 'closed' && cr.status !== 'cancelled';

  const handleSubmit = async () => {
    if (!id) return;
    const updated = await crApi.submit(id);
    setCR(updated);
  };

  const handleCancel = async () => {
    if (!id) return;
    const updated = await crApi.cancel(id);
    setCR(updated);
  };

  const handleComment = async () => {
    if (!id || !comment.trim()) return;
    await crApi.addComment(id, comment.trim());
    setComment('');
  };

  const tabs = [
    { key: 'details', label: 'Details' },
    { key: 'approval', label: 'Approval Flow' },
    { key: 'history', label: 'History' },
    { key: 'comments', label: 'Comments' },
  ] as const;

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <p className="text-sm text-gray-500 mb-1">CR-{cr.cr_number}</p>
          <h1 className="text-2xl font-bold text-gray-900">{cr.title}</h1>
        </div>
        <div className="flex items-center gap-2">
          <StatusBadge status={cr.status} />
          <PriorityBadge priority={cr.priority} />
        </div>
      </div>

      {/* Actions */}
      {(canSubmit || canCancel) && (
        <div className="flex gap-3">
          {canSubmit && (
            <button onClick={handleSubmit} className="btn-primary">Submit for Approval</button>
          )}
          {canCancel && (
            <button onClick={handleCancel} className="btn-danger">Cancel CR</button>
          )}
        </div>
      )}

      {/* Tabs */}
      <div className="border-b border-gray-200">
        <nav className="flex gap-6">
          {tabs.map((t) => (
            <button
              key={t.key}
              onClick={() => setTab(t.key)}
              className={`pb-3 text-sm font-medium border-b-2 transition-colors ${
                tab === t.key
                  ? 'border-brand-600 text-brand-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700'
              }`}
            >
              {t.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab content */}
      {tab === 'details' && (
        <div className="card p-6 space-y-4">
          <div>
            <h3 className="text-sm font-medium text-gray-500 mb-1">Description</h3>
            <p className="text-sm text-gray-900 whitespace-pre-wrap">{cr.description}</p>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-4 border-t border-gray-100">
            <div>
              <p className="text-xs text-gray-500">Category</p>
              <p className="text-sm font-medium capitalize">{cr.category}</p>
            </div>
            <div>
              <p className="text-xs text-gray-500">Risk Level</p>
              <p className="text-sm font-medium capitalize">{cr.risk_level}</p>
            </div>
            <div>
              <p className="text-xs text-gray-500">Created</p>
              <p className="text-sm font-medium">{new Date(cr.created_at).toLocaleDateString()}</p>
            </div>
            <div>
              <p className="text-xs text-gray-500">Submitted</p>
              <p className="text-sm font-medium">
                {cr.submitted_at ? new Date(cr.submitted_at).toLocaleDateString() : '---'}
              </p>
            </div>
          </div>

          {cr.affected_systems?.length > 0 && (
            <div className="pt-4 border-t border-gray-100">
              <p className="text-xs text-gray-500 mb-2">Affected Systems</p>
              <div className="flex flex-wrap gap-2">
                {cr.affected_systems.map((sys) => (
                  <span key={sys} className="badge bg-gray-100 text-gray-700">{sys}</span>
                ))}
              </div>
            </div>
          )}

          {cr.rollback_plan && (
            <div className="pt-4 border-t border-gray-100">
              <p className="text-xs text-gray-500 mb-1">Rollback Plan</p>
              <p className="text-sm text-gray-900 whitespace-pre-wrap">{cr.rollback_plan}</p>
            </div>
          )}

          {cr.testing_plan && (
            <div className="pt-4 border-t border-gray-100">
              <p className="text-xs text-gray-500 mb-1">Testing Plan</p>
              <p className="text-sm text-gray-900 whitespace-pre-wrap">{cr.testing_plan}</p>
            </div>
          )}

          {cr.tags && cr.tags.length > 0 && (
            <div className="pt-4 border-t border-gray-100">
              <p className="text-xs text-gray-500 mb-2">Tags</p>
              <div className="flex flex-wrap gap-2">
                {cr.tags.map((t) => (
                  <span key={t.tag} className="badge bg-brand-50 text-brand-700">{t.tag}</span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {tab === 'approval' && (
        <div className="card p-6">
          {approval ? (
            <div className="space-y-4">
              <div className="flex items-center gap-2 mb-4">
                <span className="text-sm font-medium text-gray-700">Outcome:</span>
                <StatusBadge status={approval.outcome as any} />
              </div>
              <div className="space-y-3">
                {approval.stages.map((stage) => (
                  <div
                    key={stage.id}
                    className="flex items-center justify-between rounded-lg border border-gray-200 p-4"
                  >
                    <div>
                      <p className="text-sm font-medium">Stage {stage.stage_order}</p>
                      <p className="text-xs text-gray-500">
                        {stage.sla_deadline
                          ? `Due: ${new Date(stage.sla_deadline).toLocaleString()}`
                          : 'No SLA deadline'}
                      </p>
                    </div>
                    <StatusBadge status={stage.status} />
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <p className="text-sm text-gray-500 text-center py-8">No approval flow started yet</p>
          )}
        </div>
      )}

      {tab === 'history' && (
        <div className="card divide-y divide-gray-100">
          {history.map((h) => (
            <div key={h.id} className="px-5 py-3 flex items-start gap-3">
              <History className="w-4 h-4 text-gray-400 mt-0.5 shrink-0" />
              <div>
                <p className="text-sm text-gray-900">
                  <span className="font-medium">{h.field_name}</span> changed
                  {h.old_value && <span className="text-gray-500"> from {h.old_value}</span>}
                  {h.new_value && <span className="text-gray-500"> to {h.new_value}</span>}
                </p>
                <p className="text-xs text-gray-500">{new Date(h.changed_at).toLocaleString()}</p>
              </div>
            </div>
          ))}
          {history.length === 0 && (
            <p className="text-sm text-gray-500 text-center py-8">No changes recorded yet</p>
          )}
        </div>
      )}

      {tab === 'comments' && (
        <div className="space-y-4">
          <div className="card p-4 flex gap-2">
            <input
              className="input-field flex-1"
              placeholder="Add a comment..."
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleComment()}
            />
            <button onClick={handleComment} className="btn-primary" disabled={!comment.trim()}>
              <Send className="w-4 h-4" />
            </button>
          </div>
          <p className="text-sm text-gray-500 text-center py-4">Comments will appear here</p>
        </div>
      )}
    </div>
  );
}
