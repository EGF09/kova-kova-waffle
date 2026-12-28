// Oyunun akışı: açılış, giriş, alışveriş, gün sonu ve sıralama. Açık günü cafe.js gösterir.

import { openCafe } from "./cafe.js";
import { portrait, restaurant } from "./restaurant.js";
import { sound, settingsMenu } from "./sounds.js";
import { ask, savesScreen } from "./saves.js";
import { titleScreen } from "./title.js";
import { api, BUCKETS, CUSTOMERS, h, ingredientIcon, INGREDIENTS, ratingText, saves } from "./common.js";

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
const toSaves = h("button", { type: "button", class: "to-saves", disabled: true, onclick: leaveToSaves }, "Kayıtlar ve yeni oyun");

/** Görünüm seçimi. Seçilmediyse cihazın ayarı geçerlidir. */
function themePicker() {
  const buttons = Object.entries({ light: "Açık", dark: "Koyu", system: "Cihaz" }).map(([value, name]) =>
    h("button", { type: "button", "data-theme-choice": value, onclick: () => {
      window.waffleTheme.choose(value);
      update();
    } }, name));
  function update() {
    for (const button of buttons) {
      button.setAttribute("aria-pressed", String(button.dataset.themeChoice === window.waffleTheme.choice()));
    }
  }
  update();
  return h("div", { class: "themes", role: "group", "aria-label": "Görünüm" }, h("span", {}, "Görünüm"), buttons);
}

const settings = settingsMenu([themePicker(), toSaves]);
document.querySelector(".awning").append(settings);
let catalog;
let closeScreen = () => {};
let visit = 0; // Ekran değişince artar, geç kalan işler eski ekranı geri getiremez.
let working = 0;

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const coins = (amount) => `${amount} ₺`;
const isEndless = (state) => state.mode === "endless";

function showError(error) {
  if (error?.status === 401) {
    showSaves();
  }
  notice.textContent = error?.status === 401 ? "Bu oyun sunucuda bulunamadı. Kaydı silip yeni bir oyuna başlayabilirsin." : (error?.message ?? "");
  notice.hidden = !error;
}

function show(name, ...content) {
  visit += 1;
  closeScreen();
  closeScreen = () => {};
  showError(null);
  screen.className = name;
  screen.replaceChildren(...content.filter(Boolean)); // Boş bölümler null gelir, ekrana yazılmasın.
  window.scrollTo(0, 0);
  screen.focus({ preventScroll: true });
}

function showTill(state, money = state?.money) {
  till.hidden = !state;
  if (!state) return;
  till.replaceChildren(
    h("div", { class: "rating" }, h("dt", {}, "Puan"), h("dd", {}, ratingText(state.rating))),
    h("div", {}, h("dt", {}, "Kasa"), h("dd", { class: "price" }, coins(money))),
  );
}

/** İstek sürerken düğmeyi kapatır, hatayı ekranda gösterir. */
async function busy(button, action) {
  button.disabled = true;
  working += 1;
  showError(null);
  try {
    await action();
  } catch (error) {
    showError(error);
  } finally {
    working -= 1;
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

// --- Kayıtlar ---

function showSaves() {
  showTill(null);
  show("saves", savesScreen({
    onNew: showLogin,
    onPlay: (slot, button) => busy(button, async () => {
      saves.select(slot);
      await route(await api("/state"));
    }),
  }));
}

/** Boş yer varsa yeni oyunu açar, yoksa kayıtları gösterir. */
function newGame() {
  const slot = saves.keys().indexOf(null);
  if (slot < 0) showSaves();
  else showLogin(slot);
}

async function leaveToSaves() {
  settings.open = false;
  if (working) return; // Süren alışveriş isteği başka kayda gitmesin.
  if (screen.className === "cafe" && !(await ask("Büfe açık, yine de çıkılsın mı?",
    "Sen yokken süre işlemeye devam eder ve bekleyen müşteriler ayrılır.", "Kayıtlara git"))) return;
  if (saves.keys().some(Boolean)) showSaves();
  else newGame();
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
        h("span", { class: "stars", title: "Restoran puanı" }, ratingText(row.rating)),
        h("span", {}, coins(row.total_earned)),
      ),
    ),
  );
}

/** İki modun sıralaması. Sekmeler ve seçili tablo döner. */
function rankings() {
  const rows = h("div");
  const tabs = [["classic", "5 gün"], ["endless", "Sonsuz"]].map(([mode, label]) =>
    h("button", { type: "button", "data-mode": mode, onclick: () => showRanking(mode) }, label));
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

  void showRanking("classic");
  return [h("div", { class: "board-tabs" }, tabs), rows];
}

