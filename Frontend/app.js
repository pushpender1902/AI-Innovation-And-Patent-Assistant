const API_BASE = "http://localhost/api";
document.getElementById("api-base").textContent = API_BASE;

/* ─── Tabs ─────────────────────────────────────────────── */
document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById(btn.dataset.tab).classList.add("active");
    if (btn.dataset.tab === "ideas") loadIdeas();
    if (btn.dataset.tab === "pipeline") { loadCorpusSize(); checkOllamaStatus(); }
  });
});

/* ─── Helpers ───────────────────────────────────────────── */
const badgeClass = (v) => {
  if (!v) return "neutral";
  const s = String(v).toLowerCase();
  if (["high", "strong", "low-risk", "proceed", "ready"].some((x) => s.includes(x))) return "high";
  if (["medium", "moderate", "almost"].some((x) => s.includes(x))) return "medium";
  if (["low", "weak", "high-risk", "abandon", "needs"].some((x) => s.includes(x))) return "low";
  return "neutral";
};

const badge = (text, cls) =>
  `<span class="badge ${cls || badgeClass(text)}">${text}</span>`;

const kv = (k, v, isBadge = false) =>
  `<div class="kv-row"><span class="k">${k}</span><span class="v">${isBadge ? badge(v) : v}</span></div>`;

const pill = (text) => `<span class="tag-pill">${text}</span>`;

function scoreColor(n) {
  if (n >= 75) return "var(--accent-2)";
  if (n >= 50) return "#ffb85c";
  return "#ff8a8a";
}

function setRing(ringId, numId, score) {
  const r = 24;
  const circ = 2 * Math.PI * r;
  const el = document.getElementById(ringId);
  const numEl = document.getElementById(numId);
  if (!el || !numEl) return;
  const pct = Math.min(100, Math.max(0, score)) / 100;
  el.style.strokeDasharray = circ;
  el.style.strokeDashoffset = circ * (1 - pct);
  el.style.stroke = scoreColor(score);
  numEl.textContent = score;
  numEl.style.color = scoreColor(score);
}

/* ─── Analyze Form (SSE streaming) ─────────────────────── */
let currentReport = null;
let currentIdea = "";

// Auto-grow textarea
const ideaInput = document.getElementById("idea-input");
ideaInput.addEventListener("input", function () {
  this.style.height = "auto";
  this.style.height = Math.min(this.scrollHeight, 240) + "px";
});

// Enter submits, Shift+Enter adds new line
ideaInput.addEventListener("keydown", function (e) {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    document.getElementById("analyze-form").requestSubmit();
  }
});

document.getElementById("analyze-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const idea = ideaInput.value.trim();
  if (!idea) return;
  startAnalysis(idea);
});

function startAnalysis(idea) {
  currentIdea = idea;
  currentReport = {};

  let analysisCompleted = false;

  const btn = document.getElementById("analyze-btn");
  btn.disabled = true;
  btn.querySelector(".btn-label").hidden = true;
  btn.querySelector(".spinner").hidden = false;

  document.getElementById("error-msg").hidden = true;
  document.getElementById("empty-state").hidden = true;
  document.getElementById("results").hidden = false;

  // Reset exec-banner to "analyzing" state immediately
  const verdictEl = document.getElementById("verdict-badge");
  verdictEl.textContent = "Analyzing…";
  verdictEl.className = "verdict-badge analyzing";
  document.getElementById("exec-summary").textContent = "";
  ["num-innovation","num-novelty","num-overall"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) { el.textContent = "—"; el.style.color = ""; }
  });
  ["ring-innovation","ring-novelty","ring-overall"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) { el.style.strokeDashoffset = 2 * Math.PI * 24; el.style.stroke = ""; }
  });

  // Hide all cards
  ["innovation","novelty","patents","research","draft","claims","report"].forEach((id) => {
    const el = document.getElementById(`card-${id}`);
    if (el) el.hidden = true;
  });

  // Reset progress
  const progressSection = document.getElementById("progress-section");
  progressSection.hidden = false;
  document.getElementById("pipeline-steps").innerHTML = "";
  document.getElementById("progress-bar").style.width = "0%";

  const url = `${API_BASE}/analyze-stream?idea=${encodeURIComponent(idea)}`;
  const es = new EventSource(url);

  es.onmessage = (e) => {
    const { type, data } = JSON.parse(e.data);

    if (type === "progress") {
      updateProgress(data);
    } else if (type === "innovation") {
      currentReport.innovation = data;
      renderInnovation(data);
      setRing("ring-innovation", "num-innovation", data.score || 0);
    } else if (type === "research") {
      currentReport.research = data;
      renderResearch(data);
    } else if (type === "patents") {
      currentReport.patents = data;
      renderPatents(data);
    } else if (type === "novelty") {
      currentReport.novelty = data;
      renderNovelty(data);
      setRing("ring-novelty", "num-novelty", data.novelty_score || 0);
    } else if (type === "draft") {
      currentReport.draft = data;
      renderDraft(data);
    } else if (type === "claims") {
      currentReport.claims = data;
      renderClaims(data);
    } else if (type === "done") {

      console.log("DONE EVENT");
      console.log(data);

      analysisCompleted = true;
      currentReport.report = data.final_report;
      renderReport(data.final_report);
      setRing(
        "ring-overall",
        "num-overall",
        data.final_report?.overall_score || 0
      );

      document.getElementById("exec-summary").textContent =
       data.final_report?.executive_summary || "";

      const verdictEl = document.getElementById("verdict-badge");

      verdictEl.textContent =
       data.final_report?.verdict || "";

      verdictEl.className =
       `verdict-badge verdict-${badgeClass(data.final_report?.verdict)}`;

  finishAnalysis();

  es.close();
}
    
     else if (type === "error") {
      showError(data.message || "Analysis failed");
      finishAnalysis();
      es.close();
    }
  };

  es.onerror = () => {
  // Ignore if analysis already completed
    if (analysisCompleted) {
      es.close();
      return;
    }

    console.error("SSE connection interrupted.");

    showError("Analysis interrupted. Please try again.");

    finishAnalysis();

    es.close();
};
}
function updateProgress(data) {
  const { message, step, total } = data;
  const stepsEl = document.getElementById("pipeline-steps");

  // Add step chip
  const chip = document.createElement("div");
  chip.className = "step-chip step-running";
  chip.id = `step-chip-${step}`;
  chip.innerHTML = `<span class="step-dot"></span><span>${message}</span>`;
  stepsEl.appendChild(chip);

  // Mark previous as done
  if (step > 1) {
    const prev = document.getElementById(`step-chip-${step - 1}`);
    if (prev) {
      prev.className = "step-chip step-done";
      prev.querySelector(".step-dot").textContent = "✓";
    }
  }

  const pct = ((step - 1) / total) * 100;
  document.getElementById("progress-bar").style.width = `${pct}%`;
}

