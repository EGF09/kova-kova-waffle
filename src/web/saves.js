// Kayıt ekranı: üç oyundan birine devam etme, yeni oyun ve silme. Akışı app.js yönetir.

import { api, h, saves } from "./common.js";

/** Onay penceresi. Escape veya "Vazgeç" false döndürür. */
export function ask(title, text, yes) {
  const dialog = h("dialog", { class: "sheet", "aria-label": title },
    h("h2", {}, title), h("p", {}, text),
    h("form", { method: "dialog", class: "choices" },
      h("button", { value: "no", autofocus: true }, "Vazgeç"),
      h("button", { value: "yes", class: "primary" }, yes)));
  document.body.append(dialog);
  dialog.showModal();
  return new Promise((resolve) => {
    dialog.addEventListener("close", () => {
      dialog.remove();
      resolve(dialog.returnValue === "yes");
    });
  });
}

/** Kaydın oyunu. Boş yerde null, sunucuda bulunamayan kayıtta "lost" döner. */
async function loadSave(key) {
  if (!key) return null;
  try {
    return await api("/state", undefined, key);
  } catch (error) {
    if (error.status === 401) return "lost";
    throw error;
  }
}

function describe({ mode, day, game_finished: finished, bankrupt, money, total_earned: total }) {
  if (mode === "endless") {
    if (finished) return `Sonsuz mod bitti · Toplam ${total} ₺`;
    return "Sonsuz mod · " + (day ? `Kasada ${money} ₺, süre işliyor` : "Henüz başlamadı");
  }
  if (bankrupt) return `${day.day_number}. günde iflas etti · Toplam ${total} ₺`;
  if (finished) return `Bitti · Toplam ${total} ₺`;
  if (day && !day.is_over) return `${day.day_number}. gün açık, süre işliyor`;
  return `${(day?.day_number ?? 0) + 1}. gün · Kasada ${money} ₺`;
}

/** onPlay(yer, düğme) kayıtlı oyunu, onNew(yer) yeni oyunu açar. */
export function savesScreen({ onPlay, onNew }) {
  const list = h("ol", { class: "save-list" });
  const hint = h("p", { class: "save-hint" });

  function card(state, slot) {
    const number = h("span", { class: "save-number", "aria-hidden": "true" }, slot + 1);
    const label = `${slot + 1}. kayıt`;
    const row = (name, detail, ...buttons) => h("li", { class: state ? "" : "free", "aria-label": label },
      number, h("p", {}, h("strong", {}, name), h("span", {}, detail)), h("div", { class: "save-buttons" }, buttons));
    if (!state) {
      return row("Boş", "Yeni bir büfe açabilirsin.",
        h("button", { type: "button", class: "primary", onclick: () => onNew(slot) }, "Yeni oyun"));
    }
    const remove = h("button", { type: "button", "aria-label": `${label}: sil`, onclick: async () => {
      const sure = await ask(`${label} silinsin mi?`,
        "Bu oyuna bir daha dönemezsin. Sıralamaya girdiyse skorun orada kalır.", "Kaydı sil");
      if (!sure) return;
      saves.remove(slot);
      await load();
    } }, "Sil");
    if (state === "lost") return row("Kayıt bulunamadı", "Bu oyun sunucuda yok. Silip yerini açabilirsin.", remove);
    const play = h("button", { type: "button", class: "primary", onclick: () => onPlay(slot, play) },
      state.game_finished ? "Sonucu gör" : "Devam et");
    return row(state.nickname, describe(state), play, remove);
  }

  async function load() {
    try {
      const states = await Promise.all(saves.keys().map((key) => loadSave(key)));
      hint.textContent = states.includes(null)
        ? "Oyunun kendiliğinden kaydedilir. Kayıtlar yalnızca bu tarayıcıda görünür."
        : "Üç kayıt da dolu. Yeni oyun için önce birini sil.";
      list.replaceChildren(...states.map((state, slot) => card(state, slot)));
    } catch (error) {
      hint.textContent = error.message;
      list.replaceChildren(h("li", {}, h("button", { type: "button", class: "primary", onclick: load }, "Tekrar dene")));
    }
  }

  hint.textContent = "Kayıtların geliyor…";
  void load();
  return h("section", { class: "save-board" }, h("h1", {}, "Kayıtlı oyunlar"), hint, list);
}
