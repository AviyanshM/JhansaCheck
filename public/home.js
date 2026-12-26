// JhansaCheck. Author: Aviyansh Manchanda
"use strict";
api("/metrics.json").then((m) => {
  const t = m.test_all.full_checker_flags, i = m.test_by_source.india.full_checker_flags;
  const card = (n, x) => el("div", { className: "card" }, el("p", { className: "stat", textContent: n }), el("p", { textContent: x }));
  $("#stats").replaceChildren(card(`${Math.round(t.recall * 100)}%`, `of ${t.scams} scams were flagged`), card(`${(t.false_alarm_rate * 100).toFixed(1)}%`, `of ${t.genuine} genuine messages were wrongly flagged`), card(`${(i.false_alarm_rate * 100).toFixed(1)}%`, "false alarms on the Indian SMS set alone, which is the harder and more relevant figure"));
}).catch(() => $("#stats").replaceChildren(el("p", { textContent: "Results could not be loaded." })));
