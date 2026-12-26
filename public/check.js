// JhansaCheck. Author: Aviyansh Manchanda
"use strict";
const EXAMPLES = {
  kyc: "Dear customer, your SBI account will be blocked today. Update KYC at http://sbi-kyc.xyz and share the OTP.",
  arrest: "This is CBI. A parcel with drugs is in your name. You are under digital arrest. Stay on video call and do not tell anyone.",
  job: "Ghar baithe job! Roz 3000 kamaye. Bas 999 registration fee jama karein, WhatsApp 9876543210.",
  ok: "482913 is your OTP for login. It is valid for 10 minutes. Do not share it with anyone.",
};
const L = {
  en: { signs: "Warning signs", words: "Words that raised the score", ids: "Links, IDs and numbers", advice: "What official advisories say", similar: "Similar known scams", synthetic: "written example", next: "What to do next",
        score: "Model score", type: "Looks like", paid: "Already paid? Get the steps", bad: "Do not reply, pay or click. Block the sender and report it at sancharsaathi.gov.in. If money is gone, call 1930.", none: "No warning signs does not mean safe. If in doubt, contact the company on its official website." },
  hi: { signs: "चेतावनी संकेत", words: "स्कोर बढ़ाने वाले शब्द", ids: "लिंक, ID और नंबर", advice: "आधिकारिक सलाह", similar: "मिलते-जुलते ज्ञात स्कैम", synthetic: "लिखा गया उदाहरण", next: "अब क्या करें",
        score: "मॉडल स्कोर", type: "प्रकार", paid: "पैसे दे चुके हैं? आगे के कदम देखें", bad: "जवाब न दें, पैसे न भेजें, क्लिक न करें। भेजने वाले को ब्लॉक करें और sancharsaathi.gov.in पर रिपोर्ट करें। पैसे चले गए हों तो 1930 पर कॉल करें।", none: "चेतावनी न मिलने का अर्थ सुरक्षित होना नहीं है। संदेह हो तो कंपनी की आधिकारिक वेबसाइट से संपर्क करें।" },
};
const text = $("#text");
const count = () => { $("#count").textContent = `${text.value.length} / 4000`; };
text.addEventListener("input", count);
document.querySelectorAll("[data-ex]").forEach((b) => b.addEventListener("click", () => { text.value = EXAMPLES[b.dataset.ex]; count(); }));
languageButtons(() => { if (!$("#result").hidden) $("#form").requestSubmit(); });
api("/api/health").then((h) => { if (h.llm) { $("#ai-row").hidden = false; $("#provider").textContent = h.llm === "groq" ? "Groq, an outside AI service" : "a local model (Ollama)"; } }).catch((e) => showError(e.message));
const wantsAI = () => !$("#ai-row").hidden && $("#ai").checked;

function render(r) {
  const t = L[store.lang];
  const flagged = r.verdict !== "no warning signs found";
  const tone = r.verdict === "likely scam" ? "scam" : r.verdict === "suspicious" ? "suspicious" : "";
  const section = (title, ...body) => el("section", { className: "card" }, el("h3", { textContent: title }), ...body);
  const bar = el("div", { className: "meter" }, el("i"));
  bar.firstChild.style.width = `${Math.round(r.score * 100)}%`;
  $("#result").replaceChildren(...[
    el("section", { className: `card verdict ${tone}` }, el("h2", { textContent: r.verdict_label }),
      flagged && r.type_label ? el("p", {}, `${t.type}: `, el("strong", { textContent: r.type_label })) : null,
      el("p", { className: "note", textContent: `${t.score}: ${Math.round(r.score * 100)}%` }), bar),
    r.warning_signs.length ? section(t.signs, el("ul", {}, r.warning_signs.map((s) => el("li", {}, s.message + " ", el("mark", { textContent: s.matched }))))) : null,
    r.words.length ? section(t.words, el("p", {}, r.words.map((w) => el("span", { className: "chip", textContent: typeof w === "string" ? w : w.word || w[0] })))) : null,
    r.identifiers.length ? section(t.ids, el("ul", {}, r.identifiers.map((i) => el("li", {}, el("code", { textContent: i.value }), " ", el("strong", { className: i.risk, textContent: i.risk }), el("ul", {}, i.reasons.map((x) => el("li", { textContent: x }))))))) : null,
    r.explanation ? section(t.advice, r.explanation.note ? el("p", { className: "note", textContent: r.explanation.note }) : null, ...claimsBlock(r.explanation)) : null,
    r.similar.length ? section(t.similar, el("ul", {}, r.similar.map((s) => el("li", {}, s.text, el("span", { className: "note", textContent: ` (${s.source}${s.synthetic ? ", " + t.synthetic : ""})` }))))) : null,
    section(t.next, el("p", { textContent: flagged ? t.bad : t.none }), flagged ? el("a", { href: "/paid.html", textContent: t.paid }) : null),
  ].filter(Boolean));
  $("#result").hidden = false;
}

