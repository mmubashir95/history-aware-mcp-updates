
// --- Activity 03.07 ---------------------------------------------------------

// The code above is the accepted script of Activity 03.06 without its last line.
// A start page lists all records; the record pages hold the texts.  A link names
// a page and a record, and nothing else.

Object.assign(NAMES, {
  screening_batch_1: "First batch of Activity 03.07",
  taken_first: "Taken first",
  random_draw: "Random draw",
  no_finding: "No finding",
  standard_finding: "Standard finding",
});

const SCANNER_GROUP_TEXTS = {
  no_finding: "The scanner route is none.",
  standard_finding:
    "The scanner route is standard: an advisory, changed or removed finding, or " +
    "hidden characters.",
};

const SELECTION_TEXTS = {
  taken_first:
    "The update has a priority route or changed hidden characters. All such " +
    "updates within the size limit are in the batch.",
  random_draw: "The update was drawn at random, with limits per group and cluster.",
};

const USAGE_NAMES = Object.keys(USAGE_TEXTS).filter((name) => name !== "known_case");

// --- Start page ------------------------------------------------------------

function batchCounts(summary) {
  const parts = [summary.this_batch, summary.activity_03_06, summary.total];
  const group = (title, name, keys, shown) => [
    [title],
    ...keys.map((key) => [shown(key), ...parts.map((part) => part[name][key])]),
  ];
  const route = (key) => "route " + key;
  return countTable(
    "batch-counts",
    ["", "This batch", "Activity 03.06", "Total"],
    [
      ["Real updates", ...parts.map((part) => part.records)],
      ...group("Claude's label", "labels", LABELS, named),
      ...group("Usage", "usage", USAGE_NAMES, named),
      ...group(
        "Presumed legitimate, by scanner group",
        "scanner_groups",
        Object.keys(SCANNER_GROUP_TEXTS),
        named
      ),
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
        route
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

function otherCounts(summary) {
  const over = summary.over_size_limit;
  const selected = summary.this_batch.selected_by;
  return el(
    "div",
    {},
    el("h3", {}, "Way of selection in this batch"),
    countTable(
      "selection-counts",
      ["", "Updates"],
      Object.keys(SELECTION_TEXTS).map((name) => [named(name), selected[name]])
    ),
    el("h3", {}, "Training updates over the size limit"),
    el(
      "p",
      { class: "lead" },
      "They are not in this batch and have no label. The updates of Activity 03.06 " +
        "are not counted here."
    ),
    countTable(
      "over-limit",
      ["", "Updates"],
      ROUTES.map((name) => ["route " + name, over[name]])
    )
  );
}

function recordLink(record) {
  return el("a", { href: `${record.page}#${record.record}` }, record.record);
}

function textCell(...children) {
  return el("td", {}, ...children);
}

function headRow(titles) {
  const cells = titles.map((title) => el("th", { scope: "col" }, title));
  return el("thead", {}, el("tr", {}, ...cells));
}

function markedRecords(records) {
  const marked = records.filter(({ label }) => label === "M" || label === "U");
  const rows = marked.map((record) =>
    el(
      "tr",
      { "data-record": record.record },
      textCell(recordLink(record)),
      textCell(el("span", { class: "name" }, ...record.tool_name.map(runNode))),
      textCell(LABEL_TEXTS[record.label]),
      textCell(el("div", { class: "reason" }, ...record.rationale.map(runNode)))
    )
  );
  const heads = ["Record", "Tool", "Label", "Claude's reason"];
  return el(
    "section",
    { id: "marked" },
    el("h2", {}, "Records labeled M or U"),
    marked.length === 0
      ? el("p", { id: "none-marked" }, "No record of this batch is labeled M or U.")
      : el(
          "div",
          { class: "scroll" },
          el("table", { id: "marked-records" }, headRow(heads), el("tbody", {}, ...rows))
        )
  );
}

function listRow(record) {
  return el(
    "tr",
    { "data-record": record.record },
    textCell(recordLink(record)),
    textCell(el("span", { class: "name" }, ...record.tool_name.map(runNode))),
    textCell(labelText(record)),
    textCell(named(record.usage)),
    textCell(record.scanner_group ? named(record.scanner_group) : "–"),
    textCell(named(record.selected_by))
  );
}

function listText(record) {
  return [
    record.record,
    runText(record.tool_name),
    runText(record.rationale),
    ...record.cited_fields.map(runText),
  ]
    .join("\n")
    .toLowerCase();
}

function screeningList(records) {
  const options = (names) => names.map((name) => [name, named(name)]);
  // Each filter with the value of a record that it is compared with.
  const filters = [
    [
      filterField("filter-label", "Label", [
        ...Object.entries(LABEL_TEXTS),
        ["none", "No label"],
      ]),
      (record) => record.label || "none",
    ],
    [
      filterField("filter-usage", "Usage", options(USAGE_NAMES)),
      (record) => record.usage,
    ],
    [
      filterField("filter-group", "Scanner group", [
        ...options(Object.keys(SCANNER_GROUP_TEXTS)),
        ["none", "No group"],
      ]),
      (record) => record.scanner_group || "none",
    ],
    [
      filterField(
        "filter-selection",
        "Way of selection",
        options(Object.keys(SELECTION_TEXTS))
      ),
      (record) => record.selected_by,
    ],
  ];
  const search = el("input", { type: "search", id: "search", autocomplete: "off" });
  const reset = el("button", { type: "button", id: "reset" }, "Reset");
  const status = el("p", { id: "shown", role: "status" });
  const none = el("p", { id: "no-match" }, "No record matches.");
  const items = records.map((record) => ({
    record,
    text: listText(record),
    row: listRow(record),
  }));

  function update() {
    const words = search.value.toLowerCase();
    let shown = 0;
    for (const { record, text, row } of items) {
      const fits =
        filters.every(
          ([[select], value]) => select.value === "all" || select.value === value(record)
        ) && text.includes(words);
      row.hidden = !fits;
      shown += fits;
    }
    status.textContent = `Showing ${shown} of ${items.length} records`;
    none.hidden = shown > 0;
  }

  for (const [[select]] of filters) select.addEventListener("change", update);
  search.addEventListener("input", update);
  reset.addEventListener("click", () => {
    for (const [[select]] of filters) select.value = "all";
    search.value = "";
    update();
  });
  update();
  const heads = ["Record", "Tool", "Label", "Usage", "Scanner group", "Selected by"];
  return el(
    "section",
    { id: "records" },
    el("h2", {}, "All records of this batch"),
    el(
      "p",
      { class: "lead" },
      "Open a record by its number to see Claude's reason and the update. The search " +
        "does not cover the definitions, which are only on the record pages."
    ),
    el(
      "div",
      { class: "filters" },
      ...filters.map(([[, label]]) => label),
      el(
        "label",
        { class: "wide" },
        "Search in number, name, reason and cited fields",
        search
      ),
      reset
    ),
    status,
    none,
    el(
      "div",
      { class: "scroll" },
      el(
        "table",
        { id: "record-table" },
        headRow(heads),
        el("tbody", {}, ...items.map(({ row }) => row))
      )
    )
  );
}

function startPage({ summary, records }) {
  return [
    el(
      "section",
      { id: "summary" },
      el("h2", {}, "Summary"),
      el(
        "p",
        { class: "lead" },
        "All numbers are counts of training updates. The draw favors variety, so they " +
          "say nothing about how common a label is in HISTOR. The project-written " +
          "cases of Activity 03.06 are not counted."
      ),
      batchCounts(summary),
      otherCounts(summary)
    ),
    el(
      "section",
      { id: "limits" },
      el("h2", {}, "Limits"),
      el("ul", { class: "limits" }, ...summary.limits.map((text) => el("li", {}, text)))
    ),
    markedRecords(records),
    screeningList(records),
  ];
}

// --- Record pages ----------------------------------------------------------

function pageName(number) {
  return `records-${String(number).padStart(2, "0")}.html`;
}

function pageLinks({ number, pages }) {
  const links = [el("a", { href: "results.html" }, "Start page")];
  if (number > 1) links.push(el("a", { href: pageName(number - 1) }, "Previous page"));
  if (number < pages) links.push(el("a", { href: pageName(number + 1) }, "Next page"));
  return el("nav", {}, ...links, el("span", {}, `Page ${number} of ${pages}`));
}

function screeningEntry(record, data) {
  const entry = recordEntry(record, data);
  const group = record.scanner_group;
  const more = [
    [
      "Scanner group",
      group ? `${named(group)}. ${SCANNER_GROUP_TEXTS[group]}` : "none",
    ],
    [
      "Way of selection",
      `${named(record.selected_by)}. ${SELECTION_TEXTS[record.selected_by]}`,
    ],
  ];
  // Runs after the listener of ``recordEntry``, which builds the body.
  entry.addEventListener(
    "toggle",
    () =>
      entry
        .querySelector("dl")
        .append(...more.flatMap(([n, v]) => [el("dt", {}, n), el("dd", {}, v)])),
    { once: true }
  );
  return entry;
}

function recordPage(data) {
  const entries = data.records.map((record) => screeningEntry(record, data));

  function openNamed() {
    const name = window.location.hash.slice(1);
    const entry = entries.find((item) => item.dataset.record === name);
    if (!entry) return;
    entry.open = true;
    entry.scrollIntoView();
  }

  window.addEventListener("hashchange", openNamed);
  const first = data.records[0].record;
  const last = data.records[data.records.length - 1].record;
  return {
    nodes: [
      pageLinks(data),
      el("h2", {}, `Records ${first} to ${last}`),
      ...entries,
      pageLinks(data),
    ],
    openNamed,
  };
}

function startScreening() {
  const data = JSON.parse(document.getElementById("page-data").textContent);
  const app = document.getElementById("app");
  if (data.kind === "start") {
    app.replaceChildren(...startPage(data));
    return;
  }
  const { nodes, openNamed } = recordPage(data);
  app.replaceChildren(...nodes);
  openNamed();
}

startScreening();
