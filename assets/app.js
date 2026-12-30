const state = {
  videos: [],
  channels: [],
  selectedChannel: "all",
  query: "",
  sort: "newest",
  activeVideo: null,
  activeMarkdown: "",
  markdownCache: new Map(),
};

const els = {
  headerStats: document.getElementById("header-stats"),
  brandHome: document.getElementById("brand-home"),
  themeToggle: document.getElementById("theme-toggle"),
  searchInput: document.getElementById("search-input"),
  searchClear: document.getElementById("search-clear"),
  sortSelect: document.getElementById("sort-select"),
  channelFilters: document.getElementById("channel-filters"),
  resultMeta: document.getElementById("result-meta"),
  cardsGrid: document.getElementById("cards-grid"),
  emptyState: document.getElementById("empty-state"),
  emptyTitle: document.getElementById("empty-title"),
  emptyDesc: document.getElementById("empty-desc"),
  resetFiltersBtn: document.getElementById("reset-filters-btn"),
  modal: document.getElementById("reader-modal"),
  modalBackdrop: document.getElementById("modal-backdrop"),
  modalClose: document.getElementById("modal-close"),
  copyMdBtn: document.getElementById("copy-md-btn"),
  copyMdLabel: document.getElementById("copy-md-label"),
  readerYtLink: document.getElementById("reader-yt-link"),
  readerScroll: document.getElementById("reader-scroll"),
  readerChannel: document.getElementById("reader-channel"),
  readerDate: document.getElementById("reader-date"),
  readerTitle: document.getElementById("reader-title"),
  readerThumbWrap: document.getElementById("reader-thumb-wrap"),
  readerThumbLink: document.getElementById("reader-thumb-link"),
  readerThumb: document.getElementById("reader-thumb"),
  readerContent: document.getElementById("reader-content"),
};

/** Normalize Vietnamese & English text for fast accent-insensitive search. */
function normalizeText(value) {
  return String(value || "")
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/\s+/g, " ")
    .trim();
}

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatDateVi(isoDate) {
  if (!isoDate || !/^\d{4}-\d{2}-\d{2}$/.test(isoDate)) {
    return isoDate || "";
  }
  const [y, m, d] = isoDate.split("-");
  return `${d}/${m}/${y}`;
}

function getThumbUrl(videoId) {
  return videoId ? `https://i.ytimg.com/vi/${encodeURIComponent(videoId)}/mqdefault.jpg` : "";
}

function timestampToSeconds(ts) {
  const parts = ts.split(":").map((n) => parseInt(n, 10));
  if (parts.some(Number.isNaN)) return 0;
  if (parts.length === 3) return parts[0] * 3600 + parts[1] * 60 + parts[2];
  if (parts.length === 2) return parts[0] * 60 + parts[1];
  return 0;
}

/**
 * Strip the leading H1 and metadata bullets (- **Kênh**, - **Ngày đăng**, - **Link video gốc**)
 * since the reader modal header already displays them.
 */
function stripLeadingMetadata(markdown) {
  const lines = markdown.replace(/\r\n/g, "\n").split("\n");
  let idx = 0;

  while (idx < lines.length && lines[idx].trim() === "") idx++;
  if (idx < lines.length && lines[idx].trim().startsWith("# ")) {
    idx++;
  }

  const metaRegex = /^-\s+\*\*(Kênh|Ngày đăng|Link video gốc)\*\*:/;
  const cleaned = [];
  let skippingMeta = true;

  for (let i = idx; i < lines.length; i++) {
    const trimmed = lines[i].trim();
    if (skippingMeta) {
      if (trimmed === "" || metaRegex.test(trimmed)) {
        continue;
      }
      if (trimmed.startsWith("## ")) {
        skippingMeta = false;
      }
    }
    if (metaRegex.test(trimmed) && i < 12) {
      continue;
    }
    cleaned.push(lines[i]);
  }

  return cleaned.join("\n").trim();
}

