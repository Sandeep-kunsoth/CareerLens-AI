export interface SkillProgress {
  skill_name: string;
  status: 'planned' | 'learning' | 'completed';
  milestone_completed: boolean;
  completion_source: 'self_reported' | null;
  milestone_completion_source: 'self_reported' | null;
  proficiency_verified: false;
  updated_at: string;
}

export interface ProgressResponse {
  roadmap_id: string;
  skills: SkillProgress[];
  updated_at: string;
}

export interface ProgressUpdateRequest {
  skill_name: string;
  status: SkillProgress['status'];
  milestone_completed: boolean;
}

export interface RoadmapStatus {
  roadmap_id: string;
  total_skills: number;
  planned_skills: number;
  learning_skills: number;
  completed_skills: number;
  completed_milestones: number;
  total_milestones: number;
  completion_percentage: number;
  completion_is_self_reported: boolean;
  proficiency_verified: false;
  updated_at: string;
}
