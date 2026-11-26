from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.services.script_parser import parse_scenes


client = TestClient(app)
SAMPLE_PATH = Path(__file__).resolve().parents[2] / "samples" / "sample_script.txt"


def create_project() -> str:
    response = client.post(
        "/api/v1/projects",
        json={
            "title": "逆光练习",
            "genre": "剧情",
            "format": "短片",
            "target_duration_min": 12,
            "budget_level": "low",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_health() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["mode"] == "mock"


def test_parser_extracts_sample_scenes() -> None:
    text = SAMPLE_PATH.read_text(encoding="utf-8")
    scenes = parse_scenes("prj_parser", text)
    assert len(scenes) == 4
    assert scenes[0].scene_no == 1
    assert scenes[0].location == "排练厅"
    assert scenes[0].day_night == "夜"
    assert "林夏" in scenes[0].characters


def test_full_upload_analyze_and_export_flow() -> None:
    project_id = create_project()
    text = SAMPLE_PATH.read_text(encoding="utf-8")

    upload = client.post(
        f"/api/v1/projects/{project_id}/script",
        files={"file": ("sample_script.txt", text.encode("utf-8"), "text/plain")},
    )
    assert upload.status_code == 200
    assert upload.json()["status"] == "uploaded"
    assert upload.json()["char_count"] > 0

    analyze = client.post(f"/api/v1/projects/{project_id}/analyze")
    assert analyze.status_code == 202
    job_id = analyze.json()["id"]

    job = client.get(f"/api/v1/jobs/{job_id}")
    assert job.status_code == 200
    assert job.json()["status"] == "completed"

    detail = client.get(f"/api/v1/projects/{project_id}")
    assert detail.status_code == 200
    payload = detail.json()
    assert payload["project"]["status"] == "completed"
    assert len(payload["scenes"]) == 4
    assert len(payload["shots"]) == 12
    assert payload["budget"]["min_amount"] > 0

    scene_id = payload["scenes"][0]["id"]
    updated = client.patch(
        f"/api/v1/scenes/{scene_id}",
        json={"summary": "人工修正后的场景摘要"},
    )
    assert updated.status_code == 200
    assert updated.json()["summary"] == "人工修正后的场景摘要"

    regenerated = client.post(f"/api/v1/scenes/{scene_id}/regenerate-shots")
    assert regenerated.status_code == 200
    assert len(regenerated.json()) == 3

    markdown = client.get(f"/api/v1/projects/{project_id}/export?format=md")
    assert markdown.status_code == 200
    assert "逆光练习" in markdown.text
    assert "场景表" in markdown.text

    csv_response = client.get(f"/api/v1/projects/{project_id}/export?format=csv")
    assert csv_response.status_code == 200
    assert "场次" in csv_response.text


def test_rejects_unsupported_file_type() -> None:
    project_id = create_project()
    response = client.post(
        f"/api/v1/projects/{project_id}/script",
        files={"file": ("notes.exe", b"not a script", "application/octet-stream")},
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "FILE_TYPE_NOT_ALLOWED"
