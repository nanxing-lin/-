export type ProjectStatus = "draft" | "uploaded" | "analyzing" | "completed" | "failed";
export type JobStatus = "queued" | "running" | "completed" | "failed";
export type BudgetLevel = "low" | "medium" | "high";

export interface ProjectCreate {
  title: string;
  genre: string;
  format: string;
  target_duration_min: number;
  budget_level: BudgetLevel;
}

export interface Project extends ProjectCreate {
  id: string;
  status: ProjectStatus;
  script_filename: string | null;
  char_count: number;
  created_at: string;
  updated_at: string;
}

export interface Scene {
  id: string;
  project_id: string;
  scene_no: number;
  heading: string;
  location: string;
  interior_exterior: string;
  day_night: string;
  characters: string[];
  props: string[];
  summary: string;
  source_start: number;
  source_end: number;
  confidence: number;
}

export interface SceneUpdate {
  heading?: string;
  location?: string;
  interior_exterior?: string;
  day_night?: string;
  characters?: string[];
  props?: string[];
  summary?: string;
}

export interface CharacterProfile {
  id: string;
  project_id: string;
  name: string;
  aliases: string[];
  description: string;
  scene_nos: number[];
  continuity_notes: string[];
}

export interface ContinuityIssue {
  id: string;
  project_id: string;
  severity: "low" | "medium" | "high";
  category: string;
  scene_nos: number[];
  description: string;
  suggestion: string;
}

export interface Shot {
  id: string;
  project_id: string;
  scene_id: string;
  scene_no: number;
  shot_no: number;
  shot_size: string;
  camera_angle: string;
  description: string;
  dialogue: string;
  sound: string;
  estimated_duration_sec: number;
  status: "draft" | "approved";
}

export interface ScheduleItem {
  day: number;
  scene_nos: number[];
  location: string;
  estimated_hours: number;
  notes: string;
}

export interface BudgetEstimate {
  currency: string;
  min_amount: number;
  max_amount: number;
  assumptions: string[];
  exclusions: string[];
  confidence: string;
}

export interface ProjectDetail {
  project: Project;
  scenes: Scene[];
  characters: CharacterProfile[];
  continuity_issues: ContinuityIssue[];
  shots: Shot[];
  schedule: ScheduleItem[];
  budget: BudgetEstimate | null;
}

export interface Job {
  id: string;
  project_id: string;
  status: JobStatus;
  current_node: string;
  progress: number;
  error_code: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface ApiErrorDetail {
  code: string;
  message: string;
}
