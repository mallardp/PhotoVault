// PhotoVault UI — vanilla JS, no build step, works offline.

/* ================================================================ helpers */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const main = $("#main");

const ICONS = {
  camera: '<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>',
  download: '<path d="M12 4v11m0 0-4.5-4.5M12 15l4.5-4.5M5 19h14"/>',
  shuffle: '<path d="M3 7h4l10 10h4M3 17h4l3-3m4-4 3-3h4M18 4l3 3-3 3M18 14l3 3-3 3"/>',
  archive: '<rect x="3" y="4" width="18" height="5" rx="1.5"/><path d="M5 9v10h14V9M10 13h4"/>',
  settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
  phone: '<rect x="6.5" y="2.5" width="11" height="19" rx="2.5"/><path d="M11 18.5h2"/>',
  folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  folderOpen: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h7a2 2 0 0 1 2 2v1M3 7v10a2 2 0 0 0 2 2h12.5a2 2 0 0 0 1.9-1.4L21.5 12a1.5 1.5 0 0 0-1.4-2H7.6a2 2 0 0 0-1.9 1.4L3 19"/>',
  drive: '<rect x="3" y="13" width="18" height="7" rx="2"/><path d="M5 13 7.5 5h9L19 13M7 16.5h.01"/>',
  chev: '<path d="m9 6 6 6-6 6"/>',
  check: '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
  x: '<path d="M6 6l12 12M18 6 6 18"/>',
  image: '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="9.5" r="1.8"/><path d="m21 16-5-5-9 9"/>',
  video: '<rect x="3" y="6" width="13" height="12" rx="2"/><path d="m16 10 5-3v10l-5-3"/>',
  pin: '<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
  calendar: '<rect x="3.5" y="5" width="17" height="15" rx="2"/><path d="M3.5 10h17M8 3v4m8-4v4"/>',
  globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.8 3 2.8 15 0 18M12 3c-2.8 3-2.8 15 0 18"/>',
  lock: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
  undo: '<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
  refresh: '<path d="M20 11a8 8 0 0 0-14.8-4M4 4v4h4M4 13a8 8 0 0 0 14.8 4M20 20v-4h-4"/>',
  merge: '<path d="M7 4v4a5 5 0 0 0 5 5 5 5 0 0 1 5 5v2M17 4v4a5 5 0 0 1-3 4.6M4 7l3-3 3 3"/>',
  alert: '<path d="M12 4 2.5 20h19z"/><path d="M12 10v4.5M12 17.5h.01"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 7.5h.01"/>',
  copy: '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>',
  file: '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  usb: '<path d="M12 3v14M9 6l3-3 3 3M7 11v2l5 3 5-3v-2M12 17a2 2 0 1 0 0 4 2 2 0 0 0 0-4z"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4M2 12h2m16 0h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  eye: '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  layers: '<path d="m12 3 9 5-9 5-9-5z"/><path d="m3 13 9 5 9-5"/>',
  star: '<path d="m12 3.5 2.6 5.3 5.9.9-4.3 4.1 1 5.8-5.2-2.7-5.2 2.7 1-5.8-4.3-4.1 5.9-.9z"/>',
  screen: '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
  external: '<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
};
const icon = (n, cls = "") => `<svg class="i ${cls}" viewBox="0 0 24 24">${ICONS[n] || ""}</svg>`;
$$("[data-icon]").forEach(el => (el.innerHTML = icon(el.dataset.icon)));

import { t as tr, setLang, lang, LANGS, locale, num, plural, bytes } from "/i18n.js";
const t = tr;

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const dur = s => {
  if (s == null) return "—";
  s = Math.round(s);
  if (s < 60) return `${s}s`;
  if (s < 3600) return `${Math.floor(s / 60)}m ${String(s % 60).padStart(2, "0")}s`;
  return `${Math.floor(s / 3600)}h ${String(Math.floor((s % 3600) / 60)).padStart(2, "0")}m`;
};
const fmtDate = iso => iso ? new Date(iso).toLocaleString(locale(), { dateStyle: "medium", timeStyle: "short" }) : "—";

async function api(method, url, body) {
  const r = await fetch(url, { method, headers: body ? { "Content-Type": "application/json" } : {}, body: body ? JSON.stringify(body) : undefined });
  if (!r.ok) {
    let d = r.statusText;
    try { d = (await r.json()).detail || d; } catch { }
    throw new Error(typeof d === "string" ? d : JSON.stringify(d));
  }
  const ct = r.headers.get("content-type") || "";
  return ct.includes("json") ? r.json() : r.text();
}

function toast(msg, kind = "info", ms = 4500) {
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.innerHTML = `${icon(kind === "bad" ? "alert" : kind === "ok" ? "check" : "info")}<div>${esc(t(msg))}</div>`;
  $("#toasts").append(el);
  setTimeout(() => el.remove(), ms);
}

/* ================================================================ state */
const S = {
  view: "import",
  status: null,
  devices: [],
  profile: null,
  imp: { kind: "adb", serial: "", phonePath: "/sdcard/DCIM/Camera", localPath: "", dest: "" },
  reo: { source: "", inplace: true, dest: "" },
  vaultPath: "",
  vaultInfo: null,
  job: null,
  plan: null,
  sel: { path: "", filter: null },
  open: new Set(),
  es: null,
  replanning: false,
  apply: { operation: "copy", verify: false, cleanup_empty_dirs: true },
};

const get = (o, path) => path.split(".").reduce((a, k) => a?.[k], o);
const set = (o, path, v) => { const ks = path.split("."); const last = ks.pop(); ks.reduce((a, k) => a[k], o)[last] = v; };

/* ================================================================ boot */
async function boot() {
  try {
    const theme = localStorage.getItem("pv-theme");
    if (theme) document.documentElement.dataset.theme = theme;
    else if (matchMedia("(prefers-color-scheme: light)").matches) document.documentElement.dataset.theme = "light";
  } catch { }
  S.status = await api("GET", "/api/status");
  setLang(S.status.app.language || ((navigator.language || "").toLowerCase().startsWith("fr") ? "fr" : "en"));
  translateShell();
  S.profile = await api("GET", `/api/profiles/${encodeURIComponent(S.status.app.last_profile || "default")}`);
  const p = S.profile;
  if (p.last_source_kind === "local") { S.imp.kind = "local"; S.imp.localPath = p.last_source; }
  else if (p.last_source) S.imp.phonePath = p.last_source;
  S.imp.dest = p.last_destination || "";
  S.vaultPath = p.last_destination || "";
  S.apply = { ...S.apply, ...p.apply };
  $$(".nav").forEach(b => b.onclick = () => go(b.dataset.view));
  go("import");
  pollDevices();
  setInterval(pollDevices, 3000);
}

/** Static texts of index.html (sidebar) */
function translateShell() {
  $$("[data-t]").forEach(el => { el.dataset.t ||= el.textContent.trim(); el.textContent = t(el.dataset.t); });
}

function go(view) {
  const jobView = S.job && (S.job.kind === "reorganize" ? "reorganize" : "import");
  if (S.job && view === jobView) view = "job";
  if (S.job && ["running"].includes(S.job.state) && !["vault", "settings"].includes(view) && view !== "job") {
    view = "job";
  }
  S.view = view;
  $$(".nav").forEach(b => b.classList.toggle("active", b.dataset.view === view || (view === "job" && b.dataset.view === (S.job?.kind === "reorganize" ? "reorganize" : "import"))));
  render();
}

function render() {
  const v = S.view;
  if (v === "import") return renderImport();
  if (v === "reorganize") return renderReorganize();
  if (v === "vault") return renderVault();
  if (v === "settings") return renderSettings();
  if (v === "job") return renderJob();
}

/* ================================================================ devices */
async function pollDevices() {
  const chip = $("#deviceChip");
  if (!S.status?.adb?.ok) {
    chip.innerHTML = `<span class="dot warn"></span><div><b>${t("ADB not found")}</b><span class="dim">${t("Set it in Settings")}</span></div>`;
    return;
  }
  try {
    const { devices } = await api("GET", "/api/adb/devices");
    const changed = JSON.stringify(devices) !== JSON.stringify(S.devices);
    S.devices = devices;
    const d = devices.find(x => x.state === "device") || devices[0];
    if (d && !S.imp.serial && d.state === "device") S.imp.serial = d.serial;
    if (S.imp.serial && !devices.some(x => x.serial === S.imp.serial)) S.imp.serial = d?.state === "device" ? d.serial : "";
    chip.innerHTML = d
      ? `<span class="dot ${d.state === "device" ? "ok" : "warn"}"></span><div><b>${esc(d.model || d.serial)}</b><span class="dim">${d.state === "device" ? t("Connected") : d.state === "unauthorized" ? t("Allow USB debugging") : esc(d.state)}</span></div>`
      : `<span class="dot"></span><div><b>${t("No phone")}</b><span class="dim">${t("Plug in via USB")}</span></div>`;
    if (changed && S.view === "import") renderDeviceBox();
  } catch {
    chip.innerHTML = `<span class="dot warn"></span><div><b>${t("ADB error")}</b><span class="dim">${t("Retrying…")}</span></div>`;
  }
}

/* ================================================================ options form */
function bindInputs(root, onChange) {
  root.addEventListener("input", e => handle(e, false));
  root.addEventListener("change", e => handle(e, true));
  function handle(e, committed) {
    const el = e.target.closest("[data-k]");
    if (!el) return;
    let v = el.type === "checkbox" ? el.checked : el.value;
    if (el.dataset.t === "int") v = parseInt(v || "0", 10);
    if (!el.dataset.k.includes(":")) { onChange?.(el, committed); return; }
    const [scope, ...rest] = el.dataset.k.split(":");
    const target = scope === "p" ? S.profile : scope === "imp" ? S.imp : scope === "reo" ? S.reo : scope === "apply" ? S.apply : S;
    set(target, rest.join(":"), v);
    const out = el.dataset.out && $(el.dataset.out, root);
    if (out) out.textContent = v;
    refreshOptionVisuals(root);
    onChange?.(el, committed);
  }
}

const sel = (k, opts, val) => `<select class="input" data-k="${k}">${opts.map(([v, l]) => `<option value="${esc(v)}" ${v === val ? "selected" : ""}>${esc(t(l))}</option>`).join("")}</select>`;
const tog = (k, val, title, sub) => `<label class="toggle"><input type="checkbox" data-k="${k}" ${val ? "checked" : ""}><span class="sw"></span><span><b>${t(title)}</b>${sub ? `<small>${t(sub)}</small>` : ""}</span></label>`;

const LAYOUTS = [
  ["year/country/region/city", "Year / Country / Region / City"],
  ["year/country/city", "Year / Country / City"],
  ["year/month/country/city", "Year / Month / Country / City"],
  ["year/month", "Year / Month"],
];
const SKIP = [["hash", "Same content already in vault (recommended)"], ["name+size", "Same name & size at destination (fast)"], ["off", "Copy everything"]];

function renamePresets(cur) {
  const pr = Object.entries(S.status.rename_presets).map(([k, v]) => [k, v]);
  if (!pr.some(([k]) => k === cur)) pr.push([cur, cur]);
  return pr;
}

/* ---------------------------------------------------------------- options, grouped by topic
   Same sections in the Import / Reorganize page (tiles) and in the preview (tabs). */
const OPT_SECTIONS = [
  ["folders", "layers", "Folders"],
  ["names", "file", "Names"],
  ["places", "pin", "Location"],
  ["apps", "screen", "Apps & screenshots"],
  ["favorites", "star", "Favorites"],
  ["duplicates", "copy", "Duplicates"],
];
const VSPLIT = [
  ["off", "layers", "With the photos", "2024 › France › Paris"],
  ["year", "image", "Separate in each year", "2024 › Photos | Videos › France"],
  ["end", "video", "Videos subfolder", "2024 › France › Paris › Videos"],
];
const LAYOUT_PARTS = {
  "year/country/region/city": ["2024", "France", "Île-de-France", "Paris"],
  "year/country/city": ["2024", "France", "Paris"],
  "year/month/country/city": ["2024", "08 - August", "France", "Paris"],
  "year/month": ["2024", "08 - August"],
};

function examplePath(p, video) {
  const parts = [...(LAYOUT_PARTS[p.layout] || LAYOUT_PARTS["year/country/region/city"])];
  if (p.video_split === "year") parts.splice(1, 0, video ? "Videos" : "Photos");  // always after the date
  else if (p.video_split === "end" && video) parts.push("Videos");
  return parts;
}

function exampleName(pattern, video) {
  const v = { YYYY: "2024", MM: "08", DD: "15", hh: "14", mm: "30", ss: "12", name: "PXL_20240815_143012", source: video ? "Video" : "Photo" };
  return (pattern || "{name}").replace(/\{(YYYY|MM|DD|hh|mm|ss|name|source)\}/g, (m, k) => v[k]) + (video ? ".mp4" : ".jpg");
}

const pathHTML = (parts, file) =>
  `<span class="pth">${parts.map(x => `<span>${esc(x)}</span>`).join("<i>›</i><wbr>")}${file ? `<i>›</i><wbr><b>${esc(file)}</b>` : ""}</span>`;

