/**
 * Horizontal segmented tab navigation bar.
 */
export function Tabs({ tabs, activeTab, onChange }) {
  return (
    <div className="fs-tabs" role="tablist">
      {tabs.map((tab) => (
        <button
          key={tab.id}
          type="button"
          role="tab"
          aria-selected={activeTab === tab.id}
          className={`fs-tab ${activeTab === tab.id ? "is-active" : ""}`}
          onClick={() => onChange(tab.id)}
        >
          <span>{tab.label}</span>
          {tab.badge !== undefined && tab.badge !== null && (
            <span className="fs-tab__badge">{tab.badge}</span>
          )}
        </button>
      ))}
    </div>
  );
}
