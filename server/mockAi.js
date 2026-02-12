const SAMPLE_TOPICS = [
  "Subnetting",
  "VLANs",
  "OSPF",
  "BGP",
  "RIP",
  "Switching and STP",
  "NAT",
  "ACLs",
  "DNS",
  "DHCP",
  "VPN",
  "Network security basics",
  "Wireshark and packet analysis",
  "Troubleshooting"
];

function pickTopic(selectedTopics = []) {
  if (selectedTopics.length) {
    return selectedTopics[Math.floor(Math.random() * selectedTopics.length)];
  }
  return SAMPLE_TOPICS[Math.floor(Math.random() * SAMPLE_TOPICS.length)];
}

export function mockQuestion({ selectedLevel, selectedTopics, questionTypes, bossMode }) {
  const topic = pickTopic(selectedTopics);
  const questionType = bossMode ? "scenario" : (questionTypes[0] || "mcq");

  const base = {
    topic,
    difficulty: bossMode ? "Boss" : selectedLevel,
    questionType,
    question:
      topic === "Subnetting"
        ? "What is the usable host range for 192.168.10.64/26?"
        : "Which statement about VLANs is correct?",
    choices:
      questionType === "mcq"
        ? [
            "A VLAN is a Layer 2 broadcast domain",
            "A VLAN is a Layer 3 routing protocol",
            "A VLAN replaces spanning tree",
            "A VLAN is only used on routers"
          ]
        : [],
    correctAnswer:
      topic === "Subnetting"
        ? "192.168.10.65 - 192.168.10.126"
        : "A VLAN is a Layer 2 broadcast domain",
    explanation:
      "VLANs segment Layer 2 broadcast domains. Subnetting defines usable host ranges based on the mask.",
    gradingRubric:
      "Answer must match the correct statement or valid host range. Minor formatting differences are acceptable.",
    reinforcementQuestion:
      "In one sentence, why do engineers use VLANs in campus networks?",
    reinforcementAnswer:
      "To segment broadcast domains and improve security and manageability.",
    memoryTip: "VLAN = Virtual LAN, same switch, separate broadcast domain.",
    commonMistakes: [
      "Confusing VLANs with routing protocols",
      "Using network/broadcast addresses as usable hosts"
    ]
  };

  return base;
}

export function mockGrade({ correctAnswer, userAnswer }) {
  const normalize = (value) =>
    String(value || "")
      .toLowerCase()
      .replace(/\s+/g, " ")
      .trim();

  const isCorrect = normalize(userAnswer) === normalize(correctAnswer);

  return {
    isCorrect,
    correctAnswer,
    explanation: isCorrect
      ? "Nice work. Your answer matches the expected networking concept."
      : "Review the key concept and align your answer with the rubric.",
    briefFeedback: isCorrect ? "Correct." : "Not quite."
  };
}

export function mockPopup() {
  const options = [
    "Change request rejected.",
    "Your manager is angry.",
    "Core switch is judging you.",
    "CAB says no on Friday.",
    "The VLANs are laughing." 
  ];
  return { popup: options[Math.floor(Math.random() * options.length)] };
}
