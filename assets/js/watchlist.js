const list = document.querySelector(".watch-list");

if (list) {
  const rows = Array.from(list.querySelectorAll(".watch-row"));
  const openers = new Map();

  for (const row of rows) {
    const button = row.querySelector(".watch-toggle");
    const review = row.querySelector(".watch-review");
    if (!button || !review) continue;
    const label = button.querySelector(".watch-toggle-text");
    const setOpen = (open) => {
      button.setAttribute("aria-expanded", String(open));
      label.textContent = open ? "Close review" : "Read review";
      review.hidden = !open;
    };
    openers.set(row.id, setOpen);
    button.hidden = false;
    setOpen(location.hash === `#${row.id}`);
    button.addEventListener("click", () => {
      setOpen(button.getAttribute("aria-expanded") !== "true");
    });
  }

  window.addEventListener("hashchange", () => {
    const open = openers.get(location.hash.slice(1));
    if (open) open(true);
  });

  const controls = document.querySelector(".watch-controls");
  if (controls) {
    const status = controls.querySelector(".watch-status");
    const byOrder = (a, b) => Number(a.dataset.order) - Number(b.dataset.order);
    const byRating = (a, b) => Number(b.dataset.rating) - Number(a.dataset.rating) || byOrder(a, b);
    let kind = "all";
    let sort = "order";

    const apply = () => {
      let shown = 0;
      for (const row of rows.slice().sort(sort === "rating" ? byRating : byOrder)) {
        const match = kind === "all" || row.dataset.kind === kind;
        row.hidden = !match;
        if (match) shown += 1;
        list.append(row);
      }
      status.textContent = `Showing ${shown} of ${rows.length}, ${sort === "rating" ? "by rating" : "in watch order"}`;
    };

    controls.addEventListener("click", (event) => {
      const button = event.target.closest("button[data-filter], button[data-sort]");
      if (!button) return;
      const group = button.dataset.filter ? "filter" : "sort";
      if (group === "filter") kind = button.dataset.filter;
      else sort = button.dataset.sort;
      for (const other of controls.querySelectorAll(`button[data-${group}]`)) {
        other.setAttribute("aria-pressed", String(other === button));
      }
      apply();
    });

    controls.hidden = false;
  }
}
