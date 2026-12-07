import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { crApi } from '@/services/api';
import type { ChangeRequest, CRStatus, CRPriority } from '@/types';
import { StatusBadge, PriorityBadge } from '@/components/common/StatusBadge';
import { Plus, Search, Filter } from 'lucide-react';

export default function CRListPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [crs, setCRs] = useState<ChangeRequest[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState(searchParams.get('search') || '');

  const statusFilter = searchParams.get('status') || '';
  const priorityFilter = searchParams.get('priority') || '';

  const loadCRs = async () => {
    setLoading(true);
    try {
      const params: Record<string, string | number> = { limit: 20 };
      if (statusFilter) params.status = statusFilter;
      if (priorityFilter) params.priority = priorityFilter;
      if (search) params.search = search;
      const data = await crApi.list(params);
      setCRs(data.items);
      setTotal(data.total);
    } catch {
      // handle error
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCRs();
  }, [statusFilter, priorityFilter]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    loadCRs();
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Change Requests</h1>
        <Link to="/crs/new" className="btn-primary gap-2">
          <Plus className="w-4 h-4" /> New CR
        </Link>
      </div>

      {/* Filters */}
      <div className="card p-4 flex flex-wrap items-center gap-3">
        <form onSubmit={handleSearch} className="flex items-center gap-2 flex-1 min-w-[200px]">
          <Search className="w-4 h-4 text-gray-400" />
          <input
            type="text"
            placeholder="Search change requests..."
            className="input-field"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </form>

        <select
          className="input-field w-auto"
          value={statusFilter}
          onChange={(e) => {
            const p = new URLSearchParams(searchParams);
            if (e.target.value) p.set('status', e.target.value); else p.delete('status');
            setSearchParams(p);
          }}
        >
          <option value="">All Statuses</option>
          {['draft','submitted','in_review','approved','rejected','implementing','closed','cancelled'].map(s => (
            <option key={s} value={s}>{s.replace(/_/g, ' ')}</option>
          ))}
        </select>

        <select
          className="input-field w-auto"
          value={priorityFilter}
          onChange={(e) => {
            const p = new URLSearchParams(searchParams);
            if (e.target.value) p.set('priority', e.target.value); else p.delete('priority');
            setSearchParams(p);
          }}
        >
          <option value="">All Priorities</option>
          {['low','medium','high','critical'].map(p => (
            <option key={p} value={p}>{p}</option>
          ))}
        </select>
      </div>

      {/* Table */}
      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-200 bg-gray-50">
                <th className="px-5 py-3 text-left font-medium text-gray-500">CR #</th>
                <th className="px-5 py-3 text-left font-medium text-gray-500">Title</th>
                <th className="px-5 py-3 text-left font-medium text-gray-500">Category</th>
                <th className="px-5 py-3 text-left font-medium text-gray-500">Priority</th>
                <th className="px-5 py-3 text-left font-medium text-gray-500">Status</th>
                <th className="px-5 py-3 text-left font-medium text-gray-500">Created</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {crs.map((cr) => (
                <tr key={cr.id} className="hover:bg-gray-50 transition-colors">
                  <td className="px-5 py-3 text-gray-500">CR-{cr.cr_number}</td>
                  <td className="px-5 py-3">
                    <Link to={`/crs/${cr.id}`} className="text-brand-600 hover:text-brand-700 font-medium">
                      {cr.title}
                    </Link>
                  </td>
                  <td className="px-5 py-3 text-gray-600 capitalize">{cr.category}</td>
                  <td className="px-5 py-3"><PriorityBadge priority={cr.priority} /></td>
                  <td className="px-5 py-3"><StatusBadge status={cr.status} /></td>
                  <td className="px-5 py-3 text-gray-500">
                    {new Date(cr.created_at).toLocaleDateString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {loading && (
          <div className="flex items-center justify-center py-12 text-sm text-gray-500">Loading...</div>
        )}
        {!loading && crs.length === 0 && (
          <div className="flex flex-col items-center justify-center py-12 text-sm text-gray-500">
            <p>No change requests found</p>
            <Link to="/crs/new" className="mt-2 text-brand-600 hover:text-brand-700">Create your first CR</Link>
          </div>
        )}

        {total > 0 && (
          <div className="px-5 py-3 border-t border-gray-100 text-sm text-gray-500">
            Showing {crs.length} of {total} results
          </div>
        )}
      </div>
    </div>
  );
}
