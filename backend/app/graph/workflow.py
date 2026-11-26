from __future__ import annotations

from collections.abc import Callable

from app.models.schemas import AnalysisBundle, Project
from app.services.script_parser import (
    build_characters,
    build_schedule,
    check_continuity,
    estimate_budget,
    generate_shots,
    parse_scenes,
)


NodeCallback = Callable[[str, float], None]


def execute_mock_workflow(project: Project, text: str, on_node: NodeCallback) -> AnalysisBundle:
    """A deterministic stand-in for the LangGraph workflow.

    Each stage has the same boundary the future LangGraph nodes will have, so
    swapping this function for a graph does not change the API contract.
    """
    on_node("extract_scenes", 0.2)
    scenes = parse_scenes(project.id, text)

    on_node("extract_characters", 0.38)
    characters = build_characters(project.id, scenes)

    on_node("continuity_check", 0.52)
    continuity_issues = check_continuity(project.id, scenes)

    on_node("generate_shots", 0.7)
    shots = generate_shots(project.id, scenes)

    on_node("estimate_schedule", 0.84)
    schedule = build_schedule(project.id, scenes)

    on_node("estimate_budget", 0.94)
    budget = estimate_budget(project, schedule)

    return AnalysisBundle(
        scenes=scenes,
        characters=characters,
        continuity_issues=continuity_issues,
        shots=shots,
        schedule=schedule,
        budget=budget,
    )
