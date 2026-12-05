export interface ATSCategoryScore {
  key: string;
  label: string;
  weight: number;
  available_weight: number;
  points_awarded: number | null;
  status: 'available' | 'partial' | 'unavailable';
  explanation: string;
  evidence: string[];
  missing_evidence: string[];
  deduction_reasons: string[];
  recommendations: string[];
}

export interface ATSIssue {
  id: string;
  title: string;
  severity: 'high' | 'warning' | 'info';
  explanation: string;
  suggestion: string;
  evidence: string[];
}

export interface ATSCheck {
  key: string;
  label: string;
  status: 'available' | 'partial' | 'unavailable';
  value?: string | null;
  explanation: string;
  suggestions: string[];
}

export interface ATSCheckResult {
  overall_score: number | null;
  interpretation: string;
  score_type: 'heuristic_ats_readiness';
  available_weight: number;
  configured_weight: number;
  disclaimer: string;
  category_scores: ATSCategoryScore[];
  issues: ATSIssue[];
  checks: ATSCheck[];
  recommendations: string[];
}