function exampleHTML(p, full) {
  const rows = [
    ["image", examplePath(p, false), exampleName(p.rename_pattern, false)],
    ["video", examplePath(p, true), exampleName(p.rename_pattern, true)],
  ];
  if (full) {  // the folders beside them, at the top of each year
    if (p.separate_special) rows.push(["screen", ["2024", "Screenshots"], "2024_12_05_Screenshot_125420.png"]);
    if (p.favorites?.enabled) rows.push(["star", ["2024", "Favorites", "Holidays"], exampleName(p.rename_pattern, false)]);
  }
  return rows.map(([ic, parts, file]) => `<div class="ex-row">${icon(ic)}${pathHTML(parts, file)}</div>`).join("");
}

/** Re-draw the parts of the options that illustrate the current choices. */
function refreshOptionVisuals(root = document) {
  const p = S.profile?.plan;
  if (!p) return;
  $$("[data-ex]", root).forEach(el => (el.innerHTML = exampleHTML(p, el.dataset.ex === "full")));
  $$(".opill input", root).forEach(i => i.closest(".opill").classList.toggle("on", i.checked));
}

/* compact building blocks: one setting per row, label on the left, control on the right
   (stacked in the narrow preview pane) */
const pills = (name, k, opts, cur) => `<div class="opills">${opts.map(([v, l, ic]) => `<label class="opill ${v === cur ? "on" : ""}">
    <input type="radio" name="${name}" data-k="${k}" value="${esc(v)}" ${v === cur ? "checked" : ""}>${ic ? icon(ic) : ""}<span>${t(l)}</span></label>`).join("")}</div>`;
const orow = (label, control, hint, cls = "") =>
  `<div class="orow ${cls}"><div class="ol">${t(label)}${hint ? `<small>${t(hint)}</small>` : ""}</div><div class="oc">${control}</div></div>`;
const swOnly = (k, val) => `<label class="toggle"><input type="checkbox" data-k="${k}" ${val ? "checked" : ""}><span class="sw"></span></label>`;
const swRow = (label, k, val, hint) => orow(label, swOnly(k, val), hint, "sw-row");
const slider = (k, val, min, max, step, unit, out) => `<div class="sl">
    <input type="range" min="${min}" max="${max}" step="${step}" value="${val}" data-k="${k}" data-t="int" data-out="#${out}">
    <b id="${out}">${val}</b><span class="dim">${t(unit)}</span></div>`;
const exBox = (inner, full) => `<div class="ex"><div class="ex-h">${t("Example")}</div>${full === undefined ? inner : `<div data-ex="${full ? "full" : ""}">${inner}</div>`}</div>`;

function sectionBody(id, mode) {
  const p = S.profile.plan, live = mode === "pane";
  switch (id) {
    case "folders":
      return `
        ${orow("Folder layout", pills(`lay-${mode}`, "p:plan.layout", LAYOUTS, p.layout))}
        ${orow("Videos", pills(`vs-${mode}`, "p:plan.video_split", VSPLIT.map(([v, ic, l]) => [v, l, ic]), p.video_split),
          "Video folders only appear where there are videos.")}
        ${orow("City folder from", slider("p:plan.min_photos_per_city", p.min_photos_per_city, 1, 30, 1, "photos", `mpc-${mode}`),
          "Smaller cities stay grouped in their region folder")}
        ${live ? "" : swRow("Include videos", "p:scan.include_videos", S.profile.scan.include_videos, "MP4 / MOV dated from their container metadata")}
        ${exBox(exampleHTML(p, true), true)}`;
    case "names":
      return `
        ${orow("File names", sel("p:plan.rename_pattern", renamePresets(p.rename_pattern), p.rename_pattern))}
        ${swRow("Use file date when nothing better", "p:plan.use_mtime_fallback", p.use_mtime_fallback, "Otherwise those files go to Unknown_Date")}
        ${exBox(exampleHTML(p), false)}
        <div class="hint">${t("Screenshots and app files are always named like 2024_12_05_Screenshot_125420.png. Files taken the same second get _1, _2…")}</div>`;
    case "places":
      return `
        ${orow("Place names", pills(`geo-${mode}`, "p:plan.geocoding", [["offline", "Offline", "lock"], ["online", "Online · OpenStreetMap", "globe"]], p.geocoding),
          "Offline is private and instant, online is more precise.")}
        ${orow("Borrow GPS within", slider("p:plan.gps_borrow_minutes", p.gps_borrow_minutes, 0, 240, 5, "min", `bgm-${mode}`),
          "Places photos without GPS (e.g. some videos, photos shot indoors). 0 = off")}
        ${live ? `<div id="countryRules" style="display:flex;flex-direction:column"></div><div id="merges"></div>`
          : `<div class="hint">${t("In the preview, you can choose the city folders of each country and merge nearby towns.")}</div>`}`;
    case "apps":
      return `
        ${swRow("Keep screenshots and app files apart", "p:plan.separate_special", p.separate_special, "WhatsApp, Instagram, downloads… and screenshots get their own folders in each year, without places.")}
        ${exBox(`<div class="ex-row">${icon("layers")}${pathHTML(["2024", "Media", "Pictures"], "2024_08_15_WhatsApp_093044.jpg")}</div>
          <div class="ex-row">${icon("screen")}${pathHTML(["2024", "Screenshots"], "2024_12_05_Screenshot_125420.png")}</div>`)}
        ${live ? `<div id="appsBox"></div>` : ""}
        <div><button class="btn sm" data-special-edit>${icon("settings")}${t("Edit the list of apps and folders")}</button></div>`;
    case "favorites":
      return `
        ${swRow("Copy favorites to a Favorites folder", "p:plan.favorites.enabled", p.favorites.enabled, "Extra copies of your phone albums and starred photos. Originals still go to their normal folder.")}
        ${exBox(`<div class="ex-row">${icon("star")}${pathHTML(["2025", "Favorites", "Chongqing Best"], "2025_12_18_Photo_101158.jpg")}</div>
          <div class="ex-row">${icon("star")}${pathHTML(["2025", "Favorites", "Starred"], "2025_08_23_Photo_114012.jpg")}</div>`)}
        ${live ? `<div id="favOpts" style="display:flex;flex-direction:column"></div>` : ""}`;
    case "duplicates":
      return `
        ${orow("Skip files already in the vault", sel("p:plan.skip_existing", SKIP, p.skip_existing))}
        ${swRow("Skip exact duplicates within the source", "p:plan.skip_batch_duplicates", p.skip_batch_duplicates, "Only one copy is imported, others are listed")}
        ${live ? `<div id="simBox" style="display:flex;flex-direction:column;gap:10px"></div>`
          : `<div class="hint">${icon("eye")} ${t("Similar photos (bursts, edited or resized copies) can be compared and chosen in the preview, before anything is copied.")}</div>`}`;
  }
  return "";
}

/** The topic shown, remembered between the Import / Reorganize card and the preview pane. */
function currentOptTab() {
  let cur = S.optTab;
  if (!cur) { try { cur = localStorage.getItem("pv-opt-tab"); } catch { } }
  if (!OPT_SECTIONS.some(s => s[0] === cur)) cur = "folders";
  return (S.optTab = cur);
}
const otabsHTML = cur => OPT_SECTIONS.map(([id, ic, title]) =>
  `<button type="button" class="otab ${id === cur ? "on" : ""}" data-tab="${id}" title="${esc(t(title))}">${icon(ic)}<span>${t(title)}</span></button>`).join("");

function setOptTab(id) {
  S.optTab = id;
  try { localStorage.setItem("pv-opt-tab", id); } catch { }
}

// Import / Reorganize card: switch topic in place
document.addEventListener("click", e => {
  const b = e.target.closest("[data-otabs] .otab");
  if (!b) return;
  const box = b.closest(".obox");
  setOptTab(b.dataset.tab);
  $("[data-otabs]", box).innerHTML = otabsHTML(S.optTab);
  $("[data-osec]", box).innerHTML = sectionBody(S.optTab, "card");
});

function optionsCard(num_) {
  const cur = currentOptTab();
  return `
  <div class="card">
    <details class="more" ${localStorage.getItem("pv-opts-open") === "1" ? "open" : ""} ontoggle="localStorage.setItem('pv-opts-open', this.open ? '1' : '0')">
      <summary><div class="card-h" style="margin:0;flex:1"><span class="num">${num_}</span><h2 class="grow">${t("Options")}</h2>
        <span class="dim" style="font-size:12.5px">${esc(t(LAYOUTS.find(l => l[0] === S.profile.plan.layout)?.[1]))} · ${t("min {n}/city", { n: S.profile.plan.min_photos_per_city })} · ${t("profile “{name}”", { name: esc(S.profile.name) })}</span>${icon("chev")}</div></summary>
      <div class="body">
        <div class="oprof"><span class="muted">${t("Profile")}</span><div style="width:200px">${sel("profile", S.status.profiles.map(n => [n, n]), S.profile.name)}</div>
          <span class="dim">${t("Each vault / phone can keep its own rules")}</span></div>
        <div class="obox"><div class="otabs" data-otabs>${otabsHTML(cur)}</div><div class="osec" data-osec>${sectionBody(cur, "card")}</div></div>
        <div class="hint" style="margin-top:12px;display:flex;gap:8px;align-items:center">${icon("eye")}<span>${t("Nothing is written during the scan: you can still change all of this in the preview.")}</span></div>
      </div>
    </details>
  </div>`;
}

/** Live settings pane of the preview: one topic at a time. */
function renderOptsPane() {
  const tabs = $("#otabs"), box = $("#opts");
  if (!tabs || !box) return;
  const cur = currentOptTab();
  tabs.innerHTML = otabsHTML(cur);
  box.innerHTML = sectionBody(cur, "pane");
  $$(".otab", tabs).forEach(b => b.onclick = () => { setOptTab(b.dataset.tab); renderOptsPane(); });
  fillOptsDynamic();
}

function fillOptsDynamic() {
  if (!S.plan) return;
  const st = S.plan.stats;
  renderMerges();
  const cr = $("#countryRules");
  if (cr) { cr.innerHTML = countryRulesHTML(); wireCountryRules(cr, scheduleReplan); }
  const fo = $("#favOpts");
  if (fo) { fo.innerHTML = favoritesHTML(st); wireFavorites(fo); }
  const ab = $("#appsBox");
  if (ab) {
    const sp = Object.entries(st.special || {}).sort((a, b) => b[1] - a[1]);
    ab.innerHTML = sp.length ? `<div class="f">${t("Found in this import")}</div><div class="chips" style="margin-top:0">${sp.map(([k, n]) =>
      `<span class="chip" style="cursor:default">${esc(k)} <span class="dim">${num(n)}</span></span>`).join("")}</div>` : "";
  }
  const sb = $("#simBox");
  if (sb) { sb.innerHTML = simBoxHTML(st); wireSimBox(sb); }
}

/* ---------------------------------------------------------------- similar photos */
const SENS = [["strict", "Strict"], ["normal", "Normal"], ["loose", "Loose"]];

function simBoxHTML(st) {
  const done = S.plan.similar_done, sens = S.simSens || "normal";
  return `<div class="f">${t("Similar photos")}<span class="hint">${t("Bursts, re-saved or edited versions of the same picture. Compare them side by side and choose which to keep — nothing is deleted.")}</span></div>
    <div class="row" style="gap:8px;align-items:center"><span class="dim" style="font-size:12px">${t("Sensitivity")}</span>
      <div class="seg" id="simSens">${SENS.map(([k, l]) => `<button data-s="${k}" class="${k === sens ? "on" : ""}">${t(l)}</button>`).join("")}</div></div>
    ${done ? `<div class="merge-item">${icon("eye")}<span>${!st.similar_groups ? t("No similar photos found") : S.plan.similar_on ? t("{g} · {n} set aside", { g: plural(st.similar_groups, "group"), n: num(st.set_aside || 0) }) : t("{g} · off: all photos are kept", { g: plural(st.similar_groups, "group") })}</span></div>` : ""}
    ${done && st.similar_groups ? simToggleHTML(S.plan.similar_on) : ""}
    <div class="row" style="gap:8px">
      ${done && st.similar_groups ? `<button class="btn primary sm" id="simReview">${icon("eye")}${t("Review")}</button>` : ""}
      <button class="btn ${done ? "ghost" : "primary"} sm" id="simRun">${icon(done ? "refresh" : "eye")}${t(done ? "Search again" : "Find similar photos")}</button></div>`;
}

function wireSimBox(root) {
  $$("#simSens button", root).forEach(b => b.onclick = () => { S.simSens = b.dataset.s; $$("#simSens button", root).forEach(x => x.classList.toggle("on", x === b)); });
  $("#simRun", root)?.addEventListener("click", () => startSimilar(S.simSens || "normal"));
  $("#simReview", root)?.addEventListener("click", openReview);
  $("#simOn", root)?.addEventListener("change", e => saveSimilar({ enabled: e.target.checked }));
}

/* On/off switch for setting similar photos aside: off keeps every photo, the choices stay saved. */
const simToggleHTML = on => `<label class="toggle" style="align-items:center"><input type="checkbox" id="simOn" ${on ? "checked" : ""}><span class="sw"></span>
  <span class="muted" style="font-size:13px">${t("Set similar photos aside")}</span></label>`;

async function saveSimilar(body) {
  try {
    const r = await api("POST", `/api/jobs/${S.job.id}/similar/choice`, body);
    S.reviewing = false; S.replanning = true; S.replanFrom = r.version;
    renderPreview();
  } catch (e) { toast(e.message, "bad"); }
}

