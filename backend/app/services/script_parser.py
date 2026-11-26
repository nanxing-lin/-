from __future__ import annotations

import io
import re
from pathlib import Path

import docx
from pypdf import PdfReader

from app.models.schemas import (
    AnalysisBundle,
    BudgetEstimate,
    CharacterProfile,
    ContinuityIssue,
    Project,
    Scene,
    ScheduleItem,
    Shot,
)


HEADING_RE = re.compile(
    r"^\s*(?:第\s*)?(\d+)\s*(?:场|幕)?\s*[.、:：\-]?\s*"
    r"(内景|外景|INT\.?|EXT\.?)?\s*(.*?)\s*$",
    re.IGNORECASE,
)
DIALOGUE_RE = re.compile(r"^\s*([\u4e00-\u9fffA-Za-z][\u4e00-\u9fffA-Za-z0-9·]{0,11})\s*[：:]")
DAY_NIGHT_TOKENS = ("清晨", "凌晨", "黄昏", "傍晚", "白天", "晚上", "夜", "日")
PROP_KEYWORDS = ("花", "背包", "木架", "道具", "手机", "信", "刀", "血", "伞", "照片", "钥匙")
INJURY_KEYWORDS = ("受伤", "划伤", "流血", "血迹", "血")
INJURY_CONTINUITY_KEYWORDS = ("伤", "血", "绷带", "包扎", "扶着", "疼")


def extract_text(filename: str, content: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".txt":
        for encoding in ("utf-8-sig", "utf-8", "gb18030"):
            try:
                return content.decode(encoding)
            except UnicodeDecodeError:
                continue
        raise ValueError("无法识别文本编码")

    if suffix == ".docx":
        document = docx.Document(io.BytesIO(content))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)

    if suffix == ".pdf":
        reader = PdfReader(io.BytesIO(content))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages)

    raise ValueError("仅支持 .txt、.docx、.pdf 文件")


def _normalise_scene_marker(marker: str | None) -> str:
    if not marker:
        return "未标注"
    upper = marker.upper()
    if upper.startswith("INT"):
        return "内景"
    if upper.startswith("EXT"):
        return "外景"
    return marker


def _parse_heading(project_id: str, line: str, body_lines: list[str], start: int, end: int) -> Scene:
    match = HEADING_RE.match(line)
    if not match:
        raise ValueError("场次标题格式不正确")

    scene_no = int(match.group(1))
    marker = match.group(2)
    rest = (match.group(3) or "").strip()
    tokens = [token for token in re.split(r"\s+", rest) if token]
    day_night = next((token for token in tokens if token in DAY_NIGHT_TOKENS), "未标注")
    location_tokens = [
        token
        for token in tokens
        if token not in DAY_NIGHT_TOKENS
        and token not in ("内景", "外景", "INT", "EXT", "INT.", "EXT.")
    ]
    location = " ".join(location_tokens) or "未标注场景"

    body = "\n".join(body_lines).strip()
    characters: list[str] = []
    for body_line in body_lines:
        dialogue_match = DIALOGUE_RE.match(body_line)
        if dialogue_match:
            name = dialogue_match.group(1).strip()
            if name not in characters:
                characters.append(name)

    props = [keyword for keyword in PROP_KEYWORDS if keyword in body]
    summary = re.sub(r"\s+", " ", body).strip()[:120] or "待补充场景摘要"
    confidence = 0.92 if marker and location != "未标注场景" and day_night != "未标注" else 0.72

    return Scene(
        id=f"scene_{project_id}_{scene_no}",
        project_id=project_id,
        scene_no=scene_no,
        heading=line.strip(),
        location=location,
        interior_exterior=_normalise_scene_marker(marker),
        day_night=day_night,
        characters=characters,
        props=props,
        summary=summary,
        source_start=start,
        source_end=end,
        confidence=confidence,
    )


