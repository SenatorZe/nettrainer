export function computeTopicStats(history) {
  const stats = {};
  history.forEach((entry) => {
    if (!stats[entry.topic]) {
      stats[entry.topic] = { correct: 0, total: 0 };
    }
    stats[entry.topic].total += 1;
    if (entry.isCorrect) {
      stats[entry.topic].correct += 1;
    }
  });
  return stats;
}

export function getWeakTopics(stats, limit = 3) {
  return Object.entries(stats)
    .map(([topic, value]) => ({
      topic,
      accuracy: value.total ? value.correct / value.total : 0
    }))
    .sort((a, b) => a.accuracy - b.accuracy)
    .slice(0, limit)
    .map((item) => item.topic);
}

export function getStrongTopics(stats, limit = 3) {
  return Object.entries(stats)
    .map(([topic, value]) => ({
      topic,
      accuracy: value.total ? value.correct / value.total : 0
    }))
    .sort((a, b) => b.accuracy - a.accuracy)
    .slice(0, limit)
    .map((item) => item.topic);
}

export function computeLongestStreak(history) {
  let longest = 0;
  let current = 0;
  history.forEach((entry) => {
    if (entry.isCorrect) {
      current += 1;
      longest = Math.max(longest, current);
    } else {
      current = 0;
    }
  });
  return longest;
}

export function computeAnalytics(history, xpEarned) {
  const total = history.length;
  const correct = history.filter((entry) => entry.isCorrect).length;
  const accuracy = total ? Math.round((correct / total) * 100) : 0;
  const averageResponseTime = total
    ? Number((history.reduce((sum, entry) => sum + entry.timeTaken, 0) / total).toFixed(1))
    : 0;

  const topicStats = computeTopicStats(history);

  return {
    accuracy,
    averageResponseTime,
    strongestTopics: getStrongTopics(topicStats, 3),
    weakestTopics: getWeakTopics(topicStats, 3),
    longestStreak: computeLongestStreak(history),
    xpEarned
  };
}

export function loadSessions() {
  try {
    const raw = localStorage.getItem("nettrainer_sessions");
    return raw ? JSON.parse(raw) : [];
  } catch (error) {
    return [];
  }
}

export function saveSession(record) {
  const sessions = loadSessions();
  const updated = [record, ...sessions].slice(0, 20);
  localStorage.setItem("nettrainer_sessions", JSON.stringify(updated));
  return updated;
}