/** Convert [MM:SS] or [HH:MM:SS] timestamps into clickable YouTube time links. */
function linkifyTimestamps(markdown, videoId) {
  if (!videoId) return markdown;
  const base = `https://www.youtube.com/watch?v=${encodeURIComponent(videoId)}`;

  // Replace backtick-wrapped timestamps `[02:15]` first, then standalone `[02:15]` not followed by `(`
  let out = markdown.replace(/`\[(\d{1,2}:\d{2}(?::\d{2})?)\]`/g, (_, ts) => {
    const secs = timestampToSeconds(ts);
    return `<a class="ts-link" href="${base}&t=${secs}s" target="_blank" rel="noopener noreferrer">${ts}</a>`;
  });

  out = out.replace(/\[(\d{1,2}:\d{2}(?::\d{2})?)\](?!\()/g, (_, ts) => {
    const secs = timestampToSeconds(ts);
    return `<a class="ts-link" href="${base}&t=${secs}s" target="_blank" rel="noopener noreferrer">${ts}</a>`;
  });

  return out;
}

/** Minimal fallback Markdown renderer in case CDN scripts are blocked/offline. */
function fallbackRenderMarkdown(md) {
  const escaped = escapeHtml(md);
  return escaped
    .split(/\n{2,}/)
    .map((block) => `<p>${block.replace(/\n/g, "<br>")}</p>`)
    .join("");
}

function renderMarkdownSafe(markdown, videoId) {
  const bodyMd = stripLeadingMetadata(markdown);
  const withTs = linkifyTimestamps(bodyMd, videoId);

  let rawHtml = "";
  if (window.marked && typeof window.marked.parse === "function") {
    rawHtml = window.marked.parse(withTs, { gfm: true, breaks: false });
  } else {
    rawHtml = fallbackRenderMarkdown(bodyMd);
  }

  if (window.DOMPurify && typeof window.DOMPurify.sanitize === "function") {
    return window.DOMPurify.sanitize(rawHtml, {
      ADD_ATTR: ["target", "rel", "class"],
    });
  }
  return rawHtml;
}

function enhanceRenderedLinks(container) {
  container.querySelectorAll("a[href]").forEach((a) => {
    const href = a.getAttribute("href") || "";
    if (/^https?:\/\//i.test(href)) {
      a.setAttribute("target", "_blank");
      a.setAttribute("rel", "noopener noreferrer");
    }
  });
}

function renderSkeletons(count = 6) {
  els.cardsGrid.innerHTML = Array.from({ length: count })
    .map(() => '<div class="skeleton-card" aria-hidden="true"></div>')
    .join("");
}

function renderChannelFilters() {
  const total = state.videos.length;
  const pills = [
    { slug: "all", name: "Tất cả", count: total },
    ...state.channels,
  ];

  els.channelFilters.innerHTML = pills
    .map((ch) => {
      const active = state.selectedChannel === ch.slug;
      return `
        <button
          type="button"
          class="pill ${active ? "is-active" : ""}"
          role="tab"
          aria-selected="${active ? "true" : "false"}"
          data-channel="${escapeHtml(ch.slug)}"
        >
          <span>${escapeHtml(ch.name)}</span>
          <span class="pill-count">${ch.count}</span>
        </button>
      `;
    })
    .join("");
}

function getFilteredVideos() {
  const q = normalizeText(state.query);
  const tokens = q ? q.split(" ").filter(Boolean) : [];

  const filtered = state.videos.filter((video) => {
    if (state.selectedChannel !== "all" && video.slug !== state.selectedChannel) {
      return false;
    }
    if (tokens.length === 0) return true;
    return tokens.every((tok) => video._searchHaystack.includes(tok));
  });

  filtered.sort((a, b) => {
    const cmp = (a.published || "").localeCompare(b.published || "") || a.id.localeCompare(b.id);
    return state.sort === "oldest" ? cmp : -cmp;
  });

  return filtered;
}

function renderCards() {
  const list = getFilteredVideos();
  const total = state.videos.length;

  els.resultMeta.textContent =
    list.length === total
      ? `${total} bản tóm tắt`
      : `Hiển thị ${list.length} / ${total} bản tóm tắt`;

  if (list.length === 0) {
    els.cardsGrid.innerHTML = "";
    els.emptyState.hidden = false;
    return;
  }

  els.emptyState.hidden = true;
  els.cardsGrid.innerHTML = list
    .map((v) => {
      const thumbUrl = getThumbUrl(v.video_id);
      const dateLabel = formatDateVi(v.published);
      return `
        <article class="card" tabindex="0" role="button" data-id="${escapeHtml(v.id)}" aria-label="Đọc tóm tắt: ${escapeHtml(v.title)}">
          <div class="card-thumb">
            ${
              thumbUrl
                ? `<img src="${thumbUrl}" alt="" loading="lazy" decoding="async" onerror="this.remove()">`
                : ""
            }
            ${dateLabel ? `<span class="card-date-chip">${escapeHtml(dateLabel)}</span>` : ""}
          </div>
          <div class="card-body">
            <div class="card-meta">
              <span class="badge badge-channel">${escapeHtml(v.channel_name)}</span>
              ${
                v.url
                  ? `<a class="card-yt-btn" href="${escapeHtml(v.url)}" target="_blank" rel="noopener noreferrer" data-stop-card="true" aria-label="Mở video gốc trên YouTube">
                      <span>YouTube</span>
                      <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                        <path d="M7 7h10v10M7 17 17 7"></path>
                      </svg>
                    </a>`
                  : ""
              }
            </div>
            <h2 class="card-title">${escapeHtml(v.title)}</h2>
            ${v.excerpt ? `<p class="card-excerpt">${escapeHtml(v.excerpt)}</p>` : ""}
          </div>
        </article>
      `;
    })
    .join("");
}

function updateNoteQueryParam(noteId, push = true) {
  const url = new URL(window.location.href);
  if (noteId) {
    url.searchParams.set("note", noteId);
  } else {
    url.searchParams.delete("note");
  }
  const fn = push ? "pushState" : "replaceState";
  window.history[fn]({ noteId: noteId || null }, "", url.toString());
}

async function openReader(video, { updateHistory = true } = {}) {
  if (!video) return;

  state.activeVideo = video;
  state.activeMarkdown = "";
  els.copyMdLabel.textContent = "Chép MD";

  els.readerChannel.textContent = video.channel_name;
  els.readerDate.textContent = formatDateVi(video.published);
  els.readerDate.setAttribute("datetime", video.published || "");
  els.readerTitle.textContent = video.title;

  if (video.url) {
    els.readerYtLink.href = video.url;
    els.readerYtLink.hidden = false;
  } else {
    els.readerYtLink.hidden = true;
  }

  const thumbUrl = getThumbUrl(video.video_id);
  if (thumbUrl && video.url) {
    els.readerThumb.src = thumbUrl;
    els.readerThumb.alt = video.title;
    els.readerThumbLink.href = video.url;
    els.readerThumbWrap.hidden = false;
  } else {
    els.readerThumbWrap.hidden = true;
  }

  els.readerContent.innerHTML = '<div class="reader-loading">Đang tải nội dung tóm tắt...</div>';
  els.modal.hidden = false;
  document.body.classList.add("modal-open");
  els.readerScroll.scrollTop = 0;
  els.modalClose.focus();

  if (updateHistory) {
    updateNoteQueryParam(video.id, true);
  }

  try {
    let md = state.markdownCache.get(video.summary_path);
    if (md === undefined) {
      const resp = await fetch(`./${video.summary_path}`);
      if (!resp.ok) {
        throw new Error(`HTTP ${resp.status}`);
      }
      md = await resp.text();
      state.markdownCache.set(video.summary_path, md);
    }

    // Ensure the user hasn't switched to another note while fetching
    if (state.activeVideo?.id !== video.id) return;

    state.activeMarkdown = md;
    els.readerContent.innerHTML = renderMarkdownSafe(md, video.video_id);
    enhanceRenderedLinks(els.readerContent);
  } catch (err) {
    if (state.activeVideo?.id !== video.id) return;
    els.readerContent.innerHTML = `
      <blockquote>
        Không thể tải file tóm tắt (<code>${escapeHtml(video.summary_path)}</code>). Lỗi: ${escapeHtml(err.message)}
      </blockquote>
    `;
  }
}

function closeReader({ updateHistory = true } = {}) {
  if (els.modal.hidden) return;
  els.modal.hidden = true;
  document.body.classList.remove("modal-open");
  state.activeVideo = null;
  if (updateHistory) {
    updateNoteQueryParam(null, true);
  }
}

function initTheme() {
  els.themeToggle.addEventListener("click", () => {
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    const next = isDark ? "light" : "dark";
    if (next === "dark") {
      document.documentElement.setAttribute("data-theme", "dark");
    } else {
      document.documentElement.removeAttribute("data-theme");
    }
    try {
      localStorage.setItem("yt-notes-theme", next);
    } catch (_) {}
  });
}

function bindEvents() {
  let searchTimer = null;
  els.searchInput.addEventListener("input", () => {
    const val = els.searchInput.value;
    els.searchClear.hidden = !val;
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      state.query = val;
      renderCards();
    }, 100);
  });

  els.searchClear.addEventListener("click", () => {
    els.searchInput.value = "";
    els.searchClear.hidden = true;
    state.query = "";
    renderCards();
    els.searchInput.focus();
  });

  els.sortSelect.addEventListener("change", () => {
    state.sort = els.sortSelect.value;
    renderCards();
  });

  els.channelFilters.addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-channel]");
    if (!btn) return;
    state.selectedChannel = btn.dataset.channel;
    renderChannelFilters();
    renderCards();
  });

  els.resetFiltersBtn.addEventListener("click", () => {
    state.selectedChannel = "all";
    state.query = "";
    els.searchInput.value = "";
    els.searchClear.hidden = true;
    renderChannelFilters();
    renderCards();
  });

  els.brandHome.addEventListener("click", (e) => {
    e.preventDefault();
    closeReader();
    state.selectedChannel = "all";
    state.query = "";
    els.searchInput.value = "";
    els.searchClear.hidden = true;
    renderChannelFilters();
    renderCards();
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  els.cardsGrid.addEventListener("click", (e) => {
    if (e.target.closest("[data-stop-card]")) return;
    const card = e.target.closest(".card[data-id]");
    if (!card) return;
    const video = state.videos.find((v) => v.id === card.dataset.id);
    if (video) openReader(video);
  });

  els.cardsGrid.addEventListener("keydown", (e) => {
    if (e.key !== "Enter" && e.key !== " ") return;
    const card = e.target.closest(".card[data-id]");
    if (!card) return;
    e.preventDefault();
    const video = state.videos.find((v) => v.id === card.dataset.id);
    if (video) openReader(video);
  });

  els.modalClose.addEventListener("click", () => closeReader());
  els.modalBackdrop.addEventListener("click", () => closeReader());

  els.copyMdBtn.addEventListener("click", async () => {
    if (!state.activeMarkdown) return;
    try {
      await navigator.clipboard.writeText(state.activeMarkdown);
      els.copyMdLabel.textContent = "Đã chép!";
      setTimeout(() => {
        els.copyMdLabel.textContent = "Chép MD";
      }, 1600);
    } catch (_) {
      els.copyMdLabel.textContent = "Lỗi chép";
    }
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (!els.modal.hidden) {
        closeReader();
      } else if (document.activeElement === els.searchInput && els.searchInput.value) {
        els.searchInput.value = "";
        els.searchClear.hidden = true;
        state.query = "";
        renderCards();
      }
      return;
    }

    if (
      e.key === "/" &&
      els.modal.hidden &&
      document.activeElement !== els.searchInput &&
      !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)
    ) {
      e.preventDefault();
      els.searchInput.focus();
    }
  });

  window.addEventListener("popstate", () => {
    const params = new URLSearchParams(window.location.search);
    const noteId = params.get("note");
    if (noteId) {
      const video = state.videos.find((v) => v.id === noteId);
      if (video) openReader(video, { updateHistory: false });
    } else {
      closeReader({ updateHistory: false });
    }
  });
}

