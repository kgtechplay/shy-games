import { useEffect, useState } from "react";
import { GamePageShell } from "../../../layout/GamePageShell";
import { useAuth } from "../../../../../app/AuthContext";
import { PrimaryButton } from "../../../../../components/common/PrimaryButton";
import {
  answerStoryQuestion,
  createStorySession,
  fetchStoryConfig,
  startStoryQuiz,
} from "../../../../../services/story";

export function StoryPage() {
  const { session } = useAuth();
  const [config, setConfig] = useState(null);
  const [topic, setTopic] = useState("");
  const [selectedMoods, setSelectedMoods] = useState([]);
  const [selectedObjects, setSelectedObjects] = useState([]);
  const [customObjects, setCustomObjects] = useState("");
  const [length, setLength] = useState("medium");
  const [story, setStory] = useState(null);
  const [selectedOptionId, setSelectedOptionId] = useState("");
  const [feedback, setFeedback] = useState(null);
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    async function loadConfig() {
      try {
        const payload = await fetchStoryConfig(session.accessToken);
        setConfig(payload);
        setSelectedMoods(payload.moods[0] ? [payload.moods[0]] : []);
        setLength(payload.default_length ?? "medium");
        setStatus("ready");
      } catch (requestError) {
        setError(requestError.message);
        setStatus("error");
      }
    }

    loadConfig();
  }, [session.accessToken]);

  function toggleObject(item) {
    setSelectedObjects((current) => {
      if (current.includes(item)) {
        return current.filter((entry) => entry !== item);
      }
      if (current.length >= 8) {
        return current;
      }
      return [...current, item];
    });
  }

  function toggleMood(item) {
    setSelectedMoods((current) => {
      if (current.includes(item)) {
        return current.filter((entry) => entry !== item);
      }
      if (current.length >= 4) {
        return current;
      }
      return [...current, item];
    });
  }

  function parseCustomObjects(value) {
    return value
      .split(",")
      .map((item) => item.trim())
      .filter(Boolean);
  }

  async function handleGenerateStory() {
    setError("");
    setFeedback(null);
    setSelectedOptionId("");
    setIsSubmitting(true);
    try {
      const extraObjects = parseCustomObjects(customObjects);
      const payload = await createStorySession(session.accessToken, {
        topic,
        moods: selectedMoods,
        objects: [...selectedObjects, ...extraObjects],
        length,
      });
      setStory(payload);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleStartQuiz() {
    if (!story) return;
    setError("");
    setIsSubmitting(true);
    try {
      const payload = await startStoryQuiz(session.accessToken, story.session_id);
      setStory((current) => ({
        ...current,
        quiz_started: true,
        current_question: payload.current_question,
        score: 0,
        completed: false,
      }));
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleSubmitAnswer() {
    if (!story?.current_question || !selectedOptionId) return;
    setError("");
    setIsSubmitting(true);
    try {
      const payload = await answerStoryQuestion(session.accessToken, story.session_id, selectedOptionId);
      setFeedback(payload);
      setStory((current) => ({
        ...current,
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

  function handleResetHome() {
    setStory(null);
    setFeedback(null);
    setSelectedOptionId("");
    setError("");
  }

  const customObjectItems = parseCustomObjects(customObjects);
  const combinedObjectCount = new Set(
    [...selectedObjects, ...customObjectItems].map((item) => item.trim().toLowerCase()),
  ).size;

  return (
    <GamePageShell
      eyebrow="Story Space"
      title="Read a Story"
      description="Choose a topic, one or more moods, objects, and length. The LLM writes the story and creates 5 quiz questions that are checked locally from the stored JSON."
      modes={[]}
    >
      <div className="story-panel">
        {status === "loading" ? <div className="status-card">Getting the story studio ready for you...</div> : null}
        {status === "error" ? <div className="status-card status-card--error">{error}</div> : null}

        {status === "ready" && !story ? (
          <div className="story-setup">
            <section className="info-card">
              <label className="field">
                <span className="field__label">Topic</span>
                <input
                  className="field__input"
                  value={topic}
                  onChange={(event) => setTopic(event.target.value)}
                  placeholder="Example: A hidden clubhouse in the rain"
                />
              </label>

              <label className="field">
                <span className="field__label">Choose up to 4 moods</span>
                <div className="selection-tile-grid">
                  {config?.moods.map((item) => (
                    <button
                      key={item}
                      type="button"
                      className={`selection-tile ${selectedMoods.includes(item) ? "selection-tile--active" : ""}`}
                      onClick={() => toggleMood(item)}
                    >
                      <span>{item}</span>
                    </button>
                  ))}
                </div>
              </label>

              <label className="field">
                <span className="field__label">Story length</span>
                <select className="field__input" value={length} onChange={(event) => setLength(event.target.value)}>
                  {config?.lengths.map((item) => (
                    <option key={item} value={item}>
                      {item}
                    </option>
                  ))}
                </select>
              </label>

              <div className="field">
                <span className="field__label">Choose preset objects</span>
                <div className="selection-tile-grid">
                  {config?.objects.map((item) => (
                    <button
                      key={item}
                      type="button"
                      className={`selection-tile ${selectedObjects.includes(item) ? "selection-tile--active" : ""}`}
                      onClick={() => toggleObject(item)}
                    >
                      <span>{item}</span>
                    </button>
                  ))}
                </div>
              </div>

              <label className="field">
                <span className="field__label">Add your own objects</span>
                <input
                  className="field__input"
                  value={customObjects}
                  onChange={(event) => setCustomObjects(event.target.value)}
                  placeholder="Example: Lantern, treehouse, red kite"
                />
              </label>

              <p className="info-card__note">
                Combine preset and custom objects. Use commas for custom entries, and keep the total
                object count to 8 or fewer.
              </p>

              {error ? <div className="status-card status-card--error">{error}</div> : null}

              <PrimaryButton
                type="button"
                onClick={handleGenerateStory}
                disabled={
                  isSubmitting ||
                  !topic.trim() ||
                  selectedMoods.length === 0 ||
                  combinedObjectCount === 0 ||
                  combinedObjectCount > 8
                }
              >
                {isSubmitting ? "Writing your story..." : "Create Story"}
              </PrimaryButton>
            </section>
          </div>
        ) : null}

        {story ? (
          <div className="story-card">
            <div className="story-card__top">
              <div>
                <p className="placeholder-panel__eyebrow">{story.moods.join(" • ")} story</p>
                <h2>{story.title}</h2>
              </div>
              <div className="story-meta">{story.length}</div>
            </div>

            <div className="story-tags">
              {story.objects.map((item) => (
                <span key={item} className="mode-pill">
                  {item}
                </span>
              ))}
            </div>

            <div className="story-text">{story.story_text}</div>

            {!story.quiz_started ? (
              <div className="story-actions">
                <PrimaryButton type="button" onClick={handleStartQuiz} disabled={isSubmitting}>
                  {isSubmitting ? "Getting the questions ready..." : "Start Quiz"}
                </PrimaryButton>
                <PrimaryButton type="button" variant="ghost" onClick={handleResetHome}>
                  Create Another Story
                </PrimaryButton>
              </div>
            ) : null}

            {story.quiz_started && story.current_question && !feedback ? (
              <div className="story-quiz-card">
                <p className="placeholder-panel__eyebrow">
                  Question {story.current_question.index} of {story.current_question.total}
                </p>
                <p className="story-question">{story.current_question.prompt}</p>

                <div className="quizzo-options">
                  {story.current_question.options.map((option) => (
                    <label
                      key={option.id}
                      className={`quizzo-option ${selectedOptionId === option.id ? "quizzo-option--selected" : ""}`}
                    >
                      <input
                        type="radio"
                        name="story-answer"
                        value={option.id}
                        checked={selectedOptionId === option.id}
                        onChange={() => setSelectedOptionId(option.id)}
                      />
                      <span>{option.text}</span>
                    </label>
                  ))}
                </div>

                {error ? <div className="status-card status-card--error">{error}</div> : null}

                <div className="story-actions">
                  <PrimaryButton
                    type="button"
                    variant="success"
                    onClick={handleSubmitAnswer}
                    disabled={isSubmitting || !selectedOptionId}
                  >
                    {isSubmitting ? "Checking your answer..." : "Submit Answer"}
                  </PrimaryButton>
                  <PrimaryButton type="button" variant="ghost" onClick={handleResetHome}>
                    Close Story
                  </PrimaryButton>
                </div>
              </div>
            ) : null}

            {story.quiz_started && feedback && !feedback.completed ? (
              <div className="story-quiz-card">
                <h3>{feedback.correct ? "Lovely work" : "Good try, let's think it through"}</h3>
                <p>{feedback.explanation}</p>
                <p className="quizzo-score">Score: {feedback.score}</p>
                <div className="story-actions">
                  <PrimaryButton type="button" onClick={handleNextQuestion}>
                    Let's Go to the Next Question
                  </PrimaryButton>
                  <PrimaryButton type="button" variant="ghost" onClick={handleResetHome}>
                    Close Story
                  </PrimaryButton>
                </div>
              </div>
            ) : null}

            {story.quiz_started && feedback?.completed ? (
              <div className="story-quiz-card">
                <h3>What a lovely finish</h3>
                <p>You scored {feedback.score} out of 5.</p>
                <p>{feedback.explanation}</p>
                <div className="story-actions">
                  <PrimaryButton type="button" variant="ghost" onClick={handleResetHome}>
                    Create Another Story
                  </PrimaryButton>
                </div>
              </div>
            ) : null}
          </div>
        ) : null}
      </div>
    </GamePageShell>
  );
}
