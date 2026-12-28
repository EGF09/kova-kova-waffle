// Açılış ekranı: logo, oyuna giriş, kısa anlatım ve sıralama. Akışı app.js yönetir.

import { h } from "./common.js";
import { restaurant } from "./restaurant.js";
import { sound } from "./sounds.js";

const STEPS = [
  ["Stok al", "Günü açmadan önce paranla malzeme al."],
  ["Pişir", "Gösterge yeşildeyken waffle’ı makineden al."],
  ["Doldur", "Müşterinin istediği malzemeleri kovaya kat kat koy."],
  ["Servis et", "Sabrı bitmeden yetiştir, bahşişi kap."],
];

function sheet(title, ...content) {
  const dialog = h("dialog", { class: "sheet", "aria-label": title },
    h("h2", {}, title), ...content,
    h("form", { method: "dialog" }, h("button", {}, "Kapat")));
  // Pencerenin dışına dokununca da kapanır.
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close();
  });
  return dialog;
}

/** loadRanking sıralama öğesini döndürür. Düğme, ready çağrılana kadar kapalı kalır. */
export function titleScreen(loadRanking) {
  const cafe = restaurant();
  const status = h("p", { class: "title-status", role: "status" });
  const play = h("button", { type: "button", class: "primary play", disabled: true }, "Kafe açılıyor…");
  const guide = sheet("Nasıl oynanır?", h("ol", { class: "steps" }, STEPS.map(([name, text]) =>
    h("li", {}, h("strong", {}, name), h("span", {}, text)))));
  const rows = h("div", { class: "board" });
  const ranking = sheet("Liderlik tablosu", rows);

  async function showRanking() {
    rows.replaceChildren(h("p", { class: "empty" }, "Sıralama geliyor…"));
    ranking.showModal();
    try {
      rows.replaceChildren(await loadRanking());
    } catch (error) {
      rows.replaceChildren(h("p", { class: "empty" }, error.message));
    }
  }
  const board = h("button", { type: "button", disabled: true, onclick: showRanking }, "Liderlik tablosu");

  return {
    content: [
      h("section", { class: "title-menu" },
        h("div", { class: "logo" },
          h("img", { src: "waffle.svg", alt: "" }),
          h("h1", {}, "Kova Kova ", h("em", {}, "Waffle"))),
        play, status,
        h("div", { class: "title-links" },
          h("button", { type: "button", onclick: () => guide.showModal() }, "Nasıl oynanır?"), board)),
      cafe.room, guide, ranking,
    ],
    close: cafe.close,
    say: (text) => { status.textContent = text; },
    ready(label, onPlay) {
      play.textContent = label;
      play.disabled = board.disabled = false;
      play.addEventListener("click", () => {
        sound("door");
        onPlay();
      });
    },
  };
}
