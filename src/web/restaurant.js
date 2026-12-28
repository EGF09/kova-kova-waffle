import { h, ingredientIcon, BUCKETS, CUSTOMERS } from "./common.js";
import { sound } from "./sounds.js";

const SKINS = ["#ffcd9e", "#aa623c", "#ffddbd", "#cc8255", "#7d4a30"];
const HAIR_COLORS = ["#61352b", "#342327", "#ad5025", "#d9a441", "#8d8791", "#7c3b5e"];
const HAIR_STYLES = ["short", "puffs", "long", "bun"];
const SHIRTS = ["#ea5560", "#ffb731", "#5076ca", "#9358af", "#2d9980", "#e07b39", "#4b8fb0", "#d86a9c"];
const ACCESSORIES = ["none", "glasses", "cap", "bow", "earrings"];
const CHEF = { skin: SKINS[0], hair: HAIR_COLORS[0], hairStyle: "short", accessory: "none", kind: "chef" };

/** Görünüş sipariş kimliğinden türetilir. Sayfa yenilense de müşteri aynı kalır. */
function lookOf(id, kind) {
  const pick = (list, at) => list[Number.parseInt(id.slice(at, at + 2), 16) % list.length];
  return {
    skin: pick(SKINS, 0), hair: pick(HAIR_COLORS, 2), hairStyle: pick(HAIR_STYLES, 4),
    shirt: pick(SHIRTS, 6),
    // Özel müşteri kendi eşyalarından tanınsın diye rastgele aksesuar almaz.
    accessory: kind === "normal" ? pick(ACCESSORIES, 24) : "none",
    kind,
  };
}

const GLASSES = '<g fill="none" stroke-width="2"><circle cx="33" cy="53" r="9"/><circle cx="57" cy="53" r="9"/><path d="M42 52h6"/></g>';
const HAIR_BACK = { long: '<path d="M14 48Q10 11 45 12T76 48v32q-31 9-62 0Z"/>' };
const HAIR_FRONT = {
  puffs: '<circle cx="18" cy="27" r="12"/><circle cx="72" cy="27" r="12"/>',
  bun: '<circle cx="45" cy="12" r="9"/>',
};
const ON_HEAD = {
  glasses: GLASSES,
  cap: '<path d="M18 36Q17 9 45 9t27 27Z" fill="#3f7fb5"/><path d="M44 36h38q-3-8-14-8" fill="#2f6594"/>',
  bow: '<path d="M64 22l-12-8v16zl12-8v16z" fill="#ef5b86"/>',
  earrings: '<g fill="#ffd45c" stroke-width="2"><circle cx="17" cy="65" r="3.500"/><circle cx="73" cy="65" r="3.500"/></g>',
  gourmet: GLASSES + '<path d="M18 30Q12 7 47 7q34 0 27 21-28-9-56 2Z" fill="#7b2f4b"/><path d="M47 7l3-5"/>',
};
// Yüzün önünde ve başın üstünde duran işaretler. Aceleci kızarır, kulaklarından buhar çıkar, gurme burma bıyıklıdır.
const SIGNS = {
  hasty: '<g class="steam" fill="#fff"><path d="M4 50q-9 3-12-4-8-1-6-9 2-7 9-5 5-7 11-1 6 6 1 11 1 6-3 8Z"/><path d="M86 50q9 3 12-4 8-1 6-9-2-7-9-5-5-7-11-1-6 6-1 11-1 6 3 8Z"/></g><path d="M25 43l12 5M65 43l-12 5" stroke-width="4"/>',
  gourmet: '<path d="M45 61q-6-5-11 0-4 3-8-1 2 8 10 7 6 0 9-4 3 4 9 4 8 1 10-7-4 4-8 1-5-5-11 0Z" fill="#492b26" stroke-width="1"/>',
};
const OUTFIT = {
  normal: '<path d="M30 82h30M35 89h20" stroke="#fff2c4" stroke-width="4"/>',
  hasty: '<path d="M41 74h8l-2 6 4 11-6 5-6-5 4-11z" fill="#c62f3b" stroke-width="2"/><path d="M9 92v-5h10v5" fill="none"/><rect x="2" y="92" width="24" height="16" rx="3" fill="#8a5530"/>',
  gourmet: '<path d="M50 82l10 13-9 2-7-13z" fill="#e8b23a"/><path d="M26 73q19 9 38 0v7q-19 9-38 0z" fill="#e8b23a"/>',
};

function person({ skin, hair, hairStyle, shirt, accessory, kind }) {
  const chef = kind === "chef";
  const sprite = h("span", { class: "sprite", "data-kind": kind, "aria-hidden": "true" });
  sprite.innerHTML = `<svg viewBox="0 0 90 120" stroke="#492b26" stroke-width="3" stroke-linejoin="round" stroke-linecap="round">
    <ellipse cx="45" cy="113" rx="31" ry="5" fill="#673819" opacity=".23" stroke="none"/>
    <g fill="#433949">
      <path class="step" d="M32 91h11v21H27q-2-6 5-8z"/>
      <path class="step other" d="M47 91h11v13q7 2 5 8H47z"/>
    </g>
    <g class="torso">
      <path d="M28 73Q13 83 17 94q9 6 14-9M62 73q15 10 11 21-9 6-14-9" fill="${skin}"/>
      <path d="M25 97q-2-31 20-31t20 31Z" fill="${chef ? "#fff9e9" : shirt}"/>
      ${chef ? OUTFIT.normal : OUTFIT[kind]}
      ${chef ? '<path fill="#d4313e" d="M31 97V81h28v16zM33 70l12 9 12-9z"/>' : ""}
      <g fill="${hair}">${HAIR_BACK[hairStyle] ?? ""}</g>
      <g class="face" fill="${skin}">
        <circle cx="17" cy="54" r="7"/><circle cx="73" cy="54" r="7"/>
        <rect x="17" y="21" width="56" height="53" rx="24"/>
      </g>
      <path fill="${hair}" d="M17 53Q4 16 44 15Q83 12 73 53L62 35Q56 44 33 43l5-7Q24 46 17 53Z"/>
      <g fill="${hair}">${HAIR_FRONT[hairStyle] ?? ""}</g>
      <path d="M33 51v4m24-4v4" stroke-width="5"/>
      <path class="mouth" d="M40 62q5 5 10 0" fill="none"/>
      <path d="M23 60h5m34 0h5" stroke="#ec8364" stroke-width="4"/>
      ${ON_HEAD[accessory] ?? ""}${ON_HEAD[kind] ?? ""}${SIGNS[kind] ?? ""}
      ${chef ? '<path fill="#fffdf4" d="M20 34v-9C3 13 24 1 34 10Q46-4 57 10C77 1 85 22 70 26v8Z"/><path d="M23 27h44" stroke="#decbbb"/>' : ""}
    </g></svg>`;
  return sprite;
}

