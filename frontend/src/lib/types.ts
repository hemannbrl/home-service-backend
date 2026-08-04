// Types mirroring the backend API contracts.

export type Paginated<T> = {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
};

export type User = {
  id: string;
  email: string;
  full_name: string;
  is_staff: boolean;
  email_verified?: boolean;
  has_organizations?: boolean;
};

export type Organization = {
  id: string;
  name: string;
  slug: string;
  trade_type: string;
  timezone: string;
  default_currency: string;
  subscription_status: string;
  branding_settings: Record<string, unknown>;
  report_settings: Record<string, unknown>;
  created_at: string;
};

export type Role = {
  id: string;
  slug: string;
  name: string;
  permissions: string[];
  is_system: boolean;
};

export type Membership = {
  id: string;
  user_id?: string;
  user_name?: string;
  user_email: string;
  role_slug: string;
  role_name: string;
  status: string;
  joined_at: string | null;
  created_at: string;
};

export type Customer = {
  id: string;
  name: string;
  email: string;
  phone: string;
  preferred_contact_method: string;
  notes: string;
  created_at: string;
  updated_at: string;
};

export type Property = {
  id: string;
  customer: string;
  customer_name: string;
  address_line1: string;
  address_line2: string;
  city: string;
  state: string;
  postal_code: string;
  country: string;
  property_type: string;
  year_built: number | null;
  metadata: Record<string, unknown>;
  full_address: string;
  created_at: string;
  updated_at: string;
};

export type TemplateField = {
  key: string;
  type: string;
  label: string;
  required?: boolean;
  options?: string[];
  unit?: string;
  visible_when?: { field: string; equals: unknown };
  fields?: TemplateField[];
};

export type TemplateSection = {
  key: string;
  title: string;
  fields: TemplateField[];
};

export type TemplateSchema = { sections: TemplateSection[] };

export type TemplateVersion = {
  id: string;
  template: string;
  version_number: number;
  status: "draft" | "published";
  schema: TemplateSchema;
  notes: string;
  published_at: string | null;
  created_at: string;
  updated_at: string;
};

export type InspectionTemplate = {
  id: string;
  name: string;
  industry: string;
  status: string;
  versions: Array<Pick<TemplateVersion, "id" | "version_number" | "status" | "published_at" | "notes">>;
  created_at: string;
};

export type InspectionStatus =
  | "draft"
  | "scheduled"
  | "in_progress"
  | "submitted"
  | "under_review"
  | "approved"
  | "published"
  | "cancelled";

export type InspectionSummary = {
  id: string;
  reference: string;
  status: InspectionStatus;
  customer_name: string;
  property_address: string;
  assigned_to: string | null;
  scheduled_at: string | null;
  duration_minutes?: number;
  receipt_confirmed?: boolean;
  message_count?: number;
  created_at: string;
};

export type InspectionResponse = {
  id: string;
  field_key: string;
  value_type: string;
  value_json: unknown;
  severity: string;
  recommendation: string;
  display_order: number;
  updated_at: string;
};

export type Finding = {
  id: string;
  inspection: string;
  category: string;
  title: string;
  description: string;
  severity: string;
  status: string;
  recommended_action: string;
  estimated_urgency: string;
  display_order: number;
};

export type InspectionDetail = {
  id: string;
  reference: string;
  status: InspectionStatus;
  property: string;
  customer: string;
  template_version: string;
  schema: TemplateSchema;
  assigned_to: string | null;
  scheduled_at: string | null;
  started_at: string | null;
  completed_at: string | null;
  reviewed_at: string | null;
  published_at: string | null;
  internal_notes: string;
  responses: InspectionResponse[];
  findings: Finding[];
  created_at: string;
};

export type MediaAsset = {
  id: string;
  inspection: string | null;
  media_type: string;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  width: number | null;
  height: number | null;
  processing_status: string;
  processing_error: string;
  download_url: string | null;
  thumbnail_url: string | null;
  created_at: string;
};

export type Report = {
  id: string;
  inspection: string;
  version: number;
  status: string;
  pdf_url: string | null;
  receipt_confirmed_at?: string | null;
  comments?: ReportComment[];
  repair_items?: RepairItem[];
  generated_at: string | null;
  published_at: string | null;
  reviewed_at: string | null;
  public_expires_at: string | null;
  public_revoked: boolean;
  created_at: string;
  public_url?: string;
};

export type ReportComment = {
  id: string;
  author_name: string;
  author_role?: "client" | "inspector";
  body: string;
  created_at: string;
};

export type RepairItem = {
  id: string;
  finding_id: string;
  title: string;
  severity: string;
  action: string;
  note: string;
  author_name: string;
  created_at: string;
};

export type PortalReportDetail = {
  id: string;
  organization: string;
  trade_type: string;
  reference: string;
  property_address: string;
  published_at: string | null;
  pdf_url: string | null;
  messages: ReportComment[];
  snapshot_data: {
    organization?: { name?: string };
    customer?: { name?: string };
    property?: { address?: string };
    findings?: Array<{ id: string; title: string; description?: string; severity: string; recommended_action?: string }>;
  };
};

export type Notification = {
  id: string;
  recipient_email: string;
  subject: string;
  body: string;
  status: string;
  error: string;
  sent_at: string | null;
  created_at: string;
};

export type Quote = {
  id: string;
  number: string;
  status: string;
  customer: string;
  customer_name?: string;
  inspection: string | null;
  currency: string;
  subtotal: string;
  tax_rate: string;
  tax_amount: string;
  total: string;
  notes: string;
  valid_until: string | null;
  approved_at: string | null;
  line_items: QuoteLineItem[];
  created_at: string;
  public_url?: string;
};

export type QuoteLineItem = {
  id: string;
  finding: string | null;
  catalog_item: string | null;
  description: string;
  quantity: string;
  unit_price: string;
  line_total: string;
  display_order: number;
};

export type Plan = {
  code: string;
  name: string;
  price: string;
  interval: string;
  max_users: number;
  max_inspections_per_month: number;
  features: string[];
};

export type AIRequest = {
  id: string;
  inspection: string | null;
  kind: string;
  model_name: string;
  output_json: {
    summary?: string;
    priority_findings?: unknown[];
    // finding-draft fields
    title?: string;
    category?: string;
    description?: string;
    severity?: string;
    estimated_urgency?: string;
    recommended_action?: string;
    // quote-suggestion + narrative fields
    line_items?: { finding_id: string; catalog_sku: string; quantity: number; description: string }[];
    narrative?: string;
    whats_urgent?: string[];
    // top-of-funnel: template / marketing / intake
    name?: string;
    sections?: unknown[];
    subject?: string;
    body?: string;
    email?: string;
    phone?: string;
    address?: string;
    preferred_time?: string;
    notes?: string;
  };
  accepted: boolean;
  created_at: string;
};