function showLogin(slot) {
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
        if (working) return; // İki düğmeye art arda basılınca iki oyun açılmasın.
        const mode = event.submitter === endless ? "endless" : "classic";
        void busy(mode === "endless" ? endless : button, async () => {
          const nickname = input.value.trim();
          if (nickname.length < 2) throw new Error("Takma adın en az 2 harf olmalı.");
          if (saves.keys()[slot]) throw new Error("Bu kayıt yeri başka bir sekmede doldu. Kayıtlardan boş bir yer seç.");
          const created = await api("/players", { nickname, mode }, null);
          saves.add(slot, created.token);
          try {
            await startGame(created.state);
          } catch (error) {
            showSaves(); // Oyun kaydedildi, oradan devam edilebilir.
            throw error;
          }
        });
      },
    },
    h("label", { for: "nickname" }, "Takma adın"),
    h("div", { class: "field-row" }, input, button),
    h("div", { class: "endless-row" }, endless, h("span", {}, "Gün yok, malzeme sınırsız, 3 can.")),
    saves.keys().some(Boolean) ? h("button", { type: "button", class: "back", onclick: showSaves }, "Kayıtlara dön") : null,
  );
  const ranking = h("section", { class: "board" }, h("h2", {}, "Liderlik tablosu"), ...rankings());
  const preview = restaurant();
  const help = h("details", { class: "guide" }, h("summary", {}, "Nasıl oynanır?"),
    h("ol", {},
      h("li", {}, "Her gün başlamadan önce stok al. İlk alışverişte her malzemeden birer tane ekleyebilirsin."),
      h("li", {}, "Bir müşteriye dokun. Makineyi çalıştır, gösterge yeşildeyken waffle’ı al."),
      h("li", {}, "Kova boyunu seç. Sarı malzemeleri kovaya sürükle veya üzerlerine dokun."),
      h("li", {}, "Müşteri ayrılsa bile hazırlığın kalır. Kovayı istediğin müşteriye sürükle veya seçili müşteriye servis et. Çöpe at yalnızca etkin tezgâhı temizler."),
      h("li", {}, "Yüzü kızarmış aceleci müşteri az bekler. Bıyıklı, bereli gurme tek hatada bahşiş bırakmaz. İkisinin de bahşişi yüksektir."),
      h("li", {}, "Müşteriler doğru ve hızlı servise 5 yıldıza kadar verir. Restoran puanın yükselince daha çok müşteri gelir ve daha çok öder."),
      h("li", {}, "Malzemen ve paran biterse veya iki gün üst üste 3 ve altında puanla kapatırsan büfe iflas eder, oyun biter."),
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

  /** Sepetteki adetleri sıfırlar. Satın alınmış stok değişmez. */
  function resetButton(text, label, codes) {
    const button = h("button", {
      type: "button",
      class: "reset",
      "aria-label": label,
      onclick: () => {
        for (const code of codes) cart[code] = 0;
        refresh();
      },
    }, text);
    updates.push(() => { button.disabled = codes.every((code) => cart[code] === 0); });
    return button;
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
        await route(await api("/days", {}));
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
      h("p", {}, h("strong", {}, `Bugün ${state.next_customers} müşteri bekleniyor.`), " Büfe açıkken alışveriş yapılamaz, eksiklerini şimdi tamamla."),
    ),
    ratingWarning(state),
    todaysSpecials(catalog.special_customers[dayNumber]),
    h(
      "section",
      { class: "counter", "aria-label": "Malzemeler" },
      GROUPS.map(([title, codes]) => h("div", {},
        h("div", { class: "group-title" }, h("h2", {}, title), resetButton("Sıfırla", `${title}: sepeti sıfırla`, codes)),
        h("ul", {}, codes.map(ingredientRow)))),
      h("div", { class: "cart-tools" }, oneOfEach, resetButton("Hepsini sıfırla", "Bütün sepeti sıfırla", Object.keys(cart))),
    ),
    h("section", { class: "upgrades" }, h("h2", {}, "Büfeyi geliştir"), h("ul", {}, Object.entries(UPGRADES).map(upgradeRow))),
    h("div", { class: "checkout" }, summary, buy, start),
  );
  refresh();
}

/** İlk düşük puanlı günden sonra, iflastan önceki son uyarı. */
function ratingWarning(state) {
  if (!state.rating_warning) return null;
  return h("p", { class: "risk", role: "note" }, h("strong", {}, "İflas tehlikesi! "),
    `Puanın ${ratingText(state.rating)}. Sıradaki günün sonunda 3'ün üstüne çıkmazsa büfe iflas eder.`);
}

/** O gün gelecek özel müşterileri tanıtır. Oyuncu malzemeyi buna göre alabilir. */
function todaysSpecials(types = []) {
  if (!types.length) return null;
  return h("section", { class: "today", "aria-label": "Bugünün özel müşterileri" }, h("h2", {}, "Bugün gelecekler"),
    h("ul", {}, [...new Set(types)].map((type) => h("li", { class: "special" }, portrait(type),
      h("div", {}, h("strong", {}, `${types.filter((other) => other === type).length} ${CUSTOMERS[type].name.toLowerCase()} müşteri`),
        h("span", { class: "effect" }, CUSTOMERS[type].about))))));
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
  const started = visit;
  try {
    let state = await api("/state");
    while (!state.day.is_over) {
      await wait(500);
      if (started !== visit) return;
      state = await api("/state");
    }
    if (started !== visit) return;
    sound("end");
    await showDayEnd(state);
  } catch (error) {
    if (started !== visit) return;
    showError(error);
    if (error.status !== 401) {
      const retry = h("button", { type: "button", class: "primary", onclick: () => busy(retry, finishDay) }, "Tekrar dene");
      screen.replaceChildren(retry);
    }
  }
}

