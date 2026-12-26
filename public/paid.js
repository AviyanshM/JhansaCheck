// JhansaCheck. Author: Aviyansh Manchanda
"use strict";
const HEAD = { en: ["Your next steps", "RBI rules that may apply", "Draft complaint", "Copy draft", "Copied", "Fill in the [brackets]. Never add a full card number, PIN or OTP."],
               hi: ["आपके अगले कदम", "लागू हो सकने वाले RBI नियम", "शिकायत का मसौदा (अंग्रेज़ी में)", "मसौदा कॉपी करें", "कॉपी हो गया", "[कोष्ठक] वाली जगह भरें। पूरा कार्ड नंबर, PIN या OTP कभी न लिखें।"] };
const date = $("#date");
const now = new Date();
date.value = date.max = new Date(now - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
languageButtons(() => { if (!$("#result").hidden) $("#form").requestSubmit(); });
$("#form").addEventListener("submit", async (e) => {
  e.preventDefault();
  showError("");
  try {
    const r = await api("/api/paid", { method: $("#method").value, date: date.value, amount: $("#amount").value, lang: store.lang });
    const h = HEAD[store.lang];
    const draft = el("pre", { textContent: r.draft, contentEditable: "plaintext-only" });
    const copy = el("button", { type: "button", className: "btn", textContent: h[3] });
    copy.addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(draft.textContent); copy.textContent = h[4]; }
      catch { getSelection().selectAllChildren(draft); }
    });
    const src = (id) => { const s = r.sources.find((x) => x.id === id); return s ? el("a", { className: "cite", href: s.url, target: "_blank", rel: "noopener noreferrer", textContent: `[${r.sources.indexOf(s) + 1}]` }) : el("span", { className: "note", textContent: ` (${r.tip_label})` }); };
    $("#result").replaceChildren(
      el("section", { className: "card" }, el("h2", { textContent: h[0] }), el("ol", {}, r.steps.map((s) => el("li", {}, s.text, src(s.cite))))),
      el("section", { className: "card" }, el("h2", { textContent: h[1] }), el("p", { className: "note", textContent: r.notice }), ...claimsBlock(r, "text")),
      el("section", { className: "card" }, el("h2", { textContent: h[2] }), el("p", { className: "note", textContent: h[5] }), draft, copy));
    $("#result").hidden = false;
  } catch (err) { showError(err.message); }
});