async function startSimilar(sens) {
  S.simSens = sens;
  S.reviewAfter = true; S.simFrom = null;
  try {
    const r = await api("POST", `/api/jobs/${S.job.id}/similar`, { sensitivity: sens });
    S.simFrom = r.version;
    if (S.job.state === "ready" && S.job.version > r.version) onSnapshot({ ...S.job });  // finished already
  } catch (e) { S.reviewAfter = false; toast(e.message, "bad"); }
}

function openReview() { S.reviewing = true; renderJob(); }

async function renderReview() {
  const j = S.job, inplace = j.params.inplace;
  main.innerHTML = `
  <div class="view wide" id="reviewView">
    <div class="pv-head">
      <div style="flex:1;min-width:0"><h1>${t("Similar photos")}</h1><div class="dim" id="rvSub"></div></div>
      <span class="dim" style="font-size:12.5px">${t("Sensitivity")}</span>
      <div class="seg" id="rvSens">${SENS.map(([k, l]) => `<button data-s="${k}" class="${k === (S.simSens || "normal") ? "on" : ""}">${t(l)}</button>`).join("")}</div>
    </div>
    <div class="rv-bar">
      ${simToggleHTML(true)}
      <button class="btn sm" id="rvBest">${icon("check")}${t("Keep the suggested photo of each group on this page")}</button>
      <button class="btn ghost sm" id="rvAll">${t("Keep all on this page")}</button>
      <span class="grow"></span><span class="dim" id="rvCount"></span>
    </div>
    <div class="rv-list" id="rvList"><div class="empty"><span class="spin"></span></div></div>
    <div class="rv-pager" id="rvPager"></div>
    <div class="pv-foot">
      <div class="grow dim">${t(inplace ? "Photos set aside are moved to Set_Aside/ in the vault. Nothing is deleted." : "Photos set aside are not imported. Nothing is deleted from the source.")}</div>
      <button class="btn ghost" id="rvBack">${t("Back to preview")}</button>
      <button class="btn primary big" id="rvApply">${icon("check")}${t("Apply choices")}</button>
    </div>
  </div>`;
  $("#rvBack").onclick = () => { S.reviewing = false; renderJob(); };
  $$("#rvSens button").forEach(b => b.onclick = () => { if (b.dataset.s !== S.simSens) startSimilar(b.dataset.s); });
  const data = await api("GET", `/api/jobs/${j.id}/similar`).catch(e => (toast(e.message, "bad"), null));
  if (!data || !$("#reviewView")) return;
  const groups = data.groups;
  // Groups are reviewed page by page. Opening a page applies the suggestion to its groups (once);
  // pages never opened keep all their photos.
  const PAGE = 20, pages = Math.ceil(groups.length / PAGE);
  const aside = new Set(data.set_aside), reviewed = new Set(data.reviewed);
  let enabled = data.enabled, page = 0;
  const pageGroups = p => groups.slice(p * PAGE, (p + 1) * PAGE);
  const pageSeen = p => pageGroups(p).every((_, k) => reviewed.has(p * PAGE + k));
  const keepAll = gs => gs.forEach(g => g.ids.forEach(i => aside.delete(i)));
  const suggest = gs => gs.forEach(g => g.ids.forEach(i => i !== g.best && aside.add(i)));
  const visit = p => pageGroups(p).forEach((g, k) => {
    if (!reviewed.has(p * PAGE + k)) { reviewed.add(p * PAGE + k); suggest([g]); }
  });
  $("#rvSub").textContent = groups.length
    ? t("{g} · {p}. On each page you open, the suggested photo of each group (best resolution and sharpness) is kept; click photos to change. Pages you don't open keep all their photos.", { g: plural(groups.length, "group"), p: plural(data.photos, "photo") })
    : t("No similar photos found");
  const simOn = $("#simOn");
  simOn.checked = enabled;
  simOn.onchange = () => { enabled = simOn.checked; draw(); };
  const count = () => {
    const left = Array.from({ length: pages }, (_, p) => p).filter(p => !pageSeen(p)).length;
    $("#rvCount").textContent = !enabled ? t("Off: all photos are kept")
      : t("{k} kept · {a} set aside", { k: num(data.photos - aside.size), a: num(aside.size) })
        + (left ? " · " + t("{n} not opened (all kept)", { n: plural(left, "page") }) : "");
    $("#rvApply").disabled = !groups.length;
  };
  const pagerHTML = () => {
    if (pages < 2) return "";
    const near = new Set([0, pages - 1, page - 2, page - 1, page, page + 1, page + 2]);
    let out = `<button class="btn ghost sm" data-pg="${page - 1}" ${page ? "" : "disabled"}>‹</button>`, gap = false;
    for (let p = 0; p < pages; p++) {
      if (!near.has(p)) { if (!gap) out += `<span class="dim">…</span>`; gap = true; continue; }
      gap = false;
      out += `<button class="btn sm rv-pg ${p === page ? "primary" : pageSeen(p) ? "seen" : "ghost"}" data-pg="${p}"
        title="${esc(t(pageSeen(p) ? "Reviewed" : "Not opened yet: all photos kept"))}">${pageSeen(p) && p !== page ? icon("check") : ""}${p + 1}</button>`;
    }
    return out + `<button class="btn ghost sm" data-pg="${page + 1}" ${page < pages - 1 ? "" : "disabled"}>›</button>`;
  };
  const go = p => { page = p; visit(p); draw(); $("#rvList").scrollTop = 0; };
  const tile = it => `<div class="rv-tile ${aside.has(it.id) ? "aside" : "keep"}" data-id="${it.id}">
      <div class="rv-img"><img loading="lazy" src="/api/jobs/${j.id}/thumb/${it.id}?s=640" alt="">
        <button class="rv-zoom" data-zoom="${it.id}" title="${esc(t("Zoom"))}">${icon("eye")}</button>
        ${it.best ? `<span class="badge ok rv-best">★ ${t("Suggested")}</span>` : ""}
        <div class="rv-state">${aside.has(it.id) ? `${icon("x")}${t("Set aside")}` : `${icon("check")}${t("Keep")}`}</div></div>
      <div class="rv-meta"><b>${esc(it.name)}</b><span>${it.w}×${it.h} · ${bytes(it.size)} · ${t("sharpness {n}%", { n: it.sharpness })}</span></div>
    </div>`;
  const draw = () => {
    const box = $("#rvList");
    box.classList.toggle("off", !enabled);
    ["#rvBest", "#rvAll"].forEach(s => $(s).disabled = !enabled || !groups.length);
    if (!groups.length) { box.innerHTML = `<div class="empty"><div>${icon("check")}<div>${t("No similar photos found")}</div></div></div>`; count(); return; }
    box.innerHTML = (enabled ? "" : `<div class="callout">${icon("info")}<div>${t("Setting similar photos aside is off: every photo will be kept. Your choices below are saved and come back when you turn it on.")}</div></div>`)
      + pageGroups(page).map((g, k) => {
      const first = g.items[0];
      return `<section class="rv-group"><div class="rv-gh"><b>${t("Group {n}", { n: page * PAGE + k + 1 })}</b>
          <span class="dim">${[first.date ? fmtDate(first.date) : "", first.place, plural(g.items.length, "photo")].filter(Boolean).map(esc).join(" · ")}</span></div>
        <div class="rv-tiles">${g.items.map(tile).join("")}</div></section>`;
    }).join("");
    const pager = $("#rvPager");
    pager.innerHTML = pagerHTML();
    $$("[data-pg]", pager).forEach(b => b.onclick = () => go(+b.dataset.pg));
    $$(".rv-tile", box).forEach(el => el.onclick = e => {
      const id = +el.dataset.id;
      if (e.target.closest("[data-zoom]")) return zoom(id);
      if (!enabled) return;
      if (aside.has(id)) aside.delete(id);
      else aside.add(id);
      const off = aside.has(id);
      el.classList.toggle("aside", off); el.classList.toggle("keep", !off);
      $(".rv-state", el).innerHTML = off ? `${icon("x")}${t("Set aside")}` : `${icon("check")}${t("Keep")}`;
      count();
    });
    count();
  };
  const zoom = id => {
    const lb = document.createElement("div");
    lb.className = "lb";
    lb.innerHTML = `<img src="/api/jobs/${j.id}/thumb/${id}?s=1600" alt="">`;
    lb.onclick = () => lb.remove();
    document.body.append(lb);
  };
  $("#rvBest").onclick = () => { const vis = pageGroups(page); keepAll(vis); suggest(vis); draw(); };
  $("#rvAll").onclick = () => { keepAll(pageGroups(page)); draw(); };
  $("#rvApply").onclick = () => saveSimilar({ set_aside: [...aside], reviewed: [...reviewed], enabled });
  go(0);
}

async function switchProfile(name) {
  S.profile = await api("GET", `/api/profiles/${encodeURIComponent(name)}`);
  render();
}

/* ================================================================ import view */
function renderImport() {
  const I = S.imp;
  main.innerHTML = `
  <div class="view">
    <h1>${t("Import photos")}</h1>
    <p class="lead">${t("From your phone or any folder, into a clean vault organized by date and place.")}</p>

    <div class="card">
      <div class="card-h"><span class="num">1</span><h2 class="grow">${t("Source")}</h2>
        <div class="seg">
          <button data-kind="adb" class="${I.kind === "adb" ? "on" : ""}">${icon("phone")}${t("Phone")}</button>
          <button data-kind="local" class="${I.kind === "local" ? "on" : ""}">${icon("folder")}${t("Folder")}</button>
        </div>
      </div>
      <div id="srcBody"></div>
    </div>

    <div class="card">
      <div class="card-h"><span class="num">2</span><h2 class="grow">${t("Vault (destination)")}</h2></div>
      <div class="row">
        <input class="input mono" data-k="imp:dest" value="${esc(I.dest)}" placeholder="e.g. D:\\Photos_Pixel8a">
        <button class="btn" id="browseDest">${icon("folderOpen")}${t("Browse")}</button>
      </div>
      <div id="destInfo" class="dim" style="margin-top:8px;font-size:12.5px"></div>
    </div>

    ${optionsCard(3)}

    <div class="actions">
      <button class="btn primary big" id="scanBtn">${icon("eye")}${t("Scan &amp; preview")}</button>
    </div>
  </div>`;
  renderSourceBody();
  bindInputs(main, (el, committed) => {
    if (el.dataset.k === "profile" && committed) switchProfile(el.value);
    if (el.dataset.k === "imp:dest" && committed) loadDestInfo();
  });
  $$(".seg button", main).forEach(b => b.onclick = () => { I.kind = b.dataset.kind; renderImport(); });
  $("#browseDest").onclick = async () => {
    const p = await browse({ mode: "local", start: I.dest, title: t("Choose the vault folder"), allowCreate: true });
    if (p) { I.dest = p; $("[data-k='imp:dest']").value = p; loadDestInfo(); }
  };
  $("#scanBtn").onclick = startImport;
  loadDestInfo();
}

function renderSourceBody() {
  const I = S.imp;
  const box = $("#srcBody");
  if (!box) return;
  if (I.kind === "local") {
    box.innerHTML = `
      <div class="row">
        <input class="input mono" data-k="imp:localPath" value="${esc(I.localPath)}" placeholder="e.g. E:\\DCIM or C:\\Users\\me\\Pictures\\Phone">
        <button class="btn" id="browseSrc">${icon("folderOpen")}${t("Browse")}</button>
      </div>
      <div class="dim" style="margin-top:8px;font-size:12.5px">${t("Any folder, SD card or external drive. Subfolders are included.")}</div>`;
    $("#browseSrc").onclick = async () => {
      const p = await browse({ mode: "local", start: I.localPath, title: t("Choose the folder to import") });
      if (p) { I.localPath = p; $("[data-k='imp:localPath']").value = p; }
    };
    return;
  }
  box.innerHTML = `<div id="devBox"></div>
    <div class="row">
      <input class="input mono" data-k="imp:phonePath" value="${esc(I.phonePath)}">
      <button class="btn" id="browsePhone">${icon("folderOpen")}${t("Browse phone")}</button>
    </div>
    <div class="chips">
      ${[["/sdcard/DCIM/Camera", "Camera"], ["/sdcard/DCIM", "All of DCIM"], ["/sdcard/Pictures", "Pictures"], ["/sdcard/Pictures/Screenshots", "Screenshots"],
       ["/sdcard/Download", "Downloads"], ["/sdcard/Android/media/com.whatsapp/WhatsApp/Media/WhatsApp Images", "WhatsApp"], ["/sdcard", "Whole storage"]]
      .map(([p, l]) => `<button class="chip" data-p="${esc(p)}">${t(l)}</button>`).join("")}
    </div>`;
  $$(".chip", box).forEach(c => c.onclick = () => { I.phonePath = c.dataset.p; $("[data-k='imp:phonePath']").value = c.dataset.p; });
  $("#browsePhone").onclick = async () => {
    if (!I.serial) return toast("Connect your phone first", "bad");
    const p = await browse({ mode: "adb", serial: I.serial, start: I.phonePath, title: t("Choose a folder on the phone") });
    if (p) { I.phonePath = p; $("[data-k='imp:phonePath']").value = p; }
  };
  renderDeviceBox();
}

