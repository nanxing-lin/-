import { useEffect, useState } from "react";
import type { Scene, SceneUpdate, Shot } from "../types/api";

interface SceneEditorProps {
  scene: Scene;
  busy: boolean;
  onSave: (sceneId: string, payload: SceneUpdate) => Promise<void>;
  onRegenerateShots: (sceneId: string) => Promise<Shot[]>;
}

export function SceneEditor({ scene, busy, onSave, onRegenerateShots }: SceneEditorProps) {
  const [form, setForm] = useState({
    heading: scene.heading,
    location: scene.location,
    interior_exterior: scene.interior_exterior,
    day_night: scene.day_night,
    characters: scene.characters.join("、"),
    summary: scene.summary,
  });
  const [notice, setNotice] = useState("");

  useEffect(() => {
    setForm({
      heading: scene.heading,
      location: scene.location,
      interior_exterior: scene.interior_exterior,
      day_night: scene.day_night,
      characters: scene.characters.join("、"),
      summary: scene.summary,
    });
    setNotice("");
  }, [scene]);

  function updateField(field: keyof typeof form, value: string) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  async function handleSave() {
    setNotice("");
    await onSave(scene.id, {
      heading: form.heading,
      location: form.location,
      interior_exterior: form.interior_exterior,
      day_night: form.day_night,
      characters: form.characters
        .split(/[、,，]/)
        .map((item) => item.trim())
        .filter(Boolean),
      summary: form.summary,
    });
    setNotice("场景已保存");
  }

  async function handleRegenerate() {
    setNotice("");
    await onRegenerateShots(scene.id);
    setNotice("分镜已重新生成");
  }

  return (
    <aside className="editor-panel">
      <div className="panel-heading">
        <div>
          <span className="eyebrow">SCENE {String(scene.scene_no).padStart(2, "0")}</span>
          <h3>场景编辑</h3>
        </div>
        <span className="editor-id">{scene.id.replace("scene_", "").slice(-6)}</span>
      </div>
      <label className="field">
        <span>场次标题</span>
        <input value={form.heading} onChange={(event) => updateField("heading", event.target.value)} />
      </label>
      <div className="field-grid">
        <label className="field">
          <span>地点</span>
          <input value={form.location} onChange={(event) => updateField("location", event.target.value)} />
        </label>
        <label className="field">
          <span>内/外景</span>
          <select
            value={form.interior_exterior}
            onChange={(event) => updateField("interior_exterior", event.target.value)}
          >
            <option value="内景">内景</option>
            <option value="外景">外景</option>
            <option value="未标注">未标注</option>
          </select>
        </label>
      </div>
      <div className="field-grid">
        <label className="field">
          <span>日夜</span>
          <input value={form.day_night} onChange={(event) => updateField("day_night", event.target.value)} />
        </label>
        <label className="field">
          <span>角色</span>
          <input value={form.characters} onChange={(event) => updateField("characters", event.target.value)} />
        </label>
      </div>
      <label className="field">
        <span>场景摘要</span>
        <textarea
          rows={6}
          value={form.summary}
          onChange={(event) => updateField("summary", event.target.value)}
        />
      </label>
      <div className="editor-meta">
        <span>抽取置信度</span>
        <strong>{Math.round(scene.confidence * 100)}%</strong>
      </div>
      <div className="editor-actions">
        <button className="button primary small" type="button" disabled={busy} onClick={handleSave}>
          保存修改
        </button>
        <button className="button ghost small" type="button" disabled={busy} onClick={handleRegenerate}>
          重新生成分镜
        </button>
      </div>
      {notice ? <p className="form-notice">{notice}</p> : null}
    </aside>
  );
}
