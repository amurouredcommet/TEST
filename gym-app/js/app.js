/* ===================== ジムトレ効率化 - アプリ本体 ===================== */

const DB_KEY = "gymapp_v1";

function loadDB() {
  try {
    const raw = localStorage.getItem(DB_KEY);
    if (!raw) throw new Error("empty");
    const db = JSON.parse(raw);
    db.customExercises = db.customExercises || [];
    db.history = db.history || [];
    db.active = db.active || null;
    return db;
  } catch (e) {
    return { customExercises: [], history: [], active: null };
  }
}

function saveDB() {
  localStorage.setItem(DB_KEY, JSON.stringify(db));
}

let db = loadDB();

/* ---------- helpers ---------- */

function uid() {
  return Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
}

function getAllExercises() {
  return PRESET_EXERCISES.concat(db.customExercises);
}

function findExercise(id) {
  return getAllExercises().find((e) => e.id === id);
}

function dateKey(d) {
  const dt = new Date(d);
  return `${dt.getFullYear()}-${dt.getMonth() + 1}-${dt.getDate()}`;
}

function fmtDate(d) {
  const dt = new Date(d);
  return `${dt.getMonth() + 1}/${dt.getDate()} (${"日月火水木金土"[dt.getDay()]})`;
}

function fmtClock(totalSec) {
  const h = Math.floor(totalSec / 3600);
  const m = Math.floor((totalSec % 3600) / 60);
  const s = Math.floor(totalSec % 60);
  const mm = String(m).padStart(2, "0");
  const ss = String(s).padStart(2, "0");
  return h > 0 ? `${h}:${mm}:${ss}` : `${mm}:${ss}`;
}

function e1rm(weight, reps) {
  if (!weight || !reps) return 0;
  return weight * (1 + reps / 30);
}

let toastTimer = null;
function toast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  requestAnimationFrame(() => el.classList.add("show"));
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    el.classList.remove("show");
    setTimeout(() => el.classList.add("hidden"), 200);
  }, 1800);
}

/* ---------- navigation ---------- */

function showScreen(name) {
  document.querySelectorAll(".screen").forEach((s) => s.classList.remove("active"));
  document.getElementById(`screen-${name}`).classList.add("active");
  document.querySelectorAll(".tab-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.screen === name);
  });
  if (name === "home") renderHome();
  if (name === "workout") renderWorkout();
  if (name === "history") renderHistory();
  if (name === "stats") renderStats();
  if (name === "library") renderLibrary();
}

document.getElementById("tabbar").addEventListener("click", (e) => {
  const btn = e.target.closest(".tab-btn");
  if (!btn) return;
  showScreen(btn.dataset.screen);
});

/* ===================== HOME ===================== */

function computeStreak() {
  const keys = new Set(db.history.map((h) => dateKey(h.date)));
  let cursor = new Date();
  if (!keys.has(dateKey(cursor))) {
    cursor.setDate(cursor.getDate() - 1);
    if (!keys.has(dateKey(cursor))) return 0;
  }
  let streak = 0;
  while (keys.has(dateKey(cursor))) {
    streak++;
    cursor.setDate(cursor.getDate() - 1);
  }
  return streak;
}

function historyInLastDays(days) {
  const cutoff = Date.now() - days * 86400000;
  return db.history.filter((h) => new Date(h.date).getTime() >= cutoff);
}

function entryVolume(entry) {
  return entry.sets.filter((s) => s.done).reduce((sum, s) => sum + s.weight * s.reps, 0);
}

function workoutVolume(w) {
  return w.entries.reduce((sum, en) => sum + entryVolume(en), 0);
}

function renderHome() {
  document.getElementById("streakDays").textContent = computeStreak();
  const weekWorkouts = historyInLastDays(7);
  document.getElementById("weekCount").textContent = weekWorkouts.length;
  const vol = weekWorkouts.reduce((s, w) => s + workoutVolume(w), 0);
  document.getElementById("weekVolume").textContent = Math.round(vol).toLocaleString();

  const grid = document.getElementById("templateGrid");
  grid.innerHTML = "";
  WORKOUT_TEMPLATES.forEach((t) => {
    const btn = document.createElement("button");
    btn.className = "template-card";
    btn.innerHTML = `<span class="tpl-icon">${t.icon}</span><span>${t.name}</span>`;
    btn.addEventListener("click", () => startWorkoutFromTemplate(t));
    grid.appendChild(btn);
  });

  const recent = document.getElementById("recentList");
  recent.innerHTML = "";
  if (db.history.length === 0) {
    recent.innerHTML = `<div class="empty-state small">まだ記録がありません。テンプレートから始めましょう。</div>`;
  } else {
    db.history.slice(0, 5).forEach((w) => recent.appendChild(historyCard(w)));
  }
}

