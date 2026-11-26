import type {
  Job,
  Project,
  ProjectCreate,
  ProjectDetail,
  Scene,
  SceneUpdate,
  Shot,
} from "../types/api";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

export class ApiError extends Error {
  constructor(
    public code: string,
    message: string,
    public status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, init);
  if (!response.ok) {
    let code = "REQUEST_FAILED";
    let message = `请求失败（${response.status}）`;
    try {
      const body = (await response.json()) as { detail?: { code?: string; message?: string } };
      code = body.detail?.code || code;
      message = body.detail?.message || message;
    } catch {
      // Keep the fallback message when the response is not JSON.
    }
    throw new ApiError(code, message, response.status);
  }
  return (await response.json()) as T;
}

export const api = {
  createProject(payload: ProjectCreate): Promise<Project> {
    return request<Project>("/projects", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },

  uploadScript(projectId: string, file: File): Promise<Project> {
    const form = new FormData();
    form.append("file", file);
    return request<Project>(`/projects/${projectId}/script`, {
      method: "POST",
      body: form,
    });
  },

  analyze(projectId: string): Promise<Job> {
    return request<Job>(`/projects/${projectId}/analyze`, { method: "POST" });
  },

  getJob(jobId: string): Promise<Job> {
    return request<Job>(`/jobs/${jobId}`);
  },

  getProject(projectId: string): Promise<ProjectDetail> {
    return request<ProjectDetail>(`/projects/${projectId}`);
  },

  updateScene(sceneId: string, payload: SceneUpdate): Promise<Scene> {
    return request<Scene>(`/scenes/${sceneId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },

  regenerateShots(sceneId: string): Promise<Shot[]> {
    return request<Shot[]>(`/scenes/${sceneId}/regenerate-shots`, { method: "POST" });
  },

  async downloadProject(projectId: string, format: "md" | "csv"): Promise<void> {
    const response = await fetch(`${API_BASE}/projects/${projectId}/export?format=${format}`);
    if (!response.ok) {
      throw new ApiError("EXPORT_FAILED", "导出失败，请检查后端服务。", response.status);
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `script-to-shoot-${projectId}.${format}`;
    anchor.click();
    URL.revokeObjectURL(url);
  },
};
