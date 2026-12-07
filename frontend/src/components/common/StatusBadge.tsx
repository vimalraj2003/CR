import clsx from 'clsx';
import type { CRStatus, CRPriority, StageStatus } from '@/types';

const statusColors: Record<string, string> = {
  draft: 'bg-gray-100 text-gray-700',
  submitted: 'bg-blue-100 text-blue-700',
  in_review: 'bg-yellow-100 text-yellow-800',
  approved: 'bg-green-100 text-green-700',
  rejected: 'bg-red-100 text-red-700',
  implementing: 'bg-purple-100 text-purple-700',
  closed: 'bg-gray-200 text-gray-600',
  cancelled: 'bg-gray-200 text-gray-500',
  info_requested: 'bg-orange-100 text-orange-700',
  escalated: 'bg-red-100 text-red-700',
  pending: 'bg-gray-100 text-gray-600',
  in_progress: 'bg-yellow-100 text-yellow-700',
};

const priorityColors: Record<string, string> = {
  low: 'bg-gray-100 text-gray-600',
  medium: 'bg-blue-100 text-blue-700',
  high: 'bg-orange-100 text-orange-700',
  critical: 'bg-red-100 text-red-700',
};

export function StatusBadge({ status }: { status: CRStatus | StageStatus }) {
  return (
    <span className={clsx('badge', statusColors[status] || 'bg-gray-100 text-gray-700')}>
      {status.replace(/_/g, ' ')}
    </span>
  );
}

export function PriorityBadge({ priority }: { priority: CRPriority }) {
  return (
    <span className={clsx('badge', priorityColors[priority] || 'bg-gray-100 text-gray-700')}>
      {priority}
    </span>
  );
}
