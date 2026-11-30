/* Test the actual card without Home Assistant or a browser dependency. */
const {test} = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const source = fs.readFileSync("www/moulinex-companion-card.js", "utf8");

function createCard() {
  const definitions = new Map();
  class Element {
    attachShadow() { this.shadowRoot = {innerHTML:"",addEventListener(){},append(){}}; }
    dispatchEvent(event) { this.lastEvent = event; }
  }
  vm.runInNewContext(source, {
    HTMLElement:Element, customElements:{get:name=>definitions.get(name), define:(name,value)=>definitions.set(name,value)},
    window:{}, document:{createElement:()=>({addEventListener(){}})},
    setInterval:()=>1,clearInterval(){},Intl,Date,console,
    CustomEvent:class {constructor(type,options){this.type=type;Object.assign(this,options);}}
  });
  return new (definitions.get("moulinex-companion-card"))();
}
const keys = ["state","connectivity","remaining_time","elapsed_time","estimated_end","temperature","recipe","program","step"];
function hass(values = {}, fail = false) {
  const defaults = {state:"cooking",connectivity:"on",remaining_time:"120",elapsed_time:"60",
    estimated_end:new Date(Date.now()+120000).toISOString(),temperature:"95",recipe:"Risotto",program:"Risotto",step:"3"};
  const states = Object.fromEntries(keys.map(key=>["sensor.robot_"+key,{state:values[key]??defaults[key],attributes:{}}]));
  return {states,language:"fr",config:{time_zone:"Europe/Paris"},
    formatEntityState:entity=>entity.state+(entity===states["sensor.robot_temperature"]?" °C":""),
    callWS:async ({type})=>{
      if(fail) throw Error("No connection");
      return type.includes("entity_registry") ? keys.map(key=>({platform:"moulinex",translation_key:key,
        entity_id:"sensor.robot_"+key,device_id:"robot"})) : [{id:"robot",name:"Mon Companion"}];
    }};
}
async function load(card, state) {
  card.setConfig({type:"custom:moulinex-companion-card"});
  card.hass = state;
  await new Promise(resolve=>setImmediate(resolve));
  return card.shadowRoot.innerHTML;
}

test("detects entity registry keys despite renamed entity IDs", async()=>{
  const card = createCard();
  const html = await load(card,hass());
  assert.match(html,/Mon Companion/);
  assert.match(html,/Risotto/);
  assert.match(html,/95 °C/);
  assert.match(html,/Décompte estimé/);
  assert.equal(card._entities.remaining_time,"sensor.robot_remaining_time");
});
test("freezes timer on pause despite previous end timestamp", async()=>{
  const html = await load(createCard(),hass({state:"paused",remaining_time:"87"}));
  assert.match(html,/1:27/);
  assert.match(html,/En pause/);
  assert.doesNotMatch(html,/class="note">Décompte estimé/);
});
test("does not render stale cooking values when robot is offline", async()=>{
  const html = await load(createCard(),hass({connectivity:"off"}));
  assert.match(html,/Robot éteint ou déconnecté/);
  assert.doesNotMatch(html,/Risotto|95 °C/);
});
test("handles cloud loss and unknown values without displaying zero", async()=>{
  let html = await load(createCard(),hass({connectivity:"unavailable"}));
  assert.match(html,/Connexion cloud indisponible/);
  html = await load(createCard(),hass({remaining_time:"unknown",temperature:"unknown"}));
  assert.match(html,/<strong>—<\/strong>/);
  assert.doesNotMatch(html,/NaN/);
});
test("escapes recipe titles and device names from the cloud", async()=>{
  const html = await load(createCard(),hass({recipe:'<img src=x onerror="alert(1)">'}));
  assert.match(html,/&lt;img/);
  assert.doesNotMatch(html,/<img/);
});
test("handles registry errors with a retry action", async()=>{
  const html = await load(createCard(),hass({},true));
  assert.match(html,/Impossible de charger/);
  assert.match(html,/data-action="retry"/);
});
test("supports explicit device selection and English labels", async()=>{
  const card=createCard();
  card.setConfig({type:"custom:moulinex-companion-card",device_id:"robot",name:"Kitchen"});
  card.hass={...hass(),language:"en"};
  await new Promise(resolve=>setImmediate(resolve));
  const html=card.shadowRoot.innerHTML;
  assert.match(html,/Kitchen/);
  assert.match(html,/TIME REMAINING/);
});
test("cleans up countdown timer when detached",()=>{
  const card=createCard();
  card.connectedCallback();assert.equal(card._timer,1);
  card.disconnectedCallback();assert.equal(card._timer,null);
});