function startWorkoutFromTemplate(template) {
  if (db.active && db.active.entries.length > 0) {
    if (!confirm("進行中のワークアウトがあります。破棄して新しく始めますか？")) return;
  }
  db.active = { startedAt: Date.now(), title: template.name, entries: [] };
  saveDB();
  showScreen("workout");
  openPicker(template.parts, (ex) => addExerciseToActive(ex));
}

/* ===================== WORKOUT ===================== */

function addExerciseToActive(ex) {
  if (db.active.entries.some((en) => en.exerciseId === ex.id)) {
    toast(`${ex.name} は既に追加されています`);
    return;
  }
  const suggestion = suggestFirstSet(ex.id);
  db.active.entries.push({
    exerciseId: ex.id,
    exerciseName: ex.name,
    restSec: ex.restSec,
    sets: [{ weight: suggestion.weight, reps: "", done: false }],
  });
  saveDB();
  renderWorkout();
}

function getLastEntryFor(exerciseId) {
  for (const w of db.history) {
    const en = w.entries.find((e) => e.exerciseId === exerciseId);
    if (en) return en;
  }
  return null;
}

function suggestFirstSet(exerciseId) {
  const last = getLastEntryFor(exerciseId);
  if (!last || last.sets.length === 0) return { weight: "", note: "初回の記録です" };
  const lastSet = last.sets.filter((s) => s.done).slice(-1)[0];
  if (!lastSet) return { weight: "", note: "初回の記録です" };
  const ex = findExercise(exerciseId);
  const step = ex && ex.compound ? 2.5 : 1.25;
  let weight = lastSet.weight;
  let note = `前回: ${lastSet.weight}kg × ${lastSet.reps}回`;
  if (lastSet.reps >= 12) {
    weight = Math.round((lastSet.weight + step) * 100) / 100;
    note += ` → ${step}kg増を目安に`;
  } else if (lastSet.reps < 6) {
    weight = Math.max(0, Math.round((lastSet.weight - step) * 100) / 100);
    note += ` → 少し軽めに調整`;
  } else {
    note += ` → 同重量でもう1repを目指そう`;
  }
  return { weight, note };
}

function nextSetSuggestion(entry, justDoneSet) {
  const ex = findExercise(entry.exerciseId);
  const step = ex && ex.compound ? 2.5 : 1.25;
  if (justDoneSet.reps >= 12) return Math.round((justDoneSet.weight + step) * 100) / 100;
  return justDoneSet.weight;
}

let workoutTickHandle = null;

function renderWorkout() {
  const empty = document.getElementById("workoutEmpty");
  const active = document.getElementById("workoutActive");

  if (!db.active) {
    empty.classList.remove("hidden");
    active.classList.add("hidden");
    return;
  }
  empty.classList.add("hidden");
  active.classList.remove("hidden");

  const titleInput = document.getElementById("workoutTitle");
  if (document.activeElement !== titleInput) titleInput.value = db.active.title || "";

  updateWorkoutTimer();
  clearInterval(workoutTickHandle);
  workoutTickHandle = setInterval(updateWorkoutTimer, 1000);

  const list = document.getElementById("exerciseList");
  list.innerHTML = "";
  db.active.entries.forEach((entry, entryIdx) => {
    list.appendChild(renderExerciseCard(entry, entryIdx));
  });
}

function updateWorkoutTimer() {
  if (!db.active) return;
  const sec = Math.floor((Date.now() - db.active.startedAt) / 1000);
  const el = document.getElementById("workoutTimer");
  if (el) el.textContent = fmtClock(sec);
}

