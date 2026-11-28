// @ts-check
/*
 * Open3e schedule card: shows and edits the weekly time schedule of an Open3e schedule sensor
 * (heating circuits, domestic hot water, DHW circulation of a Vitodens).
 *
 * Dependency free, no build step. Card type: custom:open3e-schedule-card
 *
 *   type: custom:open3e-schedule-card
 *   entity: sensor.<device>_circuit_1_schedule
 *   title: Heating circuit 1   # optional
 */

/**
 * @typedef {{entity: string, title?: string}} CardConfig
 * @typedef {{start: string, stop: string, mode: number}} Phase
 * @typedef {Phase & {key: number}} DraftPhase  A phase in the editor, with a stable key.
 * @typedef {{value: number | string, label: string}} ModeInfo
 * @typedef {{[day: string]: unknown, kind?: string, max_phases?: number, modes?: ModeInfo[],
 *   friendly_name?: string}} ScheduleAttributes  Phases per weekday key (monday ... sunday) as arrays.
 * @typedef {{state: string, attributes: ScheduleAttributes}} StateObject
 * @typedef {{
 *   states: {[entityId: string]: StateObject},
 *   callService: (domain: string, service: string, data?: object, target?: object) => Promise<unknown>,
 *   locale?: {language?: string},
 *   language?: string,
 *   themes?: {darkMode?: boolean},
 *   config?: {time_zone?: string},
 * }} HomeAssistant  The parts of Home Assistant's hass object the card uses.
 * @typedef {(key: string, vars?: {[name: string]: string | number}) => string} Translate
 * @typedef {{index: number, start: number, stop: number}} ValidPhase
 */

const CARD_TYPE = "open3e-schedule-card";
const DAY_KEYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"];
const DAY_MINUTES = 24 * 60;
const TICK_LABELS = ["00", "06", "12", "18", "24"];
const OPTIMISTIC_MS = 20000;

const STRINGS = {
  en: {
    days: ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    daysShort: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
    now: "Now",
    today: "Today",
    mode: {
      reduced: "Reduced",
      normal: "Normal",
      comfort: "Comfort",
      on: "On",
      off: "Off",
      other: "Other",
      unknown: "Unknown",
    },
    modeNumber: "Mode {mode}",
    noPhases: "No phases",
    notAvailable: "The schedule is not available (yet).",
    entityMissing: "Entity not found: {entity}",
    start: "Start",
    end: "End",
    modeLabel: "Mode",
    addPhase: "Add phase",
    deletePhase: "Delete phase",
    noPhasesEditor: "No phases. The default level ({level}) applies all day.",
    copyTo: "Copy to",
    save: "Save",
    cancel: "Cancel",
    saving: "Saving...",
    close: "Close editor",
    editDay: "Edit {day}",
    defaultLevel: "Outside of the phases: {level}",
    errors: {
      tooMany: "A day can have at most {max} phases.",
      time: "Enter a valid time.",
      range: "The end must be after the start.",
      overlap: "Overlaps with the phase ending at {time}.",
      noSlot: "There is no free time left for another phase.",
      save: "Saving {day} failed: {message}",
    },
  },
  de: {
    days: ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"],
    daysShort: ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"],
    now: "Jetzt",
    today: "Heute",
    mode: {
      reduced: "Reduziert",
      normal: "Normal",
      comfort: "Komfort",
      on: "Ein",
      off: "Aus",
      other: "Sonstige",
      unknown: "Unbekannt",
    },
    modeNumber: "Modus {mode}",
    noPhases: "Keine Phasen",
    notAvailable: "Das Zeitprogramm ist (noch) nicht verfügbar.",
    entityMissing: "Entität nicht gefunden: {entity}",
    start: "Beginn",
    end: "Ende",
    modeLabel: "Modus",
    addPhase: "Phase hinzufügen",
    deletePhase: "Phase löschen",
    noPhasesEditor: "Keine Phasen. Die Standardstufe ({level}) gilt den ganzen Tag.",
    copyTo: "Kopieren nach",
    save: "Speichern",
    cancel: "Abbrechen",
    saving: "Speichern...",
    close: "Editor schließen",
    editDay: "{day} bearbeiten",
    defaultLevel: "Außerhalb der Phasen: {level}",
    errors: {
      tooMany: "Ein Tag kann höchstens {max} Phasen haben.",
      time: "Bitte eine gültige Uhrzeit eingeben.",
      range: "Das Ende muss nach dem Beginn liegen.",
      overlap: "Überschneidet sich mit der Phase, die um {time} endet.",
      noSlot: "Es ist keine freie Zeit für eine weitere Phase übrig.",
      save: "Speichern von {day} fehlgeschlagen: {message}",
    },
  },
};

const COLORS = {
  reduced: "var(--o3e-color-reduced, var(--state-climate-cool-color, #2b9af9))",
  normal: "var(--o3e-color-normal, var(--state-climate-heat-color, #ff8100))",
  comfort: "var(--o3e-color-comfort, #e5381a)",
  on: "var(--o3e-color-on, var(--state-climate-heat-color, #ff8100))",
  other: "var(--o3e-color-other, var(--secondary-text-color, #727272))",
};

