import React from "react";

export default function AnswerInput({ questionType, choices = [], value, onChange }) {
  if (questionType === "mcq") {
    return (
      <div className="answer-group">
        {choices.map((choice) => (
          <label key={choice} className="choice">
            <input
              type="radio"
              name="mcq"
              value={choice}
              checked={value === choice}
              onChange={(event) => onChange(event.target.value)}
            />
            <span>{choice}</span>
          </label>
        ))}
      </div>
    );
  }

  if (questionType === "multi_select") {
    const selected = Array.isArray(value) ? value : [];
    return (
      <div className="answer-group">
        {choices.map((choice) => (
          <label key={choice} className="choice">
            <input
              type="checkbox"
              value={choice}
              checked={selected.includes(choice)}
              onChange={(event) => {
                if (event.target.checked) {
                  onChange([...selected, choice]);
                } else {
                  onChange(selected.filter((item) => item !== choice));
                }
              }}
            />
            <span>{choice}</span>
          </label>
        ))}
      </div>
    );
  }

  if (questionType === "scenario" || questionType === "output_interpretation") {
    return (
      <textarea
        className="text-area"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Explain your reasoning..."
        rows={5}
      />
    );
  }

  return (
    <input
      className="text-input"
      value={value}
      onChange={(event) => onChange(event.target.value)}
      placeholder="Type your answer"
    />
  );
}
