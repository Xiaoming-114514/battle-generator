// Battle Generator - Frontend

let sessionId = null;
let lastNarrative = null;  // 缓存最近一次生成的叙述数据
let lastStructured = null; // 缓存结构化档案

// ===== Helpers =====

function el(id) { return document.getElementById(id); }

function appendMsg(role, text, extraClass) {
  const log = el("chat-log");
  const div = document.createElement("div");
  div.className = `msg ${role}` + (extraClass ? ` ${extraClass}` : "");
  div.innerHTML = `<div class="role">${{
    system: "战役顾问",
    user: "你",
    info: "系统",
  }[role] || role}</div><div>${text}</div>`;
  log.appendChild(div);
  log.scrollTop = log.scrollHeight;
}

function setLoading(btn, loading) {
  if (loading) {
    btn.setAttribute("data-original", btn.textContent);
    btn.disabled = true;
    btn.innerHTML = `<span class="spinner"></span> 处理中…`;
  } else {
    btn.disabled = false;
    btn.textContent = btn.getAttribute("data-original") || btn.textContent;
  }
}

async function api(path, body) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "请求失败");
  }
  return res.json();
}

function scrollTo(id) {
  el(id).scrollIntoView({ behavior: "smooth" });
}

function setProgressStep(stepNum, state) {
  // state: "active" | "done" | ""
  const step = el("step-" + stepNum);
  if (!step) return;
  step.classList.remove("active", "done");
  if (state) step.classList.add(state);
}

// ===== Stage 1: Start =====

async function startCampaign() {
  const input = el("initial-input").value.trim();
  if (!input) return alert("请先输入你的战役初始设定。");

  const btn = el("btn-start");
  setLoading(btn, true);

  try {
    const data = await api("/api/session/start", { user_input: input });
    sessionId = data.session_id;

    el("stage").style.display = "block";
    el("initial-input").parentElement.style.display = "none";
    el("btn-start").parentElement.style.display = "none";

    appendMsg("user", input);
    appendMsg("info", "战役顾问已就位，正在分析你的设定…");

    if (!data.done) {
      el("question-area").style.display = "block";
      appendMsg("system", data.question);
      el("summary-bar").style.display = "block";
      el("summary-bar").textContent = data.summary;
    }

    el("answer-input").focus();
    scrollTo("question-card");
  } catch (e) {
    alert("启动失败：" + e.message);
  } finally {
    setLoading(btn, false);
  }
}

// ===== Stage 2: Q&A =====

el_ready(() => {
  const inp = document.getElementById("answer-input");
  if (inp) {
    inp.addEventListener("keydown", function(e) {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        submitAnswer();
      }
    });
  }
});

function el_ready(fn) {
  if (document.readyState !== "loading") fn();
  else document.addEventListener("DOMContentLoaded", fn);
}

async function submitAnswer() {
  const input = el("answer-input");
  const answer = input.value.trim();
  if (!answer) return;

  const btn = el("btn-answer");
  setLoading(btn, true);

  try {
    appendMsg("user", answer);
    input.value = "";
    input.style.height = "";

    const data = await api(`/api/session/${sessionId}/answer`, { answer });

    if (data.done) {
      appendMsg("info", "提问阶段已完成！现在可以进入联网调研。");
      el("summary-bar").textContent = data.summary;
      el("question-area").style.display = "none";
      el("research-area").style.display = "block";
    } else {
      appendMsg("system", data.question);
      el("summary-bar").textContent = data.summary;
    }

    input.focus();
  } catch (e) {
    alert("回答提交失败：" + e.message);
  } finally {
    setLoading(btn, false);
  }
}

// ===== Stage 3: Research =====

async function doResearch() {
  const btn = el("btn-research");
  setLoading(btn, true);

  try {
    appendMsg("info", "正在联网搜索相关历史资料…");
    const data = await api(`/api/session/${sessionId}/research`, {});

    appendMsg("info", `调研完成，共检索 ${data.queries} 个主题，找到 ${data.total_results} 条参考资料。`);

    const researchCard = el("research-card");
    researchCard.style.display = "block";
    const container = el("research-results");
    container.innerHTML = "";

    for (const batch of data.results) {
      const heading = document.createElement("p");
      heading.style.cssText = "font-size:13px;font-weight:500;color:#5f5e5a;margin:12px 0 6px;";
      heading.textContent = `搜索: ${batch.query}`;
      container.appendChild(heading);

      for (const r of batch.results) {
        const item = document.createElement("div");
        item.className = "research-item";
        item.innerHTML = `<a href="${r.url}" target="_blank">${r.title}</a><div class="snippet">${r.content}</div>`;
        container.appendChild(item);
      }
    }

    scrollTo("research-card");
  } catch (e) {
    alert("调研失败：" + e.message);
  } finally {
    setLoading(btn, false);
  }
}

