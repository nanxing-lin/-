import { useMemo, useState } from "react";
import { api } from "./api/client";
import { ContinuityPanel } from "./components/ContinuityPanel";
import { SceneEditor } from "./components/SceneEditor";
import { SceneTable } from "./components/SceneTable";
import { SchedulePanel } from "./components/SchedulePanel";
import { ShotBoard } from "./components/ShotBoard";
import { UploadPanel } from "./components/UploadPanel";
import type { Job, ProjectDetail, SceneUpdate, Shot } from "./types/api";

type Tab = "scenes" | "shots" | "continuity" | "schedule";

const SAMPLE_SCRIPT = `《逆光练习》

1. 内景 排练厅 夜
灯光只亮着一半。林夏站在镜子前，反复练习同一句台词。
林夏：这一次，我不会再等你。
周然从门口走进来，手里拿着一束已经蔫掉的花。
周然：你还是来了。
林夏没有回头，继续看着镜子里的自己。

2. 外景 天台 清晨
天刚亮，风很大。林夏坐在天台边缘，脚边放着一只旧背包。
周然：昨晚的事，我想解释。
林夏：你不用解释。你每次都在解释。
远处传来第一班地铁的声音。

3. 内景 排练厅 夜
林夏在搬道具时被倒下的木架划伤手臂。她咬着牙把木架扶起来。
周然赶到，看到地上的血，愣在门口。
周然：你受伤了。
林夏：别过来。

4. 外景 街道 夜
雨开始下。林夏独自走在街上，手里攥着那束蔫掉的花。
她停在一家关门的剧场门口，抬头看着熄灭的招牌。
林夏：原来落幕以后，才是最难演的部分。`;

const NODE_LABELS: Record<string, string> = {
  parse_script: "读取剧本",
  extract_scenes: "拆解场次",
  extract_characters: "识别角色",
  continuity_check: "检查连续性",
  generate_shots: "生成分镜",
  estimate_schedule: "计算排期",
  estimate_budget: "估算预算",
  save_result: "保存结果",
};

const STATUS_LABELS: Record<string, string> = {
  draft: "草稿",
  uploaded: "已上传",
  analyzing: "分析中",
  completed: "已完成",
  failed: "失败",
};

function sleep(ms: number) {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : "发生未知错误，请重试。";
}

