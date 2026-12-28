import { h } from "./common.js";

let context;
let effects = localStorage.getItem("waffle-fx") !== "off";
const music = new Audio();
music.loop = true;
music.volume = 0.22;

function unlock() {
  if (!effects || !window.AudioContext) return;
  context ??= new AudioContext();
  if (context.state === "suspended") void context.resume();
}
document.addEventListener("click", unlock, true);

function hit(hz, end, duration, delay, volume) {
  const start = context.currentTime + delay;
  const gain = context.createGain();
  const source = context.createOscillator();
  source.frequency.setValueAtTime(hz, start);
  source.frequency.exponentialRampToValueAtTime(end, start + duration);
  gain.gain.setValueAtTime(volume, start);
  gain.gain.exponentialRampToValueAtTime(.0001, start + duration);
  source.connect(gain).connect(context.destination);
  source.start(start);
  source.stop(start + duration);
}

function sizzle() {
  const noise = context.createBuffer(1, context.sampleRate * 1.6, context.sampleRate);
  const data = noise.getChannelData(0);
  for (let i = 0; i < data.length; i++) {
    data[i] = (Math.random() - .5) * (1 - i / data.length) * (Math.random() < .004 ? .28 : .055);
  }
  const source = context.createBufferSource();
  source.buffer = noise;
  source.connect(context.destination);
  source.start();
}

export function sound(name) {
  if (!effects || !context || document.hidden) return;
  switch (name) {
    case "oven": sizzle(); break;
    case "drop": hit(250, 610, .12, 0, .09); break;
    case "door": hit(975, 970, .6, 0, .05); hit(1475, 1470, .45, .1, .035); break;
    case "cash": hit(180, 60, .1, 0, .09); hit(2020, 1980, .32, .08, .04); break;
    case "win": hit(680, 1160, .24, 0, .06); hit(1540, 1580, .4, .12, .04); break;
    case "oops": hit(280, 95, .28, 0, .055); break;
  }
}

export function soundSettings() {
  const fx = h("button", { type:"button", onclick: () => {
    effects = !effects;
    localStorage.setItem("waffle-fx", effects ? "on" : "off");
    unlock();
    sound("drop");
    update();
  } });
  const info = h("small", { role:"status" }, "Cihazından bir müzik seç. Dosya yalnızca bu sekmede çalar.");
  const toggle = h("button", { type:"button", disabled:true, onclick: () => {
    if (music.paused) void play();
    else music.pause();
  } });
  async function play() {
    try { await music.play(); }
    catch { info.textContent = "Bu ses çalınamadı. Başka bir dosya seç."; }
  }
  const file = h("input", { type:"file", accept:"audio/*", "aria-label":"Kafe müziği seç",
    onchange: () => {
      const track = file.files[0];
      if (!track) return;
      if (music.src) URL.revokeObjectURL(music.src);
      music.src = URL.createObjectURL(track);
      toggle.disabled = false;
      info.textContent = "Müzik bu sekmede tekrarlanır.";
      void play();
    } });
  function update() {
    fx.textContent = effects ? "Efektler açık" : "Efektler kapalı";
    toggle.textContent = music.paused ? "Müziği aç" : "Müziği durdur";
    fx.setAttribute("aria-pressed", String(effects));
  }
  music.onplay = music.onpause = update;
  update();
  return h("details", { class:"audio-menu" }, h("summary", {}, "♫ Ses"),
    h("div", {}, fx, file, toggle, h("label", {}, "Müzik sesi",
      h("input", {type:"range", min:0, max:100, value:22, oninput:e => { music.volume = e.target.value / 100; }})), info));
}
