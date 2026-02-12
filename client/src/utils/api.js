const API_BASE_URL = import.meta.env.VITE_API_BASE_URL
  ? import.meta.env.VITE_API_BASE_URL
  : import.meta.env.MODE === "development"
    ? "http://localhost:3001"
    : "";

async function postJson(path, payload) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });

  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || `Request failed: ${response.status}`);
  }

  return response.json();
}

export function requestQuestion(payload) {
  return postJson("/api/question", payload);
}

export function requestGrade(payload) {
  return postJson("/api/grade", payload);
}

export function requestPopup(payload) {
  return postJson("/api/popup", payload);
}

export function requestAiTest() {
  return postJson("/api/ai-test", {});
}
