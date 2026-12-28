// Bütün ekranların ortak parçaları: API istekleri, sunucu saati, adlar ve çizimler.

const SAVES_KEY = "waffle-saves";
const OLD_KEY = "waffle-token"; // Tek kayıtlı sürümden kalan oyun 1. yere geçer.
let clockOffset = 0;

export class ApiError extends Error {
  constructor(status, code, message) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

function readSaves() {
  try {
    const { last, keys } = JSON.parse(localStorage.getItem(SAVES_KEY));
    return { last: keys[last] ? last : 0, keys: [0, 1, 2].map((slot) => keys[slot] ?? null) };
  } catch {
    return { last: 0, keys: [localStorage.getItem(OLD_KEY), null, null] };
  }
}

function changeSaves(change) {
  const data = readSaves();
  change(data);
  localStorage.setItem(SAVES_KEY, JSON.stringify(data));
  localStorage.removeItem(OLD_KEY);
}

// Her sekme kendi oyununu hatırlar, başka sekmede kayıt değişse de bu oyun karışmaz.
let current = readSaves().last;

/** Üç kayıt yeri. Oyunlar sunucuda durur, burada yalnızca anahtarları saklanır. */
export const saves = {
  keys: () => readSaves().keys,
  key: () => readSaves().keys[current],
  select(slot) {
    current = slot;
    changeSaves((data) => { data.last = slot; });
  },
  add(slot, key) {
    changeSaves((data) => { data.keys[slot] = key; });
    saves.select(slot);
  },
  remove: (slot) => changeSaves((data) => { data.keys[slot] = null; }),
};

/** Sunucunun şu anki saati (ms). Oyuncunun saati yanlış olabilir, süreler bununla hesaplanır. */
export const now = () => Date.now() + clockOffset;

/** Başarısız istekte sunucunun Türkçe mesajını taşıyan ApiError fırlatır. */
export async function api(path, body, key = saves.key()) {
  const headers = {};
  if (key) headers.Authorization = `Bearer ${key}`;
  if (body) headers["Content-Type"] = "application/json";
  const sentAt = Date.now();
  let response;
  let data;
  try {
    response = await fetch(`/api${path}`, {
      method: body ? "POST" : "GET",
      headers,
      body: body && JSON.stringify(body),
    });
    data = await response.json();
  } catch {
    throw new ApiError(0, "NO_CONNECTION", "Kafeye ulaşılamadı. Bağlantınızı kontrol edip tekrar deneyin.");
  }
  if (!response.ok) throw new ApiError(response.status, data.code, data.message);
  const serverTime = data.server_time ?? data.state?.server_time;
  if (serverTime) clockOffset = Date.parse(serverTime) - (sentAt + Date.now()) / 2;
  return data;
}

/** h("p", { class: "x" }, "metin") biçiminde öğe kurar. Metinler HTML olarak yorumlanmaz. */
export function h(tag, props = {}, ...children) {
  const element = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key.startsWith("on")) element.addEventListener(key.slice(2), value);
    else if (typeof value === "boolean") element.toggleAttribute(key, value);
    else element.setAttribute(key, value);
  }
  element.append(...children.flat().filter((child) => child !== null && child !== undefined));
  return element;
}

export const BUCKETS = { small: "Küçük kova", medium: "Orta kova", large: "Büyük kova" };

/** Özel müşterilerin sipariş kartındaki adı ve ipucu. */
export const CUSTOMERS = {
  normal: null,
  hasty: { name: "Aceleci", hint: "sabrı az, bahşişi yüksek", about: "Az bekler, küçük kova ister. Hızlı servise iki kat bahşiş verir." },
  gourmet: { name: "Gurme", hint: "hatasız kovaya yüksek bahşiş", about: "Büyük kova, bitter çikolata ve Antep fıstığı ister. Tek hatada bahşiş yok, hatasızda iki kat." },
};

/** 3.5 → "★ 3,5". Puan sisteminden önceki oyunlarda puan yoktur. */
export const ratingText = (rating) => rating === null ? "—" : "★ " + rating.toFixed(1).replace(".", ",");

