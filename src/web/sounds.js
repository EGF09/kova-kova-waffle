// Ses ayarları: efektler, kafe müziği ve oyuncunun kendi müziği. Sesleri synth.js üretir.

import { h } from "./common.js";
import { cafeTune, SOUNDS } from "./synth.js";

const saved = (key, fallback) => localStorage.getItem(key) ?? fallback;

let effects = saved("waffle-fx", "on") !== "off";
let musicOn = saved("waffle-music", "on") !== "off";
let volume = Number(saved("waffle-volume", "40"));
let context;
let musicGain;
let tunePlaying = false;
const own = new Audio(); // Oyuncunun seçtiği dosya, kafe müziğinin yerine çalar.
own.loop = true;

function applyVolume() {
  if (musicGain) musicGain.gain.value = volume / 100;
  own.volume = volume / 200; // Hazır parçalar kafe müziğinden yüksek kaydedilir.
}

async function startTune() {
  if (tunePlaying) return;
  tunePlaying = true;
  const source = await cafeTune(context);
  source.connect(musicGain);
  source.start();
}

function applyMusic() {
  const useOwn = Boolean(own.src);
  if (context) {
    if (musicOn && !useOwn) void startTune();
    if (musicOn && !useOwn) musicGain.connect(context.destination);
    else musicGain.disconnect();
  }
  if (!useOwn) return Promise.resolve();
  if (musicOn) return own.play();
  own.pause();
  return Promise.resolve();
}

/** Tarayıcı sese ancak oyuncu bir yere dokununca izin verir. */
function unlock() {
  if (!window.AudioContext || !(effects || musicOn)) return;
  if (!context) {
    context = new AudioContext();
    musicGain = context.createGain();
    applyVolume();
    void applyMusic().catch(() => {});
  }
  if (context.state === "suspended") void context.resume();
}
document.addEventListener("click", unlock, true);
document.addEventListener("visibilitychange", () => {
  if (!context) return;
  if (document.hidden) context.suspend();
  else context.resume();
});

export function sound(name, after = 0) {
  if (!effects || !context || document.hidden) return;
  SOUNDS[name](context, context.destination, context.currentTime + after);
}

/** Ayarlar menüsü. extra, ses ayarlarının altına eklenir. */
export function settingsMenu(extra) {
  const info = h("small", { role: "status" }, "Kendi müziğini de seçebilirsin. Dosya yalnızca bu sekmede çalar.");
  const fx = h("button", { type: "button", onclick: () => {
    effects = !effects;
    localStorage.setItem("waffle-fx", effects ? "on" : "off");
    unlock();
    sound("drop");
    update();
  } });
  const toggle = h("button", { type: "button", onclick: () => {
    musicOn = !musicOn;
    localStorage.setItem("waffle-music", musicOn ? "on" : "off");
    unlock();
    void play();
  } });
  async function play() {
    update();
    try {
      await applyMusic();
    } catch {
      info.textContent = "Bu ses çalınamadı. Başka bir dosya seç.";
    }
  }
  const file = h("input", { type: "file", accept: "audio/*", "aria-label": "Kendi müziğini seç", onchange: () => {
    const track = file.files[0];
    if (!track) return;
    if (own.src) URL.revokeObjectURL(own.src);
    own.src = URL.createObjectURL(track);
    musicOn = true;
    info.textContent = "Kendi müziğin çalıyor. Sayfayı yenileyince kafe müziği döner.";
    void play();
  } });
  const slider = h("input", { type: "range", min: 0, max: 100, value: volume, oninput: () => {
    volume = Number(slider.value);
    localStorage.setItem("waffle-volume", volume);
    applyVolume();
  } });
  function update() {
    fx.textContent = effects ? "Efektler açık" : "Efektler kapalı";
    toggle.textContent = musicOn ? "Müzik açık" : "Müzik kapalı";
    fx.setAttribute("aria-pressed", String(effects));
    toggle.setAttribute("aria-pressed", String(musicOn));
  }
  applyVolume();
  update();
  return h("details", { class: "audio-menu" }, h("summary", {}, "⚙ Ayarlar"),
    h("div", {}, fx, toggle, h("label", {}, "Müzik sesi", slider), file, info, extra));
}
