// Aynı bırakma kuralları fare, kalem ve dokunmatik ekranlarda çalışır.
export function enableDrag(source, selector, drop) {
  let drag;
  let moved = false;
  source.classList.add("carry");
  source.addEventListener("dragstart", event => event.preventDefault());
  source.addEventListener("pointerdown", event => {
    if (!event.isPrimary || event.button !== 0) return;
    moved = false;
    drag = { x: event.clientX, y: event.clientY };
    source.setPointerCapture(event.pointerId);
  });
  source.addEventListener("pointermove", event => {
    if (!drag || !event.isPrimary) return;
    const { clientX: x, clientY: y } = event;
    if (!moved && Math.hypot(x - drag.x, y - drag.y) < 6) return;
    if (!moved) {
      moved = true;
      drag.copy = source.cloneNode(true);
      drag.copy.classList.add("carried");
      drag.copy.setAttribute("aria-hidden", "true");
      drag.copy.inert = true;
      document.body.append(drag.copy);
      document.body.classList.add("delivering");
    }
    drag.copy.style.left = x + "px";
    drag.copy.style.top = y + "px";
    drag.target?.classList.remove("drop-here");
    drag.target = document.elementFromPoint(x, y)?.closest(selector);
    drag.target?.classList.add("drop-here");
    if (y < 50 || y > innerHeight - 50) window.scrollBy(0, y < 50 ? -30 : 30);
  });
  function cleanup() {
    drag?.copy?.remove();
    drag?.target?.classList.remove("drop-here");
    document.body.classList.remove("delivering");
    drag = null;
  }
  source.addEventListener("lostpointercapture", cleanup);
  source.addEventListener("pointercancel", cleanup);
  source.addEventListener("pointerup", event => {
    if (!drag || !event.isPrimary) return;
    const target = document.elementFromPoint(event.clientX, event.clientY)?.closest(selector);
    cleanup();
    if (moved && target) drop(target);
  });
  source.addEventListener("click", event => {
    if (moved && event.detail) event.stopImmediatePropagation();
    moved = false;
  }, true);
  return cleanup;
}
