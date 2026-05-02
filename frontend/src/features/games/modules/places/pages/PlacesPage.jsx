import { useEffect, useState } from "react";
import { GamePageShell } from "../../../layout/GamePageShell";
import { useAuth } from "../../../../../app/AuthContext";
import { PrimaryButton } from "../../../../../components/common/PrimaryButton";
import {
  createPlacesSession,
  fetchPlacesConfig,
  nextPlacesQuestion,
  submitPlacesAnswer,
} from "../../../../../services/places";

export function PlacesPage() {
  const { session } = useAuth();
  const [config, setConfig] = useState(null);
  const [difficulty, setDifficulty] = useState(3);
  const [question, setQuestion] = useState(null);
  const [selectedOptionId, setSelectedOptionId] = useState("");
  const [feedback, setFeedback] = useState(null);
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    async function loadConfig() {
      try {
        const payload = await fetchPlacesConfig(session.accessToken);
        setConfig(payload);
        setDifficulty(payload.default_difficulty);
        setStatus("ready");
      } catch (requestError) {
        setError(requestError.message);
        setStatus("error");
      }
    }

    loadConfig();
  }, [session.accessToken]);

  async function handleStartQuestion(nextDifficulty = difficulty) {
    setError("");
    setFeedback(null);
    setSelectedOptionId("");
    setIsSubmitting(true);

    try {
      const payload = await createPlacesSession(session.accessToken, nextDifficulty);
      setQuestion(payload);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleSubmitAnswer() {
    if (!selectedOptionId || !question) {
      return;
    }

    setError("");
    setIsSubmitting(true);
    try {
      const payload = await submitPlacesAnswer(session.accessToken, question.session_id, selectedOptionId);
      setFeedback(payload);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleNextQuestion(nextDifficulty = difficulty) {
    if (!question) {
      return;
    }

    setError("");
    setFeedback(null);
    setSelectedOptionId("");
    setIsSubmitting(true);
    try {
      const payload = await nextPlacesQuestion(session.accessToken, question.session_id, nextDifficulty);
      setQuestion(payload);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  function handleResetHome() {
    setQuestion(null);
    setFeedback(null);
    setSelectedOptionId("");
    setError("");
  }

  return (
    <GamePageShell
      eyebrow="World Explorer"
      title="Places"
      description="A geography game with capitals and place-based text clues. One question at a time, four options, and a difficulty level you can change whenever you like."
      modes={[]}
    >
      <div className="puzzles-panel">
        {status === "loading" ? <div className="status-card">Getting a places question ready for you...</div> : null}
        {status === "error" ? <div className="status-card status-card--error">{error}</div> : null}

        {status === "ready" && !question ? (
          <div className="puzzles-setup">
            <section className="info-card">
              <h2>Pick the challenge level</h2>
              <label className="field">
                <span className="field__label">Difficulty: {difficulty} / 5</span>
                <input
                  type="range"
                  min={config?.difficulty_min ?? 1}
                  max={config?.difficulty_max ?? 5}
                  step="1"
                  value={difficulty}
                  onChange={(event) => setDifficulty(Number(event.target.value))}
                />
              </label>
              <p className="info-card__note">
                Questions may ask about capitals and famous places, and every one is designed to
                be answerable from the text on screen. Higher levels make the clues and answer
                choices a bit trickier.
              </p>
              <PrimaryButton
                type="button"
                onClick={() => handleStartQuestion()}
                disabled={isSubmitting}
              >
                {isSubmitting ? "Choosing a place to explore..." : "Start Places"}
              </PrimaryButton>
            </section>
          </div>
        ) : null}

        {question ? (
          <div className="quizzo-question-card">
            <div className="quizzo-question-card__top">
              <div>
                <p className="placeholder-panel__eyebrow">{question.question_type}</p>
                <h2>Difficulty {question.difficulty} / 5</h2>
              </div>
            </div>

            {question.visual_type && question.visual_type !== "none" ? (
              <div className={`places-visual-card places-visual-card--${question.visual_type}`}>
                {question.visual_caption ? <p className="placeholder-panel__eyebrow">{question.visual_caption}</p> : null}
                <div className="places-visual-card__value">{question.visual_value}</div>
              </div>
            ) : null}

            <p className="quizzo-question">{question.prompt}</p>

            {!feedback ? (
              <>
                <div className="quizzo-options">
                  {question.options.map((option) => (
                    <label
                      key={option.id}
                      className={`quizzo-option ${selectedOptionId === option.id ? "quizzo-option--selected" : ""}`}
                    >
                      <input
                        type="radio"
                        name="places-answer"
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
                </div>
              </>
            ) : (
              <div className="quizzo-feedback-card">
                <h2>{feedback.correct ? "Well done" : "Good effort, let's take a look"}</h2>
                {!feedback.correct ? (
                  <p>
                    The answer here is: <strong>{feedback.expected_answer}</strong>
                  </p>
                ) : null}
                <p>{feedback.explanation}</p>

                <label className="field">
                  <span className="field__label">Change difficulty level: {difficulty} / 5</span>
                  <input
                    type="range"
                    min={config?.difficulty_min ?? 1}
                    max={config?.difficulty_max ?? 5}
                    step="1"
                    value={difficulty}
                    onChange={(event) => setDifficulty(Number(event.target.value))}
                  />
                </label>

                <div className="quizzo-actions">
                  <PrimaryButton
                    type="button"
                    onClick={() => handleNextQuestion(question.difficulty)}
                    disabled={isSubmitting}
                  >
                    {isSubmitting ? "Finding the next place..." : "Next Question"}
                  </PrimaryButton>
                  <PrimaryButton
                    type="button"
                    variant="ghost"
                    onClick={() => handleNextQuestion(difficulty)}
                    disabled={isSubmitting}
                  >
                    Change Difficulty Level
                  </PrimaryButton>
                  <PrimaryButton type="button" variant="ghost" onClick={handleResetHome}>
                    Back to Places Home
                  </PrimaryButton>
                </div>
              </div>
            )}
          </div>
        ) : null}
      </div>
    </GamePageShell>
  );
}
