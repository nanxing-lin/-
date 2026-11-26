from __future__ import annotations

import uuid
from threading import RLock

from app.services.trace_store import TraceStore

from app.models.schemas import (
    AnalysisBundle,
    Job,
    Project,
    ProjectCreate,
    ProjectDetail,
    Scene,
    SceneUpdate,
    utc_now,
)


class InMemoryStore:
    """Single-process store for the first runnable slice.

    The interface is deliberately small so it can be replaced by SQLite
    repositories without changing API route behavior.
    """

    def __init__(self) -> None:
        self._lock = RLock()
        self._projects: dict[str, Project] = {}
        self._scripts: dict[str, str] = {}
        self._scenes: dict[str, list[Scene]] = {}
        self._characters: dict[str, list] = {}
        self._issues: dict[str, list] = {}
        self._shots: dict[str, list] = {}
        self._schedule: dict[str, list] = {}
        self._budgets: dict[str, object] = {}
        self._jobs: dict[str, Job] = {}

    def create_project(self, payload: ProjectCreate) -> Project:
        with self._lock:
            project = Project(
                **payload.model_dump(),
                id=f"prj_{uuid.uuid4().hex[:8]}",
            )
            self._projects[project.id] = project
            return project

    def get_project(self, project_id: str) -> Project | None:
        with self._lock:
            return self._projects.get(project_id)

    def get_script(self, project_id: str) -> tuple[str, str] | None:
        with self._lock:
            project = self._projects.get(project_id)
            text = self._scripts.get(project_id)
            if project is None or text is None:
                return None
            return text, project.script_filename or "script.txt"

    def set_script(self, project_id: str, filename: str, text: str) -> Project:
        with self._lock:
            project = self._projects[project_id]
            self._scripts[project_id] = text
            updated = project.model_copy(
                update={
                    "script_filename": filename,
                    "char_count": len(text),
                    "status": "uploaded",
                    "updated_at": utc_now(),
                }
            )
            self._projects[project_id] = updated
            return updated

    def set_project_status(self, project_id: str, status: str) -> Project:
        with self._lock:
            project = self._projects[project_id]
            updated = project.model_copy(update={"status": status, "updated_at": utc_now()})
            self._projects[project_id] = updated
            return updated

    def save_analysis(self, project_id: str, bundle: AnalysisBundle) -> Project:
        with self._lock:
            self._scenes[project_id] = bundle.scenes
            self._characters[project_id] = bundle.characters
            self._issues[project_id] = bundle.continuity_issues
            self._shots[project_id] = bundle.shots
            self._schedule[project_id] = bundle.schedule
            self._budgets[project_id] = bundle.budget
            return self.set_project_status(project_id, "completed")

    def get_project_detail(self, project_id: str) -> ProjectDetail | None:
        with self._lock:
            project = self._projects.get(project_id)
            if project is None:
                return None
            return ProjectDetail(
                project=project,
                scenes=self._scenes.get(project_id, []),
                characters=self._characters.get(project_id, []),
                continuity_issues=self._issues.get(project_id, []),
                shots=self._shots.get(project_id, []),
                schedule=self._schedule.get(project_id, []),
                budget=self._budgets.get(project_id),  # type: ignore[arg-type]
            )

    def update_scene(self, scene_id: str, payload: SceneUpdate) -> Scene | None:
        with self._lock:
            for project_id, scenes in self._scenes.items():
                for index, scene in enumerate(scenes):
                    if scene.id != scene_id:
                        continue
                    updates = payload.model_dump(exclude_none=True)
                    updated = scene.model_copy(update=updates)
                    scenes[index] = updated
                    project = self._projects[project_id]
                    self._projects[project_id] = project.model_copy(update={"updated_at": utc_now()})
                    return updated
            return None

    def get_scene(self, scene_id: str) -> Scene | None:
        with self._lock:
            for scenes in self._scenes.values():
                for scene in scenes:
                    if scene.id == scene_id:
                        return scene
            return None

    def replace_scene_shots(self, scene_id: str, shots: list) -> list | None:
        with self._lock:
            scene = self.get_scene(scene_id)
            if scene is None:
                return None
            project_shots = self._shots.setdefault(scene.project_id, [])
            retained = [shot for shot in project_shots if shot.scene_id != scene_id]
            self._shots[scene.project_id] = retained + shots
            return shots

    def create_job(self, project_id: str) -> Job:
        with self._lock:
            job = Job(
                id=f"job_{uuid.uuid4().hex[:8]}",
                project_id=project_id,
            )
            self._jobs[job.id] = job
            return job

    def get_job(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def update_job(
        self,
        job_id: str,
        *,
        status: str | None = None,
        current_node: str | None = None,
        progress: float | None = None,
        error_code: str | None = None,
        error_message: str | None = None,
    ) -> Job:
        with self._lock:
            job = self._jobs[job_id]
            updates = {
                "updated_at": utc_now(),
            }
            if status is not None:
                updates["status"] = status
            if current_node is not None:
                updates["current_node"] = current_node
            if progress is not None:
                updates["progress"] = progress
            if error_code is not None:
                updates["error_code"] = error_code
            if error_message is not None:
                updates["error_message"] = error_message
            updated = job.model_copy(update=updates)
            self._jobs[job_id] = updated
            return updated


store = InMemoryStore()
trace_store = TraceStore()

