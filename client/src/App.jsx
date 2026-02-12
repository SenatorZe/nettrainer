import React, { useEffect, useRef, useState } from "react";
import Dashboard from "./components/Dashboard.jsx";
import TopBar from "./components/TopBar.jsx";
import QuestionCard from "./components/QuestionCard.jsx";
import FeedbackPanel from "./components/FeedbackPanel.jsx";
import ReviewScreen from "./components/ReviewScreen.jsx";
import { requestAiTest, requestGrade, requestPopup, requestQuestion } from "./utils/api.js";
import { computeAnalytics, computeTopicStats, getWeakTopics, saveSession } from "./utils/session.js";

const QUESTION_TYPES_ALL = [
  "mcq",
  "multi_select",
  "short_answer",
  "scenario",
  "output_interpretation"
];

const TIME_LIMITS = {
  Beginner: 60,
  Intermediate: 50,
  Advanced: 45,
  Expert: 40
};

function buildAdaptiveHint({ streak, missStreak, weakTopics }) {
  const hints = [];
  if (streak >= 2) {
    hints.push("User has a 2+ correct streak. Increase difficulty within level.");
  }
  if (missStreak >= 2) {
    hints.push("User missed 2+ in a row. Simplify or choose easier subtopic.");
  }
  if (weakTopics.length) {
    hints.push(`Focus more on weak topics: ${weakTopics.join(", ")}.`);
  }
  return hints.join(" ");
}

function normalizeAnswer(value) {
  if (Array.isArray(value)) {
    return value;
  }
  return String(value || "").trim();
}

