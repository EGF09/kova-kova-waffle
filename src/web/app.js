// Oyunun akışı: açılış, giriş, alışveriş, gün sonu ve sıralama. Açık günü cafe.js gösterir.

import { openCafe } from "./cafe.js";
import { restaurant } from "./restaurant.js";
import { sound, soundSettings } from "./sounds.js";
import { api, BUCKETS, h, ingredientIcon, INGREDIENTS, token } from "./common.js";

const GROUPS = [
  ["Soslar", ["milk_chocolate", "white_chocolate", "dark_chocolate"]],
  ["Meyveler", ["strawberry", "banana", "kiwi", "blueberry"]],
  ["Süslemeler", ["pistachio", "hazelnut", "sprinkles"]],
];
const UPGRADES = {
  fast_machine: ["Hızlı makine", "Waffle 4 yerine 2 saniyede pişer."],
  second_machine: ["İkinci makine", "Aynı anda iki waffle pişirirsin."],
  patient_customers: ["Sabırlı müşteriler", "Müşteriler yarı süre daha uzun bekler."],
};
const MAX_PURCHASE = 99;

const screen = document.querySelector("#screen");
const notice = document.querySelector("#notice");
const till = document.querySelector("#till");
document.querySelector(".awning").append(soundSettings());
let catalog;
let closeScreen = () => {};

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const coins = (amount) => `${amount} ₺`;
const points = (amount) => `${amount} puan`;
const isEndless = (state) => state.mode === "endless";

function showError(error) {
  if (error?.status === 401) {
    token.clear();
    void showLogin();
  }
  notice.textContent = error?.status === 401 ? "Eski oyunun bulunamadı. Yeni bir oyuna başlayabilirsin." : (error?.message ?? "");
  notice.hidden = !error;
}

function show(name, ...content) {
  closeScreen();
  closeScreen = () => {};
  showError(null);
  screen.className = name;
  screen.replaceChildren(...content);
  window.scrollTo(0, 0);
  screen.focus({ preventScroll: true });
}

function showTill(state, money = state?.money) {
  till.hidden = !state;
  if (!state) return;
  till.replaceChildren(
    h("div", {}, h("dt", {}, isEndless(state) ? "Puan" : "Kasa"), h("dd", { class: "price" }, isEndless(state) ? money : coins(money))),
  );
}

/** İstek sürerken düğmeyi kapatır, hatayı ekranda gösterir. */
async function busy(button, action) {
  button.disabled = true;
  showError(null);
  try {
    await action();
  } catch (error) {
    showError(error);
  } finally {
    button.disabled = false;
  }
}

async function route(state) {
  const { day } = state;
  if (day && !day.is_over) showCafe(state);
  else if (day) void showDayEnd(state);
  else await startGame(state);
}

/** Sonsuz modda alışveriş yoktur, büfe hemen açılır. */
async function startGame(state) {
  if (isEndless(state)) showCafe(await api("/days", {}));
  else showShop(state);
}

// --- Giriş ---

function leaderboard(rows, mine, mode = "classic") {
  if (!rows.length) {
    return h("p", { class: "empty" }, mode === "endless"
      ? "Sonsuz modda henüz skor yok. İlk sıra boş duruyor."
      : "Henüz 5 günü bitiren yok. İlk sıra boş duruyor.");
  }
  return h(
    "ol",
    { class: "ranking" },
    rows.map((row) =>
      h(
        "li",
        { class: row === mine ? "mine" : "" },
        h("span", { class: "rank" }, `${row.rank}.`),
        h("span", { class: "name" }, row.nickname),
        h("span", {}, (mode === "endless" ? points : coins)(row.total_earned)),
      ),
    ),
  );
}