function finishAnalysis() {
  const btn = document.getElementById("analyze-btn");
  btn.disabled = false;
  btn.querySelector(".btn-label").hidden = false;
  btn.querySelector(".spinner").hidden = true;

  // Mark last step done
  document.querySelectorAll(".step-chip.step-running").forEach((el) => {
    el.className = "step-chip step-done";
    el.querySelector(".step-dot").textContent = "✓";
  });
  document.getElementById("progress-bar").style.width = "100%";
}

function showError(msg) {
  const el = document.getElementById("error-msg");
  el.textContent = msg;
  el.hidden = false;
  document.getElementById("progress-section").hidden = true;
}

/* ─── Card Renderers ────────────────────────────────────── */
function showCard(id) {
  const el = document.getElementById(`card-${id}`);
  if (el) {
    el.hidden = false;
    el.classList.remove("card-pop");
    void el.offsetWidth;
    el.classList.add("card-pop");
  }
}

function renderInnovation(d) {
  const tags = (d.key_innovations || []).map(pill).join("");
  const challenges = (d.challenges || []).map((c) => `<li>${c}</li>`).join("");
  document.getElementById("innovation-body").innerHTML = `
    <div class="kv-list">
      ${kv("Domain", d.domain)}
      ${kv("Sub-domain", d.sub_domain || "—")}
      ${kv("Innovation Potential", d.innovation_potential, true)}
      ${kv("Market Potential", d.market_potential, true)}
      ${kv("Feasibility", d.feasibility, true)}
      ${kv("Target Market", d.target_market || "—")}
    </div>
    <div class="section-label">Key Innovations</div>
    <div class="tag-row">${tags || "—"}</div>
    ${challenges ? `<div class="section-label">Challenges</div><ul class="bullet-list">${challenges}</ul>` : ""}
  `;
  showCard("innovation");
}

function renderNovelty(d) {
  const diffs = (d.differentiators || []).map((x) => `<li>${x}</li>`).join("");
  const conflicts = (d.prior_art_conflicts || []).map((x) => `<li>${x}</li>`).join("");
  const sources = renderRagSources(d.rag_sources, "Prior Art Retrieved");
  document.getElementById("novelty-body").innerHTML = `
    <div class="score-bar-wrap">
      <div class="score-bar-label"><span>Novelty Score</span><strong>${d.novelty_score}/100</strong></div>
      <div class="score-bar-track"><div class="score-bar-fill" style="width:${d.novelty_score}%;background:${scoreColor(d.novelty_score)}"></div></div>
    </div>
    <div class="kv-list" style="margin-top:14px">
      ${kv("Risk Level", d.risk_level, true)}
      ${kv("Patentability", d.patentability, true)}
      ${kv("Recommendation", d.recommendation, true)}
    </div>
    <p class="summary-text">${d.novelty_summary || ""}</p>
    ${diffs ? `<div class="section-label">Differentiators</div><ul class="bullet-list">${diffs}</ul>` : ""}
    ${conflicts ? `<div class="section-label">Prior Art Conflicts</div><ul class="bullet-list conflict">${conflicts}</ul>` : ""}
    ${sources}
  `;
  showCard("novelty");
}

