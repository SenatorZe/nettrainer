import dotenv from "dotenv";
import { buildQuestionPrompt, buildGradePrompt } from "./prompts.js";
import { mockQuestion, mockGrade } from "./mockAi.js";
import { getRandomPopup } from "./popups.js";

dotenv.config();

const OPENROUTER_API_KEY = process.env.OPENROUTER_API_KEY;
const OPENROUTER_BASE_URL = process.env.OPENROUTER_BASE_URL || "https://openrouter.ai/api/v1";
const OPENROUTER_MODEL =
  process.env.OPENROUTER_MODEL || "meta-llama/llama-3.3-70b-instruct:free";
const OPENROUTER_FALLBACK_MODELS = (process.env.OPENROUTER_FALLBACK_MODELS || "")
  .split(",")
  .map((model) => model.trim())
  .filter(Boolean);
const OPENROUTER_REFERER = process.env.OPENROUTER_REFERER;
const OPENROUTER_TITLE = process.env.OPENROUTER_TITLE;
const AI_MOCK = process.env.AI_MOCK === "true";

const QUESTION_SCHEMA = {
  type: "object",
  additionalProperties: false,
  properties: {
    topic: { type: "string" },
    difficulty: { type: "string" },
    questionType: {
      type: "string",
      enum: ["mcq", "multi_select", "short_answer", "scenario", "output_interpretation"]
    },
    question: { type: "string" },
    choices: { type: "array", items: { type: "string" } },
    correctAnswer: { type: "string" },
    explanation: { type: "string" },
    gradingRubric: { type: "string" },
    reinforcementQuestion: { type: "string" },
    reinforcementAnswer: { type: "string" },
    memoryTip: { type: "string" },
    commonMistakes: { type: "array", items: { type: "string" } }
  },
  required: [
    "topic",
    "difficulty",
    "questionType",
    "question",
    "choices",
    "correctAnswer",
    "explanation",
    "gradingRubric",
    "reinforcementQuestion",
    "reinforcementAnswer",
    "memoryTip",
    "commonMistakes"
  ]
};

const GRADE_SCHEMA = {
  type: "object",
  additionalProperties: false,
  properties: {
    isCorrect: { type: "boolean" },
    correctAnswer: { type: "string" },
    explanation: { type: "string" },
    briefFeedback: { type: "string" }
  },
  required: ["isCorrect", "correctAnswer", "explanation", "briefFeedback"]
};

function safeJsonParse(text) {
  try {
    return JSON.parse(text);
  } catch (error) {
    const match = text.match(/\{[\s\S]*\}/);
    if (!match) {
      throw error;
    }
    return JSON.parse(match[0]);
  }
}

const shouldRetry = ({ status, code, message }) => {
  if (!status && !code) {
    return false;
  }
  const numeric = status || code;
  if (numeric === 429) {
    return true;
  }
  if (numeric === 404 && typeof message === "string" && /no endpoints found/i.test(message)) {
    return true;
  }
  if (numeric >= 500) {
    return true;
  }
  if (typeof message === "string" && /rate[- ]limit|temporarily/i.test(message)) {
    return true;
  }
  return false;
};

const parseErrorBody = async (response) => {
  const raw = await response.text();
  try {
    const parsed = JSON.parse(raw);
    const message = parsed?.error?.message || raw;
    const code = parsed?.error?.code;
    return { raw, message, code };
  } catch {
    return { raw, message: raw, code: undefined };
  }
};

const buildRequestBody = ({ model, system, user, temperature, schema, schemaName, useSchema }) => ({
  model,
  temperature,
  messages: [
    { role: "system", content: system },
    { role: "user", content: user }
  ],
  response_format: useSchema
    ? {
        type: "json_schema",
        json_schema: {
          name: schemaName,
          strict: true,
          schema
        }
      }
    : { type: "json_object" },
  plugins: [{ id: "response-healing" }]
});

