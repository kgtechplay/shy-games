import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ScreenFrame } from "../../../components/layout/ScreenFrame";
import { BrandLogo } from "../../../components/common/BrandLogo";
import { PrimaryButton } from "../../../components/common/PrimaryButton";
import { useAuth } from "../../../app/AuthContext";
import {
  approveAdminUser,
  createAdminUser,
  declineAdminUser,
  fetchAdminDashboard,
  generateFunAtSchoolPack,
  setFunAtSchoolPackStatus,
  updateAdminSettings,
  updateAdminUserPassword,
} from "../../../services/admin";

const EMPTY_USER = {
  login_id: "",
  password: "",
  display_name: "",
  email: "",
  age_band: "12-16",
};

const EMPTY_PACK = {
  topic: "",
  subject: "General Knowledge",
  difficulty: "medium",
  question_count: 6,
  multiple_choice_count: 4,
  text_count: 2,
  admin_prompt: "",
  source_text: "",
  generate_learning_content: true,
};

const SOURCE_FILE_TYPES = ".txt,.md,.markdown,.csv,.pdf,.docx";
const LEARNING_IMAGE_TYPES = "image/png,image/jpeg,image/webp";

export function AdminPage() {
  const navigate = useNavigate();
  const { session, logout } = useAuth();
  const [dashboard, setDashboard] = useState(null);
  const [status, setStatus] = useState("loading");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [responseEmail, setResponseEmail] = useState("");
  const [newUser, setNewUser] = useState(EMPTY_USER);
  const [passwordDrafts, setPasswordDrafts] = useState({});
  const [packForm, setPackForm] = useState(EMPTY_PACK);
  const [generatedPack, setGeneratedPack] = useState(null);
  const [sourceFile, setSourceFile] = useState(null);
  const sourceFileInput = useRef(null);
  const [learningImages, setLearningImages] = useState([]);
  const learningImageInput = useRef(null);
  const [isBusy, setIsBusy] = useState(false);

  async function loadDashboard() {
    setStatus("loading");
    setError("");
    try {
      const payload = await fetchAdminDashboard(session.accessToken);
      setDashboard(payload);
      setResponseEmail(payload.settings.admin_response_email ?? "");
      setStatus("ready");
    } catch (requestError) {
      setError(requestError.message);
      setStatus("error");
    }
  }

  useEffect(() => {
    loadDashboard();
  }, [session.accessToken]);

  async function handleSaveEmail(event) {
    event.preventDefault();
    setIsBusy(true);
    setMessage("");
    setError("");
    try {
      const settings = await updateAdminSettings(session.accessToken, {
        admin_response_email: responseEmail,
      });
      setDashboard((current) => ({ ...current, settings }));
      setMessage("Admin response email saved.");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsBusy(false);
    }
  }

  async function handleCreateUser(event) {
    event.preventDefault();
    setIsBusy(true);
    setMessage("");
    setError("");
    try {
      await createAdminUser(session.accessToken, { ...newUser, email: newUser.email.trim() || null });
      setNewUser(EMPTY_USER);
      setMessage("Player account created.");
      await loadDashboard();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsBusy(false);
    }
  }

  async function handleApprove(loginId) {
    setIsBusy(true);
    setMessage("");
    setError("");
    try {
      const result = await approveAdminUser(session.accessToken, loginId);
      setMessage(result.message);
      await loadDashboard();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsBusy(false);
    }
  }

  async function handleDecline(loginId) {
    if (!window.confirm(`Decline and remove the sign-up request from ${loginId}?`)) {
      return;
    }

    setIsBusy(true);
    setMessage("");
    setError("");
    try {
      const result = await declineAdminUser(session.accessToken, loginId);
      setMessage(result.message);
      await loadDashboard();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsBusy(false);
    }
  }

  async function handleUpdatePassword(loginId) {
    const password = passwordDrafts[loginId];
    if (!password) {
      setError("Enter a new password before updating.");
      return;
    }

    setIsBusy(true);
    setMessage("");
    setError("");
    try {
      await updateAdminUserPassword(session.accessToken, loginId, password);
      setPasswordDrafts((current) => ({ ...current, [loginId]: "" }));
      setMessage(`Password updated for ${loginId}.`);
      await loadDashboard();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsBusy(false);
    }
  }

  async function handleGeneratePack(event) {
    event.preventDefault();
    setIsBusy(true);
    setMessage("");
    setError("");
    setGeneratedPack(null);
    try {
      const payload = {
        ...packForm,
        question_count: Number(packForm.question_count),
        multiple_choice_count: Number(packForm.multiple_choice_count),
        text_count: Number(packForm.text_count),
      };
      const pack = await generateFunAtSchoolPack(
        session.accessToken,
        payload,
        sourceFile,
        packForm.generate_learning_content ? learningImages : [],
      );
      setGeneratedPack(pack);
      setMessage(`Fun@School pack "${pack.topic}" is ready and Active.`);
      setPackForm((current) => ({ ...current, source_text: "" }));
      setSourceFile(null);
      setLearningImages([]);
      if (sourceFileInput.current) {
        sourceFileInput.current.value = "";
      }
      if (learningImageInput.current) {
        learningImageInput.current.value = "";
      }
      await loadDashboard();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsBusy(false);
    }
  }

  async function handleSetPackStatus(pack, nextStatus) {
    setIsBusy(true);
    setMessage("");
    setError("");
    try {
      await setFunAtSchoolPackStatus(session.accessToken, pack.pack_id, nextStatus);
      setMessage(
        nextStatus === "archived"
          ? `"${pack.topic}" is Archived and no longer shown to players.`
          : `"${pack.topic}" is Active and available to players.`,
      );
      await loadDashboard();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsBusy(false);
    }
  }

  const pendingUsers = dashboard?.users.filter((user) => user.status === "draft") ?? [];
  const activeUsers = dashboard?.users.filter((user) => user.status !== "draft") ?? [];

  return (
    <main className="page">
      <section className="hub-shell">
        <ScreenFrame
          lead={<BrandLogo compact />}
          eyebrow="Admin Console"
          title="Users & Fun@School Content"
          subtitle="Create player logins, set the admin response email, and generate school quiz packs with the LLM."
          actions={
            <>
              <PrimaryButton type="button" variant="ghost" onClick={() => navigate("/hub")}>
                Player Hub
              </PrimaryButton>
              <PrimaryButton type="button" variant="ghost" onClick={() => navigate("/change-password")}>
                Change Password
              </PrimaryButton>
              <PrimaryButton type="button" variant="ghost" onClick={logout}>
                Log Out
              </PrimaryButton>
            </>
          }
        >
          {status === "loading" ? <div className="status-card">Loading admin dashboard...</div> : null}
          {error ? <div className="status-card status-card--error">{error}</div> : null}
          {message ? <div className="status-card">{message}</div> : null}

          {status === "ready" && dashboard ? (
            <div className="admin-grid">
              <section className="info-card admin-span">
                <h3>
                  Pending Approvals
                  {pendingUsers.length ? <span className="admin-badge">{pendingUsers.length}</span> : null}
                </h3>
                {pendingUsers.length ? (
                  <>
                    <p>
                      Approving activates the account and emails the user to confirm. Declining removes the
                      request so the username and email can be used again.
                    </p>
                    <div className="admin-table">
                      {pendingUsers.map((user) => (
                        <div className="admin-table__row" key={user.login_id}>
                          <div>
                            <strong>{user.login_id}</strong>
                            <div className="admin-note">{user.email || "No email on file"} · waiting for approval</div>
                          </div>
                          <div className="admin-inline">
                            <PrimaryButton type="button" disabled={isBusy} onClick={() => handleApprove(user.login_id)}>
                              Approve
                            </PrimaryButton>
                            <PrimaryButton
                              type="button"
                              variant="ghost"
                              disabled={isBusy}
                              onClick={() => handleDecline(user.login_id)}
                            >
                              Decline
                            </PrimaryButton>
                          </div>
                        </div>
                      ))}
                    </div>
                  </>
                ) : (
                  <p className="admin-note">No sign-up requests are waiting right now.</p>
                )}
              </section>

              <section className="info-card">
                <h3>Admin Response Email</h3>
                <p>Round results from Fun@School are emailed here using the Gmail integration.</p>
                <form className="admin-form" onSubmit={handleSaveEmail}>
                  <label className="field">
                    <span className="field__label">Email address</span>
                    <input
                      className="field__input"
                      type="email"
                      value={responseEmail}
                      onChange={(event) => setResponseEmail(event.target.value)}
                      placeholder="admin-results@example.com"
                      required
                    />
                  </label>
                  <p className="admin-note">
                    Email enabled: {dashboard.settings.email_features_enabled ? "yes" : "no"} · Gmail configured:{" "}
                    {dashboard.settings.email_configured ? "yes" : "no"} · Storage:{" "}
                    {dashboard.settings.storage_mode || "local"}
                    {dashboard.settings.storage_backend
                      ? ` (config ${dashboard.settings.storage_backend})`
                      : ""}
                  </p>
                  <PrimaryButton type="submit" disabled={isBusy}>
                    Save Email
                  </PrimaryButton>
                </form>
              </section>

              <section className="info-card">
                <h3>Create Player</h3>
                <form className="admin-form" onSubmit={handleCreateUser}>
                  <label className="field">
                    <span className="field__label">Login ID</span>
                    <input
                      className="field__input"
                      value={newUser.login_id}
                      onChange={(event) => setNewUser((current) => ({ ...current, login_id: event.target.value }))}
                      required
                    />
                  </label>
                  <label className="field">
                    <span className="field__label">Display name</span>
                    <input
                      className="field__input"
                      value={newUser.display_name}
                      onChange={(event) =>
                        setNewUser((current) => ({ ...current, display_name: event.target.value }))
                      }
                      required
                    />
                  </label>
                  <label className="field">
                    <span className="field__label">Password</span>
                    <input
                      className="field__input"
                      type="password"
                      value={newUser.password}
                      onChange={(event) => setNewUser((current) => ({ ...current, password: event.target.value }))}
                      required
                    />
                  </label>
                  <label className="field">
                    <span className="field__label">Email (optional)</span>
                    <input
                      className="field__input"
                      type="email"
                      value={newUser.email}
                      onChange={(event) => setNewUser((current) => ({ ...current, email: event.target.value }))}
                      placeholder="Needed for password reset emails"
                    />
                  </label>
                  <label className="field">
                    <span className="field__label">Age band</span>
                    <input
                      className="field__input"
                      value={newUser.age_band}
                      onChange={(event) => setNewUser((current) => ({ ...current, age_band: event.target.value }))}
                    />
                  </label>
                  <PrimaryButton type="submit" disabled={isBusy}>
                    Create User
                  </PrimaryButton>
                </form>
              </section>

              <section className="info-card admin-span">
                <h3>Players & Passwords</h3>
                <div className="admin-table">
                  {activeUsers.map((user) => (
                    <div className="admin-table__row" key={user.login_id}>
                      <div>
                        <strong>{user.display_name}</strong>
                        <div className="admin-note">
                          {user.login_id} · {user.role} · {user.age_band} · {user.email || "no email"}
                        </div>
                      </div>
                      {user.role === "player" ? (
                        <div className="admin-inline">
                          <input
                            className="field__input"
                            type="password"
                            placeholder="New password"
                            value={passwordDrafts[user.login_id] ?? ""}
                            onChange={(event) =>
                              setPasswordDrafts((current) => ({
                                ...current,
                                [user.login_id]: event.target.value,
                              }))
                            }
                          />
                          <PrimaryButton
                            type="button"
                            variant="ghost"
                            disabled={isBusy}
                            onClick={() => handleUpdatePassword(user.login_id)}
                          >
                            Update
                          </PrimaryButton>
                        </div>
                      ) : (
                        <div className="admin-note">Bootstrap admin account</div>
                      )}
                    </div>
                  ))}
                </div>
              </section>

              <section className="info-card admin-span">
                <h3>Generate Fun@School Pack</h3>
                <p>
                  Give the pack a name. Optionally paste a passage and/or attach a file, and the questions will be
                  based on that material. New packs are Active and show up for players straight away.
                </p>
                <form className="admin-form admin-form--grid" onSubmit={handleGeneratePack}>
                  <label className="field">
                    <span className="field__label">Name</span>
                    <input
                      className="field__input"
                      value={packForm.topic}
                      onChange={(event) => setPackForm((current) => ({ ...current, topic: event.target.value }))}
                      placeholder="e.g. The Roman Empire - Chapter 4"
                      maxLength={120}
                      required
                    />
                  </label>
                  <label className="field">
                    <span className="field__label">Subject</span>
                    <input
                      className="field__input"
                      value={packForm.subject}
                      onChange={(event) => setPackForm((current) => ({ ...current, subject: event.target.value }))}
                    />
                  </label>
                  <label className="field">
                    <span className="field__label">Difficulty</span>
                    <select
                      className="field__input"
                      value={packForm.difficulty}
                      onChange={(event) => setPackForm((current) => ({ ...current, difficulty: event.target.value }))}
                    >
                      <option value="easy">easy</option>
                      <option value="medium">medium</option>
                      <option value="hard">hard</option>
                    </select>
                  </label>
                  <label className="field">
                    <span className="field__label">Total questions</span>
                    <input
                      className="field__input"
                      type="number"
                      min="3"
                      max="12"
                      value={packForm.question_count}
                      onChange={(event) =>
                        setPackForm((current) => ({ ...current, question_count: event.target.value }))
                      }
                    />
                  </label>
                  <label className="field">
                    <span className="field__label">Multiple choice count</span>
                    <input
                      className="field__input"
                      type="number"
                      min="0"
                      max="12"
                      value={packForm.multiple_choice_count}
                      onChange={(event) =>
                        setPackForm((current) => ({ ...current, multiple_choice_count: event.target.value }))
                      }
                    />
                  </label>
                  <label className="field">
                    <span className="field__label">Text answer count</span>
                    <input
                      className="field__input"
                      type="number"
                      min="0"
                      max="12"
                      value={packForm.text_count}
                      onChange={(event) => setPackForm((current) => ({ ...current, text_count: event.target.value }))}
                    />
                  </label>
                  <label className="field admin-span">
                    <span className="field__label">Source text (optional)</span>
                    <textarea
                      className="field__input field__textarea"
                      rows="8"
                      value={packForm.source_text}
                      onChange={(event) => setPackForm((current) => ({ ...current, source_text: event.target.value }))}
                      placeholder="Paste a passage here, for example from a history text. Questions will be based on it."
                    />
                    <span className="admin-note">{packForm.source_text.length.toLocaleString()} / 40,000 characters</span>
                  </label>
                  <label className="field admin-span">
                    <span className="field__label">Attach a file (optional)</span>
                    <input
                      ref={sourceFileInput}
                      className="field__input"
                      type="file"
                      accept={SOURCE_FILE_TYPES}
                      onChange={(event) => setSourceFile(event.target.files?.[0] ?? null)}
                    />
                    <span className="admin-note">
                      TXT, MD, CSV, PDF or DOCX, up to 5 MB and about 15 pages of text. Scanned PDFs and images
                      are not supported. If you also paste text, both are sent to the LLM.
                    </span>
                  </label>
                  <label className="legal-check admin-span">
                    <input
                      type="checkbox"
                      checked={packForm.generate_learning_content}
                      onChange={(event) =>
                        setPackForm((current) => ({
                          ...current,
                          generate_learning_content: event.target.checked,
                        }))
                      }
                    />
                    <span>
                      Generate Learning Content
                      <span className="admin-note">
                        On by default. The LLM also writes a topic explanation that players can open with Learn.
                      </span>
                    </span>
                  </label>
                  {packForm.generate_learning_content ? (
                    <label className="field admin-span">
                      <span className="field__label">Learning images (optional)</span>
                      <input
                        ref={learningImageInput}
                        className="field__input"
                        type="file"
                        accept={LEARNING_IMAGE_TYPES}
                        multiple
                        onChange={(event) => setLearningImages(Array.from(event.target.files ?? []).slice(0, 4))}
                      />
                      <span className="admin-note">
                        Up to 4 PNG, JPEG, or WebP images, 1.5 MB each. They appear with the write-up when a player
                        taps Learn.
                      </span>
                    </label>
                  ) : null}
                  <label className="field admin-span">
                    <span className="field__label">Admin prompt for the LLM</span>
                    <textarea
                      className="field__input field__textarea"
                      rows="4"
                      value={packForm.admin_prompt}
                      onChange={(event) =>
                        setPackForm((current) => ({ ...current, admin_prompt: event.target.value }))
                      }
                      placeholder="Example: Focus on Grade 8 science, include 2 calculation questions, keep answers short."
                    />
                  </label>
                  <PrimaryButton type="submit" disabled={isBusy}>
                    {isBusy ? "Generating..." : "Send Prompt to LLM"}
                  </PrimaryButton>
                </form>

                {generatedPack ? (
                  <div className="admin-pack-preview">
                    <h4>
                      {generatedPack.topic} · {generatedPack.question_count} questions · source{" "}
                      {generatedPack.prompt_source}
                      {generatedPack.learning_title ? ` · Learn: ${generatedPack.learning_title}` : ""}
                    </h4>
                    <ul className="feature-list">
                      {generatedPack.questions_preview.map((question) => (
                        <li key={question.id}>
                          [{question.question_type}] {question.prompt}
                        </li>
                      ))}
                    </ul>
                  </div>
                ) : null}

                {dashboard.packs.length ? (
                  <div className="admin-pack-list">
                    <h4>Fun@School packs</h4>
                    <p className="admin-note">Only Active packs are shown to players. Archive a pack to hide it.</p>
                    <div className="admin-table">
                      {dashboard.packs.map((pack) => (
                        <div className="admin-table__row" key={pack.pack_id}>
                          <div>
                            <strong>{pack.topic}</strong>
                            <span
                              className={`admin-badge admin-badge--${pack.status === "active" ? "active" : "archived"}`}
                            >
                              {pack.status === "active" ? "Active" : "Archived"}
                            </span>
                            <div className="admin-note">
                              {pack.subject} · {pack.question_count} Q · {pack.difficulty}
                              {pack.source_label ? ` · based on ${pack.source_label}` : ""}
                              {pack.has_learning_content ? " · learning content" : ""}
                            </div>
                          </div>
                          <div className="admin-inline">
                            <PrimaryButton
                              type="button"
                              variant="ghost"
                              disabled={isBusy}
                              onClick={() => handleSetPackStatus(pack, pack.status === "active" ? "archived" : "active")}
                            >
                              {pack.status === "active" ? "Archive" : "Make Active"}
                            </PrimaryButton>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ) : null}
              </section>
            </div>
          ) : null}
        </ScreenFrame>
      </section>
    </main>
  );
}
