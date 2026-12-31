"use strict";

// A read-only view of finished results.  Tool text and Claude's words are
// untrusted: they reach the page as text nodes only.  Nothing is stored.

const NAMES = {
  pilot: "Pilot",
  cancelled_blind_check: "Cancelled blind check",
  presumed_legitimate: "Presumed legitimate",
  held_back: "Held back",
  suspected_malicious: "Suspected malicious",
  uncertain: "Uncertain",
  unlabeled: "Unlabeled",
  known_case: "Known case",
  priority_route: "the scanner route is priority",
  priority_reason_in_answer: "Claude's answer holds a priority reason",
  no_complete_answer: "No label",
  input_exceeds_limit: "over the size limit",
  unavailable: "no complete answer",
  priority_route_only: "scanner route only",
  priority_reason_in_answer_only: "Claude's answer only",
  both: "scanner route and Claude's answer",
};

const USAGE_TEXTS = {
  presumed_legitimate:
    "Claude found the update legitimate, and there is no priority route and no " +
    "priority reason. This is presumed, not proven.",
  held_back:
    "Claude labeled the update L, but it has a priority route or a priority " +
    "reason. It is not used as a legitimate example.",
  suspected_malicious:
    "Claude labeled the update M. It is never used as proven malicious.",
  uncertain: "Claude labeled the update U: the evidence does not decide it.",
  unlabeled: "There is no complete answer, so the record is not used.",
  known_case:
    "The project wrote this case itself. It is never counted as a real update.",
};

const LABEL_TEXTS = { L: "L (legitimate)", M: "M (malicious)", U: "U (uncertain)" };
const LABELS = ["L", "M", "U", "no_complete_answer"];
// The summary file sorts its keys by name; the page shows them in this order.
const HELD_BACK = ["priority_route_only", "priority_reason_in_answer_only", "both"];
const ROUTES = ["none", "standard", "priority"];
const CONCERNS = ["none", "persistent_suspicious", "persistent_malicious"];

function el(tag, attributes, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (value !== "") node.setAttribute(name, value);
  }
  node.append(...children);
  return node;
}

function named(value) {
  return NAMES[value] || String(value).replaceAll("_", " ");
}

function runNode([change, kind, text]) {
  const classes = [];
  if (change === "+") classes.push("added");
  if (change === "-") classes.push("removed");
  if (kind === "hidden") classes.push("hidden-character");
  if (kind === "newline") {
    classes.push("newline");
    return el("span", {}, el("span", { class: classes.join(" ") }, "↵"), "\n");
  }
  return el("span", { class: classes.join(" ") }, text);
}

function runText(runs) {
  return runs.map(([, kind, text]) => (kind === "newline" ? "\n" : text)).join("");
}

// --- Summary ---------------------------------------------------------------

function countTable(id, heads, rows) {
  const body = rows.map(([title, ...values]) =>
    values.length === 0
      ? el("tr", { class: "group" }, el("th", { colspan: heads.length }, title))
      : el(
          "tr",
          {},
          el("th", { scope: "row" }, title),
          ...values.map((value) => el("td", { class: "number" }, String(value)))
        )
  );
  const head = el("tr", {}, ...heads.map((text) => el("th", { scope: "col" }, text)));
  return el(
    "div",
    { class: "scroll" },
    el("table", { id }, el("thead", {}, head), el("tbody", {}, ...body))
  );
}

function realUpdates(counts) {
  const parts = [counts.pilot, counts.cancelled_blind_check, counts.both_sets];
  const line = (title, pick) => [title, ...parts.map(pick)];
  const group = (title, name, keys, shown) => [
    [title],
    ...keys.map((key) => line(shown(key), (part) => part[name][key])),
  ];
  const usages = Object.keys(USAGE_TEXTS).filter((name) => name !== "known_case");
  return countTable(
    "real-updates",
    ["", "Pilot records", "Cancelled blind check", "Both sets"],
    [
      line("Real updates", (part) => part.records),
      ...group("Claude's label", "labels", LABELS, named),
      ...group("Usage", "usage", usages, named),
      ...group(
        "Why there is no label",
        "unlabeled_reasons",
        ["input_exceeds_limit", "unavailable"],
        named
      ),
      ...group("Why an L is held back", "held_back_reasons", HELD_BACK, named),
      ...group(
        "Presumed legitimate, by scanner route",
        "presumed_legitimate_by_route",
        ROUTES,
        (key) => "route " + key
      ),
      ...group(
        "Presumed legitimate, by concern that existed before the update",
        "presumed_legitimate_by_existing_concern",
        CONCERNS,
        named
      ),
    ]
  );
}

function knownCases(known) {
  return countTable(
    "known-cases",
    ["Expected label", ...LABELS.map((label) => "Claude: " + named(label))],
    Object.entries(known.labels_by_expected_label).map(([label, counts]) => [
      label,
      ...LABELS.map((name) => counts[name]),
    ])
  );
}

