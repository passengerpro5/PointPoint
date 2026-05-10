(function () {
  "use strict";

  const DATA_URL = "./data/pointpoint_public_demo.json";
  const API_BASE = String(window.POINTPOINT_API_BASE || "").replace(/\/$/, "");
  const PROJECT_ID = new URLSearchParams(window.location.search).get("project") || "default";
  const USER_ID_KEY = "pointpoint-user-id";
  const API_TIMEOUT_MS = 4500;
  const TASK_POLL_INTERVAL_MS = 1800;
  const TASK_POLL_LIMIT = 28;
  const FEEDBACK_STORAGE_KEY = `pointpoint-feedback:${PROJECT_ID}`;
  const ORANGE = "#f45b2a";
  const PALETTE = ["#6f7fe7", "#f45b2a", "#6a8bff", "#928cdb", "#9a8f85", "#b68b5d"];

  const ICONS = {
    "arrow-left": '<svg viewBox="0 0 24 24"><path d="M19 12H5M12 19l-7-7 7-7"/></svg>',
    "arrow-right": '<svg viewBox="0 0 24 24"><path d="M5 12h14M12 5l7 7-7 7"/></svg>',
    atom: '<svg viewBox="0 0 24 24"><path d="M12 12h.01"/><path d="M19.07 4.93c1.96 1.96.43 6.67-3.43 10.52s-8.56 5.39-10.52 3.43-.43-6.67 3.43-10.52 8.56-5.39 10.52-3.43Z"/><path d="M4.93 4.93c-1.96 1.96-.43 6.67 3.43 10.52s8.56 5.39 10.52 3.43.43-6.67-3.43-10.52S6.89 2.97 4.93 4.93Z"/></svg>',
    check: '<svg viewBox="0 0 24 24"><path d="m5 12 4 4L19 6"/></svg>',
    "chevron-down": '<svg viewBox="0 0 24 24"><path d="m6 9 6 6 6-6"/></svg>',
    "chevron-left": '<svg viewBox="0 0 24 24"><path d="m15 18-6-6 6-6"/></svg>',
    "chevron-right": '<svg viewBox="0 0 24 24"><path d="m9 18 6-6-6-6"/></svg>',
    "chevron-up": '<svg viewBox="0 0 24 24"><path d="m18 15-6-6-6 6"/></svg>',
    clipboard: '<svg viewBox="0 0 24 24"><path d="M9 5h6"/><path d="M9 3h6v4H9z"/><path d="M8 5H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2"/><path d="m9 14 2 2 4-5"/></svg>',
    cursor: '<svg viewBox="0 0 24 24"><path d="M4 4 20 11 13 14 10 21z"/></svg>',
    download: '<svg viewBox="0 0 24 24"><path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M5 21h14"/></svg>',
    file: '<svg viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M8 13h8M8 17h6"/></svg>',
    filter: '<svg viewBox="0 0 24 24"><path d="M3 5h18l-7 8v5l-4 2v-7z"/></svg>',
    folder: '<svg viewBox="0 0 24 24"><path d="M3 7a2 2 0 0 1 2-2h5l2 2h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>',
    import: '<svg viewBox="0 0 24 24"><path d="M12 3v12"/><path d="m8 7 4-4 4 4"/><path d="M5 13v5a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-5"/></svg>',
    link: '<svg viewBox="0 0 24 24"><path d="M10 13a5 5 0 0 0 7.07 0l2.83-2.83a5 5 0 0 0-7.07-7.07L11 4.93"/><path d="M14 11a5 5 0 0 0-7.07 0L4.1 13.83a5 5 0 0 0 7.07 7.07L13 19.07"/></svg>',
    maximize: '<svg viewBox="0 0 24 24"><path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/></svg>',
    message: '<svg viewBox="0 0 24 24"><path d="M21 11.5a8.4 8.4 0 0 1-9 8.4 8.6 8.6 0 0 1-3.7-.8L3 21l1.8-5.1a8.1 8.1 0 0 1-.8-3.6 8.5 8.5 0 1 1 17-.8Z"/></svg>',
    plus: '<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>',
    redo: '<svg viewBox="0 0 24 24"><path d="M21 7v6h-6"/><path d="M3 17a9 9 0 0 1 15-6l3 2"/></svg>',
    search: '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
    sparkles: '<svg viewBox="0 0 24 24"><path d="M12 2 9 9l-7 3 7 3 3 7 3-7 7-3-7-3z"/><path d="M19 2v4M21 4h-4M5 17v3M6.5 18.5h-3"/></svg>',
    undo: '<svg viewBox="0 0 24 24"><path d="M3 7v6h6"/><path d="M21 17A9 9 0 0 0 6 11l-3 2"/></svg>',
    upload: '<svg viewBox="0 0 24 24"><path d="M12 16V4"/><path d="m7 9 5-5 5 5"/><path d="M5 16v3a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-3"/></svg>',
    x: '<svg viewBox="0 0 24 24"><path d="M18 6 6 18M6 6l12 12"/></svg>'
  };

  const LUCIDE_NAMES = {
    "arrow-left": "ArrowLeft",
    "arrow-right": "ArrowRight",
    atom: "Atom",
    check: "Check",
    "chevron-down": "ChevronDown",
    "chevron-left": "ChevronLeft",
    "chevron-right": "ChevronRight",
    "chevron-up": "ChevronUp",
    clipboard: "ClipboardCheck",
    cursor: "MousePointer2",
    download: "Download",
    file: "FileText",
    filter: "Filter",
    folder: "Folder",
    import: "Import",
    link: "Link",
    maximize: "Maximize2",
    message: "MessageCircle",
    plus: "Plus",
    redo: "Redo2",
    search: "Search",
    sparkles: "Sparkles",
    undo: "Undo2",
    upload: "Upload",
    x: "X"
  };

  const els = {};

  const state = {
    payload: null,
    books: [],
    nodes: [],
    edges: [],
    decisions: [],
    graph: null,
    graphVisible: false,
    projectId: PROJECT_ID,
    dataSource: "loading",
    apiOnline: false,
    uploads: [],
    ragResult: null,
    ragLoading: false,
    currentView: "projects",
    rightMode: "documents",
    rightOpen: true,
    directoryOpen: false,
    mode: "select",
    quickExpanded: false,
    manualNodeCreated: false,
    entityType: "概念"
  };

  document.addEventListener("DOMContentLoaded", init);

  function init() {
    cacheElements();
    installIcons();
    bindEvents();
    setMode(state.mode);
    renderDocumentsPane();
    setRightTool("documentsButton");
    syncRightLayoutState();
    setDirectoryOpen(false);
    renderKnowledgeDirectory();
    renderQuickExtract();
    if (state.currentView === "projects") {
      showProjects();
    } else {
      showWorkspace();
    }
    loadData();
    window.__pointPointApp = {
      showProjects,
      showWorkspace,
      openDocuments,
      openReview,
      revealGraph
    };
  }

  function cacheElements() {
    [
      "brandHome", "projectsView", "workspaceView", "newProjectButton",
      "brandHome", "backToProjects", "workspaceTitle", "workspaceCounts", "nodeSearch",
      "importButton", "documentsButton", "reviewButton", "workspaceGrid", "rightPane",
      "knowledgeDirectory", "directoryRail", "directoryContent",
      "graphStage", "emptyGraph", "emptyGraphHint", "quickExtract", "quickHeader",
      "quickText", "charCount", "extractButton", "connectToast", "manualNode",
      "addNodeModal", "addNodeForm", "closeNodeModal", "nodeLabel",
      "entityTypeButton", "entityTypeLabel", "entityTypeMenu", "cancelNodeButton",
      "confirmNodeButton", "addPropertyButton", "exportButton", "exportMenu", "forceButton", "forceMenu",
      "sampleGraph"
    ].forEach((id) => {
      els[id] = document.getElementById(id);
    });
  }

  function installIcons(root = document) {
    root.querySelectorAll("[data-icon]").forEach((slot) => {
      const name = slot.getAttribute("data-icon");
      const lucideIcon = createLucideIcon(name);
      slot.innerHTML = "";
      if (lucideIcon) {
        slot.appendChild(lucideIcon);
      } else {
        slot.innerHTML = ICONS[name] || "";
      }
      slot.classList.add("ui-icon");
    });
  }

  function createLucideIcon(name) {
    const lucideName = LUCIDE_NAMES[name];
    const iconNode = lucideName && (window.lucide?.icons?.[lucideName] || window.lucide?.[lucideName]);
    if (!iconNode || !window.lucide?.createElement) return null;
    try {
      const svg = window.lucide.createElement(iconNode);
      svg.setAttribute("aria-hidden", "true");
      svg.classList.add("ui-icon-svg");
      return svg;
    } catch (_) {
      return null;
    }
  }

  function bindEvents() {
    els.brandHome.addEventListener("click", showProjects);
    els.backToProjects.addEventListener("click", showProjects);
    els.newProjectButton.addEventListener("click", () => {
      showWorkspace();
    });
    document.querySelectorAll("[data-open-workspace]").forEach((button) => {
      button.addEventListener("click", showWorkspace);
    });
    document.querySelectorAll("[data-mode]").forEach((button) => {
      button.addEventListener("click", () => setMode(button.dataset.mode));
    });
    els.closeNodeModal.addEventListener("click", closeAddNodeModal);
    els.cancelNodeButton.addEventListener("click", closeAddNodeModal);
    els.addNodeForm.addEventListener("submit", handleAddNodeSubmit);
    els.nodeLabel.addEventListener("input", updateAddNodeButton);
    els.addPropertyButton.addEventListener("click", addPropertyRow);
    els.entityTypeButton.addEventListener("click", () => {
      els.entityTypeMenu.classList.toggle("hidden");
    });
    els.entityTypeMenu.querySelectorAll("[data-type]").forEach((button) => {
      button.addEventListener("click", () => setEntityType(button.dataset.type));
    });
    els.manualNode.addEventListener("click", openNodeInspector);
    els.directoryRail.addEventListener("click", () => setDirectoryOpen(true));
    els.documentsButton.addEventListener("click", () => toggleRightPane("documents"));
    els.reviewButton.addEventListener("click", () => toggleRightPane("review"));
    els.exportButton.addEventListener("click", () => togglePopover(els.exportMenu, els.exportButton));
    els.forceButton.addEventListener("click", () => togglePopover(els.forceMenu, els.forceButton));
    els.importButton.addEventListener("click", () => {
      openDocuments();
      pulseTarget("#documentsButton");
    });
    els.quickHeader.addEventListener("click", () => {
      state.quickExpanded = !state.quickExpanded;
      renderQuickExtract();
    });
    els.quickText.addEventListener("input", renderQuickExtract);
    els.extractButton.addEventListener("click", handleRagQuery);
    els.nodeSearch.addEventListener("input", handleSearch);
    document.addEventListener("keydown", handleKeydown);
    document.addEventListener("click", handleGlobalClick);
    window.addEventListener("resize", debounce(() => {
      if (state.graph && state.graphVisible) fitGraph();
    }, 120));
  }

  async function loadData() {
    let payload = null;
    if (shouldUseApi()) {
      try {
        payload = await loadApiPayload();
        state.dataSource = "api";
        state.apiOnline = true;
      } catch (apiError) {
        state.apiOnline = false;
        console.info("PointPoint API unavailable, using static demo payload:", apiError);
      }
    }

    if (!payload) {
      state.apiOnline = false;
      try {
        payload = await loadStaticPayload();
        state.dataSource = "static";
      } catch (staticError) {
        state.payload = null;
        state.books = [];
        state.nodes = [];
        state.edges = [];
        state.decisions = [];
        state.dataSource = "empty";
        renderWorkspaceMeta();
        renderKnowledgeDirectory();
        renderSampleGraph();
        console.warn("PointPoint data unavailable:", staticError);
        return;
      }
    }

    try {
      hydrate(payload);
      renderWorkspaceMeta();
      renderKnowledgeDirectory();
      renderSampleGraph();
      if (state.rightMode === "review") renderReviewPane();
      if (state.graphVisible) revealGraph();
    } catch (hydrateError) {
      console.warn("PointPoint payload shape is invalid:", hydrateError);
    }
  }

  function shouldUseApi() {
    const params = new URLSearchParams(window.location.search);
    return params.get("api") === "1"
      || window.POINTPOINT_API_ENABLED === true
      || window.location.port === "8789"
      || window.location.port === "8000";
  }

  async function loadApiPayload() {
    const projectPath = `/api/projects/${encodeURIComponent(state.projectId)}/graph`;
    const candidates = state.projectId === "default"
      ? ["/api/demo", projectPath]
      : [projectPath, "/api/demo"];
    let lastError = null;
    for (const path of candidates) {
      try {
        return unwrapPayload(await apiJson(path));
      } catch (error) {
        lastError = error;
      }
    }
    throw lastError || new Error("No API payload candidate succeeded");
  }

  async function loadStaticPayload() {
    const response = await fetch(`${DATA_URL}?t=${Date.now()}`, { cache: "no-store" });
    if (!response.ok) throw new Error(`Static payload HTTP ${response.status}`);
    return response.json();
  }

  function hydrate(payload) {
    state.payload = payload;
    state.books = (payload.books || []).map((book, index) => ({
      id: String(book.id || book.bookId || `book-${index + 1}`),
      title: book.title || book.name || `Book ${index + 1}`,
      pages: Number(book.pages || 0),
      chunks: Number(book.chunks || 0),
      color: book.color || PALETTE[index % PALETTE.length]
    }));
    state.nodes = (payload.graph?.nodes || []).map((node, index) => ({
      id: String(node.id || `node-${index + 1}`),
      label: node.label || node.name || node.title || `Node ${index + 1}`,
      type: node.type || "concept",
      bookIds: Array.isArray(node.bookIds) ? node.bookIds : [],
      bookTitles: Array.isArray(node.bookTitles) ? node.bookTitles : [],
      conceptType: node.conceptType || node.concept_type || "",
      pages: Array.isArray(node.pages) ? node.pages : [],
      importance: Number(node.importance || 0.4),
      frequency: Number(node.frequency || 1),
      excerpt: node.excerpt || node.quote || "",
      status: node.status || "active"
    }));
    state.edges = (payload.graph?.edges || []).map((edge, index) => ({
      id: String(edge.id || `edge-${index + 1}`),
      source: String(edge.source || edge.from || ""),
      target: String(edge.target || edge.to || ""),
      label: edge.label || edge.type || ""
    })).filter((edge) => edge.source && edge.target);
    state.decisions = (payload.integration?.decisions || []).map((decision, index) => ({
      id: String(decision.id || `decision-${index + 1}`),
      title: decision.title || decision.summary || `Extraction ${index + 1}`,
      action: String(decision.action || "keep").toLowerCase(),
      reason: decision.reason || decision.rationale || "",
      confidence: Number(decision.confidence || 0),
      teacherStatus: decision.teacherStatus || decision.teacher_status || "pending",
      feedbackHistory: Array.isArray(decision.feedbackHistory) ? decision.feedbackHistory : []
    }));
    applyLocalFeedback();
  }

  async function apiJson(path, options = {}, timeoutMs = API_TIMEOUT_MS) {
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), timeoutMs);
    const headers = new Headers(options.headers || {});
    headers.set("X-PointPoint-User", getUserId());
    const hasBody = options.body !== undefined && !(options.body instanceof FormData);
    if (hasBody && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
    try {
      const response = await fetch(apiUrl(path), {
        ...options,
        headers,
        signal: controller.signal
      });
      const text = await response.text();
      const body = text ? JSON.parse(text) : {};
      if (!response.ok) throw new Error(body?.error || body?.message || `HTTP ${response.status}`);
      return body;
    } finally {
      window.clearTimeout(timer);
    }
  }

  function unwrapPayload(body) {
    if (body?.payload) return body.payload;
    if (body?.data?.payload) return body.data.payload;
    if (body?.data?.graph || body?.data?.integration) return body.data;
    if (body?.graph || body?.integration) return body;
    throw new Error("API payload missing graph/integration fields");
  }

  function apiUrl(path) {
    if (/^https?:\/\//i.test(path)) return path;
    return `${API_BASE}${path}`;
  }

  function getUserId() {
    try {
      let value = window.localStorage.getItem(USER_ID_KEY);
      if (!value) {
        value = `user-${Math.random().toString(16).slice(2)}-${Date.now().toString(36)}`;
        window.localStorage.setItem(USER_ID_KEY, value);
      }
      return value;
    } catch (_) {
      return "browser";
    }
  }

  function applyLocalFeedback() {
    const saved = readFeedbackCache();
    state.decisions = state.decisions.map((decision) => {
      const local = saved[decision.id];
      if (!local) return decision;
      return {
        ...decision,
        action: local.action || decision.action,
        teacherStatus: local.teacherStatus || "saved-offline",
        feedbackHistory: [
          ...decision.feedbackHistory,
          {
            by: local.by || "local-teacher",
            at: local.at,
            note: local.note || "",
            status: local.teacherStatus || "saved-offline",
            offline: true
          }
        ]
      };
    });
  }

  function readFeedbackCache() {
    try {
      return JSON.parse(window.localStorage.getItem(FEEDBACK_STORAGE_KEY) || "{}");
    } catch (_) {
      return {};
    }
  }

  function writeFeedbackCache(decisionId, patch) {
    const saved = readFeedbackCache();
    saved[decisionId] = { ...(saved[decisionId] || {}), ...patch };
    window.localStorage.setItem(FEEDBACK_STORAGE_KEY, JSON.stringify(saved));
  }

  function renderWorkspaceMeta() {
    els.workspaceTitle.textContent = "病理学";
    if (state.graphVisible) {
      els.workspaceCounts.textContent = `${state.nodes.length} 个节点 · ${state.edges.length}条边`;
      return;
    }
    els.workspaceCounts.textContent = "0 个节点 · 0条边";
  }

  function setDirectoryOpen(open) {
    state.directoryOpen = Boolean(open);
    els.workspaceGrid.classList.toggle("left-collapsed", !state.directoryOpen);
    els.knowledgeDirectory.setAttribute("aria-expanded", String(state.directoryOpen));
    els.directoryRail.setAttribute("aria-expanded", String(state.directoryOpen));
    els.directoryRail.setAttribute("aria-label", state.directoryOpen ? "知识目录已展开" : "展开知识目录");
    els.directoryContent.setAttribute("aria-hidden", String(!state.directoryOpen));
    if (state.graph && state.graphVisible) window.setTimeout(fitGraph, 200);
  }

  function renderKnowledgeDirectory() {
    const stats = state.payload?.atomic?.stats || {};
    const knowledgeCount = Number(stats.knowledge_points || state.payload?.atomic?.knowledgePoints?.length || 0);
    const imageCount = Number(stats.image_figures || state.payload?.atomic?.imageFigures?.length || 0);
    const chapters = buildDirectoryChapters();
    const books = state.books.length ? state.books : [{ id: "empty-book", title: "等待教材", pages: 0, chunks: 0, color: PALETTE[0] }];
    const conceptRows = state.nodes.slice(0, 8);
    const decisionRows = state.decisions.slice(0, 6);

    els.directoryContent.innerHTML = `
      <div class="panel-title directory-title">
        <h2><span data-icon="folder"></span> 知识目录</h2>
        <button class="icon-button subtle" type="button" data-collapse-directory aria-label="折叠知识目录">
          <span data-icon="chevron-left"></span>
        </button>
      </div>
      <div class="directory-body">
        <div class="directory-summary" aria-label="知识目录统计">
          <div><strong>${state.books.length || 0}</strong><span>教材</span></div>
          <div><strong>${knowledgeCount}</strong><span>知识点</span></div>
          <div><strong>${imageCount}</strong><span>图片</span></div>
        </div>
        <section class="directory-section">
          <div class="directory-section-head"><h3>教材</h3><span>${state.books.length || 0}</span></div>
          <div class="directory-list">
            ${books.map((book, index) => `
              <button class="directory-row" type="button" data-directory-book="${escapeHtml(book.id)}">
                <i class="directory-dot" style="background:${safeColor(book.color, PALETTE[index % PALETTE.length])}"></i>
                <span>
                  <strong>${escapeHtml(book.title)}</strong>
                  <em>${book.pages ? `${book.pages} 页 · ` : ""}${book.chunks ? `${book.chunks} 段` : "待解析"}</em>
                </span>
              </button>
            `).join("")}
          </div>
        </section>
        <section class="directory-section">
          <div class="directory-section-head"><h3>章节</h3><span>${chapters.length}</span></div>
          <div class="directory-list">
            ${chapters.length ? chapters.slice(0, 8).map((chapter) => `
              <button class="directory-row compact" type="button" data-directory-chapter="${escapeHtml(chapter.key)}">
                <span data-icon="file"></span>
                <span>
                  <strong>${escapeHtml(chapter.title)}</strong>
                  <em>${escapeHtml(chapter.bookTitle)}${chapter.pageLabel ? ` · ${escapeHtml(chapter.pageLabel)}` : ""} · ${chapter.count} 段</em>
                </span>
              </button>
            `).join("") : `<p class="directory-empty">暂无章节索引。</p>`}
          </div>
        </section>
        <section class="directory-section">
          <div class="directory-section-head"><h3>核心概念</h3><span>${state.nodes.length}</span></div>
          <div class="directory-list">
            ${conceptRows.length ? conceptRows.map((node) => `
              <button class="directory-row compact" type="button" data-directory-node="${escapeHtml(node.id)}">
                <span data-icon="atom"></span>
                <span>
                  <strong>${escapeHtml(node.label)}</strong>
                  <em>${escapeHtml(node.conceptType || node.type)} · ${(node.importance * 100).toFixed(0)}%</em>
                </span>
              </button>
            `).join("") : `<p class="directory-empty">暂无核心概念。</p>`}
          </div>
        </section>
        <section class="directory-section">
          <div class="directory-section-head"><h3>整合决策</h3><span>${state.decisions.length}</span></div>
          <div class="directory-list">
            ${decisionRows.length ? decisionRows.map((decision) => `
              <button class="directory-row compact" type="button" data-directory-decision="${escapeHtml(decision.id)}">
                <span class="decision-chip ${escapeHtml(decision.action)}">${escapeHtml(decision.action)}</span>
                <span>
                  <strong>${escapeHtml(decision.title)}</strong>
                  <em>confidence ${(decision.confidence * 100).toFixed(0)}%</em>
                </span>
              </button>
            `).join("") : `<p class="directory-empty">暂无整合决策。</p>`}
          </div>
        </section>
      </div>
    `;
    installIcons(els.directoryContent);
    els.directoryContent.querySelector("[data-collapse-directory]").addEventListener("click", () => setDirectoryOpen(false));
    els.directoryContent.querySelectorAll("[data-directory-node]").forEach((button) => {
      button.addEventListener("click", () => focusDirectoryNode(button.dataset.directoryNode));
    });
    els.directoryContent.querySelectorAll("[data-directory-chapter], [data-directory-book], [data-directory-decision]").forEach((button) => {
      button.addEventListener("click", revealGraph);
    });
  }

  function buildDirectoryChapters() {
    const map = new Map();
    (state.payload?.chunks || []).forEach((chunk) => {
      const title = chunk.chapter || "未分章";
      const bookTitle = chunk.bookTitle || "教材";
      const key = `${bookTitle}:${title}`;
      const entry = map.get(key) || { key, title, bookTitle, count: 0, pages: new Set() };
      entry.count += 1;
      if (chunk.page) entry.pages.add(Number(chunk.page));
      map.set(key, entry);
    });
    return Array.from(map.values()).map((entry) => ({
      ...entry,
      pageLabel: formatPageLabel(Array.from(entry.pages).filter(Number.isFinite))
    }));
  }

  function formatPageLabel(pages) {
    if (!pages.length) return "";
    const sorted = pages.sort((a, b) => a - b);
    const first = sorted[0];
    const last = sorted[sorted.length - 1];
    return first === last ? `p.${first}` : `p.${first}-${last}`;
  }

  function focusDirectoryNode(nodeId) {
    const node = state.nodes.find((item) => item.id === nodeId);
    if (!node) return;
    revealGraph();
    els.nodeSearch.value = node.label;
  }

  function safeColor(value, fallback) {
    const color = String(value || "").trim();
    return /^#[0-9a-f]{3,8}$/i.test(color) ? color : fallback;
  }

  function showProjects() {
    state.currentView = "projects";
    document.body.classList.add("projects-mode");
    els.projectsView.classList.remove("hidden");
    els.workspaceView.classList.add("hidden");
    renderSampleGraph();
  }

  function showWorkspace() {
    state.currentView = "workspace";
    document.body.classList.remove("projects-mode");
    els.projectsView.classList.add("hidden");
    els.workspaceView.classList.remove("hidden");
    renderWorkspaceMeta();
  }

  function setMode(mode) {
    state.mode = mode;
    document.querySelectorAll("[data-mode]").forEach((button) => {
      button.classList.toggle("active", button.dataset.mode === mode);
    });
    if (mode === "add") {
      openAddNodeModal();
      els.emptyGraphHint.textContent = "点击工具栏中的“添加节点”开始构建图表。";
    } else if (mode === "connect") {
      els.emptyGraphHint.textContent = "单击目标节点即可创建关系。";
      if (state.manualNodeCreated) showConnectToast();
    } else {
      els.emptyGraphHint.textContent = "点击工具栏中的“添加节点”开始构建图表。";
    }
  }

  function toggleRightPane(mode) {
    if (state.rightOpen && state.rightMode === mode) {
      closeRightPane();
      return;
    }
    if (mode === "review") {
      openReview();
      return;
    }
    openDocuments();
  }

  function openDocuments() {
    state.rightMode = "documents";
    state.rightOpen = true;
    syncRightLayoutState();
    setRightTool("documentsButton");
    renderDocumentsPane();
    scheduleWorkspaceFit();
  }

  function openReview() {
    state.rightMode = "review";
    state.rightOpen = true;
    syncRightLayoutState();
    setRightTool("reviewButton");
    renderReviewPane();
    scheduleWorkspaceFit();
  }

  function closeRightPane() {
    state.rightOpen = false;
    syncRightLayoutState();
    els.documentsButton.classList.remove("active-orange");
    els.reviewButton.classList.remove("active-orange");
    setRightToolState();
    scheduleWorkspaceFit();
  }

  function syncRightLayoutState() {
    const grid = els.workspaceGrid;
    grid.classList.toggle("right-collapsed", !state.rightOpen);
    grid.classList.toggle("documents-open", state.rightOpen && state.rightMode === "documents");
    grid.classList.toggle("review-open", state.rightOpen && state.rightMode === "review");
    grid.classList.toggle("node-open", state.rightOpen && state.rightMode === "node");
    grid.classList.toggle("documents-closed", !state.rightOpen && state.rightMode === "documents");
    grid.classList.toggle("review-closed", !state.rightOpen && state.rightMode === "review");
  }

  function scheduleWorkspaceFit() {
    if (!state.graph || !state.graphVisible) return;
    window.setTimeout(fitGraph, 220);
  }

  function setRightTool(activeId) {
    [els.documentsButton, els.reviewButton].forEach((button) => button.classList.remove("active-orange"));
    els[activeId].classList.add("active-orange");
    setRightToolState(activeId);
  }

  function setRightToolState(activeId = "") {
    [
      ["documentsButton", "documents"],
      ["reviewButton", "review"]
    ].forEach(([id, mode]) => {
      const button = els[id];
      const expanded = Boolean(state.rightOpen && state.rightMode === mode && activeId === id);
      button.setAttribute("aria-expanded", expanded ? "true" : "false");
      button.setAttribute("aria-controls", "rightPane");
    });
  }

  function renderDocumentsPane() {
    const uploadedMarkup = state.uploads.length
      ? state.uploads.map((file) => `
        <div class="file-card ${file.error ? "error" : ""}">
          <strong class="file-name">${escapeHtml(file.name)}</strong>
          <p class="review-meta">${escapeHtml(formatBytes(file.size))} · ${escapeHtml(file.message || uploadStatusLabel(file.status))}</p>
        </div>
      `).join("")
      : `
        <div class="uploaded-empty">
          <span data-icon="upload"></span>
          <strong>还没有上传文件</strong>
          <p>在上方上传 PDF、DOCX 或 TXT 文件</p>
        </div>
      `;
    els.rightPane.className = "right-pane documents-pane";
    els.rightPane.innerHTML = `
      <div class="right-title">
        <h2>文件</h2>
        <button class="icon-button subtle" type="button" data-close-right aria-label="关闭文件">
          <span data-icon="x"></span>
        </button>
      </div>
      <div class="right-pane-body documents-body">
        <div class="upload-zone">
          <span data-icon="upload"></span>
          <strong>拖放文件</strong>
          <p>或 <button type="button" class="link-button" data-browse-files>浏览</button></p>
          <p>PDF、DOCX、TXT · 最大 10 MB</p>
          <p class="upload-hint">上传后调用后端解析接口；离线时保留演示数据。</p>
          <input data-file-input type="file" multiple accept=".pdf,.docx,.txt,.md,application/pdf,text/plain" hidden>
        </div>
        <hr>
        <h3>已上传文件</h3>
        <div class="review-list">${uploadedMarkup}</div>
      </div>
    `;
    installIcons(els.rightPane);
    els.rightPane.querySelector("[data-close-right]").addEventListener("click", closeRightPane);
    const input = els.rightPane.querySelector("[data-file-input]");
    const zone = els.rightPane.querySelector(".upload-zone");
    els.rightPane.querySelector("[data-browse-files]").addEventListener("click", () => input.click());
    input.addEventListener("change", () => handleUploadFiles(Array.from(input.files || [])));
    zone.addEventListener("dragover", (event) => {
      event.preventDefault();
      zone.classList.add("is-dragging");
    });
    zone.addEventListener("dragleave", () => zone.classList.remove("is-dragging"));
    zone.addEventListener("drop", (event) => {
      event.preventDefault();
      zone.classList.remove("is-dragging");
      handleUploadFiles(Array.from(event.dataTransfer?.files || []));
    });
  }

  function renderReviewPane() {
    const suggestions = state.payload?.rag?.suggestedQuestions || [];
    const ragMarkup = state.ragResult ? `
      <div class="review-card rag-card">
        <strong class="review-title">${escapeHtml(state.ragResult.question || "RAG 查询结果")}</strong>
        <p class="review-meta">${escapeHtml(state.ragResult.answer || "")}</p>
        ${(state.ragResult.citations || []).slice(0, 4).map((citation) => `
          <p class="citation-row">${escapeHtml(formatCitation(citation))}</p>
        `).join("")}
      </div>
    ` : `
      <div class="review-card rag-card">
        <strong class="review-title">RAG 查询</strong>
        <p class="review-meta">在左下角输入问题，优先调用后端 RAG；后端不可用时使用当前静态 payload 的短摘录兜底。</p>
        ${suggestions.slice(0, 3).map((question) => `<button class="review-filter-select rag-suggestion" type="button" data-rag-question="${escapeHtml(question)}">${escapeHtml(question)}</button>`).join("")}
      </div>
    `;
    const decisionMarkup = state.decisions.length ? state.decisions.slice(0, 12).map((decision) => `
      <article class="review-item decision-row" data-decision-id="${escapeHtml(decision.id)}">
        <span class="review-badge">${escapeHtml(decision.action)}</span>
        <div>
          <strong>${escapeHtml(decision.title)}</strong>
          <p>${escapeHtml(decision.reason)}</p>
          <p class="review-meta">confidence ${(decision.confidence * 100).toFixed(0)}% · ${escapeHtml(decision.teacherStatus || "pending")}</p>
          <textarea class="feedback-note" rows="2" placeholder="教师反馈：改写、恢复或确认这个整合决策..."></textarea>
          <div class="review-actions">
            <button type="button" class="accept" data-feedback-action="merge">merge</button>
            <button type="button" data-feedback-action="keep">keep</button>
            <button type="button" class="reject" data-feedback-action="remove">remove</button>
          </div>
        </div>
      </article>
    `).join("") : `
      <div class="review-empty-state">
        <span data-icon="folder"></span>
        <strong>无需审核任何提取物</strong>
        <p>上传文档以开始提取实体和关系。</p>
      </div>
    `;
    els.rightPane.className = "right-pane review-pane";
    els.rightPane.innerHTML = `
      <div class="right-title">
        <h2>评论摘录</h2>
        <button class="icon-button subtle" type="button" data-close-right aria-label="关闭审查">
          <span data-icon="x"></span>
        </button>
      </div>
      <div class="review-panel-controls">
        <div class="review-count-row">
          <strong>${state.decisions.length} 个</strong><span>整合决策</span>
          <button class="review-reset-button" type="button"><span data-icon="filter"></span> 重置</button>
        </div>
        <label class="review-search-wrap">
          <span data-icon="search"></span>
          <input class="review-search" type="search" placeholder="搜索标签...">
        </label>
        <div class="review-tabs">
          <button type="button" class="active">全部</button>
          <button type="button">实体</button>
          <button type="button">关系</button>
        </div>
        <div class="review-filter-row">
          <button class="review-filter-select" type="button">待办的 <span data-icon="chevron-up"></span></button>
          <button class="review-filter-select" type="button">信心 <span data-icon="chevron-up"></span></button>
        </div>
      </div>
      <div class="review-list">${ragMarkup}${decisionMarkup}</div>
    `;
    installIcons(els.rightPane);
    els.rightPane.querySelector("[data-close-right]").addEventListener("click", closeRightPane);
    els.rightPane.querySelectorAll("[data-rag-question]").forEach((button) => {
      button.addEventListener("click", () => {
        els.quickText.value = button.dataset.ragQuestion || "";
        state.quickExpanded = true;
        renderQuickExtract();
        els.quickText.focus();
      });
    });
    els.rightPane.querySelectorAll("[data-feedback-action]").forEach((button) => {
      button.addEventListener("click", () => handleFeedbackSubmit(button));
    });
  }

  function openAddNodeModal() {
    closePopovers();
    els.addNodeModal.classList.remove("hidden");
    els.addNodeModal.setAttribute("aria-hidden", "false");
    updateAddNodeButton();
    els.nodeLabel.focus();
  }

  function closeAddNodeModal() {
    els.addNodeModal.classList.add("hidden");
    els.addNodeModal.setAttribute("aria-hidden", "true");
    els.entityTypeMenu.classList.add("hidden");
  }

  function updateAddNodeButton() {
    els.confirmNodeButton.disabled = !els.nodeLabel.value.trim();
  }

  function addPropertyRow() {
    const row = document.createElement("div");
    row.className = "property-row";
    row.innerHTML = `
      <input type="text" aria-label="属性名" placeholder="属性名">
      <input type="text" aria-label="属性值" placeholder="属性值">
      <button class="icon-button subtle" type="button" aria-label="删除属性"><span data-icon="x"></span></button>
    `;
    els.addPropertyButton.before(row);
    installIcons(row);
    row.querySelector("button").addEventListener("click", () => row.remove());
    row.querySelector("input").focus();
  }

  function setEntityType(type) {
    state.entityType = type;
    els.entityTypeLabel.textContent = type;
    els.entityTypeMenu.querySelectorAll("[data-type]").forEach((button) => {
      const selected = button.dataset.type === type;
      button.classList.toggle("selected", selected);
      const oldIcon = button.querySelector("[data-icon]");
      if (oldIcon) oldIcon.remove();
      if (selected) {
        const icon = document.createElement("span");
        icon.setAttribute("data-icon", "check");
        button.appendChild(icon);
      }
    });
    els.entityTypeMenu.classList.add("hidden");
    installIcons(els.entityTypeMenu);
  }

  function handleAddNodeSubmit(event) {
    event.preventDefault();
    const label = els.nodeLabel.value.trim() || "病理学";
    createManualNode(label);
    closeAddNodeModal();
  }

  function createManualNode(label) {
    state.manualNodeCreated = true;
    els.manualNode.querySelector("strong").textContent = label;
    els.manualNode.classList.remove("hidden");
    els.emptyGraph.classList.add("hidden");
    els.quickExtract.classList.add("collapsed");
    state.quickExpanded = false;
    renderKnowledgeDirectory();
    renderQuickExtract();
    els.workspaceCounts.textContent = "1 个节点 · 0条边";
    setMode("connect");
    showConnectToast();
    openNodeInspector();
  }

  function openNodeInspector() {
    state.rightMode = "node";
    state.rightOpen = true;
    syncRightLayoutState();
    els.documentsButton.classList.remove("active-orange");
    els.reviewButton.classList.remove("active-orange");
    setRightToolState();
    els.rightPane.className = "right-pane node-inspector";
    els.rightPane.innerHTML = `
      <div class="node-inspector-head">
        <div>
          <h2>病理学</h2>
          <div class="inspector-pills">
            <span class="inspector-pill">文档</span>
            <span class="inspector-pill">手动的</span>
          </div>
        </div>
        <div class="node-inspector-actions">
          <button class="icon-button subtle" type="button" aria-label="编辑"><span data-icon="file"></span></button>
          <button class="icon-button subtle" type="button" aria-label="删除"><span data-icon="x"></span></button>
          <button class="icon-button subtle" type="button" data-close-right aria-label="关闭"><span data-icon="x"></span></button>
        </div>
      </div>
      <div class="node-inspector-body"><p class="inspector-empty">暂无连接。</p></div>
    `;
    installIcons(els.rightPane);
    els.rightPane.querySelector("[data-close-right]").addEventListener("click", closeRightPane);
    scheduleWorkspaceFit();
  }

  function showConnectToast() {
    els.connectToast.classList.remove("hidden");
    window.clearTimeout(showConnectToast.timer);
    showConnectToast.timer = window.setTimeout(() => {
      els.connectToast.classList.add("hidden");
    }, 4200);
  }

  async function togglePopover(menu, anchor) {
    const willOpen = menu.classList.contains("hidden");
    closePopovers();
    if (!willOpen) return;
    menu.classList.remove("hidden");
    installIcons(menu);
    if (window.FloatingUIDOM?.computePosition) {
      const { computePosition, flip, offset, shift } = window.FloatingUIDOM;
      const { x, y } = await computePosition(anchor, menu, {
        placement: "bottom-end",
        middleware: [offset(10), flip(), shift({ padding: 18 })]
      });
      Object.assign(menu.style, { left: `${x}px`, top: `${y}px` });
      return;
    }
    const rect = anchor.getBoundingClientRect();
    menu.style.top = `${rect.bottom + 10}px`;
    menu.style.left = `${Math.min(window.innerWidth - menu.offsetWidth - 18, Math.max(18, rect.left - menu.offsetWidth + rect.width + 8))}px`;
  }

  function closePopovers() {
    els.exportMenu.classList.add("hidden");
    els.forceMenu.classList.add("hidden");
  }

  function handleGlobalClick(event) {
    if (event.target.closest("#exportButton, #forceButton, #exportMenu, #forceMenu, #entityTypeButton, #entityTypeMenu")) return;
    closePopovers();
    els.entityTypeMenu.classList.add("hidden");
  }

  async function handleUploadFiles(files) {
    if (!files.length) return;
    for (const file of files) {
      const item = {
        id: `upload-${Date.now()}-${Math.random().toString(16).slice(2)}`,
        name: file.name,
        size: file.size,
        status: "queued",
        message: "等待上传"
      };
      state.uploads.unshift(item);
      renderDocumentsPane();
      try {
        await uploadFile(file, item.id);
      } catch (error) {
        updateUpload(item.id, {
          status: "offline-fallback",
          error: true,
          message: `后端不可用，已保留静态图谱兜底：${error.message || error}`
        });
        revealGraph();
      }
    }
  }

  async function uploadFile(file, uploadId) {
    await ensureWritableProject();
    updateUpload(uploadId, { status: "uploading", message: "正在调用上传接口" });
    const response = await uploadToFirstAvailableEndpoint(file, [
      `/api/projects/${encodeURIComponent(state.projectId)}/textbooks`
    ]);
    updateUpload(uploadId, { status: "processing", message: "上传完成，正在生成图谱" });
    const task = await apiJson(`/api/projects/${encodeURIComponent(state.projectId)}/tasks/generate-graph`, {
      method: "POST",
      body: JSON.stringify({})
    }, 20000);
    const taskId = task.task_id || task.taskId || task.id;
    const statusUrl = task.status_url || task.statusUrl;
    const payload = response.payload || response.graph || response.data?.payload;
    if (payload) {
      applyUploadedPayload(payload);
      updateUpload(uploadId, { status: "done", error: false, message: "解析完成，图谱已更新" });
      return;
    }
    if (!taskId && !statusUrl) {
      updateUpload(uploadId, { status: "done", error: false, message: "上传完成，等待后端刷新图谱" });
      return;
    }
    await pollTask({ taskId, statusUrl, uploadId });
  }

  async function ensureWritableProject() {
    if (state.projectId !== "default") return;
    const project = await apiJson("/api/projects", {
      method: "POST",
      body: JSON.stringify({
        name: "Uploaded textbook graph",
        description: "Runtime project created from the browser upload flow."
      })
    }, 12000);
    const id = project.id || project.data?.id;
    if (!id) throw new Error("Project API did not return an id");
    state.projectId = id;
  }

  async function uploadToFirstAvailableEndpoint(file, paths) {
    let lastError = null;
    for (const path of paths) {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("project_id", state.projectId);
      try {
        return await apiJson(path, { method: "POST", body: formData }, 30000);
      } catch (error) {
        lastError = error;
      }
    }
    throw lastError || new Error("Upload API unavailable");
  }

  async function pollTask({ taskId, statusUrl, uploadId }) {
    for (let index = 0; index < TASK_POLL_LIMIT; index += 1) {
      updateUpload(uploadId, { status: "processing", message: `解析中，轮询第 ${index + 1} 次` });
      await sleep(TASK_POLL_INTERVAL_MS);
      const path = statusUrl || `/api/tasks/${encodeURIComponent(taskId)}`;
      const body = await apiJson(path);
      const status = String(body.status || body.state || body.data?.status || "").toLowerCase();
      if (["failed", "error", "cancelled"].includes(status)) throw new Error(body.error || body.message || "Task failed");
      const payload = body.payload || body.result?.payload || body.data?.payload || body.graph || body.result?.graph;
      if (payload || ["done", "success", "completed", "complete"].includes(status)) {
        if (payload) applyUploadedPayload(payload);
        if (!payload) await refreshProjectGraph();
        updateUpload(uploadId, { status: "done", error: false, message: "解析完成，图谱已更新" });
        return;
      }
    }
    throw new Error("Task polling timed out");
  }

  function applyUploadedPayload(payload) {
    const nextPayload = payload?.nodes && payload?.edges
      ? { ...(state.payload || {}), graph: payload }
      : (payload?.graph || payload?.integration ? payload : unwrapPayload(payload));
    hydrate(nextPayload);
    renderWorkspaceMeta();
    renderSampleGraph();
    revealGraph();
    if (state.rightMode === "review") renderReviewPane();
  }

  function updateUpload(uploadId, patch) {
    state.uploads = state.uploads.map((item) => item.id === uploadId ? { ...item, ...patch } : item);
    if (state.rightMode === "documents") renderDocumentsPane();
  }

  async function handleRagQuery() {
    const question = els.quickText.value.trim();
    if (!question || state.ragLoading) return;
    state.ragLoading = true;
    renderQuickExtract();
    try {
      const body = await tryApiCandidates([
        [`/api/projects/${encodeURIComponent(state.projectId)}/rag/query`, {
          method: "POST",
          body: JSON.stringify({ question, top_k: 5 })
        }, 20000],
        ["/api/rag/query", {
          method: "POST",
          body: JSON.stringify({ query: question, question, project_id: state.projectId })
        }, 20000],
        ["/api/rag", {
          method: "POST",
          body: JSON.stringify({ query: question, question, project_id: state.projectId })
        }, 20000]
      ]);
      state.ragResult = normalizeRagResult(question, body, "api");
    } catch (error) {
      state.ragResult = localRagAnswer(question, error);
    } finally {
      state.ragLoading = false;
      state.quickExpanded = false;
      renderQuickExtract();
      revealGraph();
      openReview();
    }
  }

  async function handleFeedbackSubmit(button) {
    const row = button.closest("[data-decision-id]");
    const decisionId = row?.dataset.decisionId;
    if (!decisionId) return;
    const action = button.dataset.feedbackAction;
    const note = row.querySelector(".feedback-note")?.value.trim() || "";
    const patch = {
      action,
      note,
      by: "teacher",
      at: new Date().toISOString(),
      teacherStatus: "saved"
    };
    try {
      await tryApiCandidates([
        [`/api/projects/${encodeURIComponent(state.projectId)}/feedback`, {
          method: "POST",
          body: JSON.stringify({ project_id: state.projectId, decision_id: decisionId, action, note })
        }, 12000],
        ["/api/feedback", {
          method: "POST",
          body: JSON.stringify({ project_id: state.projectId, decision_id: decisionId, action, note })
        }, 12000],
        ["/api/teacher-feedback", {
          method: "POST",
          body: JSON.stringify({ project_id: state.projectId, decision_id: decisionId, action, note })
        }, 12000]
      ]);
      updateDecisionFeedback(decisionId, { ...patch, teacherStatus: "saved-api" });
    } catch (_) {
      writeFeedbackCache(decisionId, { ...patch, teacherStatus: "saved-offline" });
      updateDecisionFeedback(decisionId, { ...patch, teacherStatus: "saved-offline" });
    }
    renderReviewPane();
  }

  function updateDecisionFeedback(decisionId, patch) {
    state.decisions = state.decisions.map((decision) => {
      if (decision.id !== decisionId) return decision;
      return {
        ...decision,
        action: patch.action || decision.action,
        teacherStatus: patch.teacherStatus || decision.teacherStatus,
        feedbackHistory: [
          ...decision.feedbackHistory,
          {
            by: patch.by,
            at: patch.at,
            note: patch.note,
            status: patch.teacherStatus
          }
        ]
      };
    });
  }

  async function tryApiCandidates(candidates) {
    let lastError = null;
    for (const [path, options, timeoutMs] of candidates) {
      try {
        return await apiJson(path, options, timeoutMs);
      } catch (error) {
        lastError = error;
      }
    }
    throw lastError || new Error("API unavailable");
  }

  async function refreshProjectGraph() {
    const body = await apiJson(`/api/projects/${encodeURIComponent(state.projectId)}/graph`, {}, 20000);
    applyUploadedPayload(unwrapPayload(body));
  }

  function renderQuickExtract() {
    const length = els.quickText.value.length;
    els.charCount.textContent = `${length.toLocaleString("en-US")} / 100,000 chars`;
    els.extractButton.disabled = length === 0 || state.ragLoading;
    const labelNode = els.extractButton.querySelector(".extract-label");
    if (labelNode) labelNode.textContent = state.ragLoading ? "思考中" : "怎么说";
    els.quickExtract.classList.toggle("expanded", state.quickExpanded);
    els.quickExtract.classList.toggle("collapsed", !state.quickExpanded);
    els.quickHeader.setAttribute("aria-expanded", String(state.quickExpanded));
    const body = document.getElementById("quickBody");
    if (body) body.setAttribute("aria-hidden", String(!state.quickExpanded));
    const icon = els.quickHeader.querySelector(":scope > [data-icon]");
    if (icon) {
      icon.setAttribute("data-icon", state.quickExpanded ? "chevron-up" : "chevron-down");
      installIcons(els.quickHeader);
    }
  }

  function revealGraph() {
    state.graphVisible = true;
    els.emptyGraph.classList.add("hidden");
    els.graphStage.classList.add("visible");
    renderWorkspaceMeta();
    if (!window.G6?.Graph || !state.nodes.length) return;
    const data = {
      nodes: state.nodes.map((node, index) => ({
        id: node.id,
        data: {
          label: node.label,
          color: PALETTE[index % PALETTE.length],
          size: Math.min(66, 30 + Math.log10(Math.max(1, node.frequency)) * 8 + node.importance * 12)
        }
      })),
      edges: state.edges.map((edge) => ({
        id: edge.id,
        source: edge.source,
        target: edge.target,
        data: { label: edge.label }
      }))
    };
    if (!state.graph) {
      const { Graph } = window.G6;
      state.graph = new Graph({
        container: els.graphStage,
        data,
        autoFit: "view",
        layout: { type: "force", preventOverlap: true, nodeSize: 48, linkDistance: 110 },
        node: {
          type: "circle",
          style: {
            size: (datum) => datum.data?.size || 42,
            fill: (datum) => datum.data?.color || "#6f7fe7",
            fillOpacity: 0.76,
            stroke: "#5966cc",
            lineWidth: 2,
            labelText: (datum) => trim(datum.data?.label || datum.id, 14),
            labelPlacement: "bottom",
            labelFontSize: 11,
            labelFontWeight: 700,
            labelFill: "#2b2b2b"
          }
        },
        edge: {
          type: "line",
          style: {
            stroke: "#858585",
            strokeOpacity: 0.54,
            lineWidth: 1.3,
            endArrow: true,
            labelText: (datum) => trim(datum.data?.label || "", 14),
            labelFontSize: 9,
            labelFill: "#777"
          }
        },
        behaviors: ["drag-canvas", "zoom-canvas", "drag-element", "click-select"],
        plugins: ["grid-line"]
      });
      Promise.resolve(state.graph.render()).then(fitGraph).catch(console.warn);
    } else {
      state.graph.setData(data);
      Promise.resolve(state.graph.render()).then(fitGraph).catch(console.warn);
    }
  }

  function fitGraph() {
    if (!state.graph) return;
    try {
      state.graph.fitView({ when: "always", direction: "both" }, { duration: 320 });
    } catch (_) {
      try {
        state.graph.fitCenter({ duration: 320 });
      } catch (_) {
        // Ignore minor G6 viewport API drift.
      }
    }
  }

  function handleSearch() {
    const query = normalize(els.nodeSearch.value);
    if (!query) return;
    const hit = state.nodes.find((node) => normalize(node.label).includes(query));
    if (hit && !state.graphVisible) revealGraph();
  }

  function handleKeydown(event) {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      els.nodeSearch.focus();
    }
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "f") {
      event.preventDefault();
      els.nodeSearch.focus();
    }
    if (event.key === "Escape") {
      closeAddNodeModal();
      closePopovers();
      closeRightPane();
      setDirectoryOpen(false);
    }
  }

  function pulseTarget(selector) {
    const target = document.querySelector(selector);
    if (!target) return;
    target.classList.remove("pulse-once");
    requestAnimationFrame(() => target.classList.add("pulse-once"));
  }

  function renderSampleGraph() {
    if (!els.sampleGraph) return;
    const labels = (state.nodes.length ? state.nodes : [
      { label: "Knowledge Graph" },
      { label: "BERT" },
      { label: "Google Research" },
      { label: "Tokenizer" },
      { label: "GDPR" },
      { label: "Data Minimization" },
      { label: "Attention Mechanism" },
      { label: "European Parliament" },
      { label: "Model Update" },
      { label: "Research Activity" },
      { label: "Science Collaboration" }
    ]).slice(0, 13);
    const positions = [
      [430, 260], [430, 170], [430, 85], [330, 250], [250, 210], [235, 320],
      [540, 260], [635, 210], [655, 320], [430, 355], [390, 430], [500, 410], [430, 500]
    ];
    const edges = [[0, 1], [1, 2], [0, 3], [3, 4], [3, 5], [0, 6], [6, 7], [6, 8], [0, 9], [9, 10], [9, 11], [10, 12]];
    els.sampleGraph.innerHTML = `
      <g class="sample-edges">
        ${edges.map(([a, b]) => `<line x1="${positions[a][0]}" y1="${positions[a][1]}" x2="${positions[b][0]}" y2="${positions[b][1]}"></line>`).join("")}
      </g>
      <g class="sample-nodes">
        ${labels.map((node, index) => {
          const [x, y] = positions[index];
          return `<g transform="translate(${x} ${y})">
            <circle r="${index === 0 ? 17 : 15}"></circle>
            <text y="${index === 0 ? 33 : 30}">${escapeHtml(trim(node.label, 22))}</text>
          </g>`;
        }).join("")}
      </g>
    `;
  }

  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (char) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#039;"
    })[char]);
  }

  function trim(value, length) {
    const text = String(value || "").replace(/\s+/g, " ").trim();
    if (text.length <= length) return text;
    return `${text.slice(0, Math.max(0, length - 1))}…`;
  }

  function normalize(value) {
    return String(value || "").toLowerCase().replace(/\s+/g, "");
  }

  function normalizeRagResult(question, body, source) {
    const data = body.data || body.result || body;
    return {
      source,
      question,
      answer: data.answer || data.text || data.response || "后端已返回结果，但未包含 answer 字段。",
      citations: data.citations || data.sources || data.contexts || []
    };
  }

  function localRagAnswer(question, error) {
    const query = normalize(question);
    const chunks = (state.payload?.chunks || []).filter((chunk) => {
      const haystack = normalize(`${chunk.bookTitle || ""}${chunk.chapter || ""}${chunk.excerpt || ""}${(chunk.keywords || []).join("")}`);
      return query && (haystack.includes(query) || (chunk.keywords || []).some((keyword) => query.includes(normalize(keyword))));
    }).slice(0, 4);
    const fallbackChunks = chunks.length ? chunks : (state.payload?.chunks || []).slice(0, 3);
    const answer = fallbackChunks.length
      ? `后端 RAG 暂不可用，已用本地短摘录兜底。可参考 ${fallbackChunks.map((chunk) => `${chunk.bookTitle || "教材"} p.${chunk.page || "?"}`).join("、")} 的证据；正式部署时同一问题会优先由后端检索和生成。`
      : `后端 RAG 暂不可用，且本地 payload 没有可用短摘录。错误：${error.message || error}`;
    return {
      source: "local-fallback",
      question,
      answer,
      citations: fallbackChunks
    };
  }

  function formatCitation(citation) {
    if (typeof citation === "string") return citation;
    const title = citation.bookTitle || citation.book || citation.source || "教材";
    const page = citation.page ? `p.${citation.page}` : "页码待后端返回";
    const excerpt = citation.excerpt || citation.text || citation.content || "";
    return `${title} ${page}: ${trim(excerpt, 96)}`;
  }

  function formatBytes(bytes) {
    const value = Number(bytes || 0);
    if (value < 1024) return `${value} B`;
    if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KB`;
    return `${(value / 1024 / 1024).toFixed(2)} MB`;
  }

  function uploadStatusLabel(status) {
    return ({
      queued: "等待上传",
      uploading: "上传中",
      processing: "后端解析中",
      done: "完成",
      "offline-fallback": "离线兜底"
    })[status] || "等待上传";
  }

  function clamp(value, min, max) {
    return Math.max(min, Math.min(max, value));
  }

  function sleep(ms) {
    return new Promise((resolve) => window.setTimeout(resolve, ms));
  }

  function debounce(fn, delay) {
    let timeout;
    return (...args) => {
      clearTimeout(timeout);
      timeout = setTimeout(() => fn(...args), delay);
    };
  }
})();
