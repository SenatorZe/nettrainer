import React from "react";

const TOTAL_LIVES = 3;

export default function TopBar({
  level,
  lives,
  score,
  xp,
  streak,
  bossMode,
  timedMode,
  timeRemaining,
  model
}) {
  const hearts = Array.from({ length: TOTAL_LIVES }, (_, index) => index < lives);

  return (
    <div className="top-bar">
      <div className="top-left">
        <span className="label">Level</span>
        <strong>{level}</strong>
        {bossMode && <span className="badge">Boss</span>}
        {timedMode && (
          <span className="timer">Time: {Math.max(0, timeRemaining).toFixed(0)}s</span>
        )}
        {model && (
          <span className="model-badge" title={model}>
            Model: {model}
          </span>
        )}
      </div>
      <div className="top-right">
        <div className="stat">
          <span className="label">Lives</span>
          <div className="hearts">
            {hearts.map((alive, index) => (
              <span key={`heart-${index}`} className={alive ? "heart alive" : "heart"}>
                {"\u2665"}
              </span>
            ))}
          </div>
        </div>
        <div className="stat">
          <span className="label">Score</span>
          <strong>{score}</strong>
        </div>
        <div className="stat">
          <span className="label">XP</span>
          <strong>{xp}</strong>
        </div>
        <div className="stat">
          <span className="label">Streak</span>
          <strong>{streak}</strong>
        </div>
      </div>
    </div>
  );
}
