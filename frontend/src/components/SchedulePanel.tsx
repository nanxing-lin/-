import type { BudgetEstimate, ScheduleItem } from "../types/api";

interface SchedulePanelProps {
  schedule: ScheduleItem[];
  budget: BudgetEstimate | null;
  exporting: "md" | "csv" | null;
  onExport: (format: "md" | "csv") => void;
}

const currency = new Intl.NumberFormat("zh-CN", {
  style: "currency",
  currency: "CNY",
  maximumFractionDigits: 0,
});

export function SchedulePanel({ schedule, budget, exporting, onExport }: SchedulePanelProps) {
  return (
    <div className="schedule-layout">
      <section className="info-panel">
        <div className="panel-heading">
          <div>
            <span className="eyebrow">SCHEDULE</span>
            <h3>拍摄排期</h3>
          </div>
          <span className="count-badge">{schedule.length} 天</span>
        </div>
        <div className="schedule-list">
          {schedule.map((item) => (
            <div className="schedule-row" key={`${item.day}-${item.location}`}>
              <span className="schedule-day">D{item.day}</span>
              <div>
                <strong>{item.location}</strong>
                <p>场次 {item.scene_nos.map((sceneNo) => `#${sceneNo}`).join(" · ")}</p>
              </div>
              <span className="schedule-hours">{item.estimated_hours}h</span>
            </div>
          ))}
        </div>
      </section>

      <section className="info-panel budget-panel">
        <div className="panel-heading">
          <div>
            <span className="eyebrow">BUDGET RANGE</span>
            <h3>预算粗估</h3>
          </div>
          <span className="confidence-badge">低置信度</span>
        </div>
        {budget ? (
          <>
            <div className="budget-range">
              <span>{currency.format(budget.min_amount)}</span>
              <i>—</i>
              <span>{currency.format(budget.max_amount)}</span>
            </div>
            <p className="muted small">仅用于前期讨论，不构成正式报价。</p>
            <div className="budget-columns">
              <div>
                <h4>包含假设</h4>
                <ul>
                  {budget.assumptions.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </div>
              <div>
                <h4>暂不包含</h4>
                <ul>
                  {budget.exclusions.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </div>
            </div>
          </>
        ) : (
          <p className="muted">还没有生成预算。</p>
        )}
        <div className="export-actions">
          <button
            className="button primary small"
            type="button"
            disabled={exporting !== null}
            onClick={() => onExport("md")}
          >
            {exporting === "md" ? "导出中…" : "导出 Markdown"}
          </button>
          <button
            className="button ghost small"
            type="button"
            disabled={exporting !== null}
            onClick={() => onExport("csv")}
          >
            {exporting === "csv" ? "导出中…" : "导出 CSV"}
          </button>
        </div>
      </section>
    </div>
  );
}
