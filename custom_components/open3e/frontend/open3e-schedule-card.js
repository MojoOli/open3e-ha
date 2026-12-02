// @ts-check
/*
 * Open3e schedule card: shows and edits the weekly time schedule of an Open3e schedule sensor
 * (heating circuits, domestic hot water, DHW circulation of a Vitodens).
 *
 * Built with Lit, vendored as lit-core.min.js (Lit 3.3.3, BSD-3-Clause, the unmodified core/lit-core.min.js of
 * github.com/lit/dist at tag v3.3.3). To update it, copy core/lit-core.min.js of the new tag and change the version in
 * the import below. No build step. Card type: custom:open3e-schedule-card
 *
 *   type: custom:open3e-schedule-card
 *   entity: sensor.<device>_circuit_1_schedule
 *   title: Heating circuit 1   # optional
 */

// @ts-ignore: the vendored bundle ships without type declarations
import { LitElement, html, css, nothing } from "./lit-core.min.js?v=3.3.3";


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

const STYLE = css`
  :host { display: block; color-scheme: light; }
  :host([dark]) { color-scheme: dark; }
  * { box-sizing: border-box; }
  .card { display: block; padding: 12px 12px 8px; }
  .header {
    display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;
    padding: 4px 4px 8px;
    .title { font-size: 18px; font-weight: 500; color: var(--primary-text-color); overflow-wrap: anywhere; }
    .current {
      display: inline-flex; align-items: center; gap: 6px; font-size: 14px;
      color: var(--secondary-text-color);
      b { color: var(--primary-text-color); font-weight: 500; }
    }
  }
  .dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; flex: none; }
  .message { padding: 16px 4px; color: var(--secondary-text-color); }
  .axis-row, .row {
    display: grid; grid-template-columns: 44px minmax(0, 1fr) 44px; column-gap: 8px; align-items: center;
  }
  .axis {
    position: relative; height: 16px; font-size: 11px; color: var(--secondary-text-color);
    span { position: absolute; top: 0; transform: translateX(-50%); }
    span:first-child { transform: none; }
    span:last-child { transform: translateX(-100%); }
  }
  .day { border-top: 1px solid var(--divider-color); }
  .row {
    min-height: 52px; padding: 4px 0 4px 4px; color: var(--primary-text-color);
    .name { font-size: 14px; font-weight: 500; }
    .name.today { color: var(--primary-color); font-weight: 700; }
  }
  button:focus-visible, input:focus-visible, select:focus-visible {
    outline: 2px solid var(--primary-color); outline-offset: 1px;
  }
  dialog {
    /* As wide as a phase in one line needs, if the screen has room for it; the other parts don't widen it. */
    padding: 0; border: 0; border-radius: 16px; width: fit-content; min-width: min(560px, calc(100vw - 32px));
    max-width: calc(100vw - 32px); max-height: calc(100dvh - 32px); color: var(--primary-text-color);
    background: var(--ha-card-background, var(--card-background-color, #fff));
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
    &[open] { display: flex; flex-direction: column; }
    &::backdrop { background: rgba(0, 0, 0, 0.45); }
    .dialog-header, .dialog-footer, .editor > :not(.phases), .phase-error { contain: inline-size; }
    @media (max-width: 600px) {
      width: 100vw; max-width: 100vw; height: 100dvh; max-height: 100dvh; margin: 0; border-radius: 0;
    }
  }
  .dialog-header {
    display: flex; align-items: center; gap: 8px; padding: 8px 8px 8px 20px;
    border-bottom: 1px solid var(--divider-color);
    .dialog-title {
      flex: 1; min-width: 0;
      h2 { margin: 0; font-size: 20px; font-weight: 500; }
      div { font-size: 13px; color: var(--secondary-text-color); overflow-wrap: anywhere; }
    }
  }
  .dialog-body { overflow-y: auto; overscroll-behavior: contain; flex: 1; }
  .dialog-footer {
    padding: 12px 20px; border-top: 1px solid var(--divider-color);
    @media (max-width: 600px) { padding-bottom: max(12px, env(safe-area-inset-bottom)); }
  }
  .bar {
    position: relative; height: 22px; border-radius: 6px; overflow: hidden;
    background: var(--o3e-track, var(--divider-color));
    .default { position: absolute; inset: 0; opacity: 0.3; }
    .seg { position: absolute; top: 0; bottom: 0; }
    .ticks {
      position: absolute; inset: 0; pointer-events: none;
      background: repeating-linear-gradient(to right, transparent 0, transparent calc(12.5% - 1px),
        var(--card-background-color, #fff) calc(12.5% - 1px), var(--card-background-color, #fff) 12.5%);
      opacity: 0.85;
    }
  }
  .times {
    grid-column: 2; display: flex; flex-wrap: wrap; gap: 2px 12px; font-size: 12px;
    color: var(--secondary-text-color); min-height: 16px;
    span { display: inline-flex; align-items: center; gap: 4px; }
    .dot { width: 8px; height: 8px; }
  }
  .editor { padding: 16px 20px; display: grid; gap: 16px; }
  .preview { display: grid; gap: 2px; }
  .hint { font-size: 12px; color: var(--secondary-text-color); }
  .phases { display: grid; gap: 12px; }
  .phase {
    display: flex; flex-wrap: wrap; gap: 8px; align-items: flex-end; padding-bottom: 12px;
    border-bottom: 1px dashed var(--divider-color);
    &:last-child { border-bottom: 0; padding-bottom: 0; }
  }
  .field {
    display: grid; gap: 2px; font-size: 12px; color: var(--secondary-text-color); flex: 1 1 110px; min-width: 0;
    /* Mode takes (nearly) all free space of its line; Start and End only share a line's space without it */
    &.mode { flex: 1000 1 auto; }
    &.selector { color: var(--primary-text-color); }
    /* As wide as its content (a 12-hour time has an AM/PM selector), never narrower: End wraps where both don't fit */
    &.time { flex: 1 0 auto; justify-items: start; }
    /* Start and End keep their inputs at the outer edges when the fields are wider than the inputs */
    &.time + &.time { justify-items: end; }
  }
  input, select {
    font: inherit; font-size: 16px; min-height: 44px; width: 100%; padding: 0 8px;
    color: var(--primary-text-color); background: var(--card-background-color, #fff);
    border: 1px solid var(--divider-color); border-radius: 8px;
  }
  input[aria-invalid="true"] { border-color: var(--error-color, #db4437); }
  button {
    font: inherit; font-size: 14px; min-height: 44px; min-width: 44px; padding: 0 16px; cursor: pointer;
    color: var(--primary-text-color); background: var(--card-background-color, #fff);
    border: 1px solid var(--divider-color); border-radius: 8px;
    &:disabled { opacity: 0.5; cursor: default; }
    &.primary, &.chip[aria-pressed="true"] {
      color: var(--text-primary-color, #fff); background: var(--primary-color); border-color: var(--primary-color);
    }
    &.icon {
      padding: 0; flex: none; display: inline-flex; align-items: center; justify-content: center;
      svg { width: 22px; height: 22px; }
    }
    &.edit {
      border: 0; background: transparent; color: var(--secondary-text-color); border-radius: 50%;
      -webkit-tap-highlight-color: transparent;
      &:hover { background: var(--secondary-background-color); color: var(--primary-text-color); }
      &:disabled { opacity: 0.3; }
    }
    &.chip { border-radius: 22px; padding: 0 14px; }
  }
  .phase-error { flex: 1 0 100%; font-size: 12px; color: var(--error-color, #db4437); }
  .copy {
    display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: center;
    .label { font-size: 14px; color: var(--secondary-text-color); margin-right: 4px; }
    /* The days move below the label as a whole first, and only then wrap among themselves */
    .days { display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; min-width: 0; }
  }
  .error {
    font-size: 14px; color: var(--error-color, #db4437);
    &:empty { display: none; }
  }
  .actions { display: flex; flex-wrap: wrap; gap: 8px; justify-content: flex-end; }
  .legend {
    display: flex; flex-wrap: wrap; gap: 4px 14px; padding: 8px 4px 4px; font-size: 12px;
    color: var(--secondary-text-color); border-top: 1px solid var(--divider-color); margin-top: 4px;
    span { display: inline-flex; align-items: center; gap: 4px; }
  }
  @media (max-width: 360px) {
    .card { padding: 8px 8px 4px; }
    .axis-row, .row { grid-template-columns: 34px minmax(0, 1fr) 44px; column-gap: 6px; }
  }
`;

