/* TaBand web client — works in desktop browsers, mobile (PWA) and the desktop wrapper. */
(() => {
  "use strict";

  const API = "";  // same origin as the page
  const $ = (s) => document.querySelector(s);
  const store = {
    get(k, d) { try { const v = localStorage.getItem("taband." + k); return v === null ? d : JSON.parse(v); } catch { return d; } },
    set(k, v) { try { localStorage.setItem("taband." + k, JSON.stringify(v)); } catch { /* private mode */ } },
  };

  // ------------------------------------------------------------------ i18n
  const STR = {
    ko: {
      "nav.library": "라이브러리",
      "home.title": "내 파트만 빼고 밴드와 합주하기",
      "home.subtitle": "MP3를 올리면 악기별로 분리해서, 내가 연주할 악기만 묵음 처리하고 나머지 반주를 들려주며 내 파트를 TAB 악보로 보여줍니다.",
      "home.drop": "MP3 파일을 끌어다 놓거나 눌러서 선택",
      "home.instrument": "내가 연주할 악기",
      "home.method": "분리 방식",
      "home.start": "분리 & 악보 만들기",
      "home.library": "내 곡",
      "home.empty": "아직 곡이 없습니다.",
      "method.auto": "자동", "method.demucs": "고품질 (Demucs)", "method.hpss": "빠름 (기본 분리기)",
      "engine.demucs": "Demucs 사용 가능 — 드럼·베이스·기타·피아노·보컬을 고품질로 분리합니다.",
      "engine.extra": "채보 엔진:",
      "engine.install": "`python install_engines.py`로 오픈소스 채보 엔진(Beat This!, Basic Pitch, tuttut)을 설치하면 악보 정확도가 올라갑니다.",
      "engine.none": "Demucs가 설치되지 않아 기본 분리기를 사용합니다 (드럼·베이스·나머지만, 품질 낮음). 서버 PC에서 `python install_engines.py` 후 다시 실행하면 품질이 크게 좋아집니다.",
      "progress.note": "곡 길이와 컴퓨터 성능에 따라 수십 초~수 분 걸립니다. 이 화면을 닫아도 처리는 계속됩니다.",
      "progress.upload": "업로드 중",
      "player.follow": "자동 스크롤", "player.editTab": "내 악보 넣기 / 편집", "player.download": ".tab 받기",
      "player.speed": "속도", "player.band": "반주", "player.mine": "내 파트",
      "player.muted": "(묵음)", "player.guide": "(가이드)",
      "player.loadingTab": "악보를 만드는 중… (처음 한 번만 시간이 걸립니다)",
      "player.noTab": "이 파트의 악보를 만들 수 없습니다.",
      "src.auto": "자동 채보", "src.custom": "내 악보",
      "edit.title": "내 TAB 악보 사용하기",
      "edit.help": "자동 채보는 대략적입니다. 가지고 있는 TAB을 붙여넣거나 .tab/.txt 파일을 불러오세요. 한 글자 = 16분음표 한 칸입니다.",
      "edit.load": "파일 불러오기", "edit.offset": "시작 위치(칸)",
      "edit.offsetHelp": "악보가 음악보다 늦거나 빠르면 시작 위치를 조절하세요 (4칸 = 1박, 16칸 = 1마디). 재생 화면에서 ◀ ▶ 로도 조절할 수 있습니다.",
      "edit.reset": "자동 채보로 되돌리기", "edit.cancel": "취소", "edit.save": "저장",
      "inst.bass": "베이스", "inst.guitar": "기타", "inst.drums": "드럼", "inst.vocals": "보컬", "inst.piano": "피아노", "inst.other": "기타 악기",
      "status.queued": "대기 중", "status.processing": "처리 중", "status.done": "완료", "status.error": "오류",
      "del.confirm": "이 곡을 삭제할까요?", "delete": "삭제",
      "loop.a": "A 지점 설정됨 — 다시 누르면 B", "loop.on": "구간 반복 켜짐", "loop.off": "구간 반복 꺼짐",
      "saved": "저장했습니다",
      "tooBig": "파일이 너무 큽니다 ({size} MB, 최대 {max} MB). 서버를 `python serve.py --max-upload-mb 2048`처럼 더 큰 값으로 다시 실행하거나, 곡을 MP3로 변환해서 올려 주세요.",
      "needsDemucs": "Demucs 필요",
    },
    en: {
      "nav.library": "Library",
      "home.title": "Play along with the band — minus your part",
      "home.subtitle": "Upload an MP3. TaBand splits it into instruments, mutes the one you play, plays the rest, and shows your part as tab.",
      "home.drop": "Drop an MP3 here or tap to choose",
      "home.instrument": "Instrument you play",
      "home.method": "Separation",
      "home.start": "Separate & make tab",
      "home.library": "My songs",
      "home.empty": "No songs yet.",
      "method.auto": "Auto", "method.demucs": "High quality (Demucs)", "method.hpss": "Fast (built-in)",
      "engine.demucs": "Demucs available — high-quality drums / bass / guitar / piano / vocals.",
      "engine.extra": "Transcription engines:",
      "engine.install": "Run `python install_engines.py` to add the open-source transcription engines (Beat This!, Basic Pitch, tuttut) for better tabs.",
      "engine.none": "Demucs is not installed, so the built-in splitter is used (drums / bass / rest only, rough). Run `python install_engines.py` on the server PC for much better results.",
      "progress.note": "Takes from tens of seconds to a few minutes depending on song length and computer. You can close this screen; processing continues.",
      "progress.upload": "Uploading",
      "player.follow": "Follow", "player.editTab": "Use my tab / edit", "player.download": "Download .tab",
      "player.speed": "Speed", "player.band": "Band", "player.mine": "My part",
      "player.muted": "(muted)", "player.guide": "(guide)",
      "player.loadingTab": "Transcribing… (only slow the first time)",
      "player.noTab": "No tab available for this part.",
      "src.auto": "Auto transcription", "src.custom": "My tab",
      "edit.title": "Use your own tab",
      "edit.help": "Auto transcription is approximate. Paste a tab or load a .tab/.txt file. One character = one 16th note.",
      "edit.load": "Load file", "edit.offset": "Start offset (steps)",
      "edit.offsetHelp": "If the tab runs early or late, shift it (4 steps = 1 beat, 16 = 1 bar). You can also use ◀ ▶ on the player.",
      "edit.reset": "Back to auto tab", "edit.cancel": "Cancel", "edit.save": "Save",
      "inst.bass": "Bass", "inst.guitar": "Guitar", "inst.drums": "Drums", "inst.vocals": "Vocals", "inst.piano": "Piano", "inst.other": "Other",
      "status.queued": "Queued", "status.processing": "Processing", "status.done": "Ready", "status.error": "Error",
      "del.confirm": "Delete this song?", "delete": "Delete",
      "loop.a": "A set — press again for B", "loop.on": "Loop on", "loop.off": "Loop off",
      "saved": "Saved",
      "tooBig": "File too large ({size} MB, limit {max} MB). Restart the server with a bigger limit, e.g. `python serve.py --max-upload-mb 2048`, or convert the song to MP3.",
      "needsDemucs": "needs Demucs",
    },
  };
  let lang = store.get("lang", (navigator.language || "ko").startsWith("ko") ? "ko" : "en");
  const t = (k) => (STR[lang] && STR[lang][k]) || STR.en[k] || k;
  function applyI18n() {
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
    $("#langBtn").textContent = lang === "ko" ? "EN" : "한국어";
  }

  const INSTRUMENTS = ["bass", "guitar", "drums", "vocals", "piano", "other"];
  const NEEDS_DEMUCS = new Set(["vocals", "piano"]);

  // ------------------------------------------------------------------ helpers
  async function api(path, opts = {}) {
    const res = await fetch(API + path, opts);
    if (!res.ok) {
      let msg = res.status + " " + res.statusText;
      try { const j = await res.json(); if (j.detail) msg = j.detail; } catch { /* not json */ }
      throw new Error(msg);
    }
    return res.json();
  }
  const fmt = (s) => {
    if (!isFinite(s) || s < 0) s = 0;
    const m = Math.floor(s / 60);
    return m + ":" + String(Math.floor(s % 60)).padStart(2, "0");
  };
  let toastTimer;
  function toast(msg) {
    const el = $("#toast");
    el.textContent = msg; el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.hidden = true; }, 2200);
  }
  function showView(name) {
    for (const v of ["home", "progress", "player"]) $("#view-" + v).hidden = v !== name;
    window.scrollTo(0, 0);
  }

  // ------------------------------------------------------------------ home
  let health = { demucs: false };
  let chosenFile = null;
  let chosenInstrument = store.get("instrument", "bass");
  let chosenMethod = "auto";

  function renderInstrumentChips() {
    const box = $("#instrumentChips");
    box.innerHTML = "";
    for (const name of INSTRUMENTS) {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "chip" + (name === chosenInstrument ? " on" : "");
      const locked = NEEDS_DEMUCS.has(name) && !health.demucs;
      b.textContent = t("inst." + name) + (locked ? " · " + t("needsDemucs") : "");
      b.disabled = locked;
      b.onclick = () => { chosenInstrument = name; store.set("instrument", name); renderInstrumentChips(); };
      box.appendChild(b);
    }
  }

  function setupHome() {
    const drop = $("#drop"), input = $("#fileInput");
    const pick = (f) => {
      if (!f) return;
      chosenFile = f;
      $("#dropLabel").textContent = f.name;
      drop.classList.add("has-file");
      $("#startBtn").disabled = false;
    };
    input.onchange = () => pick(input.files[0]);
    drop.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); input.click(); } });
    drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("over"); });
    drop.addEventListener("dragleave", () => drop.classList.remove("over"));
    drop.addEventListener("drop", (e) => { e.preventDefault(); drop.classList.remove("over"); pick(e.dataTransfer.files[0]); });

    $("#methodChips").addEventListener("click", (e) => {
      const b = e.target.closest("[data-method]");
      if (!b || b.disabled) return;
      chosenMethod = b.dataset.method;
      document.querySelectorAll("#methodChips .chip").forEach((c) => c.classList.toggle("on", c === b));
    });

    $("#startBtn").onclick = upload;
  }

  function tooBigMessage(sizeBytes) {
    return t("tooBig").replace("{size}", Math.ceil(sizeBytes / 1048576)).replace("{max}", health.max_upload_mb);
  }

  function upload() {
    if (!chosenFile) return;
    $("#uploadError").textContent = "";
    if (health.max_upload_mb && chosenFile.size > health.max_upload_mb * 1048576) {
      $("#uploadError").textContent = tooBigMessage(chosenFile.size);
      return;
    }
    const fd = new FormData();
    fd.append("file", chosenFile);
    fd.append("instrument", chosenInstrument);
    fd.append("method", chosenMethod);
    showView("progress");
    $("#progTitle").textContent = chosenFile.name;
    setProgress(0, t("progress.upload"));
    const xhr = new XMLHttpRequest();
    xhr.open("POST", API + "/api/jobs");
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) setProgress(0, t("progress.upload") + " " + Math.round((100 * e.loaded) / e.total) + "%");
    };
    xhr.onload = () => {
      let body = {};
      try { body = JSON.parse(xhr.responseText); } catch { /* ignore */ }
      if (xhr.status >= 200 && xhr.status < 300) {
        store.set("inst." + body.id, chosenInstrument);
        location.hash = "#/job/" + body.id;
      } else {
        showView("home");
        $("#uploadError").textContent = xhr.status === 413 ? tooBigMessage(chosenFile.size)
          : body.detail || xhr.statusText || "Upload failed";
      }
    };
    xhr.onerror = () => { showView("home"); $("#uploadError").textContent = "Network error"; };
    xhr.send(fd);
  }

  function setProgress(p, msg) {
    $("#progBar").style.width = Math.round(p * 100) + "%";
    $("#progMsg").textContent = msg || "";
  }

  async function loadHome() {
    showView("home");
    try {
      health = await api("/api/health");
    } catch { health = { demucs: false }; }
    const eng = health.engines || {};
    const names = [["beat_this", "Beat This!"], ["basic_pitch", "Basic Pitch"], ["tuttut", "tuttut"]]
      .filter(([k]) => eng[k]).map(([, n]) => n);
    $("#engineNote").textContent = (health.demucs ? t("engine.demucs") : t("engine.none")) + " "
      + (names.length ? t("engine.extra") + " " + names.join(" · ") : t("engine.install"));
    document.querySelector('[data-method="demucs"]').disabled = !health.demucs;
    if (!health.demucs && NEEDS_DEMUCS.has(chosenInstrument)) chosenInstrument = "bass";
    renderInstrumentChips();
    let jobs = [];
    try { jobs = await api("/api/jobs"); } catch { /* offline */ }
    const ul = $("#jobList");
    ul.innerHTML = "";
    $("#emptyLib").hidden = jobs.length > 0;
    for (const j of jobs) {
      const li = document.createElement("li");
      const a = document.createElement("a");
      a.href = "#/job/" + j.id;
      const title = document.createElement("span");
      title.className = "title";
      title.textContent = j.title;
      const sub = document.createElement("span");
      sub.className = "muted small";
      sub.textContent = t("inst." + j.instrument) + " · " + t("status." + j.status) + " · " + (j.created || "").replace("T", " ").slice(0, 16);
      a.append(title, sub);
      const del = document.createElement("button");
      del.className = "ghost small";
      del.type = "button";
      del.textContent = t("delete");
      del.onclick = async () => {
        if (!confirm(t("del.confirm"))) return;
        await api("/api/jobs/" + j.id, { method: "DELETE" });
        loadHome();
      };
      li.append(a, del);
      ul.appendChild(li);
    }
  }

  // ------------------------------------------------------------------ job / progress
  let pollTimer = null;
  async function openJob(id) {
    clearTimeout(pollTimer);
    let meta;
    try { meta = await api("/api/jobs/" + id); } catch (e) { toast(e.message); location.hash = "#/"; return; }
    if (meta.status !== "done") {
      showView("progress");
      $("#progTitle").textContent = meta.title;
      setProgress(meta.progress || 0, meta.status === "error" ? meta.message : meta.message || t("status." + meta.status));
      if (meta.status !== "error") pollTimer = setTimeout(() => { if (location.hash === "#/job/" + id) openJob(id); }, 1500);
      return;
    }
    startPlayer(meta);
  }

  // ------------------------------------------------------------------ audio
  const back = $("#backingAudio");
  const guide = $("#guideAudio");
  let actx = null, gainBack = null, gainGuide = null;
  for (const a of [back, guide]) { a.preservesPitch = true; a.webkitPreservesPitch = true; a.mozPreservesPitch = true; }

  function ensureAudioGraph() {
    if (actx) return;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    try {
      actx = new AC();
      gainBack = actx.createGain();
      gainGuide = actx.createGain();
      actx.createMediaElementSource(back).connect(gainBack).connect(actx.destination);
      actx.createMediaElementSource(guide).connect(gainGuide).connect(actx.destination);
      applyVolumes();
    } catch (e) {
      console.warn("Web Audio unavailable, falling back to element volume", e);
      actx = null;
    }
  }
  function applyVolumes() {
    const vb = parseFloat($("#backVol").value), vg = parseFloat($("#guideVol").value);
    if (gainBack) { gainBack.gain.value = vb; gainGuide.gain.value = vg; }
    else { back.volume = vb; guide.volume = vg; }
    guide.muted = vg === 0;
    $("#guideState").textContent = vg === 0 ? t("player.muted") : t("player.guide");
  }
  const isPlaying = () => !back.paused && !back.ended;
  async function play() {
    ensureAudioGraph();
    if (actx && actx.state === "suspended") await actx.resume();
    guide.currentTime = back.currentTime;
    try { await back.play(); } catch (e) { toast(e.message); return; }
    guide.play().catch(() => {});
    updatePlayBtn();
  }
  function pause() { back.pause(); guide.pause(); updatePlayBtn(); }
  function seek(sec) {
    const d = duration();
    sec = Math.max(0, Math.min(d ? d - 0.05 : sec, sec));
    back.currentTime = sec;
    guide.currentTime = sec;
    lastStep = null;
    tick("seek");
  }
  function duration() { return isFinite(back.duration) && back.duration > 0 ? back.duration : (player.meta?.grid?.duration || 0); }
  function updatePlayBtn() { $("#playBtn").textContent = isPlaying() ? "❚❚" : "▶"; }

  // ------------------------------------------------------------------ player
  const player = { meta: null, instrument: null, doc: null, systems: [], noteEls: new Map(), loop: { a: null, b: null, on: false } };

  function startPlayer(meta) {
    player.meta = meta;
    showView("player");
    $("#songTitle").textContent = meta.title;
    $("#songMeta").textContent = `${Math.round(meta.grid.bpm)} BPM · ${meta.method}`;
    const avail = meta.instruments.map((i) => i.name);
    let inst = store.get("inst." + meta.id, meta.instrument);
    if (!avail.includes(inst)) inst = avail.includes(meta.instrument) ? meta.instrument : avail[0];
    const box = $("#partChips");
    box.innerHTML = "";
    for (const i of meta.instruments) {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "chip";
      b.dataset.inst = i.name;
      b.setAttribute("role", "radio");
      b.textContent = t("inst." + i.name);
      b.onclick = () => selectPart(i.name);
      box.appendChild(b);
    }
    player.loop = { a: null, b: null, on: false };
    updateLoopBtn();
    selectPart(inst, true);
  }

  async function selectPart(name, first = false) {
    const meta = player.meta;
    const info = meta.instruments.find((i) => i.name === name);
    if (!info) return;
    player.instrument = name;
    store.set("inst." + meta.id, name);
    document.querySelectorAll("#partChips .chip").forEach((c) => {
      const on = c.dataset.inst === name;
      c.classList.toggle("on", on);
      c.setAttribute("aria-checked", on);
    });
    const wasPlaying = isPlaying();
    const pos = first ? 0 : back.currentTime;
    pause();
    const ext = meta.audio_ext || "mp3";
    back.src = `${API}/api/jobs/${meta.id}/audio/backing_${info.stem}.${ext}`;
    guide.src = `${API}/api/jobs/${meta.id}/audio/stem_${info.stem}.${ext}`;
    const rate = parseFloat($("#speedSel").value);
    back.playbackRate = guide.playbackRate = rate;
    back.addEventListener("loadedmetadata", () => {
      back.currentTime = pos; guide.currentTime = pos;
      $("#durTime").textContent = fmt(duration());
      back.playbackRate = guide.playbackRate = parseFloat($("#speedSel").value);
      if (wasPlaying) play();
    }, { once: true });
    $("#downloadTab").href = `${API}/api/jobs/${meta.id}/tabtext/${name}`;
    $("#downloadTab").setAttribute("download", `${meta.title} - ${name}.tab`);
    await loadTab();
  }

  async function loadTab() {
    const meta = player.meta, name = player.instrument;
    player.doc = null;
    $("#tabView").innerHTML = `<div class="empty">${t("player.loadingTab")}</div>`;
    $("#tabSource").textContent = "";
    $("#offsetCtl").hidden = true;
    try {
      const doc = await api(`/api/jobs/${meta.id}/tab/${name}`);
      if (player.instrument !== name) return;  // switched meanwhile
      setDoc(doc);
    } catch (e) {
      $("#tabView").innerHTML = "";
      const d = document.createElement("div");
      d.className = "empty";
      d.textContent = t("player.noTab") + " " + e.message;
      $("#tabView").appendChild(d);
    }
  }

  function setDoc(doc) {
    player.doc = doc;
    $("#tabSource").textContent = t("src." + doc.source) + (doc.engine && doc.source === "auto" ? ` · ${doc.engine}` : "");
    $("#offsetCtl").hidden = doc.source !== "custom";
    $("#offVal").textContent = (doc.offset_steps >= 0 ? "+" : "") + doc.offset_steps;
    renderTab();
  }

  // --- time <-> step mapping on the detected beat grid
  function songStepTime(j) {
    const st = player.meta.grid.step_times;
    if (j < 0) return st[0] + j * (st[1] - st[0]);
    if (j < st.length) return st[j];
    const n = st.length;
    return st[n - 1] + (j - n + 1) * (st[n - 1] - st[n - 2]);
  }
  function tabStepTime(i) { return songStepTime(i + (player.doc?.offset_steps || 0)); }
  function songStepAt(sec) {
    const st = player.meta.grid.step_times;
    let lo = 0, hi = st.length - 1;
    if (sec < st[0]) return Math.floor((sec - st[0]) / (st[1] - st[0]));
    if (sec >= st[hi]) return hi + Math.floor((sec - st[hi]) / (st[hi] - st[hi - 1]));
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (st[m] <= sec) lo = m; else hi = m; }
    return lo;
  }
  const tabStepAt = (sec) => songStepAt(sec) - (player.doc?.offset_steps || 0);

  // --- rendering
  let charW = 9;
  function measureCharWidth(container) {
    const probe = document.createElement("div");
    probe.className = "system";
    probe.style.visibility = "hidden";
    probe.innerHTML = "<pre><span>" + "-".repeat(100) + "</span></pre>";
    container.appendChild(probe);
    const w = probe.querySelector("span").getBoundingClientRect().width / 100;
    probe.remove();
    return w || 9;
  }

  function renderTab() {
    const view = $("#tabView");
    view.innerHTML = "";
    player.systems = [];
    player.noteEls = new Map();
    lastStep = null;
    const doc = player.doc;
    if (!doc) return;
    const tab = doc.tab;
    if (!tab.tracks.length) { view.innerHTML = `<div class="empty">${t("player.noTab")}</div>`; return; }
    charW = measureCharWidth(view);
    const avail = Math.floor((view.clientWidth - 24) / charW);
    const labelW = Math.max(...tab.tracks.map((tr) => tr.name.length));
    const bounds = [...tab.measure_starts, tab.total_steps];
    const measures = [];
    for (let k = 0; k < tab.measure_starts.length; k++) if (bounds[k + 1] > bounds[k]) measures.push([bounds[k], bounds[k + 1]]);

    // group measures into systems that fit the screen width
    const groups = [];
    let cur = [], width = labelW + 1;
    for (const m of measures) {
      const w = m[1] - m[0] + 1;
      if (cur.length && width + w > avail) { groups.push(cur); cur = []; width = labelW + 1; }
      cur.push(m); width += w;
    }
    if (cur.length) groups.push(cur);

    const frag = document.createDocumentFragment();
    let measureNo = 1;
    for (const g of groups) {
      const sys = { start: g[0][0], end: g[g.length - 1][1], measures: g, labelW };
      const el = document.createElement("div");
      el.className = "system";
      let html = "";
      for (const tr of tab.tracks) {
        html += escapeHtml(tr.name.padEnd(labelW)) + "|";
        for (const [a, b] of g) {
          let skip = 0;
          for (let s = a; s < b; s++) {
            if (skip) { skip--; continue; }
            const c = tr.cells[s];
            if (c === null || c === undefined) { html += "-"; continue; }
            const tok = c.slice(0, Math.max(1, b - s));
            html += `<b data-s="${s}">${escapeHtml(tok)}</b>`;
            skip = tok.length - 1;
          }
          html += "|";
        }
        html += "\n";
      }
      const pre = document.createElement("pre");
      pre.innerHTML = html.replace(/\n$/, "");
      const cursor = document.createElement("div");
      cursor.className = "cursor";
      cursor.hidden = true;
      const band = document.createElement("div");
      band.className = "loopband";
      band.hidden = true;
      el.append(cursor, band);
      // measure numbers
      let col = labelW + 1;
      for (const [a, b] of g) {
        const num = document.createElement("span");
        num.className = "mnum";
        num.style.left = col * charW + "px";
        num.textContent = measureNo++;
        el.appendChild(num);
        col += b - a + 1;
      }
      el.appendChild(pre);
      el.addEventListener("click", (e) => onSystemClick(e, sys));
      sys.el = el; sys.cursor = cursor; sys.band = band;
      pre.querySelectorAll("b[data-s]").forEach((b) => {
        const s = +b.dataset.s;
        if (!player.noteEls.has(s)) player.noteEls.set(s, []);
        player.noteEls.get(s).push(b);
      });
      player.systems.push(sys);
      frag.appendChild(el);
    }
    view.appendChild(frag);
    drawLoopBands();
    tick(true);
  }

  function escapeHtml(s) { return s.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c]); }

  function colOfStep(sys, step) {
    let col = sys.labelW + 1;
    for (const [a, b] of sys.measures) {
      if (step < b) return col + (step - a);
      col += b - a + 1;
    }
    return col;
  }
  function stepOfCol(sys, col) {
    let c = sys.labelW + 1;
    for (const [a, b] of sys.measures) {
      const w = b - a;
      if (col < c + w) return a + Math.max(0, col - c);
      c += w + 1;
    }
    return sys.end - 1;
  }
  function onSystemClick(e, sys) {
    const rect = sys.el.querySelector("pre").getBoundingClientRect();
    const col = Math.floor((e.clientX - rect.left) / charW);
    seek(Math.max(0, tabStepTime(stepOfCol(sys, col))));
  }

  // --- playback tick
  let lastStep = null, lastSys = null, lastSync = 0;
  function tick(force = false) {
    if (!player.meta || $("#view-player").hidden) return;
    const now = back.currentTime;
    const d = duration();
    if (!seeking) $("#seek").value = d ? Math.round((1000 * now) / d) : 0;
    $("#curTime").textContent = fmt(now);

    // A-B loop
    const L = player.loop;
    if (L.on && isPlaying() && now >= L.b) seek(L.a);

    // keep the guide track aligned with the backing track
    if (isPlaying() && !guide.paused && performance.now() - lastSync > 1000 && Math.abs(guide.currentTime - now) > 0.08) {
      guide.currentTime = now;
      lastSync = performance.now();
    }

    if (!player.doc) return;
    const step = tabStepAt(now + 0.02);
    if (step === lastStep && !force) return;
    if (lastStep !== null) (player.noteEls.get(lastStep) || []).forEach((b) => b.classList.remove("now"));
    lastStep = step;
    (player.noteEls.get(step) || []).forEach((b) => b.classList.add("now"));
    const sys = player.systems.find((s) => step >= s.start && step < s.end);
    for (const s of player.systems) if (s !== sys) s.cursor.hidden = true;
    if (sys) {
      sys.cursor.hidden = false;
      sys.cursor.style.left = colOfStep(sys, step) * charW + "px";
      if (sys !== lastSys && $("#followChk").checked && (isPlaying() || force === "seek")) {
        const top = sys.el.getBoundingClientRect().top + window.scrollY - $(".topbar").offsetHeight - 70;
        window.scrollTo({ top: Math.max(0, top), behavior: force === "seek" ? "auto" : "smooth" });
      }
    }
    lastSys = sys;
  }
  function loop() { tick(); requestAnimationFrame(loop); }

  // --- A-B loop
  function updateLoopBtn() {
    const L = player.loop, btn = $("#loopBtn");
    btn.classList.toggle("on", L.on || L.a !== null);
    btn.textContent = L.on ? "A–B ✓" : L.a !== null ? "A–…" : "A–B";
  }
  function drawLoopBands() {
    const L = player.loop;
    for (const s of player.systems) {
      if (!L.on || !player.doc) { s.band.hidden = true; continue; }
      const a = tabStepAt(L.a), b = tabStepAt(L.b);
      const lo = Math.max(a, s.start), hi = Math.min(b, s.end - 1);
      if (hi < lo) { s.band.hidden = true; continue; }
      s.band.hidden = false;
      const c0 = colOfStep(s, lo), c1 = colOfStep(s, hi) + 1;
      s.band.style.left = c0 * charW + "px";
      s.band.style.width = (c1 - c0) * charW + "px";
    }
  }
  function toggleLoop() {
    const L = player.loop;
    const nowStepStart = Math.max(0, tabStepTime(tabStepAt(back.currentTime)));
    if (L.on) { player.loop = { a: null, b: null, on: false }; toast(t("loop.off")); }
    else if (L.a === null) { L.a = nowStepStart; toast(t("loop.a")); }
    else {
      L.b = back.currentTime;
      if (L.b <= L.a + 0.2) { L.b = L.a + 2; }
      L.on = true;
      toast(t("loop.on"));
      seek(L.a);
    }
    updateLoopBtn();
    drawLoopBands();
  }

  // --- tab editor
  async function saveCustom(text, offset) {
    const doc = await api(`/api/jobs/${player.meta.id}/tab/${player.instrument}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, offset_steps: offset }),
    });
    setDoc(doc);
    return doc;
  }
  function setupEditor() {
    const dlg = $("#tabDialog");
    let nudgeTimer = null;
    $("#editTabBtn").onclick = () => {
      if (!player.doc) return;
      $("#tabText").value = player.doc.text || "";
      $("#offsetInput").value = player.doc.offset_steps || 0;
      $("#tabError").textContent = "";
      if (dlg.showModal) dlg.showModal(); else dlg.setAttribute("open", "");
    };
    $("#tabFile").onchange = async (e) => {
      const f = e.target.files[0];
      if (f) $("#tabText").value = await f.text();
      e.target.value = "";
    };
    $("#saveTabBtn").onclick = async () => {
      try {
        await saveCustom($("#tabText").value, parseInt($("#offsetInput").value || "0", 10));
        dlg.close();
        toast(t("saved"));
      } catch (e) { $("#tabError").textContent = e.message; }
    };
    $("#resetTabBtn").onclick = async () => {
      clearTimeout(nudgeTimer);
      try {
        const doc = await api(`/api/jobs/${player.meta.id}/tab/${player.instrument}`, { method: "DELETE" });
        setDoc(doc);
        dlg.close();
      } catch (e) { $("#tabError").textContent = e.message; }
    };
    const nudge = (delta) => {
      if (!player.doc || player.doc.source !== "custom") return;
      player.doc.offset_steps += delta;
      $("#offVal").textContent = (player.doc.offset_steps >= 0 ? "+" : "") + player.doc.offset_steps;
      lastStep = null;
      drawLoopBands();
      tick(true);
      clearTimeout(nudgeTimer);
      nudgeTimer = setTimeout(() => saveCustom(player.doc.text, player.doc.offset_steps).catch((e) => toast(e.message)), 600);
    };
    $("#offMinus").onclick = (e) => nudge(e.shiftKey ? -4 : -1);
    $("#offPlus").onclick = (e) => nudge(e.shiftKey ? 4 : 1);
  }

  // --- transport wiring
  let seeking = false;
  function setupTransport() {
    $("#playBtn").onclick = () => (isPlaying() ? pause() : play());
    $("#backBtn").onclick = () => seek(back.currentTime - 5);
    $("#fwdBtn").onclick = () => seek(back.currentTime + 5);
    $("#loopBtn").onclick = toggleLoop;
    const sk = $("#seek");
    sk.addEventListener("input", () => { seeking = true; $("#curTime").textContent = fmt((sk.value / 1000) * duration()); });
    sk.addEventListener("change", () => { seeking = false; seek((sk.value / 1000) * duration()); });
    $("#speedSel").onchange = (e) => { back.playbackRate = guide.playbackRate = parseFloat(e.target.value); };
    $("#backVol").oninput = applyVolumes;
    $("#guideVol").oninput = applyVolumes;
    back.addEventListener("ended", () => { guide.pause(); updatePlayBtn(); });
    back.addEventListener("pause", updatePlayBtn);
    back.addEventListener("play", updatePlayBtn);
    back.addEventListener("durationchange", () => { $("#durTime").textContent = fmt(duration()); });
    document.addEventListener("keydown", (e) => {
      if ($("#view-player").hidden || e.target.closest("input, textarea, select, dialog[open]")) return;
      if (e.code === "Space") { e.preventDefault(); isPlaying() ? pause() : play(); }
      else if (e.key === "ArrowLeft") seek(back.currentTime - 5);
      else if (e.key === "ArrowRight") seek(back.currentTime + 5);
      else if (e.key === "l" || e.key === "L") toggleLoop();
    });
    let resizeTimer;
    window.addEventListener("resize", () => {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(() => { if (!$("#view-player").hidden && player.doc) renderTab(); }, 150);
    });
    if ("mediaSession" in navigator) {
      navigator.mediaSession.setActionHandler("play", play);
      navigator.mediaSession.setActionHandler("pause", pause);
    }
    applyVolumes();
  }

  // ------------------------------------------------------------------ routing
  function route() {
    const m = location.hash.match(/^#\/job\/([0-9a-f]+)/);
    if (m) openJob(m[1]);
    else { pause(); loadHome(); }
  }

  $("#langBtn").onclick = () => {
    lang = lang === "ko" ? "en" : "ko";
    store.set("lang", lang);
    applyI18n();
    if ($("#view-player").hidden) { route(); return; }
    document.querySelectorAll("#partChips .chip").forEach((c) => { c.textContent = t("inst." + c.dataset.inst); });
    if (player.doc) setDoc(player.doc);
    applyVolumes();
  };

  applyI18n();
  setupHome();
  setupTransport();
  setupEditor();
  window.addEventListener("hashchange", route);
  route();
  requestAnimationFrame(loop);

  if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost" || location.hostname === "127.0.0.1")) {
    navigator.serviceWorker.register("sw.js").catch(() => {});
  }
})();
