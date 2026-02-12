import React from "react";
import AnswerInput from "./AnswerInput.jsx";

export default function QuestionCard({
  question,
  answer,
  setAnswer,
  onSubmit,
  isReinforcement,
  disabled
}) {
  if (!question) {
    return (
      <div className="card loading">
        <p>Generating question...</p>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <span className="pill">{question.topic}</span>
          <span className="pill">{question.difficulty}</span>
          {isReinforcement && <span className="pill warn">Reinforcement</span>}
        </div>
        <span className="pill subtle">{question.questionType}</span>
      </div>
      <h3>{question.question}</h3>
      <AnswerInput
        questionType={question.questionType}
        choices={question.choices}
        value={answer}
        onChange={setAnswer}
      />
      <button className="primary" type="button" onClick={onSubmit} disabled={disabled}>
        Submit Answer
      </button>
    </div>
  );
}