function renderExerciseCard(entry, entryIdx) {
  const card = document.createElement("div");
  card.className = "exercise-card";

  const header = document.createElement("div");
  header.className = "exercise-card-header";
  const restLabel = entry.restSec > 0 ? `休憩 ${entry.restSec}秒` : "休憩なし";
  header.innerHTML = `
    <div>
      <div class="exercise-name">${entry.exerciseName}</div>
      <div class="exercise-meta">${restLabel}</div>
    </div>
    <button class="icon-btn danger-text" title="種目を削除">✕</button>
  `;
  header.querySelector("button").addEventListener("click", () => {
    if (entry.sets.some((s) => s.done) && !confirm("この種目の記録を削除しますか？")) return;
    db.active.entries.splice(entryIdx, 1);
    saveDB();
    renderWorkout();
  });
  card.appendChild(header);

  const setsWrap = document.createElement("div");
  setsWrap.className = "sets-wrap";
  const headRow = document.createElement("div");
  headRow.className = "set-row set-row-head";
  headRow.innerHTML = `<span>セット</span><span>重量(kg)</span><span>回数</span><span></span>`;
  setsWrap.appendChild(headRow);

  entry.sets.forEach((set, setIdx) => {
    setsWrap.appendChild(renderSetRow(entry, entryIdx, set, setIdx));
  });
  card.appendChild(setsWrap);

  const addSetBtn = document.createElement("button");
  addSetBtn.className = "btn ghost small";
  addSetBtn.textContent = "＋ セット追加";
  addSetBtn.addEventListener("click", () => {
    const lastSet = entry.sets[entry.sets.length - 1];
    entry.sets.push({ weight: lastSet ? lastSet.weight : "", reps: "", done: false });
    saveDB();
    renderWorkout();
  });
  card.appendChild(addSetBtn);

  return card;
}

function renderSetRow(entry, entryIdx, set, setIdx) {
  const row = document.createElement("div");
  row.className = "set-row" + (set.done ? " done" : "");

  const numSpan = document.createElement("span");
  numSpan.className = "set-num";
  numSpan.textContent = setIdx + 1;
  row.appendChild(numSpan);

  const weightInput = document.createElement("input");
  weightInput.type = "number";
  weightInput.inputMode = "decimal";
  weightInput.step = "0.5";
  weightInput.placeholder = "0";
  weightInput.value = set.weight;
  weightInput.disabled = set.done;
  weightInput.addEventListener("input", () => {
    set.weight = weightInput.value === "" ? "" : parseFloat(weightInput.value);
    saveDB();
  });
  row.appendChild(weightInput);

  const repsInput = document.createElement("input");
  repsInput.type = "number";
  repsInput.inputMode = "numeric";
  repsInput.step = "1";
  repsInput.placeholder = "0";
  repsInput.value = set.reps;
  repsInput.disabled = set.done;
  repsInput.addEventListener("input", () => {
    set.reps = repsInput.value === "" ? "" : parseInt(repsInput.value, 10);
    saveDB();
  });
  row.appendChild(repsInput);

  const actionSpan = document.createElement("span");
  if (set.done) {
    actionSpan.innerHTML = `<span class="check-badge">✓</span>`;
  } else {
    const doneBtn = document.createElement("button");
    doneBtn.className = "btn primary tiny";
    doneBtn.textContent = "完了";
    doneBtn.addEventListener("click", () => completeSet(entry, entryIdx, setIdx));
    actionSpan.appendChild(doneBtn);

    if (entry.sets.length > 1) {
      const delBtn = document.createElement("button");
      delBtn.className = "icon-btn tiny";
      delBtn.textContent = "✕";
      delBtn.addEventListener("click", () => {
        entry.sets.splice(setIdx, 1);
        saveDB();
        renderWorkout();
      });
      actionSpan.appendChild(delBtn);
    }
  }
  row.appendChild(actionSpan);

  return row;
}

function completeSet(entry, entryIdx, setIdx) {
  const set = entry.sets[setIdx];
  if (set.weight === "" || set.reps === "" || isNaN(set.weight) || isNaN(set.reps)) {
    toast("重量と回数を入力してください");
    return;
  }
  set.done = true;
  saveDB();

  const isLastSetOfEntry = setIdx === entry.sets.length - 1;
  if (isLastSetOfEntry) {
    const nextWeight = nextSetSuggestion(entry, set);
    entry.sets.push({ weight: nextWeight, reps: "", done: false });
    saveDB();
  }
  renderWorkout();

  if (entry.restSec > 0) {
    startRestTimer(entry.restSec);
  }
}

document.getElementById("workoutTitle").addEventListener("input", (e) => {
  if (db.active) {
    db.active.title = e.target.value;
    saveDB();
  }
});