function renderPatents(d) {
  const realCount = d.real_patents_found || 0;
  const patents = (d.similar_patents || [])
    .map((p) => {
      const src = p.source || "AI Generated";
      const url = (src !== "AI Generated" && p.url)
        ? p.url
        : `https://patents.google.com/?q=${encodeURIComponent(p.title || "")}`;
      const conflictReason = p.conflict_reason
        ? `<div class="patent-conflict">${p.conflict_reason}</div>` : "";
      const sourceBadge = src === "USPTO"
        ? `<span class="patent-source-badge real">USPTO ↗</span>`
        : src === "EPO"
          ? `<span class="patent-source-badge epo">EPO ↗</span>`
          : `<span class="patent-source-badge ai">AI Generated</span>`;
      return `
        <a class="list-item patent-link" href="${url}" target="_blank" rel="noopener noreferrer">
          <div class="list-item-header">
            <span class="title">${p.title || "Untitled"}</span>
            <div class="patent-badges">
              ${badge(p.relevance, badgeClass(p.relevance))}
              ${sourceBadge}
            </div>
          </div>
          <div class="patent-row-bottom">
            <span class="meta">${p.patent_id || "—"} · ${p.year || "N/A"}</span>
            <span class="patent-open-btn">Open on Google Patents ↗</span>
          </div>
          ${conflictReason}
        </a>`;
    })
    .join("");
  const ipc = (d.ipc_classes || []).map(pill).join("");
  const sources = renderRagSources(d.rag_sources, "Semantic Corpus Matches");
  const realNote = realCount > 0
    ? `<div class="real-patents-note">🔍 ${realCount} real USPTO patent${realCount !== 1 ? "s" : ""} retrieved — click any patent to open on Google Patents</div>`
    : `<div class="real-patents-note ai-note">⚠️ USPTO lookup unavailable — patents below are AI-generated estimates</div>`;
  document.getElementById("patents-body").innerHTML = `
    ${realNote}
    <div class="kv-list" style="margin-top:12px">
      ${kv("Freedom to Operate", d.freedom_to_operate || "—")}
      ${kv("White Space", d.white_space || "—")}
    </div>
    ${ipc ? `<div class="section-label">IPC Classes</div><div class="tag-row">${ipc}</div>` : ""}
    ${patents ? `<div class="section-label">Similar / Conflicting Patents</div><div class="list-items">${patents}</div>` : ""}
    ${sources}
  `;
  showCard("patents");
}

function renderResearch(d) {
  const themes = (d.key_themes || []).map(pill).join("");
  const papers = (d.papers || [])
    .map((p) => `
      <div class="list-item">
        <div class="title">${p.title || "Untitled"}</div>
        <div class="meta">${p.year || "N/A"}</div>
      </div>`)
    .join("");
  document.getElementById("research-body").innerHTML = `
    <div class="kv-list">
      ${kv("Research Maturity", d.research_maturity, true)}
      ${kv("Research Gap", d.research_gap || "—")}
    </div>
    <p class="summary-text">${d.summary || ""}</p>
    ${themes ? `<div class="section-label">Key Themes</div><div class="tag-row">${themes}</div>` : ""}
    ${papers ? `<div class="section-label">Related Papers</div><div class="list-items">${papers}</div>` : ""}
  `;
  showCard("research");
}

function renderDraft(d) {
  const claims = (d.claims || [])
    .map((c, i) => `
      <div class="claim-row">
        <span class="claim-num">${i + 1}</span>
        <span class="claim-text">${c}</span>
      </div>`)
    .join("");
  const advantages = (d.advantages || []).map((a) => `<li>${a}</li>`).join("");
  document.getElementById("draft-body").innerHTML = `
    <div class="draft-title">${d.title || ""}</div>
    <div class="draft-field">📋 ${d.technical_field || ""}</div>
    <div class="draft-section-label">Abstract</div>
    <div class="draft-abstract">${d.abstract || ""}</div>
    <div class="draft-section-label">Background</div>
    <p class="summary-text">${d.background || ""}</p>
    <div class="draft-section-label">Summary</div>
    <p class="summary-text">${d.summary || ""}</p>
    <div class="draft-section-label">Detailed Description</div>
    <p class="summary-text">${d.detailed_description || ""}</p>
    <div class="claims-label">Claims</div>
    <div class="claims-list">${claims}</div>
    ${advantages ? `<div class="section-label">Advantages</div><ul class="bullet-list">${advantages}</ul>` : ""}
  `;
  showCard("draft");
}