async function showLogin() {
  showTill(null);
  const input = h("input", {
    placeholder: "Örn. Tuba",
    id: "nickname",
    name: "nickname",
    required: true,
    minlength: "2",
    maxlength: "20",
    autocomplete: "nickname",
  });
  const button = h("button", { class: "primary" }, "Oyuna başla");
  const endless = h("button", { class: "endless", value: "endless" }, "Sonsuz mod");
  const form = h(
    "form",
    {
      onsubmit: (event) => {
        event.preventDefault();
        const mode = event.submitter === endless ? "endless" : "classic";
        void busy(mode === "endless" ? endless : button, async () => {
          const nickname = input.value.trim();
          if (nickname.length < 2) throw new Error("Takma adın en az 2 harf olmalı.");
          const created = await api("/players", { nickname, mode });
          token.set(created.token);
          await startGame(created.state);
        });
      },
    },
    h("label", { for: "nickname" }, "Takma adın"),
    h("div", { class: "field-row" }, input, button),
    h("div", { class: "endless-row" }, endless, h("span", {}, "Gün yok, malzeme sınırsız, 3 can. En yüksek puanı topla!")),
  );
  const rows = h("div");
  const tabs = [["classic", "5 gün"], ["endless", "Sonsuz"]].map(([mode, label]) =>
    h("button", { type: "button", "data-mode": mode, onclick: () => showRanking(mode) }, label));
  const ranking = h("section", { class: "board" }, h("h2", {}, "Liderlik tablosu"),
    h("div", { class: "board-tabs" }, tabs), rows);
  let shownMode;

  async function showRanking(mode) {
    shownMode = mode;
    for (const tab of tabs) tab.setAttribute("aria-pressed", String(tab.dataset.mode === mode));
    let content;
    try {
      content = leaderboard(await api("/leaderboard?mode=" + mode), null, mode);
    } catch (error) {
      content = h("p", { class: "empty" }, error.message);
    }
    // Yavaş gelen eski yanıt, sonradan seçilen tabloyu ezmesin.
    if (shownMode === mode) rows.replaceChildren(content);
  }

  const preview = restaurant();
  const help = h("details", { class: "guide" }, h("summary", {}, "Nasıl oynanır?"),
    h("ol", {},
      h("li", {}, "Her gün başlamadan önce stok al. İlk alışverişte her malzemeden birer tane ekleyebilirsin."),
      h("li", {}, "Bir müşteriye dokun. Makineyi çalıştır, gösterge yeşildeyken waffle’ı al."),
      h("li", {}, "Kova boyunu seç. Sarı malzemeleri kovaya sürükle veya üzerlerine dokun."),
      h("li", {}, "Aceleci müşteri az bekler, gurme hata kabul etmez. İkisi de iyi bahşiş bırakır."),
      h("li", {}, "Müşteri ayrılsa bile hazırlığın kalır. Kovayı istediğin müşteriye sürükle veya seçili müşteriye servis et. Çöpe at yalnızca etkin tezgâhı temizler."),
      h("li", {}, "Sonsuz modda alışveriş yoktur. Kaçan veya kovayı almayan her müşteri bir can götürür, müşteriler giderek sabırsızlaşır.")));
  show(
    "login",
    preview.room,
    h(
      "section",
      { class:"welcome" },
      h("img", { class: "mascot", src: "waffle.svg", alt: "" }),
      h("h1", {}, "Kova Kova ", h("em", {}, "Waffle")),
      h("p", {}, "Beş gün, bir sahil büfesi. Waffle’ı pişir, kovayı süsle ve müşterilerini mutlu et!"),
      form, help,
    ),
    ranking,
  );
  closeScreen = preview.close;
  await showRanking("classic");
}

// --- Alışveriş ve geliştirmeler ---