// ===== Stage 4: Validation =====

function goToValidation() {
  const card = el("validation-card");
  card.style.display = "block";
  scrollTo("validation-card");
  el("outcome-input").focus();
}

async function doValidate() {
  const outcome = el("outcome-input").value.trim();
  if (!outcome) return alert("请输入你期望的战役结果。");

  const btn = el("btn-validate");
  setLoading(btn, true);

  try {
    const data = await api(`/api/session/${sessionId}/validate`, {
      expected_outcome: outcome,
    });

    const resultDiv = el("validation-result");
    const fixArea = el("fix-area");

    if (data.passed) {
      resultDiv.innerHTML = `
        <div class="validation-passed">
          <h3>验证通过</h3>
          <p style="font-size:13px;color:#3B6D11;">战役结果符合战争逻辑，可以进入生成阶段。</p>
        </div>`;
      fixArea.style.display = "none";

      const genCard = el("generate-card");
      genCard.style.display = "block";
      scrollTo("generate-card");
    } else {
      resultDiv.innerHTML = `
        <div class="validation-issues">
          <h3>存在合理性质疑</h3>
          <ul>${data.issues.map(i => `<li>${i}</li>`).join("")}</ul>
          <p style="font-size:13px;color:#791f1f;margin-top:8px;font-weight:500;">建议补充以下细节使结果更合理：</p>
          <ol style="margin-left:16px;">${data.suggestions.map(s => `<li style="font-size:13px;color:#791f1f;margin:4px 0;">${s}</li>`).join("")}</ol>
        </div>`;
      fixArea.style.display = "block";
      el("fix-input").focus();
    }
  } catch (e) {
    alert("验证失败：" + e.message);
  } finally {
    setLoading(btn, false);
  }
}

async function doFix() {
  const fix = el("fix-input").value.trim();
  if (!fix) return alert("请输入补充细节。");

  const btn = el("btn-fix");
  setLoading(btn, true);

  try {
    const data = await api(`/api/session/${sessionId}/fix`, { answer: fix });
    el("fix-input").value = "";

    const resultDiv = el("validation-result");

    if (data.passed) {
      resultDiv.innerHTML = `
        <div class="validation-passed">
          <h3>补充后验证通过</h3>
          <p style="font-size:13px;color:#3B6D11;">你补充的细节使战役结果合理化了，可以进入生成阶段。</p>
        </div>`;
      el("fix-area").style.display = "none";

      const genCard = el("generate-card");
      genCard.style.display = "block";
      scrollTo("generate-card");
    } else {
      resultDiv.innerHTML = `
        <div class="validation-issues">
          <h3>仍有合理性质疑</h3>
          <ul>${data.issues.map(i => `<li>${i}</li>`).join("")}</ul>
          <p style="font-size:13px;color:#791f1f;margin-top:8px;font-weight:500;">可继续补充细节：</p>
          <ol style="margin-left:16px;">${data.suggestions.map(s => `<li style="font-size:13px;color:#791f1f;margin:4px 0;">${s}</li>`).join("")}</ol>
        </div>`;
      el("fix-input").focus();
    }
  } catch (e) {
    alert("重新验证失败：" + e.message);
  } finally {
    setLoading(btn, false);
  }
}

function doForceGenerate() {
  const genCard = el("generate-card");
  genCard.style.display = "block";
  el("validation-result").innerHTML = `
    <div style="background:#FAEEDA;border:1px solid #EF9F27;border-radius:8px;padding:16px;margin-bottom:12px;">
      <h3 style="color:#854F0B;margin-top:0;">已忽略验证警告</h3>
      <p style="font-size:13px;color:#854F0B;">将按照你指定的结果生成战役（合理性未经验证）。</p>
    </div>`;
  el("fix-area").style.display = "none";
  scrollTo("generate-card");
}

// ===== Stage 5: Generate =====