document.getElementById("startBlankBtn").addEventListener("click", () => {
  db.active = { startedAt: Date.now(), title: "ワークアウト", entries: [] };
  saveDB();
  renderWorkout();
  openPicker(null, (ex) => addExerciseToActive(ex));
});

document.getElementById("addExerciseBtn").addEventListener("click", () => {
  openPicker(null, (ex) => addExerciseToActive(ex));
});

document.getElementById("cancelWorkoutBtn").addEventListener("click", () => {
  if (!confirm("このワークアウトを破棄しますか？記録は保存されません。")) return;
  db.active = null;
  saveDB();
  clearInterval(workoutTickHandle);
  showScreen("home");
});

document.getElementById("finishWorkoutBtn").addEventListener("click", () => {
  if (!db.active) return;
  const entries = db.active.entries
    .map((en) => ({ ...en, sets: en.sets.filter((s) => s.done) }))
    .filter((en) => en.sets.length > 0);

  if (entries.length === 0) {
    toast("完了したセットがありません");
    return;
  }

  const durationSec = Math.floor((Date.now() - db.active.startedAt) / 1000);
  db.history.unshift({
    id: uid(),
    date: new Date().toISOString(),
    title: db.active.title || "ワークアウト",
    durationSec,
    entries,
  });
  db.active = null;
  saveDB();
  clearInterval(workoutTickHandle);
  toast("ワークアウトを保存しました！お疲れ様でした 💪");
  showScreen("home");
});

/* ===================== EXERCISE PICKER MODAL ===================== */

let pickerCallback = null;
let pickerActivePart = null;

function openPicker(parts, onSelect) {
  pickerCallback = onSelect;
  pickerActivePart = parts && parts.length === 1 ? parts[0] : null;
  document.getElementById("pickerSearch").value = "";
  renderPickerPartFilter(parts);
  renderPickerList("", parts);
  document.getElementById("pickerModal").classList.remove("hidden");
}

function renderPickerPartFilter(allowedParts) {
  const wrap = document.getElementById("pickerPartFilter");
  wrap.innerHTML = "";
  const parts = allowedParts && allowedParts.length ? allowedParts : PARTS;
  const allChip = document.createElement("button");
  allChip.className = "chip" + (pickerActivePart === null ? " active" : "");
  allChip.textContent = "すべて";
  allChip.addEventListener("click", () => {
    pickerActivePart = null;
    renderPickerPartFilter(allowedParts);
    renderPickerList(document.getElementById("pickerSearch").value, allowedParts);
  });
  wrap.appendChild(allChip);
  parts.forEach((p) => {
    const chip = document.createElement("button");
    chip.className = "chip" + (pickerActivePart === p ? " active" : "");
    chip.textContent = p;
    chip.addEventListener("click", () => {
      pickerActivePart = p;
      renderPickerPartFilter(allowedParts);
      renderPickerList(document.getElementById("pickerSearch").value, allowedParts);
    });
    wrap.appendChild(chip);
  });
}

function renderPickerList(query, allowedParts) {
  const list = document.getElementById("pickerList");
  list.innerHTML = "";
  let exercises = getAllExercises();
  if (allowedParts && allowedParts.length) {
    exercises = exercises.filter((e) => allowedParts.includes(e.part));
  }
  if (pickerActivePart) exercises = exercises.filter((e) => e.part === pickerActivePart);
  if (query) {
    const q = query.toLowerCase();
    exercises = exercises.filter((e) => e.name.toLowerCase().includes(q));
  }
  if (exercises.length === 0) {
    list.innerHTML = `<div class="empty-state small">該当する種目がありません</div>`;
    return;
  }
  exercises.forEach((ex) => {
    const item = document.createElement("button");
    item.className = "list-item selectable";
    item.innerHTML = `<span>${ex.name}</span><span class="tag">${ex.part}</span>`;
    item.addEventListener("click", () => {
      if (pickerCallback) pickerCallback(ex);
    });
    list.appendChild(item);
  });
}

document.getElementById("pickerSearch").addEventListener("input", (e) => {
  renderPickerList(e.target.value, null);
});
document.getElementById("pickerClose").addEventListener("click", () => {
  document.getElementById("pickerModal").classList.add("hidden");
  pickerCallback = null;
});

/* ===================== REST TIMER ===================== */

const RING_CIRCUMFERENCE = 2 * Math.PI * 54;
let restState = null;
let restIntervalHandle = null;

