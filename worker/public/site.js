// Shared by index.html and kreis.html: district data and colours, and the language switch.

// ---- District polygons ---------------------------------------------------------
// /kreise.geojson, fetched once per page.
const Kreise = (() => {
  let data = null;
  const load = () => data || (data = fetch("/kreise.geojson").then((r) => {
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.json();
  }));
  return { load };
})();

// Paint the page in a district's colour (buttons, headings, rules).
function useKreisColour(n) {
  const root = document.documentElement.style;
  if (n) {
    root.setProperty("--kc", `var(--k${n})`);
    root.setProperty("--kc-on", `var(--k${n}-on)`);
  } else {
    root.removeProperty("--kc");
    root.removeProperty("--kc-on");
  }
}

// ---- Language switching ----------------------------------------------------------
// Pages: "/" + "/kreis" (German) and "/en/" + "/en/kreis" (English), each with its own
// canonical URL for search engines.
function initLanguage() {
  const pageLang = document.documentElement.lang;
  const other = pageLang === "en" ? "de" : "en";
  const links = Object.fromEntries(
    [...document.querySelectorAll(".lang a")].map((a) => [a.dataset.lang, a]),
  );
  const save = (l) => { try { localStorage.setItem("lang", l); } catch {} };
  const saved = (() => { try { return localStorage.getItem("lang"); } catch { return null; } })();
  const go = (l) => location.replace(links[l].pathname + location.hash);

  // Old ?lang= links and an explicit earlier choice go to the right page.
  const asked = new URLSearchParams(location.search).get("lang");
  if (asked === other) { save(other); go(other); return; }
  if (!asked && saved === other) { go(other); return; }

  for (const [l, a] of Object.entries(links)) {
    a.addEventListener("click", () => {
      save(l);
      a.href = a.pathname + location.hash;  // keep #kreis-N
    });
  }

  // First visit with a browser in the other language: offer it, don't switch by itself.
  if (saved) return;
  const prefs = navigator.languages && navigator.languages.length
    ? navigator.languages : [navigator.language || ""];
  const preferred = prefs.map((l) => l.slice(0, 2).toLowerCase()).find((l) => l === "de" || l === "en");
  if (preferred !== other) return;
  const hint = document.getElementById("lang-hint");
  const text = other === "en"
    ? ["This page is also available in English.", "Switch to English", "Stay in German"]
    : ["Diese Seite gibt es auch auf Deutsch.", "Auf Deutsch wechseln", "Auf Englisch bleiben"];
  const span = Object.assign(document.createElement("span"), { textContent: text[0], lang: other });
  const link = Object.assign(document.createElement("a"), {
    href: links[other].pathname + location.hash, textContent: text[1], lang: other,
  });
  link.addEventListener("click", () => save(other));
  const close = Object.assign(document.createElement("button"), {
    type: "button", textContent: "✕", title: text[2], lang: other,
  });
  close.setAttribute("aria-label", text[2]);
  close.addEventListener("click", () => { save(pageLang); hint.hidden = true; });
  hint.append(span, link, close);
  hint.hidden = false;
}