// --- Gün sonu ---

const RESULTS = { served: "Memnun", rejected: "Kovayı almadı", open: "Kaçtı" };

/** Günün puanı nasıl değiştirdiği: "★ 3,0 → ★ 4,0". */
const ratingChange = (state) => ratingText(state.day.opening_rating) + " → " + ratingText(state.rating);

function receipt(state) {
  const { day } = state;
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
          h("span", { class: "stars", role: "img", "aria-label": `${order.stars ?? 0} yıldız` }, "★".repeat(order.stars ?? 0)),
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
      line("Restoran puanı", ratingChange(state)),
      line("Günün kazancı", coins(total("payment") + total("tip")), "total"),
    ),
  );
}

function endlessSummary(state) {
  const { day, total_earned: score } = state;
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
      line("Bahşiş", coins(served.reduce((sum, order) => sum + order.tip, 0))),
      line("Restoran puanı", ratingChange(state)),
      line("Toplam", coins(score), "total"),
    ),
  );
}

const BANKRUPT = {
  money: "Paran ve kullanabileceğin malzemen bitti.",
  rating: "Restoran puanın iki gün üst üste 3'ün üstüne çıkamadı.",
};

function showBankrupt(state) {
  show(
    "day-end",
    receipt(state),
    h("section", { class: "after" },
      h("h1", {}, "Büfe iflas etti."),
      h("p", {}, `${BANKRUPT[state.bankrupt]} ${state.day.day_number}. günde kapattın, toplam ${coins(state.total_earned)} kazandın.`),
      h("p", {}, "Sıralamaya yalnızca beş günü tamamlayan oyunlar girer."),
      h("button", { type: "button", class: "primary", onclick: newGame }, "Yeni oyuna başla")),
  );
}

async function showDayEnd(state) {
  showTill(state);
  if (state.bankrupt) {
    showBankrupt(state);
    return;
  }
  const endless = isEndless(state);
  if (!state.game_finished) {
    const next = h(
      "button",
      { type: "button", class: "primary", onclick: () => showShop(state) },
      `${state.day.day_number + 1}. güne hazırlan`,
    );
    show(
      "day-end",
      receipt(state),
      h(
        "section",
        { class: "after" },
        h("h1", {}, "Kepenk indi."),
        h("p", {}, `Şimdiye kadar ${coins(state.total_earned)} kazandın. Geriye ${catalog.last_day - state.day.day_number} gün kaldı.`),
        ratingWarning(state),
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
      onclick: newGame,
    },
    "Yeni oyuna başla",
  );
  const finished = endless ? "Canların bitti." : "Beş günün tamamlandı.";
  const place = h("p", {}, finished);
  show(
    "day-end",
    endless ? endlessSummary(state) : receipt(state),
    h("section", { class: "after" }, h("h1", {}, `Toplam ${coins(state.total_earned)} kazandın.`), place, again, board),
  );
  try {
    const rows = await api("/leaderboard?mode=" + (endless ? "endless" : "classic"));
    const mine = rows.find((row) => row.nickname === state.nickname && row.total_earned === state.total_earned);
    place.textContent = mine ? `${finished} ${mine.rank}. sıradasın.` : `${finished} Bu kez ilk 20'ye giremedin.`;
    board.append(leaderboard(rows, mine, state.mode));
  } catch (error) {
    board.append(h("p", { class: "empty" }, error.message));
  }
}

// --- Açılış ---

/** Ücretsiz sunucu uykudan uyanana kadar bekler. */
async function waitForServer(onSlow) {
  for (let attempt = 1; ; attempt += 1) {
    try {
      if ((await fetch("/health")).ok) return;
    } catch {
      // Sunucu uyanırken bağlantı kesilebilir, aşağıda yeniden denenir.
    }
    if (attempt === 2) onSlow("Sunucu uyanıyor, bir dakika kadar sürebilir.");
    await wait(2500);
  }
}

/** Son oynanan oyun. Kayıt sunucuda yoksa null döner, kayıt ekranı durumu gösterir. */
async function lastGame() {
  if (!saves.key()) return null;
  try {
    return await api("/state");
  } catch (error) {
    if (error.status === 401) return null;
    throw error;
  }
}

async function open() {
  const title = titleScreen(rankings);
  show("title", ...title.content);
  closeScreen = title.close;
  await waitForServer(title.say);
  catalog = await api("/catalog");
  title.say("");
  toSaves.disabled = false;
  const state = await lastGame();
  // Açık günde süre sunucuda işler, oyuncu açılışta bekletilmez.
  if (state?.day && !state.day.is_over) await route(state);
  else title.ready("Oyna", leaveToSaves);
}

try {
  await open();
} catch (error) {
  showError(error);
  if (error.status !== 401) {
    screen.className = "";
    screen.replaceChildren(h("button", { type: "button", class: "primary", onclick: () => location.reload() }, "Tekrar dene"));
  }
}