function startRestTimer(seconds) {
  restState = { remaining: seconds, total: seconds };
  document.getElementById("restModal").classList.remove("hidden");
  document.getElementById("restRingFg").style.strokeDasharray = RING_CIRCUMFERENCE;
  updateRestDisplay();
  clearInterval(restIntervalHandle);
  restIntervalHandle = setInterval(tickRest, 1000);
}

function tickRest() {
  if (!restState) return;
  restState.remaining--;
  if (restState.remaining <= 0) {
    restState.remaining = 0;
    updateRestDisplay();
    finishRest(true);
    return;
  }
  updateRestDisplay();
}

function updateRestDisplay() {
  if (!restState) return;
  document.getElementById("restTimeLabel").textContent = fmtClock(Math.max(0, restState.remaining));
  const ratio = restState.total > 0 ? restState.remaining / restState.total : 0;
  const offset = RING_CIRCUMFERENCE * (1 - Math.max(0, Math.min(1, ratio)));
  document.getElementById("restRingFg").style.strokeDashoffset = offset;
}

function finishRest(playAlert) {
  clearInterval(restIntervalHandle);
  document.getElementById("restModal").classList.add("hidden");
  if (playAlert) {
    playBeep();
    if (navigator.vibrate) navigator.vibrate([200, 100, 200, 100, 300]);
  }
  restState = null;
}

function playBeep() {
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    [0, 0.18, 0.36].forEach((delay) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sine";
      osc.frequency.value = 880;
      gain.gain.setValueAtTime(0.001, ctx.currentTime + delay);
      gain.gain.exponentialRampToValueAtTime(0.3, ctx.currentTime + delay + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + delay + 0.15);
      osc.connect(gain).connect(ctx.destination);
      osc.start(ctx.currentTime + delay);
      osc.stop(ctx.currentTime + delay + 0.16);
    });
  } catch (e) {
    /* audio not available */
  }
}

document.getElementById("restSkip").addEventListener("click", () => finishRest(false));
document.getElementById("restPlus15").addEventListener("click", () => {
  if (!restState) return;
  restState.remaining += 15;
  restState.total += 15;
  updateRestDisplay();
});
document.getElementById("restMinus15").addEventListener("click", () => {
  if (!restState) return;
  restState.remaining = Math.max(0, restState.remaining - 15);
  updateRestDisplay();
});

/* ===================== HISTORY ===================== */

function historyCard(w) {
  const wrap = document.createElement("div");
  wrap.className = "history-card";
  const vol = Math.round(workoutVolume(w));
  const exCount = w.entries.length;
  wrap.innerHTML = `
    <div class="history-card-head">
      <div>
        <div class="history-title">${w.title}</div>
        <div class="history-sub">${fmtDate(w.date)} ・ ${fmtClock(w.durationSec)}</div>
      </div>
      <div class="history-vol">${vol.toLocaleString()}<span>kg</span></div>
    </div>
    <div class="history-detail hidden"></div>
  `;
  const head = wrap.querySelector(".history-card-head");
  const detail = wrap.querySelector(".history-detail");
  head.addEventListener("click", () => {
    if (detail.classList.contains("hidden")) {
      detail.innerHTML = w.entries
        .map((en) => {
          const setsStr = en.sets.map((s) => `${s.weight}kg×${s.reps}`).join(" / ");
          return `<div class="detail-row"><b>${en.exerciseName}</b><span>${setsStr}</span></div>`;
        })
        .join("");
      detail.classList.remove("hidden");
    } else {
      detail.classList.add("hidden");
    }
  });
  wrap.dataset.exCount = exCount;
  return wrap;
}

function renderHistory() {
  const list = document.getElementById("historyList");
  list.innerHTML = "";
  if (db.history.length === 0) {
    list.innerHTML = `<div class="empty-state">まだ記録がありません</div>`;
    return;
  }
  db.history.forEach((w) => list.appendChild(historyCard(w)));
}

/* ===================== STATS ===================== */

let statsMetric = "volume";

function renderStats() {
  const select = document.getElementById("statsExerciseSelect");
  const usedIds = new Set();
  db.history.forEach((w) => w.entries.forEach((en) => usedIds.add(en.exerciseId)));
  const prevValue = select.value;
  select.innerHTML = "";
  if (usedIds.size === 0) {
    select.innerHTML = `<option value="">記録がまだありません</option>`;
    document.getElementById("statsSummary").innerHTML = "";
    drawChart([]);
    return;
  }
  Array.from(usedIds)
    .map((id) => findExercise(id))
    .filter(Boolean)
    .sort((a, b) => a.name.localeCompare(b.name, "ja"))
    .forEach((ex) => {
      const opt = document.createElement("option");
      opt.value = ex.id;
      opt.textContent = ex.name;
      select.appendChild(opt);
    });
  if (prevValue && usedIds.has(prevValue)) select.value = prevValue;
  renderStatsForSelected();
}

