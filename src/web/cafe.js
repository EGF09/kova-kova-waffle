// Ana oyun ekranı (issue #8). Bu sürüm geçicidir: pişirme ve kova doldurma yerine tek düğme var.
// app.js yalnızca openCafe işlevini çağırır, bu dosyanın içi serbestçe değiştirilebilir.

import { api, BUCKETS, h, ingredientIcon, INGREDIENTS, now } from "./common.js";

const BAKE_MS = 4500;

/**
 * Açık günü root içinde gösterir.
 * state: GET /api/state yanıtı. onChange(money): para değişince. onDayOver(): gün bitince.
 * Ekrandan çıkarken çağrılacak temizleme işlevini döndürür.
 */
export function openCafe(root, { state, onChange, onDayOver, onError }) {
  const stock = { ...state.stock };
  const orders = state.day.orders.map((order) => ({ ...order }));
  const list = h("ul", { class: "cafe-orders" });
  root.replaceChildren(h("h1", {}, `${state.day.day_number}. gün`), list);

  async function serve(order, button) {
    button.disabled = true;
    const left = { ...stock };
    const ingredients = order.ingredients.filter((item) => left[item]-- > 0);
    try {
      const result = await api(`/orders/${order.id}/serve`, {
        bucket_size: order.bucket_size,
        baked_ms: BAKE_MS,
        ingredients,
      });
      for (const item of ingredients) stock[item] -= 1;
      order.status = result.accepted ? "served" : "rejected";
      onChange(result.money);
    } catch (error) {
      button.disabled = false;
      onError(error);
    }
    refresh();
  }

  const cards = orders.map((order) => {
    const patience = h("progress", { max: "1", "aria-label": "Kalan sabır" });
    const button = h("button", { type: "button", onclick: () => serve(order, button) }, "Servis et");
    const card = h(
      "li",
      { hidden: true },
      h("h2", {}, BUCKETS[order.bucket_size]),
      patience,
      h("ul", {}, order.ingredients.map((item) => h("li", {}, ingredientIcon(item), INGREDIENTS[item]))),
      button,
    );
    return { order, card, patience, button, arrives: Date.parse(order.arrives_at), expires: Date.parse(order.expires_at) };
  });
  const waiting = h("p", { class: "cafe-waiting" }, "Yeni müşteri bekleniyor…");
  list.append(...cards.map(({ card }) => card));
  root.append(waiting);

  let over = false;
  function refresh() {
    if (over) return;
    const time = now();
    for (const { order, card, patience, button, arrives, expires } of cards) {
      card.hidden = order.status !== "open" || time < arrives || time >= expires;
      patience.value = (expires - time) / (expires - arrives);
      button.textContent = time < arrives + BAKE_MS ? "Pişiyor…" : "Servis et";
      if (time < arrives + BAKE_MS) button.disabled = true;
      else if (button.dataset.ready !== "1") {
        button.dataset.ready = "1";
        button.disabled = false;
      }
    }
    waiting.hidden = cards.some(({ card }) => !card.hidden);
    if (cards.every(({ order, expires }) => order.status !== "open" || time >= expires)) {
      over = true;
      onDayOver();
    }
  }
  const timer = setInterval(refresh, 200);
  refresh();
  return () => {
    over = true;
    clearInterval(timer);
  };
}
