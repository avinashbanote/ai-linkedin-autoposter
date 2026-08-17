import React, { useEffect, useMemo, useState } from "react";
import "./App.css";

const API_BASE = "http://127.0.0.1:8000/api/v1";
const TOKEN_KEYS = ["access_token", "token", "authToken"];

function getToken() {
  for (const key of TOKEN_KEYS) {
    const value = localStorage.getItem(key);
    if (value) return value;
  }
  return "";
}

function saveToken(token) {
  TOKEN_KEYS.forEach((key) => localStorage.removeItem(key));
  localStorage.setItem("access_token", token);
}

function clearToken() {
  TOKEN_KEYS.forEach((key) => localStorage.removeItem(key));
}

async function apiRequest(endpoint, options = {}) {
  const url = `${API_BASE}${endpoint}`;
  const token = getToken();

  const headers = {
    Accept: "application/json",
    ...(options.headers || {}),
  };

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const isFormData = options.body instanceof FormData;
  let body = options.body;

  if (body && typeof body !== "string" && !isFormData) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }

  let response;

  try {
    response = await fetch(url, {
      ...options,
      headers,
      body,
    });
  } catch {
    throw new Error(
      `Cannot connect to backend. Make sure FastAPI is running at ${API_BASE}.`
    );
  }

  let data = null;

  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const error = new Error(getApiError(data, response.status));
    error.status = response.status;
    error.data = data;
    throw error;
  }

  return data;
}

function getApiError(data, status) {
  if (Array.isArray(data?.detail)) {
    return data.detail
      .map((item) => item?.msg || JSON.stringify(item))
      .join(", ");
  }

  if (typeof data?.detail === "string") return data.detail;
  if (typeof data?.message === "string") return data.message;
  if (typeof data?.error === "string") return data.error;

  if (status === 401) return "Not authenticated";
  if (status === 403) return "You are not authorized for this action.";
  if (status === 404) return "Requested API endpoint was not found.";
  return `Request failed with status ${status}.`;
}

function normalizeList(data) {
  if (Array.isArray(data)) return data;
  if (Array.isArray(data?.items)) return data.items;
  if (Array.isArray(data?.posts)) return data.posts;
  if (Array.isArray(data?.articles)) return data.articles;
  if (Array.isArray(data?.data)) return data.data;
  return [];
}