def parse_scenes(project_id: str, text: str) -> list[Scene]:
    lines = text.splitlines(keepends=True)
    scenes: list[Scene] = []
    current_heading: str | None = None
    current_body: list[str] = []
    current_start = 0
    offset = 0

    def flush(end: int) -> None:
        if current_heading is not None:
            scenes.append(_parse_heading(project_id, current_heading, current_body, current_start, end))

    for raw_line in lines:
        line = raw_line.rstrip("\r\n")
        stripped = line.strip()
        match = HEADING_RE.match(line)
        is_heading = False
        if match and stripped:
            marker = match.group(2)
            rest = (match.group(3) or "").strip()
            is_heading = bool(
                marker
                or "场" in stripped[:16]
                or (len(rest) < 60 and any(token in rest for token in DAY_NIGHT_TOKENS))
            )

        if is_heading:
            flush(offset)
            current_heading = line
            current_body = []
            current_start = offset
        elif current_heading is not None and stripped:
            current_body.append(stripped)

        offset += len(raw_line)

    flush(len(text))

    if not scenes:
        blocks = [block.strip() for block in re.split(r"\n\s*\n", text) if block.strip()]
        for index, block in enumerate(blocks[:8], start=1):
            summary = re.sub(r"\s+", " ", block)[:120]
            scenes.append(
                Scene(
                    id=f"scene_{project_id}_{index}",
                    project_id=project_id,
                    scene_no=index,
                    heading=f"场景 {index}",
                    location="未标注场景",
                    interior_exterior="未标注",
                    day_night="未标注",
                    characters=[],
                    props=[keyword for keyword in PROP_KEYWORDS if keyword in block],
                    summary=summary,
                    confidence=0.55,
                )
            )

    return scenes


def build_characters(project_id: str, scenes: list[Scene]) -> list[CharacterProfile]:
    scene_map: dict[str, list[int]] = {}
    for scene in scenes:
        for name in scene.characters:
            scene_map.setdefault(name, []).append(scene.scene_no)

    return [
        CharacterProfile(
            id=f"char_{project_id}_{index}",
            project_id=project_id,
            name=name,
            aliases=[],
            description=f"出场 {len(scene_nos)} 场",
            scene_nos=scene_nos,
        )
        for index, (name, scene_nos) in enumerate(scene_map.items(), start=1)
    ]


def check_continuity(project_id: str, scenes: list[Scene]) -> list[ContinuityIssue]:
    issues: list[ContinuityIssue] = []
    issue_no = 1

    for scene in scenes:
        if not scene.characters:
            issues.append(
                ContinuityIssue(
                    id=f"issue_{project_id}_{issue_no}",
                    project_id=project_id,
                    severity="low",
                    category="角色",
                    scene_nos=[scene.scene_no],
                    description=f"第 {scene.scene_no} 场未识别到明确出场角色。",
                    suggestion="确认该场是否为空镜，或在正文中补充角色名。",
                )
            )
            issue_no += 1

    injured_scene = next(
        (
            scene
            for scene in scenes
            if any(keyword in scene.summary for keyword in INJURY_KEYWORDS)
        ),
        None,
    )
    if injured_scene:
        later_scenes = [scene for scene in scenes if scene.scene_no > injured_scene.scene_no]
        for scene in later_scenes:
            if not any(keyword in scene.summary for keyword in INJURY_CONTINUITY_KEYWORDS):
                issues.append(
                    ContinuityIssue(
                        id=f"issue_{project_id}_{issue_no}",
                        project_id=project_id,
                        severity="high",
                        category="连续性",
                        scene_nos=[injured_scene.scene_no, scene.scene_no],
                        description=(
                            f"第 {injured_scene.scene_no} 场出现受伤/出血信息，"
                            f"第 {scene.scene_no} 场没有承接伤情或外观变化。"
                        ),
                        suggestion="补充伤情、服装、行动限制或时间跨度的连续性说明。",
                    )
                )
                issue_no += 1
                break

    for scene in scenes:
        if scene.day_night == "未标注":
            issues.append(
                ContinuityIssue(
                    id=f"issue_{project_id}_{issue_no}",
                    project_id=project_id,
                    severity="medium",
                    category="时间",
                    scene_nos=[scene.scene_no],
                    description=f"第 {scene.scene_no} 场未识别到日/夜信息。",
                    suggestion="补充日/夜、清晨、黄昏等时间标记，便于排期。",
                )
            )
            issue_no += 1

    return issues


