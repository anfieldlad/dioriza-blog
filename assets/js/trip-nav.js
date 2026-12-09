const nav = document.querySelector(".trip-day-index");
if (nav && "IntersectionObserver" in window) {
  const links = new Map();
  for (const a of nav.querySelectorAll('a[href^="#"]')) {
    const target = document.getElementById(decodeURIComponent(a.hash.slice(1)));
    if (target) links.set(target, a);
  }
  // The index lists days first and other sections after, but "Costs" and
  // "Details" sit above Day 0 in the body, so walk headings in page order.
  const headings = [...links.keys()].sort((a, b) =>
    a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1);
  const mark = () => {
    const line = window.innerHeight * 0.35;
    let current = null;
    for (const heading of headings) {
      if (heading.getBoundingClientRect().top <= line) current = heading;
      else break;
    }
    for (const [heading, a] of links) {
      if (heading === current) a.setAttribute("aria-current", "location");
      else a.removeAttribute("aria-current");
    }
  };
  const io = new IntersectionObserver(mark, { rootMargin: "0px 0px -65% 0px" });
  for (const heading of headings) io.observe(heading);
  window.addEventListener("scroll", mark, { passive: true });
  mark();
}
