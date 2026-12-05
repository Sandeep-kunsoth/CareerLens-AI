export interface SimulationRequest {
  job_id: string;
  current_resume_skills: string[];
  proposed_additional_skills: string[];
}

export interface SimulationResponse {
  job_id: string;
  job_title: string;
  proposed_additional_skills: string[];
  current_score: number;
  simulated_score: number;
  score_difference: number;
  current_matched_skills: string[];
  newly_matched_skills: string[];
  remaining_missing_skills: string[];
  required_skill_coverage_before: number;
  required_skill_coverage_after: number;
  preferred_skill_coverage_before: number | null;
  preferred_skill_coverage_after: number | null;
  score_basis: 'skill_coverage_only';
  explanation: string;
}
