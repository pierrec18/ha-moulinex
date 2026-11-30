/* Moulinex Companion card. Native web component, no external dependencies. */
(() => {
  const escape = (value) => String(value ?? "").replace(/[&<>"']/g,
    (char) => ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"}[char]));
  const known = (entity) => entity && !["unknown", "unavailable"].includes(entity.state);
  const number = (entity) => known(entity) && entity.state.trim() !== "" && Number.isFinite(Number(entity.state))
    ? Number(entity.state) : null;
  const duration = (seconds) => {
    if (seconds === null) return "—";
    const total = Math.max(0, Math.ceil(seconds));
    const hours = Math.floor(total / 3600);
    const minutes = Math.floor(total / 60) % 60;
    const rest = total % 60;
    return hours ? `${hours}:${String(minutes).padStart(2,"0")}:${String(rest).padStart(2,"0")}`
      : `${minutes}:${String(rest).padStart(2,"0")}`;
  };
  const messages = {
    fr: { kitchen:"CUISINE CONNECTÉE", remaining:"TEMPS RESTANT", target:"Consigne", step:"Étape",
      recipe:"À votre rythme, à votre goût.", idle:"Votre prochaine recette vous attend.",
      offline:"Robot éteint ou déconnecté", cloud:"Connexion cloud indisponible", loading:"Recherche de votre robot…",
      missing:"Ajoutez d’abord l’intégration Moulinex.", error:"Impossible de charger le robot.", retry:"Réessayer",
      start:"Début", end:"Fin de phase estimée", program:"Programme", waiting:"En attente du robot",
      live:"Suivi en direct", estimate:"Décompte estimé", sampled:"Dernière valeur reçue", details:"Voir les détails",
      device:"Robot Moulinex", name:"Nom de la carte", paused:"En pause", message:"Message du robot", alert:"Erreur du robot",
      states:{idle:"Au repos",stopped:"Arrêté",ready:"Prêt à cuisiner",paused:"En pause",warming:"Préchauffage",
        cooking:"Cuisson en cours",depressurization:"Dépressurisation",keep_warm:"Maintien au chaud",done:"C’est prêt !",delayed:"Départ différé",alert:"À vérifier"}},
    en: { kitchen:"CONNECTED KITCHEN", remaining:"TIME REMAINING", target:"Target", step:"Step",
      recipe:"A little time. Something delicious.", idle:"Your next recipe is waiting.",
      offline:"Appliance off or disconnected", cloud:"Cloud connection unavailable", loading:"Finding your appliance…",
      missing:"Add the Moulinex integration first.", error:"Unable to load the appliance.", retry:"Retry",
      start:"Started", end:"Estimated phase end", program:"Program", waiting:"Waiting for appliance",
      live:"Live cooking", estimate:"Estimated countdown", sampled:"Last reported value", details:"View details",
      device:"Moulinex appliance", name:"Card name", paused:"Paused", message:"Appliance message", alert:"Appliance error",
      states:{idle:"Idle",stopped:"Stopped",ready:"Ready to cook",paused:"Paused",warming:"Preheating",
        cooking:"Cooking",depressurization:"Depressurizing",keep_warm:"Keeping warm",done:"Ready to enjoy!",delayed:"Delayed start",alert:"Needs attention"}}
  };

  class MoulinexCompanionCard extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({mode:"open"});
      this._entities = {};
      this._loaded = false;
      this._generation = 0;
      this.shadowRoot.addEventListener("click", (event) => {
        const action = event.target.closest("[data-action]")?.dataset.action;
        if (action === "retry") { this._loaded = false; this._loadRegistry(); }
        if (action === "details" && this._entities.state) {
          this.dispatchEvent(new CustomEvent("hass-more-info", {
            detail:{entityId:this._entities.state}, bubbles:true, composed:true
          }));
        }
      });
    }
    static getConfigElement() { return document.createElement("moulinex-companion-card-editor"); }
    static getStubConfig() { return {type:"custom:moulinex-companion-card"}; }
    setConfig(config) {
      this._config = {...config};
      this._generation++;
      this._entities = {};
      this._device = null;
      this._loaded = false;
      this._loadRegistry();
      this._render();
    }
    set hass(hass) {
      this._hass = hass;
      this._loadRegistry();
      this._render();
    }
    connectedCallback() {
      if (!this._timer) this._timer = setInterval(() => this._render(), 1000);
    }
    disconnectedCallback() { clearInterval(this._timer); this._timer = null; }
    getCardSize() { return 6; }
    getGridOptions() { return {columns:12, rows:6, min_columns:6, min_rows:6}; }
    async _loadRegistry() {
      if (!this._hass || !this._config || this._loaded || this._loading) return;
      this._loading = true;
      this._error = false;
      const generation = this._generation;
      try {
        const [entities, devices] = await Promise.all([
          this._hass.callWS({type:"config/entity_registry/list"}),
          this._hass.callWS({type:"config/device_registry/list"})
        ]);
        if (generation !== this._generation) return;
        const candidates = entities.filter((e) => e.platform === "moulinex" && !e.disabled_by);
        const deviceId = this._config.device_id || candidates.find((e) => e.translation_key === "state")?.device_id;
        this._device = devices.find((d) => d.id === deviceId);
        this._entities = Object.fromEntries(candidates.filter((e) => e.device_id === deviceId)
          .map((e) => [e.translation_key, e.entity_id]));
        this._loaded = true;
      } catch (_) {
        if (generation === this._generation) { this._error = true; this._loaded = true; }
      } finally {
        this._loading = false;
        if (generation !== this._generation) this._loadRegistry();
        this._render();
      }
    }
    _render() {
      if (!this._hass || !this._config) return;
      const fr = this._hass.language?.startsWith("fr");
      const t = messages[fr ? "fr" : "en"];
      const state = (key) => this._hass.states[this._entities[key]];
      const formatted = (key) => known(state(key))
        ? (this._hass.formatEntityState?.(state(key)) ?? state(key).state) : "—";
      const css = `<style>
        :host{display:block;height:100%;--accent:#bb5535;--soft:color-mix(in srgb,var(--accent) 10%,transparent)}
        *{box-sizing:border-box}ha-card{display:block;height:100%;overflow:hidden;border-radius:24px;padding:24px;
          background:var(--ha-card-background,var(--card-background-color,#fffdf9));color:var(--primary-text-color,#26322c);
          border:1px solid var(--divider-color,#e4e6df);box-shadow:none;font-family:var(--paper-font-body1_-_font-family,system-ui)}
        .eyebrow{font-size:10px;font-weight:700;letter-spacing:1.9px;color:var(--secondary-text-color,#647469)}
        header{display:flex;justify-content:space-between;align-items:center;gap:12px}h2{font-size:21px;letter-spacing:-.7px;margin:6px 0 0;overflow-wrap:anywhere}
        .brand-icon{width:42px;height:42px;border-radius:50%;background:var(--soft);display:grid;place-items:center;color:var(--accent);flex-shrink:0}
        .badge{margin-top:20px;display:inline-flex;align-items:center;gap:7px;background:var(--soft);color:var(--accent);border-radius:20px;padding:7px 11px;font-size:12px;font-weight:650}
        .dot{width:6px;height:6px;border-radius:50%;background:currentColor}.main{display:grid;grid-template-columns:154px 1fr;gap:22px;align-items:center;margin:24px 0}
        .timer{position:relative;width:154px;height:154px;display:grid;place-items:center}.timer svg{position:absolute;width:100%;height:100%;transform:rotate(-90deg)}
        .track{stroke:var(--divider-color,#e6e9e1)}.arc{stroke:var(--accent);stroke-linecap:round;transition:stroke-dasharray .5s}
        .digits{text-align:center}.digits strong{display:block;font-size:30px;font-weight:550;letter-spacing:-1.6px;font-variant-numeric:tabular-nums}
        .digits small{display:block;font-size:8px;letter-spacing:1.3px;margin-top:8px;color:var(--secondary-text-color,#647469)}
        .recipe{font-size:20px;line-height:1.3;letter-spacing:-.5px;margin:0 0 13px;font-weight:600;overflow-wrap:anywhere}
        .sub{font-size:12px;line-height:1.6;color:var(--secondary-text-color,#647469)}
        .metrics{display:grid;grid-template-columns:1fr 1fr;border-top:1px solid var(--divider-color,#e6e9e1);padding:17px 0;gap:12px}
        .metric{display:flex;align-items:center;gap:10px;min-width:0}.metric ha-icon{color:var(--secondary-text-color,#647469);--mdc-icon-size:20px}
        .metric small{display:block;font-size:10px;color:var(--secondary-text-color,#647469);margin-bottom:4px}.metric strong{font-size:15px;font-weight:550}
        .bottom{display:flex;align-items:center;justify-content:space-between;border-top:1px solid var(--divider-color,#e6e9e1);padding-top:14px;gap:10px}
        button{font:inherit;border:0;background:transparent;color:var(--accent);padding:5px 0;font-size:11px;font-weight:650;cursor:pointer}
        button:focus-visible{outline:2px solid var(--accent);outline-offset:4px;border-radius:3px}.note{font-size:10px;color:var(--secondary-text-color,#647469)}
        .notice{font-size:12px;line-height:1.5;padding:11px 13px;background:var(--soft);border-radius:12px;margin:0 0 17px;overflow-wrap:anywhere}
        .empty{padding:46px 8px;text-align:center}.empty ha-icon{--mdc-icon-size:42px;color:var(--accent);margin-bottom:14px}.empty p{font-size:14px;line-height:1.5}
        @media(max-width:360px){ha-card{padding:18px}.main{grid-template-columns:125px 1fr;gap:14px}.timer{width:125px;height:125px}.digits strong{font-size:26px}.recipe{font-size:17px}}
        @media(prefers-reduced-motion:reduce){.arc{transition:none}}
      </style>`;
      const title = this._config.name || this._device?.name_by_user || this._device?.name || "i-Companion";
      const header = `<header><div><div class="eyebrow">MOULINEX · ${t.kitchen}</div><h2>${escape(title)}</h2></div><div class="brand-icon"><ha-icon icon="mdi:chef-hat"></ha-icon></div></header>`;
      if (!this._loaded || !this._entities.state || this._error) {
        const text = this._error ? t.error : !this._loaded ? t.loading : t.missing;
        this.shadowRoot.innerHTML = `${css}<ha-card>${header}<div class="empty"><ha-icon icon="mdi:pot-steam-outline"></ha-icon><p>${text}</p>${this._loaded ? `<button data-action="retry">${t.retry}</button>` : ""}</div></ha-card>`;
        return;
      }
      const connection = state("connectivity");
      const online = connection?.state === "on";
      const cloudOk = known(connection);
      const cookingState = online && known(state("state")) ? state("state").state : null;
      const dark = this._hass.themes?.darkMode === true;
      const color = !online ? (dark ? "#aab8ad" : "#778078") : cookingState === "paused" ? (dark ? "#e1bd6e" : "#a07826")
        : ["done","keep_warm","ready","idle"].includes(cookingState) ? (dark ? "#94c9a5" : "#45745d") : (dark ? "#f5a380" : "#bb5535");
      const label = !cloudOk ? t.cloud : !online ? t.offline : t.states[cookingState] || t.waiting;
      const remaining = online ? number(state("remaining_time")) : null;
      const end = online && known(state("estimated_end")) ? Date.parse(state("estimated_end").state) : NaN;
      const countdown = ["cooking","keep_warm"].includes(cookingState) && Number.isFinite(end) && remaining !== null;
      const seconds = countdown ? Math.max(0,(end-Date.now())/1000) : remaining;
      const elapsed = online ? number(state("elapsed_time")) : null;
      let progress = online && ["warming","depressurization"].includes(cookingState) ? number(state("phase_progress")) : null;
      if (progress === null && elapsed !== null && remaining !== null && elapsed + remaining > 0) progress = 100*elapsed/(elapsed+remaining);
      progress = progress === null ? 0 : Math.min(100,Math.max(0,progress));
      const recipe = online && known(state("recipe")) ? state("recipe").state : t.recipe;
      const program = online && known(state("program")) ? formatted("program") : online ? t.idle : t.offline;
      const clock = (key) => online && known(state(key)) && Number.isFinite(Date.parse(state(key).state))
        ? new Intl.DateTimeFormat(this._hass.locale?.language || this._hass.language || "fr", {
          hour:"2-digit",minute:"2-digit",timeZone:this._hass.config?.time_zone || "UTC"
        }).format(new Date(state(key).state)) : "—";
      const notice = online && known(state("error")) ? `${t.alert} · ${state("error").state}`
        : online && known(state("notification")) ? `${t.message} · ${state("notification").state}` : null;
      this.shadowRoot.innerHTML = `${css}<ha-card style="--accent:${color}" aria-label="${escape(title)}">
        ${header}<div class="badge"><span class="dot"></span>${escape(label)}</div>
        <div class="main"><div class="timer" role="img" aria-label="${t.remaining}: ${duration(seconds)}">
          <svg viewBox="0 0 154 154" aria-hidden="true"><circle class="track" cx="77" cy="77" r="70" fill="none" stroke-width="5"/><circle class="arc" cx="77" cy="77" r="70" fill="none" stroke-width="5" stroke-dasharray="${progress*4.398} 439.8"/></svg>
          <div class="digits"><strong>${duration(seconds)}</strong><small>${t.remaining}</small></div></div>
          <div><p class="recipe">${escape(recipe)}</p><div class="sub">${escape(program)}</div>${online && known(state("step")) ? `<div class="sub">${t.step} ${escape(state("step").state)}</div>` : ""}</div></div>
        ${notice ? `<div class="notice">${escape(notice)}</div>` : ""}
        <div class="metrics"><div class="metric"><ha-icon icon="mdi:thermometer"></ha-icon><div><small>${t.target}</small><strong>${online ? escape(formatted("temperature")) : "—"}</strong></div></div>
          <div class="metric"><ha-icon icon="mdi:clock-end"></ha-icon><div><small>${t.end}</small><strong>${clock("estimated_end")}</strong></div></div></div>
        <div class="bottom"><span class="note">${!online ? escape(label) : countdown ? t.estimate : t.sampled}</span><button data-action="details">${t.details} ↗</button></div>
      </ha-card>`;
    }
  }

  class MoulinexCompanionCardEditor extends HTMLElement {
    constructor() { super(); this.attachShadow({mode:"open"}); }
    setConfig(config) { this._config = {...config}; this._render(); }
    set hass(hass) { this._hass = hass; this._render(); }
    _render() {
      if (!this._hass || !this._config) return;
      const t = messages[this._hass.language?.startsWith("fr") ? "fr" : "en"];
      if (!this._form) {
        this._form = document.createElement("ha-form");
        this._form.addEventListener("value-changed", (event) => {
          this._config = {...this._config,...event.detail.value};
          this.dispatchEvent(new CustomEvent("config-changed", {
            detail:{config:this._config},bubbles:true,composed:true
          }));
        });
        this.shadowRoot.append(this._form);
      }
      this._form.hass = this._hass;
      this._form.data = this._config;
      this._form.schema = [
        {name:"device_id", selector:{device:{filter:{integration:"moulinex"}}}},
        {name:"name", selector:{text:{}}}
      ];
      this._form.computeLabel = (schema) => schema.name === "device_id" ? t.device : t.name;
    }
  }
  if (!customElements.get("moulinex-companion-card")) customElements.define("moulinex-companion-card", MoulinexCompanionCard);
  if (!customElements.get("moulinex-companion-card-editor")) customElements.define("moulinex-companion-card-editor", MoulinexCompanionCardEditor);
  window.customCards = window.customCards || [];
  if (!window.customCards.some((card) => card.type === "moulinex-companion-card")) window.customCards.push({
    type:"moulinex-companion-card", name:"Moulinex Companion", preview:true,
    description:"Suivi de cuisson, recette et temps restant de votre robot Moulinex."
  });
})();
