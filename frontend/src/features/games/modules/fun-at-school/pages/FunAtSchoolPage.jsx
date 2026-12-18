import { useEffect, useState } from "react";
import { GamePageShell } from "../../../layout/GamePageShell";
import { useAuth } from "../../../../../app/AuthContext";
import { PrimaryButton } from "../../../../../components/common/PrimaryButton";
import {
  createFunAtSchoolSession,
  fetchFunAtSchoolConfig,
  fetchFunAtSchoolLearning,
  finishFunAtSchoolRound,
  submitFunAtSchoolAnswer,
} from "../../../../../services/funAtSchool";

export function FunAtSchoolPage() {
  const { session } = useAuth();
  const [config, setConfig] = useState(null);
  const [selectedPackId, setSelectedPackId] = useState("");
  const [round, setRound] = useState(null);
  const [answer, setAnswer] = useState("");
  const [result, setResult] = useState(null);
  const [learning, setLearning] = useState(null);
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState("");
  const [isBusy, setIsBusy] = useState(false);

  useEffect(() => {
    async function loadConfig() {
      try {
        const payload = await fetchFunAtSchoolConfig(session.accessToken);
        setConfig(payload);
        setSelectedPackId(payload.packs[0]?.pack_id ?? "");
        setStatus("ready");
      } catch (requestError) {
        setError(requestError.message);
        setStatus("error");
      }
    }

    loadConfig();
  }, [session.accessToken]);

  const selectedPack = config?.packs?.find((pack) => pack.pack_id === selectedPackId);

  async function handleLearn() {
    if (!selectedPackId) {
      setError("Ask an admin to generate a Fun@School pack first.");
      return;
    }

    setIsBusy(true);
    setError("");
    try {
      const payload = await fetchFunAtSchoolLearning(session.accessToken, selectedPackId);
      setLearning(payload);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsBusy(false);
    }
  }

  async function handleStartRound() {
    if (!selectedPackId) {
      setError("Ask an admin to generate a Fun@School pack first.");
      return;
    }

    setIsBusy(true);
    setError("");
    setResult(null);
    try {
      const payload = await createFunAtSchoolSession(session.accessToken, selectedPackId);
      setRound(payload);
      setAnswer("");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsBusy(false);
    }
  }

  async function handleSubmitAnswer() {
    if (!round?.current_question || !answer.trim()) {
      return;
    }

    setIsBusy(true);
    setError("");
    try {
      const payload = await submitFunAtSchoolAnswer(session.accessToken, round.session_id, answer.trim());
      setRound((current) => ({
        ...current,
        score: payload.score,
        answered_count: payload.answered_count,
        completed: payload.completed,
        current_question: payload.current_question,
      }));
      setAnswer("");

      if (payload.completed) {
        const finished = await finishFunAtSchoolRound(session.accessToken, round.session_id);
        setResult(finished);
      }
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsBusy(false);
    }
  }

  const question = round?.current_question;

  return (
    <GamePageShell
      eyebrow="Fun@School"
      title="Subject Round"
      description="Answer every question in the round. At the end you will see the score, correct answers, explanations, and an email will go to the admin response inbox."
      modes={[]}
      aside={
        <div className="info-card">
          <h3>How it works</h3>
          <ul className="feature-list">
            <li>Admin creates each pack from a name, optional source text or file, and an LLM prompt.</li>
            <li>Questions can be multiple choice or typed answers.</li>
            <li>Answers stay hidden until the round ends.</li>
            <li>Results are emailed to the admin response email.</li>
          </ul>
        </div>
      }
    >
      {status === "loading" ? <div className="status-card">Loading Fun@School...</div> : null}
      {error ? <div className="status-card status-card--error">{error}</div> : null}

      {status === "ready" && learning ? (
        <section className="info-card learning-article">
          <p className="admin-note">
            {learning.subject} · {learning.topic}
          </p>
          <h3>{learning.title}</h3>
          <p>{learning.introduction}</p>
          {learning.images?.length ? (
            <div className="learning-images">
              {learning.images.map((image) => (
                <figure key={image.id}>
                  <img src={image.data_url} alt={image.caption || image.filename || "Learning image"} />
                  {image.caption ? <figcaption>{image.caption}</figcaption> : null}
                </figure>
              ))}
            </div>
          ) : null}
          {learning.sections.map((section) => (
            <article key={section.heading}>
              <h4>{section.heading}</h4>
              <p>{section.body}</p>
            </article>
          ))}
          {learning.key_points?.length ? (
            <>
              <h4>Key points</h4>
              <ul className="feature-list">
                {learning.key_points.map((point) => (
                  <li key={point}>{point}</li>
                ))}
              </ul>
            </>
          ) : null}
          <div className="learning-actions">
            <PrimaryButton type="button" variant="ghost" onClick={() => setLearning(null)}>
              Back to packs
            </PrimaryButton>
            <PrimaryButton type="button" onClick={handleStartRound} disabled={isBusy}>
              Start Round
            </PrimaryButton>
          </div>
        </section>
      ) : null}

      {status === "ready" && !round && !learning ? (
        <section className="info-card">
          <h3>Choose a pack</h3>
          {config?.packs?.length ? (
            <>
              <label className="field">
                <span className="field__label">Available packs</span>
                <select
                  className="field__input"
                  value={selectedPackId}
                  onChange={(event) => setSelectedPackId(event.target.value)}
                >
                  {config.packs.map((pack) => (
                    <option key={pack.pack_id} value={pack.pack_id}>
                      {pack.topic} · {pack.subject} · {pack.question_count} Q · {pack.difficulty}
                    </option>
                  ))}
                </select>
              </label>
              <div className="learning-actions">
                {selectedPack?.has_learning_content ? (
                  <PrimaryButton type="button" variant="ghost" onClick={handleLearn} disabled={isBusy}>
                    Learn
                  </PrimaryButton>
                ) : null}
                <PrimaryButton type="button" onClick={handleStartRound} disabled={isBusy}>
                  Start Round
                </PrimaryButton>
              </div>
            </>
          ) : (
            <p>No active Fun@School packs yet. An admin needs to create one first.</p>
          )}
          <p className="admin-note">
            Admin response email configured: {config?.admin_response_email_configured ? "yes" : "no"}
          </p>
        </section>
      ) : null}

      {round && !result ? (
        <section className="info-card">
          <div className="quizzo-question-card__top">
            <div>
              <h3>
                Question {round.answered_count + 1} of {round.total_questions}
              </h3>
              <p className="admin-note">
                {round.topic} · {question?.subject} · {question?.question_type?.replace("_", " ")}
              </p>
            </div>
            <div className="quizzo-score">
              Score so far: {round.score}
            </div>
          </div>

          <p className="fun-school-prompt">{question?.prompt}</p>

          {question?.question_type === "multiple_choice" ? (
            <div className="fun-school-options">
              {question.options.map((option) => (
                <button
                  key={option.id}
                  type="button"
                  className={`quizzo-option ${answer === option.id ? "selection-tile--active" : ""}`}
                  onClick={() => setAnswer(option.id)}
                >
                  <strong>{option.id.toUpperCase()}.</strong> {option.text}
                </button>
              ))}
            </div>
          ) : (
            <label className="field">
              <span className="field__label">Your answer</span>
              <input
                className="field__input"
                value={answer}
                onChange={(event) => setAnswer(event.target.value)}
                placeholder="Type your answer"
              />
            </label>
          )}

          <PrimaryButton type="button" onClick={handleSubmitAnswer} disabled={isBusy || !answer.trim()}>
            {isBusy ? "Saving..." : "Submit Answer"}
          </PrimaryButton>
        </section>
      ) : null}

      {result ? (
        <section className="info-card">
          <h3>
            Round complete · Score {result.score}/{result.total_questions}
          </h3>
          <p className="admin-note">
            Email status: {result.email_status}
            {result.admin_response_email ? ` · sent toward ${result.admin_response_email}` : ""}
          </p>

          <div className="review-list">
            {result.reviews.map((review) => (
              <article
                key={review.id}
                className={`review-card ${review.is_correct ? "review-card--correct" : "review-card--incorrect"}`}
              >
                <h4>{review.prompt}</h4>
                <p>
                  Your answer: <strong>{review.player_answer || "(blank)"}</strong>
                </p>
                <p>
                  Correct answer: <strong>{review.correct_answer}</strong>
                </p>
                {!review.is_correct ? <p>{review.explanation}</p> : <p>{review.explanation}</p>}
              </article>
            ))}
          </div>

          <PrimaryButton
            type="button"
            variant="ghost"
            onClick={() => {
              setRound(null);
              setResult(null);
              setAnswer("");
            }}
          >
            Play Another Round
          </PrimaryButton>
        </section>
      ) : null}
    </GamePageShell>
  );
}