function renderClaims(claimsArr) {
  if (!claimsArr || !claimsArr.length) return;
  const rows = claimsArr
    .map((c) => {
      const issues = (c.issues || []).filter(Boolean).map((i) => `<li>${i}</li>`).join("");
      return `
        <div class="claim-analysis-row">
          <div class="claim-analysis-header">
            <div class="ca-left">
              <span class="claim-num">${c.claim_number}</span>
              <span class="ca-type">${c.type || "Claim"}</span>
            </div>
            <div class="ca-right">
              ${badge(c.strength, badgeClass(c.strength))}
              <div class="ca-score-bar">
                <div class="ca-score-fill" style="width:${c.score || 0}%;background:${scoreColor(c.score || 0)}"></div>
              </div>
              <span class="ca-score-num" style="color:${scoreColor(c.score || 0)}">${c.score || 0}</span>
            </div>
          </div>
          <div class="claim-text-small">${c.claim_text || ""}</div>
          ${issues ? `<ul class="bullet-list conflict" style="margin-top:6px">${issues}</ul>` : ""}
          ${c.suggestion ? `<div class="ca-suggestion">💡 ${c.suggestion}</div>` : ""}
        </div>
      `;
    })
    .join("");
  document.getElementById("claims-body").innerHTML = `<div class="claims-analysis-list">${rows}</div>`;
  showCard("claims");
}

function renderReport(d) {
  if (!d) return;
  const strengths = (d.top_strengths || []).map((s) => `<li>${s}</li>`).join("");
  const risks = (d.top_risks || []).map((r) => `<li>${r}</li>`).join("");
  const steps = (d.next_steps || [])
    .map((s, i) => `<div class="next-step"><span class="step-num">${i + 1}</span>${s}</div>`)
    .join("");
  document.getElementById("report-body").innerHTML = `
    <div class="report-grid">
      <div class="report-col">
        <div class="section-label">Strengths</div>
        <ul class="bullet-list success">${strengths}</ul>
      </div>
      <div class="report-col">
        <div class="section-label">Risks</div>
        <ul class="bullet-list conflict">${risks}</ul>
      </div>
      <div class="report-col">
        <div class="section-label">Timeline & Readiness</div>
        <div class="kv-list">
          ${kv("Time to Patent", d.time_to_patent || "—")}
          ${kv("Investment Readiness", d.investment_readiness || "—", true)}
        </div>
      </div>
    </div>
    ${steps ? `<div class="section-label" style="margin-top:18px">Next Steps</div><div class="next-steps">${steps}</div>` : ""}
  `;
  showCard("report");
}

function renderRagSources(sources, label) {
  if (!sources || !sources.length) return "";
  const items = sources
    .map((s) => {
      const title = s.metadata?.title || "Unknown source";
      const src = s.metadata?.source === "hf_patent" ? "HF Patent" : "Semantic Scholar";
      const score = s.score ? `${Math.round(s.score * 100)}%` : "";
      return `<div class="rag-source-item"><span class="rag-src-title">${title}</span><span class="rag-src-meta">${src} · ${score}</span></div>`;
    })
    .join("");
  return `
    <details class="rag-details">
      <summary><span class="rag-badge">RAG</span> ${label} (${sources.length})</summary>
      <div class="rag-sources-list">${items}</div>
    </details>
  `;
}

/* ─── Export ────────────────────────────────────────────── */
document.getElementById("export-btn").addEventListener("click", () => {
  if (!currentReport) return;
  const blob = new Blob([JSON.stringify(currentReport, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `patent-report-${Date.now()}.json`;
  a.click();
});

/* ─── Saved Ideas ───────────────────────────────────────── */
async function loadIdeas() {
  const grid = document.getElementById("ideas-grid");
  const empty = document.getElementById("ideas-empty");
  const deleteAllBtn = document.getElementById("delete-all-btn");
  grid.innerHTML = `<div class="loading-text">Loading...</div>`;
  try {
    const res = await fetch(`${API_BASE}/ideas`);
    const ideas = await res.json();
    document.getElementById("ideas-count").textContent = `${ideas.length} idea${ideas.length !== 1 ? "s" : ""}`;
    if (deleteAllBtn) deleteAllBtn.hidden = !ideas.length;
    if (!ideas.length) { grid.innerHTML = ""; empty.hidden = false; return; }
    empty.hidden = true;
    grid.innerHTML = ideas.map((idea, i) => `
      <div class="idea-card" id="idea-card-${idea.id}"
           data-id="${idea.id}"
           data-name="${(idea.idea_name || '').replace(/"/g, '&quot;')}"
           style="animation-delay:${i * 0.05}s" title="Click to view full analysis">
        <div class="idea-card-top">
          <div class="idea-id">#${idea.id}</div>
          <button class="idea-delete-btn" data-delete-id="${idea.id}" title="Delete">✕</button>
        </div>
        <div class="idea-name">${idea.idea_name}</div>
        <div class="idea-meta">
          <span class="domain-tag">${idea.domain}</span>
          ${badge(idea.innovation_score, badgeClass(idea.innovation_score))}
        </div>
        <div class="idea-view-hint">View full analysis →</div>
      </div>`).join("");

    // Attach click handlers after DOM is built
    grid.querySelectorAll(".idea-card").forEach((card) => {
      card.addEventListener("click", () => {
        openIdeaModal(card.dataset.id, card.dataset.name);
      });
    });
    grid.querySelectorAll(".idea-delete-btn").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        deleteIdea(btn.dataset.deleteId);
      });
    });
  } catch {
    grid.innerHTML = `<p style="color:var(--text-dim)">Could not load ideas.</p>`;
  }
}