/** Alışveriş ekranında özel müşteriyi önceden tanıtan resim. */
export const portrait = kind => person({ ...lookOf("0100000100".padEnd(26, "0"), kind) });

function speech(ticket) {
  const recipe = h("span", { class:"bubble", "aria-hidden":"true" },
    h("strong", {}, [CUSTOMERS[ticket.order.customer_type]?.name, BUCKETS[ticket.order.bucket_size].split(" ")[0]].filter(Boolean).join(" · ")),
    h("span", {}, ticket.order.ingredients.map(ingredientIcon)));
  return recipe;
}

const GOODBYE = { served: "Harika!", rejected: "Yanlış sipariş…" };

/** Ayrılan müşterinin son sözünü ve yüzünü gösterir. */
function sayGoodbye(guest, { status, stars }) {
  const accepted = status === "served";
  guest.disabled = true;
  guest.classList.add("leaving", "walking");
  guest.dataset.mood = status;
  guest.setAttribute("aria-hidden", "true");
  guest.querySelector("b").textContent = accepted ? "♥" : "!";
  guest.querySelector(".bubble").replaceChildren(GOODBYE[status] ?? "Çok bekledim!",
    h("span", { class: "stars" }, "★".repeat(stars ?? 0)));
  if (!accepted) guest.querySelector(".mouth").setAttribute("d", "M40 65q5-6 10 0");
}

export function restaurant(onCook) {
  const chef = h("div", { class: "chef", "aria-hidden": "true" }, person(CHEF));
  const room = h("div", { class: "restaurant", "aria-label": "Waffle restoranı" }, chef);
  for (const [index, id] of [[1, "01010001"], [2, "02020202"]]) {
    room.append(h("div", { class:"promenade walk-" + index, "aria-hidden":"true" },
      h("div", { class:"walker walking" }, person(lookOf(id.padEnd(26, "0"), "normal")))));
  }
  const machine = h("button", { type:"button", class:"counter-iron", disabled:true,
    "aria-label":"Tezgâhtaki waffle makinesi", onclick: () => onCook?.() });
  if (onCook) room.append(machine);
  const guests = new Map();
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let stopWalking;

  function move(station, position) {
    chef.dataset.station = station;
    const target = position ?? { oven: 22, pantry: 51, till: 68 }[station];
    if (chef.style.left === target + "%") return;
    chef.style.left = target + "%";
    chef.classList.add("walking");
    clearTimeout(stopWalking);
    stopWalking = setTimeout(() => chef.classList.remove("walking"), 450);
  }

  function update(active, selected) {
    for (const [ticket, guest] of guests) {
      if (active.includes(ticket)) continue;
      guests.delete(ticket);
      sayGoodbye(guest, ticket.order);
      if (reduced.matches) guest.remove();
      else guest.addEventListener("animationend", event => {
        if (event.animationName === "exit-cafe") guest.remove();
      });
    }
    active.forEach((ticket, slot) => {
      let guest = guests.get(ticket);
      if (!guest) {
        const number = ticket.index + 1;
        const type = ticket.order.customer_type;
        const kind = CUSTOMERS[type];
        guest = h("button", {
          class: "visitor walking", type: "button",
          "aria-label": number + ". müşteriyi seç" + (kind ? " (" + kind.name + ")" : ""), onclick: () => ticket.card.click(),
        }, person(lookOf(ticket.order.id, type)), h("b", {}, "#" + number), speech(ticket));
        guest.dataset.ticket = ticket.index;
        guest.dataset.kind = type;
        sound("door");
        guests.set(ticket, guest);
        guest.addEventListener("animationend", event => {
          if (event.animationName === "enter-cafe") guest.classList.remove("walking");
        });
        room.append(guest);
      }
      guest.style.setProperty("--spot", [24, 48, 72][slot] + "%");
      const angry = ticket.patience.value < .25;
      if (guest.classList.contains("angry") !== angry) {
        guest.classList.toggle("angry", angry);
        guest.querySelector(".mouth").setAttribute("d", angry ? "M40 65q5-6 10 0" : "M40 62q5 5 10 0");
      }
      guest.setAttribute("aria-pressed", String(ticket === selected));
    });
    if (chef.dataset.station === "guest" && selected) approach(selected);
  }

  function approach(ticket) {
    const guest = guests.get(ticket);
    if (guest) move("guest", Number.parseFloat(guest.style.getPropertyValue("--spot")));
  }
  return { room, move, approach, update, machine, close: () => clearTimeout(stopWalking) };
}