def generate_shots(project_id: str, scenes: list[Scene]) -> list[Shot]:
    shots: list[Shot] = []
    for scene in scenes:
        character_text = "、".join(scene.characters) if scene.characters else "环境与空镜"
        prop_text = "、".join(scene.props) if scene.props else "主要环境元素"
        shots.extend(
            [
                Shot(
                    id=f"shot_{project_id}_{scene.scene_no}_1",
                    project_id=project_id,
                    scene_id=scene.id,
                    scene_no=scene.scene_no,
                    shot_no=1,
                    shot_size="远景",
                    camera_angle="平视/建立镜头",
                    description=f"{scene.interior_exterior} · {scene.location} · {scene.day_night}。先交代空间与人物关系。",
                    sound="环境底噪",
                    estimated_duration_sec=5,
                ),
                Shot(
                    id=f"shot_{project_id}_{scene.scene_no}_2",
                    project_id=project_id,
                    scene_id=scene.id,
                    scene_no=scene.scene_no,
                    shot_no=2,
                    shot_size="中景",
                    camera_angle="过肩/关系镜头",
                    description=f"聚焦 {character_text} 的动作与对话，保留前景遮挡。",
                    dialogue=scene.summary[:60],
                    estimated_duration_sec=6,
                ),
                Shot(
                    id=f"shot_{project_id}_{scene.scene_no}_3",
                    project_id=project_id,
                    scene_id=scene.id,
                    scene_no=scene.scene_no,
                    shot_no=3,
                    shot_size="特写",
                    camera_angle="细节/情绪镜头",
                    description=f"落到 {prop_text} 或人物表情，承接本场情绪转折。",
                    sound="近景环境声",
                    estimated_duration_sec=4,
                ),
            ]
        )
    return shots


def build_schedule(project_id: str, scenes: list[Scene]) -> list[ScheduleItem]:
    del project_id
    schedule: list[ScheduleItem] = []
    current_day = 0
    current_location: str | None = None
    current_scene_nos: list[int] = []

    for scene in sorted(scenes, key=lambda item: (item.location, item.scene_no)):
        if current_location != scene.location or len(current_scene_nos) >= 2:
            if current_scene_nos:
                schedule.append(
                    ScheduleItem(
                        day=current_day,
                        scene_nos=current_scene_nos,
                        location=current_location or "未标注场景",
                        estimated_hours=len(current_scene_nos) * 1.5,
                    )
                )
            current_day += 1
            current_location = scene.location
            current_scene_nos = [scene.scene_no]
        else:
            current_scene_nos.append(scene.scene_no)

    if current_scene_nos:
        schedule.append(
            ScheduleItem(
                day=current_day,
                scene_nos=current_scene_nos,
                location=current_location or "未标注场景",
                estimated_hours=len(current_scene_nos) * 1.5,
            )
        )

    return schedule


def estimate_budget(project: Project, schedule: list[ScheduleItem]) -> BudgetEstimate:
    day_rates = {"low": 6500, "medium": 15000, "high": 32000}
    day_rate = day_rates.get(project.budget_level, day_rates["low"])
    days = max(len(schedule), 1)
    min_amount = int(days * day_rate * 0.8 // 1000 * 1000)
    max_amount = int(days * day_rate * 1.25 // 1000 * 1000)
    return BudgetEstimate(
        min_amount=min_amount,
        max_amount=max_amount,
        assumptions=[
            f"按 {days} 个拍摄日估算",
            f"预算档位：{project.budget_level}",
            "仅用于前期开发讨论，不构成正式报价",
        ],
        exclusions=["演员片酬", "版权与音乐授权", "发行与宣发", "税费与不可预见费"],
        confidence="low",
    )


def run_mock_workflow(project: Project, text: str) -> AnalysisBundle:
    scenes = parse_scenes(project.id, text)
    characters = build_characters(project.id, scenes)
    continuity_issues = check_continuity(project.id, scenes)
    shots = generate_shots(project.id, scenes)
    schedule = build_schedule(project.id, scenes)
    budget = estimate_budget(project, schedule)
    return AnalysisBundle(
        scenes=scenes,
        characters=characters,
        continuity_issues=continuity_issues,
        shots=shots,
        schedule=schedule,
        budget=budget,
    )
