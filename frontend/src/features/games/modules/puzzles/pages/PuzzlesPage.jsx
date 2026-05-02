import { useEffect, useState } from "react";
import { GamePageShell } from "../../../layout/GamePageShell";
import { useAuth } from "../../../../../app/AuthContext";
import { PrimaryButton } from "../../../../../components/common/PrimaryButton";
import {
  createPuzzleSession,
  fetchPuzzlesConfig,
  nextPuzzle,
  submitPuzzleAnswer,
} from "../../../../../services/puzzles";

export function PuzzlesPage() {
  const { session } = useAuth();
  const [config, setConfig] = useState(null);
  const [difficulty, setDifficulty] = useState(5);
  const [puzzle, setPuzzle] = useState(null);
  const [selectedOptionId, setSelectedOptionId] = useState("");
  const [feedback, setFeedback] = useState(null);
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    async function loadConfig() {
      try {
        const payload = await fetchPuzzlesConfig(session.accessToken);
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

  async function handleStartPuzzle(nextDifficulty = difficulty) {
    setError("");
    setFeedback(null);
    setSelectedOptionId("");
    setIsSubmitting(true);

    try {
      const payload = await createPuzzleSession(session.accessToken, nextDifficulty);
      setPuzzle(payload);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleSubmitAnswer() {
    if (!selectedOptionId || !puzzle) {
      return;
    }

    setError("");
    setIsSubmitting(true);
    try {
      const payload = await submitPuzzleAnswer(session.accessToken, puzzle.session_id, selectedOptionId);
      setFeedback(payload);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleNextPuzzle(nextDifficulty = difficulty) {
    if (!puzzle) {
      return;
    }

    setError("");
    setFeedback(null);
    setSelectedOptionId("");
    setIsSubmitting(true);
    try {
      const payload = await nextPuzzle(session.accessToken, puzzle.session_id, nextDifficulty);
      setPuzzle(payload);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  function handleResetHome() {
    setPuzzle(null);
    setFeedback(null);
    setSelectedOptionId("");
    setError("");
  }

  return (
    <GamePageShell
      eyebrow="Puzzle Zone"
      title="Puzzles"
      description="Fresh logic puzzles generated through the LLM, with answer options, solution walkthroughs, and a 1-10 difficulty scale."
      modes={[]}
    >
      <div className="puzzles-panel">
        {status === "loading" ? <div className="status-card">Getting a puzzle ready for you...</div> : null}
        {status === "error" ? <div className="status-card status-card--error">{error}</div> : null}

        {status === "ready" && !puzzle ? (
          <div className="puzzles-setup">
            <section className="info-card">
              <h2>Set the challenge level</h2>
              <label className="field">
                <span className="field__label">Difficulty: {difficulty} / 10</span>
                <input
                  type="range"
                  min={config?.difficulty_min ?? 1}
                  max={config?.difficulty_max ?? 10}
                  step="1"
                  value={difficulty}
                  onChange={(event) => setDifficulty(Number(event.target.value))}
                />
              </label>
              <p className="info-card__note">
                Level 1 is light and approachable. Level 10 aims for very tough puzzle-competition
                style reasoning with minimal rough work.
              </p>
              <PrimaryButton
                type="button"
                onClick={() => handleStartPuzzle()}
                disabled={isSubmitting}
              >
                {isSubmitting ? "Choosing a puzzle for you..." : "Start Puzzle"}
              </PrimaryButton>
            </section>
          </div>
        ) : null}

        {puzzle ? (
          <div className="puzzle-card">
            <div className="puzzle-card__top">
              <div>
                <p className="placeholder-panel__eyebrow">{puzzle.puzzle_type}</p>
                <h2>Difficulty {puzzle.difficulty} / 10</h2>
              </div>
              <div className="puzzle-source">{puzzle.prompt_source === "openai" ? "Made just for you" : "Ready to explore"}</div>
            </div>

            <p className="puzzle-question">{puzzle.prompt}</p>

            {puzzle.diagram_text ? (
              <pre className="puzzle-diagram">{puzzle.diagram_text}</pre>
            ) : null}

            {!feedback ? (
              <>
                <div className="quizzo-options">
                  {puzzle.options.map((option) => (
                    <label
                      key={option.id}
                      className={`quizzo-option ${selectedOptionId === option.id ? "quizzo-option--selected" : ""}`}
                    >
                      <input
                        type="radio"
                        name="puzzle-answer"
                        value={option.id}
                        checked={selectedOptionId === option.id}
                        onChange={() => setSelectedOptionId(option.id)}
                      />
                      <span>{option.text}</span>
                    </label>
                  ))}
                </div>

                {error ? <div className="status-card status-card--error">{error}</div> : null}

                <div className="puzzle-actions puzzle-actions--question">
                  <PrimaryButton
                    type="button"
                    variant="success"
                    onClick={handleSubmitAnswer}
                    disabled={isSubmitting || !selectedOptionId}
                  >
                    {isSubmitting ? "Checking your thinking..." : "Submit Answer"}
                  </PrimaryButton>
                  <PrimaryButton type="button" variant="ghost" onClick={handleResetHome}>
                    Close Puzzle
                  </PrimaryButton>
                </div>
              </>
            ) : (
              <div className="puzzle-feedback-card">
                <h2>{feedback.correct ? "Great thinking" : "Good try, let's work it out"}</h2>
                {!feedback.correct && feedback.expected_answer ? (
                  <p>
                    A strong answer here is: <strong>{feedback.expected_answer}</strong>
                  </p>
                ) : null}
                <p>{feedback.explanation}</p>

                <label className="field">
                  <span className="field__label">Change difficulty level: {difficulty} / 10</span>
                  <input
                    type="range"
                    min={config?.difficulty_min ?? 1}
                    max={config?.difficulty_max ?? 10}
                    step="1"
                    value={difficulty}
                    onChange={(event) => setDifficulty(Number(event.target.value))}
                  />
                </label>

                <div className="puzzle-actions">
                  <PrimaryButton
                    type="button"
                    onClick={() => handleNextPuzzle(puzzle.difficulty)}
                    disabled={isSubmitting}
                  >
                    {isSubmitting ? "Finding another puzzle..." : "Next Puzzle"}
                  </PrimaryButton>
                  <PrimaryButton
                    type="button"
                    variant="ghost"
                    onClick={() => handleNextPuzzle(difficulty)}
                    disabled={isSubmitting}
                  >
                    Change Difficulty Level
                  </PrimaryButton>
                  <PrimaryButton type="button" variant="ghost" onClick={handleResetHome}>
                    Back to Puzzle Home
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
