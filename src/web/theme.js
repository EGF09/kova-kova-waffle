// Açık ve koyu görünüm. Sayfa çizilmeden çalışır, koyu temada ekran önce beyaz yanıp sönmez.
(() => {
  const KEY = "waffle-theme";
  const system = matchMedia("(prefers-color-scheme: dark)");
  const choice = () => localStorage.getItem(KEY) ?? "system";

  function apply() {
    const dark = choice() === "dark" || (choice() === "system" && system.matches);
    document.documentElement.dataset.theme = dark ? "dark" : "light";
  }

  system.addEventListener("change", apply);
  apply();
  window.waffleTheme = {
    choice,
    choose(value) {
      localStorage.setItem(KEY, value);
      apply();
    },
  };
})();
