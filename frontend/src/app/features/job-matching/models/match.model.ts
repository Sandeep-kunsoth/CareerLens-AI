export interface JobPosting {
  job_id: string;
  title: string;
  company: string;
  job_description: string;
  required_skills: string[];
  preferred_skills: string[];
  experience_level: 'internship' | 'entry_level' | 'junior' | 'mid' | 'senior';
  location: string;
  employment_type: 'full_time' | 'part_time' | 'contract' | 'internship';
  is_synthetic: boolean;
}

export interface JobMatchRequest {
  resume_id: string;
  top_k?: number;
}

export interface JobMatchResult {
  job: JobPosting;
  overall_match_score: number;
  required_skill_coverage: number;
  preferred_skill_coverage: number | null;
  semantic_similarity_score: number | null;
  matched_skills: string[];
  missing_skills: string[];
  matched_required_skills: string[];
  missing_required_skills: string[];
  matched_preferred_skills: string[];
  missing_preferred_skills: string[];
  explanation: string;
  suggested_skills_to_learn: string[];
}

export interface JobMatchResponse {
  matches: JobMatchResult[];
  warnings: string[];
  semantic_model: string;
  semantic_status: 'not_requested' | 'unavailable' | 'available';
  scoring_formula: string;
}

export interface SavedJobMatch extends JobMatchResponse {
  id: string;
  resume_id: string;
  created_at: string;
}
