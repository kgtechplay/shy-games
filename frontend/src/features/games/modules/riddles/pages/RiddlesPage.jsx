import { GamePageShell } from "../../../layout/GamePageShell";
import { useEffect, useState } from "react";
import { useAuth } from "../../../../../app/AuthContext";
import { PrimaryButton } from "../../../../../components/common/PrimaryButton";
import {
  createRiddleSession,
  fetchRiddlesConfig,
  nextRiddle,
  submitRiddleAnswer,
} from "../../../../../services/riddles";

export function RiddlesPage() {
  const { session } = useAuth();
  const [config, setConfig] = useState(null);
  const [difficulty, setDifficulty] = useState(3);
  const [riddle, setRiddle] = useState(null);
  const [selectedOptionId, setSelectedOptionId] = useState("");
  const [feedback, setFeedback] = useState(null);
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    async function loadConfig() {
      try {
        const payload = await fetchRiddlesConfig(session.accessToken);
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

  async function handleStartRiddle(nextDifficulty = difficulty) {
    setError("");
    setFeedback(null);
    setSelectedOptionId("");
    setIsSubmitting(true);

    try {
      const payload = await createRiddleSession(session.accessToken, nextDifficulty);
      setRiddle(payload);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleSubmitAnswer() {
    if (!selectedOptionId || !riddle) {
      return;
    }

    setError("");
    setIsSubmitting(true);
    try {
      const payload = await submitRiddleAnswer(session.accessToken, riddle.session_id, selectedOptionId);
      setFeedback(payload);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleNextRiddle(nextDifficulty = difficulty) {
    if (!riddle) {
      return;
    }

    setError("");
    setFeedback(null);
    setSelectedOptionId("");
    setIsSubmitting(true);
    try {
      const payload = await nextRiddle(session.accessToken, riddle.session_id, nextDifficulty);
      setRiddle(payload);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  function handleResetHome() {
    setRiddle(null);
    setFeedback(null);
    setSelectedOptionId("");
    setError("");
  }

  return (
    <GamePageShell
      eyebrow="Word Play"
      title="Riddles"
      description="Fresh child-safe riddles generated live, with one clear answer, four options, and simple explanations."
      modes={[]}
    >
      <div className="puzzles-panel">
        {status === "loading" ? <div className="status-card">Getting a riddle ready for you...</div> : null}
        {status === "error" ? <div className="status-card status-card--error">{error}</div> : null}

        {status === "ready" && !riddle ? (
          <div className="puzzles-setup">
            <section className="info-card">
              <h2>Pick the riddle difficulty</h2>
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
                Lower levels are quick and approachable. Higher levels make the clues more playful
                and a bit trickier, while still keeping one clear answer.
              </p>
              <PrimaryButton
                type="button"
                onClick={() => handleStartRiddle()}
                disabled={isSubmitting}
              >
                {isSubmitting ? "Thinking of a good riddle..." : "Start Riddle"}
              </PrimaryButton>
            </section>
          </div>
        ) : null}

        {riddle ? (
          <div className="quizzo-question-card">
            <div className="quizzo-question-card__top">
              <div>
                <p className="placeholder-panel__eyebrow">Difficulty {riddle.difficulty} / 5</p>
                <h2>{riddle.prompt_source === "openai" ? "A fresh riddle for you" : "Riddle time"}</h2>
              </div>
            </div>

            <p className="quizzo-question">{riddle.prompt}</p>

            {!feedback ? (
              <>
                <div className="quizzo-options">
                  {riddle.options.map((option) => (
                    <label
                      key={option.id}
                      className={`quizzo-option ${selectedOptionId === option.id ? "quizzo-option--selected" : ""}`}
                    >
                      <input
                        type="radio"
                        name="riddle-answer"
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
                  <PrimaryButton type="button" variant="ghost" onClick={handleResetHome}>
                    Close Riddle
                  </PrimaryButton>
                </div>
              </>
            ) : (
              <div className="quizzo-feedback-card">
                <h2>{feedback.correct ? "Exactly right" : "Nice try, let's unpack it"}</h2>
                {!feedback.correct ? (
                  <p>
                    The answer we were looking for is: <strong>{feedback.expected_answer}</strong>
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
                    onClick={() => handleNextRiddle(riddle.difficulty)}
                    disabled={isSubmitting}
                  >
                    {isSubmitting ? "Finding another riddle..." : "Next Riddle"}
                  </PrimaryButton>
                  <PrimaryButton
                    type="button"
                    variant="ghost"
                    onClick={() => handleNextRiddle(difficulty)}
                    disabled={isSubmitting}
                  >
                    Change Difficulty Level
                  </PrimaryButton>
                  <PrimaryButton type="button" variant="ghost" onClick={handleResetHome}>
                    Back to Riddle Home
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