function showShop(state) {
  const dayNumber = (state.day?.day_number ?? 0) + 1;
  const cart = Object.fromEntries(Object.keys(INGREDIENTS).map((code) => [code, 0]));
  const prices = catalog.ingredient_prices;
  const cartTotal = () => Object.entries(cart).reduce((sum, [code, count]) => sum + prices[code] * count, 0);
  const left = () => state.money - cartTotal();
  const updates = [];

  async function purchase(button, action) {
    if (screen.inert) return;
    screen.inert = true;
    try {
      await busy(button, action);
    } finally {
      screen.inert = false;
      if (button.isConnected) refresh();
    }
  }

  function refresh() {
    showTill(state);
    for (const update of updates) update();
  }

  function change(code, amount) {
    cart[code] += amount;
    refresh();
  }

  function ingredientRow(code) {
    const name = INGREDIENTS[code];
    const owned = h("span", { class: "owned" });
    const count = h("output", { "aria-label": `Sepetteki ${name}` });
    const less = h("button", { type: "button", "aria-label": `${name}: bir azalt`, onclick: () => change(code, -1) }, "−");
    const more = h("button", { type: "button", "aria-label": `${name}: bir artır`, onclick: () => change(code, 1) }, "+");
    updates.push(() => {
      owned.textContent = `${coins(prices[code])}, elde ${state.stock[code]}`;
      count.textContent = cart[code];
      less.disabled = cart[code] === 0;
      more.disabled = left() < prices[code] || cart[code] >= MAX_PURCHASE;
    });
    return h(
      "li",
      {},
      ingredientIcon(code),
      h("span", { class: "name" }, name, owned),
      h("span", { class: "stepper" }, less, count, more),
    );
  }

  function upgradeRow([code, [name, effect]]) {
    const price = catalog.upgrade_prices[code];
    const button = h("button", {
      type: "button",
      "aria-label": `${name} al, ${coins(price)}`,
      onclick: () =>
        purchase(button, async () => {
          state = await api("/upgrades", { upgrade: code });
          sound("cash");
        }),
    });
    updates.push(() => {
      const owned = state.upgrades.includes(code);
      button.textContent = owned ? "Alındı" : `${coins(price)}`;
      button.disabled = owned || left() < price;
    });
    return h("li", {}, h("span", { class: "name" }, name, h("span", { class: "effect" }, effect)), button);
  }

  async function buyCart() {
    // API her istekte tek malzeme alır. Yarıda hata olursa alınanlar sepetten çıkmış olur.
    for (const [code, quantity] of Object.entries(cart)) {
      if (quantity === 0) continue;
      state = await api("/stock/purchases", { ingredient: code, quantity });
      cart[code] = 0;
    }
    sound("cash");
  }

  const oneOfEach = h(
    "button",
    {
      type: "button",
      class: "quiet",
      onclick: () => {
        for (const code of Object.keys(cart)) cart[code] += 1;
        refresh();
      },
    },
    "Hepsinden birer tane ekle",
  );
  const summary = h("p", { class: "cart", "aria-live": "polite" });
  const buy = h("button", { type: "button", onclick: () => purchase(buy, buyCart) }, "Yalnızca al");
  const start = h("button", {
    type: "button",
    class: "primary",
    onclick: () =>
      purchase(start, async () => {
        buy.disabled = true;
        await buyCart();
        showCafe(await api("/days", {}));
      }),
  });
  updates.push(() => {
    const total = cartTotal();
    const setPrice = Object.values(prices).reduce((sum, price) => sum + price, 0);
    oneOfEach.disabled = left() < setPrice || Object.values(cart).some((count) => count >= MAX_PURCHASE);
    summary.textContent = total ? `Sepet ${coins(total)}, kasada ${coins(left())} kalır` : "Sepet boş";
    buy.disabled = total === 0;
    start.disabled = !total && !Object.values(state.stock).some(Boolean) &&
      state.money >= Math.min(...Object.values(prices));
    if (start.disabled) summary.textContent = "Günü açmak için sepete malzeme ekle.";
    start.textContent = total ? `Al ve ${dayNumber}. günü aç` : `${dayNumber}. günü aç`;
  });

  show(
    "shop",
    h(
      "header",
      {},
      h("h1", {}, `${dayNumber}. güne hazırlan`),
      h("p", {}, "Büfe açıkken alışveriş yapılamaz, eksiklerini şimdi tamamla."),
    ),
    h(
      "section",
      { class: "counter", "aria-label": "Malzemeler" },
      GROUPS.map(([title, codes]) => h("div", {}, h("h2", {}, title), h("ul", {}, codes.map(ingredientRow)))),
      oneOfEach,
    ),
    h("section", { class: "upgrades" }, h("h2", {}, "Büfeyi geliştir"), h("ul", {}, Object.entries(UPGRADES).map(upgradeRow))),
    h("div", { class: "checkout" }, summary, buy, start),
  );
  refresh();
}

// --- Açık gün ---

function showCafe(state) {
  show("cafe");
  showTill(state);
  closeScreen = openCafe(screen, {
    state,
    catalog,
    onChange: (money) => showTill(state, money),
    onError: showError,
    onDayOver: finishDay,
  });
}

async function finishDay() {
  try {
    let state = await api("/state");
    while (!state.day.is_over) {
      await wait(500);
      state = await api("/state");
    }
    await showDayEnd(state);
  } catch (error) {
    showError(error);
    if (error.status !== 401) {
      const retry = h("button", { type: "button", class: "primary", onclick: () => busy(retry, finishDay) }, "Tekrar dene");
      screen.replaceChildren(retry);
    }
  }
}

// --- Gün sonu ---

const RESULTS = { served: "Memnun", rejected: "Kovayı almadı", open: "Kaçtı" };