const STYLE = `
  :host { display: block; color-scheme: light; }
  :host([dark]) { color-scheme: dark; }
  * { box-sizing: border-box; }
  ha-card, .card { display: block; padding: 12px 12px 8px; }
  .header { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;
    padding: 4px 4px 8px; }
  .title { font-size: 18px; font-weight: 500; color: var(--primary-text-color); overflow-wrap: anywhere; }
  .current { display: inline-flex; align-items: center; gap: 6px; font-size: 14px;
    color: var(--secondary-text-color); }
  .current b { color: var(--primary-text-color); font-weight: 500; }
  .dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; flex: none; }
  .message { padding: 16px 4px; color: var(--secondary-text-color); }
  .axis-row, .row { display: grid; grid-template-columns: 44px minmax(0, 1fr) 44px; column-gap: 8px;
    align-items: center; }
  .axis { position: relative; height: 16px; font-size: 11px; color: var(--secondary-text-color); }
  .axis span { position: absolute; top: 0; transform: translateX(-50%); }
  .axis span:first-child { transform: none; }
  .axis span:last-child { transform: translateX(-100%); }
  .day { border-top: 1px solid var(--divider-color); }
  .day:first-of-type { border-top: 0; }
  .row { min-height: 52px; padding: 4px 0 4px 4px; color: var(--primary-text-color); }
  button:focus-visible, input:focus-visible, select:focus-visible {
    outline: 2px solid var(--primary-color); outline-offset: 1px; }
  .name { font-size: 14px; font-weight: 500; }
  .name.today { color: var(--primary-color); font-weight: 700; }
  button.edit { border: 0; background: transparent; color: var(--secondary-text-color); border-radius: 50%;
    -webkit-tap-highlight-color: transparent; }
  button.edit:hover { background: var(--secondary-background-color); color: var(--primary-text-color); }
  button.edit:disabled { opacity: 0.3; }
  dialog { padding: 0; border: 0; border-radius: 16px; width: min(560px, calc(100vw - 32px));
    max-height: calc(100dvh - 32px); color: var(--primary-text-color);
    background: var(--ha-card-background, var(--card-background-color, #fff));
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3); }
  dialog[open] { display: flex; flex-direction: column; }
  dialog::backdrop { background: rgba(0, 0, 0, 0.45); }
  .dialog-header { display: flex; align-items: center; gap: 8px; padding: 8px 8px 8px 20px;
    border-bottom: 1px solid var(--divider-color); }
  .dialog-title { flex: 1; min-width: 0; }
  .dialog-title h2 { margin: 0; font-size: 20px; font-weight: 500; }
  .dialog-title div { font-size: 13px; color: var(--secondary-text-color); overflow-wrap: anywhere; }
  .dialog-body { overflow-y: auto; overscroll-behavior: contain; flex: 1; }
  .dialog-footer { padding: 12px 20px; border-top: 1px solid var(--divider-color); }
  @media (max-width: 600px) {
    dialog { width: 100vw; max-width: 100vw; height: 100dvh; max-height: 100dvh; margin: 0; border-radius: 0; }
    .dialog-footer { padding-bottom: max(12px, env(safe-area-inset-bottom)); }
  }
  .bar { position: relative; height: 22px; border-radius: 6px; overflow: hidden;
    background: var(--o3e-track, var(--divider-color)); }
  .bar .default { position: absolute; inset: 0; opacity: 0.3; }
  .bar .seg { position: absolute; top: 0; bottom: 0; }
  .bar .ticks { position: absolute; inset: 0; pointer-events: none;
    background: repeating-linear-gradient(to right, transparent 0, transparent calc(12.5% - 1px),
      var(--card-background-color, #fff) calc(12.5% - 1px), var(--card-background-color, #fff) 12.5%);
    opacity: 0.85; }
  .times { grid-column: 2; display: flex; flex-wrap: wrap; gap: 2px 12px; font-size: 12px;
    color: var(--secondary-text-color); min-height: 16px; }
  .times span { display: inline-flex; align-items: center; gap: 4px; }
  .times .dot { width: 8px; height: 8px; }
  .editor { padding: 16px 20px; display: grid; gap: 16px; }
  .preview { display: grid; gap: 2px; }
  .hint { font-size: 12px; color: var(--secondary-text-color); }
  .phases { display: grid; gap: 12px; }
  .phase { display: flex; flex-wrap: wrap; gap: 8px; align-items: flex-end; padding-bottom: 12px;
    border-bottom: 1px dashed var(--divider-color); }
  .phase:last-child { border-bottom: 0; padding-bottom: 0; }
  .field { display: grid; gap: 2px; font-size: 12px; color: var(--secondary-text-color); flex: 1 1 110px;
    min-width: 0; }
  .field.mode { flex: 2 1 150px; }
  .field.selector { color: var(--primary-text-color); }
  input, select { font: inherit; font-size: 16px; min-height: 44px; width: 100%; padding: 0 8px;
    color: var(--primary-text-color); background: var(--card-background-color, #fff);
    border: 1px solid var(--divider-color); border-radius: 8px; }
  input[aria-invalid="true"] { border-color: var(--error-color, #db4437); }
  button { font: inherit; font-size: 14px; min-height: 44px; min-width: 44px; padding: 0 16px; cursor: pointer;
    color: var(--primary-text-color); background: var(--card-background-color, #fff);
    border: 1px solid var(--divider-color); border-radius: 8px; }
  button:disabled { opacity: 0.5; cursor: default; }
  button.primary { color: var(--text-primary-color, #fff); background: var(--primary-color);
    border-color: var(--primary-color); }
  button.icon { padding: 0; flex: none; display: inline-flex; align-items: center; justify-content: center; }
  button.icon svg { width: 22px; height: 22px; }
  .phase-error { flex: 1 0 100%; font-size: 12px; color: var(--error-color, #db4437); }
  .copy { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  .copy .label { font-size: 14px; color: var(--secondary-text-color); margin-right: 4px; }
  button.chip { border-radius: 22px; padding: 0 14px; }
  button.chip[aria-pressed="true"] { color: var(--text-primary-color, #fff); background: var(--primary-color);
    border-color: var(--primary-color); }
  .error { font-size: 14px; color: var(--error-color, #db4437); }
  .error:empty { display: none; }
  .actions { display: flex; flex-wrap: wrap; gap: 8px; justify-content: flex-end; }
  .legend { display: flex; flex-wrap: wrap; gap: 4px 14px; padding: 8px 4px 4px; font-size: 12px;
    color: var(--secondary-text-color); border-top: 1px solid var(--divider-color); margin-top: 4px; }
  .legend span { display: inline-flex; align-items: center; gap: 4px; }
  @media (max-width: 360px) {
    ha-card, .card { padding: 8px 8px 4px; }
    .axis-row, .row { grid-template-columns: 34px minmax(0, 1fr) 44px; column-gap: 6px; }
  }
`;