export default function App() {
  const [detail, setDetail] = useState<ProjectDetail | null>(null);
  const [job, setJob] = useState<Job | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<Tab>("scenes");
  const [selectedSceneId, setSelectedSceneId] = useState<string | null>(null);
  const [exporting, setExporting] = useState<"md" | "csv" | null>(null);

  const selectedScene = useMemo(
    () => detail?.scenes.find((scene) => scene.id === selectedSceneId) ?? detail?.scenes[0] ?? null,
    [detail, selectedSceneId],
  );

  async function waitForJob(jobId: string) {
    for (let attempt = 0; attempt < 60; attempt += 1) {
      const current = await api.getJob(jobId);
      setJob(current);
      if (current.status === "completed") return current;
      if (current.status === "failed") {
        throw new Error(current.error_message || "分析失败，请查看后端日志。");
      }
      await sleep(300);
    }
    throw new Error("分析超时，请稍后重试。");
  }

  async function startAnalysis(file: File) {
    if (!/\.(txt|docx|pdf)$/i.test(file.name)) {
      setError("仅支持 .txt、.docx、.pdf 文件。");
      return;
    }

    setBusy(true);
    setError(null);
    setDetail(null);
    setJob(null);
    setActiveTab("scenes");
    setSelectedSceneId(null);

    try {
      const project = await api.createProject({
        title: file.name.replace(/\.[^.]+$/, "") || "未命名短片",
        genre: "剧情",
        format: "短片",
        target_duration_min: 12,
        budget_level: "low",
      });
      await api.uploadScript(project.id, file);
      const queued = await api.analyze(project.id);
      setJob(queued);
      await waitForJob(queued.id);
      const result = await api.getProject(project.id);
      setDetail(result);
      setSelectedSceneId(result.scenes[0]?.id ?? null);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setBusy(false);
    }
  }

  async function handleSample() {
    await startAnalysis(new File([SAMPLE_SCRIPT], "逆光练习.txt", { type: "text/plain" }));
  }

  async function handleSaveScene(sceneId: string, payload: SceneUpdate) {
    setBusy(true);
    setError(null);
    try {
      const updated = await api.updateScene(sceneId, payload);
      setDetail((current) =>
        current
          ? {
              ...current,
              scenes: current.scenes.map((scene) => (scene.id === updated.id ? updated : scene)),
            }
          : current,
      );
    } catch (caught) {
      setError(errorMessage(caught));
      throw caught;
    } finally {
      setBusy(false);
    }
  }

  async function handleRegenerateShots(sceneId: string): Promise<Shot[]> {
    setBusy(true);
    setError(null);
    try {
      const shots = await api.regenerateShots(sceneId);
      if (detail) {
        const refreshed = await api.getProject(detail.project.id);
        setDetail(refreshed);
      }
      return shots;
    } catch (caught) {
      setError(errorMessage(caught));
      throw caught;
    } finally {
      setBusy(false);
    }
  }

  async function handleExport(format: "md" | "csv") {
    if (!detail) return;
    setExporting(format);
    setError(null);
    try {
      await api.downloadProject(detail.project.id, format);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setExporting(null);
    }
  }

  function resetProject() {
    setDetail(null);
    setJob(null);
    setError(null);
    setSelectedSceneId(null);
  }

  return (
    <div className="app-shell">
      <header className="site-header">
        <a className="brand" href="/" onClick={(event) => event.preventDefault()}>
          <span className="brand-mark">S2S</span>
          <span>
            <strong>ScriptToShoot</strong>
            <small>影视项目开发 Agent</small>
          </span>
        </a>
        <div className="header-meta">
          <span className="status-dot" />
          <span>LOCAL MOCK</span>
          <span className="header-divider" />
          <span className="muted small">v0.1</span>
        </div>
      </header>

      <main className="page">
        {detail ? (
          <Workspace
            detail={detail}
            activeTab={activeTab}
            selectedSceneId={selectedSceneId}
            selectedScene={selectedScene}
            busy={busy}
            exporting={exporting}
            error={error}
            onTabChange={setActiveTab}
            onSelectScene={setSelectedSceneId}
            onSaveScene={handleSaveScene}
            onRegenerateShots={handleRegenerateShots}
            onExport={handleExport}
            onErrorDismiss={() => setError(null)}
            onReset={resetProject}
          />
        ) : (
          <section className="landing">
            <div className="landing-intro">
              <span className="eyebrow">PRE-PRODUCTION COPILOT</span>
              <h1>
                先看懂剧本，
                <br />
                再决定怎么拍。
              </h1>
              <p>
                把剧本变成场次表、角色关系、连续性问题、分镜卡片和可讨论的排期预算。
                这不是一个影视问答机器人，而是一张能继续往下工作的制作台。
              </p>
              <div className="landing-stats">
                <div>
                  <strong>01</strong>
                  <span>结构化场景</span>
                </div>
                <div>
                  <strong>02</strong>
                  <span>连续性问题</span>
                </div>
                <div>
                  <strong>03</strong>
                  <span>分镜与排期</span>
                </div>
              </div>
            </div>

            <UploadPanel busy={busy} onFile={startAnalysis} onSample={handleSample} />

            {busy && job ? (
              <div className="processing-panel">
                <div className="processing-heading">
                  <span className="status-dot active" />
                  <strong>{NODE_LABELS[job.current_node] || "处理剧本"}</strong>
                  <span>{Math.round(job.progress * 100)}%</span>
                </div>
                <div className="progress-track">
                  <span style={{ width: `${Math.max(4, job.progress * 100)}%` }} />
                </div>
                <p className="muted small">正在运行 Mock Agent 节点，完成后会自动进入工作台。</p>
              </div>
            ) : null}

            {error ? (
              <div className="error-banner">
                <span>{error}</span>
                <button type="button" onClick={() => setError(null)} aria-label="关闭错误提示">
                  ×
                </button>
              </div>
            ) : null}
          </section>
        )}
      </main>

      <footer className="site-footer">
        <span>ScriptToShoot · 前期开发工作台</span>
        <span>Mock 模式不调用外部模型 · 所有输出都可编辑</span>
      </footer>
    </div>
  );
}

interface WorkspaceProps {
  detail: ProjectDetail;
  activeTab: Tab;
  selectedSceneId: string | null;
  selectedScene: ProjectDetail["scenes"][number] | null;
  busy: boolean;
  exporting: "md" | "csv" | null;
  error: string | null;
  onTabChange: (tab: Tab) => void;
  onSelectScene: (sceneId: string) => void;
  onSaveScene: (sceneId: string, payload: SceneUpdate) => Promise<void>;
  onRegenerateShots: (sceneId: string) => Promise<Shot[]>;
  onExport: (format: "md" | "csv") => void;
  onErrorDismiss: () => void;
  onReset: () => void;
}

