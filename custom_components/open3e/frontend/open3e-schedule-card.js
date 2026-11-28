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
  .axis-row, .row { display: grid; grid-template-columns: 44px minmax(0, 1fr) 20px; column-gap: 8px;
    align-items: center; }
  .axis { position: relative; height: 16px; font-size: 11px; color: var(--secondary-text-color); }
  .axis span { position: absolute; top: 0; transform: translateX(-50%); }
  .axis span:first-child { transform: none; }
  .axis span:last-child { transform: translateX(-100%); }
  .day { border-top: 1px solid var(--divider-color); }
  .day:first-of-type { border-top: 0; }
  .row { min-height: 52px; padding: 6px 4px; cursor: pointer; border-radius: 8px;
    color: var(--primary-text-color); -webkit-tap-highlight-color: transparent; }
  .row:hover { background: var(--secondary-background-color); }
  .row:focus-visible, button:focus-visible, input:focus-visible, select:focus-visible {
    outline: 2px solid var(--primary-color); outline-offset: 1px; }
  .day.open > .row { background: var(--secondary-background-color); }
  .name { font-size: 14px; font-weight: 500; }
  .name.today { color: var(--primary-color); font-weight: 700; }
  .chevron { width: 20px; height: 20px; color: var(--secondary-text-color); transition: transform 0.15s; }
  .day.open .chevron { transform: rotate(180deg); }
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
  .editor { padding: 8px 4px 16px; display: grid; gap: 12px; }
  .editor[hidden] { display: none; }
  .preview { display: grid; gap: 2px; }
  .hint { font-size: 12px; color: var(--secondary-text-color); }
  .phases { display: grid; gap: 12px; }
  .phase { display: flex; flex-wrap: wrap; gap: 8px; align-items: flex-end; padding-bottom: 12px;
    border-bottom: 1px dashed var(--divider-color); }
  .phase:last-child { border-bottom: 0; padding-bottom: 0; }
  .field { display: grid; gap: 2px; font-size: 12px; color: var(--secondary-text-color); flex: 1 1 110px;
    min-width: 0; }
  .field.mode { flex: 2 1 150px; }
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
    .axis-row, .row { grid-template-columns: 34px minmax(0, 1fr) 16px; column-gap: 6px; }
    .chevron { width: 16px; height: 16px; }
  }
`;

const TRASH_PATH = "M19,4H15.5L14.5,3H9.5L8.5,4H5V6H19M6,19A2,2 0 0,0 8,21H16A2,2 0 0,0 18,19V7H6V19Z";
const CHEVRON_PATH = "M7.41,8.58L12,13.17L16.59,8.58L18,10L12,16L6,10L7.41,8.58Z";

/** Create an element with attributes, properties and children (strings become text nodes). */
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

/** Minutes since midnight of HH:MM, null if invalid. 24:00 is only allowed as an end. */
function toMinutes(value, allowEndOfDay = false) {
  const match = /^(\d{1,2}):(\d{2})$/.exec(String(value ?? "").trim());
  if (!match) return null;
  const hour = Number(match[1]);
  const minute = Number(match[2]);
  if (minute > 59) return null;
  if (hour === 24 && minute === 0) return allowEndOfDay ? DAY_MINUTES : null;
  return hour > 23 ? null : hour * 60 + minute;
}

function toTime(minutes) {
  return `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;
}

/** Index of today (Monday = 0) in the time zone of Home Assistant where the browser supports Temporal. */
function todayIndex(timeZone) {
  try {
    if (typeof Temporal !== "undefined") {
      return Temporal.Now.plainDateISO(timeZone || undefined).dayOfWeek - 1;
    }
  } catch (_) {
    // unknown time zone: fall through to the browser's local time
  }
  return (new Date().getDay() + 6) % 7;
}