document.getElementById("statsExerciseSelect").addEventListener("change", renderStatsForSelected);
document.querySelectorAll(".metric-toggle .chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    document.querySelectorAll(".metric-toggle .chip").forEach((c) => c.classList.remove("active"));
    chip.classList.add("active");
    statsMetric = chip.dataset.metric;
    renderStatsForSelected();
  });
});

function renderStatsForSelected() {
  const exId = document.getElementById("statsExerciseSelect").value;
  if (!exId) {
    drawChart([]);
    return;
  }
  const points = [];
  [...db.history]
    .slice()
    .reverse()
    .forEach((w) => {
      const en = w.entries.find((e) => e.exerciseId === exId);
      if (!en) return;
      let value;
      if (statsMetric === "volume") value = entryVolume(en);
      else if (statsMetric === "e1rm") value = Math.max(...en.sets.map((s) => e1rm(s.weight, s.reps)));
      else value = Math.max(...en.sets.map((s) => s.weight));
      points.push({ date: w.date, value: Math.round(value * 10) / 10 });
    });
  drawChart(points);

  const summary = document.getElementById("statsSummary");
  if (points.length === 0) {
    summary.innerHTML = "";
    return;
  }
  const latest = points[points.length - 1].value;
  const first = points[0].value;
  const diff = latest - first;
  const pct = first !== 0 ? Math.round((diff / first) * 100) : 0;
  const unit = statsMetric === "volume" ? "kg" : "kg";
  summary.innerHTML = `
    <div class="stat-box"><div class="stat-num">${latest}${unit}</div><div class="stat-label">最新</div></div>
    <div class="stat-box"><div class="stat-num">${points.length}</div><div class="stat-label">記録回数</div></div>
    <div class="stat-box"><div class="stat-num ${diff >= 0 ? "pos" : "neg"}">${diff >= 0 ? "+" : ""}${pct}%</div><div class="stat-label">初回比</div></div>
  `;
}

function drawChart(points) {
  const canvas = document.getElementById("statsChart");
  const ctx = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;
  ctx.clearRect(0, 0, W, H);

  const styles = getComputedStyle(document.body);
  const gridColor = styles.getPropertyValue("--border").trim() || "#333";
  const lineColor = styles.getPropertyValue("--accent").trim() || "#4dd0e1";
  const textColor = styles.getPropertyValue("--text-dim").trim() || "#888";

  const padL = 40, padR = 16, padT = 16, padB = 28;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  ctx.strokeStyle = gridColor;
  ctx.fillStyle = textColor;
  ctx.font = "11px sans-serif";
  ctx.lineWidth = 1;

  if (points.length === 0) {
    ctx.textAlign = "center";
    ctx.fillText("データがありません", W / 2, H / 2);
    return;
  }

  const values = points.map((p) => p.value);
  let max = Math.max(...values);
  let min = Math.min(...values, 0);
  if (max === min) max = min + 1;
  const range = max - min;

  for (let i = 0; i <= 4; i++) {
    const y = padT + (plotH * i) / 4;
    ctx.beginPath();
    ctx.moveTo(padL, y);
    ctx.lineTo(W - padR, y);
    ctx.globalAlpha = 0.4;
    ctx.stroke();
    ctx.globalAlpha = 1;
    const val = max - (range * i) / 4;
    ctx.textAlign = "right";
    ctx.fillText(Math.round(val), padL - 6, y + 3);
  }

  const stepX = points.length > 1 ? plotW / (points.length - 1) : 0;
  const coords = points.map((p, i) => {
    const x = padL + (points.length > 1 ? stepX * i : plotW / 2);
    const y = padT + plotH - ((p.value - min) / range) * plotH;
    return { x, y, p };
  });

  ctx.beginPath();
  ctx.strokeStyle = lineColor;
  ctx.lineWidth = 2.5;
  coords.forEach((c, i) => (i === 0 ? ctx.moveTo(c.x, c.y) : ctx.lineTo(c.x, c.y)));
  ctx.stroke();

  ctx.fillStyle = lineColor;
  coords.forEach((c) => {
    ctx.beginPath();
    ctx.arc(c.x, c.y, 4, 0, Math.PI * 2);
    ctx.fill();
  });

  ctx.fillStyle = textColor;
  ctx.textAlign = "center";
  const labelEvery = Math.max(1, Math.ceil(coords.length / 6));
  coords.forEach((c, i) => {
    if (i % labelEvery !== 0 && i !== coords.length - 1) return;
    const dt = new Date(c.p.date);
    ctx.fillText(`${dt.getMonth() + 1}/${dt.getDate()}`, c.x, H - 8);
  });
}