function renderDeviceBox() {
  const box = $("#devBox");
  if (!box) return;
  if (!S.status.adb.ok) {
    box.innerHTML = `<div class="callout warn" style="margin-bottom:14px">${icon("alert")}<div><b>${t("ADB (Android platform-tools) wasn't found.")}</b>
      <div class="muted">${t("Download “SDK Platform-Tools for Windows” from developer.android.com, unzip it, then set the folder in <a href=\"#\" id=\"toSettings\">Settings</a>.")}</div></div></div>`;
    $("#toSettings").onclick = e => { e.preventDefault(); go("settings"); };
    return;
  }
  const ready = S.devices.filter(d => d.state === "device");
  const pending = S.devices.find(d => d.state !== "device");
  if (!S.devices.length) {
    box.innerHTML = `<div class="callout" style="margin-bottom:14px">${icon("usb")}<div><b>${t("Connect your phone with a USB cable")}</b>
      <ol><li>${t("On the phone: Settings › About phone › tap <b>Build number</b> 7 times")}</li>
      <li>${t("Settings › System › Developer options › enable <b>USB debugging</b>")}</li>
      <li>${t("Plug the cable, unlock the phone and tap <b>Allow</b> on the prompt")}</li></ol></div></div>`;
    return;
  }
  box.innerHTML = `
    ${ready.map(d => `<label class="device" style="cursor:pointer">
        <span class="ph">${icon("phone")}</span>
        <span style="flex:1"><b>${esc(d.model || d.serial)}</b><span class="dim mono">${esc(d.serial)}</span></span>
        <input type="radio" name="dev" value="${esc(d.serial)}" ${S.imp.serial === d.serial ? "checked" : ""}>
      </label>`).join("")}
    ${pending ? `<div class="callout warn" style="margin-bottom:14px">${icon("alert")}<div>${pending.state === "unauthorized"
        ? t("<b>Unlock your phone and tap “Allow USB debugging”.</b>") : t("Phone state: <b>{state}</b>", { state: esc(pending.state) })}</div></div>` : ""}`;
  $$("input[name=dev]", box).forEach(r => r.onchange = () => (S.imp.serial = r.value));
}

async function loadDestInfo() {
  const box = $("#destInfo");
  const d = S.imp.dest.trim();
  if (!box) return;
  if (!d) { box.textContent = t("Photos will be organized inside this folder. Existing files are never overwritten."); return; }
  try {
    const v = await api("GET", `/api/vault?path=${encodeURIComponent(d)}`);
    box.innerHTML = v.exists ? `${icon("check")} ${t("Existing vault — {files}, {size}. Files already there will be skipped.", { files: plural(v.stats.files, "file"), size: bytes(v.stats.bytes) })}`
      : v.missing ? t("This folder will be created.") : t("Folder exists — it will become a vault. Files already inside are detected and skipped.");
  } catch { box.textContent = t("This folder will be created."); }
}

async function saveProfile(extra) {
  Object.assign(S.profile, extra || {});
  S.profile.apply = { ...S.apply };
  await api("PUT", `/api/profiles/${encodeURIComponent(S.profile.name)}`, S.profile).catch(() => { });
}

async function startImport() {
  const I = S.imp;
  const source = I.kind === "adb" ? I.phonePath.trim() : I.localPath.trim();
  if (!source) return toast("Choose a source", "bad");
  if (!I.dest.trim()) return toast("Choose a destination vault folder", "bad");
  if (I.kind === "adb" && !I.serial) return toast("No phone connected", "bad");
  await saveProfile({ last_source: source, last_source_kind: I.kind, last_destination: I.dest.trim() });
  S.apply.operation = "copy";
  await launch({ kind: "import", source_kind: I.kind, source, serial: I.serial, dest: I.dest.trim(), inplace: false, profile: S.profile });
}

/* ================================================================ reorganize view */
function renderReorganize() {
  const R = S.reo;
  main.innerHTML = `
  <div class="view">
    <h1>${t("Reorganize a folder")}</h1>
    <p class="lead">${t("Restructure an existing folder (or an old vault) with the current rules. Always previewed first, always undoable.")}</p>
    <div class="card">
      <div class="card-h"><span class="num">1</span><h2 class="grow">${t("Folder to reorganize")}</h2></div>
      <div class="row">
        <input class="input mono" data-k="reo:source" value="${esc(R.source)}" placeholder="e.g. D:\\Photos\\Old mess">
        <button class="btn" id="browseR">${icon("folderOpen")}${t("Browse")}</button>
      </div>
    </div>
    <div class="card">
      <div class="card-h"><span class="num">2</span><h2 class="grow">${t("Where")}</h2>
        <div class="seg">
          <button data-ip="1" class="${R.inplace ? "on" : ""}">${icon("shuffle")}${t("In place")}</button>
          <button data-ip="0" class="${!R.inplace ? "on" : ""}">${icon("copy")}${t("Into a new vault")}</button>
        </div>
      </div>
      ${R.inplace
        ? `<div class="callout">${icon("info")}<div>${t("Files are <b>moved</b> inside this folder. Files already in the right place are left untouched, empty folders are removed, and every move is journaled so you can undo it from the Vault page.")}</div></div>`
        : `<div class="row"><input class="input mono" data-k="reo:dest" value="${esc(R.dest)}" placeholder="${t("New vault folder")}">
           <button class="btn" id="browseRD">${icon("folderOpen")}${t("Browse")}</button></div>
           <div class="dim" style="margin-top:8px;font-size:12.5px">${t("Files are <b>copied</b>; the original folder is not modified.")}</div>`}
    </div>
    ${optionsCard(3)}
    <div class="actions"><button class="btn primary big" id="scanR">${icon("eye")}${t("Scan &amp; preview")}</button></div>
  </div>`;
  bindInputs(main, (el, committed) => { if (el.dataset.k === "profile" && committed) switchProfile(el.value); });
  $$(".seg button", main).forEach(b => b.onclick = () => { R.inplace = b.dataset.ip === "1"; renderReorganize(); });
  $("#browseR").onclick = async () => {
    const p = await browse({ mode: "local", start: R.source, title: t("Folder to reorganize") });
    if (p) { R.source = p; $("[data-k='reo:source']").value = p; }
  };
  const bd = $("#browseRD");
  if (bd) bd.onclick = async () => {
    const p = await browse({ mode: "local", start: R.dest, title: t("New vault folder"), allowCreate: true });
    if (p) { R.dest = p; $("[data-k='reo:dest']").value = p; }
  };
  $("#scanR").onclick = async () => {
    if (!R.source.trim()) return toast("Choose a folder", "bad");
    if (!R.inplace && !R.dest.trim()) return toast("Choose the new vault folder", "bad");
    if (R.inplace) S.apply.operation = "move";
    await saveProfile();
    await launch({ kind: "reorganize", source_kind: "local", source: R.source.trim(), dest: R.dest.trim(), inplace: R.inplace, profile: S.profile });
  };
}

/* ================================================================ jobs */
async function launch(body) {
  try {
    const snap = await api("POST", "/api/jobs/scan", body);
    attach(snap);
  } catch (e) { toast(e.message, "bad"); }
}

function attach(snap) {
  S.countryCities = {};
  S.reviewing = S.reviewAfter = false;
  S.job = snap; S.plan = null; S.sel = { path: "", filter: null }; S.open = new Set();
  S.es?.close();
  S.es = new EventSource(`/api/jobs/${snap.id}/events`);
  S.es.onmessage = ev => onSnapshot(JSON.parse(ev.data));
  go("job");
}

let lastState = null;
async function onSnapshot(snap) {
  const prev = S.job;
  S.job = snap;
  let stateChanged = prev?.state !== snap.state || lastState !== snap.state;
  lastState = snap.state;
  if (snap.state === "running") {
    if (S.replanning) return;
    if (S.view === "job") { if (!$("#progressView")) renderJob(); else updateProgress(); }
    return;
  }
  if (S.replanning && snap.state === "ready") {
    // a re-plan can finish between two SSE ticks: rely on the job version, not on a state change
    if (S.replanFrom == null || snap.version <= S.replanFrom) return;
    stateChanged = true;
  }
  if (S.reviewAfter && snap.state === "ready") {
    // a short analysis can finish between two SSE ticks: rely on the job version
    if (S.simFrom == null || snap.version <= S.simFrom) return;
    stateChanged = true;
  }
  if (!stateChanged) return;
  if (snap.state === "ready") {
    const wasReplan = S.replanning;
    S.replanning = false; S.replanFrom = null;
    S.plan = await api("GET", `/api/jobs/${snap.id}/plan`);
    if (S.reviewAfter) { S.reviewAfter = false; S.reviewing = true; }
    if (S.view === "job") wasReplan && $("#tree") && !S.reviewing ? refreshPreview() : renderJob();
  } else if (snap.state === "error") {
    toast(snap.error || "Something went wrong", "bad", 9000);
    S.replanning = false;
    if (S.plan) { S.job.state = "ready"; if (S.view === "job") renderJob(); }
    else { S.es?.close(); S.job = null; go(snap.kind === "reorganize" ? "reorganize" : "import"); }
  } else if (snap.state === "cancelled") {
    toast("Cancelled", "info");
    S.es?.close();
    const kind = snap.kind;
    if (snap.report?.stats) { S.view = "job"; renderJob(); return; }
    S.job = null; go(kind === "reorganize" ? "reorganize" : "import");
  } else if (snap.state === "done") {
    S.es?.close();
    if (S.view === "job") renderJob();
  }
}

function renderJob() {
  const j = S.job;
  if (!j) return go("import");
  if (j.state === "running" && !S.replanning) return renderProgress();
  if (j.state === "ready" && S.plan && S.reviewing) return renderReview();
  if ((j.state === "ready" || S.replanning) && S.plan) return renderPreview();
  if (j.state === "done" || (j.state === "cancelled" && j.report?.stats)) return renderReport();
  renderProgress();
}

/* ---------------------------------------------------------------- progress */
const SCAN_STEPS = [["listing", "List files"], ["indexing", "Check vault"], ["reading", "Read metadata"], ["geocoding", "Find places"], ["planning", "Build preview"]];
const SIM_STEPS = [["similar", "Compare photos"], ["planning", "Update preview"]];
const APPLY_STEPS = [["pulling", "Fetch from phone"], ["writing", "Write files"], ["done", "Done"]];
const PHASE_TITLE = {
  starting: "Starting…", listing: "Listing files", indexing: "Checking what's already in the vault", reading: "Reading photos & metadata",
  geocoding: "Resolving places", planning: "Building the preview", similar: "Comparing photos", pulling: "Fetching files from the phone", writing: "Organizing your photos",
};

function renderProgress() {
  main.innerHTML = `
  <div class="view" id="progressView">
    <div class="progress-wrap">
      <div class="dim" id="pKind" style="font-size:12.5px;text-transform:uppercase;letter-spacing:.8px"></div>
      <h1 id="pTitle" style="margin-top:6px"></h1>
      <div class="steps" id="pSteps"></div>
      <div class="big-num" id="pPct">0%</div>
      <div class="bar" id="pBar" style="margin-top:14px"><i></i></div>
      <div class="pnums"><span id="pCount"></span><span id="pRate"></span><span id="pEta"></span></div>
      <div class="pfile" id="pFile"></div>
      <div style="margin-top:34px"><button class="btn ghost" id="pCancel">${icon("x")}${t("Cancel")}</button></div>
    </div>
  </div>`;
  $("#pCancel").onclick = () => { S.reviewAfter = false; api("POST", `/api/jobs/${S.job.id}/cancel`); };
  updateProgress();
}

function updateProgress() {
  const j = S.job;
  if (!$("#progressView")) return;
  const applying = ["pulling", "writing"].includes(j.phase);
  const sim = j.phase === "similar" || S.reviewAfter;
  const steps = applying ? APPLY_STEPS : sim ? SIM_STEPS : SCAN_STEPS;
  const idx = steps.findIndex(s => s[0] === j.phase);
  $("#pKind").textContent = t(applying ? "Applying" : sim ? "Similar photos" : j.kind === "reorganize" ? "Reorganize · scan" : j.params?.source_kind === "adb" ? "Import from phone · scan" : "Import from folder · scan");
  $("#pTitle").textContent = t(PHASE_TITLE[j.phase] || j.phase);
  $("#pSteps").innerHTML = steps.map((s, i) => `<div class="step ${i < idx ? "done" : i === idx ? "on" : ""}"><span class="b">${i < idx ? icon("check") : i + 1}</span>${t(s[1])}</div>`).join("");
  const indet = !j.total && !j.bytes_total;
  $("#pBar").classList.toggle("indet", indet);
  $("#pBar > i").style.width = `${(j.fraction * 100).toFixed(1)}%`;
  $("#pPct").textContent = indet ? "…" : `${Math.floor(j.fraction * 100)}%`;
  $("#pCount").textContent = j.total ? `${num(j.done)} / ${plural(j.total, "file")}` : "";
  $("#pRate").textContent = j.rate ? `${bytes(j.rate)}/s` : "";
  $("#pEta").textContent = j.eta != null ? t("~{t} left", { t: dur(j.eta) }) : t("{t} elapsed", { t: dur(j.elapsed) });
  $("#pFile").textContent = t(j.message || "");
}

