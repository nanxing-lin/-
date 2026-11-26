import { useRef, useState } from "react";

interface UploadPanelProps {
  busy: boolean;
  onFile: (file: File) => void;
  onSample: () => void;
}

export function UploadPanel({ busy, onFile, onSample }: UploadPanelProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  function pickFile(files: FileList | null) {
    const file = files?.[0];
    if (file && !busy) onFile(file);
  }

  return (
    <section className="upload-card">
      <div
        className={`dropzone ${dragging ? "is-dragging" : ""}`}
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setDragging(false);
          pickFile(event.dataTransfer.files);
        }}
      >
        <div className="upload-mark" aria-hidden="true">
          ↗
        </div>
        <span className="eyebrow">NEW PROJECT</span>
        <h2>把剧本，变成可拍的下一步。</h2>
        <p className="upload-copy">
          上传一个短片或短剧剧本。系统会拆出场次、角色、连续性问题，并给出第一版分镜与拍摄排期。
        </p>
        <div className="upload-actions">
          <button
            className="button primary"
            type="button"
            disabled={busy}
            onClick={() => inputRef.current?.click()}
          >
            {busy ? "正在分析剧本…" : "选择剧本"}
          </button>
          <button className="button ghost" type="button" disabled={busy} onClick={onSample}>
            使用示例剧本
          </button>
        </div>
        <input
          ref={inputRef}
          className="visually-hidden"
          type="file"
          accept=".txt,.docx,.pdf"
          onChange={(event) => {
            pickFile(event.target.files);
            event.target.value = "";
          }}
        />
        <p className="upload-hint">支持 .txt / .docx / .pdf · 最大 10MB · 本地 Mock 模式</p>
      </div>
      <div className="upload-aside">
        <div>
          <span className="eyebrow">WORKFLOW</span>
          <ol className="workflow-list">
            <li>
              <span>01</span>
              <div>
                <strong>剧本结构化</strong>
                <p>场次、地点、日夜、角色与道具。</p>
              </div>
            </li>
            <li>
              <span>02</span>
              <div>
                <strong>制作风险检查</strong>
                <p>连续性、排期假设和预算边界。</p>
              </div>
            </li>
            <li>
              <span>03</span>
              <div>
                <strong>分镜与导出</strong>
                <p>先给可编辑卡片，再进入下一轮打磨。</p>
              </div>
            </li>
          </ol>
        </div>
        <div className="aside-note">
          <span className="status-dot" />
          <span>当前为离线 Mock 工作流，接入模型后接口不变。</span>
        </div>
      </div>
    </section>
  );
}