const TRASH_PATH = "M19,4H15.5L14.5,3H9.5L8.5,4H5V6H19M6,19A2,2 0 0,0 8,21H16A2,2 0 0,0 18,19V7H6V19Z";
const CHEVRON_RIGHT_PATH = "M8.59,16.58L13.17,12L8.59,7.41L10,6L16,12L10,18L8.59,16.58Z";
const CLOSE_PATH =
  "M19,6.41L17.59,5L12,10.59L6.41,5L5,6.41L10.59,12L5,17.59L6.41,19L12,13.41L17.59,19L19,17.59L13.41,12L19,6.41Z";

/**
 * Create an element with attributes, properties and children (strings become text nodes).
 * @param {string} tag
 * @param {{[name: string]: any}} [props]
 * @param {...any} children
 * @returns {any} the element (any: callers set properties like disabled or value on it)
 */
function h(tag, props = {}, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === undefined || value === null || value === false) continue;
    if (key === "class") el.className = value;
    else if (key === "text") el.textContent = value;
    else if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
    else if (key === "value" || key === "disabled" || key === "hidden") el[key] = value;
    else el.setAttribute(key, value === true ? "" : String(value));
  }
  for (const child of children.flat()) {
    if (child === undefined || child === null || child === false) continue;
    el.append(child);
  }
  return el;
}

/**
 * @param {string} path SVG path data of a 24x24 icon
 * @returns {SVGSVGElement}
 */
function svgIcon(path) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  const p = document.createElementNS(ns, "path");
  p.setAttribute("d", path);
  p.setAttribute("fill", "currentColor");
  svg.append(p);
  return svg;
}

/**
 * Minutes since midnight of HH:MM, null if invalid. 24:00 is only allowed as an end.
 * @param {unknown} value
 * @param {boolean} [allowEndOfDay]
 * @returns {number | null}
 */
function toMinutes(value, allowEndOfDay = false) {
  const match = /^(\d{1,2}):(\d{2})$/.exec(String(value ?? "").trim());
  if (!match) return null;
  const hour = Number(match[1]);
  const minute = Number(match[2]);
  if (minute > 59) return null;
  if (hour === 24 && minute === 0) return allowEndOfDay ? DAY_MINUTES : null;
  return hour > 23 ? null : hour * 60 + minute;
}

/**
 * @param {number} minutes since midnight
 * @returns {string} HH:MM
 */