/* ---------------------------------------------------------------- preview */
const STAT_DEFS = [
  ["write", "to organize", "var(--ok)", null],
  ["special", "to Media & Screenshots", "var(--accent-2)", "special"],
  ["favorites", "copied to Favorites", "#e0a526", "favorites"],
  ["skipped", "already in vault", "var(--info)", "skipped"],
  ["duplicates", "duplicates", "var(--warn)", "duplicates"],
  ["similar", "similar groups", "var(--accent)", "similar"],
  ["set_aside", "similar set aside", "var(--text-3)", "set_aside"],
  ["no_date", "no date", "var(--warn)", "no_date"],
  ["no_gps", "no location", "var(--text-3)", "no_gps"],
  ["errors", "errors", "var(--bad)", "errors"],
  ["ignored", "stickers & caches ignored", "var(--text-3)", null],
];

function statValues(st) {
  return {
    write: st.to_write, favorites: st.favorites || 0, special: Object.values(st.special || {}).reduce((a, b) => a + b, 0), skipped: st.skip_existing, duplicates: st.skip_duplicate + 0, similar: st.similar_groups, set_aside: st.set_aside || 0,
    no_date: (st.date_sources.none || 0) + (st.date_sources.mtime || 0), no_gps: st.gps_sources.none, errors: st.errors,
    ignored: st.ignored || 0,
  };
}

function renderPreview() {
  const j = S.job, P = S.plan, st = P.stats;
  const inplace = j.params.inplace, isAdb = j.params.source_kind === "adb";
  main.innerHTML = `
  <div class="view wide">
    <div class="pv-head">
      <div style="flex:1;min-width:0">
        <h1>${t("Preview")}</h1>
        <div class="dim mono" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(j.params.source_kind === "adb" ? `📱 ${j.params.source}` : j.params.source)}  →  ${esc(P.vault)}</div>
      </div>
      <button class="btn ghost sm" id="expTxt">${icon("file")}${t("Export tree")}</button>
      <button class="btn ghost sm" id="expJson">${icon("download")}${t("Export plan (JSON)")}</button>
    </div>
    <div class="stats" id="stats"></div>
    <div class="pv-body">
      <div class="pane" style="position:relative">
        <div class="pane-h"><span>${icon("layers")}</span><h2>${t("Vault architecture")}</h2>
          <button class="btn ghost sm" id="expandAll" title="${t("Expand / collapse")}">${icon("chev")}</button></div>
        <div class="pane-b tree" id="tree"></div>
      </div>
      <div class="pane" style="position:relative">
        <div class="pane-h"><span id="filesIcon">${icon("folder")}</span><h2 id="filesTitle"></h2><span class="dim" id="filesCount"></span></div>
        <div class="pane-b" id="files"></div>
      </div>
      <div class="pane opts-pane" style="position:relative">
        <div class="pane-h"><span>${icon("settings")}</span><h2>${t("Live settings")}</h2><span id="replanSpin"></span></div>
        <div class="otabs" id="otabs"></div>
        <div class="opts" id="opts"></div>
      </div>
    </div>
    <div class="pv-foot">
      <div class="grow" id="footSummary"></div>
      ${!isAdb && !inplace && j.kind === "import" ? `<div style="width:230px">${sel("apply:operation", [["copy", "Copy (keep originals)"], ["move", "Move (remove from source)"]], S.apply.operation)}</div>` : ""}
      <label class="toggle" style="align-items:center">${`<input type="checkbox" data-k="apply:verify" ${S.apply.verify ? "checked" : ""}><span class="sw"></span>`}<span class="muted" style="font-size:13px">${t("Verify checksums")}</span></label>
      <button class="btn ghost" id="discard">${t("Discard")}</button>
      ${j.params.source_kind ? `<button class="btn" id="simFoot" title="${esc(t("Bursts, re-saved or edited versions of the same picture. Compare them side by side and choose which to keep — nothing is deleted."))}">${icon("eye")}${t("Similar photos…")}</button>` : ""}
      <button class="btn primary big" id="applyBtn"></button>
    </div>
  </div>`;
  bindInputs($(".pv-foot"), () => refreshPreview());
  bindInputs($("#opts"), (el, committed) => {
    if (el.type === "range" && !committed) return;
    scheduleReplan();
  });
  $("#expTxt").onclick = () => location.assign(`/api/jobs/${j.id}/export?fmt=txt`);
  $("#expJson").onclick = () => location.assign(`/api/jobs/${j.id}/export?fmt=json`);
  $("#discard").onclick = async () => {
    if (!(await confirmDialog("Discard this preview?", "Nothing has been written. Files fetched from the phone for the preview will be cleaned up."))) return;
    await api("DELETE", `/api/jobs/${j.id}`).catch(() => { });
    S.es?.close(); const k = j.kind; S.job = null; S.plan = null; go(k === "reorganize" ? "reorganize" : "import");
  };
  $("#applyBtn").onclick = doApply;
  $("#simFoot").onclick = () => (S.plan.similar_done ? openReview() : startSimilar(S.simSens || "normal"));
  renderOptsPane();
  let allOpen = false;
  $("#expandAll").onclick = () => {
    allOpen = !allOpen;
    const walk = n => { if (allOpen) S.open.add(n.path); else if (n.depth > 1) S.open.delete(n.path); n.children.forEach(walk); };
    P.tree.children.forEach(walk);
    renderTree();
  };
  if (!S.open.size) P.tree.children.forEach(y => { S.open.add(y.path); });
  refreshPreview();
}

function refreshPreview() {
  const P = S.plan, st = P.stats, j = S.job;
  const vals = statValues(st);
  $("#stats").innerHTML = STAT_DEFS.filter(([k]) => k === "write" || vals[k]).map(([k, label, color, filter]) =>
    `<div class="stat ${S.sel.filter === filter && filter ? "on" : ""}" data-f="${filter || ""}"><span class="d" style="background:${color}"></span><b>${num(vals[k])}</b>${t(label)}</div>`).join("")
    + `<div class="stat" style="cursor:default"><span class="d" style="background:var(--text-3)"></span><b>${num(st.folders)}</b>${t("folders")}</div>`;
  $$("#stats .stat[data-f]").forEach(el => el.onclick = () => {
    const f = el.dataset.f || null;
    S.sel = f ? { path: null, filter: f } : { path: "", filter: null };
    refreshPreview();
  });
  renderTree();
  fillOptsDynamic();
  loadFiles();
  const verb = j.params.inplace ? "Move" : (j.params.source_kind !== "adb" && S.apply.operation === "move") ? "Move" : "Copy";
  $("#applyBtn").innerHTML = st.to_write ? `${icon("check")}${t(verb + " {files}", { files: plural(st.to_write, "file") })}` : `${icon("check")}${t("Nothing to do")}`;
  $("#applyBtn").disabled = !st.to_write || S.replanning;
  $("#footSummary").innerHTML = `<b>${bytes(st.bytes_to_write)}</b> <span class="muted">${t("to write into {folders}", { folders: plural(st.folders, "folder") })}</span>`
    + (st.small_cities_grouped ? ` <span class="dim">· ${t("{n} kept at region level", { n: plural(st.small_cities_grouped, "small city") })}</span>` : "")
    + (st.unchanged ? ` <span class="dim">· ${t("{n} already in place", { n: num(st.unchanged) })}</span>` : "");
  $("#replanSpin").innerHTML = S.replanning ? `<span class="spin"></span>` : "";
}

let replanTimer = null;
function scheduleReplan() {
  clearTimeout(replanTimer);
  replanTimer = setTimeout(async () => {
    if (S.replanning) return scheduleReplan();  // one re-plan at a time
    S.replanning = true; S.replanFrom = null;
    $("#replanSpin") && ($("#replanSpin").innerHTML = `<span class="spin"></span>`);
    $("#applyBtn") && ($("#applyBtn").disabled = true);
    try {
      // manual city folders are per-import: they travel with the preview, never with the saved profile
      const profile = { ...S.profile, plan: { ...S.profile.plan, country_rules: S.countryCities || {} } };
      const r = await api("POST", `/api/jobs/${S.job.id}/plan`, { profile });
      S.replanFrom = r.version;
      if (S.job.state === "ready" && S.job.version > r.version) onSnapshot({ ...S.job });  // finished already
    } catch (e) { S.replanning = false; toast(e.message, "bad"); refreshPreview(); }
  }, 250);
}

function nodeIcon(n) {
  if (n.favorites) return "star";
  if (n.special) return n.name === "Screenshots" ? "screen" : "layers";
  const segs = n.path.split("/"), top = segs[0];
  if (segs.slice(0, -1).includes("Favorites")) return "star";  // 2025/Favorites/<album>
  if (segs.slice(0, -1).some(x => S.specialNames?.has(x)))     // 2024/Media/Pictures|Videos
    return n.name === "Videos" ? "video" : n.name === "Pictures" ? "image" : "folder";
  if (n.name.startsWith("Unknown")) return "alert";
  if (top === "Set_Aside") return "eye";
  const off = segs[1] === "Photos" || segs[1] === "Videos" ? 1 : 0;  // photos / videos split inside the year
  if ((off && n.depth === 2) || (n.name === "Videos" && n.depth > 1)) return n.name === "Videos" ? "video" : "image";
  if (n.depth - off === 1) return "calendar";
  if (n.city_keys) return "pin";
  if (n.depth - off === 2 && !/^\d\d - /.test(n.name)) return "globe";
  return "folder";
}

function renderTree() {
  const P = S.plan, box = $("#tree");
  if (!box) return;
  S.specialNames = new Set();  // Media / Screenshots folders, inside the years
  const findSpecial = (n, d) => n.children.forEach(c => { if (c.special) S.specialNames.add(c.name); else if (d < 3) findSpecial(c, d + 1); });
  findSpecial(P.tree, 0);
  if (!P.tree.children.length) { box.innerHTML = `<div class="empty"><div>${icon("check")}<div>${t("Nothing new to organize.")}</div></div></div>`; return; }
  const nodeHTML = n => {
    const open = S.open.has(n.path);
    const hasKids = n.children.length > 0;
    const grouped = n.grouped_cities?.length
      ? `<div class="grp">+ ${n.grouped_cities.map(g => `<a href="#" data-mk="${esc(g.key)}" data-city="${esc(g.city)}" data-parent="${esc(n.path)}" title="${t("Merge into another city")}">${esc(g.city)} (${g.count})</a>`).join(", ")} ${t("kept here")}</div>` : "";
    return `<div class="node lvl${n.depth - 1} ${open ? "open" : ""} ${n.name.startsWith("Unknown") ? "unknown" : ""}" data-path="${esc(n.path)}">
      <div class="rowi ${S.sel.path === n.path && !S.sel.filter ? "sel" : ""}">
        <span class="tw">${hasKids ? icon("chev") : ""}</span><span class="ic">${icon(nodeIcon(n))}</span>
        <span class="nm">${esc(n.name)}</span>
        ${n.city_keys ? `<button class="btn ghost sm merge-btn" title="${t("Merge with a nearby city")}" style="height:22px;padding:0 6px">${icon("merge")}</button>` : ""}
        ${n.country ? `<button class="btn ghost sm country-btn ${n.country_rule ? "on" : ""}" title="${t("Choose the city folders for {c}", { c: esc(n.country) })}">${icon("pin")}${t(n.country_rule ? "Manual cities" : "Choose cities…")}</button>` : ""}
        ${n.new && n.unchanged ? `<span class="new">+${num(n.new)}</span>` : ""}<span class="cnt">${num(n.count)}</span>
      </div>
      ${hasKids || grouped ? `<div class="kids">${grouped}${n.children.map(nodeHTML).join("")}</div>` : ""}
    </div>`;
  };
  box.innerHTML = P.tree.children.map(nodeHTML).join("");
  const find = (n, p) => n.path === p ? n : n.children.reduce((a, c) => a || find(c, p), null);
  $$(".rowi", box).forEach(r => r.onclick = e => {
    const nodeEl = r.parentElement, path = nodeEl.dataset.path;
    if (e.target.closest(".country-btn")) return countryRuleDialog(find(P.tree, path).country, scheduleReplan);
    if (e.target.closest(".merge-btn")) {
      const n = find(P.tree, path);
      const parent = find(P.tree, path.split("/").slice(0, -1).join("/"));
      return mergeDialog(n.city_keys, n.name, parent);
    }
    const isSel = S.sel.path === path && !S.sel.filter;
    if (isSel || !S.open.has(path)) S.open.has(path) ? S.open.delete(path) : S.open.add(path);
    S.sel = { path, filter: null };
    renderTree(); loadFiles(); refreshStatsSel();
  });
  $$("a[data-mk]", box).forEach(a => a.onclick = e => {
    e.preventDefault();
    mergeDialog([a.dataset.mk], a.dataset.city, find(P.tree, a.dataset.parent));
  });
}

function refreshStatsSel() { $$("#stats .stat").forEach(s => s.classList.toggle("on", !!s.dataset.f && s.dataset.f === S.sel.filter)); }

const FILTER_TITLES = { favorites: "Copied to Favorites", special: "Media & Screenshots: screenshots, messaging apps & downloads", skipped: "Already in the vault (skipped)", duplicates: "Exact duplicates", similar: "Visually similar photos", no_date: "Without a reliable date", no_gps: "Without location", errors: "Errors", set_aside: "Similar photos set aside" };

