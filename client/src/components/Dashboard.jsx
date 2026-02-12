import React from "react";

const LEVELS = ["Beginner", "Intermediate", "Advanced", "Expert"];
const TOPICS = [
  "Subnetting",
  "VLANs",
  "Routing protocols such as OSPF, BGP, RIP",
  "Switching and STP",
  "NAT",
  "ACLs",
  "DNS",
  "DHCP",
  "VPN",
  "Network security basics",
  "Wireshark and packet analysis",
  "Troubleshooting"
];

const CERT_PATHS = ["CCNA", "Network Plus", "Vendor Neutral"];
const VENDOR_BIAS = ["Cisco focused", "Juniper focused", "Mixed"];
const QUESTION_TYPES = [
  { value: "mcq", label: "Multiple Choice" },
  { value: "multi_select", label: "Multi Select" },
  { value: "short_answer", label: "Short Answer" },
  { value: "scenario", label: "Scenario" },
  { value: "output_interpretation", label: "Command Output" }
];

export default function Dashboard({
  selectedLevel,
  setSelectedLevel,
  selectedTopics,
  toggleTopic,
  adaptiveOn,
  setAdaptiveOn,
  timedOn,
  setTimedOn,
  mixedTypesOn,
  setMixedTypesOn,
  questionType,
  setQuestionType,
  certPath,
  setCertPath,
  vendorBias,
  setVendorBias,
  forceMCQ,
  aiStatus,
  aiTesting,
  onAiTest,
  onStart,
  canStart
}) {
  return (
    <div className="dashboard">
      <header className="hero">
        <div>
          <p className="eyebrow">NetTrainer</p>
          <h1>Train networking like a game. Learn like an engineer.</h1>
          <p className="subtext">
            Pick a level, focus areas, and your certification track. We will adapt difficulty and
            review weak spots so every session moves you closer to exam readiness.
          </p>
        </div>
        <div className="hero-card">
          <div className="hero-stat">
            <span>Lives</span>
            <strong>3 per session</strong>
          </div>
          <div className="hero-stat">
            <span>Boss Fights</span>
            <strong>Every 10 correct</strong>
          </div>
          <div className="hero-stat">
            <span>Review Loop</span>
            <strong>Missed-only recap</strong>
          </div>
        </div>
      </header>

      <section className="panel">
        <h2>Level Select</h2>
        <div className="level-grid">
          {LEVELS.map((level) => (
            <button
              key={level}
              type="button"
              className={`level-card ${selectedLevel === level ? "active" : ""}`}
              onClick={() => setSelectedLevel(level)}
            >
              <span>{level}</span>
            </button>
          ))}
        </div>
      </section>

      <section className="panel">
        <h2>Topic Selector</h2>
        <div className="topics-grid">
          {TOPICS.map((topic) => (
            <button
              key={topic}
              type="button"
              className={`topic-chip ${selectedTopics.includes(topic) ? "active" : ""}`}
              onClick={() => toggleTopic(topic)}
            >
              {topic}
            </button>
          ))}
        </div>
        <p className="helper">Select at least one topic to begin.</p>
      </section>

      <section className="panel">
        <h2>Mode Toggles</h2>
        <div className="toggle-grid">
          <label className="toggle">
            <input
              type="checkbox"
              checked={adaptiveOn}
              onChange={(event) => setAdaptiveOn(event.target.checked)}
            />
            <span>Adaptive difficulty</span>
          </label>
          <label className="toggle">
            <input
              type="checkbox"
              checked={timedOn}
              onChange={(event) => setTimedOn(event.target.checked)}
            />
            <span>Timed mode</span>
          </label>
          {forceMCQ ? (
            <label className="toggle disabled">
              <input type="checkbox" checked readOnly disabled />
              <span>Multiple Choice only</span>
            </label>
          ) : (
            <label className="toggle">
              <input
                type="checkbox"
                checked={mixedTypesOn}
                onChange={(event) => setMixedTypesOn(event.target.checked)}
              />
              <span>Mixed question types</span>
            </label>
          )}
        </div>
        {forceMCQ ? (
          <p className="helper">Question types are locked to Multiple Choice for the local bank.</p>
        ) : !mixedTypesOn ? (
          <div className="select-row">
            <label htmlFor="questionType">Question type</label>
            <select
              id="questionType"
              value={questionType}
              onChange={(event) => setQuestionType(event.target.value)}
            >
              {QUESTION_TYPES.map((type) => (
                <option key={type.value} value={type.value}>
                  {type.label}
                </option>
              ))}
            </select>
          </div>
        ) : null}
      </section>

      <section className="panel">
        <h2>User Profile Setup</h2>
        <div className="select-row">
          <label htmlFor="certPath">Certification path</label>
          <select
            id="certPath"
            value={certPath}
            onChange={(event) => setCertPath(event.target.value)}
          >
            {CERT_PATHS.map((path) => (
              <option key={path} value={path}>
                {path}
              </option>
            ))}
          </select>
        </div>
        <div className="select-row">
          <label htmlFor="vendorBias">Vendor bias</label>
          <select
            id="vendorBias"
            value={vendorBias}
            onChange={(event) => setVendorBias(event.target.value)}
          >
            {VENDOR_BIAS.map((vendor) => (
              <option key={vendor} value={vendor}>
                {vendor}
              </option>
            ))}
          </select>
        </div>
      </section>

      <section className="panel ai-panel">
        <h2>Question Bank</h2>
        <div className="ai-row">
          <button type="button" className="secondary" onClick={onAiTest} disabled={aiTesting}>
            {aiTesting ? "Testing..." : "Test Question Bank"}
          </button>
          <span className={`ai-status ${aiStatus?.ok ? "ok" : aiStatus?.ok === false ? "error" : ""}`}>
            {aiStatus?.message || "Not tested yet"}
          </span>
        </div>
      </section>

      <section className="panel start-panel">
        <button type="button" className="primary" onClick={onStart} disabled={!canStart}>
          Start Session
        </button>
      </section>
    </div>
  );
}