function toTime(minutes) {
  return `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;
}

/**
 * Index of today (Monday = 0) in the time zone of Home Assistant where the browser supports Temporal.
 * @param {string} [timeZone]
 * @returns {number}
 */
function todayIndex(timeZone) {
  try {
    // Temporal is not in TypeScript's DOM lib yet
    const temporal = /** @type {any} */ (globalThis).Temporal;
    if (temporal) {
      return temporal.Now.plainDateISO(timeZone || undefined).dayOfWeek - 1;
    }
  } catch (_) {
    // unknown time zone: fall through to the browser's local time
  }
  return (new Date().getDay() + 6) % 7;
}

/**
 * Validate the phases of a day like the integration does. Returns a map of phase index to message.
 * @param {Phase[]} phases
 * @param {number} maxPhases
 * @param {Translate} t
 * @returns {{errors: {[index: number]: string}, general: string, ok: boolean}}
 */
function validatePhases(phases, maxPhases, t) {
  /** @type {{[index: number]: string}} */
  const errors = {};
  /** @type {ValidPhase[]} */
  const valid = [];
  phases.forEach((phase, index) => {
    const start = toMinutes(phase.start);
    const stop = toMinutes(phase.stop, true);
    if (start === null || stop === null) errors[index] = t("errors.time");
    else if (start >= stop) errors[index] = t("errors.range");
    else valid.push({ index, start, stop });
  });
  valid.sort((a, b) => a.start - b.start);
  for (let i = 1; i < valid.length; i++) {
    if (valid[i].start < valid[i - 1].stop && !(valid[i].index in errors)) {
      errors[valid[i].index] = t("errors.overlap", { time: toTime(valid[i - 1].stop) });
    }
  }
  const general = phases.length > maxPhases ? t("errors.tooMany", { max: maxPhases }) : "";
  return { errors, general, ok: !general && Object.keys(errors).length === 0 };
}

/**
 * The largest free gap of the day as [start, stop] in minutes, null if less than ten minutes are free.
 * @param {Phase[]} phases
 * @returns {[number, number] | null}
 */
function findFreeSlot(phases) {
  /** @type {[number, number][]} */
  const taken = [];
  for (const p of phases) {
    const start = toMinutes(p.start);
    const stop = toMinutes(p.stop, true);
    if (start !== null && stop !== null && start < stop) taken.push([start, stop]);
  }
  taken.sort((a, b) => a[0] - b[0]);
  /** @type {[number, number][]} */
  const gaps = [];
  let cursor = 0;
  for (const [start, stop] of taken) {
    if (start > cursor) gaps.push([cursor, start]);
    cursor = Math.max(cursor, stop);
  }
  if (cursor < DAY_MINUTES) gaps.push([cursor, DAY_MINUTES]);
  /** @type {[number, number] | null} */
  let best = null;
  for (const gap of gaps) {
    if (gap[1] - gap[0] >= 10 && (best === null || gap[1] - gap[0] > best[1] - best[0])) best = gap;
  }
  if (best === null) return null;
  const start = Math.ceil(best[0] / 10) * 10;
  const stop = Math.min(best[1], start + 60);
  return start < stop ? [start, stop] : null;
}

class Open3eScheduleCard extends HTMLElement {
  /**
   * @param {HomeAssistant} hass
   * @returns {{entity: string}}
   */
  static getStubConfig(hass) {
    const entity = Object.entries(hass?.states ?? {}).find(
      ([id, state]) =>
        id.startsWith("sensor.") && state.attributes?.kind !== undefined && state.attributes?.max_phases !== undefined,
    );
    return { entity: entity ? entity[0] : "" };
  }

  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    /** @type {CardConfig | null} */
    this._config = null;
    /** @type {HomeAssistant | null} */
    this._hass = null;
    /** @type {StateObject | undefined} */
    this._stateObj = undefined;
    /** @type {number | null} index of the day in the open editor */
    this._openDay = null;
    /** @type {DraftPhase[]} */
    this._draft = [];
    /** @type {Set<number>} */
    this._copyTo = new Set();
    this._busy = false;
    this._saveError = "";
    /** @type {{[index: number]: {phases: Phase[], before: string | undefined, at: number}}} */
    this._optimistic = {};
    this._nextKey = 1;
    this._rendered = false;
    this._useHaSelectors = false;
    /** @type {any} element references of the card, set with the skeleton (any: many lookups of known elements) */
    this._els = null;
    /** @type {{wrapper: HTMLElement, row: any, edit: any}[]} */
    this._dayEls = [];
    /** @type {any} element references of the open editor */
    this._editor = null;
  }

  /** @param {CardConfig} config */
  setConfig(config) {
    if (!config || typeof config.entity !== "string" || !config.entity) {
      throw new Error("The card needs an entity.");
    }
    this._config = { ...config };
    this._stateObj = undefined;
    this._openDay = null;
    this._rendered = false;
    if (this._hass) this._update();
  }

  /** @param {HomeAssistant} hass */
  set hass(hass) {
    this._hass = hass;
    this.toggleAttribute("dark", Boolean(hass?.themes?.darkMode));
    this._update();
  }

  /** @returns {number} */
  getCardSize() {
    return 9;
  }

  /** @returns {{columns: number, rows: string, min_columns: number}} */
  getGridOptions() {
    return { columns: 12, rows: "auto", min_columns: 6 };
  }

  // ----- helpers

  /**
   * @param {string} key dotted path into STRINGS
   * @returns {any} a string, or an array for the day names
   */
  _lookup(key) {
    const language = String(this._hass?.locale?.language ?? this._hass?.language ?? "en").toLowerCase();
    const strings = /** @type {{[language: string]: any}} */ (STRINGS);
    const dictionary = strings[language] ?? strings[language.split("-")[0]] ?? STRINGS.en;
    /** @param {any} source */
    const find = (source) => key.split(".").reduce((node, part) => node?.[part], source);
    return find(dictionary) ?? find(STRINGS.en);
  }

  /**
   * @param {string} key
   * @param {{[name: string]: string | number}} [vars]
   * @returns {string}
   */
  _t(key, vars = {}) {
    let text = this._lookup(key);
    if (typeof text !== "string") return key;
    for (const [name, value] of Object.entries(vars)) text = text.replaceAll(`{${name}}`, String(value));
    return text;
  }

  /**
   * @param {number} index
   * @returns {string}
   */
  _dayName(index) {
    return this._lookup("days")?.[index] ?? DAY_KEYS[index];
  }

  /** @returns {ScheduleAttributes} */
  get _attributes() {
    return this._stateObj?.attributes ?? {};
  }

  /** @returns {number} */
  get _maxPhases() {
    return Number(this._attributes.max_phases) || 8;
  }

  /** @returns {"domestic_hot_water" | "circuit"} */
  get _kind() {
    return this._attributes.kind === "domestic_hot_water" ? "domestic_hot_water" : "circuit";
  }

  /** @returns {string} */
  get _defaultLabel() {
    return this._kind === "circuit" ? "reduced" : "off";
  }

  /**
   * value (number) to label (reduced, normal, comfort, on) of the modes the integration offers
   * @returns {Map<number, string>}
   */
  get _modeLabels() {
    /** @type {Map<number, string>} */
    const labels = new Map();
    for (const mode of this._attributes.modes ?? []) labels.set(Number(mode.value), String(mode.label));
    return labels;
  }

  /**
   * @param {string} label
   * @returns {string}
   */
  _modeText(label) {
    return this._t(`mode.${label}`);
  }

  /**
   * @param {number | string} value
   * @returns {string}
   */
  _modeName(value) {
    const label = this._modeLabels.get(Number(value));
    return label ? this._modeText(label) : this._t("modeNumber", { mode: value });
  }

  /**
   * @param {number | string} value
   * @returns {string} CSS color
   */
  _modeColor(value) {
    return this._labelColor(this._modeLabels.get(Number(value)));
  }

  /**
   * @param {string} [label]
   * @returns {string} CSS color
   */
  _labelColor(label) {
    return (/** @type {{[label: string]: string}} */ (COLORS))[label ?? ""] ?? COLORS.other;
  }

  /**
   * The saved phases of a day (or the ones just saved, until the entity reports them), null if unknown.
   * @param {number} index
   * @returns {Phase[] | null}
   */
  _savedPhases(index) {
    const reported = /** @type {Phase[] | undefined} */ (this._attributes[DAY_KEYS[index]]);
    const pending = this._optimistic[index];
    if (pending) {
      if (JSON.stringify(reported) === pending.before && Date.now() - pending.at < OPTIMISTIC_MS) {
        return pending.phases;
      }
      delete this._optimistic[index];
    }
    return Array.isArray(reported) ? reported : null;
  }

  /**
   * @param {Phase[]} phases
   * @returns {Phase[]}
   */
  _normalize(phases) {
    return phases.map((p) => ({
      start: toTime(toMinutes(p.start) ?? 0),
      stop: toTime(toMinutes(p.stop, true) ?? 0),
      mode: Number(p.mode),
    }));
  }

  // ----- bar

  /**
   * @param {Phase[] | null} phases
   * @returns {any}
   */
  _bar(phases) {
    const bar = h("div", { class: "bar" });
    bar.append(h("div", { class: "default", style: `background: ${this._labelColor(this._defaultLabel)}` }));
    if (this._kind === "domestic_hot_water") bar.firstChild.style.opacity = "0";
    // Ticks sit on the background only, the phases are drawn over them as solid blocks like in the app.
    bar.append(h("div", { class: "ticks" }));
    for (const phase of phases ?? []) {
      const start = toMinutes(phase.start);
      const stop = toMinutes(phase.stop, true);
      if (start === null || stop === null || start >= stop) continue;
      bar.append(
        h("div", {
          class: "seg",
          style: `left: ${(start / DAY_MINUTES) * 100}%; width: ${((stop - start) / DAY_MINUTES) * 100}%; background: ${this._modeColor(phase.mode)}`,
        }),
      );
    }
    return bar;
  }

  /** @returns {any} */
  _axis() {
    return h(
      "div",
      { class: "axis", "aria-hidden": "true" },
      TICK_LABELS.map((label, i) => h("span", { style: `left: ${(i / 4) * 100}%`, text: label })),
    );
  }

  /**
   * @param {Phase[] | null} phases
   * @returns {string}
   */
  _summary(phases) {
    if (!phases) return this._t("notAvailable");
    if (phases.length === 0) return this._t("noPhases");
    return phases
      .map((p) => `${p.start}-${p.stop} ${this._modeName(p.mode)}`)
      .join(", ");
  }

  // ----- rendering

  /** Render again where the entity changed. */
  _update() {
    if (!this._config || !this._hass) return;
    const stateObj = this._hass.states?.[this._config.entity];
    if (!this._rendered) {
      this._stateObj = stateObj;
      this._renderSkeleton();
      this._rendered = true;
    } else if (stateObj === this._stateObj) {
      return;
    } else {
      this._stateObj = stateObj;
    }
    this._renderData();
  }

  /** Build the static structure of the card and the dialog once. */
  _renderSkeleton() {
    const root = /** @type {ShadowRoot} */ (this.shadowRoot);
    root.replaceChildren(
      h("style", { text: STYLE }),
      h(
        "ha-card",
        { class: "card" },
        h("div", { class: "header" }, h("div", { class: "title" }), h("div", { class: "current" })),
        h("div", { class: "message", role: "status", hidden: true }),
        h("div", { class: "days" }),
        h("div", { class: "legend" }),
      ),
      h(
        "dialog",
        { "aria-labelledby": "dialog-day" },
        h(
          "div",
          { class: "dialog-header" },
          h("div", { class: "dialog-title" }, h("h2", { id: "dialog-day" }), h("div")),
          h(
            "button",
            { type: "button", class: "icon edit close", onclick: () => this._closeDialog() },
            svgIcon(CLOSE_PATH),
          ),
        ),
        h("div", { class: "dialog-body" }),
        h("div", { class: "dialog-footer" }),
      ),
    );
    const dialog = root.querySelector("dialog");
    this._els = {
      title: root.querySelector(".title"),
      current: root.querySelector(".current"),
      message: root.querySelector(".message"),
      days: root.querySelector(".days"),
      legend: root.querySelector(".legend"),
      dialog,
      dialogDay: dialog.querySelector(".dialog-title h2"),
      dialogEntity: dialog.querySelector(".dialog-title div"),
      dialogClose: dialog.querySelector("button.close"),
      dialogBody: dialog.querySelector(".dialog-body"),
      dialogFooter: dialog.querySelector(".dialog-footer"),
    };
    // Escape closes the dialog through its cancel event; keep it open while saving.
    dialog.addEventListener("cancel", (event) => {
      event.preventDefault();
      this._closeDialog();
    });
    // A tap on the backdrop (outside the dialog's box) closes it as well.
    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) this._closeDialog();
    });
    this._dayEls = [];
    this._els.days.append(
      h("div", { class: "axis-row" }, h("div"), this._axis(), h("div")),
      ...DAY_KEYS.map((_, index) => {
        const row = h("div", { class: "row" });
        const edit = h(
          "button",
          { type: "button", class: "icon edit", onclick: () => this._openDialog(index) },
          svgIcon(CHEVRON_RIGHT_PATH),
        );
        const wrapper = h("div", { class: "day" }, row);
        this._dayEls.push({ wrapper, row, edit });
        return wrapper;
      }),
    );
  }

  /** Fill the card from the entity: title, current level, day rows and legend. */
  _renderData() {
    const stateObj = this._stateObj;
    const { title, current, message, days, legend } = this._els;
    title.textContent = this._config.title || stateObj?.attributes?.friendly_name || this._config.entity;
    current.replaceChildren();

    const available = stateObj && stateObj.state !== "unavailable" && Array.isArray(this._attributes.modes);
    message.hidden = Boolean(available);
    days.hidden = !available;
    legend.hidden = !available;
    if (!stateObj) message.textContent = this._t("entityMissing", { entity: this._config.entity });
    else if (!available) message.textContent = this._t("notAvailable");
    if (!available) return;

    if (stateObj.state && stateObj.state !== "unknown") {
      current.append(
        h("span", { class: "dot", style: `background: ${this._labelColor(stateObj.state)}` }),
        `${this._t("now")}: `,
        h("b", { text: this._modeText(stateObj.state) }),
      );
    }

    const today = todayIndex(this._hass.config?.time_zone);
    this._dayEls.forEach(({ row, edit }, index) => {
      const phases = this._savedPhases(index);
      row.setAttribute("role", "group");
      row.setAttribute("aria-label", `${this._dayName(index)}${index === today ? ` (${this._t("today")})` : ""}: ${this._summary(phases)}`);
      edit.disabled = !phases;
      edit.setAttribute("aria-label", this._t("editDay", { day: this._dayName(index) }));
      edit.title = this._t("editDay", { day: this._dayName(index) });
      row.replaceChildren(
        h("div", { class: `name${index === today ? " today" : ""}`, text: this._lookup("daysShort")[index] }),
        phases ? this._bar(phases) : h("div", { class: "hint", text: this._t("notAvailable") }),
        edit,
        h(
          "div",
          { class: "times", "aria-hidden": "true" },
          (phases ?? []).map((p) =>
            h("span", {}, h("span", { class: "dot", style: `background: ${this._modeColor(p.mode)}` }), `${p.start}-${p.stop}`),
          ),
        ),
      );
    });

    const legendLabels = [...this._modeLabels.values()];
    const legendItems = legendLabels.map((label) =>
      h("span", {}, h("span", { class: "dot", style: `background: ${this._labelColor(label)}` }), this._modeText(label)),
    );
    if (this._kind === "domestic_hot_water") {
      legendItems.push(h("span", { text: this._t("defaultLevel", { level: this._modeText(this._defaultLabel) }) }));
    }
    legend.replaceChildren(...legendItems);
  }

  // ----- editor

  /**
   * Make Home Assistant's selectors (ha-selector, as used in HA's own forms) available for the time and mode fields. Dashboards usually have
   * it already; otherwise the card helpers load it with a card editor. False when it can't be loaded, then the
   * dialog falls back to the browser's time input.
   * @returns {Promise<boolean>}
   */
  async _ensureHaSelectors() {
    if (customElements.get("ha-selector")) return true;
    try {
      const load = (async () => {
        // Home Assistant's card helpers and the card classes are not typed here
        const helpers = await /** @type {any} */ (window).loadCardHelpers?.();
        const card = await helpers?.createCardElement({ type: "entities", entities: [] });
        await card?.constructor?.getConfigElement?.();
        await customElements.whenDefined("ha-selector");
      })();
      await Promise.race([load, new Promise((resolve) => setTimeout(resolve, 3000))]);
    } catch (error) {
      // Fall back to the browser's time input
    }
    return Boolean(customElements.get("ha-selector"));
  }

  /**
   * A labelled time field for "HH:MM" values: HA's time selector where available, else the browser's input.
   * @param {string} label
   * @param {string} value
   * @param {(value: string) => void} onValue
   * @returns {{field: any, input: any}} the wrapper to insert and the input element (a custom element or an input)
   */
  _timeField(label, value, onValue) {
    if (this._useHaSelectors) {
      // ha-selector is a Home Assistant element with hass/selector/label/value properties, not typed here
      const input = /** @type {any} */ (document.createElement("ha-selector"));
      input.hass = this._hass;
      input.selector = { time: { no_second: true } };
      input.label = label;
      input.required = true;
      input.value = `${value}:00`;
      input.addEventListener("value-changed", (event) => {
        // HA's selectors are controlled: hand the new value back so the field keeps showing it
        input.value = event.detail?.value;
        onValue(String(event.detail?.value ?? "").slice(0, 5));
      });
      return { field: h("div", { class: "field selector" }, input), input };
    }
    const input = h("input", {
      type: "time",
      step: "600",
      required: true,
      value,
      onchange: (event) => onValue(event.target.value),
      oninput: (event) => onValue(event.target.value),
    });
    return { field: h("label", { class: "field" }, label, input), input };
  }

  /**
   * The mode dropdown of a phase: HA's select selector where available, else the browser's select.
   * @param {[number, string | null][]} modeOptions mode value and its label (null for a mode the integration doesn't list)
   * @param {number} current
   * @param {(value: number) => void} onValue
   * @returns {any} the field element
   */
  _modeField(modeOptions, current, onValue) {
    const options = modeOptions.map(([value, label]) => ({
      value: String(value),
      label: label ? this._modeText(label) : this._t("modeNumber", { mode: value }),
    }));
    if (this._useHaSelectors) {
      const input = /** @type {any} */ (document.createElement("ha-selector"));
      input.hass = this._hass;
      input.selector = { select: { options, mode: "dropdown" } };
      input.label = this._t("modeLabel");
      input.required = true;
      input.value = String(current);
      input.addEventListener("value-changed", (event) => {
        input.value = event.detail?.value;
        const value = Number(event.detail?.value);
        if (Number.isInteger(value)) onValue(value);
      });
      return h("div", { class: "field mode selector" }, input);
    }
    const select = h(
      "select",
      { onchange: (event) => onValue(Number(event.target.value)) },
      options.map((option) =>
        h("option", {
          value: option.value,
          text: option.label,
          ...(option.value === String(current) ? { selected: true } : {}),
        }),
      ),
    );
    return h("label", { class: "field mode" }, this._t("modeLabel"), select);
  }

  /**
   * Open the editor dialog of a day with a draft of its saved phases.
   * @param {number} index
   * @returns {Promise<void>}
   */
  async _openDialog(index) {
    if (this._busy || this._openDay !== null) return;
    const phases = this._savedPhases(index);
    if (!phases) return;
    this._openDay = index;
    this._useHaSelectors = await this._ensureHaSelectors();
    this._draft = this._normalize(phases)
      .sort((a, b) => toMinutes(a.start) - toMinutes(b.start))
      .map((p) => ({ ...p, key: this._nextKey++ }));
    this._copyTo = new Set();
    this._saveError = "";
    const { dialog, dialogDay, dialogEntity, dialogClose } = this._els;
    dialogDay.textContent = this._dayName(index);
    dialogEntity.textContent = this._els.title.textContent;
    dialogClose.setAttribute("aria-label", this._t("close"));
    dialogClose.title = this._t("close");
    this._renderEditor();
    dialog.showModal();
    this._els.dialogBody.scrollTop = 0;
  }

  /** Close the dialog without saving (not while a save is running) and give the focus back to the day's button. */
  _closeDialog() {
    if (this._busy || this._openDay === null) return;
    const index = this._openDay;
    this._els.dialog.close();
    this._els.dialogBody.replaceChildren();
    this._els.dialogFooter.replaceChildren();
    this._openDay = null;
    this._editor = null;
    this._dayEls[index].edit.focus();
  }

  /** (Re)build the editor of the open day from the draft; called when phases are added or removed only. */
  _renderEditor() {
    const index = this._openDay;
    const modeOptions = [...this._modeLabels.entries()];
    const known = new Set(modeOptions.map(([value]) => value));
    for (const phase of this._draft) {
      if (!known.has(phase.mode)) {
        known.add(phase.mode);
        modeOptions.push([phase.mode, null]);
      }
    }

    const refs = { phaseErrors: [], inputs: [] };
    const phaseEls = this._draft.map((phase, i) => {
      const start = this._timeField(this._t("start"), phase.start, (value) => this._onTime(phase, "start", value));
      // A time field cannot hold 24:00: the end of the day is shown, and read back, as 00:00.
      const stop = this._timeField(this._t("end"), phase.stop === "24:00" ? "00:00" : phase.stop, (value) =>
        this._onTime(phase, "stop", value),
      );
      const mode = this._modeField(modeOptions, phase.mode, (value) => this._onMode(phase, value));
      const error = h("div", { class: "phase-error", role: "alert", hidden: true });
      refs.inputs.push([start.input, stop.input]);
      refs.phaseErrors.push(error);
      return h(
        "div",
        { class: "phase" },
        start.field,
        stop.field,
        mode,
        h(
          "button",
          {
            type: "button",
            class: "icon",
            "aria-label": `${this._t("deletePhase")} ${i + 1}`,
            title: this._t("deletePhase"),
            onclick: () => this._deletePhase(phase),
          },
          svgIcon(TRASH_PATH),
        ),
        error,
      );
    });

    refs.preview = h("div", { class: "preview" });
    refs.empty = h("div", { class: "hint", hidden: this._draft.length > 0 });
    refs.empty.textContent = this._t("noPhasesEditor", { level: this._modeText(this._defaultLabel) });
    refs.add = h("button", { type: "button", onclick: () => this._addPhase() }, `+ ${this._t("addPhase")}`);
    refs.error = h("div", { class: "error", role: "alert" });
    refs.save = h("button", { type: "button", class: "primary", onclick: () => this._save() }, this._t("save"));
    refs.cancel = h("button", { type: "button", onclick: () => this._closeDialog() }, this._t("cancel"));
    refs.chips = DAY_KEYS.map((_, other) =>
      other === index
        ? null
        : h("button", {
            type: "button",
            class: "chip",
            "aria-pressed": String(this._copyTo.has(other)),
            text: this._lookup("daysShort")[other],
            title: this._dayName(other),
            onclick: (event) => {
              if (this._copyTo.has(other)) this._copyTo.delete(other);
              else this._copyTo.add(other);
              event.currentTarget.setAttribute("aria-pressed", String(this._copyTo.has(other)));
            },
          }),
    );

    this._els.dialogBody.replaceChildren(
      h(
        "div",
        { class: "editor" },
        refs.preview,
        h("div", { class: "phases" }, phaseEls),
        refs.empty,
        refs.add,
        h("div", { class: "copy", role: "group", "aria-label": this._t("copyTo") }, h("span", { class: "label", text: this._t("copyTo") }), refs.chips),
        refs.error,
      ),
    );
    this._els.dialogFooter.replaceChildren(h("div", { class: "actions" }, refs.cancel, refs.save));
    this._editor = refs;
    this._refreshEditor();
  }

  /** Update the parts of the editor that depend on the draft without touching the inputs (keeps focus). */
  _refreshEditor() {
    const refs = this._editor;
    if (!refs) return;
    const result = validatePhases(this._draft, this._maxPhases, (key, vars) => this._t(key, vars));
    refs.preview.replaceChildren(this._bar(this._draft), this._axis());
    refs.phaseErrors.forEach((el, i) => {
      const message = result.errors[i] ?? "";
      el.textContent = message;
      el.hidden = !message;
      refs.inputs[i].forEach((input) => input.setAttribute("aria-invalid", String(Boolean(message))));
    });
    refs.empty.hidden = this._draft.length > 0;
    refs.add.disabled = this._busy || this._draft.length >= this._maxPhases;
    refs.save.disabled = this._busy || !result.ok;
    refs.save.textContent = this._busy ? this._t("saving") : this._t("save");
    refs.cancel.disabled = this._busy;
    this._els.dialogClose.disabled = this._busy;
    refs.chips.forEach((chip) => chip && (chip.disabled = this._busy));
    refs.error.textContent = this._saveError || result.general;
  }

  /**
   * @param {DraftPhase} phase
   * @param {"start" | "stop"} field
   * @param {string} value HH:MM
   */
  _onTime(phase, field, value) {
    // 00:00 as an end means the end of the day
    phase[field] = field === "stop" && value === "00:00" ? "24:00" : value;
    this._saveError = "";
    this._refreshEditor();
  }

  /**
   * @param {DraftPhase} phase
   * @param {number} value
   */
  _onMode(phase, value) {
    phase.mode = value;
    this._refreshEditor();
  }

  /** @param {DraftPhase} phase */
  _deletePhase(phase) {
    this._draft = this._draft.filter((p) => p !== phase);
    this._saveError = "";
    this._renderEditor();
  }

  _addPhase() {
    const slot = findFreeSlot(this._draft);
    if (!slot) {
      this._saveError = this._t("errors.noSlot");
      this._refreshEditor();
      return;
    }
    const modes = [...this._modeLabels.entries()];
    const preferred = modes.find(([, label]) => label === "normal") ?? modes[0];
    this._draft.push({
      start: toTime(slot[0]),
      stop: toTime(slot[1]),
      mode: preferred ? preferred[0] : 3,
      key: this._nextKey++,
    });
    this._draft.sort((a, b) => (toMinutes(a.start) ?? 0) - (toMinutes(b.start) ?? 0));
    this._saveError = "";
    this._renderEditor();
  }

  /**
   * Save the draft for the open day and the days to copy to, one service call per day in sequence.
   * @returns {Promise<void>}
   */
  async _save() {
    if (this._busy || this._openDay === null) return;
    const index = this._openDay;
    const result = validatePhases(this._draft, this._maxPhases, (key, vars) => this._t(key, vars));
    if (!result.ok) return;

    const phases = this._normalize(this._draft).sort((a, b) => toMinutes(a.start) - toMinutes(b.start));
    const targets = [index, ...[...this._copyTo].sort((a, b) => a - b)];
    this._busy = true;
    this._saveError = "";
    this._refreshEditor();

    for (const target of targets) {
      try {
        const before = JSON.stringify(this._attributes[DAY_KEYS[target]]);
        await this._hass.callService(
          "open3e",
          "set_schedule",
          { day: DAY_KEYS[target], phases },
          { entity_id: this._config.entity },
        );
        this._optimistic[target] = { phases, before, at: Date.now() };
      } catch (error) {
        this._busy = false;
        this._saveError = this._t("errors.save", {
          day: this._dayName(target),
          message: error?.message ?? String(error),
        });
        this._renderData();
        this._refreshEditor();
        return;
      }
    }

    this._busy = false;
    this._closeDialog();
    this._renderData();
  }
}

// The integration loads this module very early, before Home Assistant's frontend replaces window.customElements with
// its scoped registry, and a card defined before that swap is lost. So wait until the frontend's root element exists
// and define the card in the registry that is current then.
customElements.whenDefined("home-assistant").then(() => {
  if (!window.customElements.get(CARD_TYPE)) {
    window.customElements.define(CARD_TYPE, Open3eScheduleCard);
  }
});

// The list of cards for the dashboard's card picker; Home Assistant reads it from window
const customCards = /** @type {{type: string, name: string, description: string, preview: boolean}[]} */ (
  (/** @type {any} */ (window).customCards ??= [])
);
if (!customCards.some((card) => card.type === CARD_TYPE)) {
  customCards.push({
    type: CARD_TYPE,
    name: "Open3e schedule",
    description: "Shows and edits the weekly time schedule of an Open3e heating circuit or the domestic hot water.",
    preview: true,
  });
}