let filesReq = 0;
async function loadFiles() {
  const j = S.job, box = $("#files");
  if (!box) return;
  const { path, filter } = S.sel;
  $("#filesTitle").textContent = filter ? t(FILTER_TITLES[filter]) : path ? path.split("/").join("  ›  ") : t("All files");
  $("#filesIcon").innerHTML = icon(filter ? "info" : "folder");
  const id = ++filesReq;
  const q = filter ? `filter=${filter}` : `path=${encodeURIComponent(path || "")}`;
  const res = await api("GET", `/api/jobs/${j.id}/files?${q}`).catch(() => null);
  if (id !== filesReq || !res) return;
  $("#filesCount").textContent = res.total > res.files.length ? t("{a} of {b}", { a: num(res.files.length), b: num(res.total) }) : num(res.total);
  if (!res.files.length) { box.innerHTML = `<div class="empty"><div>${icon("image")}<div>${t("No files here.")}</div></div></div>`; return; }
  box.innerHTML = `<div class="files">${res.files.map(f => fileCard(f, filter)).join("")}</div>`;
  $$("img[data-thumb]", box).forEach(img => img.onerror = () => { img.replaceWith(Object.assign(document.createElement("span"), { innerHTML: icon("image") })); });
}

function fileCard(f, filter) {
  const destName = f.dest ? f.dest.split("/").pop() : f.name;
  const b = [];
  if (f.action === "skip_existing") b.push(`<span class="badge info">${t("in vault")}</span>`);
  if (f.action === "skip_duplicate") b.push(`<span class="badge warn">${t("duplicate")}</span>`);
  if (f.action === "unchanged") b.push(`<span class="badge">${t("in place")}</span>`);
  if (f.action === "error") b.push(`<span class="badge bad">${t("error")}</span>`);
  if (f.action === "skip_similar" || (f.dest || "").startsWith("Set_Aside/")) b.push(`<span class="badge warn">${t("set aside")}</span>`);
  if (f.similar_group >= 0 && filter === "similar") b.push(`<span class="badge">${t("group {n}", { n: f.similar_group + 1 })}</span>`);
  if (f.date_source === "mtime") b.push(`<span class="badge warn" title="${t("Date from file modification time")}">${t("file date")}</span>`);
  if (f.favorite) b.push(`<span class="badge" style="color:#e0a526" title="${t("Also copied to {x}", { x: esc((f.favorites || []).join(", ") || "Favorites") })}">★ ${esc(f.favorite)}</span>`);
  if (f.gps_source === "borrowed") b.push(`<span class="badge info" title="${t("Location borrowed from a nearby photo")}">${t("≈ place")}</span>`);
  const sub = f.action === "error" ? t(f.reason)
    : f.action === "skip_duplicate" ? t("same as {x}", { x: f.duplicate_of })
    : [f.date ? fmtDate(f.date) : t("no date"), f.place].filter(Boolean).join(" · ");
  const title = `${f.source}\n→ ${f.dest || t("(not written)")}\n${t(f.reason || "")}`;
  return `<div class="fc" title="${esc(title)}">
    <div class="th">${f.video ? icon("video") : `<img data-thumb loading="lazy" src="/api/jobs/${S.job.id}/thumb/${f.id}" style="width:100%;height:100%;object-fit:cover" alt="">`}</div>
    <div class="badges">${b.join("")}</div>
    <div class="meta"><div class="nm">${esc(destName)}</div><div class="sub">${esc(sub)}</div></div>
  </div>`;
}

function renderMerges() {
  const box = $("#merges");
  if (!box) return;
  const m = S.profile.plan.city_merges || {};
  const keys = Object.keys(m);
  box.innerHTML = `<label class="f">${t("Merged cities")} <span class="hint">${t("Use {icon} on a city in the tree to group nearby places into one folder.", { icon: icon("merge") })}</span></label>`
    + keys.map(k => `<div class="merge-item" style="margin-top:6px"><span title="${esc(k)}">${esc(k.split("/").pop())} → <b>${esc(m[k])}</b></span>
        <button class="btn ghost sm" data-rm="${esc(k)}" style="height:22px;padding:0 6px">${icon("x")}</button></div>`).join("");
  $$("[data-rm]", box).forEach(b => b.onclick = () => { delete S.profile.plan.city_merges[b.dataset.rm]; renderMerges(); scheduleReplan(); });
}

/* ---------------------------------------------------------------- special folders (screenshots, apps…) */
document.addEventListener("click", e => {
  if (!e.target.closest("[data-special-edit]")) return;
  e.preventDefault();
  e.stopPropagation();
  specialDialog();
}, true);

async function specialDialog() {
  const list = S.profile.plan.special_folders.map(f => ({ ...f, folders: [...f.folders] }));
  const res = await modal({
    title: "Media sources",
    body: `<p class="muted" style="margin:4px 6px 12px">${t("Files from these source folders (or with these names) go to their <b>vault folder</b> by year (<span class=\"mono\">Media</span> is split into Pictures and Videos), without location, named <span class=\"mono\">Year_Month_Day_<b>Name</b>_Time</span>. Folder names are matched anywhere in the source path; <span class=\"mono\">*</span> is a wildcard.")}</p>
      <div id="spList"></div>
      <div style="padding:8px 6px 0"><button class="btn sm" id="spAdd">${icon("plus")}${t("Add a folder type")}</button></div>
      <div class="sect" style="margin-top:14px">${t("Ignored folders — never imported, never copied from the phone")}</div>
      <div style="padding:0 6px"><input class="input mono" id="spIgnored" style="font-size:12px" value="${esc(S.profile.scan.ignored_folders.join(", "))}"
        placeholder="${t("e.g. WhatsApp Stickers, cache")}"></div>
      <div class="dim" style="padding:6px 8px 0;font-size:12px">${t("Order matters: the first match wins (“App” is the catch-all for /Android). Ignored folders apply at the next scan.")}</div>`,
    ok: "Save",
    foot: `<button class="btn ghost sm" id="spReset">${t("Reset to defaults")}</button>`,
    onMount: (root, resolve) => {
      const draw = () => {
        $("#spList", root).innerHTML = list.map((f, i) => `
          <div class="row" style="padding:5px 6px;gap:8px">
            <label class="toggle" style="padding:0"><input type="checkbox" data-sp="${i}" data-f="enabled" ${f.enabled ? "checked" : ""}><span class="sw"></span></label>
            <input class="input" style="max-width:150px;height:32px" data-sp="${i}" data-f="name" value="${esc(f.name)}" placeholder="${t("Name in file")}" title="${t("Used in file names (letters only)")}">
            <input class="input" style="max-width:118px;height:32px" data-sp="${i}" data-f="target" value="${esc(f.target || "Media")}" placeholder="${t("Vault folder")}" title="${t("Top folder in the vault")}">
            <input class="input mono" style="height:32px;font-size:12px" data-sp="${i}" data-f="folders" value="${esc(f.folders.join(", "))}" placeholder="${t("Source folder names, comma separated")}"
              title="${f.name_regex ? t("Also matches file names: {rx}", { rx: esc(f.name_regex) }) : ""}">
            <button class="btn ghost sm" data-sp-rm="${i}" style="height:28px;padding:0 6px">${icon("x")}</button>
          </div>`).join("");
        $$("[data-sp]", root).forEach(el => el.oninput = el.onchange = () => {
          const f = list[+el.dataset.sp];
          if (el.dataset.f === "enabled") f.enabled = el.checked;
          else if (el.dataset.f === "name") f.name = el.value;
          else if (el.dataset.f === "target") f.target = el.value.trim() || "Media";
          else f.folders = el.value.split(",").map(x => x.trim()).filter(Boolean);
        });
        $$("[data-sp-rm]", root).forEach(b => b.onclick = () => { list.splice(+b.dataset.spRm, 1); draw(); });
      };
      $("#spAdd", root).onclick = () => { list.push({ name: "", folders: [], name_regex: "", target: "Media", enabled: true }); draw(); $$("[data-f=name]", root).pop().focus(); };
      $("#spReset", root).onclick = () => resolve({ reset: true });
      draw();
    },
    value: root => ({ list: list.filter(f => f.name.trim()),
                      ignored: $("#spIgnored", root).value.split(",").map(x => x.trim()).filter(Boolean) }),
  });
  if (!res) return;
  if (res.reset) {
    const def = await api("GET", "/api/profiles/__defaults__");
    S.profile.plan.special_folders = def.plan.special_folders;
    S.profile.scan.ignored_folders = def.scan.ignored_folders;
  } else {
    S.profile.plan.special_folders = res.list;
    S.profile.scan.ignored_folders = res.ignored;
  }
  saveProfile();
  if (S.view === "job" && S.plan) scheduleReplan();
}

/* ---------------------------------------------------------------- favorites (albums + starred) */
function favoritesHTML(st) {
  const fv = S.profile.plan.favorites;
  const albums = Object.entries(st.albums || {});
  if (!fv.enabled || (!albums.length && !st.starred)) return "";
  const off = new Set(fv.not_albums.map(x => x.toLowerCase()));
  const row = (key, label, count, on, hint) => `<label class="toggle" style="padding:4px 0">
      <input type="checkbox" ${key} ${on ? "checked" : ""}><span class="sw"></span>
      <span>${esc(label)} <span class="dim">${num(count)}</span>${hint ? `<br><span class="dim" style="font-size:11.5px">${hint}</span>` : ""}</span></label>`;
  return `<label class="f">${t("Favorites")}
      <span class="hint">${t("Copied in addition to their normal folder.")}${st.favorites_existing ? ` ${t("{n} already copied earlier.", { n: plural(st.favorites_existing, "favorite") })}` : ""}</span></label>
    ${st.starred ? row(`data-fav-starred`, t("★ Starred in Google Photos / Gallery"), st.starred, fv.starred, t("→ &lt;year&gt;/Favorites/Starred")) : ""}
    ${albums.map(([a, c]) => row(`data-fav-album="${esc(a)}"`, a, c, fv.albums && !off.has(a.toLowerCase()), t("album → &lt;year&gt;/Favorites/{a}", { a: esc(a) }))).join("")}
    <div class="sep"></div>`;
}

function wireFavorites(root) {
  const fv = S.profile.plan.favorites;
  $$("[data-fav-starred]", root).forEach(el => el.onchange = () => { fv.starred = el.checked; saveProfile(); scheduleReplan(); });
  $$("[data-fav-album]", root).forEach(el => el.onchange = () => {
    const a = el.dataset.favAlbum;
    fv.not_albums = fv.not_albums.filter(x => x.toLowerCase() !== a.toLowerCase());
    if (!el.checked) fv.not_albums.push(a);
    else fv.albums = true;
    saveProfile(); scheduleReplan();
  });
}

/* ---------------------------------------------------------------- manual city folders per country
   Chosen during the preview, for this import only (never saved in the profile). */
function countryRulesHTML() {
  const countries = collectCountries(S.plan.tree);
  if (!countries.length) return "";
  const manual = S.countryCities || {};
  return `<label class="f">${t("City folders per country")}
      <span class="hint">${t("Automatic uses regions and cities. Or choose the main cities yourself: each photo goes to the nearest one.")}</span></label>
    ${countries.map(([c, count]) => {
      const m = manual[c]?.cities?.length ? manual[c] : null;
      return `<div class="merge-item" style="margin-top:6px">${icon("globe")}
        <span title="${esc(m ? m.cities.map(x => x.name).join(", ") : "")}"><b>${esc(c)}</b> <span class="dim">${num(count)}</span><br>
          <span class="${m ? "" : "dim"}" style="font-size:11.5px">${m ? esc(m.cities.map(x => x.name).join(", ")) : t("Automatic")}</span></span>
        <button class="btn ghost sm" data-cr-edit="${esc(c)}" style="height:24px;padding:0 8px">${t(m ? "Edit" : "Choose cities…")}</button>
        ${m ? `<button class="btn ghost sm" data-cr-rm="${esc(c)}" style="height:24px;padding:0 6px" title="${t("Back to automatic")}">${icon("x")}</button>` : ""}</div>`;
    }).join("")}`;
}

function wireCountryRules(root, onChanged) {
  $$("[data-cr-edit]", root).forEach(b => b.onclick = e => { e.preventDefault(); countryRuleDialog(b.dataset.crEdit, onChanged); });
  $$("[data-cr-rm]", root).forEach(b => b.onclick = e => { e.preventDefault(); delete S.countryCities[b.dataset.crRm]; onChanged(); });
}

/** Countries in the preview tree with their photo counts, biggest first: [[name, count], …] */
function collectCountries(tree) {
  const counts = {};
  const walk = n => { if (n.country) counts[n.country] = (counts[n.country] || 0) + n.count; n.children.forEach(walk); };
  walk(tree);
  return Object.entries(counts).sort((a, b) => b[1] - a[1]);
}