async function init() {
  initTheme();
  bindEvents();
  renderSkeletons(6);

  try {
    const resp = await fetch("./index.json", { cache: "no-cache" });
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const data = await resp.json();

    state.channels = Array.isArray(data.channels) ? data.channels : [];
    state.videos = (Array.isArray(data.videos) ? data.videos : []).map((v) => ({
      ...v,
      _searchHaystack: normalizeText(`${v.title} ${v.channel_name} ${v.excerpt} ${v.search_text || ""}`),
    }));

    els.headerStats.textContent = `${state.videos.length} video · ${state.channels.length} kênh`;
    renderChannelFilters();
    renderCards();

    // Open note directly if URL contains ?note=...
    const initialNoteId = new URLSearchParams(window.location.search).get("note");
    if (initialNoteId) {
      const found = state.videos.find((v) => v.id === initialNoteId);
      if (found) {
        openReader(found, { updateHistory: false });
      }
    }
  } catch (err) {
    els.headerStats.textContent = "Lỗi tải dữ liệu";
    els.cardsGrid.innerHTML = "";
    els.emptyTitle.textContent = "Không thể tải index.json";
    els.emptyDesc.textContent = `Chi tiết lỗi: ${err.message}. Hãy đảm bảo trang được mở qua HTTP server hoặc Cloudflare Pages.`;
    els.resetFiltersBtn.hidden = true;
    els.emptyState.hidden = false;
  }
}

init();