/* ===================== LIBRARY ===================== */

let libraryFilterPart = null;

function renderLibrary() {
  renderPartFilterBar();
  renderLibraryList("");
}

function renderPartFilterBar() {
  const wrap = document.getElementById("partFilter");
  wrap.innerHTML = "";
  const allChip = document.createElement("button");
  allChip.className = "chip" + (libraryFilterPart === null ? " active" : "");
  allChip.textContent = "すべて";
  allChip.addEventListener("click", () => {
    libraryFilterPart = null;
    renderPartFilterBar();
    renderLibraryList(document.getElementById("librarySearch").value);
  });
  wrap.appendChild(allChip);
  PARTS.forEach((p) => {
    const chip = document.createElement("button");
    chip.className = "chip" + (libraryFilterPart === p ? " active" : "");
    chip.textContent = p;
    chip.addEventListener("click", () => {
      libraryFilterPart = p;
      renderPartFilterBar();
      renderLibraryList(document.getElementById("librarySearch").value);
    });
    wrap.appendChild(chip);
  });
}

function renderLibraryList(query) {
  const list = document.getElementById("libraryList");
  list.innerHTML = "";
  let exercises = getAllExercises();
  if (libraryFilterPart) exercises = exercises.filter((e) => e.part === libraryFilterPart);
  if (query) {
    const q = query.toLowerCase();
    exercises = exercises.filter((e) => e.name.toLowerCase().includes(q));
  }
  exercises.sort((a, b) => a.name.localeCompare(b.name, "ja"));
  if (exercises.length === 0) {
    list.innerHTML = `<div class="empty-state small">該当する種目がありません</div>`;
    return;
  }
  exercises.forEach((ex) => {
    const item = document.createElement("div");
    item.className = "list-item";
    item.innerHTML = `
      <span>${ex.name}${ex.id.startsWith("custom_") ? ' <span class="tag custom">自作</span>' : ""}</span>
      <span class="tag">${ex.part}</span>
    `;
    list.appendChild(item);
  });
}

document.getElementById("librarySearch").addEventListener("input", (e) => {
  renderLibraryList(e.target.value);
});

/* ---- custom exercise modal ---- */

let customExPart = "胸";

function renderCustomExPartFilter() {
  const wrap = document.getElementById("customExPartFilter");
  wrap.innerHTML = "";
  PARTS.forEach((p) => {
    const chip = document.createElement("button");
    chip.className = "chip" + (customExPart === p ? " active" : "");
    chip.textContent = p;
    chip.addEventListener("click", () => {
      customExPart = p;
      renderCustomExPartFilter();
    });
    wrap.appendChild(chip);
  });
}

document.getElementById("addCustomExerciseBtn").addEventListener("click", () => {
  document.getElementById("customExName").value = "";
  document.getElementById("customExRest").value = "90";
  customExPart = "胸";
  renderCustomExPartFilter();
  document.getElementById("customExModal").classList.remove("hidden");
});
document.getElementById("customExClose").addEventListener("click", () => {
  document.getElementById("customExModal").classList.add("hidden");
});
document.getElementById("customExSave").addEventListener("click", () => {
  const name = document.getElementById("customExName").value.trim();
  if (!name) {
    toast("種目名を入力してください");
    return;
  }
  const rest = parseInt(document.getElementById("customExRest").value, 10) || 0;
  db.customExercises.push({
    id: "custom_" + uid(),
    name,
    part: customExPart,
    compound: false,
    restSec: rest,
  });
  saveDB();
  document.getElementById("customExModal").classList.add("hidden");
  renderLibrary();
  toast(`${name} を追加しました`);
});

/* ===================== INIT ===================== */

showScreen(db.active ? "workout" : "home");