async function countryRuleDialog(country, onChanged) {
  const rules = (S.countryCities ||= {});
  const existing = rules[country];
  const chosen = (existing?.cities || []).map(c => ({ ...c }));
  let maxKm = existing?.max_km || 0;
  let detected = [];
  if (S.job && S.plan) {
    try { detected = (await api("GET", `/api/jobs/${S.job.id}/places?country=${encodeURIComponent(country)}`)).places; } catch { }
  }
  const res = await modal({
    title: t("City folders for {c}", { c: country }),
    body: `
      <p class="muted" style="margin:4px 6px 12px">${t("For this import, photos taken in <b>{c}</b> go into the folder of the <b>nearest</b> city you choose (<span class=\"mono\">Year/{c}/City/…</span>), whatever their size, with no region level.", { c: esc(country) })}</p>
      <div class="sect">${t("Chosen cities")}</div><div class="chips" id="crChosen" style="padding:0 6px 6px"></div>
      ${detected.length ? `<div class="sect">${t("Detected in this import — click to add")}</div><div class="chips" id="crDetected" style="padding:0 6px 6px"></div>` : ""}
      <div class="sect">${t("Search any city in {c}", { c: esc(country) })}</div>
      <div style="padding:0 6px"><input class="input" id="crSearch" placeholder="${t("e.g. Chengdu")}"></div>
      <div id="crResults" style="padding:4px 0"></div>
      <div class="sect">${t("Distance limit")}</div>
      <div class="row" style="padding:0 6px"><input class="input" id="crKm" type="number" min="0" max="5000" step="50" value="${maxKm}" style="max-width:120px">
        <span class="dim" style="font-size:12.5px">${t("km — 0 = always the nearest city; farther photos go to “Other”.")}</span></div>`,
    ok: "Save",
    foot: existing ? `<button class="btn ghost sm" id="crRemove">${t("Back to automatic")}</button>` : "",
    onMount: (root, resolve) => {
      const drawChosen = () => {
        $("#crChosen", root).innerHTML = chosen.length
          ? chosen.map((c, i) => `<span class="chip on">${icon("pin")}${esc(c.name)}<button data-i="${i}" title="${t("Remove")}">${icon("x")}</button></span>`).join("")
          : `<span class="dim" style="font-size:12.5px">${t("No city yet — add some below.")}</span>`;
        $$("#crChosen button", root).forEach(b => b.onclick = () => { chosen.splice(+b.dataset.i, 1); drawChosen(); drawDetected(); });
      };
      const add = c => {
        if (!chosen.some(x => x.name.toLowerCase() === c.name.toLowerCase())) chosen.push({ name: c.name, lat: c.lat, lon: c.lon });
        drawChosen(); drawDetected();
      };
      const drawDetected = () => {
        const box = $("#crDetected", root);
        if (!box) return;
        box.innerHTML = detected.map((d, i) => chosen.some(c => c.name === d.name) ? ""
          : `<button class="chip" data-i="${i}">${icon("plus")}${esc(d.name)} <span class="dim">${num(d.count)}</span></button>`).join("") || `<span class="dim" style="font-size:12.5px">${t("All added.")}</span>`;
        $$("button", box).forEach(b => b.onclick = () => add(detected[+b.dataset.i]));
      };
      let timer;
      $("#crSearch", root).oninput = e => {
        clearTimeout(timer);
        timer = setTimeout(async () => {
          const q = e.target.value.trim();
          const box = $("#crResults", root);
          if (!q) { box.innerHTML = ""; return; }
          const { cities } = await api("GET", `/api/geo/cities?country=${encodeURIComponent(country)}&q=${encodeURIComponent(q)}`);
          const pop = p => p >= 1e6 ? `${(p / 1e6).toFixed(1)}M` : p >= 1e3 ? `${Math.round(p / 1e3)}k` : "";
          box.innerHTML = cities.length ? cities.map((c, i) => `<div class="dir" data-i="${i}">${icon("pin")}${esc(c.name)}<span class="dim">${esc(c.region)}${c.population ? ` · ${t("{n} people", { n: pop(c.population) })}` : ""}</span></div>`).join("")
            : `<div class="dim" style="padding:8px 10px">${t("No match")}</div>`;
          $$(".dir", box).forEach(d => d.onclick = () => { add(cities[+d.dataset.i]); $("#crSearch", root).value = ""; box.innerHTML = ""; });
        }, 180);
      };
      $("#crSearch", root).onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); e.stopPropagation(); $("#crResults .dir", root)?.click(); } };
      const rm = $("#crRemove", root);
      if (rm) rm.onclick = () => resolve({ remove: true });
      drawChosen(); drawDetected();
    },
    value: root => ({ cities: chosen, max_km: Math.max(0, parseInt($("#crKm", root).value || "0", 10)) }),
  });
  if (!res) return;
  if (res.remove || !res.cities.length) delete rules[country];
  else rules[country] = res;
  onChanged();
}

async function mergeDialog(keys, cityName, parent) {
  const siblings = new Set();
  (parent?.children || []).forEach(c => { if (c.city_keys && c.name !== cityName) siblings.add(c.name); });
  (parent?.grouped_cities || []).forEach(g => { if (g.city !== cityName) siblings.add(g.city); });
  const target = await modal({
    title: t("Merge “{c}” into…", { c: cityName }),
    body: `<p class="muted" style="margin:4px 6px 12px">${t("Photos from <b>{c}</b> will go into the chosen city's folder. Saved in this profile, applied to future imports too.", { c: esc(cityName) })}</p>
      ${[...siblings].map(s => `<div class="dir" data-v="${esc(s)}">${icon("pin")}${esc(s)}</div>`).join("") || `<div class="dim" style="padding:8px">${t("No other city at this level — type a name below.")}</div>`}
      <div style="padding:10px 6px 0"><input class="input" id="mergeName" placeholder="${t("…or type a city name")}"></div>`,
    ok: "Merge",
    onMount: (root, resolve) => $$(".dir", root).forEach(d => d.onclick = () => resolve(d.dataset.v)),
    value: root => $("#mergeName", root).value.trim(),
  });
  if (!target) return;
  keys.forEach(k => (S.profile.plan.city_merges[k] = target));
  renderMerges();
  scheduleReplan();
  saveProfile();
}

async function doApply() {
  const j = S.job, st = S.plan.stats;
  const isAdb = j.params.source_kind === "adb";
  const verb = j.params.inplace ? "move" : (!isAdb && S.apply.operation === "move") ? "move" : "copy";
  const files = plural(st.to_write, "file");
  const msg = j.params.inplace
    ? t("{files} will be moved and renamed inside {vault}. You can undo this from the Vault page.", { files, vault: S.plan.vault })
    : t(`{files} ({size}) will be ${verb === "move" ? "moved" : "copied"} into {vault}.`, { files, size: bytes(st.bytes_to_write), vault: S.plan.vault })
      + (isAdb ? t(" Photos on the phone are not modified.") : "");
  if (!(await confirmDialog(t(`${verb === "move" ? "Move" : "Copy"} {files}?`, { files }), msg, "Apply"))) return;
  await saveProfile();
  try {
    S.es?.close();
    const snap = await api("POST", `/api/jobs/${j.id}/apply`, { apply: S.apply });
    S.job = snap; lastState = "running";
    S.es = new EventSource(`/api/jobs/${j.id}/events`);
    S.es.onmessage = ev => onSnapshot(JSON.parse(ev.data));
    renderProgress();
  } catch (e) { toast(e.message, "bad"); }
}

/* ---------------------------------------------------------------- report */
function renderReport() {
  const j = S.job, r = j.report, st = r.stats;
  const cancelled = j.state === "cancelled";
  main.innerHTML = `
  <div class="view">
    <div class="hero">
      <div class="ok-ic" ${cancelled ? 'style="background:rgba(255,181,71,.14);color:var(--warn)"' : ""}>${icon(cancelled ? "alert" : "check")}</div>
      <h1>${t(cancelled ? "Stopped" : "Your vault is organized")}</h1>
      <p class="lead" style="margin:6px 0 0">${t(j.params.inplace ? "{files} moved into {vault} in {t}" : "{files} written into {vault} in {t}", { files: plural(st.written, "file"), vault: `<span class="mono">${esc(r.vault)}</span>`, t: dur(st.seconds) })}</p>
    </div>
    <div class="kpis">
      <div class="kpi"><div class="v" style="color:var(--ok)">${num(st.written)}</div><div class="l">${t(j.params.inplace ? "moved" : "imported")}</div></div>
      <div class="kpi"><div class="v">${num(st.skip_existing)}</div><div class="l">${t("already in vault")}</div></div>
      <div class="kpi"><div class="v">${num(st.duplicates_flagged)}</div><div class="l">${t("duplicates (never deleted)")}</div></div>
      <div class="kpi"><div class="v" style="color:${st.write_errors + st.errors ? "var(--bad)" : "inherit"}">${num(st.write_errors + st.errors)}</div><div class="l">${t("errors")}</div></div>
    </div>
    <div class="row" style="justify-content:center;gap:10px;margin-bottom:24px">
      <button class="btn primary" id="openVault">${icon("external")}${t("Open vault folder")}</button>
      <button class="btn" id="undoBtn">${icon("undo")}${t(j.kind === "reorganize" ? "Undo this reorganization" : "Undo this import")}</button>
      <button class="btn ghost" id="again">${icon("plus")}${t(j.kind === "reorganize" ? "New reorganization" : "New import")}</button>
    </div>
    ${r.errors?.length ? `<div class="card"><div class="card-h"><h2 class="grow">${t("Files with errors")}</h2></div>
      <table class="t"><tr><th>${t("File")}</th><th>${t("Destination")}</th><th>${t("Error")}</th></tr>
      ${r.errors.map(e => `<tr><td>${esc(e.name)}</td><td class="mono dim">${esc(e.dest)}</td><td style="color:var(--bad)">${esc(e.error)}</td></tr>`).join("")}</table></div>` : ""}
    ${st.set_aside ? `<div class="callout">${icon("info")}<div>${t(j.params.inplace ? "{n} similar photos were moved to Set_Aside/." : "{n} similar photos were not imported (they are still in the source).", { n: num(st.set_aside) })}</div></div>` : ""}
  </div>`;
  $("#openVault").onclick = () => api("POST", "/api/open", { path: r.vault }).catch(e => toast(e.message, "bad"));
  $("#again").onclick = () => { const k = j.kind; S.job = null; S.plan = null; go(k === "reorganize" ? "reorganize" : "import"); };
  $("#undoBtn").onclick = () => undoSession(r.vault, r.session, () => { S.job = null; S.plan = null; S.vaultPath = r.vault; go("vault"); });
}

async function undoSession(vault, session, after) {
  if (!(await confirmDialog("Undo this operation?", "Imported copies are deleted (only if unchanged) and moved files go back to their original place.", "Undo", true))) return;
  try {
    const snap = await api("POST", "/api/vault/undo", { path: vault, session });
    await followJob(snap, t("Undoing…"));
    after?.();
  } catch (e) { toast(e.message, "bad"); }
}

function followJob(snap, label) {
  return new Promise((resolve, reject) => {
    const tp = toastProgress(label);
    const es = new EventSource(`/api/jobs/${snap.id}/events`);
    es.onmessage = ev => {
      const s = JSON.parse(ev.data);
      tp.update(s);
      if (["done", "error", "cancelled"].includes(s.state)) {
        es.close(); tp.close();
        if (s.state === "error") { toast(s.error, "bad"); reject(new Error(s.error)); }
        else {
          const r = s.report || {};
          toast(s.kind === "undo" ? t("Undone: {r} restored, {d} removed", { r: num(r.restored), d: num(r.deleted) }) + (r.skipped?.length ? t(", {k} kept", { k: r.skipped.length }) : "")
            : t("Index up to date: {n} files ({h} hashed)", { n: num(r.total), h: num(r.hashed) }), "ok", 7000);
          resolve(s);
        }
      }
    };
  });
}

function toastProgress(label) {
  const el = document.createElement("div");
  el.className = "toast";
  el.innerHTML = `<span class="spin"></span><div style="flex:1"><div>${esc(label)}</div><div class="bar" style="height:6px;margin-top:8px"><i></i></div></div>`;
  $("#toasts").append(el);
  return { update: s => ($("i", el).style.width = `${(s.fraction * 100).toFixed(1)}%`), close: () => el.remove() };
}

/* ================================================================ vault view */
async function renderVault() {
  main.innerHTML = `
  <div class="view">
    <h1>${t("Vault")}</h1>
    <p class="lead">${t("History of imports and reorganizations — undo any of them.")}</p>
    <div class="card"><div class="row">
      <input class="input mono" id="vPath" value="${esc(S.vaultPath)}" placeholder="${t("Vault folder")}">
      <button class="btn" id="vBrowse">${icon("folderOpen")}${t("Browse")}</button>
      <button class="btn" id="vLoad">${icon("refresh")}${t("Load")}</button>
    </div></div>
    <div id="vBody"></div>
  </div>`;
  $("#vBrowse").onclick = async () => {
    const p = await browse({ mode: "local", start: S.vaultPath, title: t("Choose a vault") });
    if (p) { S.vaultPath = p; $("#vPath").value = p; loadVault(); }
  };
  $("#vLoad").onclick = () => { S.vaultPath = $("#vPath").value.trim(); loadVault(); };
  $("#vPath").onkeydown = e => { if (e.key === "Enter") $("#vLoad").click(); };
  if (S.vaultPath) loadVault();
}

