import { request } from "./session";

export const api = {
  salesDashboardOverview: (months=6) => request("/dashboard/overview?months="+months),
  capabilities: () => request("/integrations/crm/capabilities"),
  crmLogs: () => request("/integrations/crm/logs"),
  crmMappings: () => request("/integrations/crm/mappings"),
  hubspotStatus: () => request("/integrations/crm/hubspot/status", {cache:"no-store"}),
  connectHubspot: access_token => request("/integrations/crm/hubspot/session", {
    method:"POST", body:JSON.stringify({access_token}), cache:"no-store",
  }),
  disconnectHubspot: () => request("/integrations/crm/hubspot/session", {method:"DELETE", cache:"no-store"}),
  hubspotContacts: (params = {}, personal = false) =>
    request("/integrations/crm/hubspot/" + (personal ? "session/" : "") + "contacts?" + new URLSearchParams(params), {cache:"no-store"}),
  syncContacts: (platform, records) =>
    request(`/integrations/crm/${platform}/sync`, {
      method: "POST", body: JSON.stringify({ records }),
    }),
  conversations: () => request("/conversations?limit=200"),
  summarize: (meeting) => request("/conversations/summarize", {
    method: "POST", body: JSON.stringify(meeting),
  }),
  transcribe: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/conversations/transcribe", { method: "POST", body: form });
  },
  meetingDraft: (id) => request(`/conversations/${id}/draft`, { method: "POST" }),

  // =====================================================
  // MILESTONE 1: BASIC APIs
  // =====================================================

  stages: () =>
    request("/stages"),

  stats: () =>
    request("/stats"),

  listLeads: (q = "", status = "") =>
    request(
      `/leads?${new URLSearchParams({
        ...(q && { q }),
        ...(status && { status }),
      })}`
    ),

  createLead: (data) =>
    request("/leads", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  updateLead: (id, data) =>
    request(`/leads/${id}`, {
      method: "PUT",
      body: JSON.stringify(data),
    }),

  deleteLead: (id) =>
    request(`/leads/${id}`, {
      method: "DELETE",
    }),

  getIntelligence: (id) =>
    request(`/leads/${id}/intelligence`),

  analyzeLead: (id) =>
    request(`/leads/${id}/analyze`, {
      method: "POST",
    }),

  importCsv: (file) => {
    const form = new FormData();
    form.append("file", file);

    return request("/leads/import", {
      method: "POST",
      body: form,
    });
  },

  // =====================================================
  // MILESTONE 2: ML SCORING AND QUALIFICATION
  // =====================================================

  getModelInfo: () =>
    request("/scoring/model"),

  model: () =>
    request("/scoring/model"),

  trainModel: (source = "auto") =>
    request("/scoring/train", {
      method: "POST",
      body: JSON.stringify({ source }),
    }),

  getQualification: (id) =>
    request(`/leads/${id}/qualification`),

  qualification: (id) =>
    request(`/leads/${id}/qualification`),

  // =====================================================
  // MILESTONE 2: AI OUTREACH
  // =====================================================

  generateOutreach: (id, data = {}) =>
    request(`/leads/${id}/outreach/generate`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  editOutreach: (campaignId, data) =>
    request(`/outreach/${campaignId}`, {
      method: "PUT",
      body: JSON.stringify(data),
    }),

  sendOutreach: (campaignId) =>
    request(`/outreach/${campaignId}/send`, {
      method: "POST",
    }),

  getOutreach: (campaignId) =>
    request(`/outreach/${campaignId}`),

  // =====================================================
  // MILESTONE 2: ENGAGEMENT TRACKING
  // =====================================================

  getEngagement: (leadId) =>
    request(`/leads/${leadId}/engagement`),

  engagement: (leadId) =>
    request(`/leads/${leadId}/engagement`),

  getRecommendation: (leadId) =>
    request(`/leads/${leadId}/recommendation`),

  recommendation: (leadId) =>
    request(`/leads/${leadId}/recommendation`),

  trackEvent: (leadId, data) =>
    request(`/leads/${leadId}/events`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  recordEvent: (leadId, type, campaignId) =>
    request(`/leads/${leadId}/events`, {
      method: "POST",
      body: JSON.stringify({
        event_type: type,
        ...(campaignId != null && {
          campaign_id: campaignId,
        }),
      }),
    }),

  // =====================================================
  // MILESTONE 2: OUTREACH CAMPAIGN HISTORY
  // =====================================================

  outreachCampaigns: (leadId) =>
    request(`/leads/${leadId}/outreach/campaigns`),

  // =====================================================
  // MILESTONE 2: OUTREACH ANALYTICS
  // =====================================================

  outreachAnalytics: () =>
    request("/outreach/analytics"),
};
