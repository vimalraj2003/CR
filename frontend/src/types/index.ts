/* ---- Core domain types ---- */

export interface User {
  id: string;
  email: string;
  display_name: string;
  role_id: string | null;
  department_id: string | null;
  is_active: boolean;
  role?: Role;
  department?: Department;
}

export interface Role {
  id: string;
  name: string;
  permissions: string[];
  is_system: boolean;
}

export interface Department {
  id: string;
  name: string;
  parent_id: string | null;
  manager_id: string | null;
}

export type CRStatus =
  | 'draft'
  | 'submitted'
  | 'in_review'
  | 'approved'
  | 'rejected'
  | 'implementing'
  | 'closed'
  | 'cancelled'
  | 'info_requested'
  | 'escalated';

export type CRCategory =
  | 'bug_fix'
  | 'enhancement'
  | 'infrastructure'
  | 'security'
  | 'emergency';

export type CRPriority = 'low' | 'medium' | 'high' | 'critical';
export type RiskLevel = 'low' | 'medium' | 'high';

export interface ChangeRequest {
  id: string;
  cr_number: number;
  title: string;
  description: string;
  requester_id: string;
  application_id: string | null;
  category: CRCategory;
  priority: CRPriority;
  risk_level: RiskLevel;
  status: CRStatus;
  affected_systems: string[];
  rollback_plan: string | null;
  testing_plan: string | null;
  change_window_start: string | null;
  change_window_end: string | null;
  submitted_at: string | null;
  resolved_at: string | null;
  created_at: string;
  updated_at: string;
  requester?: User;
  application?: Application;
  tags?: CRTag[];
}

export interface CRTag {
  cr_id: string;
  tag: string;
}

export interface Application {
  id: string;
  name: string;
  code: string;
  description: string | null;
  owner_id: string;
  owner_name: string | null;
  is_active: boolean;
  cr_count: number;
  created_at: string;
  updated_at: string;
}

export interface ApplicationInput {
  name: string;
  code: string;
  description: string;
  owner_id: string;
}

export interface Comment {
  id: string;
  cr_id: string;
  author_id: string;
  body: string;
  parent_comment_id: string | null;
  is_internal: boolean;
  created_at: string;
  author?: User;
}

export interface CRHistory {
  id: string;
  cr_id: string;
  changed_by: string;
  field_name: string;
  old_value: string | null;
  new_value: string | null;
  changed_at: string;
}

/* ---- Approval types ---- */

export type StageStatus =
  | 'pending'
  | 'in_progress'
  | 'approved'
  | 'rejected'
  | 'escalated'
  | 'info_requested';

export type ApprovalOutcome = 'pending' | 'approved' | 'rejected';

export interface ApprovalStage {
  id: string;
  instance_id: string;
  stage_order: number;
  status: StageStatus;
  assigned_to: string;
  delegated_to: string | null;
  decided_by: string | null;
  decided_at: string | null;
  sla_deadline: string | null;
  is_parallel: boolean;
  comments: string | null;
}

export interface ApprovalInstance {
  id: string;
  cr_id: string;
  template_id: string;
  outcome: ApprovalOutcome;
  stages: ApprovalStage[];
}

export interface ApprovalTemplate {
  id: string;
  name: string;
  category: string | null;
  is_default: boolean;
  stages: TemplateStage[];
}

export interface TemplateStage {
  id: string;
  template_id: string;
  stage_order: number;
  stage_name: string;
  approver_type: string;
  approver_value: string;
  is_parallel: boolean;
  sla_hours: number | null;
}

/* ---- Notifications ---- */

export interface Notification {
  id: string;
  user_id: string;
  cr_id: string | null;
  channel: string;
  event_type: string;
  subject: string;
  body: string;
  is_read: boolean;
  created_at: string;
}

/* ---- Dashboard ---- */

export interface DashboardStats {
  by_status: Record<string, number>;
  my_pending_approvals: number;
  my_crs_total: number;
  overdue_stages: number;
}

/* ---- Auth ---- */

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

/* ---- Pagination ---- */

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  next_cursor: string | null;
}
