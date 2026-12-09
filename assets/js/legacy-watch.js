function ratingOf(entry) {
  const el = entry.querySelector(".watch-rating");
  const m = el ? el.textContent.match(/([0-9.]+)/) : null;
  return m ? parseFloat(m[1]) : -Infinity;
}

document.querySelectorAll(".watch-rating").forEach((el) => {
  const m = el.textContent.match(/([0-9.]+)/);
  if (m) el.textContent = m[1];
});

document.querySelectorAll(".review-section").forEach((section) => {
  const grid = section.querySelector(".review-grid");
  const entries = grid ? Array.from(grid.querySelectorAll(".watch-entry")) : [];
  const ratings = entries.map(ratingOf).filter((r) => r > -Infinity);
  if (!ratings.length) return;

  const stats = document.createElement("div");
  stats.className = "review-section-stats";
  const addStat = (value, label) => {
    const item = document.createElement("span");
    item.className = "review-stat";
    const val = document.createElement("span");
    val.className = "review-stat-value";
    val.textContent = value;
    item.append(val, ` ${label}`);
    stats.append(item);
  };
  addStat(ratings.length, ratings.length === 1 ? "title" : "titles");
  if (ratings.length > 1) {
    addStat((ratings.reduce((a, b) => a + b, 0) / ratings.length).toFixed(1), "avg");
    addStat(Math.max(...ratings), "highest");

    const original = entries.slice();
    const byRating = entries.slice().sort((a, b) => ratingOf(b) - ratingOf(a));
    const sort = document.createElement("div");
    sort.className = "review-sort";
    sort.setAttribute("role", "group");
    sort.setAttribute("aria-label", "Sort entries");
    let current = "recent";
    const makeBtn = (mode, label) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "review-sort-btn";
      btn.textContent = label;
      btn.setAttribute("aria-pressed", String(mode === current));
      btn.addEventListener("click", () => {
        if (current === mode) return;
        current = mode;
        (mode === "rating" ? byRating : original).forEach((e) => grid.appendChild(e));
        sort.querySelectorAll(".review-sort-btn").forEach((b) => b.setAttribute("aria-pressed", String(b === btn)));
      });
      return btn;
    };
    sort.append(makeBtn("recent", "Recent"), makeBtn("rating", "Rating"));
    stats.append(sort);
  }

  const head = section.querySelector(".review-section-head");
  head.after(stats);
});

document.querySelectorAll(".watch-entry-featured").forEach((entry, i) => {
  const meta = entry.querySelector(".watch-meta");
  const review = entry.querySelector(".watch-review");
  if (!meta || !review) return;
  review.id = review.id || `review-${i + 1}`;
  review.hidden = true;
  const toggle = document.createElement("button");
  toggle.type = "button";
  toggle.className = "watch-toggle";
  toggle.setAttribute("aria-expanded", "false");
  toggle.setAttribute("aria-controls", review.id);
  toggle.textContent = "Read review";
  meta.append(toggle);
  toggle.addEventListener("click", () => {
    const open = toggle.getAttribute("aria-expanded") !== "true";
    toggle.setAttribute("aria-expanded", String(open));
    toggle.textContent = open ? "Hide review" : "Read review";
    review.hidden = !open;
    entry.classList.toggle("is-open", open);
  });
});
