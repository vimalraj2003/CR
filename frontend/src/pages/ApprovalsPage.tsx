import { useEffect, useState } from 'react';
import { approvalApi } from '@/services/api';
import type { ApprovalStage } from '@/types';
import { StatusBadge } from '@/components/common/StatusBadge';
import { CheckCircle, XCircle, UserPlus, MessageSquare } from 'lucide-react';

export default function ApprovalsPage() {
  const [queue, setQueue] = useState<ApprovalStage[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionStage, setActionStage] = useState<string | null>(null);
  const [comments, setComments] = useState('');

  const loadQueue = async () => {
    setLoading(true);
    try {
      const data = await approvalApi.getQueue();
      setQueue(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadQueue(); }, []);

  const handleApprove = async (stageId: string) => {
    await approvalApi.approve(stageId, comments || undefined);
    setComments('');
    setActionStage(null);
    loadQueue();
  };

  const handleReject = async (stageId: string) => {
    if (!comments.trim()) {
      alert('Please provide rejection comments');
      return;
    }
    await approvalApi.reject(stageId, comments);
    setComments('');
    setActionStage(null);
    loadQueue();
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">My Approval Queue</h1>

      {loading ? (
        <div className="text-center py-12 text-gray-500">Loading...</div>
      ) : queue.length === 0 ? (
        <div className="card p-12 text-center">
          <CheckCircle className="w-12 h-12 text-green-300 mx-auto mb-3" />
          <p className="text-lg font-medium text-gray-700">All caught up!</p>
          <p className="text-sm text-gray-500 mt-1">No pending approvals at the moment</p>
        </div>
      ) : (
        <div className="space-y-4">
          {queue.map((stage) => (
            <div key={stage.id} className="card p-5">
              <div className="flex items-center justify-between mb-3">
                <div>
                  <p className="text-sm font-medium text-gray-900">
                    Approval Stage {stage.stage_order}
                  </p>
                  <p className="text-xs text-gray-500 mt-0.5">
                    {stage.sla_deadline
                      ? `Due by ${new Date(stage.sla_deadline).toLocaleString()}`
                      : 'No SLA deadline'}
                  </p>
                </div>
                <StatusBadge status={stage.status} />
              </div>

              {actionStage === stage.id ? (
                <div className="space-y-3 pt-3 border-t border-gray-100">
                  <textarea
                    className="input-field min-h-[80px]"
                    placeholder="Add comments (required for rejection)..."
                    value={comments}
                    onChange={(e) => setComments(e.target.value)}
                  />
                  <div className="flex gap-2">
                    <button onClick={() => handleApprove(stage.id)} className="btn-primary gap-1.5">
                      <CheckCircle className="w-4 h-4" /> Approve
                    </button>
                    <button onClick={() => handleReject(stage.id)} className="btn-danger gap-1.5">
                      <XCircle className="w-4 h-4" /> Reject
                    </button>
                    <button onClick={() => { setActionStage(null); setComments(''); }} className="btn-secondary">
                      Cancel
                    </button>
                  </div>
                </div>
              ) : (
                <div className="flex gap-2 pt-3 border-t border-gray-100">
                  <button onClick={() => setActionStage(stage.id)} className="btn-primary text-xs">
                    Review
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