async function loadVault() {
  const box = $("#vBody");
  if (!S.vaultPath) return;
  box.innerHTML = `<div class="empty"><span class="spin"></span></div>`;
  let v;
  try { v = await api("GET", `/api/vault?path=${encodeURIComponent(S.vaultPath)}`); }
  catch (e) { box.innerHTML = `<div class="callout bad">${icon("alert")}<div>${esc(e.message)}</div></div>`; return; }
  const reindexBtn = `<button class="btn" id="vReindex">${icon("refresh")}${t(v.exists ? "Rebuild index" : "Index this folder")}</button>`;
  if (v.missing) { box.innerHTML = `<div class="callout bad">${icon("alert")}<div>${t("Folder not found.")}</div></div>`; return; }
  if (!v.exists) {
    box.innerHTML = `<div class="card"><div class="row"><div style="flex:1">${icon("info")} ${t("This folder isn't a vault yet. Indexing it lets future imports skip files already inside.")}</div>${reindexBtn}</div></div>`;
  } else {
    const s = v.stats;
    box.innerHTML = `
      <div class="kpis">
        <div class="kpi"><div class="v">${num(s.files)}</div><div class="l">${t("files")}</div></div>
        <div class="kpi"><div class="v">${bytes(s.bytes)}</div><div class="l">${t("total size")}</div></div>
        <div class="kpi"><div class="v">${s.first ? new Date(s.first).getFullYear() : "—"}</div><div class="l">${t("oldest photo")}</div></div>
        <div class="kpi"><div class="v">${s.last ? new Date(s.last).getFullYear() : "—"}</div><div class="l">${t("newest photo")}</div></div>
      </div>
      <div class="card">
        <div class="card-h"><h2 class="grow">${t("History")}</h2><button class="btn sm" id="vOpen">${icon("external")}${t("Open")}</button>${reindexBtn.replace('class="btn"', 'class="btn sm"')}</div>
        ${v.sessions.length ? `<table class="t"><tr><th>${t("When")}</th><th>${t("Type")}</th><th>${t("Source")}</th><th>${t("Files")}</th><th></th></tr>
          ${v.sessions.map(se => `<tr>
            <td>${fmtDate(se.started * 1000)}</td>
            <td><span class="pill">${t(se.kind === "reorganize" ? (se.settings.mode === "reorganize_inplace" ? "reorganize" : "reorganize → copy") : "import")}</span></td>
            <td class="mono dim" style="max-width:320px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="${esc(se.source)}">${esc(se.source)}</td>
            <td>${num(se.stats.written ?? 0)}</td>
            <td style="text-align:right">${se.undone ? `<span class="pill">${t("undone")}</span>` : se.stats.written ? `<button class="btn sm ghost" data-undo="${se.id}">${icon("undo")}${t("Undo")}</button>` : ""}</td>
          </tr>`).join("")}</table>` : `<div class="dim">${t("No operations yet.")}</div>`}
      </div>`;
    $("#vOpen").onclick = () => api("POST", "/api/open", { path: S.vaultPath });
    $$("[data-undo]", box).forEach(b => b.onclick = () => undoSession(S.vaultPath, +b.dataset.undo, loadVault));
  }
  $("#vReindex").onclick = async () => {
    try { await followJob(await api("POST", "/api/vault/reindex", { path: S.vaultPath }), t("Indexing vault…")); loadVault(); }
    catch (e) { toast(e.message, "bad"); }
  };
}

/* ================================================================ settings */
function renderSettings() {
  const a = S.status.adb;
  main.innerHTML = `
  <div class="view">
    <h1>${t("Settings")}</h1>
    <p class="lead">${t("Phone connection, profiles, language and appearance.")}</p>
    <div class="card">
      <div class="card-h">${icon("globe")}<h2 class="grow">${t("Language")}</h2>
        <div class="seg">${LANGS.map(([k, l]) => `<button data-lang="${k}" class="${lang === k ? "on" : ""}">${l}</button>`).join("")}</div></div>
      <div class="dim" style="font-size:12.5px">${t("Interface language. Vault folder names (Media, Favorites, countries…) stay the same.")}</div>
    </div>
    <div class="card">
      <div class="card-h">${icon("usb")}<h2 class="grow">${t("Android connection (ADB)")}</h2>
        <span class="pill" style="color:${a.ok ? "var(--ok)" : "var(--warn)"}">${t(a.ok ? "ready" : "not found")}</span></div>
      <div class="row"><input class="input mono" id="adbPath" value="${esc(a.path || S.status.app.adb_path || "")}" placeholder="${t("Folder containing adb.exe (platform-tools)")}">
        <button class="btn" id="adbBrowse">${icon("folderOpen")}${t("Browse")}</button><button class="btn primary" id="adbSave">${t("Save")}</button></div>
      <div class="dim" style="margin-top:8px;font-size:12.5px">${a.ok ? esc(a.version) : t("Get “SDK Platform-Tools for Windows” from developer.android.com and unzip it anywhere.")}
        ${t("Works with any Android 8+ phone (tested for Pixel). Photos on the phone are never modified.")}</div>
    </div>
    <div class="card">
      <div class="card-h">${icon("layers")}<h2 class="grow">${t("Profiles")}</h2></div>
      <div class="row">${sel("profile", S.status.profiles.map(n => [n, n]), S.profile.name)}
        <button class="btn" id="pSaveAs">${icon("plus")}${t("Save current as…")}</button>
        <button class="btn danger" id="pDel">${t("Delete")}</button></div>
      <div class="dim" style="margin-top:8px;font-size:12.5px">${t("A profile stores the folder layout, naming, merges and options. Active: <b>{n}</b>", { n: esc(S.profile.name) })}</div>
    </div>
    <div class="card">
      <div class="card-h">${icon("sun")}<h2 class="grow">${t("Appearance")}</h2>
        <div class="seg"><button data-th="dark" class="${document.documentElement.dataset.theme !== "light" ? "on" : ""}">${t("Dark")}</button><button data-th="light" class="${document.documentElement.dataset.theme === "light" ? "on" : ""}">${t("Light")}</button></div></div>
    </div>
    <p class="dim" style="text-align:center;font-size:12px">${t("PhotoVault {v} · local-first: your photos never leave this PC (unless you enable online place names).", { v: esc(S.status.version) })}</p>
  </div>`;
  bindInputs(main, (el, committed) => { if (el.dataset.k === "profile" && committed) switchProfile(el.value).then(() => go("settings")); });
  $("#adbBrowse").onclick = async () => { const p = await browse({ mode: "local", start: $("#adbPath").value, title: t("Folder containing adb.exe") }); if (p) $("#adbPath").value = p; };
  $("#adbSave").onclick = async () => {
    try { await api("POST", "/api/adb/path", { path: $("#adbPath").value }); S.status = await api("GET", "/api/status"); toast("ADB found", "ok"); renderSettings(); pollDevices(); }
    catch (e) { toast(e.message, "bad"); }
  };
  $("#pSaveAs").onclick = async () => {
    const name = await modal({ title: "Save profile as", body: `<div style="padding:6px"><input class="input" id="pn" placeholder="${t("e.g. Pixel 8 – Family vault")}" value=""></div>`, ok: "Save", value: r => $("#pn", r).value.trim() });
    if (!name) return;
    S.profile = { ...S.profile, name };
    await saveProfile();
    S.status = await api("GET", "/api/status");
    toast(t("Profile “{n}” saved", { n: name }), "ok");
    renderSettings();
  };
  $("#pDel").onclick = async () => {
    if (!(await confirmDialog(t("Delete profile “{n}”?", { n: S.profile.name }), "Your vaults are not affected.", "Delete", true))) return;
    await api("DELETE", `/api/profiles/${encodeURIComponent(S.profile.name)}`);
    S.status = await api("GET", "/api/status");
    await switchProfile(S.status.profiles[0] || "default");
    go("settings");
  };
  $$("[data-lang]").forEach(b => b.onclick = async () => {
    setLang(b.dataset.lang);
    translateShell();
    renderSettings();
    pollDevices();
    try { await api("POST", "/api/app/language", { language: lang }); S.status.app.language = lang; } catch (e) { toast(e.message, "bad"); }
  });
  $$("[data-th]").forEach(b => b.onclick = () => {
    document.documentElement.dataset.theme = b.dataset.th;
    try { localStorage.setItem("pv-theme", b.dataset.th); } catch { }
    renderSettings();
  });
}

/* ================================================================ modals */
function modal({ title, body, ok = "OK", danger = false, onMount, value, foot = "" }) {
  return new Promise(resolve => {
    const bg = document.createElement("div");
    bg.className = "modal-bg";
    bg.innerHTML = `<div class="modal"><div class="modal-h"><h2>${esc(t(title))}</h2><button class="btn ghost sm" data-x>${icon("x")}</button></div>
      <div class="modal-b">${body}</div>
      <div class="modal-f"><div class="grow">${foot}</div><button class="btn ghost" data-x>${t("Cancel")}</button><button class="btn ${danger ? "danger" : "primary"}" data-ok>${esc(t(ok))}</button></div></div>`;
    document.body.append(bg);
    const done = v => { bg.remove(); document.removeEventListener("keydown", key); resolve(v); };
    const key = e => { if (bg !== $$(".modal-bg").pop()) return; if (e.key === "Escape") done(null); if (e.key === "Enter" && !e.target.closest("textarea")) $("[data-ok]", bg).click(); };
    document.addEventListener("keydown", key);
    bg.onclick = e => { if (e.target === bg || e.target.closest("[data-x]")) done(null); };
    $("[data-ok]", bg).onclick = () => done(value ? value(bg) : true);
    onMount?.(bg, done);
    $("input", bg)?.focus();
  });
}

const confirmDialog = (title, text, ok = "Continue", danger = false) =>
  modal({ title, body: `<p class="muted" style="margin:6px 8px;min-height:0">${esc(t(text))}</p>`, ok, danger }).then(Boolean);

function browse({ mode, serial, start, title, allowCreate }) {
  let cur = start || (mode === "adb" ? "/sdcard" : "");
  let root;
  const load = async () => {
    const list = $(".modal-b", root);
    list.innerHTML = `<div class="empty"><span class="spin"></span></div>`;
    let data;
    try {
      data = mode === "adb" ? await api("GET", `/api/adb/ls?serial=${encodeURIComponent(serial)}&path=${encodeURIComponent(cur)}`)
        : await api("GET", `/api/fs/ls?path=${encodeURIComponent(cur)}`);
    } catch (e) {
      if (mode === "local" && cur) {
        let up = cur.replace(/[\\/]+$/, "").split(/[\\/]/).slice(0, -1).join("\\");
        if (/^[A-Za-z]:$/.test(up)) up += "\\";
        cur = up && up !== cur ? up : "";
        return load();
      }
      list.innerHTML = `<div class="callout bad">${icon("alert")}<div>${esc(e.message)}</div></div>`; return;
    }
    $("#bPath", root).textContent = cur || t("This PC");
    let crumbs = "";
    if (mode === "adb") {
      const parts = cur.split("/").filter(Boolean);
      crumbs = parts.map((p, i) => `<button data-go="/${parts.slice(0, i + 1).join("/")}">${esc(p)}</button>`).join(`<span class="s">/</span>`);
    } else {
      crumbs = `<button data-go="">${t("This PC")}</button>`;
      if (cur) {
        const parts = cur.replace(/\\+$/, "").split("\\");
        crumbs += parts.map((p, i) => `<span class="s">›</span><button data-go="${esc(parts.slice(0, i + 1).join("\\") + (i === 0 ? "\\" : ""))}">${esc(p)}</button>`).join("");
      }
    }
    let html = `<div class="crumbs">${crumbs}</div>`;
    if (mode === "local" && !cur) {
      html += `<div class="sect">${t("Places")}</div>` + data.places.map(p => `<div class="dir" data-go="${esc(p.path)}">${icon("folder")}${esc(p.name)}</div>`).join("");
      html += `<div class="sect">${t("Drives")}</div>` + data.drives.map(d => `<div class="dir" data-go="${esc(d.path)}">${icon("drive")}${esc(d.name)}<span class="dim">${d.total ? t("{free} free of {total}", { free: bytes(d.free), total: bytes(d.total) }) : ""}</span></div>`).join("");
    } else {
      if (data.is_vault) html += `<div class="callout ok" style="margin:0 6px 8px">${icon("archive")}<div>${t("This folder is a PhotoVault vault.")}</div></div>`;
      html += data.dirs.length ? data.dirs.map(d => {
        const full = mode === "adb" ? `${cur.replace(/\/$/, "")}/${d}` : `${cur.replace(/\\$/, "")}\\${d}`;
        return `<div class="dir" data-go="${esc(full)}">${icon("folder")}${esc(d)}</div>`;
      }).join("") : `<div class="dim" style="padding:14px">${t("No subfolders")}</div>`;
    }
    list.innerHTML = html;
    $$("[data-go]", list).forEach(el => el.onclick = () => { cur = el.dataset.go; load(); });
    $("[data-ok]", root).disabled = mode === "local" && !cur;
  };
  const foot = `<span class="mono dim" id="bPath" style="display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap"></span>`;
  const p = modal({
    title, body: "", ok: "Select this folder", foot,
    onMount: r => {
      root = r;
      if (allowCreate && mode === "local") {
        const b = document.createElement("button");
        b.className = "btn ghost sm"; b.innerHTML = `${icon("plus")}${t("New folder")}`;
        b.onclick = async () => {
          if (!cur) return toast("Open a drive first", "bad");
          const name = await modal({ title: "New folder", body: `<div style="padding:6px"><input class="input" id="nf" placeholder="${t("Folder name")}"></div>`, ok: "Create", value: x => $("#nf", x).value.trim() });
          if (!name) return;
          try { const np = `${cur.replace(/\\$/, "")}\\${name}`; await api("POST", "/api/fs/mkdir", { path: np }); cur = np; load(); }
          catch (e) { toast(e.message, "bad"); }
        };
        $(".modal-h", r).insertBefore(b, $(".modal-h [data-x]", r));
      }
      load();
    },
    value: () => cur,
  });
  return p;
}

boot().catch(e => { main.innerHTML = `<div class="view"><div class="callout bad">${icon("alert")}<div>${t("Could not start: {e}", { e: esc(e.message) })}</div></div></div>`; });
