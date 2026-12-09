const nav = document.querySelector(".trip-day-index");
if (nav && "IntersectionObserver" in window) {
  const links = new Map();
  for (const a of nav.querySelectorAll('a[href^="#"]')) {
    const target = document.getElementById(decodeURIComponent(a.hash.slice(1)));
    if (target) links.set(target, a);
  }
  const visible = new Set();
  const mark = () => {
    let current = null;
    for (const heading of links.keys()) {
      if (heading.getBoundingClientRect().top <= window.innerHeight * 0.35) current = heading;
    }
    for (const [heading, a] of links) {
      if (heading === current) a.setAttribute("aria-current", "location");
      else a.removeAttribute("aria-current");
    }
  };
  const io = new IntersectionObserver((entries) => {
    for (const e of entries) e.isIntersecting ? visible.add(e.target) : visible.delete(e.target);
    mark();
  }, { rootMargin: "0px 0px -65% 0px" });
  for (const heading of links.keys()) io.observe(heading);
  window.addEventListener("scroll", mark, { passive: true });
  mark();
}
