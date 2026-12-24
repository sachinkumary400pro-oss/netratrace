export interface User {
  id: number
  username: string
  email: string
  full_name: string
  badge_number?: string | null
  department: string
  role: 'admin' | 'investigator'
  is_active: boolean
  created_at: string
  last_login_at?: string | null
}

export interface Indicator {
  id: number
  complaint_id: number
  indicator_type: string
  value: string
  normalized_value: string
  confidence: number
  extraction_method: string
  is_suspicious: boolean
  context_snippet?: string | null
  is_simulated: boolean
  created_at: string
}

export interface RiskReason {
  rule: string
  points: number
  detail: string
  evidence?: string | null
}

export interface RelatedComplaint {
  complaint_id: number
  case_number: string
  title: string
  risk_level: string
  risk_score: number
  district: string
  shared_indicators: { indicator_type: string; value: string; normalized_value: string }[]
}

export interface Complaint {
  id: number
  case_number: string
  title: string
  description: string
  complainant_name?: string | null
  district: string
  category: string
  source: string
  loss_amount_inr: number
  status: string
  risk_score: number
  risk_level: string
  risk_reasons: RiskReason[]
  confidence: number
  ai_summary?: string | null
  is_simulated: boolean
  reported_at: string
  created_at: string
  updated_at: string
  indicator_count: number
  indicators: Indicator[]
  related_complaints?: RelatedComplaint[]
}

export interface Website {
  id: number
  url: string
  normalized_url: string
  domain: string
  scheme: string
  ip_addresses: string[]
  is_https: boolean
  ssl_valid: boolean
  ssl_issuer?: string | null
  ssl_expires_at?: string | null
  http_status?: number | null
  redirect_chain: { url: string; status: number | string; note?: string }[]
  page_title?: string | null
  suspicious_patterns: string[]
  has_login_form: boolean
  has_payment_form: boolean
  content_flags: string[]
  domain_info: Record<string, any>
  risk_score: number
  risk_level: string
  risk_reasons: RiskReason[]
  analysis_mode: string
  summary?: string | null
  screenshot_path?: string | null
  is_simulated: boolean
  last_checked_at: string
  created_at: string
}

export interface AgentStep {
  step: number
  agent_name: string
  role: string
  status: string
  completed_at: string
  duration_ms: number
  summary: string
  output: Record<string, any>
}

export interface Investigation {
  id: number
  investigation_code: string
  complaint_id: number
  case_number?: string | null
  complaint_title?: string | null
  status: string
  llm_provider: string
  llm_model: string
  progress_percent: number
  agent_steps: AgentStep[]
  findings: Record<string, any>
  executive_summary?: string | null
  activity_logs: { timestamp: string; agent: string; message: string }[]
  risk_score: number
  risk_level: string
  is_simulated: boolean
  started_at: string
  completed_at?: string | null
}

export interface AlertItem {
  id: number
  alert_code: string
  title: string
  message: string
  severity: string
  source_type: string
  reference_id?: string | null
  is_read: boolean
  is_simulated: boolean
  created_at: string
}

export interface EvidenceItem {
  id: number
  evidence_code: string
  title: string
  evidence_type: string
  file_name: string
  mime_type: string
  file_size: number
  sha256_hash: string
  integrity_status: string
  last_verified_at: string
  description?: string | null
  chain_of_custody: { timestamp: string; action: string; actor: string; sha256: string; notes: string }[]
  is_simulated: boolean
  complaint_id?: number | null
  website_id?: number | null
  created_at: string
}

export interface ReportItem {
  id: number
  report_code: string
  title: string
  report_type: 'investigation' | 'legal_notice_draft'
  complaint_id?: number | null
  investigation_id?: number | null
  risk_level: string
  risk_score: number
  analyst_observations?: string | null
  has_pdf: boolean
  has_csv: boolean
  has_xlsx: boolean
  payload_snapshot: Record<string, any>
  is_simulated: boolean
  created_at: string
}

export interface PatrolSource {
  id: number
  name: string
  source_type: string
  source_url?: string | null
  description?: string | null
  schedule_interval_minutes: number
  is_active: boolean
  last_run_at?: string | null
  items_checked: number
  alerts_generated: number
  is_simulated: boolean
}

export interface PatrolRun {
  id: number
  run_code: string
  source_id?: number | null
  source_name: string
  status: string
  urls_analyzed: number
  duplicates_detected: number
  alerts_created: number
  findings: { url: string; domain: string; risk_score: number; risk_level: string; analysis_mode: string; is_simulated: boolean }[]
  is_simulated: boolean
  started_at: string
  completed_at: string
}

export interface DuplicateIndicator {
  indicator_type: string
  value: string
  normalized_value: string
  occurrence_count: number
  complaint_ids: number[]
  is_suspicious: boolean
  note: string
}
