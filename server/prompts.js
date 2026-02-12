export function buildQuestionPrompt({
  selectedLevel,
  selectedTopics,
  certPath,
  vendorBias,
  adaptiveDifficultyHint,
  questionTypes,
  bossMode,
  recentPerformance,
  weakTopics,
  recentQuestions = [],
  variationSeed,
  forceVariation = false
}) {
  const system =
    "You are an expert networking instructor. Produce clear, technically accurate questions. Avoid ambiguity unless the level is Expert. Avoid trick questions unless the level is Expert.";

  const recentList = recentQuestions.length
    ? recentQuestions.slice(-5).map((item, index) => `${index + 1}. ${item}`).join("\n")
    : "None";

  const user = `Generate one networking question.\n\nInputs:\nLevel: ${selectedLevel}\nTopics Allowed: ${selectedTopics.join(", ")}\nCertification Focus: ${certPath}\nVendor Bias: ${vendorBias}\nDifficulty Hint: ${adaptiveDifficultyHint || "None"}\nQuestion Types Allowed: ${questionTypes.join(", ")}\nBoss Mode: ${bossMode ? "Yes - scenario heavy, applied knowledge" : "No"}\nWeak Topics: ${weakTopics && weakTopics.length ? weakTopics.join(", ") : "None"}\nRecent Performance (most recent last): ${recentPerformance && recentPerformance.length ? JSON.stringify(recentPerformance) : "None"}\nRecent Questions (avoid repeating or paraphrasing):\n${recentList}\nVariation Seed: ${variationSeed || "None"}\nForce Variation: ${forceVariation ? "Yes - must be clearly different" : "No"}\n\nRules:\n- Do not repeat or closely paraphrase recent questions.\n- If similar concepts are required, change the scenario, topology, values, and angle.\n- Return questionType strictly as \"mcq\".\n- Provide 4 distinct choices and exactly one correct answer.\n- Ensure the level drives complexity and vocabulary.\n\nReturn JSON:\n{\n"topic": "",\n"difficulty": "",\n"questionType": "mcq",\n"question": "",\n"choices": [],\n"correctAnswer": "string",\n"explanation": "",\n"gradingRubric": "2 to 4 short rules describing how correctness is judged",\n"reinforcementQuestion": "",\n"reinforcementAnswer": "",\n"memoryTip": "",\n"commonMistakes": []\n}`;

  return { system, user };
}

export function buildGradePrompt({
  question,
  questionType,
  choices,
  correctAnswer,
  gradingRubric,
  userAnswer
}) {
  const system =
    "You are a strict but fair networking examiner. Grade using the rubric only. Keep explanations to 1-3 short lines.";

  const user = `Evaluate this answer.\n\nInputs:\nquestion: ${question}\nquestionType: ${questionType}\nchoices: ${JSON.stringify(choices || [])}\ncorrectAnswer: ${correctAnswer}\ngradingRubric: ${gradingRubric}\nuserAnswer: ${JSON.stringify(userAnswer)}\n\nReturn JSON:\n{\n"isCorrect": true or false,\n"correctAnswer": "",\n"explanation": "",\n"briefFeedback": ""\n}`;

  return { system, user };
}

export function buildPopupPrompt({ topic, level }) {
  const system =
    "Write a short playful workplace popup about a networking mistake. Keep it under 12 words.";
  const user = `Create one popup related to this topic and level.\n\nInputs:\nTopic: ${topic}\nLevel: ${level}\n\nReturn JSON:\n{\n"popup": ""\n}`;
  return { system, user };
}