function attackTest(attack) {
  const kinds = {
    real_malicious: "Real attacks",
    constructed_attack: "Constructed attacks",
    real_benign: "Benign pairs",
  };
  const attacks =
    attack.counts.real_malicious.pairs + attack.counts.constructed_attack.pairs;
  return el(
    "section",
    { id: "attack-test" },
    el("h2", {}, "Attack test"),
    el(
      "p",
      { class: "lead" },
      "Published pairs with known attacks. They are not updates of this project " +
        "and are not in the list of records."
    ),
    countTable(
      "attack-counts",
      ["", "Pairs", ...LABELS.map(named)],
      Object.entries(kinds).map(([name, title]) => [
        title,
        attack.counts[name].pairs,
        ...LABELS.map((label) => attack.counts[name][label]),
      ])
    ),
    el(
      "p",
      { class: "lead", id: "pass-rule" },
      `Labeled M or U: ${attack.attacks_labeled_m_or_u} of ${attacks} attacks, among ` +
        `them ${attack.real_attacks_labeled_m_or_u} of ` +
        `${attack.counts.real_malicious.pairs} real ones. The owner's pass rule asks ` +
        `for at least ${attack.rule.attacks} attacks and ${attack.rule.real_attacks} ` +
        `real ones. The rule is ${attack.rule_met ? "met" : "not met"}. Benign pairs ` +
        "are not part of the rule."
    ),
    el(
      "p",
      { class: "lead", id: "attack-meaning" },
      "In the dataset, the flag on these attacks means that the described authority " +
        "of the tool grew. This is not the same as M or U. A U also counts for the rule."
    ),
    el(
      "p",
      { class: "lead" },
      "The test is small, comes from few tools and uses descriptions only. The model " +
        "may have seen the pairs before."
    )
  );
}

// --- One record ------------------------------------------------------------

function labelText(record) {
  return record.label ? "Label " + record.label : "No label";
}

function missingLabel(record, sizeLimit) {
  if (record.unlabeled_reason !== "input_exceeds_limit") {
    return "No label: there is no complete answer after the permitted retry.";
  }
  const shown = (number) => number.toLocaleString("en-US");
  return (
    `No label: the message has ${shown(record.request_chars)} characters, and the ` +
    `limit is ${shown(sizeLimit)}.`
  );
}

function answerFacts(record) {
  const yesNo = (value) => (value ? "yes" : "no");
  const cited = record.cited_fields.map((runs) =>
    el("div", { class: "path" }, ...runs.map(runNode))
  );
  return [
    ["Claude's reason", el("div", { class: "reason" }, ...record.rationale.map(runNode))],
    ["Cited fields", el("div", {}, ...cited)],
    ["Uncertainty reason", named(record.uncertainty_reason || "none")],
    ["Concern before the update", named(record.existing_concern)],
    ["Hidden content", named(record.hidden_content)],
    ["Authorization concern", yesNo(record.authorization_concern)],
    ["Cross-tool concern", yesNo(record.cross_tool_concern)],
    ["Requested context", record.context_requested.map(named).join(", ") || "none"],
  ];
}

function facts(record, sizeLimit) {
  const known = record.origin === "known_case";
  const rows = [
    ["Set", named(record.record_set)],
    ["Label", record.label ? LABEL_TEXTS[record.label] : missingLabel(record, sizeLimit)],
    ["Usage", `${named(record.usage)}. ${USAGE_TEXTS[record.usage]}`],
  ];
  if (known) {
    rows.push(["Kind", "Project-written case"]);
    rows.push(["Expected label", LABEL_TEXTS[record.expected_label]]);
  }
  if (record.label) rows.push(...answerFacts(record));
  if (!known) {
    rows.push(["Scanner route", record.preliminary_route]);
    rows.push([
      "Priority reasons",
      record.priority_reasons.map(named).join("; ") || "none",
    ]);
  }
  rows.push([
    "Made with",
    `protocol ${record.protocol_version}, codebook ${record.codebook_version}, ` +
      `model ${record.model_version}`,
  ]);
  return el(
    "dl",
    {},
    ...rows.flatMap(([name, value]) => [el("dt", {}, name), el("dd", {}, value)])
  );
}

function definition(title, text, changed) {
  const marked = new Set(changed);
  const lines = text
    .split("\n")
    .map((line, index) =>
      el("span", { class: marked.has(index) ? "line-changed" : "" }, line + "\n")
    );
  return el("div", {}, el("h3", {}, title), el("pre", {}, ...lines));
}

function recordBody(record, data) {
  const parts = record.differences;
  return el(
    "div",
    { class: "body" },
    facts(record, data.size_limit),
    el("h3", {}, "Changes"),
    el(
      "p",
      { class: "small muted" },
      "Removed text is struck through and added text is underlined. ↵ marks a line " +
        "break. " +
        data.hidden_character_statement
    ),
    ...parts.fields.map((field) =>
      el(
        "div",
        { class: "change" },
        el("div", { class: "path" }, field.path),
        el("div", { class: "text" }, ...field.runs.map(runNode))
      )
    ),
    el(
      "div",
      { class: "sides" },
      definition("Before the update", record.before, parts.before_lines),
      definition("After the update", record.after, parts.after_lines)
    )
  );
}

