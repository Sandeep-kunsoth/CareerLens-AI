export interface ResumeSummary {
  id: string;
  original_filename: string | null;
  predicted_job_category: string;
  created_at: string;
}

export interface SkillEvidence {
  text: string;
  start: number;
  end: number;
}

export interface DetectedResumeSkill {
  name: string;
  category: string;
  evidence: SkillEvidence[];
  proficiency_verified: false;
}

export interface ResumeAnalysis {
  original_filename: string | null;
  page_count: number;
  extracted_text_length: number;
  detected_skills: DetectedResumeSkill[];
  normalized_skills: string[];
  skill_categories: Record<string, string[]>;
  predicted_job_category: string;
  model_version: string;
  warnings: string[];
}

export interface SavedResumeAnalysis extends ResumeAnalysis {
  id: string;
  created_at: string;
}