$("#form").addEventListener("submit", async (e) => {
  e.preventDefault();
  showError("");
  const go = $("#go");
  go.disabled = true; go.textContent = "Checking…";
  try { render(await api("/api/check", { text: text.value, lang: store.lang, use_ai: wantsAI() })); $("#result").scrollIntoView({ behavior: "smooth", block: "start" }); }
  catch (err) { $("#result").hidden = true; showError(err.message); }
  finally { go.disabled = false; go.textContent = "Check message"; }
});
$("#ask").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const r = await api("/api/ask", { question: $("#question").value, lang: store.lang, use_ai: wantsAI() });
    $("#answer").replaceChildren(...(r.refused ? [el("p", { textContent: r.note })] : [r.note ? el("p", { className: "note", textContent: r.note }) : "", ...claimsBlock(r)]));
  } catch (err) { $("#answer").replaceChildren(el("p", { className: "error", textContent: err.message })); }
});

// Screenshot reading happens entirely in the browser.
let loading;
const loadScript = (src) => new Promise((ok, fail) => document.head.append(el("script", { src, onload: ok, onerror: () => fail(new Error("Could not load the screenshot reader.")) })));
async function readImage(file) {
  const status = $("#ocr");
  const say = (m) => { status.textContent = m; status.hidden = false; };
  if (!file || !/^image\/(png|jpe?g|webp)$/.test(file.type)) return say("Choose a PNG, JPG or WebP image.");
  if (file.size > 8 * 1024 * 1024) return say("That image is over 8 MB. Crop it and try again.");
  say("Loading the screenshot reader (first time takes a little while)…");
  let worker;
  try {
    loading = loading || loadScript("/vendor/tesseract.min.js");
    await loading;
    worker = await Tesseract.createWorker(["eng", "hin"], 1, { workerPath: "/vendor/worker.min.js", corePath: "/vendor/core", langPath: "/vendor/lang", workerBlobURL: false, cacheMethod: "none",
      logger: (m) => { if (m.status === "recognizing text") say(`Reading the screenshot… ${Math.round(m.progress * 100)}%`); } });
    const { data } = await worker.recognize(file);
    const found = data.text.trim().slice(0, 4000);
    if (!found) return say("No text found. Try a sharper screenshot, or type the message.");
    text.value = found; count();
    say("Check the text below and fix any mistakes, then press Check message.");
  } catch (err) { loading = undefined; say(`Could not read the image: ${err.message || err}`); }
  finally { if (worker) await worker.terminate(); }
}
$("#shot").addEventListener("change", (e) => readImage(e.target.files[0]));
const drop = $(".drop");
["dragover", "dragleave", "drop"].forEach((n) => drop.addEventListener(n, (e) => { e.preventDefault(); drop.classList.toggle("over", n === "dragover"); if (n === "drop") readImage(e.dataTransfer.files[0]); }));
