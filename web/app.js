(function () {
  "use strict";

  const DATA_URL = "./data/pointpoint_public_demo.json";
  const DEFAULT_LOCAL_API_BASE = "http://127.0.0.1:8789";
  const SAME_ORIGIN_API_HOSTS = new Set(["point.passengerpro5.shop"]);
  let apiBase = normalizeApiBase(window.POINTPOINT_API_BASE || "");
  const PROJECT_ID = new URLSearchParams(window.location.search).get("project") || "default";
  const USER_ID_KEY = "pointpoint-user-id";
  const API_TIMEOUT_MS = 4500;
  const TASK_POLL_INTERVAL_MS = 1800;
  const TASK_POLL_LIMIT = 28;
  const FALLBACK_UPLOAD_CHUNK_BYTES = 32 * 1024 * 1024;
  const CHUNKED_UPLOAD_THRESHOLD_BYTES = 48 * 1024 * 1024;
  const MAX_UPLOAD_REQUEST_TIMEOUT_MS = 30 * 60 * 1000;
  const FEEDBACK_STORAGE_KEY = `pointpoint-feedback:${PROJECT_ID}`;
  const QUICK_POSITION_STORAGE_KEY = `pointpoint-quick-position:${PROJECT_ID}`;
  const ORANGE = "#f45b2a";
  const PALETTE = ["#6f7fe7", "#f45b2a", "#6a8bff", "#928cdb", "#9a8f85", "#b68b5d"];
  const HIERARCHY_LEVELS = [
    { id: "core", label: "主干", maxLevel: 1 },
    { id: "topic", label: "主题", maxLevel: 2 },
    { id: "all", label: "全部", maxLevel: 3 }
  ];
  const GRAPH_VIEW_MODES = [
    { id: "force", label: "力导向图", description: "可拖拽编辑的主图谱" },
    { id: "tree", label: "树状图", description: "按主干、主题、证据展开" },
    { id: "matrix", label: "矩阵热力图", description: "查看节点关系密度" },
    { id: "sankey", label: "桑基图", description: "merge / keep / remove 去重提纯流向" }
  ];
  const SEVEN_BOOK_STATS = {
    bookCount: 7,
    totalSize: "822.8 MiB",
    chunks: 5639,
    knowledgePoints: 64409,
    imageFigures: 22593,
    decisions: 31,
    graphCompressionRatio: 0.0003,
    contentCompressionRatio: 0.0014,
    actionCounts: { merge: 23, keep: 5, remove: 3 },
    evidence: "runtime/tmp/pointpoint_7book_demo.json"
  };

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
    eye: '<svg viewBox="0 0 24 24"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/></svg>',
    "eye-off": '<svg viewBox="0 0 24 24"><path d="M3 3l18 18"/><path d="M10.6 10.6a3 3 0 0 0 4.2 4.2"/><path d="M9.9 4.2A10.7 10.7 0 0 1 12 4c6.5 0 10 8 10 8a18.2 18.2 0 0 1-3 4.2"/><path d="M6.6 6.6C3.7 8.5 2 12 2 12s3.5 8 10 8a10.4 10.4 0 0 0 4.1-.8"/></svg>',
    file: '<svg viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M8 13h8M8 17h6"/></svg>',
    filter: '<svg viewBox="0 0 24 24"><path d="M3 5h18l-7 8v5l-4 2v-7z"/></svg>',
    folder: '<svg viewBox="0 0 24 24"><path d="M3 7a2 2 0 0 1 2-2h5l2 2h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>',
    home: '<svg viewBox="0 0 24 24"><path d="m3 11 9-8 9 8"/><path d="M5 10v10h14V10"/><path d="M10 20v-6h4v6"/></svg>',
    import: '<svg viewBox="0 0 24 24"><path d="M12 3v12"/><path d="m8 7 4-4 4 4"/><path d="M5 13v5a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-5"/></svg>',
    layout: '<svg viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>',
    link: '<svg viewBox="0 0 24 24"><path d="M10 13a5 5 0 0 0 7.07 0l2.83-2.83a5 5 0 0 0-7.07-7.07L11 4.93"/><path d="M14 11a5 5 0 0 0-7.07 0L4.1 13.83a5 5 0 0 0 7.07 7.07L13 19.07"/></svg>',
    maximize: '<svg viewBox="0 0 24 24"><path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/></svg>',
    message: '<svg viewBox="0 0 24 24"><path d="M21 11.5a8.4 8.4 0 0 1-9 8.4 8.6 8.6 0 0 1-3.7-.8L3 21l1.8-5.1a8.1 8.1 0 0 1-.8-3.6 8.5 8.5 0 1 1 17-.8Z"/></svg>',
    plus: '<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>',
    search: '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
    sparkles: '<svg viewBox="0 0 24 24"><path d="M12 2 9 9l-7 3 7 3 3 7 3-7 7-3-7-3z"/><path d="M19 2v4M21 4h-4M5 17v3M6.5 18.5h-3"/></svg>',
    star: '<svg viewBox="0 0 24 24"><path d="m12 3 2.7 5.5 6.1.9-4.4 4.3 1 6.1-5.4-2.9-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z"/></svg>',
    trash: '<svg viewBox="0 0 24 24"><path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M6 6l1 15h10l1-15"/><path d="M10 11v6M14 11v6"/></svg>',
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
    eye: "Eye",
    "eye-off": "EyeOff",
    file: "FileText",
    filter: "Filter",
    folder: "Folder",
    home: "Home",
    import: "Import",
    layout: "LayoutDashboard",
    link: "Link",
    maximize: "Maximize2",
    message: "MessageCircle",
    plus: "Plus",
    search: "Search",
    sparkles: "Sparkles",
    star: "Star",
    trash: "Trash2",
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
    draftProject: false,
    workspaceTitleOverride: "",
    dataSource: "loading",
    apiOnline: false,
    backendMaxUploadBytes: null,
    backendUploadChunkBytes: null,
    uploads: [],
    ragResult: null,
    ragLoading: false,
    currentView: "projects",
    rightMode: null,
    rightOpen: false,
    autoRevealGraph: false,
    directoryOpen: false,
    dragDepth: 0,
    mode: "select",
    quickExpanded: false,
    quickEntryKind: "",
    quickMessages: [],
    quickPosition: null,
    quickDrag: null,
    quickSuppressClick: false,
    manualNodeCreated: false,
    hiddenBookIds: new Set(),
    deletedBookIds: new Set(),
    graphHierarchyLevel: "topic",
    graphViewMode: "force",
    dragDecisionCount: 0,
    selectedNodeId: null,
    searchQuery: "",
    searchMatches: [],
    searchMatchIds: new Set(),
    searchLeadNodeId: null,
    graphEventsBound: false,
    entityType: "概念"
  };

  document.addEventListener("DOMContentLoaded", init);

  function init() {
    cacheElements();
    installIcons();
    bindEvents();
    setMode(state.mode);
    syncRightLayoutState();
    setDirectoryOpen(false);
    renderKnowledgeDirectory();
    renderQuickExtract();
    syncHierarchyControls();
    restoreQuickPosition();
    if (state.currentView === "projects") {
      showProjects();
    } else {
      showWorkspace();
    }
    loadData();
    window.__pointPointApp = {
      showProjects,
      showWorkspace,
      openReview,
      revealGraph,
      getGraphDebug
    };
  }

  function cacheElements() {
    [
      "brandHome", "projectsView", "workspaceView", "newProjectButton",
      "brandHome", "backToProjects", "workspaceTitle", "nodeSearch", "nodeSearchMeta",
      "hierarchyStatus", "graphLegend",
      "importButton", "reviewButton", "integrationEntry", "ragEntry", "dialogEntry", "reportEntry", "workspaceGrid", "rightPane",
      "knowledgeDirectory", "directoryRail", "directoryContent",
      "globalFileInput", "globalDropOverlay",
      "graphStage", "emptyGraph", "emptyGraphHint", "quickExtract", "quickHeader",
      "quickBody", "quickMessages", "quickText", "charCount", "extractButton", "connectToast", "manualNode",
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
      startNewProject();
    });
    document.querySelectorAll("[data-open-workspace]").forEach((button) => {
      button.addEventListener("click", openDemoWorkspace);
      button.addEventListener("keydown", handleProjectCardKeydown);
    });
    document.querySelectorAll(".project-card-icon").forEach((button) => {
      button.addEventListener("click", handleProjectCardIconClick);
    });
    document.querySelectorAll("[data-mode]").forEach((button) => {
      button.addEventListener("click", () => setMode(button.dataset.mode));
    });
    document.querySelectorAll("[data-hierarchy-level]").forEach((button) => {
      button.addEventListener("click", () => setGraphHierarchyLevel(button.dataset.hierarchyLevel));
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
    if (els.reviewButton) els.reviewButton.addEventListener("click", () => toggleRightPane("review"));
    if (els.integrationEntry) els.integrationEntry.addEventListener("click", openIntegrationEntry);
    if (els.ragEntry) els.ragEntry.addEventListener("click", openRagEntry);
    if (els.dialogEntry) els.dialogEntry.addEventListener("click", openDialogEntry);
    if (els.reportEntry) els.reportEntry.addEventListener("click", openReport);
    if (els.globalFileInput) {
      els.globalFileInput.addEventListener("change", () => {
        const files = Array.from(els.globalFileInput.files || []);
        els.globalFileInput.value = "";
        handleUploadFiles(files);
      });
    }
    bindGlobalDropUpload();
    els.exportButton.addEventListener("click", () => togglePopover(els.exportMenu, els.exportButton));
    els.forceButton.addEventListener("click", () => togglePopover(els.forceMenu, els.forceButton));
    els.forceMenu.addEventListener("click", handleGraphViewMenuClick);
    if (els.importButton) els.importButton.addEventListener("click", () => {
      openUploadFilePicker();
    });
    els.quickHeader.addEventListener("click", (event) => {
      if (state.quickSuppressClick) {
        event.preventDefault();
        state.quickSuppressClick = false;
        return;
      }
      state.quickExpanded = !state.quickExpanded;
      renderQuickExtract();
    });
    bindQuickDrag();
    els.quickText.addEventListener("input", renderQuickExtract);
    els.extractButton.addEventListener("click", handleRagQuery);
    els.nodeSearch.addEventListener("input", handleSearch);
    els.nodeSearch.addEventListener("keydown", handleSearchKeydown);
    document.addEventListener("keydown", handleKeydown);
    document.addEventListener("click", handleGlobalClick);
    window.addEventListener("resize", debounce(() => {
      scheduleQuickPositionClamp();
      if (state.graph && state.graphVisible) fitGraph();
    }, 120));
  }

  function bindQuickDrag() {
    if (!els.quickHeader || !els.quickExtract) return;
    els.quickHeader.addEventListener("pointerdown", startQuickDrag);
  }

  function startQuickDrag(event) {
    if (event.button !== undefined && event.button !== 0) return;
    if (!els.quickExtract || !els.quickHeader) return;
    const parent = quickPositionParent();
    const parentRect = parent?.getBoundingClientRect();
    const rect = els.quickExtract.getBoundingClientRect();
    if (!parentRect || parentRect.width <= 0 || parentRect.height <= 0 || rect.width <= 0 || rect.height <= 0) return;

    state.quickDrag = {
      pointerId: event.pointerId,
      startX: event.clientX,
      startY: event.clientY,
      startLeft: rect.left - parentRect.left,
      startTop: rect.top - parentRect.top,
      moved: false
    };
    document.addEventListener("pointermove", handleQuickDragMove);
    document.addEventListener("pointerup", finishQuickDrag);
    document.addEventListener("pointercancel", finishQuickDrag);
    try {
      els.quickHeader.setPointerCapture(event.pointerId);
    } catch (_) {
      // Pointer capture can fail in older embedded browsers; document listeners still handle the drag.
    }
  }

  function handleQuickDragMove(event) {
    const drag = state.quickDrag;
    if (!drag || event.pointerId !== drag.pointerId) return;
    const dx = event.clientX - drag.startX;
    const dy = event.clientY - drag.startY;
    if (!drag.moved && Math.hypot(dx, dy) < 4) return;
    drag.moved = true;
    els.quickExtract.classList.add("is-dragging");
    setQuickPosition(drag.startLeft + dx, drag.startTop + dy, { persist: false });
    event.preventDefault();
  }

  function finishQuickDrag(event) {
    const drag = state.quickDrag;
    if (!drag || event.pointerId !== drag.pointerId) return;
    document.removeEventListener("pointermove", handleQuickDragMove);
    document.removeEventListener("pointerup", finishQuickDrag);
    document.removeEventListener("pointercancel", finishQuickDrag);
    els.quickExtract.classList.remove("is-dragging");
    if (drag.moved) {
      state.quickSuppressClick = true;
      window.setTimeout(() => {
        state.quickSuppressClick = false;
      }, 180);
      saveQuickPosition();
    }
    state.quickDrag = null;
  }

  function quickPositionParent() {
    return els.quickExtract?.offsetParent || els.quickExtract?.parentElement || els.canvasPane || document.documentElement;
  }

  function restoreQuickPosition() {
    try {
      const raw = window.localStorage.getItem(QUICK_POSITION_STORAGE_KEY);
      if (!raw) return;
      const parsed = JSON.parse(raw);
      const right = Number(parsed?.right);
      const bottom = Number(parsed?.bottom);
      if (!Number.isFinite(right) || !Number.isFinite(bottom)) {
        window.localStorage.removeItem(QUICK_POSITION_STORAGE_KEY);
        return;
      }
      state.quickPosition = { right, bottom };
      els.quickExtract.classList.add("is-positioned");
      scheduleQuickPositionClamp();
    } catch (_) {
      state.quickPosition = null;
    }
  }

  function setQuickPosition(left, top, options = {}) {
    const next = options.clamp === false ? { left, top } : constrainQuickPosition(left, top);
    state.quickPosition = quickPositionFromLeftTop(next.left, next.top);
    els.quickExtract.classList.add("is-positioned");
    els.quickExtract.style.left = `${state.quickPosition.left}px`;
    els.quickExtract.style.top = `${state.quickPosition.top}px`;
    if (options.persist !== false) saveQuickPosition();
  }

  function setQuickPositionFromAnchor(anchor, options = {}) {
    const parent = quickPositionParent();
    const parentRect = parent?.getBoundingClientRect();
    const rect = els.quickExtract?.getBoundingClientRect();
    if (!parentRect || !rect || parentRect.width <= 0 || parentRect.height <= 0 || rect.width <= 0 || rect.height <= 0) return;
    const right = Number(anchor?.right);
    const bottom = Number(anchor?.bottom);
    if (!Number.isFinite(right) || !Number.isFinite(bottom)) return;
    setQuickPosition(parentRect.width - rect.width - right, parentRect.height - rect.height - bottom, options);
  }

  function constrainQuickPosition(left, top) {
    const parent = quickPositionParent();
    const parentRect = parent?.getBoundingClientRect();
    const rect = els.quickExtract?.getBoundingClientRect();
    if (!parentRect || !rect || parentRect.width <= 0 || parentRect.height <= 0 || rect.width <= 0 || rect.height <= 0) {
      return { left, top };
    }
    const margin = window.innerWidth <= 760 ? 8 : 16;
    const maxLeft = Math.max(margin, parentRect.width - rect.width - margin);
    const maxTop = Math.max(margin, parentRect.height - rect.height - margin);
    return {
      left: Math.min(Math.max(left, margin), maxLeft),
      top: Math.min(Math.max(top, margin), maxTop)
    };
  }

  function quickPositionFromLeftTop(left, top) {
    const parent = quickPositionParent();
    const parentRect = parent?.getBoundingClientRect();
    const rect = els.quickExtract?.getBoundingClientRect();
    if (!parentRect || !rect || parentRect.width <= 0 || parentRect.height <= 0 || rect.width <= 0 || rect.height <= 0) {
      return { left, top, right: 0, bottom: 0 };
    }
    return {
      left,
      top,
      right: Math.max(0, parentRect.width - left - rect.width),
      bottom: Math.max(0, parentRect.height - top - rect.height)
    };
  }

  function saveQuickPosition() {
    if (!state.quickPosition) return;
    try {
      window.localStorage.setItem(QUICK_POSITION_STORAGE_KEY, JSON.stringify({
        version: 2,
        right: state.quickPosition.right,
        bottom: state.quickPosition.bottom
      }));
    } catch (_) {
      // Local storage is optional; dragging should still work in private or locked-down browser contexts.
    }
  }

  function scheduleQuickPositionClamp() {
    if (!state.quickPosition) return;
    window.requestAnimationFrame(() => {
      if (!state.quickPosition) return;
      setQuickPositionFromAnchor(state.quickPosition);
    });
  }

  function handleProjectCardKeydown(event) {
    if (event.target.closest(".project-card-icon")) return;
    if (event.key !== "Enter" && event.key !== " ") return;
    event.preventDefault();
    openDemoWorkspace();
  }

  function handleProjectCardIconClick(event) {
    event.preventDefault();
    event.stopPropagation();
    const button = event.currentTarget;
    const card = button.closest(".project-card");
    if (button.classList.contains("favorite")) {
      const pressed = button.getAttribute("aria-pressed") === "true";
      button.setAttribute("aria-pressed", String(!pressed));
      button.classList.toggle("is-active", !pressed);
      return;
    }
    if (button.classList.contains("delete")) {
      card?.remove();
    }
  }

  async function loadData() {
    if (state.draftProject) {
      resetWorkspaceData({ title: state.workspaceTitleOverride || "新建项目", dataSource: "empty" });
      return;
    }

    const requestedProjectId = state.projectId;
    let payload = null;
    if (shouldUseApi() || await detectLocalApiBase()) {
      try {
        payload = await loadApiPayload();
        state.dataSource = "api";
        state.apiOnline = true;
      } catch (apiError) {
        state.apiOnline = false;
        console.info(
          canUseDemoFallback()
            ? "PointPoint API unavailable, using static demo payload:"
            : "PointPoint project graph unavailable; keeping workspace empty:",
          apiError
        );
      }
    }

    if (!payload && canUseDemoFallback()) {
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
        state.hiddenBookIds.clear();
        state.deletedBookIds.clear();
        state.dataSource = "empty";
        renderWorkspaceMeta();
        syncHierarchyControls();
        renderKnowledgeDirectory();
        renderSampleGraph();
        renderProjectGraphPreviews();
        console.warn("PointPoint data unavailable:", staticError);
        return;
      }
    }

    if (!payload) {
      resetWorkspaceData({ title: state.workspaceTitleOverride || "新建项目", dataSource: "empty" });
      return;
    }

    if (state.draftProject || state.projectId !== requestedProjectId) {
      return;
    }

    try {
      hydrate(payload);
      renderWorkspaceMeta();
      syncHierarchyControls();
      renderKnowledgeDirectory();
      renderSampleGraph();
      renderProjectGraphPreviews();
      if (state.rightMode === "review") renderReviewPane();
      if (state.rightMode === "report") renderReportPane();
      if ((state.autoRevealGraph || state.graphVisible) && visibleNodes().length) revealGraph();
    } catch (hydrateError) {
      renderProjectGraphPreviews();
      console.warn("PointPoint payload shape is invalid:", hydrateError);
    }
  }

  function shouldUseApi() {
    return Boolean(apiBase) || shouldUseSameOriginApi();
  }

  function shouldUseSameOriginApi() {
    const params = new URLSearchParams(window.location.search);
    return params.get("api") === "1"
      || window.POINTPOINT_API_ENABLED === true
      || window.location.port === "8789"
      || window.location.port === "8000"
      || SAME_ORIGIN_API_HOSTS.has(window.location.hostname);
  }

  async function detectLocalApiBase() {
    if (apiBase || shouldUseSameOriginApi() || !isLocalBrowserHost()) {
      return Boolean(apiBase);
    }
    try {
      const health = await fetchJsonFrom(`${DEFAULT_LOCAL_API_BASE}/api/health`, {}, 1800);
      applyHealthInfo(health);
      apiBase = DEFAULT_LOCAL_API_BASE;
      return true;
    } catch (_) {
      return false;
    }
  }

  async function loadApiPayload() {
    if (state.draftProject || !state.projectId) {
      throw new Error("Draft project has no graph artifact yet");
    }
    await refreshApiHealthInfo().catch(() => {});
    const projectPath = `/api/projects/${encodeURIComponent(state.projectId)}/graph`;
    const candidates = canUseDemoFallback()
      ? ["/api/demo", projectPath]
      : [projectPath];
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

  function canUseDemoFallback() {
    return state.projectId === "default" && !state.draftProject;
  }

  function resetWorkspaceData(options = {}) {
    state.payload = null;
    state.books = [];
    state.nodes = [];
    state.edges = [];
    state.decisions = [];
    state.hiddenBookIds.clear();
    state.deletedBookIds.clear();
    state.ragResult = null;
    state.searchQuery = "";
    state.searchMatches = [];
    state.searchMatchIds = new Set();
    state.searchLeadNodeId = null;
    state.selectedNodeId = null;
    state.manualNodeCreated = false;
    state.graphVisible = false;
    state.dataSource = options.dataSource || "empty";
    state.workspaceTitleOverride = options.title || state.workspaceTitleOverride || "新建项目";
    if (els.nodeSearch) els.nodeSearch.value = "";
    if (els.manualNode) els.manualNode.classList.add("hidden");
    closeRightPane();
    resetGraphInstance();
    els.graphStage.classList.remove("visible");
    els.emptyGraph.classList.remove("hidden");
    els.emptyGraphHint.textContent = "当前项目还没有教材。上传教材后生成图谱，或直接提问查看可用证据。";
    renderWorkspaceMeta();
    syncHierarchyControls();
    renderSearchMeta();
    renderKnowledgeDirectory();
    renderSampleGraph();
  }

  async function loadStaticPayload() {
    const response = await fetch(`${DATA_URL}?t=${Date.now()}`, { cache: "no-store" });
    if (!response.ok) throw new Error(`Static payload HTTP ${response.status}`);
    return response.json();
  }

  function hydrate(payload) {
    state.draftProject = false;
    state.workspaceTitleOverride = "";
    state.payload = payload;
    state.books = (payload.books || []).map((book, index) => ({
      id: String(book.id || book.bookId || `book-${index + 1}`),
      title: book.title || book.name || `Book ${index + 1}`,
      rawTitle: book.rawTitle || book.raw_title || book.name || "",
      pages: Number(book.pages || 0),
      chunks: Number(book.chunks || 0),
      color: book.color || PALETTE[index % PALETTE.length]
    }));
    state.nodes = (payload.graph?.nodes || []).map((node, index) => ({
      id: String(node.id || `node-${index + 1}`),
      label: node.label || node.name || node.title || `Node ${index + 1}`,
      type: node.type || "concept",
      bookIds: normalizeArray(node.bookIds || node.book_ids).map(String),
      bookTitles: normalizeArray(node.bookTitles || node.book_titles).map(String),
      conceptType: node.conceptType || node.concept_type || "",
      pages: Array.isArray(node.pages) ? node.pages : [],
      importance: Number(node.importance || 0.4),
      frequency: Number(node.frequency || 1),
      sourceChunkIds: normalizeArray(node.sourceChunkIds || node.source_chunk_ids || node.chunkIds || node.chunk_ids).map(String),
      definition: node.definition || node.description || node.summary || "",
      excerpt: node.excerpt || node.quote || "",
      status: node.status || "active",
      raw: node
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
      action: String(decision.action || decision.type || "keep").toLowerCase(),
      reason: decision.reason || decision.rationale || "",
      confidence: Number(decision.confidence || 0),
      teacherStatus: decision.teacherStatus || decision.teacher_status || "pending",
      semanticStatus: decision.semanticStatus || decision.semantic_status || "",
      resultNodeId: decision.resultNodeId || decision.result_node_id || "",
      affectedNodeIds: normalizeArray(decision.affectedNodeIds || decision.affected_node_ids).map(String),
      sourceSupport: decision.source_support || decision.sourceSupport || {},
      feedbackHistory: Array.isArray(decision.feedbackHistory) ? decision.feedbackHistory : [],
      raw: decision
    }));
    syncBookLayerState();
    applyLocalFeedback();
    refreshSearchMatches();
  }

  function syncBookLayerState() {
    const ids = new Set(state.books.map((book) => book.id));
    state.hiddenBookIds = new Set([...state.hiddenBookIds].filter((id) => ids.has(id)));
    state.deletedBookIds = new Set([...state.deletedBookIds].filter((id) => ids.has(id)));
  }

  function activeBooks() {
    return state.books.filter((book) => !state.deletedBookIds.has(book.id));
  }

  function visibleBooks() {
    return activeBooks().filter((book) => !state.hiddenBookIds.has(book.id));
  }

  function isBookDisabled(bookId) {
    const id = String(bookId || "");
    return Boolean(id && (state.hiddenBookIds.has(id) || state.deletedBookIds.has(id)));
  }

  function findBookIdByTitle(title) {
    const value = String(title || "").trim();
    if (!value) return "";
    return state.books.find((book) => book.title === value || book.rawTitle === value)?.id || "";
  }

  function chunkBookId(chunk) {
    if (!chunk) return "";
    return String(chunk.bookId || chunk.book || chunk.sourceBookId || findBookIdByTitle(chunk.bookTitle || chunk.book_title || chunk.title) || "");
  }

  function visibleChunks() {
    return (state.payload?.chunks || []).filter((chunk) => {
      const bookId = chunkBookId(chunk);
      return !bookId || !isBookDisabled(bookId);
    });
  }

  function nodeBookIds(node) {
    const ids = new Set(normalizeArray(node?.bookIds).map(String).filter(Boolean));
    normalizeArray(node?.pages).forEach((page) => {
      if (typeof page === "object" && page) {
        const pageBookId = page.bookId || page.book || findBookIdByTitle(page.bookTitle || page.book_title);
        if (pageBookId) ids.add(String(pageBookId));
      }
    });
    normalizeArray(node?.bookTitles).forEach((title) => {
      const id = findBookIdByTitle(title);
      if (id) ids.add(id);
    });
    normalizeArray(node?.sourceChunkIds).forEach((chunkId) => {
      const chunk = findPayloadChunkById(chunkId);
      const id = chunkBookId(chunk);
      if (id) ids.add(id);
    });
    return [...ids];
  }

  function findPayloadChunkById(chunkId) {
    const id = String(chunkId || "");
    if (!id) return null;
    return (state.payload?.chunks || []).find((chunk) => String(chunk.id || chunk.chunkId || chunk.chunk_id || "") === id) || null;
  }

  function nodeIsVisible(node) {
    return nodeBooksVisible(node) && nodePassesHierarchy(node);
  }

  function nodeBooksVisible(node) {
    const ids = nodeBookIds(node);
    return !ids.some(isBookDisabled);
  }

  function graphScopeNodes() {
    return state.nodes.filter(nodeBooksVisible);
  }

  function visibleNodes() {
    const scopeNodes = graphScopeNodes();
    const degreeMap = buildDegreeMap(scopeNodes, state.edges);
    return scopeNodes.filter((node) => nodeHierarchyLevel(node, degreeMap) <= activeHierarchy().maxLevel);
  }

  function visibleNodeIdSet() {
    return new Set(visibleNodes().map((node) => node.id));
  }

  function visibleEdges() {
    const ids = visibleNodeIdSet();
    return state.edges.filter((edge) => ids.has(edge.source) && ids.has(edge.target));
  }

  function buildDegreeMap(nodes, edges) {
    const ids = new Set(nodes.map((node) => node.id));
    const map = new Map(nodes.map((node) => [node.id, 0]));
    edges.forEach((edge) => {
      const source = String(edge.source || "");
      const target = String(edge.target || "");
      if (!ids.has(source) || !ids.has(target)) return;
      map.set(source, (map.get(source) || 0) + 1);
      map.set(target, (map.get(target) || 0) + 1);
    });
    return map;
  }

  function nodePassesHierarchy(node) {
    const scopeNodes = graphScopeNodes();
    const degreeMap = buildDegreeMap(scopeNodes, state.edges);
    return nodeHierarchyLevel(node, degreeMap) <= activeHierarchy().maxLevel;
  }

  function nodeHierarchyLevel(node, degreeMap = null) {
    const degree = Number(degreeMap?.get(node?.id)) || 0;
    const importance = clamp(Number(node?.importance) || 0, 0, 1);
    const frequency = Math.max(0, Number(node?.frequency) || 0);
    const multiBook = nodeBookIds(node).length > 1;
    const type = String(node?.conceptType || node?.type || "").toLowerCase();
    if (degree === 0) {
      return importance >= 0.94 && multiBook && frequency >= 2 ? 2 : 3;
    }
    if (degree >= 4 || (importance >= 0.94 && degree >= 1) || (multiBook && degree >= 2 && importance >= 0.86)) return 1;
    if ((importance >= 0.82 && degree >= 1) || degree >= 2 || frequency >= 2 || (multiBook && degree >= 1) || ["workflow", "decision", "policy"].some((item) => type.includes(item))) {
      return 2;
    }
    return 3;
  }

  function hierarchyLabelForLevel(level) {
    if (level <= 1) return "主干知识点";
    if (level === 2) return "主题知识点";
    return "证据知识点";
  }

  function decisionBookIds(decision) {
    const ids = new Set();
    normalizeArray(decision?.raw?.sourceBookIds || decision?.raw?.source_book_ids).forEach((bookId) => {
      if (bookId) ids.add(String(bookId));
    });
    normalizeArray(decision?.sourceSupport?.books).forEach((book) => {
      const id = book?.id || book?.bookId || findBookIdByTitle(book?.title || book?.bookTitle);
      if (id) ids.add(String(id));
    });
    [decision?.resultNodeId, ...normalizeArray(decision?.affectedNodeIds)].forEach((nodeId) => {
      const node = state.nodes.find((item) => item.id === String(nodeId));
      nodeBookIds(node).forEach((id) => ids.add(id));
    });
    normalizeArray(decision?.sourceSupport?.source_chunk_ids || decision?.sourceSupport?.sourceChunkIds).forEach((chunkId) => {
      const id = chunkBookId(findPayloadChunkById(chunkId));
      if (id) ids.add(id);
    });
    normalizeArray(decision?.sourceSupport?.evidence).forEach((item) => {
      const id = chunkBookId(item) || chunkBookId(findPayloadChunkById(item?.chunkId || item?.id));
      if (id) ids.add(id);
    });
    return [...ids];
  }

  function decisionIsVisible(decision) {
    const ids = decisionBookIds(decision);
    if (ids.some(isBookDisabled)) return false;
    const nodeIds = [decision.resultNodeId, ...decision.affectedNodeIds].filter(Boolean).map(String);
    if (!nodeIds.length) return true;
    const visibleIds = visibleNodeIdSet();
    return nodeIds.some((id) => visibleIds.has(id));
  }

  function visibleDecisions() {
    return state.decisions.filter(decisionIsVisible);
  }

  function refreshVisibleState() {
    refreshSearchMatches();
    const selectedNode = resolveNode(state.selectedNodeId);
    if (!selectedNode || !nodeIsVisible(selectedNode)) {
      state.selectedNodeId = null;
      if (state.rightMode === "node") closeRightPane();
    }
    renderWorkspaceMeta();
    syncHierarchyControls();
    renderSearchMeta();
    renderSampleGraph();
    renderProjectGraphPreviews();
    renderKnowledgeDirectory();
    if (state.rightMode === "review") renderReviewPane();
    if (state.rightMode === "report") renderReportPane();
    if (state.rightMode === "node" && selectedNode) renderNodeInspector(selectedNode);
    if (state.graphVisible) {
      if (visibleNodes().length) revealGraph();
      else showGraphPlaceholder();
    }
  }

  async function apiJson(path, options = {}, timeoutMs = API_TIMEOUT_MS) {
    await ensureApiBase();
    return fetchJsonFrom(apiUrl(path), options, timeoutMs);
  }

  async function fetchJsonFrom(url, options = {}, timeoutMs = API_TIMEOUT_MS) {
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), timeoutMs);
    const headers = new Headers(options.headers || {});
    headers.set("X-PointPoint-User", getUserId());
    const hasBody = options.body !== undefined && !(options.body instanceof FormData);
    if (hasBody && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
    try {
      const response = await fetch(url, {
        ...options,
        headers,
        signal: controller.signal
      });
      const text = await response.text();
      const contentType = response.headers.get("content-type") || "";
      const looksJson = /^\s*[\[{]/.test(text || "");
      if (text && !contentType.includes("json") && !looksJson) {
        throw new Error(`API returned non-JSON response from ${url}: ${text.slice(0, 80).replace(/\s+/g, " ")}`);
      }
      let body = {};
      try {
        body = text ? JSON.parse(text) : {};
      } catch (error) {
        throw new Error(`API JSON parse failed from ${url}: ${error.message}`);
      }
      if (!response.ok) throw createApiError(response, body, url);
      return body;
    } finally {
      window.clearTimeout(timer);
    }
  }

  async function refreshApiHealthInfo() {
    const url = apiBase || shouldUseSameOriginApi() ? apiUrl("/api/health") : `${DEFAULT_LOCAL_API_BASE}/api/health`;
    const health = await fetchJsonFrom(url, {}, 1800);
    applyHealthInfo(health);
    return health;
  }

  function applyHealthInfo(health) {
    const maxUploadBytes = extractMaxUploadBytes(health);
    if (Number.isFinite(maxUploadBytes) && maxUploadBytes > 0) {
      state.backendMaxUploadBytes = Math.floor(maxUploadBytes);
    }
    const chunkBytes = parseByteLimit(
      health?.limits?.upload_chunk_bytes
        || health?.limits?.uploadChunkBytes
        || health?.upload?.chunk_bytes
        || health?.upload?.chunkBytes
    );
    if (Number.isFinite(chunkBytes) && chunkBytes > 0) {
      state.backendUploadChunkBytes = Math.floor(chunkBytes);
    }
  }

  function extractMaxUploadBytes(health) {
    const candidates = [
      health?.max_upload_bytes,
      health?.maxUploadBytes,
      health?.upload_max_bytes,
      health?.uploadMaxBytes,
      health?.limits?.max_upload_bytes,
      health?.limits?.maxUploadBytes,
      health?.limits?.upload_max_bytes,
      health?.upload?.max_bytes,
      health?.upload?.maxBytes,
      health?.config?.max_upload_bytes,
      health?.config?.maxUploadBytes
    ];
    for (const value of candidates) {
      const parsed = parseByteLimit(value);
      if (Number.isFinite(parsed) && parsed > 0) return parsed;
    }
    return null;
  }

  function parseByteLimit(value) {
    if (typeof value === "number") return value;
    if (typeof value !== "string") return null;
    const raw = value.trim();
    if (!raw) return null;
    if (/^\d+(\.\d+)?$/.test(raw)) return Number(raw);
    const match = raw.match(/^(\d+(?:\.\d+)?)\s*(b|k|kb|kib|m|mb|mib|g|gb|gib)$/i);
    if (!match) return null;
    const amount = Number(match[1]);
    const unit = match[2].toLowerCase();
    const multipliers = {
      b: 1,
      k: 1024,
      kb: 1024,
      kib: 1024,
      m: 1024 * 1024,
      mb: 1024 * 1024,
      mib: 1024 * 1024,
      g: 1024 * 1024 * 1024,
      gb: 1024 * 1024 * 1024,
      gib: 1024 * 1024 * 1024
    };
    return amount * multipliers[unit];
  }

  function createApiError(response, body, url) {
    const detail = apiErrorDetail(body) || `HTTP ${response.status}`;
    const error = new Error(response.status === 413 ? `上传文件超过后端限制：${detail}` : detail);
    error.status = response.status;
    error.detail = detail;
    error.url = url;
    error.body = body;
    return error;
  }

  function apiErrorDetail(body) {
    const detail = body?.detail || body?.error || body?.message;
    if (Array.isArray(detail)) return detail.map((item) => item?.msg || JSON.stringify(item)).join("; ");
    if (detail && typeof detail === "object") return JSON.stringify(detail);
    return detail ? String(detail) : "";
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
    return `${apiBase}${path}`;
  }

  async function ensureApiBase() {
    if (apiBase || shouldUseSameOriginApi()) return;
    if (!await detectLocalApiBase()) {
      throw new Error(`未连接到后端 ${DEFAULT_LOCAL_API_BASE}，请确认 FastAPI 服务正在运行或改用 http://127.0.0.1:8789/ 打开`);
    }
  }

  function normalizeApiBase(value) {
    return String(value || "").replace(/\/$/, "");
  }

  function isLocalBrowserHost() {
    return ["localhost", "127.0.0.1", "::1", ""].includes(window.location.hostname);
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
        semanticStatus: local.semanticStatus || decision.semanticStatus || "",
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
    const books = activeBooks();
    const title = books.length === 1
      ? books[0].title
      : books.length
        ? books.slice(0, 2).map((book) => book.title).join(" + ")
        : state.workspaceTitleOverride || "新建项目";
    els.workspaceTitle.textContent = title;
    if (state.graphVisible) {
      return;
    }
  }

  function setGraphHierarchyLevel(level) {
    const nextLevel = normalizeGraphHierarchyLevel(level);
    if (state.graphHierarchyLevel === nextLevel) return;
    state.graphHierarchyLevel = nextLevel;
    refreshVisibleState();
    if (state.graphVisible) window.setTimeout(fitGraph, 80);
  }

  function handleGraphViewMenuClick(event) {
    const button = event.target.closest("[data-graph-view]");
    if (!button) return;
    setGraphViewMode(button.dataset.graphView);
    closePopovers();
  }

  function setGraphViewMode(mode) {
    const nextMode = normalizeGraphViewMode(mode);
    if (state.graphViewMode === nextMode) return;
    state.graphViewMode = nextMode;
    syncGraphViewControls();
    if (state.graphVisible) revealGraph();
    else renderWorkspaceMeta();
  }

  function normalizeGraphViewMode(mode) {
    const value = String(mode || "").trim();
    const legacy = { hierarchy: "tree", flow: "sankey" };
    const nextValue = legacy[value] || value;
    return GRAPH_VIEW_MODES.some((item) => item.id === nextValue) ? nextValue : "force";
  }

  function activeGraphView() {
    return GRAPH_VIEW_MODES.find((item) => item.id === state.graphViewMode) || GRAPH_VIEW_MODES[0];
  }

  function normalizeGraphHierarchyLevel(level) {
    const value = String(level || "").trim();
    return HIERARCHY_LEVELS.some((item) => item.id === value) ? value : "topic";
  }

  function activeHierarchy() {
    return HIERARCHY_LEVELS.find((item) => item.id === state.graphHierarchyLevel) || HIERARCHY_LEVELS[1];
  }

  function syncHierarchyControls() {
    state.graphHierarchyLevel = normalizeGraphHierarchyLevel(state.graphHierarchyLevel);
    state.graphViewMode = normalizeGraphViewMode(state.graphViewMode);
    const active = activeHierarchy();
    document.querySelectorAll("[data-hierarchy-level]").forEach((button) => {
      const selected = button.dataset.hierarchyLevel === active.id;
      button.classList.toggle("active", selected);
      button.setAttribute("aria-pressed", String(selected));
    });
    const scopedCount = graphScopeNodes().length;
    const visibleCount = visibleNodes().length;
    if (els.hierarchyStatus) {
      els.hierarchyStatus.textContent = `${visibleCount}/${scopedCount}`;
      els.hierarchyStatus.setAttribute("aria-label", `当前显示 ${active.label} 层级，${visibleCount} 个节点`);
    }
    syncGraphViewControls();
    renderGraphLegend();
  }

  function syncGraphViewControls() {
    const active = activeGraphView();
    if (els.forceButton) {
      els.forceButton.innerHTML = `<span data-icon="layout"></span>${escapeHtml(active.label)}`;
      installIcons(els.forceButton);
      els.forceButton.setAttribute("aria-label", `当前视图：${active.label}`);
    }
    if (!els.forceMenu) return;
    els.forceMenu.querySelectorAll("[data-graph-view]").forEach((button) => {
      const selected = button.dataset.graphView === active.id;
      button.classList.toggle("active", selected);
      button.classList.toggle("is-active", selected);
      button.setAttribute("aria-pressed", String(selected));
    });
  }

  function renderGraphLegend() {
    if (!els.graphLegend) return;
    const scopedCount = graphScopeNodes().length;
    const visibleCount = visibleNodes().length;
    if (!state.graphVisible || !scopedCount) {
      els.graphLegend.classList.add("hidden");
      els.graphLegend.innerHTML = "";
      return;
    }
    const active = activeHierarchy();
    const activeView = activeGraphView();
    const books = visibleBooks().filter((book) => graphScopeNodes().some((node) => nodeBookIds(node).includes(book.id)));
    els.graphLegend.classList.remove("hidden");
    els.graphLegend.innerHTML = `
      <div class="legend-head">
        <strong>${escapeHtml(activeView.label)} · ${escapeHtml(active.label)}层级</strong>
        <span>${visibleCount}/${scopedCount} 节点</span>
      </div>
      <div class="legend-books" aria-label="教材色系">
        ${books.map((book) => `
          <span class="legend-book">
            <i style="--legend-color:${escapeHtml(safeColor(book.color, PALETTE[0]))}"></i>
            ${escapeHtml(trim(book.title, 10))}
          </span>
        `).join("")}
      </div>
      <div class="legend-codes">
        <span>大小=层级/重要性</span>
        <span>深浅=关联度</span>
        <span>${escapeHtml(activeView.description)}</span>
      </div>
    `;
  }

  function setDirectoryOpen(open) {
    state.directoryOpen = Boolean(open);
    els.workspaceGrid.classList.toggle("left-collapsed", !state.directoryOpen);
    els.knowledgeDirectory.setAttribute("aria-expanded", String(state.directoryOpen));
    els.directoryRail.setAttribute("aria-expanded", String(state.directoryOpen));
    els.directoryRail.setAttribute("aria-label", state.directoryOpen ? "知识目录已展开" : "展开知识目录");
    els.directoryContent.setAttribute("aria-hidden", String(!state.directoryOpen));
    scheduleQuickPositionClamp();
    if (state.graph && state.graphVisible) window.setTimeout(fitGraph, 200);
  }

  function renderKnowledgeDirectory() {
    const chapters = buildDirectoryChapters();
    const books = activeBooks();
    const bookRows = books.length ? books : [{ id: "empty-book", title: "等待教材", pages: 0, chunks: 0, color: PALETTE[0], placeholder: true }];
    const nodes = visibleNodes();
    const decisions = visibleDecisions();
    const searchActive = Boolean(state.searchQuery);
    const searchMatchIds = state.searchMatchIds || new Set();
    const conceptRows = searchActive
      ? nodes.filter((node) => searchMatchIds.has(node.id)).slice(0, 12)
      : nodes.slice(0, 8);
    const conceptCountLabel = searchActive ? `${conceptRows.length}/${nodes.length}` : nodes.length;
    const decisionRows = decisions.slice(0, 6);
    const uploadRows = state.uploads.slice(0, 6);

    els.directoryContent.innerHTML = `
      <div class="panel-title directory-title">
        <div class="directory-title-main">
          <h2><span data-icon="folder"></span> 知识目录</h2>
          <button class="icon-button directory-add-button" type="button" data-browse-knowledge-files aria-label="增加文件或文件夹">
            <span data-icon="plus"></span>
          </button>
        </div>
        <button class="icon-button subtle" type="button" data-collapse-directory aria-label="折叠知识目录">
          <span data-icon="chevron-left"></span>
        </button>
      </div>
      <div class="directory-body">
        ${uploadRows.length ? `
          <section class="directory-section upload-queue">
            <div class="directory-section-head"><h3>上传队列</h3><span>${state.uploads.length}</span></div>
            <div class="directory-list">
              ${uploadRows.map((file) => {
                const progress = uploadProgress(file);
                const statusText = uploadCompactStatusText(file, progress);
                return `
                <div class="directory-upload-row ${uploadStatusClass(file)}" data-upload-status="${escapeHtml(file.status)}">
                  <span data-icon="${uploadStatusIcon(file)}"></span>
                  <div class="upload-file-summary">
                    <div class="upload-file-name">
                      <strong title="${escapeHtml(file.name)}">${escapeHtml(file.name)}</strong>
                    </div>
                    <p class="upload-file-meta" title="${escapeHtml(statusText)}">${escapeHtml(formatBytes(file.size))} · ${escapeHtml(trim(statusText, 34))}</p>
                    ${file.error ? `<p class="upload-error-message">${escapeHtml(file.message || uploadStatusLabel(file.status))}</p>` : ""}
                    <div class="upload-progress-track" role="progressbar" aria-label="${escapeHtml(file.name)} 分析进度" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${progress}">
                      <i style="width: ${progress}%"></i>
                    </div>
                  </div>
                </div>
              `;
              }).join("")}
            </div>
          </section>
        ` : ""}
        <section class="directory-section">
          <div class="directory-section-head"><h3>教材</h3><span>${books.length || 0}</span></div>
          <div class="directory-list">
            ${bookRows.map((book, index) => {
              const hidden = state.hiddenBookIds.has(book.id);
              const visibilityIcon = hidden ? "eye-off" : "eye";
              return `
              <div class="directory-row directory-book-row ${hidden ? "is-book-hidden" : ""} ${book.placeholder ? "is-placeholder" : ""}" data-book-row="${escapeHtml(book.id)}">
                <button class="directory-book-main" type="button" data-directory-book="${escapeHtml(book.id)}" ${book.placeholder ? "disabled" : ""}>
                  <i class="directory-dot" style="background:${safeColor(book.color, PALETTE[index % PALETTE.length])}"></i>
                  <span>
                    <strong>${escapeHtml(book.title)}</strong>
                    <em>${book.pages ? `${book.pages} 页 · ` : ""}${book.chunks ? `${book.chunks} 段` : "待解析"}</em>
                  </span>
                </button>
                ${book.placeholder ? "" : `
                  <div class="book-row-actions" aria-label="${escapeHtml(book.title)} 可见性和删除">
                    <button class="book-action-button" type="button" data-toggle-book-visibility="${escapeHtml(book.id)}" aria-label="${hidden ? "显示" : "隐藏"}${escapeHtml(book.title)}" aria-pressed="${hidden}">
                      <span data-icon="${visibilityIcon}"></span>
                    </button>
                    <button class="book-action-button danger" type="button" data-delete-book="${escapeHtml(book.id)}" aria-label="删除${escapeHtml(book.title)}">
                      <span data-icon="trash"></span>
                    </button>
                  </div>
                `}
              </div>
              `;
            }).join("")}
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
          <div class="directory-section-head"><h3>${searchActive ? "搜索命中" : "核心概念"}</h3><span>${conceptCountLabel}</span></div>
          <div class="directory-list">
            ${conceptRows.length ? conceptRows.map((node) => `
              <button class="directory-row compact ${searchMatchIds.has(node.id) ? "is-search-match" : ""} ${state.searchLeadNodeId === node.id ? "is-search-lead" : ""} ${state.selectedNodeId === node.id ? "is-selected" : ""}" type="button" data-directory-node="${escapeHtml(node.id)}">
                <span data-icon="atom"></span>
                <span>
                  <strong>${escapeHtml(node.label)}</strong>
                  <em>${escapeHtml(node.conceptType || node.type)} · ${(node.importance * 100).toFixed(0)}%</em>
                </span>
              </button>
            `).join("") : `<p class="directory-empty">${searchActive ? "没有匹配的知识节点。" : "暂无核心概念。"}</p>`}
          </div>
        </section>
        <section class="directory-section">
          <div class="directory-section-head"><h3>整合决策</h3><span>${decisions.length}</span></div>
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
    els.directoryContent.querySelector("[data-browse-knowledge-files]").addEventListener("click", openUploadFilePicker);
    els.directoryContent.querySelectorAll("[data-toggle-book-visibility]").forEach((button) => {
      button.addEventListener("click", () => toggleBookVisibility(button.dataset.toggleBookVisibility));
    });
    els.directoryContent.querySelectorAll("[data-delete-book]").forEach((button) => {
      button.addEventListener("click", () => confirmDeleteBook(button.dataset.deleteBook));
    });
    els.directoryContent.querySelectorAll("[data-directory-node]").forEach((button) => {
      button.addEventListener("click", () => focusDirectoryNode(button.dataset.directoryNode));
    });
    els.directoryContent.querySelectorAll("[data-directory-chapter], [data-directory-book], [data-directory-decision]").forEach((button) => {
      button.addEventListener("click", revealGraph);
    });
  }

  function toggleBookVisibility(bookId) {
    const id = String(bookId || "");
    if (!id || state.deletedBookIds.has(id)) return;
    if (state.hiddenBookIds.has(id)) state.hiddenBookIds.delete(id);
    else state.hiddenBookIds.add(id);
    refreshVisibleState();
  }

  function confirmDeleteBook(bookId) {
    const id = String(bookId || "");
    const book = state.books.find((item) => item.id === id);
    if (!book || state.deletedBookIds.has(id)) return;
    const confirmed = window.confirm(`删除《${book.title}》后，会从当前图谱中移除该教材及关联知识点。确认删除吗？`);
    if (!confirmed) return;
    state.deletedBookIds.add(id);
    state.hiddenBookIds.delete(id);
    refreshVisibleState();
  }

  function buildDirectoryChapters() {
    const map = new Map();
    visibleChunks().forEach((chunk) => {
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
    const node = resolveNode(nodeId);
    if (!node) return;
    revealGraph();
    els.nodeSearch.value = node.label;
    applyNodeSearch(node.label, { leadNodeId: node.id, focusLead: true });
    selectGraphNode(node.id, { focus: true, openInspector: true });
  }

  function safeColor(value, fallback) {
    const color = String(value || "").trim();
    return /^#[0-9a-f]{3,8}$/i.test(color) ? color : fallback;
  }

  function showProjects() {
    state.currentView = "projects";
    state.autoRevealGraph = false;
    document.body.classList.add("projects-mode");
    els.projectsView.classList.remove("hidden");
    els.workspaceView.classList.add("hidden");
    renderSampleGraph();
  }

  function startNewProject() {
    state.projectId = "";
    state.draftProject = true;
    state.workspaceTitleOverride = "新建项目";
    resetWorkspaceData({ title: "新建项目", dataSource: "empty" });
    showWorkspace({ revealGraph: false });
  }

  function openDemoWorkspace() {
    state.projectId = "default";
    state.draftProject = false;
    state.workspaceTitleOverride = "";
    showWorkspace({ revealGraph: true });
    loadData();
  }

  function showWorkspace(options = {}) {
    const shouldRevealGraph = options.revealGraph !== false;
    state.currentView = "workspace";
    state.autoRevealGraph = shouldRevealGraph;
    document.body.classList.remove("projects-mode");
    els.projectsView.classList.add("hidden");
    els.workspaceView.classList.remove("hidden");
    if (shouldRevealGraph && visibleNodes().length) {
      revealGraph();
    } else {
      showGraphPlaceholder();
      renderWorkspaceMeta();
    }
    scheduleQuickPositionClamp();
  }

  function setMode(mode) {
    state.mode = mode;
    document.querySelectorAll("[data-mode]").forEach((button) => {
      button.classList.toggle("active", button.dataset.mode === mode);
    });
    if (mode === "add") {
      openAddNodeModal();
      els.emptyGraphHint.textContent = "填写节点信息后，PointPoint 会把它放进当前图谱。";
    } else if (mode === "connect") {
      els.emptyGraphHint.textContent = "单击目标节点即可创建关系。";
      if (state.manualNodeCreated) showConnectToast();
    } else {
      els.emptyGraphHint.textContent = "上传教材后生成图谱，或在下方直接提问查看带证据的回答。";
    }
  }

  function toggleRightPane(mode) {
    if (state.rightOpen && state.rightMode === mode) {
      closeRightPane();
      return;
    }
    if (mode === "review") {
      openReview();
    } else if (mode === "report") {
      openReport();
    }
  }

  function openIntegrationEntry() {
    openReview();
  }

  function openRagEntry() {
    revealGraph();
    expandQuickEntry("rag");
  }

  function openDialogEntry() {
    revealGraph();
    expandQuickEntry("dialog");
  }

  function expandQuickEntry(kind) {
    state.quickExpanded = true;
    state.quickEntryKind = kind;
    if (els.quickText) {
      els.quickText.placeholder = kind === "rag"
        ? "输入教材问题，PointPoint 会优先用后端 RAG 返回带出处的回答。"
        : "像和助教对话一样提问：让 PointPoint 解释、定位节点，或比较两个教材里的说法。";
    }
    renderQuickExtract();
    window.setTimeout(() => els.quickText?.focus(), 0);
    setRightToolState();
  }

  function openReview() {
    state.rightMode = "review";
    state.rightOpen = true;
    syncRightLayoutState();
    setRightTool("integrationEntry");
    renderReviewPane();
    scheduleWorkspaceFit();
  }

  function openReport() {
    state.rightMode = "report";
    state.rightOpen = true;
    syncRightLayoutState();
    setRightTool("reportEntry");
    renderReportPane();
    scheduleWorkspaceFit();
  }

  function closeRightPane() {
    state.rightOpen = false;
    syncRightLayoutState();
    [els.reviewButton, els.integrationEntry, els.reportEntry]
      .filter(Boolean)
      .forEach((button) => button.classList.remove("active-orange"));
    setRightToolState();
    scheduleWorkspaceFit();
  }

  function syncRightLayoutState() {
    const grid = els.workspaceGrid;
    grid.classList.toggle("right-collapsed", !state.rightOpen);
    grid.classList.toggle("review-open", state.rightOpen && state.rightMode === "review");
    grid.classList.toggle("report-open", state.rightOpen && state.rightMode === "report");
    grid.classList.toggle("node-open", state.rightOpen && state.rightMode === "node");
    grid.classList.toggle("review-closed", !state.rightOpen && state.rightMode === "review");
    scheduleQuickPositionClamp();
  }

  function scheduleWorkspaceFit() {
    if (!state.graph || !state.graphVisible) return;
    window.setTimeout(fitGraph, 220);
  }

  function setRightTool(activeId) {
    [els.reviewButton, els.integrationEntry, els.ragEntry, els.dialogEntry, els.reportEntry]
      .filter(Boolean)
      .forEach((button) => button.classList.remove("active-orange"));
    if (els[activeId]) els[activeId].classList.add("active-orange");
    setRightToolState(activeId);
  }

  function setRightToolState(activeId = "") {
    [
      ["reviewButton", "review"],
      ["integrationEntry", "review"],
      ["reportEntry", "report"]
    ].forEach(([id, mode]) => {
      const button = els[id];
      if (!button) return;
      const expanded = Boolean(state.rightOpen && state.rightMode === mode && activeId === id);
      button.setAttribute("aria-expanded", expanded ? "true" : "false");
      button.setAttribute("aria-controls", "rightPane");
    });
    if (els.ragEntry) {
      els.ragEntry.setAttribute("aria-expanded", String(state.quickExpanded));
      els.ragEntry.classList.toggle("active-orange", state.quickExpanded && state.quickEntryKind === "rag");
    }
    if (els.dialogEntry) {
      els.dialogEntry.setAttribute("aria-expanded", String(state.quickExpanded));
      els.dialogEntry.classList.toggle("active-orange", state.quickExpanded && state.quickEntryKind === "dialog");
    }
  }

  function renderReviewPane() {
    const suggestions = state.payload?.rag?.suggestedQuestions || [];
    const decisions = visibleDecisions();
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
    const decisionMarkup = decisions.length ? decisions.slice(0, 12).map((decision) => `
      <article class="review-item decision-row" data-decision-id="${escapeHtml(decision.id)}">
        <span class="review-badge">${escapeHtml(decision.action)}</span>
        <div>
          <strong>${escapeHtml(decision.title)}</strong>
          <p>${escapeHtml(decision.reason)}</p>
          <p class="review-meta">confidence ${(decision.confidence * 100).toFixed(0)}% · ${escapeHtml(decision.teacherStatus || "pending")}${decision.semanticStatus ? ` · ${escapeHtml(decision.semanticStatus)}` : ""}</p>
          <textarea class="feedback-note" rows="2" placeholder="自然语言反馈：例如“不要合并，保留为独立专题”或“这个噪声节点可以隐藏”"></textarea>
          <div class="review-actions">
            <button type="button" class="semantic" data-feedback-action="auto">应用语义</button>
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
        <h2>整合决策</h2>
        <button class="icon-button subtle" type="button" data-close-right aria-label="关闭审查">
          <span data-icon="x"></span>
        </button>
      </div>
      <div class="review-panel-controls">
        <div class="review-count-row">
          <strong>${decisions.length} 个</strong><span>整合决策</span>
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

  function renderReportPane() {
    const stats = buildReportStats();
    const contentWarn = Number.isFinite(stats.contentCompressionRatio) && stats.contentCompressionRatio > 0.3;
    const acceptance = buildAcceptanceStatus(stats);
    els.rightPane.className = "right-pane report-pane";
    els.rightPane.innerHTML = `
      <div class="right-title">
        <h2>整合报告</h2>
        <button class="icon-button subtle" type="button" data-close-right aria-label="关闭报告">
          <span data-icon="x"></span>
        </button>
      </div>
      <div class="right-pane-body report-body">
        <section class="report-hero">
          <strong>${escapeHtml(stats.targetStatus)}</strong>
          <p>${escapeHtml(stats.summary)}</p>
        </section>
        <section class="report-metric-grid" aria-label="图谱统计">
          ${renderReportMetric("节点", stats.nodeCount)}
          ${renderReportMetric("边", stats.edgeCount)}
          ${renderReportMetric("决策", stats.decisionCount)}
          ${renderReportMetric("目标", formatPercent(stats.targetRatio))}
        </section>
        <section class="report-section">
          <h3>验收状态</h3>
          <div class="acceptance-status-grid">
            ${acceptance.map(renderAcceptanceStatusCard).join("")}
          </div>
        </section>
        <section class="report-section">
          <h3>整合动作</h3>
          <div class="report-action-row">
            <span><b>${stats.actionCounts.merge}</b> merge</span>
            <span><b>${stats.actionCounts.keep}</b> keep</span>
            <span><b>${stats.actionCounts.remove}</b> remove</span>
          </div>
        </section>
        <section class="report-section">
          <h3>压缩可见性</h3>
          <div class="report-ratio-list">
            <div><span>原始节点</span><strong>${formatNumber(stats.originalNodes)}</strong></div>
            <div><span>整合后节点</span><strong>${formatNumber(stats.integratedNodes)}</strong></div>
            <div><span>移除节点</span><strong>${formatNumber(stats.removedNodes)}</strong></div>
            <div><span>图谱压缩比</span><strong>${formatPercent(stats.graphCompressionRatio)}</strong></div>
            <div class="${contentWarn ? "is-warning" : ""}"><span>内容压缩比</span><strong>${formatPercent(stats.contentCompressionRatio)}</strong></div>
            <div><span>target ratio</span><strong>${formatPercent(stats.targetRatio)}</strong></div>
            <div><span>status</span><strong>${escapeHtml(stats.targetMet ? "met" : "needs review")}</strong></div>
          </div>
          ${contentWarn ? `
            <p class="report-note warning">内容压缩比超过 30%。当前口径按 payload 的 content_compression_ratio 展示；若工作包 D 更新了新 payload，应以新 payload 的 graph/integration/report 统计为准。</p>
          ` : `
            <p class="report-note">当前压缩状态来自 payload 的 integration.stats 与 compressionPolicy。</p>
          `}
        </section>
        <section class="report-section">
          <h3>Token 消耗估算</h3>
          <div class="report-ratio-list">
            <div><span>解析/抽取估算</span><strong>${formatNumber(stats.tokenStats.extract)}</strong></div>
            <div><span>RAG 查询估算</span><strong>${formatNumber(stats.tokenStats.rag)}</strong></div>
            <div><span>整合决策估算</span><strong>${formatNumber(stats.tokenStats.decisions)}</strong></div>
            <div><span>总估算</span><strong>${formatNumber(stats.tokenStats.total)}</strong></div>
          </div>
          <p class="report-note">Demo 口径：按中文约 1 token / 1.8 字符估算；未接入真实模型账单时用于评审展示。</p>
        </section>
        <section class="report-section">
          <h3>报告摘要</h3>
          <ul class="report-bullets">
            ${stats.bullets.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}
          </ul>
        </section>
      </div>
    `;
    installIcons(els.rightPane);
    els.rightPane.querySelector("[data-close-right]").addEventListener("click", closeRightPane);
  }

  function renderReportMetric(label, value) {
    return `
      <div class="report-metric">
        <span>${escapeHtml(label)}</span>
        <strong>${escapeHtml(String(value))}</strong>
      </div>
    `;
  }

  function renderAcceptanceStatusCard(item) {
    return `
      <article class="acceptance-status-card ${escapeHtml(item.tone)}">
        <span>${escapeHtml(item.label)}</span>
        <strong>${escapeHtml(item.value)}</strong>
        <em>${escapeHtml(item.detail)}</em>
      </article>
    `;
  }

  function buildReportStats() {
    const integrationStats = state.payload?.integration?.stats || {};
    const policy = state.payload?.compressionPolicy || state.payload?.compression_policy || {};
    const decisions = state.decisions;
    const actionCounts = decisions.reduce((acc, decision) => {
      const action = decision.action || "keep";
      acc[action] = (acc[action] || 0) + 1;
      return acc;
    }, { merge: 0, keep: 0, remove: 0 });
    const originalNodes = numericStat(integrationStats.original_nodes, integrationStats.originalNodes, state.payload?.atomic?.stats?.knowledge_points, state.nodes.length);
    const integratedNodes = numericStat(integrationStats.integrated_nodes, integrationStats.integratedNodes, state.nodes.length);
    const removedNodes = numericStat(integrationStats.removed_nodes, integrationStats.removedNodes, Math.max(0, originalNodes - integratedNodes));
    const graphCompressionRatio = numericStat(integrationStats.graph_compression_ratio, integrationStats.graphCompressionRatio, originalNodes ? integratedNodes / originalNodes : null);
    const contentCompressionRatio = numericStat(integrationStats.content_compression_ratio, integrationStats.contentCompressionRatio, null);
    const targetRatio = numericStat(integrationStats.target_ratio, integrationStats.targetRatio, policy.target_ratio, policy.targetRatio, 0.3);
    const targetMet = Boolean(integrationStats.target_met ?? integrationStats.targetMet ?? (Number.isFinite(graphCompressionRatio) && graphCompressionRatio <= targetRatio));
    const summary = state.payload?.report?.summary || "当前 payload 尚未提供报告摘要。";
    const tokenStats = estimateTokenUsage();
    const bullets = normalizeArray(state.payload?.report?.bullets).length
      ? normalizeArray(state.payload.report.bullets)
      : ["图谱、整合决策、RAG 和教师反馈共用当前 payload。"];
    const localFeedbackCount = state.decisions.reduce((sum, decision) => sum + decision.feedbackHistory.filter((item) => item.semanticIntent || item.offline || item.by === "teacher").length, 0);
    const semanticFeedbackCount = state.decisions.reduce((sum, decision) => sum + decision.feedbackHistory.filter((item) => item.semanticIntent).length, 0);
    return {
      nodeCount: formatNumber(state.nodes.length),
      edgeCount: formatNumber(state.edges.length),
      decisionCount: formatNumber(state.decisions.length),
      originalNodes,
      integratedNodes,
      removedNodes,
      graphCompressionRatio,
      contentCompressionRatio,
      targetRatio,
      targetMet,
      tokenStats,
      targetStatus: targetMet ? "压缩目标已达成" : "压缩目标待复核",
      summary,
      bullets,
      localFeedbackCount,
      semanticFeedbackCount,
      actionCounts: {
        merge: actionCounts.merge || 0,
        keep: actionCounts.keep || 0,
        remove: actionCounts.remove || 0
      }
    };
  }

  function buildAcceptanceStatus(stats) {
    const inputScope = state.payload?.inputScope || state.payload?.input_scope || {};
    const selectedBooks = normalizeArray(inputScope.selectedBooks || inputScope.selected_books);
    const looksSevenBook = state.books.length >= 7 || selectedBooks.length >= 7;
    const llmStatus = resolveLlmStatus();
    const embeddingStatus = resolveEmbeddingStatus();
    return [
      {
        label: "Excel",
        value: "已支持",
        detail: "上传解析链路支持 PDF/TXT/MD/DOCX/CSV/XLSX/XLS，表格会转为带工作表出处的 chunk。",
        tone: "ok"
      },
      {
        label: "LLM",
        value: llmStatus.value,
        detail: llmStatus.detail,
        tone: llmStatus.tone
      },
      {
        label: "Embedding",
        value: embeddingStatus.value,
        detail: embeddingStatus.detail,
        tone: embeddingStatus.tone
      },
      {
        label: "7 本报告",
        value: looksSevenBook ? `${state.books.length} 本在线` : `${SEVEN_BOOK_STATS.bookCount} 本已验证`,
        detail: looksSevenBook
          ? "当前 payload 直接展示 7 本教材。"
          : `${SEVEN_BOOK_STATS.totalSize} / ${formatNumber(SEVEN_BOOK_STATS.knowledgePoints)} 知识点 / 报告已改 7 本口径。`,
        tone: "ok"
      },
      {
        label: "反馈语义",
        value: `${stats.semanticFeedbackCount} 条已应用`,
        detail: stats.semanticFeedbackCount
          ? "自然语言反馈已改变 decision 或 graph demo 状态。"
          : "在整合面板输入自然语言并点“应用语义”即可改变状态。",
        tone: stats.semanticFeedbackCount ? "ok" : "watch"
      }
    ];
  }

  function resolveLlmStatus() {
    const latest = [...state.quickMessages].reverse().find((message) => message.lui?.status);
    if (latest?.lui?.status) {
      return {
        value: latest.lui.status,
        detail: `${latest.lui.model || "gpt-5.5"} / ${latest.lui.reasoning_effort || "high"}`,
        tone: latest.lui.status === "ok" ? "ok" : "watch"
      };
    }
    const pipeline = state.ragResult?.pipeline || {};
    const synthesis = pipeline.llm_synthesis || pipeline.llmSynthesis || "";
    if (synthesis) {
      return {
        value: synthesis,
        detail: "RAG pipeline 已返回 LLM synthesis 状态。",
        tone: synthesis === "ok" ? "ok" : "watch"
      };
    }
    return { value: "not_configured", detail: "未配置时使用本地 RAG/规则兜底。", tone: "watch" };
  }

  function resolveEmbeddingStatus() {
    const pipeline = state.ragResult?.pipeline || {};
    const embedding = pipeline.embedding || pipeline.dense_embedding || state.payload?.retrieval?.embedding || state.payload?.embedding;
    if (typeof embedding === "object" && embedding) {
      const status = embedding.status || embedding.model || "available";
      return { value: String(status), detail: "查询/索引 pipeline 已暴露 embedding metadata。", tone: status === "not_configured" ? "watch" : "ok" };
    }
    if (embedding) {
      return { value: String(embedding), detail: "查询/索引 pipeline 已暴露 embedding metadata。", tone: String(embedding).includes("not_configured") ? "watch" : "ok" };
    }
    return { value: "fallback", detail: "无密钥时走 BM25/alias/RRF；私有索引已有 embedding 证据。", tone: "watch" };
  }

  function estimateTokenUsage() {
    const chunkChars = visibleChunks().reduce((sum, chunk) => {
      const text = chunk.text || chunk.excerpt || chunk.content || "";
      return sum + String(text).length;
    }, 0);
    const decisionChars = state.decisions.reduce((sum, decision) => {
      return sum + String(decision.reason || "").length + String(decision.title || "").length;
    }, 0);
    const ragChars = state.quickMessages.reduce((sum, message) => sum + String(message.text || "").length, 0) + (state.ragResult?.answer || "").length;
    const extract = Math.round(chunkChars / 1.8);
    const decisions = Math.round(decisionChars / 1.8);
    const rag = Math.round(ragChars / 1.8);
    return { extract, rag, decisions, total: extract + rag + decisions };
  }

  function numericStat(...values) {
    for (const value of values) {
      if (value === null || value === undefined || value === "") continue;
      const number = Number(value);
      if (Number.isFinite(number)) return number;
    }
    return NaN;
  }

  function formatNumber(value) {
    const number = Number(value);
    if (!Number.isFinite(number)) return "—";
    return number.toLocaleString("en-US");
  }

  function formatPercent(value) {
    const number = Number(value);
    if (!Number.isFinite(number)) return "—";
    return `${(number * 100).toFixed(number < 0.1 ? 1 : 0)}%`;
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
    setMode("connect");
    showConnectToast();
    openNodeInspector();
  }

  function openNodeInspector(nodeOrId = null) {
    const node = resolveNode(nodeOrId);
    state.selectedNodeId = node?.id || null;
    state.rightMode = "node";
    state.rightOpen = true;
    syncRightLayoutState();
    if (els.reviewButton) els.reviewButton.classList.remove("active-orange");
    setRightToolState();
    renderNodeInspector(node);
    refreshGraphStyles();
    renderKnowledgeDirectory();
    scheduleWorkspaceFit();
  }

  function renderNodeInspector(node) {
    if (!node) {
      els.rightPane.className = "right-pane node-inspector";
      els.rightPane.innerHTML = `
        <div class="node-inspector-head">
          <div>
            <h2>手动节点</h2>
            <div class="inspector-pills">
              <span class="inspector-pill">手动的</span>
            </div>
          </div>
          <div class="node-inspector-actions">
            <button class="icon-button subtle" type="button" data-close-right aria-label="关闭"><span data-icon="x"></span></button>
          </div>
        </div>
        <div class="node-inspector-body"><p class="inspector-empty">这个节点还没有来自 payload 的教材出处。</p></div>
      `;
      installIcons(els.rightPane);
      els.rightPane.querySelector("[data-close-right]").addEventListener("click", closeRightPane);
      return;
    }

    const evidence = buildNodeEvidence(node);
    const linkedDecisions = findNodeDecisions(node);
    const sourceLabel = evidence.length ? `${evidence.length} 条原文出处` : "无原文出处";
    const pageLabel = formatNodePages(node, evidence);
    const compressedKnowledge = buildCompressedKnowledgePoint(node, evidence, linkedDecisions);
    els.rightPane.className = "right-pane node-inspector";
    els.rightPane.innerHTML = `
      <div class="node-inspector-head">
        <div>
          <h2>${escapeHtml(node.label)}</h2>
          <div class="inspector-pills">
            <span class="inspector-pill">${escapeHtml(node.conceptType || node.type || "概念")}</span>
            <span class="inspector-pill">${escapeHtml(sourceLabel)}</span>
            ${pageLabel ? `<span class="inspector-pill">${escapeHtml(pageLabel)}</span>` : ""}
          </div>
        </div>
        <div class="node-inspector-actions">
          <button class="icon-button subtle" type="button" data-close-right aria-label="关闭"><span data-icon="x"></span></button>
        </div>
      </div>
      <div class="node-inspector-body">
        <section class="node-detail-section">
          <h3>压缩后的知识点</h3>
          <article class="compressed-node-card">
            <strong>${escapeHtml(compressedKnowledge.title)}</strong>
            <p>${escapeHtml(compressedKnowledge.text)}</p>
            ${compressedKnowledge.reason ? `<em>${escapeHtml(compressedKnowledge.reason)}</em>` : ""}
          </article>
        </section>
        <section class="node-detail-section">
          <h3>原文位置链接</h3>
          <div class="node-source-list">
            ${evidence.length ? evidence.map((item) => `
              <article class="node-source-card" id="${escapeHtml(sourceAnchorId(item))}">
                <strong>${escapeHtml(item.bookTitle || "教材")}</strong>
                <a class="source-location-link" href="#${escapeHtml(sourceAnchorId(item))}" data-source-location="${escapeHtml(sourceAnchorId(item))}">
                  ${escapeHtml(formatSourceLocation(item))}
                </a>
                <dl>
                  <div><dt>章节</dt><dd>${escapeHtml(item.chapter || "未识别章节")}</dd></div>
                  <div><dt>页码</dt><dd>${escapeHtml(item.page ? `p.${item.page}` : "页码待补")}</dd></div>
                  <div><dt>出处</dt><dd>${escapeHtml(item.id || item.chunkId || "payload")}</dd></div>
                </dl>
                <blockquote>${escapeHtml(item.excerpt || "payload 未提供短摘录。")}</blockquote>
              </article>
            `).join("") : `<p class="inspector-empty">payload 未提供 sourceChunkIds 或可匹配章节。</p>`}
          </div>
        </section>
        <section class="node-detail-section">
          <h3>相关整合决策</h3>
          <div class="node-decision-list">
            ${linkedDecisions.length ? linkedDecisions.map((decision) => `
              <article class="node-decision-card">
                <span class="decision-chip ${escapeHtml(decision.action)}">${escapeHtml(decision.action)}</span>
                <div>
                  <strong>${escapeHtml(decision.title)}</strong>
                  <p>${escapeHtml(decision.reason || "未提供决策说明。")}</p>
                  <em>confidence ${(decision.confidence * 100).toFixed(0)}% · ${escapeHtml(decision.teacherStatus || "pending")}</em>
                </div>
              </article>
            `).join("") : `<p class="inspector-empty">暂无关联整合决策。</p>`}
          </div>
        </section>
      </div>
    `;
    installIcons(els.rightPane);
    els.rightPane.querySelector("[data-close-right]").addEventListener("click", closeRightPane);
    els.rightPane.querySelectorAll("[data-source-location]").forEach((link) => {
      link.addEventListener("click", handleSourceLocationClick);
    });
  }

  function buildCompressedKnowledgePoint(node, evidence, linkedDecisions) {
    const primaryDecision = linkedDecisions.find((decision) => decision.resultNodeId === node.id) || linkedDecisions[0];
    const evidenceText = node.excerpt || evidence[0]?.excerpt || "";
    const support = evidence.length
      ? `证据覆盖 ${evidence.map(formatSourceLocation).join("；")}。`
      : "payload 暂未提供可定位的原文出处。";
    return {
      title: node.label,
      text: evidenceText || node.definition || "payload 未提供压缩摘要。",
      reason: primaryDecision?.reason ? `整合依据：${primaryDecision.reason} ${support}` : support
    };
  }

  function formatSourceLocation(item) {
    const pieces = [
      item.bookTitle || "教材",
      item.chapter || "未识别章节",
      item.page ? `p.${item.page}` : "页码待补"
    ];
    return pieces.join(" / ");
  }

  function sourceAnchorId(item) {
    const raw = item.id || `${item.bookTitle || "source"}-${item.page || "page"}`;
    return `source-${String(raw).replace(/[^a-zA-Z0-9_-]+/g, "-")}`;
  }

  function handleSourceLocationClick(event) {
    event.preventDefault();
    const id = event.currentTarget.dataset.sourceLocation;
    const target = id ? document.getElementById(id) : null;
    if (!target) return;
    target.classList.remove("is-targeted");
    window.location.hash = id;
    requestAnimationFrame(() => {
      target.classList.add("is-targeted");
      target.scrollIntoView({ block: "nearest" });
    });
  }

  function resolveNode(nodeOrId) {
    if (!nodeOrId) return null;
    if (typeof nodeOrId === "object" && nodeOrId.id) return nodeIsVisible(nodeOrId) ? nodeOrId : null;
    const id = String(nodeOrId);
    return visibleNodes().find((node) => node.id === id) || null;
  }

  function buildNodeEvidence(node) {
    const chunkById = new Map(visibleChunks().map((chunk) => [String(chunk.id || chunk.chunkId || ""), chunk]));
    const evidence = [];
    node.sourceChunkIds.forEach((chunkId) => {
      const chunk = chunkById.get(String(chunkId));
      if (chunk) evidence.push(normalizeEvidenceChunk(chunk));
    });
    if (!evidence.length) {
      normalizeArray(node.raw?.source_support?.evidence || node.raw?.sourceSupport?.evidence).forEach((item) => {
        evidence.push(normalizeEvidenceChunk(item));
      });
    }
    if (!evidence.length) {
      normalizeArray(node.pages).forEach((page) => {
        const pageBookId = page.bookId || page.book || "";
        const pageNumber = Number(page.page || page.pageNumber || page);
        const chunk = visibleChunks().find((item) => {
          const sameBook = !pageBookId || item.book === pageBookId || item.bookId === pageBookId || item.bookTitle === page.bookTitle;
          return sameBook && Number(item.page) === pageNumber;
        });
        evidence.push(normalizeEvidenceChunk(chunk || page, node));
      });
    }
    return dedupeEvidence(evidence).slice(0, 6);
  }

  function normalizeEvidenceChunk(item, node = null) {
    const bookId = item.bookId || item.book || "";
    return {
      id: item.id || item.chunkId || item.chunk_id || "",
      bookId,
      bookTitle: item.bookTitle || item.book_title || item.title || findBookTitle(bookId) || node?.bookTitles?.[0] || "教材",
      chapter: item.chapter || item.section || item.sectionTitle || "",
      page: item.page || item.pageNumber || "",
      excerpt: item.excerpt || item.text || item.content || node?.excerpt || ""
    };
  }

  function dedupeEvidence(evidence) {
    const seen = new Set();
    return evidence.filter((item) => {
      const key = `${item.id || item.bookTitle}:${item.page}:${item.excerpt.slice(0, 32)}`;
      if (seen.has(key)) return false;
      seen.add(key);
      return item.bookTitle || item.page || item.excerpt;
    });
  }

  function findNodeDecisions(node) {
    const nodeChunkIds = new Set(node.sourceChunkIds);
    return visibleDecisions().filter((decision) => {
      if (String(decision.resultNodeId || "") === node.id) return true;
      if (decision.affectedNodeIds.includes(node.id)) return true;
      const supportIds = normalizeArray(decision.sourceSupport?.source_chunk_ids || decision.sourceSupport?.sourceChunkIds).map(String);
      const evidenceIds = normalizeArray(decision.sourceSupport?.evidence).map((item) => String(item.chunkId || item.id || ""));
      return [...supportIds, ...evidenceIds].some((id) => nodeChunkIds.has(id));
    });
  }

  function formatNodePages(node, evidence) {
    const pages = evidence.map((item) => Number(item.page)).filter(Number.isFinite);
    normalizeArray(node.pages).forEach((page) => {
      const value = Number(page.page || page.pageNumber || page);
      if (Number.isFinite(value)) pages.push(value);
    });
    return formatPageLabel([...new Set(pages)]);
  }

  function findBookTitle(bookId) {
    if (!bookId) return "";
    return state.books.find((book) => book.id === String(bookId))?.title || "";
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

  function openUploadFilePicker() {
    if (!els.globalFileInput) return;
    if (state.currentView !== "workspace") showWorkspace({ revealGraph: false });
    setDirectoryOpen(true);
    els.globalFileInput.click();
  }

  function bindGlobalDropUpload() {
    document.addEventListener("dragenter", handleGlobalDragEnter);
    document.addEventListener("dragover", handleGlobalDragOver);
    document.addEventListener("dragleave", handleGlobalDragLeave);
    document.addEventListener("drop", handleGlobalDrop);
    window.addEventListener("dragend", () => setGlobalDropOverlay(false));
    window.addEventListener("blur", () => setGlobalDropOverlay(false));
  }

  function handleGlobalDragEnter(event) {
    if (!isFileDrag(event)) return;
    event.preventDefault();
    state.dragDepth += 1;
    setGlobalDropOverlay(true);
  }

  function handleGlobalDragOver(event) {
    if (!isFileDrag(event)) return;
    event.preventDefault();
    event.dataTransfer.dropEffect = "copy";
    setGlobalDropOverlay(true);
  }

  function handleGlobalDragLeave(event) {
    if (!isFileDrag(event)) return;
    state.dragDepth = Math.max(0, state.dragDepth - 1);
    if (state.dragDepth === 0) setGlobalDropOverlay(false);
  }

  async function handleGlobalDrop(event) {
    if (!isFileDrag(event)) return;
    event.preventDefault();
    event.stopPropagation();
    state.dragDepth = 0;
    setGlobalDropOverlay(false);
    const files = await collectDroppedFiles(event.dataTransfer);
    handleUploadFiles(files);
  }

  function setGlobalDropOverlay(visible) {
    state.dragDepth = visible ? Math.max(1, state.dragDepth) : 0;
    if (!els.globalDropOverlay) return;
    els.globalDropOverlay.classList.toggle("hidden", !visible);
    els.globalDropOverlay.setAttribute("aria-hidden", String(!visible));
  }

  function isFileDrag(event) {
    return Array.from(event.dataTransfer?.types || []).includes("Files");
  }

  async function collectDroppedFiles(dataTransfer) {
    const items = Array.from(dataTransfer?.items || []);
    const entries = items
      .map((item) => item.webkitGetAsEntry?.())
      .filter(Boolean);
    if (!entries.length) {
      return Array.from(dataTransfer?.files || []);
    }
    const nested = await Promise.all(entries.map((entry) => readEntryFiles(entry)));
    return nested.flat();
  }

  async function readEntryFiles(entry) {
    if (entry.isFile) {
      return new Promise((resolve) => {
        entry.file((file) => resolve([file]), () => resolve([]));
      });
    }
    if (!entry.isDirectory) return [];
    const reader = entry.createReader();
    const children = [];
    while (true) {
      const batch = await new Promise((resolve) => {
        reader.readEntries(resolve, () => resolve([]));
      });
      if (!batch.length) break;
      children.push(...batch);
    }
    const nested = await Promise.all(children.map((child) => readEntryFiles(child)));
    return nested.flat();
  }

  async function handleUploadFiles(files) {
    if (!files.length) return;
    if (state.currentView !== "workspace") showWorkspace({ revealGraph: false });
    setDirectoryOpen(true);
    for (const file of files) {
      const item = {
        id: `upload-${Date.now()}-${Math.random().toString(16).slice(2)}`,
        name: file.name,
        format: detectFileFormat(file),
        size: file.size,
        status: "queued",
        progress: 0,
        message: "等待上传"
      };
      state.uploads.unshift(item);
      renderKnowledgeDirectory();
      const knownLimitError = describeKnownUploadLimitFailure(file);
      if (knownLimitError) {
        updateUpload(item.id, {
          status: "error",
          error: true,
          progress: 100,
          message: knownLimitError
        });
        continue;
      }
      try {
        await uploadFile(file, item.id);
      } catch (error) {
        const message = describeUploadFailure(error, file);
        updateUpload(item.id, {
          status: "error",
          error: true,
          progress: 100,
          message
        });
        if (!isUploadLimitError(error)) revealGraph();
      }
    }
  }

  function describeKnownUploadLimitFailure(file) {
    const limit = Number(state.backendMaxUploadBytes);
    if (!Number.isFinite(limit) || limit <= 0 || Number(file.size || 0) <= limit) return "";
    return `文件过大：${formatBytes(file.size)} 超过后端总量上限 ${formatUploadLimitLabel()}。分片上传可以绕开单请求体限制，但不能超过 POINTPOINT_MAX_UPLOAD_BYTES 和持久存储容量。`;
  }

  function describeUploadFailure(error, file) {
    const message = String(error?.message || error || "未知错误");
    if (isUploadLimitError(error)) {
      const limitText = formatUploadLimitLabel();
      const limitClause = limitText ? `当前后端上限 ${limitText}。` : "当前后端没有在 /api/health 返回上传上限。";
      return `文件过大，上传被后端拒绝（${formatBytes(file?.size || 0)}）。${limitClause}如需更大教材，需提高 POINTPOINT_MAX_UPLOAD_BYTES，并确认 runtime 磁盘有足够余量。`;
    }
    if (error?.name === "AbortError") {
      return `上传请求超时（${formatBytes(file?.size || 0)}）。请确认后端、代理超时和后台任务配置后重试。`;
    }
    if (/未连接到后端|failed to fetch|networkerror|api unavailable/i.test(message)) {
      return `后端连接失败，已保留当前静态图谱：${message}`;
    }
    return `上传失败：${message}`;
  }

  function isUploadLimitError(error) {
    const message = String(error?.message || error?.detail || error || "");
    return Number(error?.status) === 413
      || /413|too large|request entity too large|exceeds configured limit|超过后端限制|上传上限|文件过大/i.test(message);
  }

  async function uploadFile(file, uploadId) {
    await ensureWritableProject();
    updateUpload(uploadId, { status: "uploading", progress: 4, message: "正在准备上传文件" });
    const response = await uploadFileToBackend(file, uploadId);
    updateUpload(uploadId, { status: "processing", progress: 38, message: "上传完成，正在启动分析" });
    const task = await apiJson(`/api/projects/${encodeURIComponent(state.projectId)}/tasks/generate-graph`, {
      method: "POST",
      body: JSON.stringify({})
    }, 20000);
    const taskId = task.task_id || task.taskId || task.id;
    const statusUrl = task.status_url || task.statusUrl;
    const payload = response.payload || response.graph || response.data?.payload;
    if (payload) {
      applyUploadedPayload(payload);
      updateUpload(uploadId, { status: "done", error: false, progress: 100, message: "分析完成，图谱已更新" });
      return;
    }
    if (!taskId && !statusUrl) {
      updateUpload(uploadId, { status: "done", error: false, progress: 100, message: "上传完成，等待后端刷新图谱" });
      return;
    }
    await pollTask({ taskId, statusUrl, uploadId });
  }

  async function ensureWritableProject() {
    if (state.projectId && state.projectId !== "default" && !state.draftProject) return;
    const project = await apiJson("/api/projects", {
      method: "POST",
      body: JSON.stringify({
        name: state.workspaceTitleOverride || "Uploaded textbook graph",
        description: "Runtime project created from the browser upload flow."
      })
    }, 12000);
    const id = project.id || project.data?.id;
    if (!id) throw new Error("Project API did not return an id");
    state.projectId = id;
    state.draftProject = false;
    state.workspaceTitleOverride = project.name || state.workspaceTitleOverride || "新建项目";
    renderWorkspaceMeta();
  }

  async function uploadFileToBackend(file, uploadId) {
    if (shouldUseChunkedUpload(file)) {
      return uploadFileChunked(file, uploadId);
    }
    return uploadFileRawOrMultipart(file);
  }

  function shouldUseChunkedUpload(file) {
    const size = Number(file?.size || 0);
    const partSize = uploadPartSize();
    return size > CHUNKED_UPLOAD_THRESHOLD_BYTES || size > partSize * 1.5;
  }

  function uploadPartSize() {
    const configured = Number(state.backendUploadChunkBytes);
    if (Number.isFinite(configured) && configured >= 1024 * 1024) return configured;
    return FALLBACK_UPLOAD_CHUNK_BYTES;
  }

  function uploadTimeoutMs(byteSize) {
    const size = Math.max(1, Number(byteSize || 0));
    return Math.min(MAX_UPLOAD_REQUEST_TIMEOUT_MS, Math.max(30000, Math.ceil(size / (512 * 1024)) * 1000));
  }

  async function uploadFileRawOrMultipart(file) {
    const projectId = encodeURIComponent(state.projectId);
    const filename = encodeURIComponent(file.name || "upload.pdf");
    const contentType = file.type || "application/octet-stream";
    const rawPath = `/api/projects/${projectId}/textbooks/raw?filename=${filename}`;
    try {
      return await apiJson(rawPath, {
        method: "PUT",
        headers: { "Content-Type": contentType },
        body: file
      }, uploadTimeoutMs(file.size));
    } catch (error) {
      if (!isEndpointMissingError(error)) throw error;
    }

    const formData = new FormData();
    formData.append("file", file);
    formData.append("project_id", state.projectId);
    return apiJson(`/api/projects/${projectId}/textbooks`, { method: "POST", body: formData }, uploadTimeoutMs(file.size));
  }

  async function uploadFileChunked(file, uploadId) {
    const projectId = encodeURIComponent(state.projectId);
    const requestedPartSize = uploadPartSize();
    let chunkSessionId = "";
    try {
      updateUpload(uploadId, { status: "uploading", progress: 6, message: "正在初始化分片上传" });
      const init = await apiJson(`/api/projects/${projectId}/textbooks/chunked/init`, {
        method: "POST",
        body: JSON.stringify({
          filename: file.name || "upload.pdf",
          byte_size: file.size,
          content_type: file.type || "application/octet-stream",
          part_size: requestedPartSize
        })
      }, 20000);
      chunkSessionId = init.upload_id || init.uploadId;
      const partSize = Number(init.part_size || init.partSize || requestedPartSize);
      const totalParts = Number(init.total_parts || init.totalParts || Math.ceil(file.size / partSize));
      if (!chunkSessionId || !Number.isFinite(partSize) || partSize <= 0 || !Number.isFinite(totalParts) || totalParts <= 0) {
        throw new Error("后端分片初始化响应不完整");
      }
      for (let partIndex = 0; partIndex < totalParts; partIndex += 1) {
        const start = partIndex * partSize;
        const end = Math.min(file.size, start + partSize);
        const part = file.slice(start, end);
        const progress = Math.min(35, Math.max(8, Math.round(8 + (partIndex / totalParts) * 27)));
        updateUpload(uploadId, {
          status: "uploading",
          progress,
          message: `正在上传分片 ${partIndex + 1}/${totalParts}`
        });
        await apiJson(`/api/projects/${projectId}/textbooks/chunked/${encodeURIComponent(chunkSessionId)}/parts/${partIndex}`, {
          method: "PUT",
          headers: { "Content-Type": "application/octet-stream" },
          body: part
        }, uploadTimeoutMs(part.size));
      }
      updateUpload(uploadId, { status: "uploading", progress: 36, message: "分片上传完成，正在合并文件" });
      return await apiJson(`/api/projects/${projectId}/textbooks/chunked/${encodeURIComponent(chunkSessionId)}/complete`, {
        method: "POST",
        body: JSON.stringify({})
      }, uploadTimeoutMs(file.size));
    } catch (error) {
      if (chunkSessionId) {
        try {
          await apiJson(`/api/projects/${projectId}/textbooks/chunked/${encodeURIComponent(chunkSessionId)}`, {
            method: "DELETE"
          }, 8000);
        } catch (_) {
          // Best-effort cleanup; the original upload error is more important.
        }
      }
      throw error;
    }
  }

  function isEndpointMissingError(error) {
    return Number(error?.status) === 404 || Number(error?.status) === 405;
  }

  async function pollTask({ taskId, statusUrl, uploadId }) {
    for (let index = 0; index < TASK_POLL_LIMIT; index += 1) {
      updateUpload(uploadId, {
        status: "processing",
        progress: uploadPollProgress(index),
        message: `分析中，已完成 ${uploadPollProgress(index)}%`
      });
      await sleep(TASK_POLL_INTERVAL_MS);
      const path = statusUrl || `/api/tasks/${encodeURIComponent(taskId)}`;
      const body = await apiJson(path);
      const status = String(body.status || body.state || body.data?.status || "").toLowerCase();
      if (["failed", "error", "cancelled"].includes(status)) throw new Error(body.error || body.message || "Task failed");
      const payload = body.payload || body.result?.payload || body.data?.payload || body.graph || body.result?.graph;
      if (payload || ["done", "success", "succeeded", "completed", "complete"].includes(status)) {
        if (payload) applyUploadedPayload(payload);
        if (!payload) await refreshProjectGraph();
        updateUpload(uploadId, { status: "done", error: false, progress: 100, message: "分析完成，图谱已更新" });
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
    renderKnowledgeDirectory();
    revealGraph();
    if (state.rightMode === "review") renderReviewPane();
    if (state.rightMode === "report") renderReportPane();
    if (state.rightMode === "node") renderNodeInspector(resolveNode(state.selectedNodeId));
  }

  function updateUpload(uploadId, patch) {
    state.uploads = state.uploads.map((item) => {
      if (item.id !== uploadId) return item;
      const next = { ...item, ...patch };
      if (patch.progress !== undefined) next.progress = clamp(Number(patch.progress), 0, 100);
      return next;
    });
    renderKnowledgeDirectory();
  }

  async function handleRagQuery() {
    const question = els.quickText.value.trim();
    if (!question || state.ragLoading) return;
    state.ragLoading = true;
    state.quickMessages.push({ role: "user", text: question });
    els.quickText.value = "";
    renderQuickExtract();
    try {
      if (state.draftProject || !state.projectId) {
        throw new Error("当前项目还没有教材或图谱");
      }
      const body = await tryApiCandidates([
        [`/api/projects/${encodeURIComponent(state.projectId)}/lui/query`, {
          method: "POST",
          body: JSON.stringify({ question, top_k: 6 })
        }, 35000],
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
      state.ragResult = normalizeLuiResult(question, body, "api");
    } catch (error) {
      state.ragResult = localRagAnswer(question, error);
    } finally {
      state.ragLoading = false;
      state.quickExpanded = true;
      state.quickMessages.push({
        role: "assistant",
        text: state.ragResult.answer,
        citations: state.ragResult.citations || [],
        actions: state.ragResult.actions || [],
        lui: state.ragResult.lui || null,
        source: state.ragResult.source
      });
      renderQuickExtract();
      dispatchLuiGraphActions(state.ragResult);
    }
  }

  async function handleFeedbackSubmit(button) {
    const row = button.closest("[data-decision-id]");
    const decisionId = row?.dataset.decisionId;
    if (!decisionId) return;
    const requestedAction = button.dataset.feedbackAction;
    const note = row.querySelector(".feedback-note")?.value.trim() || "";
    const decision = state.decisions.find((item) => item.id === decisionId);
    const patch = inferFeedbackPatch(decision, requestedAction, note);
    patch.by = "teacher";
    patch.at = new Date().toISOString();
    patch.teacherStatus = "saved";
    try {
      row.classList.add("is-saving");
    } catch (_) {}
    try {
      await tryApiCandidates([
        [`/api/projects/${encodeURIComponent(state.projectId)}/feedback`, {
          method: "POST",
          body: JSON.stringify({ project_id: state.projectId, decision_id: decisionId, action: patch.action, note, semantic_intent: patch.semanticIntent })
        }, 12000],
        ["/api/feedback", {
          method: "POST",
          body: JSON.stringify({ project_id: state.projectId, decision_id: decisionId, action: patch.action, note, semantic_intent: patch.semanticIntent })
        }, 12000],
        ["/api/teacher-feedback", {
          method: "POST",
          body: JSON.stringify({ project_id: state.projectId, decision_id: decisionId, action: patch.action, note, semantic_intent: patch.semanticIntent })
        }, 12000]
      ]);
      updateDecisionFeedback(decisionId, { ...patch, teacherStatus: "saved-api" });
    } catch (_) {
      writeFeedbackCache(decisionId, { ...patch, teacherStatus: "saved-offline" });
      updateDecisionFeedback(decisionId, { ...patch, teacherStatus: "saved-offline" });
    }
    renderReviewPane();
  }

  function inferFeedbackPatch(decision, requestedAction, note) {
    const text = normalizeFeedbackText(note);
    let action = requestedAction === "auto" ? "" : requestedAction;
    let semanticIntent = requestedAction === "auto" ? "auto-unclassified" : `button-${requestedAction}`;
    const saysKeep = /不要(删除|隐藏|移除|去掉)|别(删|隐藏)|保留|恢复|留下|keep|restore/.test(text);
    const saysSplit = /不要合并|不应合并|不能合并|拆分|分开|独立|单列|独立说明|split|separate/.test(text);
    const saysRemove = /删除|隐藏|移除|去掉|去除|不展示|remove|hide|drop/.test(text);
    const saysMerge = /合并|归并|融合|压缩到|并入|merge|combine/.test(text);
    const saysAccept = /确认|同意|通过|正确|接受|approve|accept/.test(text);
    if (requestedAction === "auto") {
      if (saysSplit) {
        action = "keep";
        semanticIntent = "split-or-independent";
      } else if (saysKeep) {
        action = "keep";
        semanticIntent = "keep-or-restore";
      } else if (saysRemove) {
        action = "remove";
        semanticIntent = "remove-or-hide";
      } else if (saysMerge) {
        action = "merge";
        semanticIntent = "merge";
      } else if (saysAccept) {
        action = decision?.action || "keep";
        semanticIntent = "accept-current";
      } else {
        action = decision?.action || "keep";
      }
    } else if (saysSplit && requestedAction === "merge") {
      action = "keep";
      semanticIntent = "note-overrode-merge";
    } else if (saysKeep && requestedAction === "remove") {
      action = "keep";
      semanticIntent = "note-overrode-remove";
    }
    return {
      action: normalizeFeedbackAction(action),
      note,
      semanticIntent,
      semanticStatus: `语义:${semanticIntent}`
    };
  }

  function normalizeFeedbackAction(action) {
    const value = String(action || "").toLowerCase();
    return ["merge", "keep", "remove"].includes(value) ? value : "keep";
  }

  function normalizeFeedbackText(note) {
    return String(note || "").toLowerCase().replace(/\s+/g, "");
  }

  function updateDecisionFeedback(decisionId, patch) {
    let updatedDecision = null;
    state.decisions = state.decisions.map((decision) => {
      if (decision.id !== decisionId) return decision;
      updatedDecision = {
        ...decision,
        action: patch.action || decision.action,
        teacherStatus: patch.teacherStatus || decision.teacherStatus,
        semanticStatus: patch.semanticStatus || decision.semanticStatus,
        feedbackHistory: [
          ...decision.feedbackHistory,
          {
            by: patch.by,
            at: patch.at,
            note: patch.note,
            status: patch.teacherStatus,
            semanticIntent: patch.semanticIntent || ""
          }
        ]
      };
      return updatedDecision;
    });
    if (updatedDecision) applyFeedbackToGraph(updatedDecision, patch);
    refreshSearchMatches();
    renderKnowledgeDirectory();
    if (state.graphVisible) revealGraph();
    if (state.rightMode === "report") renderReportPane();
  }

  function applyFeedbackToGraph(decision, patch) {
    const relatedIds = new Set([decision.resultNodeId, ...normalizeArray(decision.affectedNodeIds)].filter(Boolean).map(String));
    if (!relatedIds.size) return;
    if (patch.action === "remove") {
      state.nodes = state.nodes.map((node) => relatedIds.has(node.id)
        ? { ...node, status: "removed", raw: { ...node.raw, status: "removed", teacher_hidden: true } }
        : node);
      return;
    }
    state.nodes = state.nodes.map((node) => relatedIds.has(node.id)
      ? { ...node, status: node.status === "removed" ? "active" : node.status, raw: { ...node.raw, status: node.status === "removed" ? "active" : node.raw?.status } }
      : node);
    if (patch.action === "merge" && decision.affectedNodeIds.length >= 2) {
      ensureFeedbackEdge(decision);
    }
  }

  function ensureFeedbackEdge(decision) {
    const source = decision.affectedNodeIds[0];
    const target = decision.resultNodeId || decision.affectedNodeIds[1];
    if (!source || !target || source === target) return;
    const id = `feedback-edge-${decision.id}`;
    if (state.edges.some((edge) => edge.id === id)) return;
    state.edges = [{ id, source, target, label: "teacher-feedback" }, ...state.edges];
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
    if (els.charCount) els.charCount.textContent = `${length.toLocaleString("en-US")} / 100,000 chars`;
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
    renderQuickMessages();
    if (!state.quickExpanded) state.quickEntryKind = "";
    setRightToolState();
    scheduleQuickPositionClamp();
  }

  function renderQuickMessages() {
    if (!els.quickMessages) return;
    const loading = state.ragLoading ? `
      <article class="quick-message assistant is-loading">
        <div class="quick-message-bubble">GPT-5.5 high 正在读取知识库并调度图谱节点...</div>
      </article>
    ` : "";
    els.quickMessages.innerHTML = `
      ${state.quickMessages.map((message) => renderQuickMessage(message)).join("")}
      ${loading}
    `;
    installIcons(els.quickMessages);
    els.quickMessages.querySelectorAll("[data-quick-node]").forEach((button) => {
      button.addEventListener("click", () => {
        const nodeId = button.dataset.quickNode;
        if (!nodeId) return;
        selectGraphNode(nodeId, { focus: true, openInspector: true });
      });
    });
    els.quickMessages.scrollTop = els.quickMessages.scrollHeight;
  }

  function renderQuickMessage(message) {
    const isUser = message.role === "user";
    const actions = normalizeLuiActions(message.actions || []);
    const citations = Array.isArray(message.citations) ? message.citations.slice(0, 3) : [];
    const status = message.lui?.status
      ? `<span class="quick-status">${escapeHtml(message.lui.model || "gpt-5.5")} · ${escapeHtml(message.lui.reasoning_effort || "high")} · ${escapeHtml(message.lui.status)}</span>`
      : "";
    return `
      <article class="quick-message ${isUser ? "user" : "assistant"}">
        <div class="quick-message-bubble">
          <p>${escapeHtml(message.text || "")}</p>
          ${!isUser && actions.length ? `
            <div class="quick-node-actions" aria-label="自动调度图谱节点">
              ${actions.map((action) => `
                <button type="button" data-quick-node="${escapeHtml(action.nodeId)}" title="${escapeHtml(action.reason || "打开图谱节点")}">
                  <span data-icon="atom"></span>
                  ${escapeHtml(action.label || action.nodeId)}
                </button>
              `).join("")}
            </div>
          ` : ""}
          ${!isUser && citations.length ? `
            <div class="quick-citations">
              ${citations.map((citation) => `<span>${escapeHtml(formatCitation(citation))}</span>`).join("")}
            </div>
          ` : ""}
          ${!isUser ? status : ""}
        </div>
      </article>
    `;
  }

  function showGraphPlaceholder() {
    state.graphVisible = false;
    resetGraphInstance();
    els.emptyGraph.classList.remove("hidden");
    els.graphStage.classList.remove("visible");
    renderGraphLegend();
    if (state.nodes.length && graphScopeNodes().length && !visibleNodes().length) {
      els.emptyGraphHint.textContent = "当前层级没有可显示节点，切换顶部层级即可查看更细知识点。";
    } else if (state.nodes.length && !visibleNodes().length) {
      els.emptyGraphHint.textContent = "当前教材已隐藏或删除，重新显示教材即可恢复图谱内容。";
    } else {
      els.emptyGraphHint.textContent = "当前项目还没有教材。上传教材后生成图谱，或直接提问查看可用证据。";
    }
  }

  function resetGraphInstance() {
    if (state.graph) {
      try {
        state.graph.destroy();
      } catch (_) {
        // Ignore minor G6 teardown API drift.
      }
    }
    state.graph = null;
    state.graphEventsBound = false;
    els.graphStage.innerHTML = "";
  }

  function buildGraphData() {
    const searchActive = Boolean(state.searchQuery);
    const matchIds = state.searchMatchIds || new Set();
    const nodes = visibleNodes();
    const edges = visibleEdges();
    const scopeDegreeMap = buildDegreeMap(graphScopeNodes(), state.edges);
    const maxDegree = Math.max(1, ...Array.from(scopeDegreeMap.values()));
    return {
      nodes: nodes.map((node, index) => {
        const searchMatch = searchActive && matchIds.has(node.id);
        const searchLead = state.searchLeadNodeId === node.id;
        const selected = state.selectedNodeId === node.id;
        const visual = graphNodeVisual(node, index, scopeDegreeMap, maxDegree);
        return {
          id: node.id,
          data: {
            label: node.label,
            color: visual.fill,
            fill: visual.fill,
            stroke: visual.stroke,
            size: visual.size,
            degree: visual.degree,
            degreeRatio: visual.degreeRatio,
            hierarchyLevel: visual.hierarchyLevel,
            hierarchyLabel: visual.hierarchyLabel,
            bookColor: visual.bookColor,
            bookTitles: node.bookTitles,
            searchActive,
            searchMatch,
            searchDim: searchActive && !searchMatch,
            searchLead,
            selected
          }
        };
      }),
      edges: edges.map((edge) => {
        const searchRelated = searchActive && (matchIds.has(edge.source) || matchIds.has(edge.target));
        return {
          id: edge.id,
          source: edge.source,
          target: edge.target,
          data: {
            label: edge.label,
            searchActive,
            searchRelated,
            searchDim: searchActive && !searchRelated
          }
        };
      })
    };
  }

  function graphNodeVisual(node, index, degreeMap, maxDegree) {
    const hierarchyLevel = nodeHierarchyLevel(node, degreeMap);
    const degree = Number(degreeMap?.get(node.id)) || 0;
    const degreeRatio = maxDegree ? clamp(degree / maxDegree, 0, 1) : 0;
    const importance = clamp(Number(node.importance) || 0, 0, 1);
    const frequency = Math.max(1, Number(node.frequency) || 1);
    const baseColor = nodeBaseColor(node, index);
    const sizeBase = hierarchyLevel === 1 ? 60 : hierarchyLevel === 2 ? 48 : 37;
    const size = clamp(sizeBase + importance * 11 + degreeRatio * 9 + Math.log10(frequency) * 4, 36, 82);
    return {
      fill: nodeFillColor(baseColor, degreeRatio, hierarchyLevel),
      stroke: nodeStrokeColor(baseColor, degreeRatio),
      size,
      degree,
      degreeRatio,
      hierarchyLevel,
      hierarchyLabel: hierarchyLabelForLevel(hierarchyLevel),
      bookColor: baseColor
    };
  }

  function nodeBaseColor(node, index) {
    const ids = nodeBookIds(node);
    const colors = ids
      .map((id) => state.books.find((book) => book.id === id))
      .filter(Boolean)
      .map((book) => safeColor(book.color, ""))
      .filter(Boolean);
    if (colors.length >= 2) return mixColors(colors[0], colors[1], 0.44);
    if (colors.length === 1) return colors[0];
    const book = state.books.find((item) => normalizeArray(node.bookTitles).includes(item.title) || normalizeArray(node.bookTitles).includes(item.rawTitle));
    return safeColor(book?.color, PALETTE[index % PALETTE.length]);
  }

  function nodeFillColor(baseColor, degreeRatio, hierarchyLevel) {
    const lightAmount = hierarchyLevel === 1 ? 0.08 : hierarchyLevel === 2 ? 0.18 : 0.32;
    const lightened = mixColors(baseColor, "#ffffff", lightAmount);
    return mixColors(lightened, "#111827", clamp(degreeRatio * 0.32, 0.04, 0.32));
  }

  function nodeStrokeColor(baseColor, degreeRatio) {
    return mixColors(baseColor, "#0f172a", clamp(0.22 + degreeRatio * 0.24, 0.22, 0.46));
  }

  function mixColors(colorA, colorB, amount = 0.5) {
    const a = hexToRgb(colorA) || hexToRgb(PALETTE[0]);
    const b = hexToRgb(colorB) || hexToRgb("#000000");
    const ratio = clamp(Number(amount) || 0, 0, 1);
    return rgbToHex({
      r: Math.round(a.r + (b.r - a.r) * ratio),
      g: Math.round(a.g + (b.g - a.g) * ratio),
      b: Math.round(a.b + (b.b - a.b) * ratio)
    });
  }

  function hexToRgb(color) {
    const hex = normalizeHexColor(color);
    if (!hex) return null;
    return {
      r: parseInt(hex.slice(0, 2), 16),
      g: parseInt(hex.slice(2, 4), 16),
      b: parseInt(hex.slice(4, 6), 16)
    };
  }

  function normalizeHexColor(color) {
    const value = String(color || "").trim().replace(/^#/, "");
    if (/^[0-9a-f]{3}$/i.test(value)) {
      return value.split("").map((char) => `${char}${char}`).join("").toLowerCase();
    }
    if (/^[0-9a-f]{6,8}$/i.test(value)) {
      return value.slice(0, 6).toLowerCase();
    }
    return "";
  }

  function rgbToHex(rgb) {
    return `#${[rgb.r, rgb.g, rgb.b].map((value) => clamp(Math.round(value), 0, 255).toString(16).padStart(2, "0")).join("")}`;
  }

  function getGraphDebug() {
    const scopeNodes = graphScopeNodes();
    const degreeMap = buildDegreeMap(scopeNodes, state.edges);
    return {
      hierarchyLevel: state.graphHierarchyLevel,
      hierarchy: activeHierarchy(),
      scopeNodeCount: scopeNodes.length,
      visibleNodeCount: visibleNodes().length,
      nodes: buildGraphData().nodes.map((node) => ({
        id: node.id,
        label: node.data.label,
        size: node.data.size,
        fill: node.data.fill,
        stroke: node.data.stroke,
        degree: node.data.degree,
        degreeRatio: node.data.degreeRatio,
        hierarchyLevel: node.data.hierarchyLevel,
        hierarchyLabel: node.data.hierarchyLabel,
        bookColor: node.data.bookColor,
        bookTitles: node.data.bookTitles
      })),
      scopedNodes: scopeNodes.map((node) => ({
        id: node.id,
        label: node.label,
        degree: degreeMap.get(node.id) || 0,
        hierarchyLevel: nodeHierarchyLevel(node, degreeMap),
        bookIds: nodeBookIds(node),
        importance: node.importance
      }))
    };
  }

  function revealGraph() {
    if (!visibleNodes().length) {
      showGraphPlaceholder();
      renderWorkspaceMeta();
      return;
    }
    state.graphVisible = true;
    els.emptyGraph.classList.add("hidden");
    els.graphStage.classList.add("visible");
    renderWorkspaceMeta();
    syncHierarchyControls();
    const data = buildGraphData();
    resetGraphInstance();
    if (state.graphViewMode !== "force" || !window.G6?.Graph) {
      renderStaticGraphView(data);
      return;
    }
    const { Graph } = window.G6;
    state.graph = new Graph({
      container: els.graphStage,
      data,
      autoFit: "view",
      layout: { type: "force", preventOverlap: true, nodeSize: 70, linkDistance: 122 },
      node: {
        type: "circle",
        style: {
          size: (datum) => datum.data?.size || 42,
          fill: (datum) => datum.data?.fill || datum.data?.color || "#6f7fe7",
          fillOpacity: (datum) => datum.data?.searchDim ? 0.16 : 0.88,
          stroke: (datum) => {
            if (datum.data?.selected) return "#0e1930";
            if (datum.data?.searchLead) return ORANGE;
            if (datum.data?.searchMatch) return "#ff8a4c";
            return datum.data?.stroke || "#5966cc";
          },
          strokeOpacity: (datum) => datum.data?.searchDim ? 0.22 : 0.95,
          lineWidth: (datum) => {
            if (datum.data?.selected || datum.data?.searchLead) return 5;
            if (datum.data?.searchMatch) return 4;
            return datum.data?.hierarchyLevel === 1 ? 3 : 2;
          },
          shadowColor: (datum) => datum.data?.searchMatch ? "rgba(244, 91, 42, 0.48)" : "transparent",
          shadowBlur: (datum) => datum.data?.searchMatch ? 18 : 0,
          labelText: (datum) => trim(datum.data?.label || datum.id, 14),
          labelPlacement: "bottom",
          labelFontSize: (datum) => {
            if (datum.data?.searchMatch) return 12;
            return datum.data?.hierarchyLevel === 1 ? 12 : 11;
          },
          labelFontWeight: (datum) => {
            if (datum.data?.searchMatch || datum.data?.hierarchyLevel === 1) return 850;
            return 700;
          },
          labelFill: (datum) => datum.data?.searchDim ? "#a59c90" : "#2b2b2b"
        }
      },
      edge: {
        type: "line",
        style: {
          stroke: (datum) => datum.data?.searchRelated ? ORANGE : "#858585",
          strokeOpacity: (datum) => {
            if (!datum.data?.searchActive) return 0.54;
            return datum.data?.searchRelated ? 0.88 : 0.12;
          },
          lineWidth: (datum) => datum.data?.searchRelated ? 2.4 : 1.3,
          endArrow: true,
          labelText: (datum) => trim(datum.data?.label || "", 14),
          labelFontSize: 9,
          labelFill: (datum) => datum.data?.searchDim ? "#b2aaa0" : "#777"
        }
      },
      behaviors: ["drag-canvas", "zoom-canvas", "drag-element", "click-select"],
      plugins: ["grid-line"]
    });
    bindGraphEvents();
    Promise.resolve(state.graph.render()).then(fitGraph).catch(console.warn);
  }

  function renderStaticGraphView(data = buildGraphData()) {
    const mode = activeGraphView().id;
    els.graphStage.className = `graph-stage visible static-graph-view ${mode}-view`;
    if (mode === "matrix") {
      els.graphStage.innerHTML = renderMatrixView(data);
    } else if (mode === "sankey") {
      els.graphStage.innerHTML = renderSankeyView(data);
    } else {
      els.graphStage.innerHTML = renderTreeView(data);
    }
    bindStaticGraphViewEvents();
  }

  function renderTreeView(data) {
    const nodes = data.nodes;
    const edges = data.edges;
    const width = 1200;
    const height = Math.max(640, 160 + Math.ceil(nodes.length / 3) * 86);
    const columns = [
      { level: 1, x: 220, label: "主干" },
      { level: 2, x: 600, label: "主题" },
      { level: 3, x: 980, label: "证据" }
    ];
    const byLevel = new Map(columns.map((column) => [column.level, []]));
    nodes.forEach((node) => {
      const level = clamp(Number(node.data?.hierarchyLevel) || 3, 1, 3);
      byLevel.get(level).push(node);
    });
    const positions = new Map();
    columns.forEach((column) => {
      const group = byLevel.get(column.level);
      const gap = Math.min(92, Math.max(58, (height - 190) / Math.max(group.length, 1)));
      const start = Math.max(100, (height - gap * (group.length - 1)) / 2);
      group.forEach((node, index) => {
        positions.set(node.id, { x: column.x, y: start + index * gap });
      });
    });
    const edgeMarkup = edges.map((edge) => {
      const source = positions.get(edge.source);
      const target = positions.get(edge.target);
      if (!source || !target) return "";
      const mid = (source.x + target.x) / 2;
      return `<path class="static-edge ${edge.data?.searchRelated ? "is-related" : ""}" d="M${source.x} ${source.y} C${mid} ${source.y}, ${mid} ${target.y}, ${target.x} ${target.y}" />`;
    }).join("");
    const nodeMarkup = nodes.map((node) => {
      const point = positions.get(node.id);
      if (!point) return "";
      const radius = Math.max(18, Math.min(34, Number(node.data?.size || 42) / 2.4));
      return `
        <g class="static-node ${node.data?.selected ? "is-selected" : ""} ${node.data?.searchMatch ? "is-search-match" : ""}" data-static-node="${escapeHtml(node.id)}" tabindex="0" transform="translate(${point.x} ${point.y})">
          <circle r="${radius.toFixed(1)}" fill="${escapeHtml(node.data?.fill || "#6f7fe7")}" stroke="${escapeHtml(node.data?.stroke || "#4d6ef3")}"></circle>
          <text y="${(radius + 18).toFixed(1)}">${escapeHtml(trim(node.data?.label || node.id, 12))}</text>
        </g>
      `;
    }).join("");
    return `
      <svg class="static-graph-svg tree-svg" viewBox="0 0 ${width} ${height}" role="img" aria-label="树状知识图谱">
        <rect class="static-bg" width="${width}" height="${height}"></rect>
        ${columns.map((column) => `<g class="hierarchy-column"><line x1="${column.x}" y1="76" x2="${column.x}" y2="${height - 56}"></line><text x="${column.x}" y="48">${column.label}</text></g>`).join("")}
        <g>${edgeMarkup}</g>
        <g>${nodeMarkup}</g>
      </svg>
    `;
  }

  function renderMatrixView(data) {
    const nodes = data.nodes.slice(0, 14);
    const ids = new Set(nodes.map((node) => node.id));
    const edgeSet = new Set(data.edges.filter((edge) => ids.has(edge.source) && ids.has(edge.target)).flatMap((edge) => [`${edge.source}|${edge.target}`, `${edge.target}|${edge.source}`]));
    const cell = nodes.length > 10 ? 44 : 54;
    const left = 230;
    const top = 118;
    const width = left + cell * nodes.length + 110;
    const height = top + cell * nodes.length + 92;
    const cells = [];
    nodes.forEach((row, rowIndex) => {
      nodes.forEach((col, colIndex) => {
        const hit = row.id === col.id || edgeSet.has(`${row.id}|${col.id}`);
        const opacity = row.id === col.id ? 0.92 : hit ? 0.68 : 0.12;
        cells.push(`<rect class="matrix-cell ${hit ? "has-edge" : ""}" x="${left + colIndex * cell}" y="${top + rowIndex * cell}" width="${cell - 3}" height="${cell - 3}" opacity="${opacity.toFixed(2)}"></rect>`);
      });
    });
    return `
      <svg class="static-graph-svg matrix-svg" viewBox="0 0 ${width} ${height}" role="img" aria-label="节点关系矩阵热力图">
        <rect class="static-bg" width="${width}" height="${height}"></rect>
        <text class="static-title" x="36" y="48">矩阵热力图</text>
        <text class="static-subtitle" x="36" y="74">橙色深度代表节点之间存在关系；最多显示当前层级前 14 个节点。</text>
        ${nodes.map((node, index) => `<text class="matrix-row-label" data-static-node="${escapeHtml(node.id)}" x="${left - 18}" y="${top + index * cell + cell * 0.62}">${escapeHtml(trim(node.data?.label || node.id, 15))}</text>`).join("")}
        ${nodes.map((node, index) => `<text class="matrix-col-label" data-static-node="${escapeHtml(node.id)}" x="${left + index * cell + cell * 0.44}" y="${top - 16}" transform="rotate(-40 ${left + index * cell + cell * 0.44} ${top - 16})">${escapeHtml(trim(node.data?.label || node.id, 10))}</text>`).join("")}
        <g>${cells.join("")}</g>
      </svg>
    `;
  }

  function renderSankeyView() {
    const decisions = visibleDecisions().slice(0, 10);
    const width = 1200;
    const row = 68;
    const height = Math.max(580, 150 + decisions.length * row);
    const actionColor = { merge: "#4d6ef3", keep: "#099268", remove: "#f45b2a" };
    const rows = decisions.map((decision, index) => {
      const y = 118 + index * row;
      const action = decision.action || "keep";
      const color = actionColor[action] || "#8f8578";
      const sourceLabel = decision.affectedNodeIds.map((id) => resolveNode(id)?.label).filter(Boolean).slice(0, 2).join(" / ") || "候选节点";
      const resultLabel = resolveNode(decision.resultNodeId)?.label || decision.title;
      return `
        <g class="decision-flow-row" data-static-decision="${escapeHtml(decision.id)}">
          <path class="decision-flow-link" d="M255 ${y} C410 ${y}, 430 ${y}, 528 ${y}" stroke="${color}"></path>
          <path class="decision-flow-link" d="M672 ${y} C810 ${y}, 830 ${y}, 965 ${y}" stroke="${color}"></path>
          <rect class="decision-flow-source" x="72" y="${y - 22}" width="190" height="44" rx="8"></rect>
          <text class="decision-flow-label" x="92" y="${y + 5}">${escapeHtml(trim(sourceLabel, 14))}</text>
          <rect class="decision-flow-action ${escapeHtml(action)}" x="520" y="${y - 24}" width="160" height="48" rx="8" fill="${color}"></rect>
          <text class="decision-flow-action-text" x="600" y="${y + 5}">${escapeHtml(action)}</text>
          <rect class="decision-flow-result" x="955" y="${y - 22}" width="190" height="44" rx="8"></rect>
          <text class="decision-flow-label" x="975" y="${y + 5}">${escapeHtml(trim(resultLabel, 14))}</text>
        </g>
      `;
    }).join("");
    return `
      <svg class="static-graph-svg sankey-svg" viewBox="0 0 ${width} ${height}" role="img" aria-label="整合决策桑基图">
        <rect class="static-bg" width="${width}" height="${height}"></rect>
        <text class="static-title" x="48" y="52">整合桑基图</text>
        <text class="static-subtitle" x="48" y="78">点击任意决策进入右侧审核；拖动主图谱节点会新增一条待复核决策。</text>
        <text class="decision-flow-head" x="118" y="106">候选节点</text>
        <text class="decision-flow-head" x="555" y="106">动作</text>
        <text class="decision-flow-head" x="1010" y="106">结果节点</text>
        ${rows || `<text class="static-subtitle" x="48" y="144">当前层级没有可见整合决策。</text>`}
      </svg>
    `;
  }

  function bindStaticGraphViewEvents() {
    els.graphStage.querySelectorAll("[data-static-node]").forEach((target) => {
      target.addEventListener("click", () => selectGraphNode(target.dataset.staticNode, { focus: false, openInspector: true }));
      target.addEventListener("keydown", (event) => {
        if (event.key !== "Enter" && event.key !== " ") return;
        event.preventDefault();
        selectGraphNode(target.dataset.staticNode, { focus: false, openInspector: true });
      });
    });
    els.graphStage.querySelectorAll("[data-static-decision]").forEach((target) => {
      target.addEventListener("click", () => openDecisionFromStaticView(target.dataset.staticDecision));
    });
  }

  function openDecisionFromStaticView(decisionId) {
    if (!decisionId) return;
    openReview();
    const row = [...els.rightPane.querySelectorAll("[data-decision-id]")]
      .find((item) => item.dataset.decisionId === decisionId);
    row?.scrollIntoView({ block: "nearest" });
    row?.classList.add("is-targeted");
    window.setTimeout(() => row?.classList.remove("is-targeted"), 1400);
  }

  function handleGraphNodeDragEnd(event) {
    const sourceId = getGraphEventNodeId(event);
    const source = resolveNode(sourceId);
    if (!source) return;
    const target = visibleNodes().find((node) => node.id !== source.id);
    if (!target) return;
    const decision = createDragDecision(source, target);
    state.decisions = [decision, ...state.decisions];
    if (state.rightMode === "review") renderReviewPane();
    renderWorkspaceMeta();
    renderKnowledgeDirectory();
    showDemoDecisionToast(source, target);
  }

  function createDragDecision(source, target) {
    state.dragDecisionCount += 1;
    const now = new Date().toISOString();
    return {
      id: `demo-drag-decision-${Date.now()}-${state.dragDecisionCount}`,
      title: `拖拽整合：${source.label} -> ${target.label}`,
      action: "merge",
      reason: "Demo：教师在图谱上拖动节点后，系统生成一条待复核整合决策草案。",
      confidence: 0.72,
      teacherStatus: "needs_review",
      resultNodeId: target.id,
      affectedNodeIds: [source.id, target.id],
      sourceSupport: { books: nodeBookIds(source).concat(nodeBookIds(target)).map((id) => ({ id, title: findBookTitle(id) })) },
      feedbackHistory: [{ by: "teacher", at: now, note: "由图谱拖拽操作自动生成，等待教师确认。", status: "demo-draft" }],
      raw: { demo: true, created_at: now }
    };
  }

  function showDemoDecisionToast(source, target) {
    els.connectToast.textContent = `已生成待复核整合决策：${source.label} -> ${target.label}`;
    showConnectToast();
    window.setTimeout(() => {
      els.connectToast.textContent = `单击目标节点即可从${state.workspaceTitleOverride || "病理学"}连接`;
    }, 4400);
  }

  function refreshGraphStyles() {
    if (!state.graphVisible) return;
    if (!visibleNodes().length) {
      showGraphPlaceholder();
      return;
    }
    syncHierarchyControls();
    if (state.graphViewMode !== "force") {
      revealGraph();
      return;
    }
    if (!state.graph) return;
    state.graph.setData(buildGraphData());
    Promise.resolve(state.graph.render()).catch(console.warn);
  }

  function bindGraphEvents() {
    if (!state.graph || state.graphEventsBound || typeof state.graph.on !== "function") return;
    const openFromEvent = (event) => {
      const nodeId = getGraphEventNodeId(event);
      if (!nodeId || !resolveNode(nodeId)) return;
      selectGraphNode(nodeId, { focus: false, openInspector: true });
    };
    ["node:click", "element:click"].forEach((eventName) => {
      try {
        state.graph.on(eventName, openFromEvent);
      } catch (_) {
        // Ignore minor G6 event API drift.
      }
    });
    ["node:dragend", "element:dragend"].forEach((eventName) => {
      try {
        state.graph.on(eventName, handleGraphNodeDragEnd);
      } catch (_) {
        // Ignore minor G6 event API drift.
      }
    });
    state.graphEventsBound = true;
  }

  function getGraphEventNodeId(event) {
    const target = event?.target || event?.item || event?.element || event?.detail?.target;
    const candidates = [
      event?.id,
      event?.data?.id,
      event?.datum?.id,
      event?.itemId,
      event?.target?.id,
      event?.target?.config?.id,
      event?.target?.attributes?.id,
      event?.detail?.id,
      target?.id
    ];
    if (typeof target?.getID === "function") candidates.push(target.getID());
    if (typeof target?.get === "function") {
      try {
        candidates.push(target.get("id"));
      } catch (_) {
        // Ignore minor G6 event API drift.
      }
    }
    return candidates.map((value) => String(value || "")).find((id) => Boolean(resolveNode(id))) || "";
  }

  function fitGraph() {
    if (!state.graph) return;
    const maxZoom = graphMaxZoom();
    try {
      if (typeof state.graph.setZoomRange === "function") {
        state.graph.setZoomRange([0.12, maxZoom]);
      }
      state.graph.fitView({ when: "always", direction: "both" }, { duration: 320 });
      window.setTimeout(() => clampGraphZoom(maxZoom), 360);
    } catch (_) {
      try {
        state.graph.fitCenter({ duration: 320 });
      } catch (_) {
        // Ignore minor G6 viewport API drift.
      }
    }
  }

  function graphMaxZoom() {
    const count = visibleNodes().length;
    if (count <= 3) return window.innerWidth <= 820 ? 0.9 : 1.15;
    if (count <= 8) return window.innerWidth <= 820 ? 0.72 : 0.9;
    return 1;
  }

  function clampGraphZoom(maxZoom) {
    if (!state.graph || typeof state.graph.getZoom !== "function") return;
    try {
      const currentZoom = Number(state.graph.getZoom());
      if (!Number.isFinite(currentZoom) || currentZoom <= maxZoom) return;
      try {
        state.graph.zoomTo(maxZoom, { duration: 180 });
      } catch (_) {
        state.graph.zoomTo(maxZoom);
      }
      if (typeof state.graph.fitCenter === "function") {
        window.setTimeout(() => {
          try {
            state.graph.fitCenter({ duration: 160 });
          } catch (_) {
            // Ignore minor G6 viewport API drift.
          }
        }, 190);
      }
    } catch (_) {
      // Ignore minor G6 viewport API drift.
    }
  }

  function handleSearch() {
    applyNodeSearch(els.nodeSearch.value, { focusLead: true });
  }

  function handleSearchKeydown(event) {
    if (!state.searchMatches.length) return;
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      cycleSearchLead(event.key === "ArrowDown" ? 1 : -1);
      return;
    }
    if (event.key === "Enter") {
      event.preventDefault();
      const nodeId = state.searchLeadNodeId || state.searchMatches[0]?.node.id;
      if (nodeId) selectGraphNode(nodeId, { focus: true, openInspector: true });
    }
  }

  function applyNodeSearch(value, options = {}) {
    const query = String(value || "").trim();
    state.searchQuery = query;
    refreshSearchMatches();
    const preferredLead = options.leadNodeId && state.searchMatchIds.has(options.leadNodeId)
      ? options.leadNodeId
      : "";
    state.searchLeadNodeId = query ? (preferredLead || state.searchMatches[0]?.node.id || null) : null;
    renderSearchMeta();
    renderKnowledgeDirectory();

    if (query && state.searchMatches.length && !state.graphVisible) {
      revealGraph();
    } else {
      refreshGraphStyles();
    }

    if (query && state.searchLeadNodeId && options.focusLead) {
      scheduleFocusGraphNode(state.searchLeadNodeId);
    }
  }

  function refreshSearchMatches() {
    state.searchMatches = getSearchMatches(state.searchQuery);
    state.searchMatchIds = new Set(state.searchMatches.map((match) => match.node.id));
    if (state.searchLeadNodeId && !state.searchMatchIds.has(state.searchLeadNodeId)) {
      state.searchLeadNodeId = state.searchMatches[0]?.node.id || null;
    }
  }

  function getSearchMatches(query) {
    const terms = searchTerms(query);
    if (!terms.length) return [];
    return visibleNodes()
      .map((node) => ({ node, score: scoreNodeSearch(node, terms) }))
      .filter((match) => match.score > 0)
      .sort((a, b) => b.score - a.score || b.node.importance - a.node.importance || a.node.label.localeCompare(b.node.label, "zh-Hans-CN"));
  }

  function searchTerms(query) {
    const raw = String(query || "").toLowerCase().trim();
    if (!raw) return [];
    const loose = raw.split(/[\s,，、;；/]+/).map((item) => item.trim()).filter(Boolean);
    const collapsed = normalize(raw);
    return Array.from(new Set([...loose, collapsed].filter(Boolean)));
  }

  function scoreNodeSearch(node, terms) {
    const evidence = buildNodeEvidence(node);
    const decisions = findNodeDecisions(node);
    const labelText = normalize(node.label);
    const strongText = normalize([
      node.label,
      node.conceptType,
      node.type,
      node.status,
      ...node.bookTitles
    ].join(" "));
    const bodyText = normalize([
      node.definition,
      node.excerpt,
      ...node.pages.map((page) => `${page.bookTitle || ""} ${page.page || ""}`),
      ...evidence.flatMap((item) => [item.bookTitle, item.chapter, item.excerpt, item.page]),
      ...decisions.flatMap((decision) => [decision.title, decision.reason, decision.action])
    ].join(" "));

    return terms.reduce((score, term) => {
      const value = normalize(term);
      if (!value) return score;
      if (labelText === value) return score + 40;
      if (labelText.includes(value)) score += 24;
      if (strongText.includes(value)) score += 12;
      if (bodyText.includes(value)) score += 6;
      return score;
    }, 0);
  }

  function renderSearchMeta() {
    if (!els.nodeSearchMeta) return;
    const box = els.nodeSearch.closest(".search-box");
    const query = state.searchQuery.trim();
    const count = state.searchMatches.length;
    const activeIndex = state.searchLeadNodeId
      ? state.searchMatches.findIndex((match) => match.node.id === state.searchLeadNodeId)
      : -1;
    if (!query) {
      els.nodeSearchMeta.hidden = true;
      els.nodeSearchMeta.textContent = "";
    } else {
      els.nodeSearchMeta.hidden = false;
      els.nodeSearchMeta.textContent = count
        ? `${activeIndex >= 0 ? activeIndex + 1 : 1}/${count}`
        : "无匹配";
    }
    box?.classList.toggle("search-active", Boolean(query));
    box?.classList.toggle("has-matches", Boolean(query && count));
    box?.classList.toggle("no-matches", Boolean(query && !count));
  }

  function cycleSearchLead(delta) {
    if (!state.searchMatches.length) return;
    const currentIndex = Math.max(0, state.searchMatches.findIndex((match) => match.node.id === state.searchLeadNodeId));
    const nextIndex = (currentIndex + delta + state.searchMatches.length) % state.searchMatches.length;
    state.searchLeadNodeId = state.searchMatches[nextIndex].node.id;
    renderSearchMeta();
    renderKnowledgeDirectory();
    refreshGraphStyles();
    scheduleFocusGraphNode(state.searchLeadNodeId);
  }

  function selectGraphNode(nodeId, options = {}) {
    const node = resolveNode(nodeId);
    if (!node) return;
    state.selectedNodeId = node.id;
    if (state.searchMatchIds?.has(node.id)) state.searchLeadNodeId = node.id;
    if (!state.graphVisible) revealGraph();
    else refreshGraphStyles();
    if (options.focus !== false) scheduleFocusGraphNode(node.id);
    if (options.openInspector !== false) openNodeInspector(node.id);
    renderKnowledgeDirectory();
  }

  function scheduleFocusGraphNode(nodeId) {
    window.clearTimeout(scheduleFocusGraphNode.timer);
    scheduleFocusGraphNode.timer = window.setTimeout(() => focusGraphNode(nodeId), 120);
  }

  function focusGraphNode(nodeId) {
    if (!state.graph || !nodeId || !resolveNode(nodeId) || typeof state.graph.focusElement !== "function") return;
    try {
      state.graph.focusElement(nodeId, { duration: 260 });
    } catch (_) {
      try {
        state.graph.focusElement(nodeId);
      } catch (_) {
        // Ignore minor G6 viewport API drift.
      }
    }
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

  function renderProjectGraphPreviews() {
    const previews = document.querySelectorAll("[data-graph-preview]");
    if (!previews.length) return;
    previews.forEach((preview) => {
      const graph = buildProjectGraphPreview(preview.dataset.previewBook || "*");
      preview.classList.remove("is-loading");
      preview.classList.toggle("is-empty", !graph.nodes.length);
      preview.innerHTML = graph.nodes.length
        ? buildGraphOverviewSvg(graph)
        : `<span class="graph-preview-empty">暂无图谱数据</span>`;
    });
  }

  function buildProjectGraphPreview(scope) {
    const sourceNodes = graphPreviewScopeNodes(scope);
    const sourceIds = new Set(sourceNodes.map((node) => node.id));
    const sourceEdges = state.edges.filter((edge) => sourceIds.has(edge.source) && sourceIds.has(edge.target));
    const rankedNodes = rankGraphPreviewNodes(sourceNodes, sourceEdges);
    const maxNodes = 32;
    const nodes = rankedNodes.slice(0, maxNodes);
    const ids = new Set(nodes.map((node) => node.id));
    const edges = sourceEdges.filter((edge) => ids.has(edge.source) && ids.has(edge.target));
    return {
      nodes,
      edges,
      totalNodes: sourceNodes.length,
      totalEdges: sourceEdges.length
    };
  }

  function graphPreviewScopeNodes(scope) {
    const value = String(scope || "*").trim();
    const activeNodes = state.nodes.filter((node) => !nodeBookIds(node).some((id) => state.deletedBookIds.has(id)));
    if (!activeNodes.length || value === "*" || normalize(value) === "all") return activeNodes;
    const scoped = activeNodes.filter((node) => nodeMatchesPreviewBook(node, value));
    return scoped.length >= 2 ? scoped : activeNodes;
  }

  function nodeMatchesPreviewBook(node, scope) {
    const wanted = normalize(scope);
    if (!wanted) return true;
    const matchingBookIds = new Set(activeBooks()
      .filter((book) => [book.id, book.title, book.rawTitle].some((label) => {
        const normalized = normalize(label);
        return normalized && (normalized.includes(wanted) || wanted.includes(normalized));
      }))
      .map((book) => book.id));
    if (nodeBookIds(node).some((id) => matchingBookIds.has(id) || normalize(id).includes(wanted))) return true;
    return normalizeArray(node.bookTitles).some((title) => {
      const normalized = normalize(title);
      return normalized && (normalized.includes(wanted) || wanted.includes(normalized));
    });
  }

  function rankGraphPreviewNodes(nodes, edges) {
    const degreeMap = buildDegreeMap(nodes, edges);
    return [...nodes].sort((a, b) => {
      const degreeDelta = (degreeMap.get(b.id) || 0) - (degreeMap.get(a.id) || 0);
      if (degreeDelta) return degreeDelta;
      const importanceDelta = (Number(b.importance) || 0) - (Number(a.importance) || 0);
      if (importanceDelta) return importanceDelta;
      const frequencyDelta = (Number(b.frequency) || 0) - (Number(a.frequency) || 0);
      if (frequencyDelta) return frequencyDelta;
      return a.label.localeCompare(b.label, "zh-Hans-CN");
    });
  }

  function buildGraphOverviewSvg(graph) {
    const layout = graphPreviewLayout(graph.nodes, graph.edges);
    const edgeLines = graph.edges.slice(0, 72).map((edge) => {
      const source = layout.get(edge.source);
      const target = layout.get(edge.target);
      if (!source || !target) return "";
      return `<line class="graph-preview-edge" x1="${source.x.toFixed(1)}" y1="${source.y.toFixed(1)}" x2="${target.x.toFixed(1)}" y2="${target.y.toFixed(1)}"></line>`;
    }).join("");
    const labelIds = new Set(graph.nodes.slice(0, 7).map((node) => node.id));
    const nodeMarkup = graph.nodes.map((node, index) => {
      const point = layout.get(node.id);
      if (!point) return "";
      const radius = graphPreviewNodeRadius(node, index);
      const fill = graphPreviewNodeColor(node, index);
      const stroke = nodeBookIds(node).length > 1 ? "#f45b2a" : "rgba(45, 48, 57, 0.58)";
      return `<g class="graph-preview-node-group" transform="translate(${point.x.toFixed(1)} ${point.y.toFixed(1)})">
        <circle class="graph-preview-node" r="${radius.toFixed(1)}" fill="${fill}" stroke="${stroke}"></circle>
        ${labelIds.has(node.id) ? `<text class="graph-preview-label" y="${(radius + 14).toFixed(1)}">${escapeHtml(trim(node.label, 8))}</text>` : ""}
      </g>`;
    }).join("");
    return `
      <svg class="graph-preview-svg" viewBox="0 0 640 300" role="img" aria-label="知识图谱总览，${graph.totalNodes} 个节点，${graph.totalEdges} 条关系">
        <rect class="graph-preview-bg" width="640" height="300" rx="0"></rect>
        <path class="graph-preview-grid" d="M92 56H548M92 150H548M92 244H548M160 34V266M320 34V266M480 34V266"></path>
        <g class="graph-preview-edges">${edgeLines}</g>
        <g class="graph-preview-nodes">${nodeMarkup}</g>
        <text class="graph-preview-count" x="32" y="268">${graph.totalNodes} 节点 / ${graph.totalEdges} 关系</text>
      </svg>
    `;
  }

  function graphPreviewLayout(nodes, edges) {
    const layout = new Map();
    if (!nodes.length) return layout;
    const centerX = 320;
    const centerY = 146;
    layout.set(nodes[0].id, { x: centerX, y: centerY });
    const rest = nodes.slice(1);
    const firstRingCount = Math.min(rest.length, 10);
    rest.forEach((node, index) => {
      const outer = index >= firstRingCount;
      const localIndex = outer ? index - firstRingCount : index;
      const localCount = outer ? rest.length - firstRingCount : firstRingCount;
      const angleOffset = outer ? Math.PI / Math.max(1, localCount) : 0;
      const angle = -Math.PI / 2 + angleOffset + (Math.PI * 2 * localIndex) / Math.max(1, localCount);
      const radiusX = outer ? 248 : 142;
      const radiusY = outer ? 102 : 66;
      const wobble = graphPreviewDegree(nodes, edges, node.id) % 3;
      layout.set(node.id, {
        x: centerX + Math.cos(angle) * (radiusX - wobble * 8),
        y: centerY + Math.sin(angle) * (radiusY - wobble * 5)
      });
    });
    return layout;
  }

  function graphPreviewDegree(nodes, edges, nodeId) {
    const ids = new Set(nodes.map((node) => node.id));
    return edges.reduce((count, edge) => {
      if (!ids.has(edge.source) || !ids.has(edge.target)) return count;
      return count + (edge.source === nodeId || edge.target === nodeId ? 1 : 0);
    }, 0);
  }

  function graphPreviewNodeRadius(node, index) {
    const importance = clamp(Number(node.importance) || 0.42, 0, 1);
    const frequency = Math.log10(Math.max(1, Number(node.frequency) || 1));
    const base = index === 0 ? 14 : 8.5;
    return clamp(base + importance * 6 + frequency * 1.7, 9, index === 0 ? 23 : 18);
  }

  function graphPreviewNodeColor(node, index) {
    const ids = nodeBookIds(node);
    const status = String(node.status || node.type || "").toLowerCase();
    if (ids.length > 1 || status.includes("merged")) return "#f45b2a";
    if (status.includes("remove")) return "#8f8578";
    const book = state.books.find((item) => ids.includes(item.id));
    return book?.color || PALETTE[index % PALETTE.length];
  }

  function renderSampleGraph() {
    if (!els.sampleGraph) return;
    const nodes = visibleNodes();
    const labels = (nodes.length ? nodes : [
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

  function normalizeArray(value) {
    if (Array.isArray(value)) return value;
    if (value === undefined || value === null || value === "") return [];
    return [value];
  }

  function trim(value, length) {
    const text = String(value || "").replace(/\s+/g, " ").trim();
    if (text.length <= length) return text;
    return `${text.slice(0, Math.max(0, length - 1))}…`;
  }

  function normalize(value) {
    return String(value || "").toLowerCase().replace(/\s+/g, "");
  }

  function normalizeLuiResult(question, body, source) {
    const result = normalizeRagResult(question, body, source);
    const data = body.data || body.result || body;
    const actions = normalizeLuiActions(data.actions || data.node_actions || data.graph_actions || []);
    const graphHitActions = normalizeLuiActions((data.graph_hits || []).map((hit) => ({
      type: "focus_node",
      node_id: hit.node_id || hit.id,
      label: hit.label,
      reason: hit.reason || "知识库检索命中"
    })));
    result.actions = actions.length ? actions : graphHitActions;
    result.graphHits = data.graph_hits || [];
    result.lui = data.lui || null;
    result.pipeline = data.pipeline || {};
    result.followups = data.followups || [];
    return result;
  }

  function normalizeLuiActions(actions) {
    return (Array.isArray(actions) ? actions : [])
      .map((item) => ({
        type: item.type || "focus_node",
        nodeId: String(item.node_id || item.nodeId || item.id || ""),
        label: item.label || "",
        reason: item.reason || ""
      }))
      .filter((item) => item.nodeId && state.nodes.some((node) => node.id === item.nodeId));
  }

  function dispatchLuiGraphActions(result) {
    const actions = normalizeLuiActions(result?.actions || []);
    if (!actions.length) {
      revealGraph();
      return;
    }
    const labels = actions.map((action) => action.label).filter(Boolean);
    const first = actions[0];
    revealGraph();
    if (labels.length) {
      els.nodeSearch.value = labels.join(" ");
      applyNodeSearch(els.nodeSearch.value, { leadNodeId: first.nodeId, focusLead: true });
    }
    selectGraphNode(first.nodeId, { focus: true, openInspector: true });
  }

  function normalizeRagResult(question, body, source) {
    const data = body.data || body.result || body;
    return {
      source,
      question,
      answer: data.answer || data.text || data.response || "后端已返回结果，但未包含 answer 字段。",
      citations: data.citations || data.sources || data.contexts || [],
      actions: normalizeLuiActions(data.actions || []),
      lui: data.lui || null,
      pipeline: data.pipeline || {}
    };
  }

  function localRagAnswer(question, error) {
    const query = normalize(question);
    const chunks = visibleChunks().filter((chunk) => {
      const haystack = normalize(`${chunk.bookTitle || ""}${chunk.chapter || ""}${chunk.excerpt || ""}${(chunk.keywords || []).join("")}`);
      return query && (haystack.includes(query) || (chunk.keywords || []).some((keyword) => query.includes(normalize(keyword))));
    }).slice(0, 4);
    const fallbackChunks = chunks.length ? chunks : visibleChunks().slice(0, 3);
    const actions = getSearchMatches(question).slice(0, 3).map((match) => ({
      type: "focus_node",
      nodeId: match.node.id,
      label: match.node.label,
      reason: "本地 payload 匹配"
    }));
    const answer = !state.nodes.length && !fallbackChunks.length
      ? "当前项目还没有教材或可检索短摘录，请先上传教材并生成图谱。"
      : fallbackChunks.length
      ? `后端 RAG 暂不可用，已用本地短摘录兜底。可参考 ${fallbackChunks.map((chunk) => `${chunk.bookTitle || "教材"} p.${chunk.page || "?"}`).join("、")} 的证据；正式部署时同一问题会优先由后端检索和生成。`
      : `后端 RAG 暂不可用，且本地 payload 没有可用短摘录。错误：${error.message || error}`;
    return {
      source: "local-fallback",
      question,
      answer,
      citations: fallbackChunks,
      actions,
      lui: { provider: "local-fallback", model: "local", reasoning_effort: "none", status: "backend_unavailable" }
    };
  }

  function formatCitation(citation) {
    if (typeof citation === "string") return citation;
    const title = citation.bookTitle || citation.book_title || citation.book || citation.source || "教材";
    const page = citation.page ? `p.${citation.page}` : "页码待后端返回";
    const excerpt = citation.excerpt || citation.text || citation.content || "";
    return `${title} ${page}: ${trim(excerpt, 96)}`;
  }

  function formatBytes(bytes) {
    const value = Number(bytes || 0);
    if (value < 1024) return `${value} B`;
    if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KiB`;
    if (value < 1024 * 1024 * 1024) return `${(value / 1024 / 1024).toFixed(2)} MiB`;
    return `${(value / 1024 / 1024 / 1024).toFixed(2)} GiB`;
  }

  function formatUploadLimitLabel() {
    const limit = Number(state.backendMaxUploadBytes);
    if (!Number.isFinite(limit) || limit <= 0) return "";
    return `${formatBytes(limit)} (${Math.round(limit).toLocaleString()} bytes)`;
  }

  function detectFileFormat(file) {
    const name = String(file?.name || "");
    const type = String(file?.type || "").toLowerCase();
    const ext = name.includes(".") ? name.split(".").pop().toLowerCase() : "";
    const extMap = {
      pdf: "PDF",
      docx: "DOCX",
      txt: "TXT",
      md: "MD",
      markdown: "MD"
    };
    if (extMap[ext]) return extMap[ext];
    if (type.includes("pdf")) return "PDF";
    if (type.includes("wordprocessingml")) return "DOCX";
    if (type.includes("markdown")) return "MD";
    if (type.includes("text")) return "TXT";
    return "未知";
  }

  function uploadPollProgress(index) {
    return Math.min(96, 42 + Math.round(((index + 1) / TASK_POLL_LIMIT) * 52));
  }

  function uploadProgress(file) {
    const value = Number(file?.progress);
    if (Number.isFinite(value)) return Math.round(clamp(value, 0, 100));
    return ({
      queued: 0,
      uploading: 18,
      processing: 48,
      done: 100,
      error: 100,
      "offline-fallback": 100
    })[file?.status] ?? 0;
  }

  function uploadCompactStatusText(file, progress = uploadProgress(file)) {
    if (file?.error) return "上传失败";
    if (file?.status === "done") return "分析完成";
    if (file?.status === "offline-fallback") return "离线兜底";
    if (file?.status === "processing") return file.message || `分析中 ${progress}%`;
    if (file?.status === "uploading") return file.message || `正在上传 ${progress}%`;
    if (file?.status === "queued") return "等待上传";
    return uploadStatusLabel(file?.status);
  }

  function uploadStatusClass(file) {
    const parts = [`status-${String(file?.status || "queued").replace(/[^a-z0-9-]/gi, "-")}`];
    if (file?.error) parts.push("error");
    if (file?.status === "done") parts.push("done");
    return parts.join(" ");
  }

  function uploadStatusIcon(file) {
    if (file?.error) return "x";
    if (file?.status === "done") return "check";
    return "upload";
  }

  function uploadStatusLabel(status) {
    return ({
      queued: "等待上传",
      uploading: "上传中",
      processing: "后端解析中",
      done: "完成",
      error: "失败",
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
