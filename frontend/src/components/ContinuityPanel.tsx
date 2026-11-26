import type { CharacterProfile, ContinuityIssue } from "../types/api";

interface ContinuityPanelProps {
  characters: CharacterProfile[];
  issues: ContinuityIssue[];
}

const severityLabel = {
  high: "高风险",
  medium: "需确认",
  low: "提示",
} as const;

export function ContinuityPanel({ characters, issues }: ContinuityPanelProps) {
  return (
    <div className="continuity-layout">
      <section className="info-panel">
        <div className="panel-heading">
          <div>
            <span className="eyebrow">CHARACTERS</span>
            <h3>角色出场</h3>
          </div>
          <span className="count-badge">{characters.length}</span>
        </div>
        {characters.length ? (
          <div className="character-list">
            {characters.map((character) => (
              <div className="character-row" key={character.id}>
                <div className="avatar">{character.name.slice(0, 1)}</div>
                <div>
                  <strong>{character.name}</strong>
                  <p>{character.description}</p>
                  <span className="muted small">
                    出场：{character.scene_nos.map((sceneNo) => `第 ${sceneNo} 场`).join(" · ")}
                  </span>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p className="muted">还没有识别到角色。</p>
        )}
      </section>

      <section className="info-panel">
        <div className="panel-heading">
          <div>
            <span className="eyebrow">CONTINUITY</span>
            <h3>连续性问题</h3>
          </div>
          <span className="count-badge">{issues.length}</span>
        </div>
        {issues.length ? (
          <div className="issue-list">
            {issues.map((issue) => (
              <article className={`issue-card severity-${issue.severity}`} key={issue.id}>
                <div className="issue-topline">
                  <span className={`severity severity-${issue.severity}`}>
                    {severityLabel[issue.severity]}
                  </span>
                  <span className="muted small">{issue.category}</span>
                </div>
                <h4>
                  第 {issue.scene_nos.map((sceneNo) => sceneNo).join(" / ")} 场
                </h4>
                <p>{issue.description}</p>
                <div className="issue-suggestion">
                  <span>建议</span>
                  {issue.suggestion}
                </div>
              </article>
            ))}
          </div>
        ) : (
          <div className="positive-state">
            <span className="positive-mark">✓</span>
            <div>
              <strong>基础检查通过</strong>
              <p>没有发现当前规则集内的连续性问题。</p>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