async function deleteIdea(id) {
  const card = document.getElementById(`idea-card-${id}`);
  if (card) { card.style.opacity = "0.4"; card.style.pointerEvents = "none"; }
  try {
    const res = await fetch(`${API_BASE}/ideas/${id}`, { method: "DELETE" });
    if (res.ok) {
      card?.remove();
      // Update count
      const remaining = document.querySelectorAll(".idea-card").length;
      document.getElementById("ideas-count").textContent = `${remaining} idea${remaining !== 1 ? "s" : ""}`;
      const deleteAllBtn = document.getElementById("delete-all-btn");
      if (deleteAllBtn) deleteAllBtn.hidden = remaining === 0;
      if (remaining === 0) document.getElementById("ideas-empty").hidden = false;
    } else {
      if (card) { card.style.opacity = "1"; card.style.pointerEvents = ""; }
    }
  } catch {
    if (card) { card.style.opacity = "1"; card.style.pointerEvents = ""; }
  }
}

async function deleteAllIdeas() {
  const total = document.querySelectorAll(".idea-card").length;
  if (!total) return;
  if (!confirm(`Delete all ${total} saved idea${total !== 1 ? "s" : ""}? This cannot be undone.`)) return;
  try {
    const res = await fetch(`${API_BASE}/ideas`, { method: "DELETE" });
    if (res.ok) loadIdeas();
  } catch {}
}

document.getElementById("refresh-ideas").addEventListener("click", loadIdeas);
document.getElementById("delete-all-btn")?.addEventListener("click", deleteAllIdeas);

/* ─── Pipeline Tab ──────────────────────────────────────── */
async function checkOllamaStatus() {
  const chk = document.getElementById("use-ollama-chk");
  const sub = document.getElementById("ollama-status");
  try {
    const res = await fetch(`${API_BASE}/ollama-status`, { signal: AbortSignal.timeout(4000) });
    const { available, model } = await res.json();
    if (available) {
      sub.textContent = `● ${model} ready`;
      sub.style.color = "var(--accent-2, #4ade80)";
      chk.disabled = false;
    } else {
      sub.textContent = "○ Ollama not running";
      sub.style.color = "#ff8a8a";
      chk.disabled = true;
      chk.checked = false;
    }
  } catch {
    sub.textContent = "○ unavailable";
    sub.style.color = "#ff8a8a";
    chk.disabled = true;
    chk.checked = false;
  }
}

async function loadCorpusSize() {
  try {
    const res = await fetch(`${API_BASE}/corpus-size`);
    const { count } = await res.json();
    document.getElementById("corpus-count").textContent = count.toLocaleString();
  } catch {
    document.getElementById("corpus-count").textContent = "—";
  }
}

document.getElementById("ingest-btn").addEventListener("click", () => {
  const btn = document.getElementById("ingest-btn");
  const log = document.getElementById("ingest-log");
  const progress = document.getElementById("ingest-progress");

  btn.disabled = true;
  btn.querySelector(".btn-label").textContent = "Running pipeline...";
  btn.querySelector(".spinner").hidden = false;
  log.hidden = false;
  log.innerHTML = "";
  progress.hidden = false;
  setIngestProgress({ type: "status", message: "Connecting…", total_corpus: null });

  const useOllama = document.getElementById("use-ollama-chk").checked;
  fetch(`${API_BASE}/ingest`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ embed_provider: useOllama ? "ollama" : "together" }),
  })
    .then((res) => {
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      function read() {
        reader.read().then(({ done, value }) => {
          if (done) {
            btn.disabled = false;
            btn.querySelector(".btn-label").textContent = "▶ Run Ingestion Pipeline";
            btn.querySelector(".spinner").hidden = true;
            loadCorpusSize();
            return;
          }
          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split("\n");
          buffer = lines.pop(); // keep incomplete last line
          lines.filter((l) => l.startsWith("data:")).forEach((line) => {
            try {
              const event = JSON.parse(line.replace(/^data:\s*/, ""));
              setIngestProgress(event);
              if (event.type === "done") {
                appendLog(`✓ Pipeline complete — ${event.count.toLocaleString()} documents indexed`, "log-success");
              } else if (event.type === "error") {
                appendLog(`✗ ${event.message}`, "log-error");
              } else if (event.type === "phase") {
                appendLog(event.message);
              } else if (event.type === "status") {
                appendLog(event.message);
              }
            } catch {}
          });
          read();
        });
      }
      read();
    })
    .catch((err) => {
      appendLog(`✗ ${err.message}`, "log-error");
      btn.disabled = false;
      btn.querySelector(".btn-label").textContent = "▶ Run Ingestion Pipeline";
      btn.querySelector(".spinner").hidden = true;
    });
});