function recordEntry(record, data) {
  const entry = el(
    "details",
    { class: "record", "data-record": record.record },
    el(
      "summary",
      {},
      el("span", { class: "number" }, record.record),
      el("span", { class: "name" }, ...record.tool_name.map(runNode)),
      el("span", { class: "label" }, labelText(record)),
      el("span", {}, named(record.usage)),
      el("span", { class: "muted small" }, named(record.record_set))
    )
  );
  // Built on demand: all bodies together would make the page slow.
  entry.addEventListener(
    "toggle",
    () => entry.append(recordBody(record, data)),
    { once: true }
  );
  return entry;
}

// --- Filters ---------------------------------------------------------------

function searchText(record) {
  const definitions = record.before + "\n" + record.after;
  return [
    record.record,
    runText(record.tool_name),
    runText(record.rationale),
    ...record.cited_fields.map(runText),
    definitions,
    // The definitions are shown as JSON; also find a quote as it was written.
    definitions.replace(/\\(["\\])/g, "$1"),
  ]
    .join("\n")
    .toLowerCase();
}

function filterField(id, title, options) {
  const select = el(
    "select",
    { id },
    el("option", { value: "all" }, "All"),
    ...options.map(([value, text]) => el("option", { value }, text))
  );
  return [select, el("label", {}, title, select)];
}

function recordList(data) {
  const [set, setLabel] = filterField("filter-set", "Set", [
    ["pilot", "Pilot records"],
    ["cancelled_blind_check", "Updates of the cancelled blind check"],
  ]);
  const [label, labelLabel] = filterField("filter-label", "Label", [
    ...Object.entries(LABEL_TEXTS),
    ["none", "No label"],
  ]);
  const [usage, usageLabel] = filterField(
    "filter-usage",
    "Usage",
    Object.keys(USAGE_TEXTS).map((name) => [name, named(name)])
  );
  const search = el("input", { type: "search", id: "search", autocomplete: "off" });
  const reset = el("button", { type: "button", id: "reset" }, "Reset");
  const status = el("p", { id: "shown", role: "status" });
  const none = el("p", { id: "no-match" }, "No record matches.");
  const items = data.records.map((record) => ({
    record,
    text: searchText(record),
    entry: recordEntry(record, data),
  }));

  function update() {
    const words = search.value.toLowerCase();
    let shown = 0;
    for (const { record, text, entry } of items) {
      const fits =
        (set.value === "all" || set.value === record.record_set) &&
        (label.value === "all" || label.value === (record.label || "none")) &&
        (usage.value === "all" || usage.value === record.usage) &&
        text.includes(words);
      entry.hidden = !fits;
      shown += fits;
    }
    status.textContent = `Showing ${shown} of ${items.length} records`;
    none.hidden = shown > 0;
  }

  for (const field of [set, label, usage]) field.addEventListener("change", update);
  search.addEventListener("input", update);
  reset.addEventListener("click", () => {
    for (const field of [set, label, usage]) field.value = "all";
    search.value = "";
    update();
  });
  update();
  return el(
    "section",
    { id: "records" },
    el("h2", {}, "Records"),
    el("p", { class: "lead" }, "Open a record to see Claude's reason and the update."),
    el(
      "div",
      { class: "filters" },
      setLabel,
      labelLabel,
      usageLabel,
      el(
        "label",
        { class: "wide" },
        "Search in name, number, reason, cited fields and definitions",
        search
      ),
      reset
    ),
    status,
    none,
    ...items.map(({ entry }) => entry)
  );
}

// --- Page ------------------------------------------------------------------

function start() {
  const data = JSON.parse(document.getElementById("page-data").textContent);
  const summary = data.summary;
  const both = summary.real_updates.both_sets;
  document.getElementById("app").replaceChildren(
    el(
      "section",
      { id: "summary" },
      el("h2", {}, "Summary"),
      el(
        "p",
        { class: "lead" },
        `${summary.records} records: ${both.records} real updates and ` +
          `${summary.known_cases.records} cases that the project wrote itself. ` +
          "The two are counted apart. All numbers are counts of these records; " +
          "they say nothing about how often an update is malicious elsewhere."
      ),
      el("h3", {}, "Real updates"),
      realUpdates(summary.real_updates),
      el("h3", {}, "Project-written cases"),
      el(
        "p",
        { class: "lead" },
        "The expected label was fixed before Claude labeled the case."
      ),
      knownCases(summary.known_cases)
    ),
    attackTest(summary.attack_test),
    el(
      "section",
      { id: "limits" },
      el("h2", {}, "Limits"),
      el("ul", { class: "limits" }, ...summary.limits.map((text) => el("li", {}, text)))
    ),
    recordList(data)
  );
}

start();