const TRASH_PATH = "M19,4H15.5L14.5,3H9.5L8.5,4H5V6H19M6,19A2,2 0 0,0 8,21H16A2,2 0 0,0 18,19V7H6V19Z";
const CHEVRON_RIGHT_PATH = "M8.59,16.58L13.17,12L8.59,7.41L10,6L16,12L10,18L8.59,16.58Z";
const CLOSE_PATH =
  "M19,6.41L17.59,5L12,10.59L6.41,5L5,6.41L10.59,12L5,17.59L6.41,19L12,13.41L17.59,19L19,17.59L13.41,12L19,6.41Z";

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
 * @param {Phase[]} phases
 * @returns {Phase[]} the phases with HH:MM times and a numeric mode
 */
function normalizePhases(phases) {
  return phases.map((p) => ({
    start: toTime(toMinutes(p.start) ?? 0),
    stop: toTime(toMinutes(p.stop, true) ?? 0),
    mode: Number(p.mode),
  }));
}

/**
 * @param {Phase} a
 * @param {Phase} b
 * @returns {number} sort order by start time
 */
function byStart(a, b) {
  return (toMinutes(a.start) ?? 0) - (toMinutes(b.start) ?? 0);
}

/** @type {Map<string, Intl.DateTimeFormat>} */
const weekdayFormats = new Map();