function setIngestProgress(event) {
  const phaseEl   = document.getElementById("ip-phase");
  const counterEl = document.getElementById("ip-counter");
  const barEl     = document.getElementById("ip-bar");
  const subEl     = document.getElementById("ip-sub");

  const { type } = event;

  if (type === "status") {
    phaseEl.textContent   = "Starting…";
    counterEl.textContent = event.total_corpus != null ? `${event.total_corpus.toLocaleString()} in corpus` : "";
    subEl.textContent     = event.message || "";
    barEl.className       = "ip-bar ip-bar-indeterminate";

  } else if (type === "phase") {
    phaseEl.textContent   = event.message || "";
    subEl.textContent     = "";

  } else if (type === "progress") {
    if (event.phase === "patents") {
      phaseEl.textContent   = "Indexing USPTO patents";
      counterEl.textContent = `${event.run_total.toLocaleString()} indexed this run`;
      const speed = event.batch_secs ? ` · ${event.batch_secs}s/batch` : "";
      subEl.textContent     = `Corpus total: ${event.total_corpus.toLocaleString()}${speed}`;
      barEl.className       = "ip-bar ip-bar-indeterminate";

    } else if (event.phase === "semantic_scholar") {
      const pct = Math.round((event.step / event.total_steps) * 100);
      phaseEl.textContent   = "Semantic Scholar papers";
      counterEl.textContent = `${event.step} / ${event.total_steps} domains`;
      subEl.textContent     = event.domain || "";
      barEl.className       = "ip-bar";
      barEl.style.width     = `${pct}%`;
    }

  } else if (type === "done") {
    phaseEl.textContent   = "Complete";
    counterEl.textContent = `${event.count.toLocaleString()} total documents`;
    subEl.textContent     = "";
    barEl.className       = "ip-bar";
    barEl.style.width     = "100%";

  } else if (type === "error") {
    subEl.textContent = `Error: ${event.message}`;
  }
}

function appendLog(msg, cls = "") {
  const log = document.getElementById("ingest-log");
  const line = document.createElement("div");
  line.className = `log-line ${cls}`;
  line.textContent = msg;
  log.appendChild(line);
  log.scrollTop = log.scrollHeight;
}

/* ─── Idea Detail Modal ─────────────────────────────────── */
document.getElementById("modal-close-btn").addEventListener("click", closeIdeaModal);
document.getElementById("idea-modal").addEventListener("click", (e) => {
  if (e.target === e.currentTarget) closeIdeaModal();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") closeIdeaModal();
});

function closeIdeaModal() {
  const modal = document.getElementById("idea-modal");
  modal.classList.remove("modal-visible");
  setTimeout(() => { modal.hidden = true; }, 200);
}

async function openIdeaModal(id, name) {
  const modal = document.getElementById("idea-modal");
  const body = document.getElementById("modal-body");
  const loading = document.getElementById("modal-loading");

  document.getElementById("modal-idea-title").textContent = name;
  document.getElementById("modal-idea-meta").textContent = "";
  body.innerHTML = `<div class="modal-loading" id="modal-loading">Loading analysis…</div>`;
  modal.hidden = false;
  requestAnimationFrame(() => modal.classList.add("modal-visible"));

  try {
    const res = await fetch(`${API_BASE}/ideas/${id}`);
    const idea = await res.json();
    const r = idea.full_report;

    document.getElementById("modal-idea-meta").innerHTML =
      `<span class="domain-tag">${idea.domain || "—"}</span> &nbsp; Score: <strong>${idea.innovation_score || "—"}</strong>`;

    if (!r) {
      body.innerHTML = `<div class="modal-no-report">No full report saved for this idea.<br><small>Only ideas analyzed after the update include full reports.</small></div>`;
      return;
    }

    body.innerHTML = buildModalHTML(r);
  } catch (err) {
    body.innerHTML = `<div class="modal-no-report">Failed to load: ${err.message}</div>`;
  }
}

