import { api } from "./api";
import type {
  AIRequest,
  Customer,
  Finding,
  InspectionDetail,
  InspectionSummary,
  InspectionTemplate,
  MediaAsset,
  Membership,
  Notification,
  Organization,
  Paginated,
  Plan,
  PortalReportDetail,
  Property,
  Quote,
  Report,
  ReportComment,
  Role,
  User,
  TemplateVersion,
} from "./types";

const org = (id: string) => `/organizations/${id}`;

export const endpoints = {
  // --- Organizations ---
  listOrganizations: () =>
    api.get<Paginated<Organization>>("/organizations/").then((r) => r.data.results),
  createOrganization: (body: { name: string; trade_type?: string }) =>
    api.post<Organization>("/organizations/", body).then((r) => r.data),
  deleteOrganization: (orgId: string) =>
    api.delete(`/organizations/${orgId}/`).then((r) => r.data),
  acceptInvite: (body: { token: string; password: string; full_name?: string }) =>
    api.post("/auth/accept-invite/", body).then((r) => r.data),
  updateProfile: (body: { full_name?: string; email?: string; current_password?: string }) =>
    api.patch<User>("/auth/profile/", body).then((r) => r.data),
  changePassword: (body: { current_password?: string; new_password: string }) =>
    api.post("/auth/change-password/", body).then((r) => r.data),
  requestMagicLink: (email: string) =>
    api.post("/auth/magic-link/", { email }).then((r) => r.data),
  verifyMagicLink: (token: string) =>
    api.post("/auth/magic-link/verify/", { token }).then((r) => r.data),
  verifyEmail: (token: string) =>
    api.post("/auth/verify-email/", { token }).then((r) => r.data),
  resendVerification: () =>
    api.post("/auth/verify-email/resend/").then((r) => r.data),
  requestPasswordReset: (email: string) =>
    api.post("/auth/password-reset/", { email }).then((r) => r.data),
  confirmPasswordReset: (body: { uid: string; token: string; password: string }) =>
    api.post("/auth/password-reset/confirm/", body).then((r) => r.data),
  listRoles: (orgId: string) =>
    api.get<Paginated<Role>>(`${org(orgId)}/roles/`).then((r) => r.data.results),
  listMembers: (orgId: string) =>
    api.get<Paginated<Membership>>(`${org(orgId)}/members/`).then((r) => r.data.results),
  inviteMember: (orgId: string, body: { email: string; role_slug: string }) =>
    api.post<Membership>(`${org(orgId)}/members/`, body).then((r) => r.data),

  // --- Customers ---
  listCustomers: (orgId: string, q?: string) =>
    api
      .get<Paginated<Customer>>(`${org(orgId)}/customers/`, { params: { q } })
      .then((r) => r.data.results),
  getCustomer: (orgId: string, id: string) =>
    api.get<Customer>(`${org(orgId)}/customers/${id}/`).then((r) => r.data),
  createCustomer: (orgId: string, body: Partial<Customer>) =>
    api.post<Customer>(`${org(orgId)}/customers/`, body).then((r) => r.data),
  updateCustomer: (orgId: string, id: string, body: Partial<Customer>) =>
    api.patch<Customer>(`${org(orgId)}/customers/${id}/`, body).then((r) => r.data),
  requestIntake: (orgId: string, body: { email: string; message?: string }) =>
    api.post(`${org(orgId)}/intake-requests/`, body).then((r) => r.data),
  listIntakeRequests: (orgId: string) =>
    api.get<Array<{ id: string; recipient_email: string; status: string; customer: string | null; property: string | null; preferred_at: string | null; created_at: string }>>(
      `${org(orgId)}/intake-requests/`,
    ).then((r) => r.data),
  publicIntake: (token: string) =>
    api.get<{ organization_name: string; message: string }>(`/public/intake/${token}/`).then((r) => r.data),
  publicIntakeSubmit: (token: string, body: Record<string, string>) =>
    api.post(`/public/intake/${token}/submit/`, body).then((r) => r.data),

  // --- Properties ---
  listProperties: (orgId: string, q?: string, customer?: string) =>
    api
      .get<Paginated<Property>>(`${org(orgId)}/properties/`, { params: { q, customer } })
      .then((r) => r.data.results),
  createProperty: (orgId: string, body: Partial<Property>) =>
    api.post<Property>(`${org(orgId)}/properties/`, body).then((r) => r.data),
  updateProperty: (orgId: string, id: string, body: Partial<Property>) =>
    api.patch<Property>(`${org(orgId)}/properties/${id}/`, body).then((r) => r.data),

  // --- Templates ---
  listTemplates: (orgId: string) =>
    api.get<InspectionTemplate[]>(`${org(orgId)}/templates/`).then((r) => r.data),
  getTemplate: (orgId: string, id: string) =>
    api.get<InspectionTemplate>(`${org(orgId)}/templates/${id}/`).then((r) => r.data),
  createTemplate: (orgId: string, body: { name: string; industry?: string; schema?: unknown }) =>
    api.post<TemplateVersion>(`${org(orgId)}/templates/`, body).then((r) => r.data),
  getVersion: (orgId: string, versionId: string) =>
    api.get<TemplateVersion>(`${org(orgId)}/template-versions/${versionId}/`).then((r) => r.data),
  updateVersionSchema: (orgId: string, versionId: string, schema: unknown) =>
    api.patch<TemplateVersion>(`${org(orgId)}/template-versions/${versionId}/`, { schema }).then((r) => r.data),
  publishVersion: (orgId: string, versionId: string) =>
    api.post<TemplateVersion>(`${org(orgId)}/template-versions/${versionId}/publish/`).then((r) => r.data),
  createTemplateVersion: (orgId: string, templateId: string) =>
    api.post<TemplateVersion>(`${org(orgId)}/templates/${templateId}/new-version/`).then((r) => r.data),
  listStarterTemplates: (orgId: string) =>
    api.get<Array<{ key: string; name: string; industry: string; description: string; section_count: number; field_count: number }>>(
      `${org(orgId)}/starter-templates/`,
    ).then((r) => r.data),
  useStarterTemplate: (orgId: string, key: string) =>
    api.post<TemplateVersion>(`${org(orgId)}/starter-templates/${key}/use/`).then((r) => r.data),

  // --- Inspections ---
  listInspections: (orgId: string, params?: { status?: string; mine?: boolean; customer?: string; scheduled_from?: string; scheduled_to?: string }) =>
    api
      .get<Paginated<InspectionSummary>>(`${org(orgId)}/inspections/`, {
        params: {
          status: params?.status, mine: params?.mine ? "true" : undefined, customer: params?.customer,
          scheduled_from: params?.scheduled_from, scheduled_to: params?.scheduled_to,
        },
      })
      .then((r) => r.data.results),
  getInspection: (orgId: string, id: string) =>
    api.get<InspectionDetail>(`${org(orgId)}/inspections/${id}/`).then((r) => r.data),
  scheduleInspection: (orgId: string, id: string, body: { scheduled_at: string; duration_minutes?: number; assigned_to?: string }) =>
    api.post<InspectionDetail>(`${org(orgId)}/inspections/${id}/schedule/`, body).then((r) => r.data),
  assignInspection: (orgId: string, id: string, assignedTo: string) =>
    api.post<InspectionDetail>(`${org(orgId)}/inspections/${id}/assign/`, { assigned_to: assignedTo }).then((r) => r.data),
  getAgreement: (orgId: string, id: string) =>
    api.get<{ exists: boolean; signed?: boolean; signer_name?: string; signed_at?: string | null }>(`${org(orgId)}/inspections/${id}/agreement/`).then((r) => r.data),
  sendAgreement: (orgId: string, id: string) =>
    api.post<{ sent: boolean; signed: boolean }>(`${org(orgId)}/inspections/${id}/agreement/`, {}).then((r) => r.data),
  publicAgreement: (token: string) =>
    api.get<{ organization_name: string; body: string; signed: boolean; signer_name: string; signed_at: string | null }>(`/public/agreements/${token}/`).then((r) => r.data),
  signAgreement: (token: string, name: string) =>
    api.post<{ signed: boolean; signer_name: string; signed_at: string }>(`/public/agreements/${token}/`, { name }).then((r) => r.data),
  createInspection: (orgId: string, body: { property: string; template_version: string; customer?: string; scheduled_at?: string | null }) =>
    api.post<InspectionDetail>(`${org(orgId)}/inspections/`, body).then((r) => r.data),
  saveResponse: (orgId: string, id: string, body: { field_key: string; value: unknown; severity?: string; recommendation?: string }) =>
    api.put(`${org(orgId)}/inspections/${id}/responses/`, body).then((r) => r.data),
  transition: (orgId: string, id: string, action: string) =>
    api.post<InspectionDetail>(`${org(orgId)}/inspections/${id}/${action}/`).then((r) => r.data),

  // --- Report messages (two-way chat) ---
  getInspectionMessages: (orgId: string, inspectionId: string) =>
    api
      .get<{ report_id: string | null; receipt_confirmed_at: string | null; messages: ReportComment[] }>(
        `${org(orgId)}/inspections/${inspectionId}/messages/`,
      )
      .then((r) => r.data),
  postInspectionMessage: (orgId: string, inspectionId: string, body: string) =>
    api.post<ReportComment>(`${org(orgId)}/inspections/${inspectionId}/messages/`, { body }).then((r) => r.data),

  // --- Findings ---
  listFindings: (orgId: string, inspectionId: string) =>
    api.get<Finding[]>(`${org(orgId)}/inspections/${inspectionId}/findings/`).then((r) => r.data),
  createFinding: (orgId: string, inspectionId: string, body: Partial<Finding>) =>
    api.post<Finding>(`${org(orgId)}/inspections/${inspectionId}/findings/`, body).then((r) => r.data),

  // --- Media ---
  requestUpload: (orgId: string, body: { filename: string; content_type: string; size_bytes: number; inspection?: string }) =>
    api.post<{ asset: MediaAsset; upload: { url: string; method: string; headers: Record<string, string>; storage_key: string } }>(
      `${org(orgId)}/media/`,
      body,
    ).then((r) => r.data),
  completeUpload: (orgId: string, assetId: string) =>
    api.post<MediaAsset>(`${org(orgId)}/media/${assetId}/complete/`).then((r) => r.data),
  listMedia: (orgId: string, inspectionId: string) =>
    api
      .get<Paginated<MediaAsset>>(`${org(orgId)}/media/`, { params: { inspection: inspectionId } })
      .then((r) => r.data.results),

  // --- AI ---
  generateSummary: (orgId: string, inspectionId: string) =>
    api.post<AIRequest>(`${org(orgId)}/inspections/${inspectionId}/ai/summary/`).then((r) => r.data),
  acceptAI: (orgId: string, requestId: string) =>
    api.post<AIRequest>(`${org(orgId)}/ai/requests/${requestId}/accept/`).then((r) => r.data),
  draftFinding: (orgId: string, inspectionId: string, note: string, clientKey?: string) =>
    api
      .post<AIRequest>(`${org(orgId)}/inspections/${inspectionId}/ai/finding-draft/`, {
        note,
        client_key: clientKey,
      })
      .then((r) => r.data),
  confirmFindingDraft: (orgId: string, requestId: string, overrides?: Record<string, unknown>) =>
    api
      .post<Finding>(`${org(orgId)}/ai/requests/${requestId}/confirm-finding/`, { overrides })
      .then((r) => r.data),
  photoFinding: (orgId: string, inspectionId: string, imageB64: string) =>
    api
      .post<AIRequest>(`${org(orgId)}/inspections/${inspectionId}/ai/photo-finding/`, { image_b64: imageB64 })
      .then((r) => r.data),
  rewriteFinding: (orgId: string, inspectionId: string, title: string, note: string) =>
    api
      .post<AIRequest>(`${org(orgId)}/inspections/${inspectionId}/ai/rewrite-finding/`, { title, note })
      .then((r) => r.data),
  homeownerNarrative: (orgId: string, inspectionId: string) =>
    api
      .post<AIRequest>(`${org(orgId)}/inspections/${inspectionId}/ai/homeowner-narrative/`)
      .then((r) => r.data),
  parseIntake: (orgId: string, text: string) =>
    api.post<AIRequest>(`${org(orgId)}/ai/parse-intake/`, { text }).then((r) => r.data),
  getAIUsage: (orgId: string) =>
    api
      .get<{
        total: number;
        accepted: number;
        edited: number;
        accept_rate: number;
        edit_rate: number;
        spend_this_month_cents: number;
        by_kind: { kind: string; count: number; edited: number }[];
      }>(`${org(orgId)}/ai/usage/`)
      .then((r) => r.data),
  getAISettings: (orgId: string) =>
    api
      .get<{ enabled: boolean; monthly_budget_cents: number; spend_this_month_cents: number }>(`${org(orgId)}/ai/settings/`)
      .then((r) => r.data),
  updateAISettings: (orgId: string, body: { enabled?: boolean; monthly_budget_cents?: number }) =>
    api
      .patch<{ enabled: boolean; monthly_budget_cents: number; spend_this_month_cents: number }>(`${org(orgId)}/ai/settings/`, body)
      .then((r) => r.data),
  draftMarketing: (orgId: string, goal: string) =>
    api.post<AIRequest>(`${org(orgId)}/ai/draft-marketing/`, { goal }).then((r) => r.data),
  generateTemplate: (orgId: string, prompt: string) =>
    api.post<AIRequest>(`${org(orgId)}/ai/generate-template/`, { prompt }).then((r) => r.data),
  confirmTemplate: (orgId: string, requestId: string) =>
    api
      .post<{ template_version_id: string }>(`${org(orgId)}/ai/requests/${requestId}/confirm-template/`)
      .then((r) => r.data),

  // --- Reports ---
  listReports: (orgId: string, inspectionId: string) =>
    api
      .get<Paginated<Report>>(`${org(orgId)}/inspections/${inspectionId}/reports/`)
      .then((r) => r.data.results),
  generateReport: (orgId: string, inspectionId: string) =>
    api.post<Report>(`${org(orgId)}/inspections/${inspectionId}/reports/`).then((r) => r.data),
  publishReport: (orgId: string, reportId: string) =>
    api.post<Report>(`${org(orgId)}/reports/${reportId}/publish/`).then((r) => r.data),
  reviewReport: (orgId: string, reportId: string) =>
    api.post<Report>(`${org(orgId)}/reports/${reportId}/review/`).then((r) => r.data),
  shareReport: (orgId: string, reportId: string, body: { name?: string; email: string }) =>
    api.post(`${org(orgId)}/reports/${reportId}/share/`, body).then((r) => r.data),
  listReportShares: (orgId: string, reportId: string) =>
    api.get<Array<{ id: string; name: string; email: string; role: string; created_at: string }>>(`${org(orgId)}/reports/${reportId}/share/`).then((r) => r.data),

  // --- Quotes ---
  listQuotes: (orgId: string, customer?: string) =>
    api.get<Paginated<Quote>>(`${org(orgId)}/quotes/`, { params: { customer } }).then((r) => r.data.results),
  getInspectionQuote: (orgId: string, inspectionId: string) =>
    api
      .get<Paginated<Quote>>(`${org(orgId)}/quotes/`, { params: { inspection: inspectionId } })
      .then((r) => r.data.results[0] ?? null),
  listCatalog: (orgId: string) =>
    api
      .get<Paginated<{ id: string; name: string; sku: string; unit: string; unit_price: string }>>(
        `${org(orgId)}/catalog-items/`,
      )
      .then((r) => r.data.results),
  getQuote: (orgId: string, id: string) =>
    api.get<Quote>(`${org(orgId)}/quotes/${id}/`).then((r) => r.data),
  createQuote: (orgId: string, body: { customer: string; inspection?: string; tax_rate?: string }) =>
    api.post<Quote>(`${org(orgId)}/quotes/`, body).then((r) => r.data),
  addLineItem: (orgId: string, quoteId: string, body: { description?: string; quantity?: string; unit_price?: string; catalog_item?: string; finding?: string }) =>
    api.post(`${org(orgId)}/quotes/${quoteId}/line-items/`, body).then((r) => r.data),
  removeLineItem: (orgId: string, quoteId: string, lineItemId: string) =>
    api.delete<Quote>(`${org(orgId)}/quotes/${quoteId}/line-items/${lineItemId}/`).then((r) => r.data),
  sendQuote: (orgId: string, quoteId: string) =>
    api.post<Quote>(`${org(orgId)}/quotes/${quoteId}/send/`).then((r) => r.data),
  updateQuoteTax: (orgId: string, quoteId: string, taxRate: string) =>
    api.patch<Quote>(`${org(orgId)}/quotes/${quoteId}/`, { tax_rate: taxRate }).then((r) => r.data),

  // --- Developer API (GROW-4) ---
  listApiTokens: (orgId: string) =>
    api.get<Array<{ id: string; name: string; prefix: string; revoked: boolean; last_used_at: string | null; created_at: string }>>(`${org(orgId)}/api-tokens/`).then((r) => r.data),
  createApiToken: (orgId: string, name: string) =>
    api.post<{ id: string; name: string; token: string }>(`${org(orgId)}/api-tokens/`, { name }).then((r) => r.data),
  revokeApiToken: (orgId: string, id: string) =>
    api.delete(`${org(orgId)}/api-tokens/`, { data: { id } }).then((r) => r.data),
  listWebhooks: (orgId: string) =>
    api.get<Array<{ id: string; url: string; event_types: string[]; active: boolean; created_at: string }>>(`${org(orgId)}/webhooks/`).then((r) => r.data),
  createWebhook: (orgId: string, body: { url: string; event_types: string[] }) =>
    api.post<{ id: string; url: string; secret: string }>(`${org(orgId)}/webhooks/`, body).then((r) => r.data),
  deleteWebhook: (orgId: string, id: string) =>
    api.delete(`${org(orgId)}/webhooks/`, { data: { id } }).then((r) => r.data),

  // --- Analytics ---
  getAnalytics: (orgId: string) =>
    api.get<{
      inspections: { total: number; last_30_days: number; by_status: Record<string, number> };
      reports_published: number;
      quotes: { sent: number; approved: number; declined: number; approval_rate: number };
      revenue: { approved_total: string; currency: string };
      funnel: { inspections: number; reports_published: number; quotes_sent: number; quotes_approved: number };
    }>(`${org(orgId)}/analytics/`).then((r) => r.data),

  // --- Invoicing / job payments (PAY-1) ---
  createInvoice: (orgId: string, quoteId: string) =>
    api.post<{ id: string; number: string; amount: string; status: string; checkout_url: string }>(`${org(orgId)}/invoices/`, { quote: quoteId }).then((r) => r.data),
  listInvoices: (orgId: string, customer?: string) =>
    api.get<Array<{ id: string; number: string; amount: string; currency: string; status: string; checkout_url: string; paid_at: string | null }>>(`${org(orgId)}/invoices/`, { params: { customer } }).then((r) => r.data),

  // --- Marketing (GROW-7) ---
  listCampaigns: (orgId: string) =>
    api.get<Array<{ id: string; segment: string; subject: string; recipient_count: number; created_at: string }>>(`${org(orgId)}/campaigns/`).then((r) => r.data),
  sendCampaign: (orgId: string, body: { segment: string; subject: string; body: string }) =>
    api.post<{ id: string; recipient_count: number }>(`${org(orgId)}/campaigns/`, body).then((r) => r.data),

  // --- Service plans (GROW-2) ---
  listServicePlans: (orgId: string, customer: string) =>
    api.get<Array<{ id: string; customer: string; property: string | null; template_version: string | null; cadence: string; next_visit_at: string; active: boolean }>>(`${org(orgId)}/service-plans/`, { params: { customer } }).then((r) => r.data),
  createServicePlan: (orgId: string, body: { customer: string; property?: string; template_version?: string; cadence: string; next_visit_at: string }) =>
    api.post(`${org(orgId)}/service-plans/`, body).then((r) => r.data),
  cancelServicePlan: (orgId: string, id: string) =>
    api.delete(`${org(orgId)}/service-plans/`, { data: { id } }).then((r) => r.data),

  // --- Reviews (GROW-1) ---
  requestReview: (orgId: string, inspectionId: string) =>
    api.post(`${org(orgId)}/inspections/${inspectionId}/review-request/`, {}).then((r) => r.data),
  getReviews: (orgId: string) =>
    api.get<{ summary: { average: number | null; count: number }; reviews: Array<{ id: string; rating: number; body: string; author_name: string; submitted_at: string }> }>(`${org(orgId)}/reviews/`).then((r) => r.data),
  publicReview: (token: string) =>
    api.get<{ organization_name: string; submitted: boolean; rating: number | null }>(`/public/reviews/${token}/`).then((r) => r.data),
  submitReview: (token: string, body: { rating: number; body?: string; author_name?: string }) =>
    api.post(`/public/reviews/${token}/`, body).then((r) => r.data),

  // --- Activity / messages ---
  listNotifications: (orgId: string) =>
    api
      .get<{ pending_events: number; results: Notification[] }>(`${org(orgId)}/notifications/`)
      .then((r) => r.data),

  // --- Client portal (homeowner accounts, cross-inspector) ---
  portalSummary: () =>
    api.get<{
      name: string;
      email: string;
      counts: { reports: number; quotes: number; inspections: number };
      organizations: Array<{ id: string; name: string; trade_type: string }>;
    }>("/portal/summary/").then((r) => r.data),
  portalReports: () =>
    api.get<Array<{ id: string; organization: string; trade_type: string; reference: string; property_address: string; published_at: string | null; last_reply_at: string | null }>>(
      "/portal/reports/",
    ).then((r) => r.data),
  portalReport: (id: string) =>
    api.get<PortalReportDetail>(`/portal/reports/${id}/`).then((r) => r.data),
  portalReportMessage: (id: string, body: string) =>
    api.post<ReportComment>(`/portal/reports/${id}/messages/`, { body }).then((r) => r.data),
  portalQuotes: () =>
    api.get<Array<Quote & { organization: string }>>("/portal/quotes/").then((r) => r.data),
  portalQuote: (id: string) =>
    api.get<Quote & { organization: string }>(`/portal/quotes/${id}/`).then((r) => r.data),
  portalQuoteRespond: (id: string, approve: boolean) =>
    api.post<Quote>(`/portal/quotes/${id}/respond/`, { approve }).then((r) => r.data),
  portalInspections: () =>
    api.get<Array<{ id: string; reference: string; status: string; organization: string; property_address: string; created_at: string }>>(
      "/portal/inspections/",
    ).then((r) => r.data),
  portalDirectory: () =>
    api.get<Array<{ id: string; name: string; trade_type: string; connected: boolean }>>("/portal/directory/").then((r) => r.data),
  portalConnect: (orgId: string) =>
    api.post<{ connected: boolean; created: boolean; organization: string }>(`/portal/directory/${orgId}/contact/`).then((r) => r.data),

  // --- Billing ---
  listPlans: (orgId: string) =>
    api.get<Plan[]>(`${org(orgId)}/billing/plans/`).then((r) => r.data),
  getSubscription: (orgId: string) =>
    api.get(`${org(orgId)}/billing/subscription/`).then((r) => r.data),

  // --- Public (no auth) ---
  publicReport: (token: string) => api.get(`/public/reports/${token}/`).then((r) => r.data),
  publicReportComment: (token: string, body: { author_name?: string; body: string }) =>
    api.post(`/public/reports/${token}/comments/`, body).then((r) => r.data),
  publicReportConfirm: (token: string) => api.post(`/public/reports/${token}/confirm/`).then((r) => r.data),
  publicReportAsk: (token: string, question: string) =>
    api.post<{ answer: string }>(`/public/reports/${token}/ask/`, { question }).then((r) => r.data),
  publicAddRepairItem: (token: string, body: { finding_id?: string; title: string; severity?: string; action?: string; note?: string; author_name?: string }) =>
    api.post(`/public/reports/${token}/repair-items/`, body).then((r) => r.data),
  publicRemoveRepairItem: (token: string, itemId: string) =>
    api.delete(`/public/reports/${token}/repair-items/${itemId}/`).then((r) => r.data),
  publicQuote: (token: string) => api.get(`/public/quotes/${token}/`).then((r) => r.data),
  publicQuoteRespond: (token: string, approve: boolean) =>
    api
      .post(`/public/quotes/${token}/respond/`, { approve, acknowledged: true })
      .then((r) => r.data),
};
