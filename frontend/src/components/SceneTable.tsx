import type { Scene } from "../types/api";

interface SceneTableProps {
  scenes: Scene[];
  selectedSceneId: string | null;
  onSelect: (sceneId: string) => void;
}

export function SceneTable({ scenes, selectedSceneId, onSelect }: SceneTableProps) {
  if (!scenes.length) {
    return <div className="empty-state">还没有场景结果。请先上传剧本并开始分析。</div>;
  }

  return (
    <div className="table-shell">
      <table className="scene-table">
        <thead>
          <tr>
            <th>场次</th>
            <th>场景</th>
            <th>日夜</th>
            <th>角色</th>
            <th>摘要</th>
            <th>置信度</th>
          </tr>
        </thead>
        <tbody>
          {scenes.map((scene) => (
            <tr
              key={scene.id}
              className={scene.id === selectedSceneId ? "is-selected" : ""}
              tabIndex={0}
              onClick={() => onSelect(scene.id)}
              onKeyDown={(event) => {
                if (event.key === "Enter" || event.key === " ") onSelect(scene.id);
              }}
            >
              <td>
                <span className="scene-number">{String(scene.scene_no).padStart(2, "0")}</span>
              </td>
              <td>
                <strong>{scene.location}</strong>
                <span className="cell-subtitle">{scene.interior_exterior}</span>
              </td>
              <td>
                <span className="day-night">{scene.day_night}</span>
              </td>
              <td>
                <div className="chip-row compact">
                  {scene.characters.length ? (
                    scene.characters.map((character) => (
                      <span className="chip" key={character}>
                        {character}
                      </span>
                    ))
                  ) : (
                    <span className="muted">未识别</span>
                  )}
                </div>
              </td>
              <td>
                <span className="summary-cell">{scene.summary}</span>
              </td>
              <td>
                <div className="confidence">
                  <span style={{ width: `${Math.round(scene.confidence * 100)}%` }} />
                </div>
                <span className="muted small">{Math.round(scene.confidence * 100)}%</span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
