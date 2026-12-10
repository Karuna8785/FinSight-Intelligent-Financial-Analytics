/**
 * Structured JSON & key-value payload inspector for ML explanations and audit diffs.
 */
export function JsonViewer({ data, title = null }) {
  if (!data) {
    return null;
  }
  const formatted = typeof data === "string" ? data : JSON.stringify(data, null, 2);
  return (
    <div className="fs-json-viewer">
      {title && <div className="fs-json-viewer__title">{title}</div>}
      <pre>{formatted}</pre>
    </div>
  );
}
