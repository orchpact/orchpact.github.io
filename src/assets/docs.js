(function (root) {
  "use strict";
  function rankDocuments(documents, query) {
    const terms = String(query)
      .trim()
      .toLocaleLowerCase()
      .split(/\s+/)
      .filter(Boolean);
    if (!terms.length) return [];
    return documents
      .flatMap((doc) => {
        const title = doc.title.toLocaleLowerCase(),
          text = doc.text.toLocaleLowerCase();
        if (!terms.every((term) => title.includes(term) || text.includes(term)))
          return [];
        const score = terms.reduce(
          (sum, term) =>
            sum +
            (title.includes(term) ? 8 : 0) +
            Math.min(5, text.split(term).length - 1),
          0,
        );
        return [{ doc, score }];
      })
      .sort(
        (a, b) => b.score - a.score || a.doc.title.localeCompare(b.doc.title),
      )
      .slice(0, 12)
      .map((row) => row.doc);
  }
  if (typeof module === "object" && module.exports) {
    module.exports = { rankDocuments };
    return;
  }
  root.OrchpactDocs = { rankDocuments };
  const doc = root.document;
  const panes = [...doc.querySelectorAll(".mobile-controls details")];
  for (const pane of panes)
    pane.addEventListener("toggle", () => {
      if (pane.open)
        for (const other of panes) if (other !== pane) other.open = false;
    });
  const current = doc.querySelector('.docs-sidebar [aria-current="page"]');
  if (current) {
    const sidebar = current.closest("aside");
    if (current.offsetTop + current.offsetHeight > sidebar.clientHeight)
      sidebar.scrollTop = current.offsetTop - sidebar.clientHeight / 3;
  }
  const sections = [...doc.querySelectorAll(".prose :is(h2,h3)[id]")];
  const links = [...doc.querySelectorAll(".toc a")];
  function markSection(id) {
    for (const link of links) {
      if (decodeURIComponent(link.hash.slice(1)) === id)
        link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    }
  }
  function markVisibleSection() {
    let active = "";
    for (const section of sections) {
      if (section.getBoundingClientRect().top > 132) break;
      active = section.id;
    }
    markSection(active);
  }
  let scheduled = false;
  root.addEventListener(
    "scroll",
    () => {
      if (scheduled) return;
      scheduled = true;
      root.requestAnimationFrame(() => {
        scheduled = false;
        markVisibleSection();
      });
    },
    { passive: true },
  );
  markVisibleSection();
  doc.querySelector(".mobile-toc")?.addEventListener("click", (event) => {
    if (
      !event.target.closest(".toc a") ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey
    )
      return;
    event.currentTarget.open = false;
    event.currentTarget.querySelector("summary").focus({ preventScroll: true });
  });
  for (const pre of doc.querySelectorAll(".prose pre")) {
    const code = pre.querySelector("code");
    if (!code) continue;
    const button = doc.createElement("button");
    button.className = "code-copy";
    button.type = "button";
    button.textContent = "复制代码";
    button.setAttribute("aria-label", "复制此代码块");
    pre.before(button);
    const wrapper = doc.createElement("div");
    wrapper.className = "doc-code";
    button.before(wrapper);
    wrapper.append(button, pre);
    button.addEventListener("click", async () => {
      try {
        await root.navigator.clipboard.writeText(code.textContent);
        button.textContent = "已复制";
      } catch {
        const range = doc.createRange();
        range.selectNodeContents(code);
        const selection = root.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        button.textContent = "已选中，请手动复制";
      }
      root.setTimeout(() => {
        if (button.isConnected) button.textContent = "复制代码";
      }, 1900);
    });
  }
})(globalThis);
