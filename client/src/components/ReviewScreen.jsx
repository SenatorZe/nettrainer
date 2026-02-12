import React from "react";

function buildExplanationLines(entry) {
  const lines = [];
  if (entry.explanation) {
    lines.push(entry.explanation);
  }
  lines.push(`Key idea: ${entry.topic} fundamentals determine the correct response.`);
  lines.push(`Correct answer: ${entry.correctAnswer}`);

  if (entry.commonMistakes && entry.commonMistakes.length) {
    lines.push(`Common mistake: ${entry.commonMistakes[0]}`);
  }

  return lines.slice(0, 6);
}

export default function ReviewScreen({ analytics, failedQuestions, onRetry, onNewSession }) {
  const formatAnswer = (value) => (Array.isArray(value) ? value.join(", ") : String(value || ""));

  return (
    <div className="review">
      <section className="panel summary">
        <h2>Session Analytics</h2>
        <div className="summary-grid">
          <div>
            <span className="label">Accuracy</span>
            <strong>{analytics.accuracy}%</strong>
          </div>
          <div>
            <span className="label">Avg Response</span>
            <strong>{analytics.averageResponseTime}s</strong>
          </div>
          <div>
            <span className="label">Longest Streak</span>
            <strong>{analytics.longestStreak}</strong>
          </div>
          <div>
            <span className="label">XP Earned</span>
            <strong>{analytics.xpEarned}</strong>
          </div>
          <div>
            <span className="label">Strongest Topics</span>
            <strong>{analytics.strongestTopics.join(", ") || "N/A"}</strong>
          </div>
          <div>
            <span className="label">Weakest Topics</span>
            <strong>{analytics.weakestTopics.join(", ") || "N/A"}</strong>
          </div>
        </div>
      </section>

      <section className="panel review-list">
        <h2>Review Missed Questions</h2>
        {failedQuestions.length === 0 && (
          <p className="helper">No missed questions this session. Great work.</p>
        )}
        {failedQuestions.map((entry) => {
          const lines = buildExplanationLines(entry);
          return (
            <div key={entry.id} className="review-card">
              <h3>{entry.question}</h3>
              <p>
                <strong>Your Answer:</strong> {formatAnswer(entry.userAnswer || "No answer")}
              </p>
              <p>
                <strong>Correct Answer:</strong> {formatAnswer(entry.correctAnswer)}
              </p>
              <div className="review-explanation">
                {lines.map((line, index) => (
                  <p key={`${entry.id}-line-${index}`}>{line}</p>
                ))}
              </div>
              <p className="memory-tip">
                <strong>Memory Tip:</strong> {entry.memoryTip || "Focus on the fundamental rule behind this topic."}
              </p>
            </div>
          );
        })}
      </section>

      <div className="review-actions">
        <button type="button" className="secondary" onClick={onRetry}>
          Retry Missed Questions
        </button>
        <button type="button" className="primary" onClick={onNewSession}>
          Start New Session
        </button>
      </div>
    </div>
  );
}
