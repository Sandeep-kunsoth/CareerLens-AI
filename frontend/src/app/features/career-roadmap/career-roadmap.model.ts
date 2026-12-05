export interface RoadmapGenerationRequest {
  target_job_id: string;
  current_resume_skills: string[];
}

export interface RoadmapSkillRecommendation {
  skill_name: string;
  reason: string;
  requirement_type: 'required' | 'preferred';
  priority: 'high' | 'medium';
  priority_order: number;
  learning_activities: string[];
  prerequisite_skills: string[];
  suggested_milestone: string;
  estimated_learning_duration: string | null;
}

export interface CareerRoadmap {
  roadmap_id: string;
  target_job_id: string;
  target_job_title: string;
  current_resume_skills: string[];
  current_match_score: number;
  required_skill_coverage: number;
  preferred_skill_coverage: number | null;
  skills: RoadmapSkillRecommendation[];
  created_at: string;
}