function createHistoryEntry({
  question,
  correctAnswer,
  userAnswer,
  isCorrect,
  explanation,
  timeTaken
}) {
  return {
    id: crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`,
    topic: question.topic,
    difficulty: question.difficulty,
    question: question.question,
    correctAnswer,
    userAnswer,
    isCorrect,
    explanation,
    timeTaken,
    timestamp: new Date().toISOString(),
    memoryTip: question.memoryTip,
    commonMistakes: question.commonMistakes
  };
}

export default function App() {
  const [selectedLevel, setSelectedLevel] = useState("Beginner");
  const [selectedTopics, setSelectedTopics] = useState(["Subnetting", "VLANs"]);
  const [adaptiveOn, setAdaptiveOn] = useState(true);
  const [timedOn, setTimedOn] = useState(false);
  const [mixedTypesOn, setMixedTypesOn] = useState(true);
  const [questionType, setQuestionType] = useState("mcq");
  const [certPath, setCertPath] = useState("CCNA");
  const [vendorBias, setVendorBias] = useState("Cisco focused");

  const [view, setView] = useState("dashboard");
  const [currentQuestion, setCurrentQuestion] = useState(null);
  const [answer, setAnswer] = useState("");
  const [feedback, setFeedback] = useState(null);
  const [popup, setPopup] = useState("");
  const [lives, setLives] = useState(3);
  const [score, setScore] = useState(0);
  const [xp, setXp] = useState(0);
  const [streak, setStreak] = useState(0);
  const [missStreak, setMissStreak] = useState(0);
  const [correctCount, setCorrectCount] = useState(0);
  const [questionHistory, setQuestionHistory] = useState([]);
  const [failedQuestions, setFailedQuestions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [bossPending, setBossPending] = useState(false);
  const [isReinforcement, setIsReinforcement] = useState(false);
  const [pendingNext, setPendingNext] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [timeRemaining, setTimeRemaining] = useState(0);
  const [retryMode, setRetryMode] = useState(false);
  const [retryTopics, setRetryTopics] = useState([]);
  const [aiStatus, setAiStatus] = useState(null);
  const [aiTesting, setAiTesting] = useState(false);
  const [activeModel, setActiveModel] = useState("unknown");
  const [showSplash, setShowSplash] = useState(true);

  const timerRef = useRef(null);
  const timeoutFiredRef = useRef(false);
  const aiRequestTimesRef = useRef([]);

  useEffect(() => {
    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const duration = prefersReduced ? 0 : 5000;
    const timeout = setTimeout(() => setShowSplash(false), duration);
    return () => clearTimeout(timeout);
  }, []);

  const RATE_LIMIT_ENABLED = false;
  const AI_RATE_LIMIT = {
    windowMs: 60 * 1000,
    max: 12
  };

  const checkAiRateLimit = () => {
    if (!RATE_LIMIT_ENABLED) {
      return { allowed: true, retryIn: 0 };
    }
    const now = Date.now();
    const windowStart = now - AI_RATE_LIMIT.windowMs;
    const recent = aiRequestTimesRef.current.filter((time) => time > windowStart);
    aiRequestTimesRef.current = recent;
    if (recent.length >= AI_RATE_LIMIT.max) {
      const retryInMs = recent[0] + AI_RATE_LIMIT.windowMs - now;
      return { allowed: false, retryIn: Math.max(1, Math.ceil(retryInMs / 1000)) };
    }
    aiRequestTimesRef.current = [...recent, now];
    return { allowed: true, retryIn: 0 };
  };

  const FORCE_MCQ = true;
  const questionTypesAllowed = FORCE_MCQ ? ["mcq"] : mixedTypesOn ? QUESTION_TYPES_ALL : [questionType];
  const canStart = selectedTopics.length > 0;

  const stopTimer = () => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    setTimeRemaining(0);
    timeoutFiredRef.current = false;
  };

  const startTimer = (limit) => {
    if (!timedOn) {
      return;
    }
    stopTimer();
    setTimeRemaining(limit);
    timerRef.current = setInterval(() => {
      setTimeRemaining((prev) => {
        if (prev <= 1) {
          clearInterval(timerRef.current);
          timerRef.current = null;
          if (!timeoutFiredRef.current) {
            timeoutFiredRef.current = true;
            handleSubmit({ timedOut: true });
          }
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
  };

  const buildRequestPayload = ({
    history,
    nextStreak,
    nextMissStreak,
    bossMode,
    overrideTopics
  }) => {
    const topicStats = computeTopicStats(history);
    const weakTopics = getWeakTopics(topicStats);
    const recentQuestions = history.slice(-5).map((entry) => entry.question);
    const adaptiveHint = adaptiveOn
      ? buildAdaptiveHint({
          streak: nextStreak,
          missStreak: nextMissStreak,
          weakTopics
        })
      : "Adaptive mode is off.";

    const recentPerformance = history.slice(-5).map((entry) => ({
      topic: entry.topic,
      isCorrect: entry.isCorrect
    }));

    return {
      selectedLevel,
      selectedTopics: overrideTopics.length ? overrideTopics : selectedTopics,
      certPath,
      vendorBias,
      adaptiveDifficultyHint: adaptiveHint,
      questionTypes: questionTypesAllowed,
      bossMode,
      recentPerformance,
      weakTopics,
      recentQuestions
    };
  };

  const requestNextQuestion = async ({
    history = questionHistory,
    nextStreak = streak,
    nextMissStreak = missStreak,
    bossMode = bossPending,
    overrideTopics = []
  } = {}) => {
    const limit = checkAiRateLimit();
    if (!limit.allowed) {
      setFeedback({
        isCorrect: false,
        explanation: `Rate limit protection is on. Wait ${limit.retryIn}s before requesting another question.`,
        briefFeedback: "Slow down",
        learnMore: { gradingRubric: "Local throttle to avoid API rate limits." }
      });
      return;
    }

    setLoading(true);
    setFeedback(null);
    setAnswer("");
    setIsReinforcement(false);

    try {
      const payload = buildRequestPayload({
        history,
        nextStreak,
        nextMissStreak,
        bossMode,
        overrideTopics
      });
      const question = await requestQuestion(payload);
      setActiveModel(question.modelUsed || "unknown");
      const needsChoices =
        question.questionType === "mcq" || question.questionType === "multi_select";
      const normalizedQuestion = needsChoices && (!question.choices || question.choices.length < 2)
        ? { ...question, questionType: "short_answer", choices: [] }
        : question;
      const questionWithMeta = { ...normalizedQuestion, isBoss: bossMode, startTime: Date.now() };
      setCurrentQuestion(questionWithMeta);
      setPendingNext(null);
      if (timedOn) {
        startTimer(TIME_LIMITS[selectedLevel] || 60);
      }
    } catch (error) {
      setFeedback({
        isCorrect: false,
        explanation: "We could not load a new question. Check the API and try again.",
        briefFeedback: "Error",
        learnMore: { gradingRubric: "API call failed." }
      });
    } finally {
      setLoading(false);
    }
  };

  const startSession = ({ retry = false, topics = [] } = {}) => {
    setView("playing");
    setRetryMode(retry);
    setRetryTopics(topics);
    setLives(3);
    setScore(0);
    setXp(0);
    setStreak(0);
    setMissStreak(0);
    setCorrectCount(0);
    setBossPending(false);
    setQuestionHistory([]);
    setFailedQuestions([]);
    setFeedback(null);
    setPopup("");
    setCurrentQuestion(null);
    setAnswer("");
    setIsReinforcement(false);
    setPendingNext(null);
    setAnalytics(null);
    setActiveModel("unknown");
    stopTimer();

    requestNextQuestion({
      history: [],
      nextStreak: 0,
      nextMissStreak: 0,
      bossMode: false,
      overrideTopics: topics
    });
  };

  const endSession = (history, xpEarned) => {
    stopTimer();
    const summary = computeAnalytics(history, xpEarned);
    setAnalytics(summary);

    const record = {
      id: crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`,
      date: new Date().toISOString(),
      selectedLevel,
      selectedTopics: retryMode ? retryTopics : selectedTopics,
      certPath,
      vendorBias,
      history,
      summary,
      xp: xpEarned,
      score
    };

    saveSession(record);
    setView("review");
  };

  const queuePopup = async (topic) => {
    try {
      const result = await requestPopup({ topic, level: selectedLevel });
      setPopup(result.popup);
      setTimeout(() => setPopup(""), 2600);
    } catch (error) {
      setPopup("Change request rejected.");
      setTimeout(() => setPopup(""), 2600);
    }
  };

  const handleSubmit = async ({ timedOut = false } = {}) => {
    if (loading || !currentQuestion) {
      return;
    }

    const normalizedAnswer = timedOut
      ? Array.isArray(answer)
        ? []
        : ""
      : normalizeAnswer(answer);
    if (!timedOut) {
      const empty = Array.isArray(normalizedAnswer)
        ? normalizedAnswer.length === 0
        : !normalizedAnswer;
      if (empty) {
        return;
      }
    }

    const timeLeftSnapshot = timeRemaining;
    setLoading(true);
    stopTimer();

    const timeTaken = currentQuestion && currentQuestion.startTime
      ? Number(((Date.now() - currentQuestion.startTime) / 1000).toFixed(1))
      : 0;

    let grade;
    try {
      grade = await requestGrade({
        questionId: currentQuestion.questionId,
        userAnswer: normalizedAnswer,
        reinforcement: isReinforcement
      });
    } catch (error) {
      setFeedback({
        isCorrect: false,
        explanation: "We could not grade the answer. Please try again.",
        briefFeedback: "Error",
        learnMore: { gradingRubric: "API call failed." }
      });
      setLoading(false);
      return;
    }

    const isCorrect = grade.isCorrect;
    const explanation = grade.explanation || currentQuestion.explanation;
    const briefFeedback = grade.briefFeedback || (isCorrect ? "Well done." : "Review the concept.");

    if (isReinforcement) {
      setFeedback({
        isCorrect,
        explanation,
        briefFeedback,
        learnMore: {
          memoryTip: currentQuestion.memoryTip,
          gradingRubric: currentQuestion.gradingRubric,
          commonMistakes: currentQuestion.commonMistakes
        }
      });
      setIsReinforcement(false);
      setPendingNext({
        history: questionHistory,
        nextStreak: streak,
        nextMissStreak: missStreak,
        bossMode: bossPending
      });
      setLoading(false);
      return;
    }

    const entry = createHistoryEntry({
      question: currentQuestion,
      correctAnswer: grade.correctAnswer,
      userAnswer: normalizedAnswer,
      isCorrect,
      explanation,
      timeTaken
    });

    const updatedHistory = [...questionHistory, entry];
    setQuestionHistory(updatedHistory);

    if (isCorrect) {
      const nextStreak = streak + 1;
      const nextCorrectCount = correctCount + 1;
      const fastBonus = timedOn && timeLeftSnapshot > (TIME_LIMITS[selectedLevel] || 60) * 0.5 ? 5
        : timedOn && timeLeftSnapshot > (TIME_LIMITS[selectedLevel] || 60) * 0.25 ? 2
        : 0;
      const streakBonus = nextStreak % 3 === 0 ? 5 : 0;
      const bossBonus = currentQuestion.isBoss ? 25 : 0;
      const xpGain = 10 + fastBonus + streakBonus + bossBonus;

      setScore((prev) => prev + 1);
      setXp((prev) => prev + xpGain);
      setStreak(nextStreak);
      setMissStreak(0);
      setCorrectCount(nextCorrectCount);
      setBossPending(nextCorrectCount % 10 === 0);

      setFeedback({
        isCorrect: true,
        explanation,
        briefFeedback,
        learnMore: {
          memoryTip: currentQuestion.memoryTip,
          gradingRubric: currentQuestion.gradingRubric,
          commonMistakes: currentQuestion.commonMistakes
        }
      });

      setPendingNext({
        history: updatedHistory,
        nextStreak,
        nextMissStreak: 0,
        bossMode: nextCorrectCount % 10 === 0
      });
    } else {
      const nextLives = lives - 1;
      const nextMissStreak = missStreak + 1;

      setLives(nextLives);
      setStreak(0);
      setMissStreak(nextMissStreak);
      setBossPending(false);
      setFailedQuestions((prev) => [...prev, entry]);

      if (nextLives <= 0) {
        setLoading(false);
        endSession(updatedHistory, xp);
        return;
      }

      await queuePopup(currentQuestion.topic);

      setFeedback({
        isCorrect: false,
        explanation,
        briefFeedback,
        learnMore: {
          memoryTip: currentQuestion.memoryTip,
          gradingRubric: currentQuestion.gradingRubric,
          commonMistakes: currentQuestion.commonMistakes
        }
      });

      setIsReinforcement(true);
      setCurrentQuestion({
        ...currentQuestion,
        startTime: Date.now()
      });
      setAnswer("");
      setPendingNext({
        history: updatedHistory,
        nextStreak: 0,
        nextMissStreak,
        bossMode: false
      });
    }

    setLoading(false);
  };

  const handleNextQuestion = () => {
    const next = pendingNext || {};
    const overrideTopics = retryMode ? retryTopics : [];
    requestNextQuestion({
      history: next.history || questionHistory,
      nextStreak: next.nextStreak ?? streak,
      nextMissStreak: next.nextMissStreak ?? missStreak,
      bossMode: next.bossMode ?? bossPending,
      overrideTopics
    });
  };

  const handleRetry = () => {
    const topics = [...new Set(failedQuestions.map((entry) => entry.topic))];
    if (topics.length === 0) {
      startSession();
      return;
    }
    startSession({ retry: true, topics });
  };

  const handleNewSession = () => {
    setView("dashboard");
    setPopup("");
    setFeedback(null);
    setCurrentQuestion(null);
    setRetryMode(false);
    setRetryTopics([]);
    stopTimer();
  };

  const handleAiTest = async () => {
    const limit = checkAiRateLimit();
    if (!limit.allowed) {
      setAiStatus({
        ok: false,
        message: `Please wait ${limit.retryIn}s before testing again.`
      });
      return;
    }
    setAiTesting(true);
    setAiStatus(null);
    try {
      const result = await requestAiTest();
      setAiStatus({
        ok: true,
        message: result.message || "AI connected."
      });
    } catch (error) {
      let message = "AI connection failed. Check your API key.";
      if (error?.message) {
        try {
          const parsed = JSON.parse(error.message);
          message = parsed.details
            ? `${parsed.error}: ${parsed.details}`
            : parsed.error || error.message;
        } catch {
          message = error.message;
        }
      }
      setAiStatus({
        ok: false,
        message
      });
    } finally {
      setAiTesting(false);
    }
  };

  const answerEmpty = !currentQuestion
    ? true
    : Array.isArray(answer)
      ? answer.length === 0
      : !String(answer || "").trim();

  return (
    <div className={view === "dashboard" ? "dashboard" : view === "review" ? "review" : "session"}>
      {showSplash && (
        <div className="splash" role="presentation" aria-hidden="true">
          <div className="splash-content">
            <svg
              className="splash-illustration"
              viewBox="0 0 520 360"
              role="img"
              aria-label="Developer at a desk with coffee"
            >
              <defs>
                <linearGradient id="deskGlow" x1="0" y1="0" x2="1" y2="1">
                  <stop offset="0%" stopColor="#5b21b6" />
                  <stop offset="100%" stopColor="#312e81" />
                </linearGradient>
                <linearGradient id="screenGlow" x1="0" y1="0" x2="1" y2="1">
                  <stop offset="0%" stopColor="#c4b5fd" />
                  <stop offset="100%" stopColor="#60a5fa" />
                </linearGradient>
              </defs>

              <rect x="0" y="260" width="520" height="90" rx="18" fill="#0f0a1f" />
              <rect x="40" y="250" width="440" height="80" rx="18" fill="url(#deskGlow)" opacity="0.4" />

              <rect x="190" y="110" width="180" height="120" rx="16" fill="#0b0a1a" />
              <rect x="205" y="125" width="150" height="90" rx="10" fill="url(#screenGlow)" opacity="0.9" />
              <rect x="250" y="230" width="60" height="16" rx="8" fill="#1f2937" />
              <rect x="230" y="246" width="100" height="14" rx="7" fill="#111827" />

              <rect x="112" y="150" width="70" height="92" rx="16" fill="#1f2937" />
              <rect x="130" y="180" width="36" height="36" rx="18" fill="#2dd4bf" opacity="0.8" />
              <rect x="120" y="110" width="64" height="60" rx="26" fill="#f8fafc" />
              <rect x="140" y="130" width="28" height="22" rx="8" fill="#0f172a" />
              <rect x="90" y="210" width="120" height="28" rx="14" fill="#0f172a" />

              <rect x="360" y="210" width="48" height="38" rx="10" fill="#f8fafc" />
              <rect x="400" y="216" width="18" height="26" rx="10" fill="none" stroke="#f8fafc" strokeWidth="5" />
              <rect x="370" y="200" width="28" height="10" rx="5" fill="#f472b6" opacity="0.7" />

              <rect x="70" y="270" width="380" height="18" rx="9" fill="#0b0614" opacity="0.8" />
              <rect x="70" y="296" width="220" height="10" rx="5" fill="#1f2937" opacity="0.8" />
            </svg>

            <div className="splash-text">
              <span className="splash-title">NetTrainer</span>
              <span className="splash-subtitle">Warming up the lab...</span>
            </div>

            <div className="loading-track">
              {Array.from({ length: 10 }).map((_, index) => (
                <span
                  // eslint-disable-next-line react/no-array-index-key
                  key={index}
                  className="loading-segment"
                  style={{ "--delay": `${index * 0.2}s` }}
                />
              ))}
            </div>
          </div>
        </div>
      )}
      {popup && <div className="popup">{popup}</div>}

      {view === "dashboard" && (
        <Dashboard
          selectedLevel={selectedLevel}
          setSelectedLevel={setSelectedLevel}
          selectedTopics={selectedTopics}
          toggleTopic={(topic) => {
            setSelectedTopics((prev) =>
              prev.includes(topic) ? prev.filter((item) => item !== topic) : [...prev, topic]
            );
          }}
          adaptiveOn={adaptiveOn}
          setAdaptiveOn={setAdaptiveOn}
          timedOn={timedOn}
          setTimedOn={setTimedOn}
          mixedTypesOn={mixedTypesOn}
          setMixedTypesOn={setMixedTypesOn}
          questionType={questionType}
          setQuestionType={setQuestionType}
          certPath={certPath}
          setCertPath={setCertPath}
          vendorBias={vendorBias}
          setVendorBias={setVendorBias}
          forceMCQ={FORCE_MCQ}
          aiStatus={aiStatus}
          aiTesting={aiTesting}
          onAiTest={handleAiTest}
          onStart={() => startSession()}
          canStart={canStart}
        />
      )}

      {view === "playing" && (
        <>
          <TopBar
            level={selectedLevel}
            lives={lives}
            score={score}
            xp={xp}
            streak={streak}
            bossMode={currentQuestion?.isBoss}
            timedMode={timedOn && !isReinforcement}
            timeRemaining={timeRemaining}
            model={activeModel}
          />
          <div className="session-layout">
            <QuestionCard
              key={currentQuestion?.questionId || "question-card"}
              question={currentQuestion}
              answer={answer}
              setAnswer={setAnswer}
              onSubmit={() => handleSubmit()}
              isReinforcement={isReinforcement}
              disabled={loading || answerEmpty}
            />
            <FeedbackPanel feedback={feedback} />
            {feedback && (
              <button className="secondary" type="button" onClick={handleNextQuestion}>
                Next Question
              </button>
            )}
          </div>
        </>
      )}

      {view === "review" && analytics && (
        <ReviewScreen
          analytics={analytics}
          failedQuestions={failedQuestions}
          onRetry={handleRetry}
          onNewSession={handleNewSession}
        />
      )}
    </div>
  );
}
