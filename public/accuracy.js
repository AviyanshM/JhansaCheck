// JhansaCheck. Author: Aviyansh Manchanda
"use strict";
const pct = (x) => (x === undefined ? "–" : `${(x * 100).toFixed(1)}%`);
const table = (head, rows) => el("div", { className: "scroll" }, el("table", {}, el("tr", {}, head.map((h) => el("th", { textContent: h }))), rows.map((r) => el("tr", {}, r.map((c) => el("td", { textContent: String(c) }))))));
const COLS = ["Messages", "Scams", "Precision", "Recall", "F1", "False alarms"];
const row = (name, v) => [name, v.n, v.scams, pct(v.precision), pct(v.recall), pct(v.f1), pct(v.false_alarm_rate)];
const block = (title, note, ...body) => el("section", { className: "card" }, el("h2", { textContent: title }), note ? el("p", { className: "note", textContent: note }) : null, ...body);
const split = (name, group) => [row(`${name} (model only)`, group.model_only), row(`${name} (full checker)`, group.full_checker_flags)];
Promise.all([api("/metrics.json"), api("/retrieval.json"), api("/e5_compare.json")]).then(([m, r, e5]) => {
  const many = (obj) => Object.entries(obj).flatMap(([k, v]) => split(k, v));
  $("#report").replaceChildren(
    block("Main test set", "Held out from training, with similar messages grouped before splitting. No synthetic rows. This set has been evaluated more than once during development.", table(["Set", ...COLS], split("all", m.test_all))),
    block("Hand-written outside set", "Never used for training. The messages were written to resemble real ones; they were not collected from victims.", table(["Set", ...COLS], [...split("all", m.external), ...many(m.external_by_language), ...many(m.external_by_source)])),
    block("Main test set, by source", "'india' is the most relevant real set: the rules raise recall there but also raise false alarms.", table(["Source", ...COLS], many(m.test_by_source))),
    block("Main test set, by language", "There are no real Hinglish rows in it.", table(["Language", ...COLS], many(m.test_by_language))),
    block("Synthetic rows held out", "Written by AI, so easier than real messages. Kept apart from the main test.", table(["Set", ...COLS], split("synthetic", m.synthetic_heldout))),
    block("Weak spots: things never seen in training", "A scam type left out of training is often missed, and a whole unseen source does far worse.", table(["Unseen scam type", "Messages", "Recall (model only)"], Object.entries(m.unseen_scam_type).map(([k, v]) => [k, v.n, pct(v.recall)])), table(["Unseen source", ...COLS], [row("Indian SMS set", m.unseen_source_india)]), el("p", { textContent: `Scam type naming was right ${pct(m.scam_type.accuracy)} of the time, on only ${m.scam_type.n} labelled messages.` })),
    block("Model choice", "[recall, false alarms, F1]. The small transformer (e5) was trained on 10,000 rows only, so this is not a like-for-like comparison.", table(["Method", "Main test", "Outside set", "Outside, Hindi", "Outside, Hinglish"], Object.entries(e5).map(([k, v]) => [k, ...["all_test", "external", "external_hi", "external_hinglish"].map((s) => [v[s].recall, v[s].false_alarm_rate, v[s].f1].map(pct).join(" / "))]))),
    block("Advisory search", `${r.questions} questions with known answers, ${r.out_of_scope} off-topic ones. Half tuned the cut-off, half tested it. The same author wrote the questions and summaries, so treat these as optimistic. The live site uses keyword search.`, table(["Method", "Found at 1", "Found at 3", "Found at 5"], Object.entries(r.methods).map(([k, v]) => [k, pct(v.test["recall@1"]), pct(v.test["recall@3"]), pct(v.test["recall@5"])])), el("p", { textContent: `Off-topic refused: ${r.refusal_test.out_of_scope_refused}/${r.refusal_test.out_of_scope}. Real questions wrongly refused: ${r.refusal_test.answerable_wrongly_refused}/${r.refusal_test.answerable}.` })),
    block("Answer support", "By default the site quotes advisory passages (written as summaries of the source pages), so there is no generated claim to check. AI answers are filtered by a word-overlap check, but their accuracy has not been measured."),
    block("Screenshot reading", "Not measured on real phone screenshots. Always check the extracted text."),
    block("Training data", `${m.data.dev_rows} messages for training, ${m.data.test_rows} in the main test, ${m.data.external_rows} outside set, ${m.data.train_scams} training scams. Kept rows below are after removing duplicates; full licences are in DATA.md.`, table(["Source", "Loaded", "Kept", "Scams"], m.data.sources.map((s) => [s.source, s.rows_loaded, s.rows_kept, s.scam_kept]))),
    block("Model", `TF-IDF with logistic regression (${m.chosen.model}, ${m.chosen.features} features). Suspicious from ${m.chosen.low}, likely scam from ${m.chosen.high}.`));
}).catch((err) => $("#report").replaceChildren(el("p", { className: "error", textContent: err.message })));
