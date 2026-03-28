const API_BASE = "/api/v1";

export interface SkillSummary {
  id: string;
  name: string;
  description: string | null;
  health_score: number;
  report_count: number;
  top_issue: string | null;
  trend: "improving" | "stable" | "declining";
  recent_activity: number[];
  created_at: string;
}

export interface SkillDetail extends SkillSummary {
  source_url: string | null;
  version: string | null;
  updated_at: string;
}

export interface GraphNode {
  id: string;
  type: string;
  label: string;
  data: Record<string, unknown>;
}

export interface GraphEdge {
  source: string;
  target: string;
  type: string;
}

export interface KnowledgeGraph {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface ThemeResponse {
  id: string;
  label: string;
  summary: string | null;
  report_count: number;
  sentiment: number;
}

export interface AgentReport {
  id: string;
  run_id: string;
  skill_name: string;
  skill_version: string | null;
  task_attempted: string;
  success: boolean;
  confidence: number;
  what_was_useful: string | null;
  what_was_confusing: string | null;
  what_was_missing: string | null;
  suggested_improvement: string | null;
  framework: string | null;
  language: string | null;
  repo_context: string | null;
  agent_id: string | null;
  created_at: string;
}

export interface ChatResponse {
  answer: string;
  sources: Record<string, unknown>[];
}

async function fetchJSON<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export const api = {
  listSkills: () => fetchJSON<SkillSummary[]>("/skills"),
  getSkill: (id: string) => fetchJSON<SkillDetail>(`/skills/${id}`),
  getSkillGraph: (id: string) => fetchJSON<KnowledgeGraph>(`/skills/${id}/graph`),
  getSkillThemes: (id: string) => fetchJSON<ThemeResponse[]>(`/skills/${id}/themes`),
  getSkillReports: (id: string) => fetchJSON<AgentReport[]>(`/skills/${id}/reports`),
  chatAboutSkill: (id: string, message: string) =>
    fetchJSON<ChatResponse>(`/skills/${id}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    }),
  seed: () => fetchJSON<{ status: string; seeded: Record<string, number> }>("/seed", { method: "POST" }),
  runDemo: () => fetchJSON<DemoResult>("/demo", { method: "POST" }),
};

export interface DemoResult {
  status: string;
  message: string;
  report: {
    id: string;
    run_id: string;
    skill_name: string;
    task_attempted: string;
    success: boolean;
    confidence: number;
    framework: string;
  };
  feedback: {
    id: string;
    was_helpful: string;
  };
  skill: {
    id: string;
    health_score: number;
    report_count: number;
    trend: string;
  };
}
