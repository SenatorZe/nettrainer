import express from "express";
import cors from "cors";
import dotenv from "dotenv";
import crypto from "crypto";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";
import { getRandomPopup } from "./popups.js";

dotenv.config();

const app = express();
const port = process.env.PORT || 3001;
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const clientDistPath = path.resolve(__dirname, "../client/dist");
const clientIndexPath = path.join(clientDistPath, "index.html");
const hasClientBuild = fs.existsSync(clientIndexPath);
const questionStore = new Map();
const questionOrder = [];
const MAX_STORED_QUESTIONS = 200;

const normalizeChoice = (value) =>
  String(value || "")
    .toLowerCase()
    .replace(/\s+/g, " ")
    .trim();

const normalizeQuestionSignature = (value) =>
  String(value || "")
    .toLowerCase()
    .replace(/[0-9]/g, "")
    .replace(/[^a-z\s]/g, " ")
    .replace(/\s+/g, " ")
    .trim();

const questionBankPath = new URL("./questionBank.json", import.meta.url);
const questionBankRaw = fs.readFileSync(questionBankPath, "utf-8");
const questionBankData = JSON.parse(questionBankRaw);
const questionBank = Array.isArray(questionBankData?.questions)
  ? questionBankData.questions
  : [];

const normalizeAnswerList = (value) => {
  if (Array.isArray(value)) {
    return value.map(normalizeChoice).filter(Boolean);
  }
  const text = String(value || "");
  const parts = text.split(/[;,|]/);
  return parts.map(normalizeChoice).filter(Boolean);
};

const gradeSelection = ({ questionType, correctAnswer, userAnswer }) => {
  if (questionType === "multi_select") {
    const expected = new Set(normalizeAnswerList(correctAnswer));
    const received = new Set(normalizeAnswerList(userAnswer));
    if (expected.size === 0 || received.size === 0 || expected.size !== received.size) {
      return false;
    }
    for (const item of expected) {
      if (!received.has(item)) {
        return false;
      }
    }
    return true;
  }
  return normalizeChoice(userAnswer) === normalizeChoice(correctAnswer);
};

const shuffleArray = (items) => {
  const array = [...items];
  for (let index = array.length - 1; index > 0; index -= 1) {
    const swapIndex = Math.floor(Math.random() * (index + 1));
    [array[index], array[swapIndex]] = [array[swapIndex], array[index]];
  }
  return array;
};

const getBankQuestion = ({ selectedLevel, selectedTopics, recentSignatures }) => {
  const topics = Array.isArray(selectedTopics) && selectedTopics.length
    ? new Set(selectedTopics)
    : null;

  const pool = questionBank.filter((item) => {
    if (!item) return false;
    if (selectedLevel && item.difficulty !== selectedLevel) return false;
    if (topics && !topics.has(item.topic)) return false;
    return true;
  });

  if (!pool.length) {
    return null;
  }

  let filtered = pool.filter((item) => {
    const signature = normalizeQuestionSignature(item.question);
    return !signature || !recentSignatures.has(signature);
  });

  if (!filtered.length) {
    filtered = pool;
  }

  const picked = filtered[Math.floor(Math.random() * filtered.length)];
  return picked ? { ...picked } : null;
};

const storeQuestion = (questionId, question) => {
  questionStore.set(questionId, { ...question, createdAt: Date.now() });
  questionOrder.push(questionId);
  if (questionOrder.length > MAX_STORED_QUESTIONS) {
    const oldest = questionOrder.shift();
    if (oldest) {
      questionStore.delete(oldest);
    }
  }
};

app.use(cors());
app.use(express.json({ limit: "1mb" }));

if (hasClientBuild) {
  app.use(express.static(clientDistPath));
}

app.get("/api/health", (req, res) => {
  res.json({ ok: true, timestamp: new Date().toISOString() });
});

app.post("/api/question", async (req, res) => {
  try {
    const payload = req.body || {};
    const recentQuestions = Array.isArray(payload.recentQuestions) ? payload.recentQuestions : [];
    const recentSignatures = new Set(
      recentQuestions.map(normalizeQuestionSignature).filter(Boolean)
    );
    const question = getBankQuestion({
      selectedLevel: payload.selectedLevel,
      selectedTopics: payload.selectedTopics,
      recentSignatures
    });

    if (!question) {
      res.status(500).json({ error: "No matching question found in the local bank." });
      return;
    }

    if (question?.choices && question.choices.length > 1) {
      question.choices = shuffleArray(question.choices);
    }

    const modelUsed = "local-question-bank";
    question._meta = { ...(question._meta || {}), model: modelUsed };

    const questionId = crypto.randomUUID();
    storeQuestion(questionId, question);

    const { correctAnswer, reinforcementAnswer, _meta, ...safeQuestion } = question;

    res.json({ questionId, modelUsed, ...safeQuestion });
  } catch (error) {
    res.status(500).json({ error: "Failed to generate question", details: error.message });
  }
});

app.post("/api/grade", async (req, res) => {
  try {
    const payload = req.body || {};
    const questionId = payload.questionId;
    if (!questionId) {
      res.status(400).json({ error: "Missing questionId" });
      return;
    }

    const stored = questionStore.get(questionId);
    if (!stored) {
      res.status(404).json({ error: "Question expired. Please request a new one." });
      return;
    }

    const isReinforcement = Boolean(payload.reinforcement);
    const questionType = stored.questionType;
    const correctAnswer = stored.correctAnswer;

    if (questionType === "mcq" || questionType === "multi_select") {
      const isCorrect = gradeSelection({
        questionType,
        correctAnswer,
        userAnswer: payload.userAnswer
      });

      res.json({
        isCorrect,
        correctAnswer,
        explanation: stored.explanation || "",
        briefFeedback: isCorrect ? "Correct." : "Not quite.",
        modelUsed: "local"
      });
      return;
    }

    res.status(400).json({ error: "Unsupported question type for local grading." });
  } catch (error) {
    res.status(500).json({ error: "Failed to grade answer", details: error.message });
  }
});

app.post("/api/popup", async (req, res) => {
  try {
    res.json({ popup: getRandomPopup() });
  } catch (error) {
    res.status(500).json({ error: "Failed to generate popup", details: error.message });
  }
});

app.post("/api/ai-test", async (req, res) => {
  try {
    const question = getBankQuestion({
      selectedLevel: "Beginner",
      selectedTopics: ["Subnetting"],
      recentSignatures: new Set()
    });
    const modelUsed = "local-question-bank";

    if (!question) {
      res.status(500).json({ ok: false, error: "No local questions available." });
      return;
    }
    res.json({
      ok: true,
      message: `Local question bank active. Sample ${question.questionType} question on ${question.topic}.`,
      sampleQuestion: question.question,
      modelUsed
    });
  } catch (error) {
    res.status(500).json({ ok: false, error: error.message });
  }
});

if (hasClientBuild) {
  app.get("*", (req, res) => {
    res.sendFile(clientIndexPath);
  });
}

app.listen(port, () => {
  console.log(`NetTrainer API running on http://localhost:${port}`);
});
