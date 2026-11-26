import type { Scene, Shot } from "../types/api";

interface ShotBoardProps {
  shots: Shot[];
  scenes: Scene[];
}

export function ShotBoard({ shots, scenes }: ShotBoardProps) {
  if (!shots.length) {
    return <div className="empty-state">还没有分镜卡片。分析剧本后会自动生成第一版建议。</div>;
  }

  const sceneMap = new Map(scenes.map((scene) => [scene.scene_no, scene]));
  const sceneNumbers = [...new Set(shots.map((shot) => shot.scene_no))].sort((a, b) => a - b);

  return (
    <div className="shot-board">
      {sceneNumbers.map((sceneNo) => {
        const scene = sceneMap.get(sceneNo);
        const sceneShots = shots.filter((shot) => shot.scene_no === sceneNo);
        return (
          <section className="shot-scene" key={sceneNo}>
            <div className="shot-scene-heading">
              <div>
                <span className="eyebrow">SCENE {String(sceneNo).padStart(2, "0")}</span>
                <h3>
                  {scene ? `${scene.location} · ${scene.day_night}` : `第 ${sceneNo} 场`}
                </h3>
              </div>
              <span className="muted small">{sceneShots.length} 镜</span>
            </div>
            <div className="shot-grid">
              {sceneShots.map((shot) => (
                <article className="shot-card" key={shot.id}>
                  <div className="shot-card-top">
                    <span className="shot-number">镜 {String(shot.shot_no).padStart(2, "0")}</span>
                    <span className="chip">{shot.shot_size}</span>
                  </div>
                  <p className="shot-description">{shot.description}</p>
                  <dl className="shot-meta">
                    <div>
                      <dt>机位</dt>
                      <dd>{shot.camera_angle}</dd>
                    </div>
                    <div>
                      <dt>时长</dt>
                      <dd>{shot.estimated_duration_sec}s</dd>
                    </div>
                  </dl>
                  {shot.dialogue ? <p className="shot-dialogue">“{shot.dialogue}”</p> : null}
                </article>
              ))}
            </div>
          </section>
        );
      })}
    </div>
  );
}
