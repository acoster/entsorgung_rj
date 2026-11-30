// Shared by index.html and kreis.html: the district map and the language switch.

// ---- District map --------------------------------------------------------------
// Draws /kreise.geojson as an SVG, each Kreis in its colour from the city's map.
//   const map = await KreiseMap.draw(element, { onPick: (n) => …, waterLabels: […] });
//   map.select(3); map.pin([lon, lat]);
const KreiseMap = (() => {
  const SVG = "http://www.w3.org/2000/svg";
  const LAT0 = 47.23;
  const KX = Math.cos(LAT0 * Math.PI / 180);
  const SCALE = 10000;  // degrees → SVG units (≈ 1 unit per 11 m)
  let data = null;

  const load = () => data || (data = fetch("/kreise.geojson").then((r) => {
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.json();
  }));
  const polygonsOf = (g) =>
    g.type === "Polygon" ? [g.coordinates] : g.type === "MultiPolygon" ? g.coordinates : [];
  const el = (name, attrs = {}) => {
    const node = document.createElementNS(SVG, name);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
    return node;
  };

  // Where to put a district's number: the point of its largest part that is farthest
  // from any edge (a coarse grid search is plenty for eight districts).
  function labelPoint(rings) {
    const outer = rings[0];
    const xs = outer.map((p) => p[0]), ys = outer.map((p) => p[1]);
    const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
    const inside = ([x, y]) => rings.reduce((acc, ring, r) => {
      let hit = false;
      for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
        const [xi, yi] = ring[i], [xj, yj] = ring[j];
        if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) hit = !hit;
      }
      return r === 0 ? hit : acc && !hit;
    }, false);
    const edgeDist = ([x, y]) => {
      let best = Infinity;
      for (const ring of rings) {
        for (let i = 1; i < ring.length; i++) {
          const [ax, ay] = ring[i - 1], [bx, by] = ring[i];
          const dx = bx - ax, dy = by - ay, len2 = dx * dx + dy * dy;
          const t = len2 ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / len2)) : 0;
          best = Math.min(best, Math.hypot(x - ax - t * dx, y - ay - t * dy));
        }
      }
      return best;
    };
    let best = null, bestD = -1;
    const N = 40;
    for (let i = 0; i <= N; i++) for (let j = 0; j <= N; j++) {
      const p = [x0 + (x1 - x0) * i / N, y0 + (y1 - y0) * j / N];
      if (!inside(p)) continue;
      const d = edgeDist(p);
      if (d > bestD) { bestD = d; best = p; }
    }
    return { point: best || [(x0 + x1) / 2, (y0 + y1) / 2], room: bestD };
  }

  async function draw(container, { onPick = null, waterLabels = [] } = {}) {
    const fc = await load();
    const project = ([lon, lat]) => [lon * KX * SCALE, -lat * SCALE];
    const parts = fc.features.map((f) => ({
      n: f.properties.kreis,
      polys: polygonsOf(f.geometry).map((rings) => rings.map((ring) => ring.map(project))),
    }));
    const all = parts.flatMap((p) => p.polys.flatMap((poly) => poly[0]));
    const xs = all.map((p) => p[0]), ys = all.map((p) => p[1]);
    const [minX, maxX, minY, maxY] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
    const pad = (maxX - minX) * 0.02;
    const bottom = (maxY - minY) * 0.12;  // room for the lake names
    const vb = [minX - pad, minY - pad, maxX - minX + 2 * pad, maxY - minY + pad + bottom];
    const svg = el("svg", { viewBox: vb.map((v) => v.toFixed(1)).join(" "), role: "img" });
    // Numbers stay readable on a phone: at least ~14 px whatever the map's width.
    const fontSize = vb[2] * Math.max(0.034, 14 / Math.max(container.clientWidth, 1));

    for (const { name, at } of waterLabels) {
      const [x, y] = project(at);
      const label = el("text", { class: "water-label", x, y, "font-size": fontSize * 0.62 });
      label.textContent = name;
      svg.append(label);
    }

    const groups = {};
    for (const { n, polys } of parts) {
      const g = el("g", { class: "kreis", "data-kreis": n });
      const d = polys.map((poly) => poly.map((ring) =>
        "M" + ring.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join("L") + "Z").join("")).join("");
      g.append(el("path", { d, fill: `var(--k${n})`, "fill-rule": "evenodd" }));
      // Number on the largest part.
      const spots = polys.map(labelPoint).sort((a, b) => b.room - a.room);
      const [x, y] = spots[0].point;
      const label = el("text", { x, y, fill: `var(--k${n}-on)`, "font-size": fontSize });
      label.textContent = String(n);
      g.append(label);
      if (onPick) g.addEventListener("click", () => onPick(n));
      groups[n] = g;
      svg.append(g);
    }
    const pinLayer = el("g", { class: "pin" });
    svg.append(pinLayer);

    container.replaceChildren(svg);
    if (onPick) container.classList.add("pickable");
    return {
      svg,
      select(n) {
        container.classList.toggle("has-choice", Boolean(n));
        for (const [k, g] of Object.entries(groups)) g.classList.toggle("on", Number(k) === n);
      },
      pin(lonlat) {
        pinLayer.replaceChildren();
        if (!lonlat) return;
        const [x, y] = project(lonlat);
        pinLayer.append(el("circle", { cx: x, cy: y, r: fontSize * 0.32 }));
      },
    };
  }

  return { load, draw };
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