async function doGenerate() {
  const btn = el("btn-generate");
  setLoading(btn, true);

  // 显示进度
  el("gen-progress").style.display = "block";
  setProgressStep(1, "active");

  try {
    const data = await api(`/api/session/${sessionId}/generate`, {});

    // 更新进度（实际上后端是一次性返回的，这里模拟完成状态）
    setProgressStep(1, "done");
    setProgressStep(2, "done");
    setProgressStep(3, "done");
    setProgressStep(4, "done");

    lastStructured = data.structured;
    lastNarrative = data.narrative;

    el("output-area").style.display = "block";

    renderStructured(data.structured);
    renderNarrative(data.narrative);

    btn.textContent = "已生成";
    btn.disabled = true;

    // 隐藏进度条，延迟让其显示完成状态
    setTimeout(() => {
      el("gen-progress").style.display = "none";
    }, 2000);

    scrollTo("output-area");
  } catch (e) {
    alert("生成失败：" + e.message);
    el("gen-progress").style.display = "none";
    setProgressStep(1, "");
    setProgressStep(2, "");
    setProgressStep(3, "");
    setProgressStep(4, "");
  } finally {
    if (!btn.disabled) setLoading(btn, false);
  }
}

// ===== Render: Structured =====

function renderStructured(data) {
  const container = el("structured-output");
  const m = data.meta || {};
  const factions = data.factions || [];
  const timeline = data.timeline || [];

  let html = "";

  // Meta
  html += `<div style="margin-bottom:16px;">`;
  html += `<h3>${m.name || "未命名战役"}</h3>`;
  html += `<p style="font-size:13px;color:#888780;">`;
  const metaParts = [];
  if (m.era) metaParts.push(m.era);
  if (m.location) metaParts.push(m.location);
  if (m.duration) metaParts.push(m.duration);
  if (m.date_range) metaParts.push(m.date_range);
  if (m.weather) metaParts.push("天气：" + m.weather);
  html += metaParts.join(" · ");
  html += `</p></div>`;

  // Factions
  if (factions.length) {
    html += `<h3>参战方</h3>`;
    html += `<table><thead><tr><th>势力</th><th>指挥官</th><th>兵力</th><th>兵种构成</th><th>目标</th><th>补给</th><th>士气</th><th>结果</th></tr></thead><tbody>`;
    for (const f of factions) {
      html += `<tr>`;
      html += `<td><strong>${f.name || ""}</strong></td>`;
      html += `<td>${f.commander || ""}</td>`;
      html += `<td>${f.strength || ""}</td>`;
      html += `<td style="font-size:12px;">${f.composition || ""}</td>`;
      html += `<td>${f.objective || ""}</td>`;
      html += `<td>${f.supply_status || ""}</td>`;
      html += `<td>${f.morale || ""}</td>`;
      html += `<td>${f.outcome || ""}</td>`;
      html += `</tr>`;
    }
    html += `</tbody></table>`;

    // Secondary commanders
    for (const f of factions) {
      if (f.secondaries && f.secondaries.length) {
        html += `<p style="font-size:12px;color:#888780;margin:4px 0;">${f.name} 麾下：${f.secondaries.join("；")}</p>`;
      }
    }
  }

  // Terrain
  if (data.terrain) {
    html += `<h3>地形</h3><p style="font-size:14px;">${data.terrain}</p>`;
  }

  // Timeline
  if (timeline.length) {
    html += `<h3>逐日时间线</h3>`;
    for (const day of timeline) {
      html += `<div class="timeline-day">`;
      html += `<div class="timeline-day-header">${day.day || ""}`;
      if (day.date) html += ` <span style="font-size:12px;color:#888780;font-weight:400;">${day.date}</span>`;
      html += `</div>`;
      if (day.summary) {
        html += `<div class="timeline-day-summary">${day.summary}</div>`;
      }
      if (day.engagements && day.engagements.length) {
        for (const eng of day.engagements) {
          html += `<div class="engagement-item">`;
          html += `<span class="eng-name">${eng.name || "交战"}</span>`;
          html += ` <span class="eng-meta">${eng.time || ""} · ${eng.location || ""} · ${eng.attacker || ""} → ${eng.defender || ""}</span>`;
          if (eng.action) html += `<div style="margin-top:2px;">${eng.action}</div>`;
          if (eng.outcome) html += `<div style="font-size:12px;color:#5f5e5a;">结果：${eng.outcome}</div>`;
          html += `</div>`;
        }
      }
      if (day.end_of_day) {
        html += `<div style="font-size:12px;color:#5f5e5a;margin-top:6px;padding-top:6px;border-top:1px dashed #e8e6df;">日终态势：${day.end_of_day}</div>`;
      }
      html += `</div>`;
    }
  }

  // Analysis
  if (data.decisive_factor) {
    html += `<h3>决定性因素</h3><p style="font-size:14px;">${data.decisive_factor}</p>`;
  }
  if (data.casualties) {
    html += `<h3>伤亡</h3><p style="font-size:14px;">${data.casualties}</p>`;
  }
  if (data.consequences) {
    html += `<h3>后果与影响</h3><p style="font-size:14px;">${data.consequences}</p>`;
  }

  container.innerHTML = html;
}

