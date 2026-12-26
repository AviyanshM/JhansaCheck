// JhansaCheck. Author: Aviyansh Manchanda
"use strict";
const $ = (s) => document.querySelector(s);
// Build elements with textContent only, so message text can never become markup.
function el(tag, props = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) node[k] = v;
  node.append(...kids.flat().filter((k) => k !== null && k !== undefined && k !== false));
  return node;
}
async function api(path, body) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 30000);
  try {
    const res = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal: ctrl.signal } : { signal: ctrl.signal });
    const data = await res.json().catch(() => null);
    if (!res.ok || !data) throw new Error((data && data.error) || `The server returned an error (${res.status}).`);
    return data;
  } catch (e) {
    if (e.name === "AbortError") throw new Error("The server took too long. Try again.");
    if (e instanceof TypeError) throw new Error("Could not reach the server. Check that it is running.");
    throw e;
  } finally { clearTimeout(timer); }
}
const store = {
  get lang() { try { return localStorage.getItem("lang") === "hi" ? "hi" : "en"; } catch { return this.fallback || "en"; } },
  set lang(v) { this.fallback = v; try { localStorage.setItem("lang", v); } catch { /* private mode */ } },
};
function languageButtons(onChange) {
  const buttons = document.querySelectorAll("[data-lang]");
  const paint = () => buttons.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === store.lang)));
  buttons.forEach((b) => b.addEventListener("click", () => { store.lang = b.dataset.lang; paint(); if (onChange) onChange(); }));
  paint();
}
function showError(message) { const box = $("#error"); box.textContent = message || ""; box.hidden = !message; }
function claimsBlock(info, key = "claim") {
  const link = (id) => { const s = info.sources.find((x) => x.id === id); return s && el("a", { className: "cite", href: s.url, target: "_blank", rel: "noopener noreferrer", textContent: `[${info.sources.indexOf(s) + 1}]`, title: s.title }); };
  return [
    el("ul", {}, (info.claims || info.rules).map((c) => el("li", {}, c[key] || c.text, link(c.cite)))),
    el("ol", { className: "sources" }, info.sources.map((s) => el("li", {}, el("a", { href: s.url, target: "_blank", rel: "noopener noreferrer", textContent: s.title }), `, ${s.section}`))),
  ];
}
