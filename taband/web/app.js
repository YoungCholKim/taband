/* TaBand web client — works in desktop browsers, mobile (PWA) and the desktop wrapper. */
(() => {
  "use strict";

  const API = "";  // same origin as the page
  const BUILD = "2026-12-12.10";  // shown on the home screen, so you can tell which version is loaded
  console.info("TaBand build", BUILD);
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
      "progress.cancel": "취소",
      "progress.sent": "업로드 완료 — 서버에서 처리를 시작합니다",
      "progress.opening": "완료! 플레이어를 여는 중…",
      "stage.Waiting in queue": "대기 중 (앞 작업이 끝나면 시작)", "stage.Starting": "시작하는 중", "stage.Loading audio": "오디오 불러오는 중",
      "stage.Separating stems with Demucs": "Demucs로 악기 분리 중 (가장 오래 걸려요)",
      "stage.Separating (built-in": "기본 분리기로 악기 분리 중",
      "stage.Demucs failed": "Demucs 실패 — 기본 분리기로 대신 분리 중",
      "stage.Rendering stems": "반주 트랙 만드는 중", "stage.Saving stems": "트랙 저장 중",
      "stage.Detecting beats": "박자·마디 찾는 중", "stage.Transcribing tab": "악보 만드는 중",
      "stage.Finding chords": "코드(C, G …) 찾는 중",
      "stage.Ready": "완료",
      "player.chords": "코드", "player.staff": "오선보",
      "player.follow": "자동 스크롤", "player.editTab": "내 악보 넣기 / 편집", "player.download": ".tab 받기",
      "player.speed": "속도", "player.band": "반주", "player.mine": "내 파트",
      "player.muted": "(묵음)", "player.guide": "(가이드)",
      "mix.band": "반주만", "mix.full": "원곡", "mix.solo": "내 파트만",
      "mix.quiet": "이 곡에서 분리된 {inst} 소리가 거의 없습니다 ({db} dB). 분리기가 다른 트랙(예: 기타 악기)에 넣었을 수 있어요 — 위에서 다른 파트를 골라 들어보세요.", "player.solo": "(솔로)",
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
      "lyr.edit": "가사 입력 / 편집", "lyr.download": "가사 받기", "lyr.tune": "멜로디 자동 채보",
      "lyr.loading": "가사 불러오는 중", "lyr.loadingLong": "가사 받아쓰는 중… (곡마다 처음 한 번만, 1~2분 걸릴 수 있어요)",
      "lyr.auto": "자동 가사", "lyr.mine": "내 가사",
      "lyr.none": "가사를 찾지 못했습니다. '가사 입력 / 편집'에서 직접 넣을 수 있어요.",
      "lyr.noneNoEngine": "자동 가사 받아쓰기는 Whisper가 필요합니다 (python install_engines.py). '가사 입력 / 편집'에서 직접 넣을 수 있어요.",
      "lyr.title": "가사", "lyr.help": "가사를 고치거나 직접 입력하세요. 자동으로 받아쓴 가사가 있으면, 고친 단어도 원래 부른 위치를 최대한 따라갑니다. 자동 가사가 없으면 한 음에 한 글자씩(영어는 한 단어씩) 순서대로 붙고, _ 는 음 하나를 건너뜁니다. 영어 단어는 하이픈으로 나눌 수 있어요 (beau-ti-ful).",
      "lyr.lang": "받아쓰기 언어", "lyr.langAuto": "자동 (구간별로 감지)", "lyr.recog": "다시 받아쓰기",
      "lyr.recognising": "받아쓰는 중… (1~2분)", "lyr.reset": "자동 가사로 되돌리기",
      "lyr.keptMine": "새로 받아쓴 가사에 맞춰 내 가사 위치를 다시 맞췄습니다.",
      "stage.Writing down lyrics": "가사 받아쓰는 중",
      "song.edit": "이름·메모", "song.title": "곡 이름 · 메모", "song.name": "곡 이름", "song.memo": "메모",
      "song.memoPh": "예: 2절 후렴 슬랩 주의, 카포 2프렛, 다음 합주 5/3", "song.cancel": "취소", "song.save": "저장",
      "song.saved": "저장했습니다", "song.empty": "곡 이름을 입력하세요.",
      "loop.a": "A 지점 설정됨 — 다시 누르면 B", "loop.on": "구간 반복 켜짐", "loop.off": "구간 반복 꺼짐",
      "saved": "저장했습니다",
      "tooBig": "파일이 너무 큽니다 ({size} MB, 최대 {max} MB). 서버를 `python serve.py --max-upload-mb 2048`처럼 더 큰 값으로 다시 실행하거나, 곡을 MP3로 변환해서 올려 주세요.",
      "needsDemucs": "Demucs 필요",
      "theme.dark": "다크 모드", "theme.light": "라이트 모드",
      "rec.start": "녹음", "rec.stop": "녹음 중", "rec.waiting": "마이크 허용 대기", "rec.allow": "브라우저 창에 뜬 마이크 권한 요청에서 '허용'을 눌러 주세요.", "rec.list": "녹음 목록", "rec.title": "내 녹음",
      "rec.help": "녹음 버튼을 누르면 반주가 나오면서 마이크로 내 연주를 녹음합니다. 멈추면 자동으로 저장됩니다. 이어폰을 쓰면 반주가 마이크에 들어가지 않아 깔끔합니다.",
      "rec.empty": "아직 녹음이 없습니다.", "rec.close": "닫기", "rec.take": "녹음",
      "rec.mix": "반주와 함께", "rec.mic": "내 연주만", "rec.dlMix": "받기 (반주 포함)", "rec.dlMic": "받기 (내 연주만)",
      "rec.del": "이 녹음을 삭제할까요?", "rec.saving": "녹음 저장 중…", "rec.saved": "녹음을 저장했습니다",
      "rec.https": "녹음은 HTTPS 주소(또는 이 PC의 localhost)에서만 됩니다. https:// 주소로 접속해 주세요.",
      "rec.denied": "마이크를 쓸 수 없습니다. 브라우저에서 마이크 권한을 허용해 주세요.",
      "rec.unsupported": "이 브라우저는 녹음을 지원하지 않습니다.",
      "rec.tooShort": "너무 짧아서 저장하지 않았습니다.",
      "rec.from": "시작",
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
      "progress.cancel": "Cancel",
      "progress.sent": "Uploaded — the server is starting",
      "progress.opening": "Done! Opening the player…",
      "player.chords": "Chords", "player.staff": "Notation",
      "player.follow": "Follow", "player.editTab": "Use my tab / edit", "player.download": "Download .tab",
      "player.speed": "Speed", "player.band": "Band", "player.mine": "My part",
      "player.muted": "(muted)", "player.guide": "(guide)",
      "mix.band": "Band only", "mix.full": "Original", "mix.solo": "My part only",
      "mix.quiet": "The separated {inst} track is nearly silent in this song ({db} dB). The separator may have put it in another track (e.g. Other) - try another part above.", "player.solo": "(solo)",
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
      "lyr.edit": "Enter / edit lyrics", "lyr.download": "Download lyrics", "lyr.tune": "Melody (auto)",
      "lyr.loading": "loading lyrics", "lyr.loadingLong": "Writing down the lyrics… (once per song, can take 1–2 min)",
      "lyr.auto": "auto lyrics", "lyr.mine": "my lyrics",
      "lyr.none": "No lyrics found. Add them with 'Enter / edit lyrics'.",
      "lyr.noneNoEngine": "Automatic lyrics need Whisper (python install_engines.py). You can type them with 'Enter / edit lyrics'.",
      "lyr.title": "Lyrics", "lyr.help": "Fix or type the lyrics. When automatic lyrics exist, corrected words keep the timing of what was sung. Otherwise syllables go onto the notes in order (one word per note in English, one character in Korean); _ skips a note and hyphens split words (beau-ti-ful).",
      "lyr.lang": "Language", "lyr.langAuto": "Auto (per phrase)", "lyr.recog": "Recognise again",
      "lyr.recognising": "Listening… (1–2 min)", "lyr.reset": "Back to automatic lyrics",
      "lyr.keptMine": "Your lyrics were re-timed to the new recognition.",
      "song.edit": "Name & memo", "song.title": "Song name & memo", "song.name": "Name", "song.memo": "Memo",
      "song.memoPh": "e.g. watch the slap fill in chorus 2, capo 2, next rehearsal 5/3", "song.cancel": "Cancel", "song.save": "Save",
      "song.saved": "Saved", "song.empty": "Enter a song name.",
      "loop.a": "A set — press again for B", "loop.on": "Loop on", "loop.off": "Loop off",
      "saved": "Saved",
      "tooBig": "File too large ({size} MB, limit {max} MB). Restart the server with a bigger limit, e.g. `python serve.py --max-upload-mb 2048`, or convert the song to MP3.",
      "needsDemucs": "needs Demucs",
      "theme.dark": "Dark mode", "theme.light": "Light mode",
      "rec.start": "Record", "rec.stop": "Recording", "rec.waiting": "Waiting for mic", "rec.allow": "Click 'Allow' on the browser's microphone prompt.", "rec.list": "Takes", "rec.title": "My takes",
      "rec.help": "Press Record to play the band and record yourself through the microphone. Stopping saves the take. Use headphones so the band doesn't leak into the mic.",
      "rec.empty": "No takes yet.", "rec.close": "Close", "rec.take": "Take",
      "rec.mix": "With band", "rec.mic": "Me only", "rec.dlMix": "Download (with band)", "rec.dlMic": "Download (me only)",
      "rec.del": "Delete this take?", "rec.saving": "Saving take…", "rec.saved": "Take saved",
      "rec.https": "Recording needs an HTTPS address (or localhost on this PC). Open the https:// address.",
      "rec.denied": "Can't use the microphone. Allow microphone access in the browser.",
      "rec.unsupported": "This browser can't record audio.",
      "rec.tooShort": "Too short — not saved.",
      "rec.from": "from",
    },
  };
  let lang = store.get("lang", (navigator.language || "ko").startsWith("ko") ? "ko" : "en");
  const t = (k) => (STR[lang] && STR[lang][k]) || STR.en[k] || k;
  function applyI18n() {
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => { el.placeholder = t(el.dataset.i18nPlaceholder); });
    $("#langBtn").textContent = lang === "ko" ? "EN" : "한글";
    updateThemeBtn();
  }

  // ------------------------------------------------------------------ theme
  const darkQuery = window.matchMedia ? matchMedia("(prefers-color-scheme: dark)") : null;
  const isDark = () => (document.documentElement.dataset.theme || (darkQuery && darkQuery.matches ? "dark" : "light")) === "dark";
  function updateThemeBtn() {
    const b = $("#themeBtn");
    b.textContent = isDark() ? "☀" : "☾";
    b.title = isDark() ? t("theme.light") : t("theme.dark");
  }
  function toggleTheme() {
    const next = isDark() ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    store.set("theme", next);
    updateThemeBtn();
    window.dispatchEvent(new Event("taband-theme"));
  }

  const INSTRUMENTS = ["guitar", "bass", "drums", "vocals"];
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
    for (const v of ["home", "player"]) $("#view-" + v).hidden = v !== name;
    window.scrollTo(0, 0);
  }

  // ------------------------------------------------------------------ home
  let health = { demucs: false };
  let chosenFile = null;
  let chosenInstrument = store.get("instrument", "guitar");
  if (!INSTRUMENTS.includes(chosenInstrument)) chosenInstrument = "guitar";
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
    $("#busyCancel").onclick = () => { if (busyXhr) busyXhr.abort(); };
  }

  function tooBigMessage(sizeBytes) {
    return t("tooBig").replace("{size}", Math.ceil(sizeBytes / 1048576)).replace("{max}", health.max_upload_mb);
  }

  // Upload/processing progress lives inside the drop box on the home screen,
  // so the page never jumps away while work is happening.
  let busyXhr = null;
  let activeJob = null;   // id of the job whose progress the home box is showing

  function setBusy(on, title) {
    $("#drop").hidden = on;
    $("#dropBusy").hidden = !on;
    $("#fileInput").disabled = on;
    $("#startBtn").disabled = on || !chosenFile;
    if (on) $("#busyTitle").textContent = title || "";
  }

  function stageText(msg) {
    if (!msg) return "";
    if (lang !== "ko") return msg;  // server messages are already English
    for (const k of Object.keys(STR.ko)) {
      if (k.startsWith("stage.") && msg.startsWith(k.slice(6))) return STR.ko[k];
    }
    return msg;
  }

  function resetDrop() {
    chosenFile = null;
    $("#fileInput").value = "";
    $("#dropLabel").textContent = t("home.drop");
    $("#drop").classList.remove("has-file");
    setBusy(false);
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
    setBusy(true, chosenFile.name);
    $("#busyCancel").hidden = false;
    setProgress(0, t("progress.upload") + " 0%");
    const xhr = busyXhr = new XMLHttpRequest();
    xhr.open("POST", API + "/api/jobs");
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) {
        const f = e.loaded / e.total;
        setProgress(f, t("progress.upload") + " " + Math.round(100 * f) + "%");
      }
    };
    const fail = (msg) => { busyXhr = null; setBusy(false); $("#uploadError").textContent = msg; };
    xhr.onload = () => {
      busyXhr = null;
      let body = {};
      try { body = JSON.parse(xhr.responseText); } catch { /* ignore */ }
      if (xhr.status >= 200 && xhr.status < 300) {
        store.set("inst." + body.id, chosenInstrument);
        const name = chosenFile.name;
        resetDrop();
        setBusy(true, name);
        setProgress(0, t("progress.sent"));
        watchJob(body.id);
        refreshJobList();
      } else {
        fail(xhr.status === 413 ? tooBigMessage(chosenFile.size) : body.detail || xhr.statusText || "Upload failed");
      }
    };
    xhr.onerror = () => fail("Network error");
    xhr.onabort = () => { busyXhr = null; setBusy(false); };
    xhr.send(fd);
  }

  // Poll a job and show its progress in the home box; open the player when done.
  async function watchJob(id) {
    clearTimeout(pollTimer);
    activeJob = id;
    $("#busyCancel").hidden = true;
    let meta;
    try { meta = await api("/api/jobs/" + id); } catch (e) { activeJob = null; setBusy(false); toast(e.message); return; }
    if (activeJob !== id || !isHome()) return;
    setBusy(true, meta.title);
    if (meta.status === "done") {
      setProgress(1, t("progress.opening"));
      activeJob = null;
      setTimeout(() => { if (isHome()) location.hash = "#/job/" + id; }, 400);
      return;
    }
    if (meta.status === "error") {
      activeJob = null;
      setBusy(false);
      $("#uploadError").textContent = meta.title + ": " + (meta.message || t("status.error"));
      refreshJobList();
      return;
    }
    setProgress(meta.progress || 0, stageText(meta.message) || t("status." + meta.status));
    pollTimer = setTimeout(() => { if (activeJob === id && isHome()) watchJob(id); }, 1500);
  }

  function isHome() { return !/^#\/job\//.test(location.hash); }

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
    const names = [["beat_this", "Beat This!"], ["basic_pitch", "Basic Pitch"], ["tuttut", "tuttut"], ["whisper", "Whisper"]]
      .filter(([k]) => eng[k]).map(([, n]) => n);
    $("#engineNote").textContent = (health.demucs ? t("engine.demucs") : t("engine.none")) + " "
      + (names.length ? t("engine.extra") + " " + names.join(" · ") : t("engine.install")) + ` · build ${BUILD}`;
    document.querySelector('[data-method="demucs"]').disabled = !health.demucs;
    if (!health.demucs && NEEDS_DEMUCS.has(chosenInstrument)) chosenInstrument = "bass";
    renderInstrumentChips();
    if (activeJob) watchJob(activeJob);
    else if (!busyXhr) setBusy(false);
    await refreshJobList();
  }

  async function refreshJobList() {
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
      if (j.memo) {
        const memo = document.createElement("span");
        memo.className = "memo";
        memo.textContent = j.memo;
        a.appendChild(memo);
      }
      const edit = document.createElement("button");
      edit.className = "ghost small";
      edit.type = "button";
      edit.textContent = t("song.edit");
      edit.onclick = () => editSong(j, refreshJobList);
      const del = document.createElement("button");
      del.className = "ghost small";
      del.type = "button";
      del.textContent = t("delete");
      del.onclick = async () => {
        if (!confirm(t("del.confirm"))) return;
        await api("/api/jobs/" + j.id, { method: "DELETE" });
        if (activeJob === j.id) { activeJob = null; clearTimeout(pollTimer); setBusy(false); }
        refreshJobList();
      };
      const btns = document.createElement("div");
      btns.className = "btns";
      btns.append(edit, del);
      li.append(a, btns);
      ul.appendChild(li);
    }
  }

  // ------------------------------------------------------------------ song name & memo
  function showSongInfo(meta) {
    $("#songTitle").textContent = meta.title;
    $("#songMemo").textContent = meta.memo || "";
    $("#songMemo").hidden = !meta.memo;
  }

  let songEditing = null;
  function editSong(job, onSaved) {
    songEditing = { job, onSaved };
    $("#songNameInput").value = job.title || "";
    $("#songMemoInput").value = job.memo || "";
    $("#songError").textContent = "";
    $("#songDialog").showModal();
    $("#songNameInput").focus();
  }
  function setupSongDialog() {
    $("#songCancel").onclick = () => $("#songDialog").close();
    $("#songForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const title = $("#songNameInput").value.trim();
      if (!title) { $("#songError").textContent = t("song.empty"); return; }
      const { job, onSaved } = songEditing;
      $("#songSave").disabled = true;
      try {
        const res = await api("/api/jobs/" + job.id, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ title, memo: $("#songMemoInput").value }),
        });
        job.title = res.title; job.memo = res.memo;
        $("#songDialog").close();
        toast(t("song.saved"));
        if (onSaved) onSaved(job);
      } catch (err) {
        $("#songError").textContent = err.message;
      } finally {
        $("#songSave").disabled = false;
      }
    });
    $("#songEditBtn").onclick = () => { if (player.meta) editSong(player.meta, showSongInfo); };
  }

  // ------------------------------------------------------------------ job / progress
  let pollTimer = null;
  async function openJob(id) {
    clearTimeout(pollTimer);
    let meta;
    try { meta = await api("/api/jobs/" + id); } catch (e) { toast(e.message); location.hash = "#/"; return; }
    if (meta.status !== "done") {
      // Still processing (or failed): stay on the home screen and show it in the upload box.
      activeJob = id;
      location.hash = "#/";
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
    if (gainBack) {
      // Levels live in the Web Audio gains now. The elements' own volume still scales what
      // they feed into the graph, so a 0 left over from before the graph existed (the part
      // slider starts at 0) would keep that track silent forever - reset both to full.
      back.volume = 1; guide.volume = 1;
      gainBack.gain.value = vb; gainGuide.gain.value = vg;
    } else { back.volume = vb; guide.volume = vg; }
    back.muted = false; guide.muted = false;  // levels are set above; never leave a track muted
    showPartWarning();
    $("#guideState").textContent = vg === 0 ? t("player.muted") : vb === 0 ? t("player.solo") : t("player.guide");
    // light the matching listen button (none while the sliders are somewhere in between)
    const mode = vg === 0 && vb > 0 ? "band" : vb === 0 && vg > 0 ? "solo" : vb === 1 && vg === 1 ? "full" : null;
    document.querySelectorAll("#mixMode .chip").forEach((c) => {
      c.classList.toggle("on", c.dataset.mix === mode);
      c.setAttribute("aria-checked", String(c.dataset.mix === mode));
    });
  }
  const isPlaying = () => !back.paused && !back.ended;

  // Say so when the separated part is (nearly) empty - then "My part only" really is quiet.
  function showPartWarning() {
    const el = $("#partWarn");
    const info = player.meta?.instruments?.find((i) => i.name === player.instrument);
    const quiet = info && typeof info.level_db === "number" && info.level_db < -45;
    const listening = parseFloat($("#guideVol").value) > 0;
    el.hidden = !(quiet && listening);
    if (!el.hidden) el.textContent = t("mix.quiet").replace("{inst}", t("inst." + player.instrument)).replace("{db}", Math.round(info.level_db));
  }
  async function play() {
    ensureAudioGraph();
    guide.currentTime = back.currentTime;
    // Start both tracks right here, inside the click. Awaiting anything first would make
    // stricter browsers (Safari/WebKit, Firefox) treat the second play() as autoplay and
    // refuse it - the part track would then stay silent.
    if (actx && actx.state === "suspended") actx.resume().catch(() => {});
    const started = back.play();
    guide.play().catch((e) => console.warn("part track did not start:", e.name));
    try { await started; } catch (e) { toast(e.message); guide.pause(); return; }
    updatePlayBtn();
  }
  // If the part track ever stops while the band plays (refused start, buffering hiccup),
  // put it back in place and start it again.
  let lastKick = 0;
  function keepGuidePlaying(force = false) {
    if (!isPlaying() || !guide.paused || guide.ended || !guide.src) return;
    if (!force && performance.now() - lastKick < 1000) return;
    lastKick = performance.now();
    guide.currentTime = back.currentTime;
    guide.play().catch(() => {});
  }
  function pause() { back.pause(); guide.pause(); updatePlayBtn(); if (rec.active) stopRecording(); }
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
  const player = { meta: null, instrument: null, doc: null, chords: null, lyrics: null, lyricEls: [], systems: [], noteEls: new Map(), loop: { a: null, b: null, on: false } };

  function startPlayer(meta) {
    player.meta = meta;
    showView("player");
    showSongInfo(meta);
    $("#songMeta").textContent = `${Math.round(meta.grid.bpm)} BPM · ${meta.method}`;
    const parts = meta.instruments.filter((i) => INSTRUMENTS.includes(i.name))
      .sort((x, y) => INSTRUMENTS.indexOf(x.name) - INSTRUMENTS.indexOf(y.name));
    const avail = parts.map((i) => i.name);
    let inst = store.get("inst." + meta.id, meta.instrument);
    if (!avail.includes(inst)) inst = avail.includes(meta.instrument) ? meta.instrument : avail[0];
    const box = $("#partChips");
    box.innerHTML = "";
    for (const i of parts) {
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
    $("#takesCount").textContent = "";
    refreshTakes();
    loadChords(meta);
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
    updatePartTools();
    showPartWarning();
    if (name === "vocals") loadLyrics(meta);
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

  // vocals: lyrics instead of tab editing / .tab download, staff always on
  function updatePartTools() {
    const meta = player.meta, name = player.instrument, vocal = name === "vocals";
    $("#editTabBtn").textContent = t(vocal ? "lyr.edit" : "player.editTab");
    $("#downloadTab").textContent = t(vocal ? "lyr.download" : "player.download");
    $("#downloadTab").href = vocal ? `${API}/api/jobs/${meta.id}/lyrics.txt` : `${API}/api/jobs/${meta.id}/tabtext/${name}`;
    $("#downloadTab").setAttribute("download", `${meta.title} - ${vocal ? "lyrics.txt" : name + ".tab"}`);
    $("#staffChk").closest("label").hidden = vocal;
  }

  function setDoc(doc) {
    player.doc = doc;
    updatePartTools();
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
    const vocal = tab.kind === "vocals";
    // vocals: no tab lines, wider columns so lyric syllables fit under the notes
    charW = measureCharWidth(view) * (vocal ? 2 : 1);
    const avail = Math.floor((view.clientWidth - 24) / charW);
    const showStaff = vocal || store.get("showStaff", false);
    const showChords = store.get("showChords", true);
    // leave room for the clef when the staff is shown
    const labelW = Math.max(...tab.tracks.map((tr) => tr.name.length), showStaff ? Math.ceil(34 / charW) : 1);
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
      for (const tr of vocal ? [] : tab.tracks) {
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
      if (showStaff) {
        sys.staff = document.createElement("div");
        sys.staff.className = "staff";
      }
      if (showChords) {
        sys.chordRow = document.createElement("div");
        sys.chordRow.className = "chordrow";
      }
      // tab parts: staff, chords, tab.  vocals (lead-sheet order): bar numbers, chords, staff, lyrics
      if (!vocal) for (const row of [sys.staff, sys.chordRow]) if (row) el.appendChild(row);
      // measure numbers
      const part = document.createElement("div");
      part.className = "tabpart";
      let col = labelW + 1;
      for (const [a, b] of g) {
        const num = document.createElement("span");
        num.className = "mnum";
        num.style.left = col * charW + "px";
        num.textContent = measureNo++;
        part.appendChild(num);
        col += b - a + 1;
      }
      sys.width = col * charW;
      part.appendChild(pre);
      el.appendChild(part);
      if (vocal) {
        part.classList.add("vocalnums");
        sys.lyricRow = document.createElement("div");
        sys.lyricRow.className = "lyricrow";
        for (const row of [sys.chordRow, sys.staff, sys.lyricRow]) if (row) el.appendChild(row);
      }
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
    drawChords();
    if (vocal) drawLyrics();
    if (showStaff) drawStaves();
    drawLoopBands();
    tick(true);
  }

  // ------------------------------------------------------------------ chord symbols
  function loadChords(meta) {
    player.chords = null;
    api(`/api/jobs/${meta.id}/chords`).then((doc) => {
      if (player.meta !== meta) return;
      player.chords = doc.chords || [];
      drawChords();
    }).catch(() => { player.chords = []; drawChords(); });
  }

  function drawChords() {
    const list = player.chords;
    const off = player.doc?.offset_steps || 0;
    for (const sys of player.systems) {
      if (!sys.chordRow) continue;
      sys.chordRow.innerHTML = "";
      if (!list) { sys.chordRow.classList.add("loading"); continue; }
      sys.chordRow.classList.remove("loading");
      let active = null, lastRight = -1;
      for (const c of list) {
        const st = c.step - off;  // song step -> tab step
        if (st <= sys.start) { active = c.name; continue; }
        if (st >= sys.end) break;
        if (active !== null) { addChord(sys, sys.start, active, true); lastRight = colOfStep(sys, sys.start) + active.length; active = null; }
        if (c.name === "N") continue;
        const col = colOfStep(sys, st);
        addChord(sys, st, c.name, false, col <= lastRight);
        lastRight = col + c.name.length;
      }
      if (active !== null) addChord(sys, sys.start, active, true);
    }
  }
  function addChord(sys, step, name, carried, tight) {
    if (name === "N") return;
    const sp = document.createElement("span");
    sp.className = "chord" + (carried ? " carried" : "") + (tight ? " tight" : "");
    sp.style.left = colOfStep(sys, step) * charW + "px";
    sp.textContent = name;
    sys.chordRow.appendChild(sp);
  }

  // ------------------------------------------------------------------ lyrics (vocals)
  function loadLyrics(meta) {
    player.lyrics = null;
    drawLyrics();
    api(`/api/jobs/${meta.id}/lyrics`).then((doc) => {
      if (player.meta !== meta || player.instrument !== "vocals") return;
      player.lyrics = doc;
      drawLyrics();
    }).catch((e) => {
      if (player.meta !== meta) return;
      player.lyrics = { source: "none", items: [], text: "", error: e.message };
      drawLyrics();
    });
  }

  function lyricsBadge() {
    const L = player.lyrics;
    const tune = t("lyr.tune");
    if (!L) return tune + " · " + t("lyr.loading");
    if (L.source === "custom") return tune + " · " + t("lyr.mine");
    if (L.source === "auto") return tune + " · " + t("lyr.auto") + (L.engine ? ` (${L.engine})` : "");
    return tune;
  }

  function drawLyrics() {
    const L = player.lyrics;
    player.lyricEls = [];
    lastLyric = null;
    const rows = player.systems.filter((sys) => sys.lyricRow);
    if (!rows.length) return;
    $("#tabSource").textContent = lyricsBadge();
    for (const sys of rows) sys.lyricRow.innerHTML = "";
    const note = (msg) => {
      const d = document.createElement("div");
      d.className = "lyricnote";
      d.textContent = msg;
      rows[0].lyricRow.appendChild(d);
    };
    if (!L) { note(t("lyr.loadingLong")); return; }
    if (!L.items.length) {
      note(L.error ? L.error : L.source === "none" && !L.can_auto ? t("lyr.noneNoEngine") : t("lyr.none"));
      return;
    }
    const placed = new Map();  // system -> right edge of the last syllable
    for (const it of L.items) {
      const sys = player.systems.find((x) => it.step >= x.start && it.step < x.end);
      if (!sys || !sys.lyricRow) continue;
      const sp = document.createElement("span");
      sp.className = "syl";
      sp.textContent = it.text;
      sys.lyricRow.appendChild(sp);
      // centred under its note, but never on top of the previous syllable
      const w = sp.offsetWidth;
      const left = Math.max((colOfStep(sys, it.step) + 0.5) * charW - w / 2, (placed.get(sys) ?? -Infinity) + 4);
      sp.style.left = left + "px";
      placed.set(sys, left + w);
      player.lyricEls.push({ step: it.step, el: sp });
    }
  }

  // highlight the syllable being sung (it stays lit until the next one)
  let lastLyric = null;
  function tickLyrics(step) {
    const arr = player.lyricEls;
    if (!arr || !arr.length) return;
    let lo = -1, hi = arr.length - 1;
    while (lo < hi) { const m = (lo + hi + 1) >> 1; if (arr[m].step <= step) lo = m; else hi = m - 1; }
    const cur = lo >= 0 ? arr[lo].el : null;
    if (cur === lastLyric) return;
    if (lastLyric) lastLyric.classList.remove("now");
    if (cur) cur.classList.add("now");
    lastLyric = cur;
  }

  function setupLyricsDialog() {
    const dlg = $("#lyricsDialog");
    const busy = (on) => { for (const id of ["#lyricsRecog", "#lyricsSave", "#lyricsReset"]) $(id).disabled = on; };
    const apply = (doc) => { player.lyrics = doc; drawLyrics(); };
    $("#lyricsCancel").onclick = () => dlg.close();
    $("#lyricsForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      busy(true);
      try {
        apply(await api(`/api/jobs/${player.meta.id}/lyrics`, {
          method: "PUT", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text: $("#lyricsText").value }),
        }));
        dlg.close();
        toast(t("saved"));
      } catch (err) { $("#lyricsError").textContent = err.message; }
      finally { busy(false); }
    });
    $("#lyricsReset").onclick = async () => {
      busy(true);
      try {
        const doc = await api(`/api/jobs/${player.meta.id}/lyrics`, { method: "DELETE" });
        apply(doc);
        $("#lyricsText").value = doc.text || "";
      } catch (err) { $("#lyricsError").textContent = err.message; }
      finally { busy(false); }
    };
    $("#lyricsRecog").onclick = async () => {
      busy(true);
      $("#lyricsError").textContent = "";
      const label = $("#lyricsRecog").textContent;
      $("#lyricsRecog").textContent = t("lyr.recognising");
      try {
        const doc = await api(`/api/jobs/${player.meta.id}/lyrics/recognise`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ language: $("#lyricsLang").value }),
        });
        apply(doc);
        if (doc.source === "auto") $("#lyricsText").value = doc.text || "";
        else toast(t("lyr.keptMine"));
      } catch (err) { $("#lyricsError").textContent = err.message; }
      finally { $("#lyricsRecog").textContent = label; busy(false); }
    };
  }
  function openLyricsDialog() {
    const L = player.lyrics || {};
    $("#lyricsText").value = L.text || "";
    $("#lyricsError").textContent = "";
    $("#lyricsRecog").disabled = !L.can_auto;
    $("#lyricsRecog").title = L.can_auto ? "" : t("lyr.noneNoEngine");
    $("#lyricsReset").hidden = L.source !== "custom" || !L.has_auto;
    $("#lyricsDialog").showModal();
  }

  // ------------------------------------------------------------------ standard notation (VexFlow)
  let vexReady = null;
  function ensureVexFlow() {
    if (!vexReady) {
      vexReady = new Promise((resolve, reject) => {
        const sc = document.createElement("script");
        sc.src = "vendor/vexflow-bravura.js";
        sc.onload = resolve;
        sc.onerror = () => { vexReady = null; reject(new Error("VexFlow failed to load")); };
        document.head.appendChild(sc);
      }).then(async () => {
        // Bravura is bundled in this build; no font is fetched from the network.
        if (document.fonts && document.fonts.ready) await document.fonts.ready;
        return window.VexFlow;
      });
    }
    return vexReady;
  }

  const PC = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
  const SPELL = [["c", ""], ["c", "#"], ["d", ""], ["e", "b"], ["e", ""], ["f", ""], ["f", "#"], ["g", ""], ["a", "b"], ["a", ""], ["b", "b"], ["b", ""]];
  // drum line -> [staff position, notehead]
  const DRUM_POS = { BD: ["f/4", ""], FT: ["a/4", ""], T3: ["a/4", ""], SD: ["c/5", ""], T2: ["d/5", ""], T1: ["e/5", ""],
    HH: ["g/5", "x2"], RC: ["f/5", "x2"], CC: ["a/5", "x2"] };

  // Sounding MIDI pitch of every string, read from the tab's string names (bottom string first).
  function stringPitches(tracks, instrument) {
    const strings = tracks.filter((tr) => tr.type === "string");
    const pitches = new Map();
    let prev = null;
    for (let k = strings.length - 1; k >= 0; k--) {
      const m = /^([A-Ga-g])([#b]?)/.exec(strings[k].name.trim());
      if (!m) continue;
      const pc = (PC[m[1].toUpperCase()] + (m[2] === "#" ? 1 : m[2] === "b" ? 11 : 0)) % 12;
      let p;
      if (prev === null) {
        const base = instrument === "bass" ? 28 : 40;  // E1 / E2
        p = base - 6 + ((pc - (base - 6)) % 12 + 12) % 12;
      } else {
        p = prev + 1 + ((pc - prev - 1) % 12 + 12) % 12;
      }
      pitches.set(strings[k], p);
      prev = p;
    }
    return pitches;
  }

  const DURS = [[16, "w"], [12, "hd"], [8, "h"], [6, "qd"], [4, "q"], [3, "8d"], [2, "8"], [1, "16"]];
  const fitDur = (n) => DURS.find(([len]) => len <= n) || DURS[DURS.length - 1];

  async function drawStaves() {
    const doc = player.doc, systems = player.systems;
    let VF;
    try { VF = await ensureVexFlow(); } catch (e) { toast(e.message); return; }
    if (player.doc !== doc || player.systems !== systems) return;  // re-rendered meanwhile
    const tracks = doc.tab.tracks;
    const inst = player.instrument;
    const drums = tracks.some((tr) => tr.type === "drum");
    const pitches = drums ? null : stringPitches(tracks, inst);
    // events: step -> keys;  lengths: step -> note length in steps (sung melody only)
    const events = new Map(), lengths = new Map();
    const spell = (midi) => {
      const [letter, acc] = SPELL[midi % 12];
      const oct = Math.floor(midi / 12) - 1;
      return { key: `${letter}${acc}/${oct}`, acc, line: `${letter}/${oct}`, midi };
    };
    for (const tr of tracks) {
      tr.cells.forEach((c, s) => {
        if (c === null || c === undefined) return;
        let key;
        if (tr.type === "pitch") {
          const midi = parseInt(c, 10);
          if (isNaN(midi)) return;
          key = spell(midi);
          if (tr.durations && tr.durations[s]) lengths.set(s, tr.durations[s]);
        } else if (drums) {
          const pos = DRUM_POS[tr.name.trim().toUpperCase()];
          if (!pos) return;
          key = { key: pos[0] + (pos[1] ? "/" + pos[1] : ""), acc: null, line: pos[0] };
        } else {
          const fret = parseInt(c, 10);
          if (!pitches.has(tr) || isNaN(fret)) return;
          // guitar and bass are written an octave above how they sound
          key = spell(pitches.get(tr) + fret + (inst === "vocals" ? 0 : 12));
        }
        if (!events.has(s)) events.set(s, []);
        const arr = events.get(s);
        if (!arr.some((k) => k.key === key.key)) arr.push(key);
      });
    }
    let clef = "treble", clefMod;
    if (drums) clef = "percussion";
    else if (inst === "bass") clef = "bass";
    else if (inst === "vocals") {
      const all = [...events.values()].flat().map((k) => k.midi).sort((a, b) => a - b);
      if (all.length && all[all.length >> 1] < 57) clef = "bass";
    } else clefMod = "8vb";
    const restKey = clef === "bass" ? "d/3" : "b/4";
    const color = getComputedStyle(document.documentElement).getPropertyValue("--tab-text").trim() || "#222";
    const scale = Math.min(0.8, Math.max(0.55, charW / 11.5));

    for (const sys of systems) {
      if (!sys.staff) continue;
      sys.staff.innerHTML = "";
      const W = sys.width + charW, H = Math.ceil(100 * scale);  // room for ledger lines above/below
      sys.staff.style.height = H + "px";
      const renderer = new VF.Renderer(sys.staff, VF.Renderer.Backends.SVG);
      renderer.resize(W, H);
      const ctx = renderer.getContext();
      ctx.scale(scale, scale);
      ctx.setFillStyle(color); ctx.setStrokeStyle(color);
      const stave = new VF.Stave(0, -14, (sys.width - charW / 2) / scale);
      stave.setBegBarType(VF.Barline.type.NONE).setEndBarType(VF.Barline.type.NONE);
      stave.addClef(clef, "default", clefMod);
      stave.setStyle({ fillStyle: color, strokeStyle: color });
      stave.setContext(ctx).draw();
      // barlines exactly over the tab's "|" columns
      const y0 = stave.getYForLine(0), y1 = stave.getYForLine(4);
      let col = sys.labelW;
      for (const [a, b] of sys.measures) {
        col += b - a + 1;
        const x = (col + 0.5) * charW / scale;
        ctx.beginPath(); ctx.moveTo(x, y0); ctx.lineTo(x, y1); ctx.stroke();
      }
      const firstBar = (sys.labelW + 0.5) * charW / scale;
      ctx.beginPath(); ctx.moveTo(firstBar, y0); ctx.lineTo(firstBar, y1); ctx.stroke();

      const placed = [];
      const place = (note, step, centerCol) => {
        note.setStave(stave).setContext(ctx);
        note.setStyle({ fillStyle: color, strokeStyle: color });
        const tc = new VF.TickContext();
        tc.addTickable(note).preFormat();
        const headW = note.getGlyphWidth ? note.getGlyphWidth() : 10;
        tc.setX((centerCol + 0.5) * charW / scale - headW / 2 - stave.getNoteStartX());
        placed.push({ note, step });
      };
      for (const [a, b] of sys.measures) {
        const onsets = [...events.keys()].filter((s) => s >= a && s < b).sort((x, y) => x - y);
        if (!onsets.length) {
          const r = new VF.StaveNote({ keys: [clef === "bass" ? "f/3" : "d/5"], duration: "wr", clef });
          place(r, a, colOfStep(sys, a) + (b - a) / 2 - 0.5);
          continue;
        }
        // rests before the first note
        let pos = a;
        while (pos < onsets[0]) {
          const [len, d] = fitDur(onsets[0] - pos);
          const r = new VF.StaveNote({ keys: [restKey], duration: d + "r", clef });
          if (d.endsWith("d")) VF.Dot.buildAndAttach([r], { all: true });
          place(r, pos, colOfStep(sys, pos));
          pos += len;
        }
        const seen = new Map();  // accidentals already shown in this bar, per staff line
        const beatGroups = [];
        onsets.forEach((s, k) => {
          const next = k + 1 < onsets.length ? onsets[k + 1] : b;
          const [len, d] = fitDur(lengths.has(s) ? Math.min(lengths.get(s), next - s) : next - s);
          const keys = events.get(s).slice().sort((x, y) => (x.midi || 0) - (y.midi || 0));
          const note = new VF.StaveNote({ keys: keys.map((k2) => k2.key), duration: d, clef, autoStem: !drums, stemDirection: drums ? 1 : undefined });
          keys.forEach((k2, i) => {
            if (drums) return;
            const shown = seen.get(k2.line) ?? "";
            if (shown !== k2.acc) {
              note.addModifier(new VF.Accidental(k2.acc || "n"), i);
              seen.set(k2.line, k2.acc);
            }
          });
          if (d.endsWith("d")) VF.Dot.buildAndAttach([note], { all: true });
          place(note, s, colOfStep(sys, s));
          if (lengths.has(s)) {  // sung melody: rests until the next note
            for (let p = s + len; p < next;) {
              const [rl, rd] = fitDur(next - p);
              const r = new VF.StaveNote({ keys: [restKey], duration: rd + "r", clef });
              if (rd.endsWith("d")) VF.Dot.buildAndAttach([r], { all: true });
              place(r, p, colOfStep(sys, p));
              p += rl;
            }
          }
          if (len < 4) {
            const beat = Math.floor((s - a) / 4);
            const last = beatGroups[beatGroups.length - 1];
            if (last && last.beat === beat && last.end === s) { last.notes.push(note); last.end = s + len; }
            else beatGroups.push({ beat, notes: [note], end: s + len });
          }
        });
        for (const grp of beatGroups) {
          if (grp.notes.length < 2) continue;
          const beam = new VF.Beam(grp.notes, !drums);
          beam.setStyle({ fillStyle: color, strokeStyle: color });
          sys.beams = (sys.beams || []).concat(beam);
        }
      }
      for (const { note } of placed) note.draw();
      for (const beam of sys.beams || []) beam.setContext(ctx).draw();
      sys.beams = null;
    }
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
    const rect = sys.el.getBoundingClientRect();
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

    keepGuidePlaying();
    // keep the guide track aligned with the backing track
    if (isPlaying() && !guide.paused && performance.now() - lastSync > 1000 && Math.abs(guide.currentTime - now) > 0.08) {
      guide.currentTime = now;
      lastSync = performance.now();
    }

    if (!player.doc) return;
    const step = tabStepAt(now + 0.02);
    tickLyrics(step);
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
      if (player.instrument === "vocals") { openLyricsDialog(); return; }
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
    // one tap: band without my part / the original / my part alone (to check what it should sound like)
    const MIX = { band: [1, 0], full: [1, 1], solo: [0, 1] };
    $("#mixMode").addEventListener("click", (e) => {
      const b = e.target.closest("[data-mix]");
      if (!b) return;
      [$("#backVol").value, $("#guideVol").value] = MIX[b.dataset.mix];
      applyVolumes();
      keepGuidePlaying(true);  // this click may be what a strict browser needs to start it
    });
    back.addEventListener("ended", () => { guide.pause(); updatePlayBtn(); if (rec.active) stopRecording(); });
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
    window.addEventListener("taband-theme", () => { if (!$("#view-player").hidden && player.doc && store.get("showStaff", false)) renderTab(); });
    for (const [id, key, def] of [["#chordChk", "showChords", true], ["#staffChk", "showStaff", false]]) {
      $(id).checked = store.get(key, def);
      $(id).onchange = () => { store.set(key, $(id).checked); if (player.doc) renderTab(); };
    }
    if ("mediaSession" in navigator) {
      navigator.mediaSession.setActionHandler("play", play);
      navigator.mediaSession.setActionHandler("pause", pause);
    }
    applyVolumes();
  }

  // ------------------------------------------------------------------ recording
  // Two takes are recorded at once: "mic" (just you) and "mix" (you + what you hear).
  const rec = { active: false, starting: false, stream: null, recorders: [], parts: {}, dest: null, micSrc: null, start: 0, t0: 0, timer: null, jobId: null };

  function pickMime() {
    if (!window.MediaRecorder || !MediaRecorder.isTypeSupported) return "";
    for (const m of ["audio/webm;codecs=opus", "audio/mp4", "audio/webm", "audio/ogg;codecs=opus"]) if (MediaRecorder.isTypeSupported(m)) return m;
    return "";
  }
  const extFor = (mime) => (/mp4|aac/.test(mime) ? ".m4a" : /ogg/.test(mime) ? ".ogg" : ".webm");

  function updateRecBtn() {
    const b = $("#recBtn");
    b.classList.toggle("on", rec.active);
    b.classList.toggle("waiting", rec.starting && !rec.active);
    b.setAttribute("aria-pressed", String(rec.active));
    $("#recLabel").textContent = rec.active ? `${t("rec.stop")} ${fmt((performance.now() - rec.t0) / 1000)}` : t("rec.start");
  }

  async function startRecording() {
    if (rec.active || rec.starting) return;
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) { toast(t("rec.https")); return; }
    if (!window.MediaRecorder) { toast(t("rec.unsupported")); return; }
    rec.starting = true;
    updateRecBtn();
    $("#recLabel").textContent = t("rec.waiting");
    const hint = setTimeout(() => { if (rec.starting) toast(t("rec.allow")); }, 600);
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false } });
    } catch (e) {
      clearTimeout(hint);
      rec.starting = false;
      updateRecBtn();
      toast(t("rec.denied") + ` (${e.name})`);
      return;
    }
    clearTimeout(hint);
    ensureAudioGraph();
    if (actx && actx.state === "suspended") await actx.resume();
    const streams = { mic: stream };
    if (actx && actx.createMediaStreamDestination) {
      rec.dest = actx.createMediaStreamDestination();
      gainBack.connect(rec.dest);
      gainGuide.connect(rec.dest);
      rec.micSrc = actx.createMediaStreamSource(stream);
      rec.micSrc.connect(rec.dest);  // not to the speakers: no feedback
      streams.mix = rec.dest.stream;
    }
    const mime = pickMime();
    rec.parts = {};
    rec.recorders = Object.entries(streams).map(([kind, st]) => {
      const r = new MediaRecorder(st, mime ? { mimeType: mime } : undefined);
      rec.parts[kind] = [];
      r.ondataavailable = (e) => { if (e.data && e.data.size) rec.parts[kind].push(e.data); };
      return [kind, r];
    });
    rec.stream = stream;
    rec.jobId = player.meta.id;
    rec.instrument = player.instrument;
    rec.start = back.currentTime;
    rec.t0 = performance.now();
    rec.recorders.forEach(([, r]) => r.start(1000));
    rec.active = true;
    rec.starting = false;
    updateRecBtn();
    rec.timer = setInterval(updateRecBtn, 500);
    if (!isPlaying()) await play();
  }

  async function stopRecording() {
    if (!rec.active) return;
    rec.active = false;
    clearInterval(rec.timer);
    updateRecBtn();
    const recorders = rec.recorders;
    await Promise.all(recorders.map(([, r]) => new Promise((res) => {
      if (r.state === "inactive") return res();
      r.onstop = res; r.stop();
    })));
    rec.stream.getTracks().forEach((tr) => tr.stop());
    if (rec.dest) {
      try { gainBack.disconnect(rec.dest); gainGuide.disconnect(rec.dest); rec.micSrc.disconnect(); } catch { /* already gone */ }
    }
    rec.dest = rec.micSrc = rec.stream = null;
    const secs = (performance.now() - rec.t0) / 1000;
    if (secs < 1.5) { toast(t("rec.tooShort")); return; }
    const fd = new FormData();
    for (const [kind, r] of recorders) {
      const type = r.mimeType || pickMime() || "audio/webm";
      fd.append(kind, new Blob(rec.parts[kind], { type }), kind + extFor(type));
    }
    fd.append("instrument", rec.instrument || "");
    fd.append("start", String(rec.start));
    fd.append("duration", String(secs));
    toast(t("rec.saving"));
    try {
      await api(`/api/jobs/${rec.jobId}/recordings`, { method: "POST", body: fd });
      toast(t("rec.saved"));
    } catch (e) { toast(e.message); }
    if (player.meta && player.meta.id === rec.jobId) refreshTakes();
  }

  async function refreshTakes() {
    const id = player.meta?.id;
    if (!id) return [];
    let takes = [];
    try { takes = await api(`/api/jobs/${id}/recordings`); } catch { /* keep empty */ }
    if (player.meta?.id !== id) return takes;
    $("#takesCount").textContent = takes.length ? `(${takes.length})` : "";
    if ($("#takesDialog").open) renderTakes(takes);
    return takes;
  }

  function renderTakes(takes) {
    const id = player.meta.id;
    const ul = $("#takesList");
    ul.innerHTML = "";
    $("#takesEmpty").hidden = takes.length > 0;
    for (const tk of takes) {
      const base = `${API}/api/jobs/${id}/recordings/${tk.id}/`;
      const li = document.createElement("li");
      const head = document.createElement("div");
      head.className = "head";
      const name = document.createElement("input");
      name.value = tk.name || `${t("rec.take")} ${tk.number}`;
      name.setAttribute("aria-label", "name");
      name.onchange = () => api(`/api/jobs/${id}/recordings/${tk.id}`, {
        method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: name.value }),
      }).catch((e) => toast(e.message));
      const info = document.createElement("span");
      info.className = "muted small";
      const when = new Date(tk.created).toLocaleString(lang === "ko" ? "ko-KR" : undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
      info.textContent = `${when} · ${fmt(tk.duration)} · ${t("inst." + tk.instrument) || ""} · ${t("rec.from")} ${fmt(tk.start)}`;
      head.append(name, info);
      li.appendChild(head);
      const kinds = ["mix", "mic"].filter((k) => tk.files[k]);
      const audio = document.createElement("audio");
      audio.controls = true; audio.preload = "none";
      audio.src = base + kinds[0];
      audio.addEventListener("play", pause);  // don't fight the band player
      li.appendChild(audio);
      const acts = document.createElement("div");
      acts.className = "acts";
      if (kinds.length > 1) {
        for (const k of kinds) {
          const b = document.createElement("button");
          b.type = "button"; b.className = "chip"; b.textContent = t("rec." + k);
          b.setAttribute("aria-pressed", String(k === kinds[0]));
          b.onclick = () => {
            acts.querySelectorAll(".chip").forEach((c) => c.setAttribute("aria-pressed", String(c === b)));
            const playing = !audio.paused;
            audio.src = base + k;
            if (playing) audio.play().catch(() => {});
          };
          acts.appendChild(b);
        }
      }
      for (const k of kinds) {
        const a = document.createElement("a");
        a.className = "ghost small btn"; a.href = base + k + "?download=1";
        a.textContent = t(k === "mix" ? "rec.dlMix" : "rec.dlMic");
        acts.appendChild(a);
      }
      const del = document.createElement("button");
      del.type = "button"; del.className = "ghost small"; del.textContent = t("delete");
      del.onclick = async () => {
        if (!confirm(t("rec.del"))) return;
        try { await api(`/api/jobs/${id}/recordings/${tk.id}`, { method: "DELETE" }); } catch (e) { toast(e.message); }
        refreshTakes();
      };
      acts.appendChild(del);
      li.appendChild(acts);
      ul.appendChild(li);
    }
  }

  function setupRecording() {
    $("#recBtn").onclick = () => (rec.active ? (stopRecording(), pause()) : startRecording());
    $("#takesBtn").onclick = async () => {
      const dlg = $("#takesDialog");
      renderTakes([]);
      $("#takesEmpty").hidden = true;
      dlg.showModal();
      renderTakes(await refreshTakes());
    };
    $("#takesDialog").addEventListener("close", () => $("#takesList").querySelectorAll("audio").forEach((a) => a.pause()));
    updateRecBtn();
  }

  // ------------------------------------------------------------------ routing
  function route() {
    const m = location.hash.match(/^#\/job\/([0-9a-f]+)/);
    if (m) openJob(m[1]);
    else { pause(); loadHome(); }
  }

  $("#themeBtn").onclick = toggleTheme;
  if (darkQuery && darkQuery.addEventListener) darkQuery.addEventListener("change", () => { updateThemeBtn(); window.dispatchEvent(new Event("taband-theme")); });
  $("#langBtn").onclick = () => {
    lang = lang === "ko" ? "en" : "ko";
    store.set("lang", lang);
    applyI18n();
    if ($("#view-player").hidden) { route(); return; }
    document.querySelectorAll("#partChips .chip").forEach((c) => { c.textContent = t("inst." + c.dataset.inst); });
    if (player.doc) setDoc(player.doc);
    applyVolumes();
    updateRecBtn();
  };

  applyI18n();
  setupHome();
  setupTransport();
  setupEditor();
  setupRecording();
  setupSongDialog();
  setupLyricsDialog();
  window.addEventListener("hashchange", route);
  route();
  requestAnimationFrame(loop);

  if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost" || location.hostname === "127.0.0.1")) {
    navigator.serviceWorker.register("sw.js").catch(() => {});
  }
})();