async function callAI({
  system,
  user,
  temperature = 0.3,
  schema,
  schemaName = "response",
  requestType = "request"
}) {
  if (!OPENROUTER_API_KEY) {
    throw new Error("Missing OPENROUTER_API_KEY. Add it to server/.env.");
  }

  const headers = {
    "Content-Type": "application/json",
    Authorization: `Bearer ${OPENROUTER_API_KEY}`
  };

  if (OPENROUTER_REFERER) {
    headers["HTTP-Referer"] = OPENROUTER_REFERER;
  }

  if (OPENROUTER_TITLE) {
    headers["X-Title"] = OPENROUTER_TITLE;
  }

  const modelsToTry = [OPENROUTER_MODEL, ...OPENROUTER_FALLBACK_MODELS].filter(Boolean);
  const errors = [];

  for (const model of modelsToTry) {
    let response = await fetch(`${OPENROUTER_BASE_URL}/chat/completions`, {
      method: "POST",
      headers,
      body: JSON.stringify(buildRequestBody({
        model,
        system,
        user,
        temperature,
        schema,
        schemaName,
        useSchema: Boolean(schema)
      }))
    });

    let parsedError;
    if (!response.ok) {
      parsedError = await parseErrorBody(response);
      const schemaUnsupported = /response_format|json_schema/i.test(parsedError.raw);
      if (schema && schemaUnsupported) {
        response = await fetch(`${OPENROUTER_BASE_URL}/chat/completions`, {
          method: "POST",
          headers,
          body: JSON.stringify(buildRequestBody({
            model,
            system,
            user,
            temperature,
            schema,
            schemaName,
            useSchema: false
          }))
        });
        parsedError = undefined;
      }
    }

    if (!response.ok) {
      const parsed = parsedError || await parseErrorBody(response);
      errors.push({ model, status: response.status, message: parsed.message });
      if (!shouldRetry({ status: response.status, code: parsed.code, message: parsed.message })) {
        break;
      }
      continue;
    }

    const data = await response.json();
    const text = data?.choices?.[0]?.message?.content?.trim() || "";
    if (!text) {
      errors.push({ model, status: response.status, message: "AI response was empty." });
      continue;
    }
    console.log(`[AI] ${requestType} model: ${model}`);
    return { data: safeJsonParse(text), modelUsed: model };
  }

  const summary = errors
    .map((err) => `${err.model}: ${err.status || "error"} ${err.message}`)
    .join(" | ");
  throw new Error(`AI request failed after trying models. ${summary}`);
}

export async function generateQuestion(payload) {
  if (AI_MOCK) {
    return { ...mockQuestion(payload), _meta: { model: "mock" } };
  }
  const prompt = buildQuestionPrompt(payload);
  const result = await callAI({
    ...prompt,
    schema: QUESTION_SCHEMA,
    schemaName: "nettrainer_question",
    requestType: "question",
    temperature: 0.6
  });

  return {
    ...result.data,
    _meta: { model: result.modelUsed },
    choices: Array.isArray(result.data.choices) ? result.data.choices : [],
    commonMistakes: Array.isArray(result.data.commonMistakes) ? result.data.commonMistakes : []
  };
}

export async function gradeAnswer(payload) {
  if (AI_MOCK) {
    return { ...mockGrade(payload), _meta: { model: "mock" } };
  }
  const prompt = buildGradePrompt(payload);
  const result = await callAI({
    ...prompt,
    schema: GRADE_SCHEMA,
    schemaName: "nettrainer_grade",
    requestType: "grade"
  });

  return {
    isCorrect: Boolean(result.data.isCorrect),
    correctAnswer: result.data.correctAnswer || payload.correctAnswer || "",
    explanation: result.data.explanation || "",
    briefFeedback: result.data.briefFeedback || "",
    _meta: { model: result.modelUsed }
  };
}

export async function generatePopup() {
  return { popup: getRandomPopup() };
}