export const INGREDIENTS = {
  milk_chocolate: "Sütlü çikolata",
  white_chocolate: "Beyaz çikolata",
  dark_chocolate: "Bitter çikolata",
  strawberry: "Çilek",
  banana: "Muz",
  kiwi: "Kivi",
  blueberry: "Yaban mersini",
  pistachio: "Antep fıstığı",
  hazelnut: "Fındık",
  sprinkles: "Renkli şeker",
};

const sauce = (color, shine) =>
  `<path d="M4 9q12-7 24 0v9q0 4-3 4t-3-4v-1q0-3-2-3t-2 3v7q0 4-3 4t-3-4v-8q0-3-2-3t-2 3v1q0 3-2 3t-2-3z" fill="${color}" stroke="#3a1d14" stroke-width="1.5"/><path d="M9 10q6-3 11-2" stroke="${shine}" stroke-width="2" fill="none" stroke-linecap="round"/>`;

const DRAWINGS = {
  milk_chocolate: sauce("#8a4b2a", "#c98a5f"),
  white_chocolate: sauce("#fff3d6", "#ffffff"),
  dark_chocolate: sauce("#4a2418", "#8a5a48"),
  strawberry:
    '<path d="M16 29C8 24 5 17 7 12q9-5 18 0c2 5-1 12-9 17z" fill="#d9283f"/><path d="M9 11l4-5 3 3 3-3 4 5-7 2z" fill="#4f8a3a"/><path d="M12 17v1M20 17v1M16 15v1M14 22v1M18 22v1" stroke="#ffe08a" stroke-width="2" stroke-linecap="round"/>',
  banana:
    '<path d="M6 7q2 13 20 14l1 3Q8 29 3 9z" fill="#f5c93b" stroke="#a87b12" stroke-width="1.5" stroke-linejoin="round"/><path d="M3 9l3-2-1-3-2 1z" fill="#5a3a1a"/>',
  kiwi: '<circle cx="16" cy="16" r="12" fill="#7a5a34"/><circle cx="16" cy="16" r="10" fill="#8cc047"/><circle cx="16" cy="16" r="3.5" fill="#f1f5d0"/><path d="M16 9v2M16 21v2M9 16h2M21 16h2M11 11l1.500 1.500M19.500 19.500L21 21M21 11l-1.500 1.500M12.500 19.500L11 21" stroke="#2c2a18" stroke-width="2" stroke-linecap="round"/>',
  blueberry:
    '<circle cx="11" cy="19" r="8" fill="#3f4f9c"/><circle cx="21" cy="14" r="8" fill="#5567b8"/><path d="M18 11l3 2 3-2-1 3 1 3-3-1-3 1 1-3z" fill="#273268"/>',
  pistachio:
    '<path d="M16 4C6 8 5 22 16 28 27 22 26 8 16 4z" fill="#e2c391" stroke="#8d6a38" stroke-width="1.500"/><path d="M16 7c-5 5-5 14 0 19 5-5 5-14 0-19z" fill="#8fae3c"/>',
  hazelnut:
    '<path d="M5 15q11-13 22 0-1 11-11 14Q6 26 5 15z" fill="#b06f35"/><path d="M5 15q11-13 22 0-11 4-22 0z" fill="#dcb880"/>',
  sprinkles:
    '<g stroke-width="4" stroke-linecap="round"><path d="M6 8l5 3" stroke="#d9283f"/><path d="M20 6l-2 5" stroke="#2b7fa8"/><path d="M27 13l-5 3" stroke="#e39a12"/><path d="M8 19l6-2" stroke="#4f8a3a"/><path d="M18 21l5 4" stroke="#d9283f"/><path d="M8 27l5-1" stroke="#7a4bb0"/></g>',
};

/** Malzemenin çizimi. Yanında adı yazdığı için ekran okuyucudan gizlenir. */
export function ingredientIcon(code) {
  const icon = h("span", { class: "ingredient-icon", "aria-hidden": "true" });
  icon.innerHTML = `<svg viewBox="0 0 32 32">${DRAWINGS[code]}</svg>`;
  return icon;
}
