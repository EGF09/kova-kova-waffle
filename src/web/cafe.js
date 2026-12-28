import { api, BUCKETS, CUSTOMERS, h, ingredientIcon, INGREDIENTS, now } from "./common.js";
import { restaurant } from "./restaurant.js";
import { enableDrag } from "./drag.js";
import { sound } from "./sounds.js";

const button = (text, onclick, props = {}) => h("button", { type: "button", onclick, ...props }, text);
const seconds = (ms) => Math.max(0, Math.ceil(ms / 1000));
const count = (items, code) => items.filter(item => item === code).length;

export function openCafe(root, { state, catalog, onChange, onDayOver, onError }) {
  const { day, upgrades } = state;
  const endless = state.mode === "endless";
  const [ready, limit] = upgrades.includes("fast_machine")
    ? catalog.fast_bake_range_ms : catalog.bake_range_ms;
  const machines = upgrades.includes("second_machine") ? 2 : 1;
  const emptyStation = () => ({ size: null, layers: [], baking: null, baked: null });
  const stations = Array.from({ length: machines }, emptyStation);
  let station = stations[0];
  let updateTarget = () => {};
  const tabs = stations.map((item, index) => button("", () => {
    if (pending || station === item) return;
    station = item;
    tell("");
    draw();
    refresh();
  }, { "aria-label": (index + 1) + ". makineyi seç" }));
  const unit = endless ? " puan" : " ₺";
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

  const tickets = [];
  function addTicket(order) {
    const index = tickets.length;
    const patience = h("progress", { max: 1, "aria-label": "Kalan sabır" });
    const time = h("strong");
    const phase = h("small");
    const kind = CUSTOMERS[order.customer_type];
    const card = button("", () => {
      if (pending || selected === ticket) return;
      selected = ticket;
      scene.approach(ticket);
      tell("");
      updateTarget();
      refresh();
    }, { class: "ticket", hidden: true });
    card.append(...[
      h("span", { class: "ticket-title" }, "#" + (index + 1) + " · " + BUCKETS[order.bucket_size], time),
      kind && h("span", { class: "kind " + order.customer_type }, kind.name, h("span", { class: "hint" }, " · " + kind.hint)),
      patience,
      h("span", { class: "recipe" }, order.ingredients.map(code =>
        h("span", { title: INGREDIENTS[code], "aria-label": INGREDIENTS[code] }, ingredientIcon(code)))),
      phase,
    ].filter(Boolean));
    queue.append(card);
    card.dataset.ticket = index;
    const ticket = {
      order, card, time, patience, phase, index,
      start: Date.parse(order.arrives_at), end: Date.parse(order.expires_at),
    };
    tickets.push(ticket);
  }
  day.orders.forEach(addTicket);
  let missed = countMissed(now());
  root.replaceChildren(
    h("div", { class: "shift" }, h("h1", {}, endless ? "Sonsuz mod" : day.day_number + ". gün"), clock),
    scene.room, queue, waiting, message,
    h("div", { class: "stations", hidden: machines < 2 }, tabs), desk,
  );

  const baking = () => stations.filter(t => t.baking !== null);
  const reserved = code => stations.reduce((sum, t) => sum + count(t.layers, code), 0);
  const available = code => endless ? Infinity : (state.stock[code] ?? 0) - reserved(code);
  function add(code) {
    if (pending) return;
    if (!station.size) return tell("Önce kova boyunu seç.", true);
    if (station.layers.length >= catalog.capacity[station.size]) {
      return tell("Kova doldu. Bir kat çıkar veya daha büyük kova seç.", true);
    }
    if (available(code) <= 0) return tell(INGREDIENTS[code] + " bitti veya başka kovada.", true);
    station.layers.push(code);
    sound("drop");
    scene.move("pantry");
    tell("");
    draw(code);
  }

  function cook() {
    const t = station;
    if (pending || t.baked !== null) return;
    scene.move("oven");
    if (t.baking === null) {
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
    else desk.querySelector(".trash").disabled = !t.size && t.baking === null;
    refresh();
  }

  function discard() {
    if (pending) return;
    Object.assign(station, emptyStation());
    tell("Tezgâh temizlendi. Ayrılan malzemeler tekrar kullanılabilir.");
    draw();
  }

  async function serve(customer) {
    if (pending || stopped) return;
    if (!customer || customer.card.hidden || now() >= customer.end) {
      return tell("Servis için bekleyen bir müşteri seç.", true);
    }
    const t = station;
    if (!t.size || !t.layers.length) return tell("Kova seç ve malzeme ekle.", true);
    if (t.baked === null) return tell("Önce tam pişmiş waffle’ı makineden al.", true);
    pending = true;
    selected = customer;
    scene.approach(customer);
    draw();
    try {
      const result = await api("/orders/" + customer.order.id + "/serve", {
        bucket_size: t.size, ingredients: t.layers, baked_ms: t.baked,
      });
      if (stopped) return;
      customer.order.status = result.accepted ? "served" : "rejected";
      Object.assign(t, emptyStation());
      onChange(result.money);
      if (result.accepted) {
        sound("win");
        sound("cash");
        const gain = h("span", { class:"profit" }, "+" + result.payment + unit + " · " + result.tip + unit + " bahşiş");
        document.body.append(gain);
        setTimeout(() => gain.remove(), 1800);
      }
      tell(result.accepted
        ? "Servis tamam! " + result.payment + unit + " + " + result.tip + unit + " bahşiş"
        : "Müşteri kovayı almadı. Siparişte çok fazla hata vardı.", !result.accepted);
      await sync();
    } catch (error) {
      if (error.status === 401) return onError(error);
      tell(error.message, true);
      await sync();
      if (["served", "rejected"].includes(customer.order.status)) Object.assign(t, emptyStation());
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
      mergeOrders(updated.day.orders);
    } catch (error) {
      if (error.status === 401) return onError(error);
      close();
      desk.replaceChildren(button("Stoku yeniden yükle", () => location.reload()));
      tell("Güncel stok alınamadı. Devam etmek için yeniden yükle.", true);
    }
  }

  /** Sonsuz modda her servisten sonra sıradaki müşteriler yeniden planlanır. */
  function mergeOrders(orders) {
    const fresh = new Map(orders.map(order => [order.id, order]));
    for (const t of tickets.filter(item => !fresh.has(item.order.id))) {
      t.card.remove();
      tickets.splice(tickets.indexOf(t), 1);
    }
    for (const t of tickets) {
      t.order.status = fresh.get(t.order.id).status;
      fresh.delete(t.order.id);
    }
    fresh.forEach(addTicket);
  }

  function countMissed(time) {
    return tickets.filter(t => t.order.status === "rejected" || (t.order.status === "open" && time >= t.end)).length;
  }

  function isOver(active, time) {
    if (endless) return missed >= catalog.endless_lives;
    return !active.length && tickets.every(t => t.order.status !== "open" || time >= t.end);
  }

  function drawLives() {
    const lives = Math.max(0, catalog.endless_lives - missed);
    clock.textContent = "♥".repeat(lives) + "♡".repeat(catalog.endless_lives - lives);
    clock.setAttribute("role", "img");
    clock.setAttribute("aria-label", lives + " can kaldı");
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
    cleanups.push(enableDrag(cup, ".visitor:not(.leaving), .ticket, .trash", target => {
      if (t !== station || pending) return;
      if (target.classList.contains("trash")) return discard();
      void serve(tickets[Number(target.dataset.ticket)]);
    }));
    return cup;
  }

  function draw(fresh = null) {
    cleanups.splice(0).forEach(cleanup => cleanup());
    scene.machine.disabled = pending || station.baked !== null;
    desk.replaceChildren();
    desk.inert = pending;
    updateOven = () => {};
    if (stopped) return;
    const t = station;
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
      const item = button("", () => add(code), { "data-code": code });
      item.append(ingredientIcon(code), INGREDIENTS[code], h("b", {}, endless ? "∞" : available(code)));
      cleanups.push(enableDrag(item, ".desk .cup", () => add(code)));
      return item;
    });
    const pantry = h("section", {}, h("h2", {}, "2 · Kovayı doldur"),
      h("div", { class: "sizes" }, sizes),
      h("p", {}, "Sarı malzemelere dokun veya kovaya sürükle."),
      h("div", { class: "pantry" }, ingredients));
    const layers = makeCup(t, fresh);
    const caption = h("p");
    const send = button(pending ? "Gönderiliyor…" : "Servis et", () => serve(selected), { class:"primary" });
    updateTarget = () => {
      const recipient = selected ? "#" + (selected.index + 1) : "Müşteri bekleniyor";
      caption.textContent = recipient + " · " + (t.size ? BUCKETS[t.size] + " · " + t.layers.length + "/" + catalog.capacity[t.size] : "Kova seç");
      send.disabled = !selected || pending;
      for (const item of ingredients) {
        const code = item.dataset.code;
        item.classList.toggle("needed", count(selected?.order.ingredients ?? [], code) > count(t.layers, code));
      }
    };
    updateTarget();
    const delivery = h("section", {}, h("h2", {}, "3 · Servis et"),
      caption, layers,
      h("div", {class:"cup-actions"},
        button("Son katı çıkar", () => { t.layers.pop(); tell(""); draw(); }, { disabled: !t.layers.length }),
        button("Çöpe at", discard, { class:"trash", disabled: !t.size && t.baking === null && t.baked === null })),
      send);
    desk.append(oven, pantry, delivery);
    updateOven(now());
  }

  function updateTickets(time) {
    stations.forEach((item, i) => {
      const display = ovenDisplay(item, time);
      const status = item.baked === null && display.stage === "done" ? "Makineden al!" : display.text;
      tabs[i].textContent = (i + 1) + ". makine · " + status;
      tabs[i].setAttribute("aria-pressed", String(station === item));
    });
    if (endless) drawLives();
    else clock.textContent = seconds(Date.parse(day.ends_at) - time) + " sn kaldı";
    for (const t of tickets) {
      const active = t.order.status === "open" && time >= t.start && time < t.end;
      t.card.hidden = !active;
      if (!active) continue;
      t.time.textContent = seconds(t.end - time) + " sn";
      t.patience.value = (t.end - time) / (t.end - t.start);
    }
  }

  function refresh() {
    if (stopped) return;
    const time = now();
    const before = missed;
    missed = countMissed(time);
    updateTickets(time);
    if (pending) return;
    const active = tickets.filter(t => !t.card.hidden);
    if (isOver(active, time)) {
      scene.update([], null);
      close();
      onDayOver();
      return;
    }
    updateSelection(active);
    if (endless && missed > before) tell("Bir müşteri kaçtı, bir can gitti!", true);
    waiting.hidden = !!selected;
    if (!selected) {
      const next = tickets.find(t => t.order.status === "open" && t.start > time);
      waiting.textContent = next
        ? "Sıradaki müşteri " + seconds(next.start - time) + " saniye sonra geliyor…" : "Müşteri bekleniyor…";
    }
    updateOven(time);
  }

  function updateSelection(active) {
    if (!active.includes(selected) && (selected || active.length)) {
      if (selected?.order.status === "open") tell("Müşteri ayrıldı. Hazırlığın tezgâhta duruyor.", true);
      selected = active[0] ?? null;
      if (!selected) scene.move("till");
      updateTarget();
    }
    for (const t of active) {
      t.phase.textContent = t === selected ? "Servis hedefi" : "Bekliyor";
      t.card.setAttribute("aria-pressed", String(selected === t));
    }
    scene.update(active, selected);
  }
  function close() {
    stopped = true;
    cleanups.splice(0).forEach(cleanup => cleanup());
    scene.close();
    clearInterval(timer);
  }
  const timer = setInterval(refresh, 100);
  draw();
  refresh();
  return close;
}