/**
 * The name of a weekday from the browser's locale data.
 * @param {string} language
 * @param {number} index Monday = 0
 * @param {"long" | "short"} style
 * @returns {string}
 */
function weekdayName(language, index, style) {
  const id = `${language}/${style}`;
  let format = weekdayFormats.get(id);
  if (!format) {
    try {
      format = new Intl.DateTimeFormat(language, { weekday: style, timeZone: "UTC" });
    } catch {
      format = new Intl.DateTimeFormat("en", { weekday: style, timeZone: "UTC" }); // not a valid language tag
    }
    weekdayFormats.set(id, format);
  }
  // 2024-01-01 was a Monday; the abbreviation dot of some languages ("Mo.") is dropped
  return format.format(Date.UTC(2024, 0, 1 + index)).replace(/\.$/, "");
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
  } catch {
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

/** Home Assistant's time selector configuration: HH:MM without seconds. */
const TIME_SELECTOR = { time: { no_second: true } };

/**
 * An icon from the path data of a 24x24 icon.
 * @param {string} path
 */
const icon = (path) => html`<svg viewBox="0 0 24 24" aria-hidden="true"><path d=${path} fill="currentColor"></path></svg>`;

// The bundle has no type declarations: type the parts of LitElement the card uses
const LitBase = /** @type {new () => HTMLElement & {renderRoot: ShadowRoot}} */ (LitElement);

class Open3eScheduleCard extends LitBase {
  static styles = STYLE;

  static properties = {
    hass: { attribute: false },
    _config: { state: true },
    _openDay: { state: true },
    _draft: { state: true },
    _copyTo: { state: true },
    _busy: { state: true },
    _saveError: { state: true },
    _optimistic: { state: true },
    _useHaSelectors: { state: true },
  };

  /**
   * @param {HomeAssistant} hass
   * @returns {{entity: string}}
   */
  static getStubConfig(hass) {
    const found = Object.entries(hass?.states ?? {}).find(
      ([id, state]) =>
        id.startsWith("sensor.") && state.attributes?.kind !== undefined && state.attributes?.max_phases !== undefined,
    );
    return { entity: found?.[0] ?? "" };
  }

  #nextKey = 1;
  #opening = false;
  /** @type {StateObject | undefined | null} the entity state of the last render with hass, null before one */
  #renderedState = null;
  /** @type {unknown} hass.locale of the last render, to follow a change of the language */
  #renderedLocale = null;
  /** @type {unknown} hass.themes of the last render, to follow a change of the theme */
  #renderedThemes = null;
  /** @type {{json: string, selector: object} | null} keeps the selector object of the mode dropdown stable */
  #modeSelectorCache = null;

  constructor() {
    super();
    // Reactive properties are assigned here, not declared as class fields, so they keep Lit's accessors.
    /** @type {HomeAssistant | undefined} */
    this.hass = undefined;
    /** @type {CardConfig | null} */
    this._config = null;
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
    this._useHaSelectors = false;
  }

  /** @param {CardConfig} config */
  setConfig(config) {
    if (!config || typeof config.entity !== "string" || !config.entity) {
      throw new Error("The card needs an entity.");
    }
    this._config = { ...config };
    this._openDay = null;
  }

  /** @returns {number} */
  getCardSize() {
    return 9;
  }

  /** @returns {{columns: number, rows: string, min_columns: number}} */
  getGridOptions() {
    return { columns: 12, rows: "auto", min_columns: 6 };
  }

  /**
   * Home Assistant sets hass on every state change of any entity: render again only where this entity, the language
   * or the theme changed.
   * @param {Map<string, unknown>} changed
   * @returns {boolean}
   */
  shouldUpdate(changed) {
    this.toggleAttribute("dark", Boolean(this.hass?.themes?.darkMode));
    const stateObj = this.#stateObj;
    const unchanged = stateObj === this.#renderedState && this.hass?.locale === this.#renderedLocale
      && this.hass?.themes === this.#renderedThemes;
    if (changed.size === 1 && changed.has("hass") && unchanged) return false;
    if (this.hass) {
      this.#renderedState = stateObj;
      this.#renderedLocale = this.hass.locale;
      this.#renderedThemes = this.hass.themes;
    }
    return true;
  }

  /** Open or close the native dialog as the state says. */
  updated() {
    const dialog = this.#dialog;
    if (!dialog) return;
    if (this._openDay !== null && !dialog.open) {
      dialog.showModal();
      const body = dialog.querySelector(".dialog-body");
      if (body) body.scrollTop = 0;
    } else if (this._openDay === null && dialog.open) {
      dialog.close();
    }
  }

  // ----- helpers

  /** @returns {HTMLDialogElement | null} */
  get #dialog() {
    return this.renderRoot?.querySelector("dialog") ?? null;
  }

  /** @returns {StateObject | undefined} */
  get #stateObj() {
    return this._config ? this.hass?.states?.[this._config.entity] : undefined;
  }

  /** @returns {string} the language of Home Assistant's frontend, as the user set it */
  get #language() {
    return String(this.hass?.locale?.language ?? this.hass?.language ?? "en");
  }

  /**
   * @param {string} key dotted path into STRINGS
   * @param {{[name: string]: string | number}} [vars]
   * @returns {string}
   */
  #t(key, vars = {}) {
    const language = this.#language.toLowerCase();
    const strings = /** @type {{[language: string]: any}} */ (STRINGS);
    const dictionary = strings[language] ?? strings[language.split("-")[0]] ?? STRINGS.en;
    /** @param {any} source */
    const find = (source) => key.split(".").reduce((node, part) => node?.[part], source);
    let text = find(dictionary) ?? find(STRINGS.en);
    if (typeof text !== "string") return key;
    for (const [name, value] of Object.entries(vars)) text = text.replaceAll(`{${name}}`, String(value));
    return text;
  }

  /**
   * @param {number} index Monday = 0
   * @param {"long" | "short"} [style]
   * @returns {string} the weekday name in the user's language
   */
  #dayName(index, style = "long") {
    return weekdayName(this.#language, index, style);
  }

  /** @returns {ScheduleAttributes} */
  get #attributes() {
    return this.#stateObj?.attributes ?? {};
  }

  /** @returns {number} */
  get #maxPhases() {
    return Number(this.#attributes.max_phases) || 8;
  }

  /** @returns {"domestic_hot_water" | "circuit"} */
  get #kind() {
    return this.#attributes.kind === "domestic_hot_water" ? "domestic_hot_water" : "circuit";
  }

  /** @returns {string} */
  get #defaultLabel() {
    return this.#kind === "circuit" ? "reduced" : "off";
  }

  /** @returns {string} */
  get #title() {
    return this._config?.title || this.#attributes.friendly_name || this._config?.entity || "";
  }

  /**
   * value (number) to label (reduced, normal, comfort, on) of the modes the integration offers
   * @returns {Map<number, string>}
   */
  get #modeLabels() {
    /** @type {Map<number, string>} */
    const labels = new Map();
    for (const mode of this.#attributes.modes ?? []) labels.set(Number(mode.value), String(mode.label));
    return labels;
  }

  /**
   * @param {string} label
   * @returns {string}
   */
  #modeText(label) {
    return this.#t(`mode.${label}`);
  }

  /**
   * @param {number | string} value
   * @returns {string}
   */
  #modeName(value) {
    const label = this.#modeLabels.get(Number(value));
    return label ? this.#modeText(label) : this.#t("modeNumber", { mode: value });
  }

  /**
   * @param {number | string} value
   * @returns {string} CSS color
   */
  #modeColor(value) {
    return this.#labelColor(this.#modeLabels.get(Number(value)));
  }

  /**
   * @param {string} [label]
   * @returns {string} CSS color
   */
  #labelColor(label) {
    return (/** @type {{[label: string]: string}} */ (COLORS))[label ?? ""] ?? COLORS.other;
  }

  /**
   * The saved phases of a day (or the ones just saved, until the entity reports them), null if unknown.
   * @param {number} index
   * @returns {Phase[] | null}
   */
  #savedPhases(index) {
    const reported = /** @type {Phase[] | undefined} */ (this.#attributes[DAY_KEYS[index]]);
    const pending = this._optimistic[index];
    if (pending && JSON.stringify(reported) === pending.before && Date.now() - pending.at < OPTIMISTIC_MS) {
      return pending.phases;
    }
    return Array.isArray(reported) ? reported : null;
  }

  /** @returns {Translate} */
  get #translate() {
    return (key, vars) => this.#t(key, vars);
  }

  // ----- card

  /**
   * The 24 hour bar of a day. The ticks sit on the background only, the phases are drawn over them as solid blocks
   * like in the app.
   * @param {Phase[]} phases
   */
  #bar(phases) {
    const dhw = this.#kind === "domestic_hot_water";
    return html`<div class="bar">
      <div class="default" style="background: ${this.#labelColor(this.#defaultLabel)}${dhw ? "; opacity: 0" : ""}"></div>
      <div class="ticks"></div>
      ${phases.map((phase) => {
        const start = toMinutes(phase.start);
        const stop = toMinutes(phase.stop, true);
        if (start === null || stop === null || start >= stop) return nothing;
        const left = (start / DAY_MINUTES) * 100;
        const width = ((stop - start) / DAY_MINUTES) * 100;
        return html`<div class="seg" style="left: ${left}%; width: ${width}%; background: ${this.#modeColor(phase.mode)}"></div>`;
      })}
    </div>`;
  }

  #axis() {
    return html`<div class="axis" aria-hidden="true">
      ${TICK_LABELS.map((label, i) => html`<span style="left: ${(i / 4) * 100}%">${label}</span>`)}
    </div>`;
  }

  /**
   * @param {Phase[] | null} phases
   * @returns {string}
   */
  #summary(phases) {
    if (!phases) return this.#t("notAvailable");
    if (phases.length === 0) return this.#t("noPhases");
    return phases.map((p) => `${p.start}-${p.stop} ${this.#modeName(p.mode)}`).join(", ");
  }

  /**
   * @param {number} index
   * @param {number} today
   */
  #dayRow(index, today) {
    const phases = this.#savedPhases(index);
    const isToday = index === today;
    const label = this.#t("editDay", { day: this.#dayName(index) });
    return html`<div class="day">
      <div class="row" role="group"
        aria-label="${this.#dayName(index)}${isToday ? ` (${this.#t("today")})` : ""}: ${this.#summary(phases)}">
        <div class="name ${isToday ? "today" : ""}">${this.#dayName(index, "short")}</div>
        ${phases ? this.#bar(phases) : html`<div class="hint">${this.#t("notAvailable")}</div>`}
        <button type="button" class="icon edit" data-day=${index} aria-label=${label} title=${label} ?disabled=${!phases}
          @click=${() => this.#openDialog(index)}>${icon(CHEVRON_RIGHT_PATH)}</button>
        <div class="times" aria-hidden="true">
          ${(phases ?? []).map(
            (p) => html`<span
              ><span class="dot" style="background: ${this.#modeColor(p.mode)}"></span>${p.start}-${p.stop}</span
            >`,
          )}
        </div>
      </div>
    </div>`;
  }

  render() {
    if (!this._config || !this.hass) return nothing;
    const stateObj = this.#stateObj;
    const available = Boolean(stateObj && stateObj.state !== "unavailable" && Array.isArray(this.#attributes.modes));
    const today = todayIndex(this.hass.config?.time_zone);
    const message = !stateObj
      ? this.#t("entityMissing", { entity: this._config.entity })
      : this.#t("notAvailable");
    return html`<ha-card class="card">
        <div class="header">
          <div class="title">${this.#title}</div>
          <div class="current">
            ${available && stateObj?.state && stateObj.state !== "unknown"
              ? html`<span class="dot" style="background: ${this.#labelColor(stateObj.state)}"></span>${this.#t("now")}:
                  <b>${this.#modeText(stateObj.state)}</b>`
              : nothing}
          </div>
        </div>
        ${available
          ? html`<div class="days">
                <div class="axis-row"><div></div>${this.#axis()}<div></div></div>
                ${DAY_KEYS.map((_, index) => this.#dayRow(index, today))}
              </div>
              <div class="legend">
                ${[...this.#modeLabels.values()].map(
                  (label) =>
                    html`<span><span class="dot" style="background: ${this.#labelColor(label)}"></span>${this.#modeText(label)}</span>`,
                )}
                ${this.#kind === "domestic_hot_water"
                  ? html`<span>${this.#t("defaultLevel", { level: this.#modeText(this.#defaultLabel) })}</span>`
                  : nothing}
              </div>`
          : html`<div class="message" role="status">${message}</div>`}
      </ha-card>
      ${this.#renderDialog()}`;
  }

  // ----- editor

  /**
   * Make Home Assistant's selectors (ha-selector, as used in HA's own forms) available for the time and mode fields.
   * Dashboards usually have it already; otherwise the card helpers load it with a card editor. False when it can't be
   * loaded, then the dialog falls back to the browser's time input.
   * @returns {Promise<boolean>}
   */
  async #ensureHaSelectors() {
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
   * HA's selectors are controlled: the value is bound back, so the field shows what the draft holds.
   * @param {string} label
   * @param {string} value
   * @param {boolean} invalid
   * @param {(value: string) => void} onValue
   */
  #timeField(label, value, invalid, onValue) {
    if (this._useHaSelectors) {
      return html`<div class="field time selector">
        <ha-selector .hass=${this.hass} .selector=${TIME_SELECTOR} .label=${label} .required=${true}
          .value=${`${value}:00`} aria-invalid=${String(invalid)}
          @value-changed=${(/** @type {CustomEvent} */ event) =>
            onValue(String(event.detail?.value ?? "").slice(0, 5))}
        ></ha-selector>
      </div>`;
    }
    // While typing, a half-entered time reads as "": only a committed change may clear the draft
    return html`<label class="field time">${label}<input type="time" step="600" required .value=${value}
      aria-invalid=${String(invalid)}
      @change=${(/** @type {any} */ event) => onValue(event.target.value)}
      @input=${(/** @type {any} */ event) => event.target.value && onValue(event.target.value)} /></label>`;
  }

  /**
   * The mode dropdown of a phase: HA's select selector where available, else the browser's select.
   * @param {{value: string, label: string}[]} options
   * @param {number} current
   * @param {(value: number) => void} onValue
   */
  #modeField(options, current, onValue) {
    if (this._useHaSelectors) {
      const json = JSON.stringify(options);
      if (this.#modeSelectorCache?.json !== json) {
        this.#modeSelectorCache = { json, selector: { select: { options, mode: "dropdown" } } };
      }
      return html`<div class="field mode selector">
        <ha-selector .hass=${this.hass} .selector=${this.#modeSelectorCache.selector} .label=${this.#t("modeLabel")}
          .required=${true} .value=${String(current)}
          @value-changed=${(/** @type {CustomEvent} */ event) => {
            const value = Number(event.detail?.value);
            if (Number.isInteger(value)) onValue(value);
          }}
        ></ha-selector>
      </div>`;
    }
    return html`<label class="field mode">${this.#t("modeLabel")}
      <select @change=${(/** @type {any} */ event) => onValue(Number(event.target.value))}>
        ${options.map(
          (option) => html`<option value=${option.value} ?selected=${option.value === String(current)}>${option.label}</option>`,
        )}
      </select></label>`;
  }

  /** The modes of the dropdown: the ones the integration offers, plus unknown ones the day already uses. */
  #modeOptions() {
    const options = [...this.#modeLabels.entries()];
    const known = new Set(options.map(([value]) => value));
    for (const phase of this._draft) {
      if (!known.has(phase.mode)) {
        known.add(phase.mode);
        options.push([phase.mode, ""]);
      }
    }
    return options.map(([value, label]) => ({
      value: String(value),
      label: label ? this.#modeText(label) : this.#t("modeNumber", { mode: value }),
    }));
  }

  /**
   * One line of the editor. Fields are updated in place by Lit, so a keystroke or a selection never loses the focus.
   * @param {DraftPhase} phase
   * @param {number} i
   * @param {string} error
   * @param {{value: string, label: string}[]} modeOptions
   */
  #phaseRow(phase, i, error, modeOptions) {
    const invalid = Boolean(error);
    return html`<div class="phase">
      ${this.#timeField(this.#t("start"), phase.start, invalid, (value) => this.#onTime(phase.key, "start", value))}
      <!-- A time field cannot hold 24:00: the end of the day is shown, and read back, as 00:00. -->
      ${this.#timeField(this.#t("end"), phase.stop === "24:00" ? "00:00" : phase.stop, invalid, (value) =>
        this.#onTime(phase.key, "stop", value),
      )}
      ${this.#modeField(modeOptions, phase.mode, (mode) => this.#patchPhase(phase.key, { mode }))}
      <button type="button" class="icon" aria-label="${this.#t("deletePhase")} ${i + 1}" title=${this.#t("deletePhase")}
        @click=${() => this.#deletePhase(phase.key)}>${icon(TRASH_PATH)}</button>
      <div class="phase-error" role="alert" ?hidden=${!invalid}>${error}</div>
    </div>`;
  }

  #renderDialog() {
    const index = this._openDay;
    return html`<dialog
      aria-labelledby="dialog-day"
      @cancel=${(/** @type {Event} */ event) => {
        // Escape closes the dialog through its cancel event; keep it open while saving.
        event.preventDefault();
        this.#closeDialog();
      }}
      @click=${(/** @type {Event} */ event) => {
        // A tap on the backdrop (outside the dialog's box) closes it as well.
        if (event.target === event.currentTarget) this.#closeDialog();
      }}
    >
      ${index === null ? nothing : this.#renderEditor(index)}
    </dialog>`;
  }

  /** @param {number} index the open day */
  #renderEditor(index) {
    const result = validatePhases(this._draft, this.#maxPhases, this.#translate);
    const modeOptions = this.#modeOptions();
    const close = this.#t("close");
    return html`<div class="dialog-header">
        <div class="dialog-title">
          <h2 id="dialog-day">${this.#dayName(index)}</h2>
          <div>${this.#title}</div>
        </div>
        <button type="button" class="icon edit close" aria-label=${close} title=${close} ?disabled=${this._busy}
          @click=${() => this.#closeDialog()}>${icon(CLOSE_PATH)}</button>
      </div>
      <div class="dialog-body">
        <div class="editor">
          <div class="preview">${this.#bar(this._draft)}${this.#axis()}</div>
          <div class="phases">
            ${this._draft.map((phase, i) => this.#phaseRow(phase, i, result.errors[i] ?? "", modeOptions))}
          </div>
          <div class="hint" ?hidden=${this._draft.length > 0}>
            ${this.#t("noPhasesEditor", { level: this.#modeText(this.#defaultLabel) })}
          </div>
          <button type="button" ?disabled=${this._busy || this._draft.length >= this.#maxPhases}
            @click=${() => this.#addPhase()}>+ ${this.#t("addPhase")}</button>
          <div class="copy" role="group" aria-label=${this.#t("copyTo")}>
            <span class="label">${this.#t("copyTo")}</span>
            <div class="days">
              ${DAY_KEYS.map((_, other) =>
                other === index
                  ? nothing
                  : html`<button type="button" class="chip" aria-pressed=${String(this._copyTo.has(other))}
                      title=${this.#dayName(other)} ?disabled=${this._busy} @click=${() => this.#toggleCopy(other)}>
                      ${this.#dayName(other, "short")}
                    </button>`,
              )}
            </div>
          </div>
          <div class="error" role="alert" ?hidden=${!(this._saveError || result.general)}>
            ${this._saveError || result.general}
          </div>
        </div>
      </div>
      <div class="dialog-footer">
        <div class="actions">
          <button type="button" ?disabled=${this._busy} @click=${() => this.#closeDialog()}>
            ${this.#t("cancel")}
          </button>
          <button type="button" class="primary" ?disabled=${this._busy || !result.ok} @click=${() => this.#save()}>
            ${this._busy ? this.#t("saving") : this.#t("save")}
          </button>
        </div>
      </div>`;
  }

  /**
   * Open the editor dialog of a day with a draft of its saved phases.
   * @param {number} index
   * @returns {Promise<void>}
   */
  async #openDialog(index) {
    if (this._busy || this._openDay !== null || this.#opening) return;
    const phases = this.#savedPhases(index);
    if (!phases) return;
    this.#opening = true;
    try {
      this._useHaSelectors = await this.#ensureHaSelectors();
    } finally {
      this.#opening = false;
    }
    this._draft = normalizePhases(phases).sort(byStart).map((p) => ({ ...p, key: this.#nextKey++ }));
    this._copyTo = new Set();
    this._saveError = "";
    this._openDay = index;
  }

  /** Close the dialog without saving (not while a save is running) and give the focus back to the day's button. */
  #closeDialog() {
    if (this._busy || this._openDay === null) return;
    const index = this._openDay;
    this._openDay = null;
    this.#dialog?.close();
    /** @type {HTMLElement | null} */ (this.renderRoot.querySelector(`button.edit[data-day="${index}"]`))?.focus();

  }

  /**
   * @param {number} key
   * @param {Partial<Phase>} patch
   */
  #patchPhase(key, patch) {
    this._draft = this._draft.map((p) => (p.key === key ? { ...p, ...patch } : p));
    this._saveError = "";
  }

  /**
   * @param {number} key
   * @param {"start" | "stop"} field
   * @param {string} value HH:MM
   */
  #onTime(key, field, value) {
    // 00:00 as an end means the end of the day
    this.#patchPhase(key, { [field]: field === "stop" && value === "00:00" ? "24:00" : value });
  }

  /** @param {number} key */
  #deletePhase(key) {
    this._draft = this._draft.filter((p) => p.key !== key);
    this._saveError = "";
  }

  /** @param {number} day */
  #toggleCopy(day) {
    const next = new Set(this._copyTo);
    if (!next.delete(day)) next.add(day);
    this._copyTo = next;
  }

  #addPhase() {
    const slot = findFreeSlot(this._draft);
    if (!slot) {
      this._saveError = this.#t("errors.noSlot");
      return;
    }
    const modes = [...this.#modeLabels.entries()];
    const preferred = modes.find(([, label]) => label === "normal") ?? modes[0];
    this._draft = [
      ...this._draft,
      { start: toTime(slot[0]), stop: toTime(slot[1]), mode: preferred ? preferred[0] : 3, key: this.#nextKey++ },
    ].sort(byStart);
    this._saveError = "";
  }

  /**
   * Save the draft for the open day and the days to copy to, one service call per day in sequence.
   * @returns {Promise<void>}
   */
  async #save() {
    if (this._busy || this._openDay === null || !this.hass || !this._config) return;
    const index = this._openDay;
    const result = validatePhases(this._draft, this.#maxPhases, this.#translate);
    if (!result.ok) return;

    const phases = normalizePhases(this._draft).sort(byStart);
    const targets = [index, ...[...this._copyTo].sort((a, b) => a - b)];
    this._busy = true;
    this._saveError = "";

    for (const target of targets) {
      try {
        const before = JSON.stringify(this.#attributes[DAY_KEYS[target]]);
        const data = { day: DAY_KEYS[target], phases };
        await this.hass.callService("open3e", "set_schedule", data, { entity_id: this._config.entity });
        this._optimistic = { ...this._optimistic, [target]: { phases, before, at: Date.now() } };
      } catch (error) {
        this._busy = false;
        this._saveError = this.#t("errors.save", {
          day: this.#dayName(target),
          message: /** @type {any} */ (error)?.message ?? String(error),
        });
        return;
      }
    }

    this._busy = false;
    this.#closeDialog();
  }
}

// The integration loads this module very early, before Home Assistant's frontend replaces window.customElements with
// its scoped registry, and a card defined before that swap is lost. So wait until the frontend's root element exists
// and define the card in the registry that is current then.
customElements.whenDefined("home-assistant").then(() => {
  if (!window.customElements.get(CARD_TYPE)) window.customElements.define(CARD_TYPE, Open3eScheduleCard);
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