/** Validate the phases of a day like the integration does. Returns a map of phase index to message. */
function validatePhases(phases, maxPhases, t) {
  const errors = {};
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

/** The largest free gap of the day as [start, stop] in minutes, null if less than ten minutes are free. */
function findFreeSlot(phases) {
  const taken = phases
    .map((p) => [toMinutes(p.start), toMinutes(p.stop, true)])
    .filter(([start, stop]) => start !== null && stop !== null && start < stop)
    .sort((a, b) => a[0] - b[0]);
  const gaps = [];
  let cursor = 0;
  for (const [start, stop] of taken) {
    if (start > cursor) gaps.push([cursor, start]);
    cursor = Math.max(cursor, stop);
  }
  if (cursor < DAY_MINUTES) gaps.push([cursor, DAY_MINUTES]);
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
    this._config = null;
    this._hass = null;
    this._stateObj = undefined;
    this._openDay = null;
    this._draft = [];
    this._copyTo = new Set();
    this._busy = false;
    this._saveError = "";
    this._optimistic = {};
    this._nextKey = 1;
    this._rendered = false;
  }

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

  set hass(hass) {
    this._hass = hass;
    this.toggleAttribute("dark", Boolean(hass?.themes?.darkMode));
    this._update();
  }

  getCardSize() {
    return 9;
  }

  getGridOptions() {
    return { columns: 12, rows: "auto", min_columns: 6 };
  }

  // ----- helpers

  _lookup(key) {
    const language = String(this._hass?.locale?.language ?? this._hass?.language ?? "en").toLowerCase();
    const dictionary = STRINGS[language] ?? STRINGS[language.split("-")[0]] ?? STRINGS.en;
    const find = (source) => key.split(".").reduce((node, part) => node?.[part], source);
    return find(dictionary) ?? find(STRINGS.en);
  }

  _t(key, vars = {}) {
    let text = this._lookup(key);
    if (typeof text !== "string") return key;
    for (const [name, value] of Object.entries(vars)) text = text.replaceAll(`{${name}}`, String(value));
    return text;
  }

  _dayName(index) {
    return this._lookup("days")?.[index] ?? DAY_KEYS[index];
  }

  get _attributes() {
    return this._stateObj?.attributes ?? {};
  }

  get _maxPhases() {
    return Number(this._attributes.max_phases) || 8;
  }

  get _kind() {
    return this._attributes.kind === "domestic_hot_water" ? "domestic_hot_water" : "circuit";
  }

  get _defaultLabel() {
    return this._kind === "circuit" ? "reduced" : "off";
  }

  /** value (number) to label (reduced, normal, comfort, on) of the modes the integration offers */
  get _modeLabels() {
    const labels = new Map();
    for (const mode of this._attributes.modes ?? []) labels.set(Number(mode.value), String(mode.label));
    return labels;
  }

  _modeText(label) {
    return this._t(`mode.${label}`);
  }

  _modeName(value) {
    const label = this._modeLabels.get(Number(value));
    return label ? this._modeText(label) : this._t("modeNumber", { mode: value });
  }

  _modeColor(value) {
    return COLORS[this._modeLabels.get(Number(value))] ?? COLORS.other;
  }

  _labelColor(label) {
    return COLORS[label] ?? COLORS.other;
  }

  /** The saved phases of a day (or the ones just saved, until the entity reports them), null if unknown. */
  _savedPhases(index) {
    const reported = this._attributes[DAY_KEYS[index]];
    const pending = this._optimistic[index];
    if (pending) {
      if (JSON.stringify(reported) === pending.before && Date.now() - pending.at < OPTIMISTIC_MS) {
        return pending.phases;
      }
      delete this._optimistic[index];
    }
    return Array.isArray(reported) ? reported : null;
  }

  _normalize(phases) {
    return phases.map((p) => ({
      start: toTime(toMinutes(p.start) ?? 0),
      stop: toTime(toMinutes(p.stop, true) ?? 0),
      mode: Number(p.mode),
    }));
  }

  // ----- bar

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

  _axis() {
    return h(
      "div",
      { class: "axis", "aria-hidden": "true" },
      TICK_LABELS.map((label, i) => h("span", { style: `left: ${(i / 4) * 100}%`, text: label })),
    );
  }

  _summary(phases) {
    if (!phases) return this._t("notAvailable");
    if (phases.length === 0) return this._t("noPhases");
    return phases
      .map((p) => `${p.start}-${p.stop} ${this._modeName(p.mode)}`)
      .join(", ");
  }

  // ----- rendering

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

  _renderSkeleton() {
    const root = this.shadowRoot;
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
    );
    this._els = {
      title: root.querySelector(".title"),
      current: root.querySelector(".current"),
      message: root.querySelector(".message"),
      days: root.querySelector(".days"),
      legend: root.querySelector(".legend"),
    };
    this._dayEls = [];
    this._els.days.append(
      h("div", { class: "axis-row" }, h("div"), this._axis(), h("div")),
      ...DAY_KEYS.map((_, index) => {
        const row = h("div", {
          class: "row",
          role: "button",
          tabindex: "0",
          "aria-expanded": "false",
          onclick: () => this._toggleDay(index),
          onkeydown: (event) => {
            if (event.key === "Enter" || event.key === " ") {
              event.preventDefault();
              this._toggleDay(index);
            }
          },
        });
        const editor = h("div", { class: "editor", hidden: true });
        const wrapper = h("div", { class: "day" }, row, editor);
        this._dayEls.push({ wrapper, row, editor });
        return wrapper;
      }),
    );
  }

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
    this._dayEls.forEach(({ wrapper, row }, index) => {
      const phases = this._savedPhases(index);
      const isOpen = this._openDay === index;
      wrapper.classList.toggle("open", isOpen);
      row.setAttribute("aria-expanded", String(isOpen));
      row.setAttribute("aria-label", `${this._dayName(index)}${index === today ? ` (${this._t("today")})` : ""}: ${this._summary(phases)}. ${this._t("editDay", { day: this._dayName(index) })}`);
      row.replaceChildren(
        h("div", { class: `name${index === today ? " today" : ""}`, text: this._lookup("daysShort")[index] }),
        phases ? this._bar(phases) : h("div", { class: "hint", text: this._t("notAvailable") }),
        h("div", { class: "chevron" }, svgIcon(CHEVRON_PATH)),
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

  _toggleDay(index) {
    if (this._busy) return;
    const previous = this._openDay;
    this._closeEditor();
    if (previous === index) return;

    const phases = this._savedPhases(index);
    if (!phases) return;
    this._openDay = index;
    this._draft = this._normalize(phases)
      .sort((a, b) => toMinutes(a.start) - toMinutes(b.start))
      .map((p) => ({ ...p, key: this._nextKey++ }));
    this._copyTo = new Set();
    this._saveError = "";
    this._dayEls[index].wrapper.classList.add("open");
    this._dayEls[index].row.setAttribute("aria-expanded", "true");
    this._renderEditor();
  }

  _closeEditor() {
    if (this._openDay === null) return;
    const { wrapper, row, editor } = this._dayEls[this._openDay];
    wrapper.classList.remove("open");
    row.setAttribute("aria-expanded", "false");
    editor.hidden = true;
    editor.replaceChildren();
    this._openDay = null;
    this._editor = null;
  }

  /** (Re)build the editor of the open day from the draft; called when phases are added or removed only. */
  _renderEditor() {
    const index = this._openDay;
    const { editor } = this._dayEls[index];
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
      const startInput = h("input", {
        type: "time",
        step: "600",
        required: true,
        value: phase.start,
        onchange: (event) => this._onTime(phase, "start", event.target.value),
        oninput: (event) => this._onTime(phase, "start", event.target.value),
      });
      const stopInput = h("input", {
        type: "time",
        step: "600",
        required: true,
        // A time input cannot hold 24:00: the end of the day is shown, and read back, as 00:00.
        value: phase.stop === "24:00" ? "00:00" : phase.stop,
        onchange: (event) => this._onTime(phase, "stop", event.target.value),
        oninput: (event) => this._onTime(phase, "stop", event.target.value),
      });
      const select = h(
        "select",
        { onchange: (event) => this._onMode(phase, Number(event.target.value)) },
        modeOptions.map(([value, label]) =>
          h("option", {
            value: String(value),
            text: label ? this._modeText(label) : this._t("modeNumber", { mode: value }),
            ...(value === phase.mode ? { selected: true } : {}),
          }),
        ),
      );
      const error = h("div", { class: "phase-error", role: "alert", hidden: true });
      refs.inputs.push([startInput, stopInput]);
      refs.phaseErrors.push(error);
      return h(
        "div",
        { class: "phase" },
        h("label", { class: "field" }, this._t("start"), startInput),
        h("label", { class: "field" }, this._t("end"), stopInput),
        h("label", { class: "field mode" }, this._t("modeLabel"), select),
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
    refs.cancel = h("button", { type: "button", onclick: () => this._toggleDay(index) }, this._t("cancel"));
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

    editor.replaceChildren(
      refs.preview,
      h("div", { class: "phases" }, phaseEls),
      refs.empty,
      refs.add,
      h("div", { class: "copy", role: "group", "aria-label": this._t("copyTo") }, h("span", { class: "label", text: this._t("copyTo") }), refs.chips),
      refs.error,
      h("div", { class: "actions" }, refs.cancel, refs.save),
    );
    editor.onkeydown = (event) => {
      if (event.key === "Escape" && !this._busy) {
        event.stopPropagation();
        this._toggleDay(index);
        this._dayEls[index].row.focus();
      }
    };
    editor.hidden = false;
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
    refs.chips.forEach((chip) => chip && (chip.disabled = this._busy));
    refs.error.textContent = this._saveError || result.general;
  }

  _onTime(phase, field, value) {
    // 00:00 as an end means the end of the day
    phase[field] = field === "stop" && value === "00:00" ? "24:00" : value;
    this._saveError = "";
    this._refreshEditor();
  }

  _onMode(phase, value) {
    phase.mode = value;
    this._refreshEditor();
  }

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
    this._closeEditor();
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

window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === CARD_TYPE)) {
  window.customCards.push({
    type: CARD_TYPE,
    name: "Open3e schedule",
    description: "Shows and edits the weekly time schedule of an Open3e heating circuit or the domestic hot water.",
    preview: true,
  });
}