function buildModalHTML(r) {
  const inn = r.innovation_analysis || {};
  const nov = r.novelty_analysis || {};
  const res = r.research_summary || {};
  const pat = r.patent_search || {};
  const draft = r.patent_draft || {};
  const claims = r.claim_analysis || [];
  const rep = r.final_report || {};

  const sc = (n) => n >= 75 ? "var(--accent-2)" : n >= 50 ? "#ffb85c" : "#ff8a8a";

  // Executive banner
  const banner = `
    <div class="modal-banner verdict-${badgeClass(rep.verdict)}">
      <div class="modal-banner-left">
        <div class="modal-verdict">${rep.verdict || "—"}</div>
        <div class="modal-exec-summary">${rep.executive_summary || ""}</div>
      </div>
      <div class="modal-scores">
        ${modalScorePill("Overall", rep.overall_score)}
        ${modalScorePill("Innovation", inn.score)}
        ${modalScorePill("Novelty", nov.novelty_score)}
      </div>
    </div>`;

  // Innovation
  const innHTML = `
    <div class="modal-card">
      <div class="modal-card-title">Innovation Analysis</div>
      <div class="modal-kv-grid">
        ${mkv("Domain", inn.domain)} ${mkv("Sub-domain", inn.sub_domain)}
        ${mkv("Innovation", inn.innovation_potential, true)} ${mkv("Market", inn.market_potential, true)}
        ${mkv("Feasibility", inn.feasibility, true)} ${mkv("Target", inn.target_market)}
      </div>
      ${inn.key_innovations?.length ? `<div class="modal-section-label">Key Innovations</div><div class="tag-row">${inn.key_innovations.map(pill).join("")}</div>` : ""}
      ${inn.challenges?.length ? `<div class="modal-section-label">Challenges</div><ul class="bullet-list">${inn.challenges.map(c=>`<li>${c}</li>`).join("")}</ul>` : ""}
    </div>`;

  // Novelty
  const novHTML = `
    <div class="modal-card">
      <div class="modal-card-title">Novelty Assessment</div>
      <div class="score-bar-wrap">
        <div class="score-bar-label"><span>Novelty Score</span><strong>${nov.novelty_score}/100</strong></div>
        <div class="score-bar-track"><div class="score-bar-fill" style="width:${nov.novelty_score}%;background:${sc(nov.novelty_score)}"></div></div>
      </div>
      <div class="modal-kv-grid" style="margin-top:12px">
        ${mkv("Risk Level", nov.risk_level, true)} ${mkv("Patentability", nov.patentability, true)}
        ${mkv("Recommendation", nov.recommendation, true)}
      </div>
      <p class="summary-text">${nov.novelty_summary || ""}</p>
      ${nov.differentiators?.length ? `<div class="modal-section-label">Differentiators</div><ul class="bullet-list">${nov.differentiators.map(d=>`<li>${d}</li>`).join("")}</ul>` : ""}
      ${nov.prior_art_conflicts?.length ? `<div class="modal-section-label">Prior Art Conflicts</div><ul class="bullet-list conflict">${nov.prior_art_conflicts.map(c=>`<li>${c}</li>`).join("")}</ul>` : ""}
    </div>`;

  // Patents
  const patentItems = (pat.similar_patents || []).map(p => {
    const url = p.url || `https://patents.google.com/?q=${encodeURIComponent(p.title||"")}`;
    const isReal = p.source === "USPTO";
    return `<a class="list-item patent-link" href="${url}" target="_blank" rel="noopener noreferrer">
      <div class="list-item-header">
        <span class="title">${p.title||"Untitled"}</span>
        <div class="patent-badges">
          ${badge(p.relevance, badgeClass(p.relevance))}
          <span class="patent-source-badge ${isReal?"real":"ai"}">${isReal?"USPTO ↗":"AI Generated"}</span>
        </div>
      </div>
      <div class="meta">${p.patent_id||"—"} · ${p.year||"N/A"}</div>
      ${p.conflict_reason?`<div class="patent-conflict">${p.conflict_reason}</div>`:""}
    </a>`;
  }).join("");
  const patHTML = `
    <div class="modal-card">
      <div class="modal-card-title">Patent Search</div>
      <div class="modal-kv-grid">
        ${mkv("Freedom to Operate", pat.freedom_to_operate)} ${mkv("White Space", pat.white_space)}
      </div>
      ${pat.ipc_classes?.length ? `<div class="modal-section-label">IPC Classes</div><div class="tag-row">${pat.ipc_classes.map(pill).join("")}</div>` : ""}
      ${patentItems ? `<div class="modal-section-label">Similar / Conflicting Patents</div><div class="list-items">${patentItems}</div>` : ""}
    </div>`;

  // Research
  const papers = (res.papers||[]).map(p=>`
    <div class="list-item">
      <div class="title">${p.title||"Untitled"}</div>
      <div class="meta">${p.year||"N/A"}</div>
    </div>`).join("");
  const resHTML = `
    <div class="modal-card">
      <div class="modal-card-title">Research Landscape</div>
      <div class="modal-kv-grid">${mkv("Maturity", res.research_maturity, true)} ${mkv("Research Gap", res.research_gap)}</div>
      <p class="summary-text">${res.summary||""}</p>
      ${res.key_themes?.length ? `<div class="modal-section-label">Key Themes</div><div class="tag-row">${res.key_themes.map(pill).join("")}</div>` : ""}
      ${papers ? `<div class="modal-section-label">Related Papers</div><div class="list-items">${papers}</div>` : ""}
    </div>`;

  // Patent Draft
  const draftClaims = (draft.claims||[]).map((c,i)=>`
    <div class="claim-row"><span class="claim-num">${i+1}</span><span class="claim-text">${c}</span></div>`).join("");
  const draftHTML = `
    <div class="modal-card">
      <div class="modal-card-title">Patent Draft</div>
      <div class="draft-title">${draft.title||""}</div>
      <div class="draft-field">📋 ${draft.technical_field||""}</div>
      <div class="draft-section-label">Abstract</div>
      <div class="draft-abstract">${draft.abstract||""}</div>
      <div class="draft-section-label">Background</div>
      <p class="summary-text">${draft.background||""}</p>
      <div class="draft-section-label">Summary</div>
      <p class="summary-text">${draft.summary||""}</p>
      <div class="draft-section-label">Detailed Description</div>
      <p class="summary-text">${draft.detailed_description||""}</p>
      ${draftClaims ? `<div class="claims-label">Claims</div><div class="claims-list">${draftClaims}</div>` : ""}
      ${draft.advantages?.length ? `<div class="modal-section-label">Advantages</div><ul class="bullet-list">${draft.advantages.map(a=>`<li>${a}</li>`).join("")}</ul>` : ""}
    </div>`;

  // Claim Analysis
  const claimRows = claims.map(c => {
    const issues = (c.issues||[]).filter(Boolean).map(i=>`<li>${i}</li>`).join("");
    return `<div class="claim-analysis-row">
      <div class="claim-analysis-header">
        <div class="ca-left"><span class="claim-num">${c.claim_number}</span><span class="ca-type">${c.type||"Claim"}</span></div>
        <div class="ca-right">
          ${badge(c.strength, badgeClass(c.strength))}
          <div class="ca-score-bar"><div class="ca-score-fill" style="width:${c.score||0}%;background:${sc(c.score||0)}"></div></div>
          <span class="ca-score-num" style="color:${sc(c.score||0)}">${c.score||0}</span>
        </div>
      </div>
      <div class="claim-text-small">${c.claim_text||""}</div>
      ${issues?`<ul class="bullet-list conflict" style="margin-top:6px">${issues}</ul>`:""}
      ${c.suggestion?`<div class="ca-suggestion">💡 ${c.suggestion}</div>`:""}
    </div>`;
  }).join("");
  const claimsHTML = claimRows ? `
    <div class="modal-card">
      <div class="modal-card-title">Claim Analysis</div>
      <div class="claims-analysis-list">${claimRows}</div>
    </div>` : "";

  // Executive report
  const strengths = (rep.top_strengths||[]).map(s=>`<li>${s}</li>`).join("");
  const risks = (rep.top_risks||[]).map(r=>`<li>${r}</li>`).join("");
  const steps = (rep.next_steps||[]).map((s,i)=>`<div class="next-step"><span class="step-num">${i+1}</span>${s}</div>`).join("");
  const repHTML = `
    <div class="modal-card">
      <div class="modal-card-title">Executive Report</div>
      <div class="report-grid">
        <div class="report-col"><div class="section-label">Strengths</div><ul class="bullet-list success">${strengths}</ul></div>
        <div class="report-col"><div class="section-label">Risks</div><ul class="bullet-list conflict">${risks}</ul></div>
        <div class="report-col">
          <div class="section-label">Timeline & Readiness</div>
          <div class="kv-list">
            ${mkv("Time to Patent", rep.time_to_patent)}
            ${mkv("Investment Readiness", rep.investment_readiness, true)}
          </div>
        </div>
      </div>
      ${steps?`<div class="section-label" style="margin-top:18px">Next Steps</div><div class="next-steps">${steps}</div>`:""}
    </div>`;

  return banner + innHTML + novHTML + patHTML + resHTML + draftHTML + claimsHTML + repHTML;
}

function modalScorePill(label, score) {
  if (score == null) return "";
  const c = score >= 75 ? "var(--accent-2)" : score >= 50 ? "#ffb85c" : "#ff8a8a";
  return `<div class="modal-score-pill"><div class="modal-score-val" style="color:${c}">${score}</div><div class="modal-score-label">${label}</div></div>`;
}

// kv helper for modal (same as kv but always renders)
function mkv(k, v, isBadge = false) {
  if (!v) return "";
  return `<div class="kv-row"><span class="k">${k}</span><span class="v">${isBadge ? badge(v) : v}</span></div>`;
}

/* ─── Init ──────────────────────────────────────────────── */
loadCorpusSize();
checkOllamaStatus();