function Workspace(props: WorkspaceProps) {
  const {
    detail,
    activeTab,
    selectedSceneId,
    selectedScene,
    busy,
    exporting,
    error,
    onTabChange,
    onSelectScene,
    onSaveScene,
    onRegenerateShots,
    onExport,
    onErrorDismiss,
    onReset,
  } = props;
  const project = detail.project;
  const tabs: Array<{ id: Tab; label: string; count: number }> = [
    { id: "scenes", label: "场景表", count: detail.scenes.length },
    { id: "shots", label: "分镜板", count: detail.shots.length },
    { id: "continuity", label: "连续性", count: detail.continuity_issues.length },
    { id: "schedule", label: "排期与预算", count: detail.schedule.length },
  ];

  return (
    <section className="workspace">
      <div className="workspace-heading">
        <div>
          <div className="breadcrumb">
            <span>PROJECTS</span>
            <span>/</span>
            <span>{project.id.toUpperCase()}</span>
          </div>
          <h1>{project.title}</h1>
          <div className="project-meta">
            <span className={`status-pill status-${project.status}`}>
              {STATUS_LABELS[project.status] || project.status}
            </span>
            <span>{project.genre}</span>
            <span>{project.format}</span>
            <span>{project.target_duration_min} 分钟</span>
            {project.script_filename ? <span>{project.script_filename}</span> : null}
          </div>
        </div>
        <div className="workspace-actions">
          <button className="button ghost small" type="button" onClick={onReset} disabled={busy}>
            新建项目
          </button>
          <button className="button primary small" type="button" onClick={() => onExport("md")} disabled={busy || exporting !== null}>
            导出项目
          </button>
        </div>
      </div>

      {error ? (
        <div className="error-banner compact-banner">
          <span>{error}</span>
          <button type="button" onClick={onErrorDismiss} aria-label="关闭错误提示">
            ×
          </button>
        </div>
      ) : null}

      <div className="metrics-grid">
        <MetricCard label="场次" value={String(detail.scenes.length).padStart(2, "0")} note="已结构化" />
        <MetricCard label="角色" value={String(detail.characters.length).padStart(2, "0")} note="从对白中识别" />
        <MetricCard
          label="待确认"
          value={String(detail.continuity_issues.length).padStart(2, "0")}
          note="连续性问题"
          tone={detail.continuity_issues.some((issue) => issue.severity === "high") ? "alert" : "default"}
        />
        <MetricCard label="拍摄日" value={String(detail.schedule.length).padStart(2, "0")} note="初步排期" />
      </div>

      <div className="workspace-tabs" role="tablist" aria-label="项目视图">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            className={`tab-button ${activeTab === tab.id ? "is-active" : ""}`}
            type="button"
            role="tab"
            aria-selected={activeTab === tab.id}
            onClick={() => onTabChange(tab.id)}
          >
            {tab.label}
            <span>{tab.count}</span>
          </button>
        ))}
      </div>

      {activeTab === "scenes" ? (
        <div className="workspace-grid">
          <div className="workspace-main">
            <div className="section-heading">
              <div>
                <span className="eyebrow">SCENE BREAKDOWN</span>
                <h2>场景表</h2>
              </div>
              <span className="muted small">点击一行，在右侧修正</span>
            </div>
            <SceneTable scenes={detail.scenes} selectedSceneId={selectedSceneId} onSelect={onSelectScene} />
          </div>
          {selectedScene ? (
            <SceneEditor
              scene={selectedScene}
              busy={busy}
              onSave={onSaveScene}
              onRegenerateShots={onRegenerateShots}
            />
          ) : null}
        </div>
      ) : null}

      {activeTab === "shots" ? (
        <div className="section-block">
          <div className="section-heading">
            <div>
              <span className="eyebrow">SHOT LIST</span>
              <h2>分镜板</h2>
            </div>
            <span className="muted small">第一版建议卡片 · 可在场景表修正后重生成</span>
          </div>
          <ShotBoard shots={detail.shots} scenes={detail.scenes} />
        </div>
      ) : null}

      {activeTab === "continuity" ? (
        <div className="section-block">
          <div className="section-heading">
            <div>
              <span className="eyebrow">SCRIPT CHECK</span>
              <h2>角色与连续性</h2>
            </div>
            <span className="muted small">规则检查 + Mock Agent 输出</span>
          </div>
          <ContinuityPanel characters={detail.characters} issues={detail.continuity_issues} />
        </div>
      ) : null}

      {activeTab === "schedule" ? (
        <div className="section-block">
          <div className="section-heading">
            <div>
              <span className="eyebrow">PRODUCTION VIEW</span>
              <h2>排期与预算</h2>
            </div>
            <span className="muted small">先讨论可行性，再进入精算</span>
          </div>
          <SchedulePanel
            schedule={detail.schedule}
            budget={detail.budget}
            exporting={exporting}
            onExport={onExport}
          />
        </div>
      ) : null}
    </section>
  );
}

function MetricCard({
  label,
  value,
  note,
  tone = "default",
}: {
  label: string;
  value: string;
  note: string;
  tone?: "default" | "alert";
}) {
  return (
    <div className={`metric-card ${tone === "alert" ? "is-alert" : ""}`}>
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{note}</small>
    </div>
  );
}