// ===== Render: Narrative =====

function renderNarrative(narrative) {
  const container = el("narrative-output");

  if (typeof narrative === "string") {
    // 兼容旧格式
    container.innerHTML = `<div class="narrative-section"><div class="section-text">${escapeHtml(narrative)}</div></div>`;
    return;
  }

  // 新格式: {title, sections[], assessment, word_count, section_count}
  let html = "";

  // Title
  html += `<div class="narrative-title">${escapeHtml(narrative.title || "战役纪事")}</div>`;
  const metaParts = [];
  if (narrative.section_count) metaParts.push(`${narrative.section_count} 个章节`);
  if (narrative.word_count) metaParts.push(`约 ${narrative.word_count} 字`);
  if (metaParts.length) {
    html += `<div class="narrative-meta">${metaParts.join(" · ")}</div>`;
  }

  // Sections
  if (narrative.sections && narrative.sections.length) {
    for (let i = 0; i < narrative.sections.length; i++) {
      const sec = narrative.sections[i];
      html += `<div class="narrative-section" id="sec-${i}">`;
      html += `<h3>${escapeHtml(sec.title || "")}</h3>`;
      html += `<div class="section-text">${escapeHtml(sec.content || "")}</div>`;
      html += `<div class="section-actions">`;
      html += `<button onclick="expandSection(${i})">扩写本节</button>`;
      html += `</div>`;
      html += `</div>`;
    }
  }

  // Assessment
  if (narrative.assessment) {
    html += `<div class="narrative-assessment">`;
    html += `<h3>史家评述</h3>`;
    html += `<div class="assessment-text">${escapeHtml(narrative.assessment)}</div>`;
    html += `</div>`;
  }

  container.innerHTML = html;
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

// ===== Expand =====

async function expandSection(sectionIndex) {
  if (!lastNarrative || !lastNarrative.sections) return;
  const sec = lastNarrative.sections[sectionIndex];
  if (!sec) return;

  const direction = prompt(
    "请指定扩写方向：",
    "详写本节的战术细节、指挥决策与战斗过程"
  );
  if (!direction) return;

  const secDiv = el("sec-" + sectionIndex);
  if (!secDiv) return;

  // 显示 loading
  const actions = secDiv.querySelector(".section-actions");
  const origHtml = actions.innerHTML;
  actions.innerHTML = `<span style="font-size:12px;color:#534ab7;"><span class="spinner"></span> 扩写中…</span>`;

  try {
    const data = await api(`/api/session/${sessionId}/expand`, {
      paragraph: sec.content,
      direction: direction,
    });

    const resultDiv = document.createElement("div");
    resultDiv.className = "expand-result";
    resultDiv.innerHTML = escapeHtml(data.expanded);
    secDiv.querySelector(".section-text").insertAdjacentElement("afterend", resultDiv);

    actions.innerHTML = `<span style="font-size:12px;color:#3b6d11;">已扩写</span>`;
  } catch (e) {
    alert("扩写失败：" + e.message);
    actions.innerHTML = origHtml;
  }
}

// ===== Download =====

function downloadNarrative() {
  if (!lastNarrative) return alert("尚未生成叙述。");

  let text = `${lastNarrative.title || "战役纪事"}\n\n`;
  if (lastNarrative.sections) {
    for (const sec of lastNarrative.sections) {
      text += `## ${sec.title}\n\n${sec.content}\n\n`;
    }
  }
  if (lastNarrative.assessment) {
    text += `## 史家评述\n\n${lastNarrative.assessment}\n`;
  }

  downloadFile(text, "战役纪事.txt", "text/plain;charset=utf-8");
}

function downloadJSON() {
  if (!lastStructured) return alert("尚未生成档案。");
  const text = JSON.stringify(lastStructured, null, 2);
  downloadFile(text, "战役档案.json", "application/json;charset=utf-8");
}

function downloadFile(content, filename, mime) {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

// ===== Tab Switch =====

function switchTab(tabId, btn) {
  document.querySelectorAll(".result-tab").forEach(t => t.classList.remove("active"));
  document.querySelectorAll(".result-panel").forEach(p => p.classList.remove("active"));
  btn.classList.add("active");
  el(tabId).classList.add("active");
}
