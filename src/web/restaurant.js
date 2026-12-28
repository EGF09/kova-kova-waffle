import { h, ingredientIcon, BUCKETS } from "./common.js";
import { sound } from "./sounds.js";

const styles = [
  ["#ffcd9e", "#61352b", "#ea5560"],
  ["#aa623c", "#342327", "#ffb731"],
  ["#ffddbd", "#ad5025", "#5076ca"],
  ["#cc8255", "#3c232b", "#9358af"],
  ["#fed1a0", "#51362a", "#2d9980"],
];

function person(index, chef = false) {
  const [skin, hair, shirt] = styles[index % styles.length];
  const sprite = h("span", { class: "sprite", "aria-hidden": "true" });
  sprite.innerHTML = `<svg viewBox="0 0 90 120" stroke="#492b26" stroke-width="3" stroke-linejoin="round" stroke-linecap="round">
    <ellipse cx="45" cy="113" rx="31" ry="5" fill="#673819" opacity=".23" stroke="none"/>
    <g fill="#433949">
      <path class="step" d="M32 91h11v21H27q-2-6 5-8z"/>
      <path class="step other" d="M47 91h11v13q7 2 5 8H47z"/>
    </g>
    <g class="torso">
      <path d="M28 73Q13 83 17 94q9 6 14-9M62 73q15 10 11 21-9 6-14-9" fill="${skin}"/>
      <path d="M25 97q-2-31 20-31t20 31Z" fill="${chef ? "#fff9e9" : shirt}"/>
      <path d="M30 82h30M35 89h20" stroke="#fff2c4" stroke-width="4"/>
      ${chef ? '<path fill="#d4313e" d="M31 97V81h28v16zM33 70l12 9 12-9z"/>' : ""}
      <g fill="${skin}">
        <circle cx="17" cy="54" r="7"/><circle cx="73" cy="54" r="7"/>
        <rect x="17" y="21" width="56" height="53" rx="24"/>
      </g>
      <path fill="${hair}" d="M17 53Q4 16 44 15Q83 12 73 53L62 35Q56 44 33 43l5-7Q24 46 17 53Z"/>
      ${!chef && index % 3 === 0 ? '<g fill="'+hair+'"><circle cx="18" cy="27" r="12"/><circle cx="72" cy="27" r="12"/></g>' : ""}
      <path d="M33 51v4m24-4v4" stroke-width="5"/>
      <path class="mouth" d="M40 62q5 5 10 0" fill="none"/>
      <path d="M23 60h5m34 0h5" stroke="#ec8364" stroke-width="4"/>
      ${!chef && index % 3 === 1 ? '<g fill="none" stroke-width="2"><circle cx="33" cy="53" r="9"/><circle cx="57" cy="53" r="9"/><path d="M42 52h6"/></g>' : ""}
      ${chef ? '<path fill="#fffdf4" d="M20 34v-9C3 13 24 1 34 10Q46-4 57 10C77 1 85 22 70 26v8Z"/><path d="M23 27h44" stroke="#decbbb"/>' : ""}
    </g></svg>`;
  return sprite;
}

function speech(ticket) {
  const recipe = h("span", { class:"bubble", "aria-hidden":"true" },
    h("strong", {}, BUCKETS[ticket.order.bucket_size].split(" ")[0]),
    h("span", {}, ticket.order.ingredients.map(ingredientIcon)));
  return recipe;
}

const GOODBYE = { served: "Harika!", rejected: "Yanlış sipariş…" };

/** Ayrılan müşterinin son sözünü ve yüzünü gösterir. */
function sayGoodbye(guest, status) {
  const accepted = status === "served";
  guest.disabled = true;
  guest.classList.add("leaving", "walking");
  guest.dataset.mood = status;
  guest.setAttribute("aria-hidden", "true");
  guest.querySelector("b").textContent = accepted ? "♥" : "!";
  guest.querySelector(".bubble").textContent = GOODBYE[status] ?? "Çok bekledim!";
  if (!accepted) guest.querySelector(".mouth").setAttribute("d", "M40 65q5-6 10 0");
}

export function restaurant(onCook) {
  const chef = h("div", { class: "chef", "aria-hidden": "true" }, person(0, true));
  const room = h("div", { class: "restaurant", "aria-label": "Waffle restoranı" }, chef);
  for (const index of [1, 2]) {
    room.append(h("div", { class:"promenade walk-" + index, "aria-hidden":"true" },
      h("div", { class:"walker walking" }, person(index))));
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
      sayGoodbye(guest, ticket.order.status);
      if (reduced.matches) guest.remove();
      else guest.addEventListener("animationend", event => {
        if (event.animationName === "exit-cafe") guest.remove();
      });
    }
    active.forEach((ticket, slot) => {
      let guest = guests.get(ticket);
      if (!guest) {
        const number = ticket.index + 1;
        guest = h("button", {
          class: "visitor walking", type: "button",
          "aria-label": number + ". müşteriyi seç", onclick: () => ticket.card.click(),
        }, person(ticket.index), h("b", {}, "#" + number), speech(ticket));
        guest.dataset.ticket = ticket.index;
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
