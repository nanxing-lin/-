from __future__ import annotations

import time
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, Query, UploadFile
from fastapi.responses import Response

from app.config import settings
from app.graph.workflow import execute_mock_workflow
from app.models.schemas import (
    Job,
    Project,
    ProjectCreate,
    ProjectDetail,
    Scene,
    SceneUpdate,
    Shot,
)
from app.services.script_parser import extract_text, generate_shots
from app.services.store import store, trace_store
from app.tools.exporter import to_csv, to_markdown


router = APIRouter()
ALLOWED_EXTENSIONS = {".txt", ".docx", ".pdf"}


def api_error(status_code: int, code: str, message: str) -> None:
    raise HTTPException(status_code=status_code, detail={"code": code, "message": message})


def require_project(project_id: str) -> Project:
    project = store.get_project(project_id)
    if project is None:
        api_error(404, "PROJECT_NOT_FOUND", "项目不存在。")
    return project


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "mode": settings.app_mode, "version": "0.1.0"}


@router.post("/projects", response_model=Project, status_code=201)
def create_project(payload: ProjectCreate) -> Project:
    return store.create_project(payload)


@router.post("/projects/{project_id}/script", response_model=Project)
async def upload_script(
    project_id: str,
    file: Annotated[UploadFile, File(...)],
) -> Project:
    require_project(project_id)
    filename = Path(file.filename or "").name
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        api_error(400, "FILE_TYPE_NOT_ALLOWED", "仅支持 .txt、.docx、.pdf 文件。")

    content = await file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        api_error(413, "FILE_TOO_LARGE", "文件不能超过 10MB。")

    try:
        text = extract_text(filename, content)
    except Exception as exc:
        api_error(400, "PARSE_FAILED", f"文档解析失败：{exc}")

    if not text.strip():
        api_error(400, "SCRIPT_EMPTY", "未从文件中提取到有效剧本内容。")

    upload_dir = settings.data_dir / "uploads" / project_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    (upload_dir / filename).write_bytes(content)
    return store.set_script(project_id, filename, text)


@router.post("/projects/{project_id}/analyze", response_model=Job, status_code=202)
def analyze_project(project_id: str, background_tasks: BackgroundTasks) -> Job:
    require_project(project_id)
    if store.get_script(project_id) is None:
        api_error(400, "SCRIPT_NOT_UPLOADED", "请先上传剧本。")

    store.set_project_status(project_id, "analyzing")
    job = store.create_job(project_id)
    background_tasks.add_task(run_analysis, project_id, job.id)
    return job


def run_analysis(project_id: str, job_id: str) -> None:
    project = store.get_project(project_id)
    script_data = store.get_script(project_id)
    if project is None or script_data is None:
        store.update_job(
            job_id,
            status="failed",
            error_code="PROJECT_NOT_READY",
            error_message="项目或剧本不存在。",
        )
        return

    script_text, _ = script_data
    started = time.perf_counter()
    store.update_job(job_id, status="running", current_node="parse_script", progress=0.08)
    trace_store.write(
        {
            "run_id": job_id,
            "project_id": project_id,
            "node": "parse_script",
            "status": "started",
            "summary": "Mock workflow started",
        }
    )

    def on_node(node: str, progress: float) -> None:
        store.update_job(job_id, current_node=node, progress=progress)
        trace_store.write(
            {
                "run_id": job_id,
                "project_id": project_id,
                "node": node,
                "status": "success",
                "summary": f"completed {node}",
            }
        )
        time.sleep(0.08)

    try:
        bundle = execute_mock_workflow(project, script_text, on_node)
        store.save_analysis(project_id, bundle)
        store.update_job(
            job_id,
            status="completed",
            current_node="save_result",
            progress=1,
        )
        trace_store.write(
            {
                "run_id": job_id,
                "project_id": project_id,
                "node": "save_result",
                "status": "success",
                "summary": "analysis persisted",
                "duration_ms": round((time.perf_counter() - started) * 1000),
            }
        )
    except Exception as exc:
        store.set_project_status(project_id, "failed")
        store.update_job(
            job_id,
            status="failed",
            error_code="ANALYSIS_FAILED",
            error_message=str(exc),
        )
        trace_store.write(
            {
                "run_id": job_id,
                "project_id": project_id,
                "node": "save_result",
                "status": "failed",
                "error_code": "ANALYSIS_FAILED",
                "summary": str(exc),
            }
        )


@router.get("/jobs/{job_id}", response_model=Job)
def get_job(job_id: str) -> Job:
    job = store.get_job(job_id)
    if job is None:
        api_error(404, "JOB_NOT_FOUND", "分析任务不存在。")
    return job


@router.get("/projects/{project_id}", response_model=ProjectDetail)
def get_project(project_id: str) -> ProjectDetail:
    detail = store.get_project_detail(project_id)
    if detail is None:
        api_error(404, "PROJECT_NOT_FOUND", "项目不存在。")
    return detail


@router.patch("/scenes/{scene_id}", response_model=Scene)
def update_scene(scene_id: str, payload: SceneUpdate) -> Scene:
    scene = store.update_scene(scene_id, payload)
    if scene is None:
        api_error(404, "SCENE_NOT_FOUND", "场景不存在。")
    return scene


@router.post("/scenes/{scene_id}/regenerate-shots", response_model=list[Shot])
def regenerate_scene_shots(scene_id: str) -> list[Shot]:
    scene = store.get_scene(scene_id)
    if scene is None:
        api_error(404, "SCENE_NOT_FOUND", "场景不存在。")
    shots = generate_shots(scene.project_id, [scene])
    replaced = store.replace_scene_shots(scene_id, shots)
    return replaced or []


@router.get("/projects/{project_id}/export")
def export_project(
    project_id: str,
    format: Annotated[str, Query(pattern="^(md|csv)$")] = "md",
) -> Response:
    detail = store.get_project_detail(project_id)
    if detail is None:
        api_error(404, "PROJECT_NOT_FOUND", "项目不存在。")

    if format == "csv":
        content = "\ufeff" + to_csv(detail)
        media_type = "text/csv; charset=utf-8"
    else:
        content = to_markdown(detail)
        media_type = "text/markdown; charset=utf-8"

    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="script-to-shoot-{project_id}.{format}"'
        },
    )
