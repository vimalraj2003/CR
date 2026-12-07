import axios from 'axios';
import type {
  ChangeRequest, TokenResponse, DashboardStats,
  PaginatedResponse, ApprovalStage, ApprovalInstance,
  ApprovalTemplate, Notification, User, Comment, CRHistory, Application, ApplicationInput,
} from '@/types';

const api = axios.create({
  baseURL: '/api/v1',
  headers: { 'Content-Type': 'application/json' },
});

// Attach JWT to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Auto-refresh on 401
api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true;
      const refresh = localStorage.getItem('refresh_token');
      if (refresh) {
        try {
          const { data } = await axios.post('/api/v1/auth/refresh', {
            refresh_token: refresh,
          });
          localStorage.setItem('access_token', data.access_token);
          localStorage.setItem('refresh_token', data.refresh_token);
          original.headers.Authorization = `Bearer ${data.access_token}`;
          return api(original);
        } catch {
          localStorage.clear();
          window.location.href = '/login';
        }
      }
    }
    return Promise.reject(error);
  }
);

/* ---- Auth ---- */

export const authApi = {
  login: (email: string, password: string) =>
    api.post<TokenResponse>('/auth/login', { email, password }).then((r) => r.data),

  ssoLogin: () =>
    api.get<{ redirect_url: string }>('/auth/sso/login').then((r) => r.data),

  logout: () => api.post('/auth/logout'),

  me: () => api.get<User>('/users/me').then((r) => r.data),
};

/* ---- Change Requests ---- */

export const crApi = {
  list: (params?: Record<string, string | number | undefined>) =>
    api.get<PaginatedResponse<ChangeRequest>>('/change-requests', { params }).then((r) => r.data),

  get: (id: string) =>
    api.get<ChangeRequest>(`/change-requests/${id}`).then((r) => r.data),

  create: (data: Partial<ChangeRequest> & { submit?: boolean; tags?: string[] }) =>
    api.post<ChangeRequest>('/change-requests', data).then((r) => r.data),

  update: (id: string, data: Partial<ChangeRequest>) =>
    api.patch<ChangeRequest>(`/change-requests/${id}`, data).then((r) => r.data),

  submit: (id: string) =>
    api.post<ChangeRequest>(`/change-requests/${id}/submit`).then((r) => r.data),

  cancel: (id: string) =>
    api.post<ChangeRequest>(`/change-requests/${id}/cancel`).then((r) => r.data),

  addComment: (id: string, body: string, is_internal = false, parent_comment_id?: string) =>
    api.post<Comment>(`/change-requests/${id}/comments`, {
      body, is_internal, parent_comment_id,
    }).then((r) => r.data),

  getHistory: (id: string) =>
    api.get<CRHistory[]>(`/change-requests/${id}/history`).then((r) => r.data),
};

/* ---- Approvals ---- */

export const approvalApi = {
  getQueue: () =>
    api.get<ApprovalStage[]>('/approvals/queue').then((r) => r.data),

  getInstance: (crId: string) =>
    api.get<ApprovalInstance>(`/approvals/instances/${crId}`).then((r) => r.data),

  approve: (stageId: string, comments?: string) =>
    api.post<ApprovalStage>(`/approvals/stages/${stageId}/approve`, { comments }).then((r) => r.data),

  reject: (stageId: string, comments: string) =>
    api.post<ApprovalStage>(`/approvals/stages/${stageId}/reject`, { comments }).then((r) => r.data),

  delegate: (stageId: string, delegate_to: string) =>
    api.post<ApprovalStage>(`/approvals/stages/${stageId}/delegate`, { delegate_to }).then((r) => r.data),

  requestInfo: (stageId: string, message: string) =>
    api.post<ApprovalStage>(`/approvals/stages/${stageId}/request-info`, { message }).then((r) => r.data),

  listTemplates: () =>
    api.get<ApprovalTemplate[]>('/approvals/templates').then((r) => r.data),

  createTemplate: (data: Partial<ApprovalTemplate>) =>
    api.post<ApprovalTemplate>('/approvals/templates', data).then((r) => r.data),
};

/* ---- Notifications ---- */

export const notificationApi = {
  list: (unread_only = false) =>
    api.get<{ items: Notification[]; total: number }>('/notifications', {
      params: { unread_only },
    }).then((r) => r.data),

  markRead: (id: string) =>
    api.post(`/notifications/${id}/read`),

  markAllRead: () =>
    api.post('/notifications/read-all'),
};

/* ---- Reports ---- */

export const reportApi = {
  dashboard: () =>
    api.get<DashboardStats>('/reports/dashboard').then((r) => r.data),

  analytics: (params?: { period_start?: string; period_end?: string }) =>
    api.get('/reports/analytics', { params }).then((r) => r.data),

  auditLog: (params?: Record<string, string | number>) =>
    api.get('/reports/audit-log', { params }).then((r) => r.data),
};

/* ---- Users (admin) ---- */

export const userApi = {
  list: () => api.get<User[]>('/users').then((r) => r.data),
  create: (data: Partial<User> & { password?: string }) =>
    api.post<User>('/users', data).then((r) => r.data),
  update: (id: string, data: Partial<User>) =>
    api.patch<User>(`/users/${id}`, data).then((r) => r.data),
};

export const applicationApi = {
  list: (includeInactive = false) =>
    api
      .get<Application[]>('/admin/applications', { params: { include_inactive: includeInactive } })
      .then((r) => r.data),
  create: (data: ApplicationInput) =>
    api.post<Application>('/admin/applications', data).then((r) => r.data),
  update: (id: string, data: Partial<ApplicationInput> & { is_active?: boolean }) =>
    api.patch<Application>(`/admin/applications/${id}`, data).then((r) => r.data),
};

export default api;
