import { useEffect, useMemo, useState } from "react";
import { GamePageShell } from "../../../layout/GamePageShell";
import { useAuth } from "../../../../../app/AuthContext";
import { PrimaryButton } from "../../../../../components/common/PrimaryButton";
import {
  answerQuizzoQuestion,
  createQuizzoSession,
  fetchQuizzoConfig,
} from "../../../../../services/quizzo";

const DIFFICULTY_LABELS = {
  1: "easy",
  2: "medium",
  3: "hard",
};

export function QuizzoPage() {
  const { session } = useAuth();
  const [config, setConfig] = useState(null);
  const [topic, setTopic] = useState("");
  const [difficultyValue, setDifficultyValue] = useState(2);
  const [mode, setMode] = useState("Text");
  const [quiz, setQuiz] = useState(null);
  const [selectedOptionId, setSelectedOptionId] = useState("");
  const [feedback, setFeedback] = useState(null);
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    async function loadConfig() {
      try {
        const payload = await fetchQuizzoConfig(session.accessToken);
        setConfig(payload);
        setTopic(payload.suggested_topics[0]?.title ?? "");
        setMode(payload.modes[0] ?? "Text");
        setStatus("ready");
      } catch (requestError) {
        setError(requestError.message);
        setStatus("error");
      }
    }

    loadConfig();
  }, [session.accessToken]);

  const difficulty = useMemo(() => DIFFICULTY_LABELS[difficultyValue], [difficultyValue]);

  async function handleStartQuiz(nextTopic = topic) {
    setError("");
    setFeedback(null);
    setSelectedOptionId("");
    setIsSubmitting(true);

    try {
      const payload = await createQuizzoSession(session.accessToken, {
        topic: nextTopic,
        difficulty,
        mode,
      });
      setQuiz(payload);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleSubmitAnswer() {
    if (!selectedOptionId || !quiz?.current_question) {
      return;
    }

    setError("");
    setIsSubmitting(true);

    try {
      const payload = await answerQuizzoQuestion(
        session.accessToken,
        quiz.session_id,
        selectedOptionId,
      );
      setFeedback(payload);
      setQuiz((currentQuiz) => ({
        ...currentQuiz,
        score: payload.score,
        completed: payload.completed,
        current_question: payload.current_question,
      }));
      setSelectedOptionId("");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  function handleNextQuestion() {
    setFeedback(null);
  }

  function handleChooseAnotherTopic() {
    setQuiz(null);
    setFeedback(null);
    setError("");
    setSelectedOptionId("");
  }

  function handleStopQuiz() {
    handleChooseAnotherTopic();
  }

  return (
    <GamePageShell
      eyebrow="Quiz Game"
      title="Quizzo"
      description="An LLM-powered quiz space for topic-based questions, audio prompts, and player answers."
      modes={[]}
    >
      <div className="quizzo-panel">
        {status === "loading" ? <div className="status-card">Getting Quizzo ready for you...</div> : null}
        {status === "error" ? <div className="status-card status-card--error">{error}</div> : null}

        {status === "ready" && !quiz ? (
          <div className="quizzo-setup">
            <section className="info-card">
              <h2>Choose a topic</h2>
              <div className="topic-chip-row">
                {config?.suggested_topics.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    className={`topic-chip ${topic === item.title ? "topic-chip--active" : ""}`}
                    onClick={() => setTopic(item.title)}
                  >
                    <span>{item.title}</span>
                    <small>{item.summary}</small>
                  </button>
                ))}
              </div>
            </section>

            <section className="info-card">
              <label className="field">
                <span className="field__label">Or enter your own topic</span>
                <input
                  className="field__input"
                  value={topic}
                  onChange={(event) => setTopic(event.target.value)}
                  placeholder="Example: Underwater robots"
                />
              </label>

              <label className="field">
                <span className="field__label">Difficulty: {difficulty}</span>
                <input
                  type="range"
                  min="1"
                  max="3"
                  step="1"
                  value={difficultyValue}
                  onChange={(event) => setDifficultyValue(Number(event.target.value))}
                />
              </label>

              <label className="field">
                <span className="field__label">Play mode</span>
                <select
                  className="field__input"
                  value={mode}
                  onChange={(event) => setMode(event.target.value)}
                >
                  {config?.modes.map((item) => (
                    <option key={item} value={item}>
                      {item}
                    </option>
                  ))}
                </select>
              </label>

              {error ? <div className="status-card status-card--error">{error}</div> : null}

              <PrimaryButton
                type="button"
                onClick={() => handleStartQuiz()}
                disabled={isSubmitting || !topic.trim()}
              >
                {isSubmitting ? "Getting your quiz ready..." : "Start 5-Question Quiz"}
              </PrimaryButton>
            </section>
          </div>
        ) : null}

        {quiz && quiz.current_question && !feedback ? (
          <div className="quizzo-question-card">
            <div className="quizzo-question-card__top">
              <div>
                <p className="placeholder-panel__eyebrow">
                  Question {quiz.current_question.index} of {quiz.current_question.total}
                </p>
                <h2>{quiz.topic}</h2>
              </div>
              <div className="quizzo-score">Score: {quiz.score}</div>
            </div>

            <p className="quizzo-question">{quiz.current_question.prompt}</p>

            <div className="quizzo-options">
              {quiz.current_question.options.map((option) => (
                <label
                  key={option.id}
                  className={`quizzo-option ${selectedOptionId === option.id ? "quizzo-option--selected" : ""}`}
                >
                  <input
                    type="radio"
                    name="quizzo-answer"
                    value={option.id}
                    checked={selectedOptionId === option.id}
                    onChange={() => setSelectedOptionId(option.id)}
                  />
                  <span>{option.text}</span>
                </label>
              ))}
            </div>

            {error ? <div className="status-card status-card--error">{error}</div> : null}

            <div className="quizzo-actions quizzo-actions--question">
              <PrimaryButton
                type="button"
                variant="success"
                onClick={handleSubmitAnswer}
                disabled={isSubmitting || !selectedOptionId}
              >
                {isSubmitting ? "Checking your answer..." : "Submit Answer"}
              </PrimaryButton>
              <PrimaryButton type="button" variant="ghost" onClick={handleStopQuiz}>
                Close Quiz
              </PrimaryButton>
            </div>
          </div>
        ) : null}

        {quiz && feedback && !feedback.completed ? (
          <div className="quizzo-feedback-card">
            <h2>{feedback.correct ? "You got it!" : "Nice try, let's look at it together"}</h2>
            <p>{feedback.explanation}</p>
            <p className="quizzo-score">Score: {feedback.score}</p>
            <div className="quizzo-actions">
              <PrimaryButton type="button" onClick={handleNextQuestion}>
                Let's Try the Next Question
              </PrimaryButton>
              <PrimaryButton type="button" variant="ghost" onClick={handleStopQuiz}>
                Close Quiz
              </PrimaryButton>
            </div>
          </div>
        ) : null}

        {quiz && feedback?.completed ? (
          <div className="quizzo-feedback-card">
            <h2>Wonderful work</h2>
            <p>
              You scored {feedback.score} out of 5 on <strong>{quiz.topic}</strong>.
            </p>
            <p>{feedback.explanation}</p>
            <label className="field">
              <span className="field__label">Try again difficulty: {difficulty}</span>
              <input
                type="range"
                min="1"
                max="3"
                step="1"
                value={difficultyValue}
                onChange={(event) => setDifficultyValue(Number(event.target.value))}
              />
            </label>
            <div className="quizzo-actions">
              <PrimaryButton
                type="button"
                onClick={() => handleStartQuiz(quiz.topic)}
                disabled={isSubmitting}
              >
                Try This Topic Again
              </PrimaryButton>
              <PrimaryButton type="button" variant="ghost" onClick={handleChooseAnotherTopic}>
                Pick a New Topic
              </PrimaryButton>
            </div>
          </div>
        ) : null}
      </div>
    </GamePageShell>
  );
}
