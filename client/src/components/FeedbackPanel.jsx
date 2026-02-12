import React from "react";

export default function FeedbackPanel({ feedback }) {
  if (!feedback) {
    return null;
  }

  const { isCorrect, explanation, briefFeedback, learnMore } = feedback;
  const commonMistakes = learnMore?.commonMistakes || [];

  return (
    <div className={`feedback ${isCorrect ? "correct" : "incorrect"}`}>
      <div className="feedback-header">
        <strong>{isCorrect ? "Correct" : "Incorrect"}</strong>
        <span>{briefFeedback}</span>
      </div>
      <p className="explanation">{explanation}</p>
      <details className="learn-more">
        <summary>Learn More</summary>
        <div className="learn-more-body">
          {learnMore?.memoryTip && (
            <p>
              <strong>Memory Tip:</strong> {learnMore.memoryTip}
            </p>
          )}
          {learnMore?.gradingRubric && (
            <p>
              <strong>Grading Rubric:</strong> {learnMore.gradingRubric}
            </p>
          )}
          {commonMistakes.length > 0 && (
            <div>
              <strong>Common Mistakes:</strong>
              <ul>
                {commonMistakes.map((mistake) => (
                  <li key={mistake}>{mistake}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </details>
    </div>
  );
}
