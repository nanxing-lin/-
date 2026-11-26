from __future__ import annotations

import csv
import io

from app.models.schemas import ProjectDetail


def to_markdown(detail: ProjectDetail) -> str:
    project = detail.project
    lines = [
        f"# {project.title}",
        "",
        f"- 类型：{project.genre}",
        f"- 形式：{project.format}",
        f"- 预计时长：{project.target_duration_min} 分钟",
        f"- 预算档位：{project.budget_level}",
        f"- 剧本文件：{project.script_filename or '未上传'}",
        "",
        "## 场景表",
        "",
        "| 场次 | 场景 | 日夜 | 角色 | 摘要 |",
        "|---:|---|---|---|---|",
    ]
    for scene in detail.scenes:
        lines.append(
            f"| {scene.scene_no} | {scene.location} | {scene.day_night} | "
            f"{'、'.join(scene.characters) or '—'} | {scene.summary} |"
        )

    lines.extend(["", "## 分镜卡片", ""])
    for shot in detail.shots:
        lines.append(
            f"### 第 {shot.scene_no} 场 · 镜 {shot.shot_no}\n\n"
            f"- 景别：{shot.shot_size}\n"
            f"- 机位：{shot.camera_angle}\n"
            f"- 画面：{shot.description}\n"
            f"- 对白：{shot.dialogue or '—'}\n"
            f"- 音效：{shot.sound or '—'}\n"
            f"- 预计时长：{shot.estimated_duration_sec} 秒\n"
        )

    lines.extend(["## 连续性问题", ""])
    if detail.continuity_issues:
        for issue in detail.continuity_issues:
            lines.append(
                f"- [{issue.severity}] 第 {'、'.join(map(str, issue.scene_nos))} 场："
                f"{issue.description} 建议：{issue.suggestion}"
            )
    else:
        lines.append("- 未发现基础连续性问题。")

    lines.extend(["", "## 拍摄排期", ""])
    for item in detail.schedule:
        lines.append(
            f"- Day {item.day}：{item.location}，场次 "
            f"{'、'.join(map(str, item.scene_nos))}，预计 {item.estimated_hours:g} 小时"
        )

    lines.extend(["", "## 预算区间", ""])
    if detail.budget:
        lines.append(
            f"- 预算区间：{detail.budget.min_amount:,} - {detail.budget.max_amount:,} "
            f"{detail.budget.currency}"
        )
        lines.append("- 假设：" + "；".join(detail.budget.assumptions))
        lines.append("- 不含：" + "；".join(detail.budget.exclusions))
    else:
        lines.append("- 尚未生成预算。")

    lines.extend(["", "---", "由 ScriptToShoot Mock 工作流生成，仅用于前期开发讨论。"])
    return "\n".join(lines)


def to_csv(detail: ProjectDetail) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["场次", "内景/外景", "地点", "日夜", "角色", "道具", "摘要", "置信度"])
    for scene in detail.scenes:
        writer.writerow(
            [
                scene.scene_no,
                scene.interior_exterior,
                scene.location,
                scene.day_night,
                "、".join(scene.characters),
                "、".join(scene.props),
                scene.summary,
                scene.confidence,
            ]
        )
    return buffer.getvalue()
