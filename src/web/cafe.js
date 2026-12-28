import { api, BUCKETS, h, ingredientIcon, INGREDIENTS, now } from "./common.js";
import { restaurant } from "./restaurant.js";
import { enableDrag } from "./drag.js";
import { sound } from "./sounds.js";

const button = (text, onclick, props = {}) => h("button", { type: "button", onclick, ...props }, text);
const seconds = (ms) => Math.max(0, Math.ceil(ms / 1000));
const count = (items, code) => items.filter(item => item === code).length;

export function openCafe(root, { state, catalog, onChange, onDayOver, onError }) {
  const { day, upgrades } = state;
  const [ready, limit] = upgrades.includes("fast_machine")
    ? catalog.fast_bake_range_ms : catalog.bake_range_ms;
  const machines = upgrades.includes("second_machine") ? 2 : 1;
  let selected = null;
  let pending = false;
  let stopped = false;
  const queue = h("div", { class: "queue" });
  const scene = restaurant(cook);
  const cleanups = [];
  const desk = h("div", { class: "desk" });
  const message = h("p", { role: "status", class: "feedback" });
  const clock = h("span", { class: "day-clock" });
  const waiting = h("p", { class: "waiting" });
  function tell(text, error = false) {
    message.textContent = text;
    message.classList.toggle("warning", error);
    if (error) sound("oops");
  }

  const tickets = day.orders.map((order, index) => {
    const patience = h("progress", { max: 1, "aria-label": "Kalan sabır" });
    const time = h("strong");
    const phase = h("small");
    const card = button("", () => {
      if (pending || selected === ticket) return;
      selected = ticket;
      scene.approach(ticket);
      tell("");
      draw();
      refresh();
    }, { class: "ticket", hidden: true });
    card.append(
      h("span", { class: "ticket-title" }, "#" + (index + 1) + " · " + BUCKETS[order.bucket_size], time),
      patience,
      h("span", { class: "recipe" }, order.ingredients.map(code =>
        h("span", { title: INGREDIENTS[code], "aria-label": INGREDIENTS[code] }, ingredientIcon(code)))),
      phase,
    );
    queue.append(card);
    card.dataset.ticket = index;
    const ticket = {
      order, card, time, patience, phase, index,
      start: Date.parse(order.arrives_at), end: Date.parse(order.expires_at),
      size: null, layers: [], baking: null, baked: null,
    };
    return ticket;
  });
  root.replaceChildren(
    h("div", { class: "shift" }, h("h1", {}, day.day_number + ". gün"), clock),
    scene.room, queue, waiting, message, desk,
  );

  const baking = () => tickets.filter(t => !t.card.hidden && t.baking !== null);
  const reserved = code => tickets.reduce((sum, t) => sum + count(t.layers, code), 0);
  const available = code => (state.stock[code] ?? 0) - reserved(code);
  function add(code) {
    if (!selected || pending) return;
    if (!selected.size) return tell("Önce kova boyunu seç.", true);
    if (selected.layers.length >= catalog.capacity[selected.size]) {
      return tell("Kova doldu. Bir kat çıkar veya daha büyük kova seç.", true);
    }
    if (available(code) <= 0) return tell(INGREDIENTS[code] + " bitti veya başka kovada.", true);
    selected.layers.push(code);
    sound("drop");
    scene.move("pantry");
    tell("");
    draw(code);
  }

  function cook() {
    const t = selected;
    if (!t || pending || t.baked !== null) return;
    scene.move("oven");
    if (t.baking === null) {
      if (baking().length >= machines) return tell("Makine dolu. Önce pişen waffle’ı al.", true);
      t.baking = now();
      sound("oven");
      tell("Gösterge yeşil alana geldiğinde waffle’ı al.");
    } else {
      const duration = Math.floor(now() - t.baking);
      if (duration < ready) return tell("Waffle henüz çiğ. Biraz daha bekle.", true);
      t.baking = null;
      if (duration > limit) tell("Waffle yandı. Yenisini pişir.", true);
      else {
        t.baked = duration;
        sound("drop");
        tell("Waffle hazır. Kovayı kontrol edip servis et.");
      }
    }
    if (t.baked !== null) draw("waffle");
    refresh();
  }

  async function serve() {
    if (pending || !selected) return;
    const t = selected;
    if (!t.size || !t.layers.length) return tell("Kova seç ve malzeme ekle.", true);
    if (t.baked === null) return tell("Önce tam pişmiş waffle’ı makineden al.", true);
    pending = true;
    scene.approach(t);
    draw();
    try {
      const result = await api("/orders/" + t.order.id + "/serve", {
        bucket_size: t.size, ingredients: t.layers, baked_ms: t.baked,
      });
      if (stopped) return;
      t.order.status = result.accepted ? "served" : "rejected";
      onChange(result.money);
      if (result.accepted) {
        sound("win");
        sound("cash");
        const gain = h("span", { class:"profit" }, "+" + result.payment + " ₺ · " + result.tip + " ₺ bahşiş");
        document.body.append(gain);
        setTimeout(() => gain.remove(), 1800);
      }
      tell(result.accepted
        ? "Servis tamam! " + result.payment + " ₺ + " + result.tip + " ₺ bahşiş"
        : "Müşteri kovayı almadı. Siparişte çok fazla hata vardı.", !result.accepted);
      await sync();
    } catch (error) {
      if (error.status === 401) return onError(error);
      tell(error.message, true);
      await sync();
    } finally {
      pending = false;
      if (!stopped) {
        refresh();
        draw();
      }
    }
  }

  async function sync() {
    try {
      const updated = await api("/state");
      if (stopped) return;
      if (updated.day.day_number !== day.day_number) return location.reload();
      state.stock = updated.stock;
      onChange(updated.money);
      for (const t of tickets) {
        t.order.status = updated.day.orders.find(o => o.id === t.order.id).status;
      }
    } catch (error) {
      if (error.status === 401) return onError(error);
      close();
      desk.replaceChildren(button("Stoku yeniden yükle", () => location.reload()));
      tell("Güncel stok alınamadı. Devam etmek için yeniden yükle.", true);
    }
  }

  let updateOven = () => {};
  function bakeStage(ms) {
    if (ms > limit) return "burnt";
    return ms >= ready ? "done" : "raw";
  }

  function ovenDisplay(t, time) {
    if (t.baked !== null) return { ms: t.baked, stage: "done", text: "Servise hazır", action: "Pişti ✓" };
    if (t.baking === null) return { ms: 0, stage: "empty", text: "Makine hazır", action: "Pişirmeye başla" };
    const ms = Math.max(0, time - t.baking);
    const stage = bakeStage(ms);
    const status = { burnt: "Yanık", done: "Tam pişmiş", raw: "Çiğ" }[stage];
    const action = stage === "burnt" ? "Yanığı çıkar" : "Waffle’ı al";
    return { ms, stage, text: status + " · " + (ms / 1000).toFixed(1) + " sn", action };
  }
  function makeCup(t, fresh) {
    const base = h("div", { class:"waffle-pieces", "aria-hidden":"true" },
      [1,2,3,4].map(() => h("i")));
    base.hidden = t.baked === null;
    const cup = h("div", { class:"cup", "aria-label":"Hazırlanan kova" }, base);
    if (fresh === "waffle") base.classList.add("fall");
    t.layers.forEach((code, i) => {
      const slice = h("span", { class:"slice " + code, title:INGREDIENTS[code] },
        ingredientIcon(code), h("small", {}, INGREDIENTS[code]));
      if (i === t.layers.length - 1 && fresh === code) slice.classList.add("fall");
      cup.append(slice);
    });
    cleanups.push(enableDrag(cup, ".visitor:not(.leaving), .ticket", target => {
      if (t !== selected || pending) return;
      if (Number(target.dataset.ticket) !== t.index) {
        tell("Bu kova #" + (t.index + 1) + " numaralı müşteriye ait.", true);
        return;
      }
      void serve();
    }));
    return cup;
  }

  function draw(fresh = null) {
    cleanups.splice(0).forEach(cleanup => cleanup());
    scene.machine.disabled = !selected || pending || selected.baked !== null;
    desk.replaceChildren();
    desk.inert = pending;
    updateOven = () => {};
    if (!selected || stopped) return;
    const t = selected;
    const dial = h("div", { class: "dial" });
    const level = h("strong");
    const label = h("span");
    const bake = button("", cook, { class: "bake" });
    const iron = h("button", { type:"button", class: "iron", onclick:cook, "aria-label":"Makineyi kullan" },
      h("div", { class: "waffle" }), h("span", {class:"lid"}),
      [1,2,3].map(() => h("i", {class:"vapor"})));
    const oven = h("section", {}, h("h2", {}, "1 · Pişir"), iron, level, dial, label, bake);
    dial.style.setProperty("--ready", 100 * ready / (limit + 1500) + "%");
    dial.style.setProperty("--burnt", 100 * limit / (limit + 1500) + "%");
    updateOven = time => {
      const { ms, stage, text, action } = ovenDisplay(t, time);
      level.textContent = text;
      label.textContent = (ready / 1000) + "–" + (limit / 1000) + " sn · " + baking().length + "/" + machines + " makine dolu";
      iron.dataset.stage = stage;
      iron.disabled = bake.disabled = pending || t.baked !== null;
      iron.classList.toggle("heating", t.baking !== null);
      scene.machine.dataset.stage = stage;
      scene.machine.title = action;
      dial.style.setProperty("--pos", Math.min(100, 100 * ms / (limit + 1500)) + "%");
      bake.textContent = action;
    };

    const sizes = Object.keys(BUCKETS).map(code => button(
      BUCKETS[code].split(" ")[0] + " · " + catalog.capacity[code],
      () => {
        if (t.layers.length > catalog.capacity[code]) return tell("Bu kova için önce kat çıkar.", true);
        t.size = code;
        scene.move("pantry");
        tell("");
        draw();
      }, { "aria-pressed": String(code === t.size) },
    ));
    const ingredients = Object.keys(INGREDIENTS).map(code => {
      const needed = count(t.order.ingredients, code) > count(t.layers, code);
      const item = button("", () => add(code), { class: needed ? "needed" : "" });
      item.append(ingredientIcon(code), INGREDIENTS[code], h("b", {}, available(code)));
      cleanups.push(enableDrag(item, ".desk .cup", () => add(code)));
      return item;
    });
    const pantry = h("section", {}, h("h2", {}, "2 · Kovayı doldur"),
      h("div", { class: "sizes" }, sizes),
      h("p", {}, "Sarı malzemelere dokun veya kovaya sürükle."),
      h("div", { class: "pantry" }, ingredients));
    const layers = makeCup(t, fresh);
    const delivery = h("section", {}, h("h2", {}, "3 · Servis et"),
      h("p", {}, "#" + (t.index + 1) + " · " + (t.size ? BUCKETS[t.size] + " · " + t.layers.length + "/" + catalog.capacity[t.size] : "Kova seç")),
      layers, button("Son katı çıkar", () => { t.layers.pop(); tell(""); draw(); }, { disabled: !t.layers.length }),
      button(pending ? "Gönderiliyor…" : "Servis et", serve, { class: "primary" }));
    desk.append(oven, pantry, delivery);
    updateOven(now());
  }

  function updateTickets(time) {
    let released = false;
    clock.textContent = seconds(Date.parse(day.ends_at) - time) + " sn kaldı";
    for (const t of tickets) {
      const active = t.order.status === "open" && time >= t.start && time < t.end;
      t.card.hidden = !active;
      if (!active) {
        if (!pending && t.layers.length) {
          t.layers = [];
          released = true;
        }
        continue;
      }
      t.time.textContent = seconds(t.end - time) + " sn";
      t.patience.value = (t.end - time) / (t.end - t.start);
      const stage = ovenDisplay(t, time).stage;
      t.phase.textContent = t.baked !== null ? "Hazır" :
        { empty: "Bekliyor", burnt: "Yanık!", done: "Makineden al!", raw: "Pişiyor…" }[stage];
    }
    return released;
  }

  function refresh() {
    if (stopped) return;
    const time = now();
    const released = updateTickets(time);
    if (pending) return;
    const active = tickets.filter(t => !t.card.hidden);
    if (!active.length && tickets.every(t => t.order.status !== "open" || time >= t.end)) {
      scene.update([], null);
      close();
      onDayOver();
      return;
    }
    updateSelection(active, released);
    waiting.hidden = !!selected;
    if (!selected) {
      const next = tickets.find(t => t.order.status === "open" && t.start > time);
      waiting.textContent = "Sıradaki müşteri " + seconds(next.start - time) + " saniye sonra geliyor…";
    }
    updateOven(time);
  }

  function updateSelection(active, released) {
    if (!active.includes(selected)) {
      if (selected?.order.status === "open") tell("Müşterinin sabrı bitti.", true);
      selected = active[0] ?? null;
      if (!selected) scene.move("till");
      if (selected || desk.childElementCount) draw();
    } else if (released) draw();
    for (const t of active) t.card.setAttribute("aria-pressed", String(selected === t));
    scene.update(active, selected);
  }
  function close() {
    stopped = true;
    cleanups.splice(0).forEach(cleanup => cleanup());
    scene.close();
    clearInterval(timer);
  }
  const timer = setInterval(refresh, 100);
  refresh();
  return close;
}