function postText(post) {
  return post?.edited_text || post?.generated_text || post?.content || "";
}

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return date.toLocaleString([], {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function formatShortDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return date.toLocaleDateString([], {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

function statusOf(value) {
  return String(value || "draft").toLowerCase();
}

function articleTitle(article) {
  return (
    article?.title ||
    article?.headline ||
    article?.name ||
    `Article #${article?.id ?? ""}`
  );
}

function metric(value) {
  return value === undefined || value === null || value === "" ? "—" : value;
}

export default function App() {
  const [activePage, setActivePage] = useState("dashboard");

  const [token, setToken] = useState(getToken());
  const [user, setUser] = useState(null);
  const [authLoading, setAuthLoading] = useState(Boolean(getToken()));

  const [articles, setArticles] = useState([]);
  const [posts, setPosts] = useState([]);
  const [scheduledPosts, setScheduledPosts] = useState([]);

  const [loadingArticles, setLoadingArticles] = useState(false);
  const [loadingPosts, setLoadingPosts] = useState(false);
  const [loadingSchedule, setLoadingSchedule] = useState(false);

  const [selectedArticleId, setSelectedArticleId] = useState("");
  const [generatedPost, setGeneratedPost] = useState(null);
  const [generating, setGenerating] = useState(false);

  const [editingPostId, setEditingPostId] = useState(null);
  const [editedText, setEditedText] = useState("");
  const [savingEdit, setSavingEdit] = useState(false);

  const [schedulePostId, setSchedulePostId] = useState(null);
  const [scheduleDate, setScheduleDate] = useState("");
  const [scheduleTime, setScheduleTime] = useState("");
  const [scheduling, setScheduling] = useState(false);

  const [publishingPostId, setPublishingPostId] = useState(null);
  const [cancellingScheduleId, setCancellingScheduleId] = useState(null);

  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (!token) {
      setAuthLoading(false);
      return;
    }

    initialize();
  }, [token]);

  async function initialize() {
    setAuthLoading(true);
    setError("");

    try {
      const me = await apiRequest("/auth/me");
      setUser(me);

      await Promise.allSettled([
        loadArticles(),
        loadPosts(),
        loadScheduledPosts(),
      ]);
    } catch (err) {
      console.error("Authentication error:", err);

      if (err.status === 401) {
        clearToken();
        setToken("");
        setUser(null);
        setError("Your login session expired. Please login again.");
      } else {
        setError(err.message);
      }
    } finally {
      setAuthLoading(false);
    }
  }

  async function loadArticles() {
    setLoadingArticles(true);

    try {
      const data = await apiRequest("/rss/articles");
      setArticles(normalizeList(data));
    } catch (err) {
      console.error("Articles error:", err);
      if (err.status === 401) handleUnauthorized();
      else setError(`Unable to load articles: ${err.message}`);
    } finally {
      setLoadingArticles(false);
    }
  }

  async function loadPosts() {
    setLoadingPosts(true);

    try {
      const data = await apiRequest("/posts/");
      setPosts(normalizeList(data));
    } catch (err) {
      console.error("Posts error:", err);
      if (err.status === 401) handleUnauthorized();
      else setError(`Unable to load posts: ${err.message}`);
    } finally {
      setLoadingPosts(false);
    }
  }

  async function loadScheduledPosts() {
    setLoadingSchedule(true);

    try {
      const data = await apiRequest("/scheduler/");
      setScheduledPosts(normalizeList(data));
    } catch (err) {
      console.error("Schedule error:", err);
      if (err.status === 401) handleUnauthorized();
      else setError(`Unable to load scheduler: ${err.message}`);
    } finally {
      setLoadingSchedule(false);
    }
  }

  function handleUnauthorized() {
    clearToken();
    setToken("");
    setUser(null);
    setGeneratedPost(null);
  }

  function logout() {
    clearToken();
    setToken("");
    setUser(null);
    setArticles([]);
    setPosts([]);
    setScheduledPosts([]);
    setGeneratedPost(null);
    setActivePage("dashboard");
    setMessage("Logged out successfully.");
    setError("");
  }

  async function handleGeneratePost() {
    if (!selectedArticleId) {
      setError("Please select an article first.");
      return;
    }

    if (!getToken()) {
      setError("Not authenticated. Please login again.");
      setToken("");
      return;
    }

    setGenerating(true);
    setError("");
    setMessage("");

    try {
      const data = await apiRequest("/posts/generate", {
        method: "POST",
        body: {
          article_id: Number(selectedArticleId),
        },
      });

      const generated = data?.post || data;
      setGeneratedPost(generated);
      setMessage("Post generated successfully.");
      await loadPosts();
    } catch (err) {
      console.error("Generate post error:", err);

      if (err.status === 401) {
        handleUnauthorized();
        setError("Not authenticated. Please login again.");
      } else {
        setError(`Post generation failed: ${err.message}`);
      }
    } finally {
      setGenerating(false);
    }
  }

  function startEdit(post) {
    setEditingPostId(post.id);
    setEditedText(postText(post));
    setError("");
    setMessage("");
  }

  function cancelEdit() {
    setEditingPostId(null);
    setEditedText("");
  }

  async function saveEdit(postId) {
    if (!editedText.trim()) {
      setError("Post text cannot be empty.");
      return;
    }

    setSavingEdit(true);
    setError("");
    setMessage("");

    try {
      const data = await apiRequest(`/posts/${postId}`, {
        method: "PUT",
        body: {
          edited_text: editedText.trim(),
        },
      });

      const updated = data?.post || data;

      setPosts((current) =>
        current.map((post) => (post.id === postId ? updated : post))
      );

      if (generatedPost?.id === postId) {
        setGeneratedPost(updated);
      }

      setMessage("Post updated successfully.");
      cancelEdit();
    } catch (err) {
      console.error("Update post error:", err);
      if (err.status === 401) handleUnauthorized();
      else setError(`Unable to update post: ${err.message}`);
    } finally {
      setSavingEdit(false);
    }
  }

  async function publishPost(postId) {
    if (!window.confirm("Publish this post to LinkedIn now?")) return;

    setPublishingPostId(postId);
    setError("");
    setMessage("");

    try {
      const data = await apiRequest(`/posts/${postId}/publish`, {
        method: "POST",
      });

      setMessage(data?.message || "Post published successfully to LinkedIn.");
      await Promise.all([loadPosts(), loadScheduledPosts()]);
    } catch (err) {
      console.error("LinkedIn publishing error:", err);

      if (err.status === 401) {
        handleUnauthorized();
      } else {
        setError(`LinkedIn publishing failed: ${err.message}`);
      }
    } finally {
      setPublishingPostId(null);
    }
  }

  function openSchedule(postId) {
    setSchedulePostId(postId);
    setScheduleDate("");
    setScheduleTime("");
    setError("");
    setMessage("");
  }

  function closeSchedule() {
    if (scheduling) return;
    setSchedulePostId(null);
    setScheduleDate("");
    setScheduleTime("");
  }

  async function handleSchedulePost(event) {
    event.preventDefault();

    if (!schedulePostId) return;

    if (!scheduleDate || !scheduleTime) {
      setError("Please select date and time.");
      return;
    }

    const scheduledDateTime = `${scheduleDate}T${scheduleTime}:00`;
    const selectedTime = new Date(scheduledDateTime);

    if (Number.isNaN(selectedTime.getTime())) {
      setError("Invalid date or time.");
      return;
    }

    if (selectedTime <= new Date()) {
      setError("Scheduled time must be in the future.");
      return;
    }

    setScheduling(true);
    setError("");
    setMessage("");

    try {
      const data = await apiRequest("/scheduler/schedule", {
        method: "POST",
        body: {
          post_id: Number(schedulePostId),
          scheduled_time: scheduledDateTime,
        },
      });

      setMessage(data?.message || "Post scheduled successfully.");
      setSchedulePostId(null);
      await Promise.all([loadPosts(), loadScheduledPosts()]);
    } catch (err) {
      console.error("Schedule error:", err);
      if (err.status === 401) handleUnauthorized();
      else setError(`Scheduling failed: ${err.message}`);
    } finally {
      setScheduling(false);
    }
  }

  async function cancelSchedule(postId) {
    if (!window.confirm("Cancel this scheduled post?")) return;

    setCancellingScheduleId(postId);
    setError("");
    setMessage("");

    try {
      const data = await apiRequest(`/scheduler/${postId}`, {
        method: "DELETE",
      });

      setMessage(data?.message || "Schedule cancelled successfully.");
      await Promise.all([loadPosts(), loadScheduledPosts()]);
    } catch (err) {
      console.error("Cancel schedule error:", err);
      if (err.status === 401) handleUnauthorized();
      else setError(`Unable to cancel schedule: ${err.message}`);
    } finally {
      setCancellingScheduleId(null);
    }
  }

  const counts = useMemo(() => {
    const draft = posts.filter((p) => statusOf(p.status) === "draft").length;
    const scheduled = posts.filter(
      (p) => statusOf(p.status) === "scheduled"
    ).length;
    const published = posts.filter(
      (p) => statusOf(p.status) === "published"
    ).length;

    return {
      draft,
      scheduled,
      published,
      total: posts.length,
    };
  }, [posts]);

  if (authLoading) {
    return <FullScreenLoader />;
  }

  if (!token || !user) {
    return (
      <AuthScreen
        onAuthenticated={(accessToken) => {
          saveToken(accessToken);
          setMessage("");
          setError("");
          setToken(accessToken);
        }}
      />
    );
  }

  return (
    <div className="app-shell">
      <Sidebar
        activePage={activePage}
        setActivePage={setActivePage}
        user={user}
        onLogout={logout}
      />

      <div className="app-main">
        <Topbar
          user={user}
          onRefresh={initialize}
          onCreate={() => setActivePage("generate")}
        />

        {(message || error) && (
          <div className="alerts-wrap">
            {message && (
              <div className="alert success-alert">
                <span className="alert-icon">✓</span>
                <span>{message}</span>
                <button onClick={() => setMessage("")}>×</button>
              </div>
            )}

            {error && (
              <div className="alert error-alert">
                <span className="alert-icon">!</span>
                <span>{error}</span>
                <button onClick={() => setError("")}>×</button>
              </div>
            )}
          </div>
        )}

        <main className="content">
          {activePage === "dashboard" && (
            <DashboardPage
              user={user}
              counts={counts}
              posts={posts}
              loading={loadingPosts}
              onCreate={() => setActivePage("generate")}
              onViewAll={() => setActivePage("posts")}
              onEdit={startEdit}
              onPublish={publishPost}
              onSchedule={openSchedule}
              editingPostId={editingPostId}
              editedText={editedText}
              setEditedText={setEditedText}
              onSaveEdit={saveEdit}
              onCancelEdit={cancelEdit}
              savingEdit={savingEdit}
              publishingPostId={publishingPostId}
            />
          )}

          {activePage === "generate" && (
            <GeneratePage
              articles={articles}
              loadingArticles={loadingArticles}
              selectedArticleId={selectedArticleId}
              setSelectedArticleId={setSelectedArticleId}
              generating={generating}
              onGenerate={handleGeneratePost}
              generatedPost={generatedPost}
              editingPostId={editingPostId}
              editedText={editedText}
              setEditedText={setEditedText}
              onEdit={startEdit}
              onSaveEdit={saveEdit}
              onCancelEdit={cancelEdit}
              savingEdit={savingEdit}
              onPublish={publishPost}
              onSchedule={openSchedule}
              publishingPostId={publishingPostId}
              onRefreshArticles={loadArticles}
            />
          )}

          {activePage === "posts" && (
            <PostsPage
              posts={posts}
              loading={loadingPosts}
              onRefresh={loadPosts}
              onCreate={() => setActivePage("generate")}
              onEdit={startEdit}
              onPublish={publishPost}
              onSchedule={openSchedule}
              onCancelSchedule={cancelSchedule}
              editingPostId={editingPostId}
              editedText={editedText}
              setEditedText={setEditedText}
              onSaveEdit={saveEdit}
              onCancelEdit={cancelEdit}
              savingEdit={savingEdit}
              publishingPostId={publishingPostId}
              cancellingScheduleId={cancellingScheduleId}
            />
          )}

          {activePage === "articles" && (
            <ArticlesPage
              articles={articles}
              loading={loadingArticles}
              onRefresh={loadArticles}
              onGenerate={(id) => {
                setSelectedArticleId(String(id));
                setActivePage("generate");
              }}
            />
          )}

          {activePage === "scheduler" && (
            <SchedulerPage
              scheduledPosts={scheduledPosts}
              loading={loadingSchedule}
              onRefresh={loadScheduledPosts}
              onCancel={cancelSchedule}
              cancellingScheduleId={cancellingScheduleId}
            />
          )}

          {activePage === "linkedin" && (
            <LinkedInPage
              user={user}
              onRefresh={initialize}
            />
          )}

          {activePage === "settings" && (
            <SettingsPage
              user={user}
              onLogout={logout}
              onRefresh={initialize}
            />
          )}
        </main>
      </div>

      {schedulePostId && (
        <ScheduleModal
          date={scheduleDate}
          time={scheduleTime}
          setDate={setScheduleDate}
          setTime={setScheduleTime}
          scheduling={scheduling}
          onClose={closeSchedule}
          onSubmit={handleSchedulePost}
        />
      )}
    </div>
  );
}

function AuthScreen({ onAuthenticated }) {
  const [mode, setMode] = useState("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function submit(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setMessage("");

    try {
      if (mode === "register") {
        await apiRequest("/auth/register", {
          method: "POST",
          body: { name, email, password },
        });

        setMessage("Account created successfully. Please login.");
        setMode("login");
        setPassword("");
      } else {
        const data = await apiRequest("/auth/login", {
          method: "POST",
          body: { email, password },
        });

        const accessToken = data?.access_token;

        if (!accessToken) {
          throw new Error("Login succeeded but no access token was returned.");
        }

        onAuthenticated(accessToken);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-screen">
      <div className="auth-card">
        <div className="auth-brand">
          <div className="auth-logo">AI</div>
          <div>
            <strong>AI LinkedIn</strong>
            <span>Autoposter</span>
          </div>
        </div>

        <div className="auth-heading">
          <p className="eyebrow">CONTENT AUTOMATION</p>
          <h1>{mode === "login" ? "Welcome back" : "Create account"}</h1>
          <p>
            {mode === "login"
              ? "Login to manage your LinkedIn content."
              : "Create your account to start automating LinkedIn posts."}
          </p>
        </div>

        {error && <div className="auth-error">{error}</div>}
        {message && <div className="auth-message">{message}</div>}

        <form onSubmit={submit} className="auth-form">
          {mode === "register" && (
            <label>
              Name
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Your name"
                required
              />
            </label>
          )}

          <label>
            Email
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              required
            />
          </label>

          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              required
            />
          </label>

          <button className="auth-submit" disabled={loading}>
            {loading
              ? "Please wait..."
              : mode === "login"
                ? "Login"
                : "Create Account"}
          </button>
        </form>

        <button
          className="auth-switch"
          onClick={() => {
            setMode(mode === "login" ? "register" : "login");
            setError("");
            setMessage("");
          }}
        >
          {mode === "login"
            ? "Don't have an account? Create one"
            : "Already have an account? Login"}
        </button>

        <div className="auth-api">API: {API_BASE}</div>
      </div>
    </div>
  );
}

function Sidebar({ activePage, setActivePage, user, onLogout }) {
  const items = [
    ["dashboard", "⌂", "Dashboard"],
    ["posts", "▤", "Posts"],
    ["articles", "▤", "Articles"],
    ["scheduler", "◷", "Scheduler"],
    ["linkedin", "in", "LinkedIn"],
    ["settings", "⚙", "Settings"],
  ];

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="brand-mark">AI</div>
        <div>
          <strong>AI LinkedIn</strong>
          <span>Autoposter</span>
        </div>
      </div>

      <nav className="side-nav">
        {items.map(([key, icon, label]) => (
          <button
            key={key}
            className={`side-item ${activePage === key ? "active" : ""}`}
            onClick={() => setActivePage(key)}
          >
            <span className={`side-icon ${key === "linkedin" ? "linkedin-icon" : ""}`}>
              {icon}
            </span>
            {label}
          </button>
        ))}
      </nav>

      <div className="sidebar-bottom">
        <div className="side-user">
          <div className="side-avatar">
            {(user?.name || "A").charAt(0).toUpperCase()}
          </div>
          <div>
            <strong>{user?.name || "User"}</strong>
            <span>AI Developer</span>
          </div>
        </div>

        <div className="side-connection">
          <span className={`connection-dot ${user?.linkedin_connected ? "on" : ""}`} />
          <span>
            LinkedIn{" "}
            <b>{user?.linkedin_connected ? "Connected" : "Not Connected"}</b>
          </span>
        </div>

        <button className="logout-button" onClick={onLogout}>
          ↪ <span>Logout</span>
        </button>
      </div>
    </aside>
  );
}

function Topbar({ user, onRefresh, onCreate }) {
  return (
    <header className="topbar">
      <div className="topbar-title">AI LinkedIn Autoposter</div>

      <div className="topbar-right">
        <button className="top-refresh" onClick={onRefresh} title="Refresh">
          ↻
        </button>

        <div className="top-linkedin">
          <span className={`connection-dot ${user?.linkedin_connected ? "on" : ""}`} />
          LinkedIn
          <strong>{user?.linkedin_connected ? "Connected" : "Not Connected"}</strong>
        </div>

        <button className="top-create" onClick={onCreate}>
          + <span>Create New Post</span>
        </button>
      </div>
    </header>
  );
}

function DashboardPage({
  user,
  counts,
  posts,
  loading,
  onCreate,
  onViewAll,
  onEdit,
  onPublish,
  onSchedule,
  editingPostId,
  editedText,
  setEditedText,
  onSaveEdit,
  onCancelEdit,
  savingEdit,
  publishingPostId,
}) {
  return (
    <>
      <div className="page-heading-row">
        <div>
          <h1>Dashboard</h1>
          <p>Manage your LinkedIn content and automation</p>
        </div>

        <button className="dark-button" onClick={onCreate}>
          + &nbsp; Create New Post
        </button>
      </div>

      <div className="stats-grid-three">
        <StatCard
          type="blue"
          value={counts.draft}
          label="Drafts"
          sub="Posts waiting for review"
          icon="▱"
        />
        <StatCard
          type="yellow"
          value={counts.scheduled}
          label="Scheduled"
          sub="Posts ready to publish"
          icon="▣"
        />
        <StatCard
          type="green"
          value={counts.published}
          label="Published"
          sub="Successfully published"
          icon="□"
        />
      </div>

      <section className="recent-card">
        <div className="section-title-row">
          <div>
            <h2>Recent Posts</h2>
            <p>Your recent LinkedIn activity</p>
          </div>

          <button className="outline-button" onClick={onViewAll}>
            View All
          </button>
        </div>

        {loading ? (
          <LoadingState text="Loading your posts..." />
        ) : posts.length === 0 ? (
          <EmptyState
            icon="✎"
            title="No posts yet"
            text="Create your first AI-generated LinkedIn post."
            buttonText="Create New Post"
            onClick={onCreate}
          />
        ) : (
          <div className="dashboard-post-list">
            {posts.slice(0, 5).map((post) => (
              <DashboardPostRow
                key={post.id}
                post={post}
                onEdit={onEdit}
                onPublish={onPublish}
                onSchedule={onSchedule}
                editingPostId={editingPostId}
                editedText={editedText}
                setEditedText={setEditedText}
                onSaveEdit={onSaveEdit}
                onCancelEdit={onCancelEdit}
                savingEdit={savingEdit}
                publishingPostId={publishingPostId}
              />
            ))}
          </div>
        )}
      </section>

      <section className="automation-strip">
        <div className="automation-left">
          <div className="automation-logo">in</div>
          <div>
            <strong>LinkedIn Automation</strong>
            <span>
              {user?.linkedin_connected
                ? "Your LinkedIn account is connected."
                : "Connect LinkedIn to publish posts automatically."}
            </span>
          </div>
        </div>

        <div className={`automation-status ${user?.linkedin_connected ? "connected" : ""}`}>
          <span className="connection-dot on" />
          {user?.linkedin_connected ? "Connected" : "Not Connected"}
        </div>
      </section>
    </>
  );
}

function StatCard({ type, value, label, sub, icon }) {
  return (
    <div className={`stat-card-large ${type}`}>
      <div className="stat-number">{value}</div>
      <div className="stat-copy">
        <strong>{label}</strong>
        <span>{sub}</span>
      </div>
      <div className="stat-icon-box">{icon}</div>
    </div>
  );
}

function DashboardPostRow({
  post,
  onEdit,
  onPublish,
  onSchedule,
  editingPostId,
  editedText,
  setEditedText,
  onSaveEdit,
  onCancelEdit,
  savingEdit,
  publishingPostId,
}) {
  const status = statusOf(post.status);
  const editing = editingPostId === post.id;
  const text = postText(post);

  return (
    <div className="dashboard-post-row">
      <div className="dashboard-post-main">
        <div className="dashboard-post-title">
          <strong>
            {post.title ||
              post.article_title ||
              text.split("\n")[0]?.slice(0, 80) ||
              `LinkedIn Post #${post.id}`}
          </strong>

          <StatusBadge status={status} />
        </div>

        {editing ? (
          <textarea
            className="inline-editor"
            value={editedText}
            onChange={(e) => setEditedText(e.target.value)}
          />
        ) : (
          <p>{text.slice(0, 150) || "No post content"}</p>
        )}

        <span className="post-date-line">
          ◷ {formatShortDate(post.published_time || post.scheduled_time || post.created_at)}
        </span>
      </div>

      <div className="post-metrics">
        <Metric icon="◉" value={metric(post.views)} label="Views" />
        <Metric icon="♡" value={metric(post.likes)} label="Likes" />
        <Metric icon="□" value={metric(post.comments)} label="Comments" />
      </div>

      <div className="row-actions">
        {editing ? (
          <>
            <button
              className="small-action primary"
              onClick={() => onSaveEdit(post.id)}
              disabled={savingEdit}
            >
              {savingEdit ? "Saving..." : "Save"}
            </button>
            <button className="small-action" onClick={onCancelEdit}>
              Cancel
            </button>
          </>
        ) : (
          <>
            <button className="small-action" onClick={() => onEdit(post)}>
              Edit
            </button>
            {status === "draft" && (
              <>
                <button
                  className="small-action primary"
                  onClick={() => onPublish(post.id)}
                  disabled={publishingPostId === post.id}
                >
                  {publishingPostId === post.id ? "Publishing..." : "Publish"}
                </button>
                <button className="small-action yellow-action" onClick={() => onSchedule(post.id)}>
                  Schedule
                </button>
              </>
            )}
          </>
        )}
      </div>
    </div>
  );
}

function Metric({ icon, value, label }) {
  return (
    <div className="metric">
      <span>{icon}</span>
      <strong>{value}</strong>
      <small>{label}</small>
    </div>
  );
}

function StatusBadge({ status }) {
  const label = status.charAt(0).toUpperCase() + status.slice(1);
  return <span className={`status-badge ${status}`}>{label}</span>;
}

function GeneratePage({
  articles,
  loadingArticles,
  selectedArticleId,
  setSelectedArticleId,
  generating,
  onGenerate,
  generatedPost,
  editingPostId,
  editedText,
  setEditedText,
  onEdit,
  onSaveEdit,
  onCancelEdit,
  savingEdit,
  onPublish,
  onSchedule,
  publishingPostId,
  onRefreshArticles,
}) {
  const editing = generatedPost && editingPostId === generatedPost.id;

  return (
    <>
      <div className="page-heading-row">
        <div>
          <h1>Generate Post</h1>
          <p>Create professional LinkedIn content with AI</p>
        </div>
      </div>

      <div className="generate-grid">
        <section className="panel generate-panel">
          <div className="panel-heading">
            <div className="panel-icon">✦</div>
            <div>
              <h2>Generate LinkedIn Post</h2>
              <p>Select an article and let your AI service create the post.</p>
            </div>
          </div>

          <label className="field-label">Select Article</label>

          <select
            className="select-input"
            value={selectedArticleId}
            onChange={(e) => setSelectedArticleId(e.target.value)}
            disabled={loadingArticles}
          >
            <option value="">
              {loadingArticles ? "Loading articles..." : "Select an article"}
            </option>

            {articles.map((article) => (
              <option key={article.id} value={article.id}>
                {articleTitle(article)}
              </option>
            ))}
          </select>

          {!loadingArticles && articles.length === 0 && (
            <div className="info-box">
              <strong>No articles found</strong>
              <span>Load RSS articles from your backend first.</span>
              <button className="outline-button" onClick={onRefreshArticles}>
                Refresh Articles
              </button>
            </div>
          )}

          <button
            className="generate-button"
            onClick={onGenerate}
            disabled={generating || !selectedArticleId}
          >
            {generating ? "✦ Generating..." : "✦ Generate Post"}
          </button>
        </section>

        <section className="panel how-panel">
          <h2>How it works</h2>
          <Step number="1" title="Select an article" text="Choose one of your available RSS articles." />
          <Step number="2" title="AI creates content" text="Your backend AI service converts the article into a LinkedIn post." />
          <Step number="3" title="Publish or schedule" text="Edit your post, publish it now or schedule it for later." />
        </section>
      </div>

      {generatedPost && (
        <section className="generated-result panel">
          <div className="section-title-row">
            <div>
              <p className="eyebrow">AI RESULT</p>
              <h2>Generated Post</h2>
            </div>
            <StatusBadge status={statusOf(generatedPost.status)} />
          </div>

          <div className="generated-author">
            <div className="generated-avatar">AI</div>
            <div>
              <strong>LinkedIn AutoPoster</strong>
              <span>AI Generated Content</span>
            </div>
          </div>

          {editing ? (
            <textarea
              className="big-editor"
              value={editedText}
              onChange={(e) => setEditedText(e.target.value)}
            />
          ) : (
            <div className="generated-text">
              {postText(generatedPost) || "No generated content returned."}
            </div>
          )}

          <div className="generated-actions">
            {editing ? (
              <>
                <button
                  className="generate-button"
                  onClick={() => onSaveEdit(generatedPost.id)}
                  disabled={savingEdit}
                >
                  {savingEdit ? "Saving..." : "Save Changes"}
                </button>
                <button className="outline-button" onClick={onCancelEdit}>
                  Cancel
                </button>
              </>
            ) : (
              <>
                <button className="outline-button" onClick={() => onEdit(generatedPost)}>
                  ✎ Edit
                </button>
                <button
                  className="publish-button"
                  onClick={() => onPublish(generatedPost.id)}
                  disabled={publishingPostId === generatedPost.id}
                >
                  {publishingPostId === generatedPost.id ? "Publishing..." : "🚀 Publish Now"}
                </button>
                <button className="schedule-button" onClick={() => onSchedule(generatedPost.id)}>
                  ◷ Schedule
                </button>
              </>
            )}
          </div>
        </section>
      )}
    </>
  );
}

function Step({ number, title, text }) {
  return (
    <div className="step-row">
      <div className="step-number">{number}</div>
      <div>
        <strong>{title}</strong>
        <span>{text}</span>
      </div>
    </div>
  );
}

function PostsPage({
  posts,
  loading,
  onRefresh,
  onCreate,
  onEdit,
  onPublish,
  onSchedule,
  onCancelSchedule,
  editingPostId,
  editedText,
  setEditedText,
  onSaveEdit,
  onCancelEdit,
  savingEdit,
  publishingPostId,
  cancellingScheduleId,
}) {
  return (
    <>
      <div className="page-heading-row">
        <div>
          <h1>Posts</h1>
          <p>Manage your generated LinkedIn content</p>
        </div>

        <div className="heading-actions">
          <button className="outline-button" onClick={onRefresh}>
            ↻ Refresh
          </button>
          <button className="dark-button" onClick={onCreate}>
            + Create New Post
          </button>
        </div>
      </div>

      <section className="panel full-panel">
        {loading ? (
          <LoadingState text="Loading posts..." />
        ) : posts.length === 0 ? (
          <EmptyState
            icon="✎"
            title="No posts found"
            text="Generate your first LinkedIn post."
            buttonText="Generate Post"
            onClick={onCreate}
          />
        ) : (
          <div className="full-post-list">
            {posts.map((post) => (
              <PostManagementCard
                key={post.id}
                post={post}
                onEdit={onEdit}
                onPublish={onPublish}
                onSchedule={onSchedule}
                onCancelSchedule={onCancelSchedule}
                editingPostId={editingPostId}
                editedText={editedText}
                setEditedText={setEditedText}
                onSaveEdit={onSaveEdit}
                onCancelEdit={onCancelEdit}
                savingEdit={savingEdit}
                publishingPostId={publishingPostId}
                cancellingScheduleId={cancellingScheduleId}
              />
            ))}
          </div>
        )}
      </section>
    </>
  );
}

function PostManagementCard({
  post,
  onEdit,
  onPublish,
  onSchedule,
  onCancelSchedule,
  editingPostId,
  editedText,
  setEditedText,
  onSaveEdit,
  onCancelEdit,
  savingEdit,
  publishingPostId,
  cancellingScheduleId,
}) {
  const status = statusOf(post.status);
  const editing = editingPostId === post.id;

  return (
    <article className="management-card">
      <div className="management-header">
        <div className="management-author">
          <div className="mini-avatar">in</div>
          <div>
            <strong>LinkedIn Post #{post.id}</strong>
            <span>{formatDate(post.created_at)}</span>
          </div>
        </div>
        <StatusBadge status={status} />
      </div>

      {editing ? (
        <textarea
          className="big-editor"
          value={editedText}
          onChange={(e) => setEditedText(e.target.value)}
        />
      ) : (
        <div className="management-text">
          {postText(post) || "No post content"}
        </div>
      )}

      <div className="management-footer">
        <span>
          {post.published_time
            ? `Published ${formatDate(post.published_time)}`
            : post.scheduled_time
              ? `Scheduled ${formatDate(post.scheduled_time)}`
              : "Draft"}
        </span>

        <div className="row-actions">
          {editing ? (
            <>
              <button
                className="small-action primary"
                onClick={() => onSaveEdit(post.id)}
                disabled={savingEdit}
              >
                {savingEdit ? "Saving..." : "Save"}
              </button>
              <button className="small-action" onClick={onCancelEdit}>
                Cancel
              </button>
            </>
          ) : (
            <>
              {status !== "published" && (
                <button className="small-action" onClick={() => onEdit(post)}>
                  ✎ Edit
                </button>
              )}

              {status === "draft" && (
                <>
                  <button
                    className="small-action primary"
                    onClick={() => onPublish(post.id)}
                    disabled={publishingPostId === post.id}
                  >
                    {publishingPostId === post.id ? "Publishing..." : "🚀 Publish"}
                  </button>
                  <button className="small-action yellow-action" onClick={() => onSchedule(post.id)}>
                    ◷ Schedule
                  </button>
                </>
              )}

              {status === "scheduled" && (
                <button
                  className="small-action danger"
                  onClick={() => onCancelSchedule(post.id)}
                  disabled={cancellingScheduleId === post.id}
                >
                  {cancellingScheduleId === post.id ? "Cancelling..." : "Cancel Schedule"}
                </button>
              )}
            </>
          )}
        </div>
      </div>
    </article>
  );
}

function ArticlesPage({ articles, loading, onRefresh, onGenerate }) {
  return (
    <>
      <div className="page-heading-row">
        <div>
          <h1>Articles</h1>
          <p>RSS articles available for AI content generation</p>
        </div>

        <button className="dark-button" onClick={onRefresh}>
          ↻ Refresh Articles
        </button>
      </div>

      <section className="panel full-panel">
        {loading ? (
          <LoadingState text="Loading articles..." />
        ) : articles.length === 0 ? (
          <EmptyState
            icon="▤"
            title="No articles found"
            text="Your RSS endpoint did not return any articles."
            buttonText="Refresh Articles"
            onClick={onRefresh}
          />
        ) : (
          <div className="article-list">
            {articles.map((article) => (
              <div className="article-card" key={article.id}>
                <div className="article-content">
                  <span className="article-source">
                    {article.source || article.feed_name || "RSS Article"}
                  </span>
                  <h3>{articleTitle(article)}</h3>
                  <p>
                    {article.description ||
                      article.summary ||
                      article.content ||
                      "No article description available."}
                  </p>
                  <small>
                    {formatDate(article.published_at || article.published_time || article.created_at)}
                  </small>
                </div>

                <button
                  className="generate-small"
                  onClick={() => onGenerate(article.id)}
                >
                  ✦ Generate
                </button>
              </div>
            ))}
          </div>
        )}
      </section>
    </>
  );
}

function SchedulerPage({
  scheduledPosts,
  loading,
  onRefresh,
  onCancel,
  cancellingScheduleId,
}) {
  return (
    <>
      <div className="page-heading-row">
        <div>
          <h1>Scheduler</h1>
          <p>Manage posts waiting to be published</p>
        </div>

        <button className="outline-button" onClick={onRefresh}>
          ↻ Refresh
        </button>
      </div>

      <section className="panel full-panel">
        {loading ? (
          <LoadingState text="Loading scheduled posts..." />
        ) : scheduledPosts.length === 0 ? (
          <EmptyState
            icon="◷"
            title="No scheduled posts"
            text="Schedule a draft and it will appear here."
          />
        ) : (
          <div className="schedule-list">
            {scheduledPosts.map((item) => (
              <div className="schedule-card" key={item.id}>
                <div className="schedule-date-icon">◷</div>

                <div className="schedule-main">
                  <div className="schedule-top">
                    <StatusBadge status={statusOf(item.status || "scheduled")} />
                    <strong>{formatDate(item.scheduled_time)}</strong>
                  </div>

                  <p>
                    {postText(item) ||
                      item.post?.generated_text ||
                      item.post?.edited_text ||
                      `Scheduled Post #${item.post_id || item.id}`}
                  </p>
                </div>

                <button
                  className="small-action danger"
                  onClick={() => onCancel(item.id)}
                  disabled={cancellingScheduleId === item.id}
                >
                  {cancellingScheduleId === item.id ? "Cancelling..." : "Cancel"}
                </button>
              </div>
            ))}
          </div>
        )}
      </section>
    </>
  );
}

function LinkedInPage({ user, onRefresh }) {
  const [connecting, setConnecting] = useState(false);
  const [disconnecting, setDisconnecting] = useState(false);

  async function connectLinkedIn() {
  setConnecting(true);

  try {
    const token = getToken();

    if (!token) {
      throw new Error(
        "You are not logged in to the application."
      );
    }

    const response = await fetch(
      `${API_BASE}/linkedin/login`,
      {
        method: "GET",
        headers: {
          Accept: "application/json",
          Authorization: `Bearer ${token}`,
        },
      }
    );

    let data = null;

    try {
      data = await response.json();
    } catch {
      data = null;
    }

    if (!response.ok) {
      throw new Error(
        data?.detail ||
          `LinkedIn connection failed with status ${response.status}`
      );
    }

    if (!data?.authorization_url) {
      throw new Error(
        "Backend did not return the LinkedIn authorization URL."
      );
    }

    console.log(
      "Redirecting to LinkedIn OAuth..."
    );

    window.location.href =
      data.authorization_url;

  } catch (error) {
    console.error(
      "LinkedIn connection error:",
      error
    );

    alert(
      error.message ||
        "Unable to start LinkedIn connection."
    );

    setConnecting(false);
  }
}

  async function disconnectLinkedIn() {
    if (
      !window.confirm(
        "Are you sure you want to disconnect your LinkedIn account?"
      )
    ) {
      return;
    }

    setDisconnecting(true);

    try {
      const token = getToken();

      const response = await fetch(`${API_BASE}/linkedin/disconnect`, {
        method: "DELETE",
        headers: {
          Accept: "application/json",
          Authorization: `Bearer ${token}`,
        },
      });

      let data = null;

      try {
        data = await response.json();
      } catch {
        data = null;
      }

      if (!response.ok) {
        throw new Error(
          data?.detail ||
            data?.message ||
            `Disconnect failed with status ${response.status}`
        );
      }

      await onRefresh();
    } catch (error) {
      console.error("LinkedIn disconnect error:", error);
      alert(error.message || "Unable to disconnect LinkedIn.");
    } finally {
      setDisconnecting(false);
    }
  }

  return (
    <>
      <div className="page-heading-row">
        <div>
          <h1>LinkedIn</h1>
          <p>Connect your real LinkedIn account for publishing</p>
        </div>

        <button className="outline-button" onClick={onRefresh}>
          ↻ Check Connection
        </button>
      </div>

      <section className="linkedin-page-card">
        <div className="linkedin-large-logo">in</div>

        <div className="linkedin-page-content">
          <span className="eyebrow">LINKEDIN CONNECTION</span>

          <h2>
            {user?.linkedin_connected
              ? "LinkedIn account connected"
              : "Connect your LinkedIn account"}
          </h2>

          <p>
            {user?.linkedin_connected
              ? "Your real LinkedIn account is connected to this application. You can now publish posts directly to LinkedIn."
              : "Connect your real LinkedIn account. You will be redirected to LinkedIn to log in and authorize this application."}
          </p>

          <div
            className={`connection-large ${
              user?.linkedin_connected ? "connected" : ""
            }`}
          >
            <span
              className={`connection-dot ${
                user?.linkedin_connected ? "on" : ""
              }`}
            />

            {user?.linkedin_connected
              ? "Connected"
              : "Not Connected"}
          </div>

          <div className="linkedin-actions">
            {!user?.linkedin_connected ? (
              <button
                className="publish-button"
                onClick={connectLinkedIn}
                disabled={connecting}
              >
                {connecting
                  ? "Connecting to LinkedIn..."
                  : "Connect LinkedIn"}
              </button>
            ) : (
              <>
                <button
                  className="publish-button"
                  onClick={connectLinkedIn}
                  disabled={connecting}
                >
                  {connecting
                    ? "Reconnecting..."
                    : "Reconnect LinkedIn"}
                </button>

                <button
                  className="danger-full-button"
                  onClick={disconnectLinkedIn}
                  disabled={disconnecting}
                >
                  {disconnecting
                    ? "Disconnecting..."
                    : "Disconnect LinkedIn"}
                </button>
              </>
            )}
          </div>

          {!user?.linkedin_connected && (
            <div className="connection-note">
              <strong>How connection works:</strong>

              <ol>
                <li>Click <b>Connect LinkedIn</b>.</li>
                <li>You will be redirected to LinkedIn.</li>
                <li>Log into your real LinkedIn account.</li>
                <li>LinkedIn will show the authorization screen.</li>
                <li>Click <b>Allow</b>.</li>
                <li>LinkedIn redirects back to your backend callback.</li>
                <li>Your LinkedIn access token is saved for your application user.</li>
              </ol>

              <p>
                Your frontend does not need the LinkedIn client secret.
                The client secret stays inside your backend
                <code>.env</code>.
              </p>
            </div>
          )}

          {user?.linkedin_connected && (
            <div className="connection-note success">
              <strong>LinkedIn is ready.</strong>
              <p>
                Your Publish and Scheduler functions can now use the
                LinkedIn access token stored for your account.
              </p>

              {user?.linkedin_id && (
                <p>
                  LinkedIn ID:
                  <code>{user.linkedin_id}</code>
                </p>
              )}
            </div>
          )}
        </div>
      </section>
    </>
  );
}

function SettingsPage({ user, onLogout, onRefresh }) {
  return (
    <>
      <div className="page-heading-row">
        <div>
          <h1>Settings</h1>
          <p>Account and application information</p>
        </div>

        <button className="outline-button" onClick={onRefresh}>
          ↻ Refresh
        </button>
      </div>

      <div className="settings-grid">
        <section className="panel settings-card">
          <h2>Account</h2>

          <div className="setting-row">
            <span>Name</span>
            <strong>{user?.name || "—"}</strong>
          </div>

          <div className="setting-row">
            <span>Email</span>
            <strong>{user?.email || "—"}</strong>
          </div>

          <div className="setting-row">
            <span>LinkedIn</span>
            <strong className={user?.linkedin_connected ? "text-green" : "text-muted"}>
              {user?.linkedin_connected ? "Connected" : "Not Connected"}
            </strong>
          </div>
        </section>

        <section className="panel settings-card">
          <h2>Backend</h2>

          <div className="setting-row">
            <span>API</span>
            <strong>{API_BASE}</strong>
          </div>

          <div className="setting-row">
            <span>Authentication</span>
            <strong className="text-green">JWT Bearer Token</strong>
          </div>

          <button className="danger-full-button" onClick={onLogout}>
            Logout
          </button>
        </section>
      </div>
    </>
  );
}

function ScheduleModal({
  date,
  time,
  setDate,
  setTime,
  scheduling,
  onClose,
  onSubmit,
}) {
  const minDate = new Date().toISOString().split("T")[0];

  return (
    <div className="modal-overlay" onMouseDown={onClose}>
      <div className="modal-card" onMouseDown={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <p className="eyebrow">AUTOMATION</p>
            <h2>Schedule Post</h2>
          </div>

          <button className="modal-close" onClick={onClose} disabled={scheduling}>
            ×
          </button>
        </div>

        <form onSubmit={onSubmit}>
          <label className="field-label">
            Date
            <input
              className="select-input"
              type="date"
              min={minDate}
              value={date}
              onChange={(e) => setDate(e.target.value)}
              required
            />
          </label>

          <label className="field-label">
            Time
            <input
              className="select-input"
              type="time"
              value={time}
              onChange={(e) => setTime(e.target.value)}
              required
            />
          </label>

          <div className="modal-info">
            ◷ The scheduler worker will automatically process this post at the selected time.
          </div>

          <div className="modal-actions">
            <button type="button" className="outline-button" onClick={onClose} disabled={scheduling}>
              Cancel
            </button>
            <button type="submit" className="dark-button" disabled={scheduling}>
              {scheduling ? "Scheduling..." : "◷ Schedule Post"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

function LoadingState({ text = "Loading..." }) {
  return (
    <div className="state-box">
      <div className="loader" />
      <h3>{text}</h3>
      <p>Please wait.</p>
    </div>
  );
}

function EmptyState({ icon, title, text, buttonText, onClick }) {
  return (
    <div className="state-box">
      <div className="empty-icon-large">{icon}</div>
      <h3>{title}</h3>
      <p>{text}</p>
      {buttonText && (
        <button className="dark-button" onClick={onClick}>
          {buttonText}
        </button>
      )}
    </div>
  );
}

function FullScreenLoader() {
  return (
    <div className="fullscreen-loader">
      <div className="loader" />
      <strong>Loading AI LinkedIn Autoposter...</strong>
    </div>
  );
}