function receipt(day) {
  const total = (key) => day.orders.reduce((sum, order) => sum + order[key], 0);
  const count = (status) => day.orders.filter((order) => order.status === status).length;
  const line = (label, value, className = "") => h("div", { class: className }, h("dt", {}, label), h("dd", {}, value));
  return h(
    "section",
    { class: "receipt", "aria-label": "Gün sonu fişi" },
    h("h2", {}, `${day.day_number}. gün fişi`),
    h(
      "ol",
      {},
      day.orders.map((order) =>
        h(
          "li",
          { class: order.status },
          h("span", {}, BUCKETS[order.bucket_size]),
          h("span", {}, RESULTS[order.status]),
          h("span", {}, order.status === "served" ? coins(order.payment + order.tip) : "—"),
        ),
      ),
    ),
    h(
      "dl",
      {},
      line("Memnun müşteri", count("served")),
      line("Kovayı almayan", count("rejected")),
      line("Kaçan müşteri", count("open")),
      line("Bahşiş", coins(total("tip"))),
      line("Günün kazancı", coins(total("payment") + total("tip")), "total"),
    ),
  );
}

function endlessSummary({ day, total_earned: score }) {
  const served = day.orders.filter((order) => order.status === "served");
  const rejected = day.orders.filter((order) => order.status === "rejected").length;
  const line = (label, value, className = "") => h("div", { class: className }, h("dt", {}, label), h("dd", {}, value));
  return h(
    "section",
    { class: "receipt", "aria-label": "Sonsuz mod sonucu" },
    h("h2", {}, "Sonsuz mod sonucu"),
    h(
      "dl",
      {},
      line("Memnun müşteri", served.length),
      line("Kovayı almayan", rejected),
      line("Kaçan müşteri", catalog.endless_lives - rejected),
      line("Bahşiş", points(served.reduce((sum, order) => sum + order.tip, 0))),
      line("Toplam", points(score), "total"),
    ),
  );
}

async function showDayEnd(state) {
  showTill(state);
  const endless = isEndless(state);
  if (!state.game_finished) {
    const next = h(
      "button",
      { type: "button", class: "primary", onclick: () => showShop(state) },
      `${state.day.day_number + 1}. güne hazırlan`,
    );
    show(
      "day-end",
      receipt(state.day),
      h(
        "section",
        { class: "after" },
        h("h1", {}, "Kepenk indi."),
        h("p", {}, `Şimdiye kadar ${coins(state.total_earned)} kazandın. Geriye ${catalog.last_day - state.day.day_number} gün kaldı.`),
        next,
      ),
    );
    return;
  }

  const board = h("section", { class: "board" }, h("h2", {}, endless ? "Sonsuz mod sıralaması" : "En çok kazananlar"));
  const again = h(
    "button",
    {
      type: "button",
      class: "primary",
      onclick: () => {
        token.clear();
        void showLogin();
      },
    },
    "Yeni oyuna başla",
  );
  const finished = endless ? "Canların bitti." : "Beş günün tamamlandı.";
  const place = h("p", {}, finished);
  show(
    "day-end",
    endless ? endlessSummary(state) : receipt(state.day),
    h("section", { class: "after" }, h("h1", {}, `Toplam ${(endless ? points : coins)(state.total_earned)} kazandın.`), place, again, board),
  );
  try {
    const rows = await api("/leaderboard?mode=" + state.mode);
    const mine = rows.find((row) => row.nickname === state.nickname && row.total_earned === state.total_earned);
    place.textContent = mine ? `${finished} ${mine.rank}. sıradasın.` : `${finished} Bu kez ilk 20'ye giremedin.`;
    board.append(leaderboard(rows, mine, state.mode));
  } catch (error) {
    board.append(h("p", { class: "empty" }, error.message));
  }
}

// --- Açılış ---

/** Ücretsiz sunucu uykudan uyanana kadar bekler. */
async function waitForServer() {
  for (let attempt = 1; ; attempt += 1) {
    try {
      if ((await fetch("/health")).ok) return;
    } catch {
      // Sunucu uyanırken bağlantı kesilebilir, aşağıda yeniden denenir.
    }
    if (attempt === 2) screen.append(h("p", {}, "Sunucu uyanıyor, bir dakika kadar sürebilir."));
    await wait(2500);
  }
}

async function open() {
  await waitForServer();
  catalog = await api("/catalog");
  if (token.get()) await route(await api("/state"));
  else await showLogin();
}

try {
  await open();
} catch (error) {
  showError(error);
  if (error.status !== 401) {
    screen.replaceChildren(h("button", { type: "button", class: "primary", onclick: () => location.reload() }, "Tekrar dene"));
  }
}
