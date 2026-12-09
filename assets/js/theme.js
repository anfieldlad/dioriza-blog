const root = document.documentElement;
const KEY = "theme-preference";

function isNight() {
  return root.getAttribute("data-theme") === "night";
}

function render() {
  document.querySelectorAll("[data-theme-toggle]").forEach((btn) => {
    btn.setAttribute("aria-pressed", String(isNight()));
  });
}

document.querySelectorAll("[data-theme-toggle]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const next = isNight() ? "day" : "night";
    root.setAttribute("data-theme", next);
    try { localStorage.setItem(KEY, next); } catch (e) { /* storage blocked: theme still applies for this page */ }
    render();
  });
});

render();
