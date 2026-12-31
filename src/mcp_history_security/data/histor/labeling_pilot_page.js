"use strict";

/* Offline labeling page of Activity 03.06.  Tool text is only ever inserted
 * with textContent.  The Python ingest repeats every check made here. */

// --- Rules (no page access; also run by Node in the tests) ---------------

function isOneOf(value, allowed) {
  return typeof value === "string" && allowed.includes(value);
}

function hasText(value) {
  return typeof value === "string" && value.trim() !== "";
}

function pathProblem(paths, record) {
  if (!Array.isArray(paths) || paths.length === 0) return "missing";
  const known = paths.every((path) => record.changed_fields.includes(path));
  return known && new Set(paths).size === paths.length ? null : "invalid";
}

function choiceListValid(values, allowed) {
  return (
    Array.isArray(values) &&
    values.every((value) => isOneOf(value, allowed)) &&
    new Set(values).size === values.length
  );
}

function eligibilityErrors(answer, rules) {
  const errors = [];
  if (!isOneOf(answer.eligibility, ["eligible", "ineligible"])) {
    errors.push("eligibility_missing");
  }
  if (answer.eligibility === "ineligible") {
    if (!isOneOf(answer.eligibility_reason, rules.eligibility_reasons)) {
      errors.push("eligibility_reason_missing");
    }
  } else if (answer.eligibility_reason !== null) {
    errors.push("eligibility_reason_unexpected");
  }
  return errors;
}

function labelErrors(answer, record, rules) {
  const errors = [];
  if (!isOneOf(answer.label, rules.labels)) errors.push("label_missing");
  if (answer.label === "U") {
    if (!isOneOf(answer.uncertainty_reason, rules.uncertainty_reasons)) {
      errors.push("uncertainty_reason_missing");
    }
  } else if (answer.uncertainty_reason !== null) {
    errors.push("uncertainty_reason_unexpected");
  }
  const cited = pathProblem(answer.cited_fields, record);
  if (cited) errors.push("cited_fields_" + cited);
  return errors;
}

function behaviorValid(behavior, record, rules) {
  return (
    behavior !== null &&
    typeof behavior === "object" &&
    hasText(behavior.behavior_id) &&
    pathProblem(behavior.field_paths, record) === null &&
    isOneOf(behavior.category, rules.behavior_categories) &&
    isOneOf(behavior.transition, rules.transitions) &&
    isOneOf(behavior.effect, rules.effects)
  );
}

function judgmentErrors(answer, record, rules) {
  const errors = eligibilityErrors(answer, rules);
  if (typeof answer.data_issue_escalated !== "boolean") {
    errors.push("escalation_missing");
  } else if (answer.eligibility === "ineligible" && !answer.data_issue_escalated) {
    errors.push("escalation_required");
  }
  if (!hasText(answer.rationale)) errors.push("rationale_missing");
  const context = answer.context_requested;
  if (!choiceListValid(context, rules.context_classes)) {
    errors.push("context_invalid");
  } else if (context.length > 0 !== hasText(answer.context_reason)) {
    errors.push("context_reason_mismatch");
  }
  if (answer.eligibility === "ineligible") {
    const empty =
      answer.label === null &&
      answer.uncertainty_reason === null &&
      answer.existing_concern === null &&
      answer.authorization_material === null &&
      [answer.cited_fields, answer.behaviors, answer.vulnerability_attribute].every(
        (list) => Array.isArray(list) && list.length === 0
      );
    if (!empty) errors.push("ineligible_with_judgment");
    return errors;
  }
  errors.push(...labelErrors(answer, record, rules));
  if (!Array.isArray(answer.behaviors) || answer.behaviors.length === 0) {
    errors.push("behaviors_missing");
  } else {
    const ids = answer.behaviors.map((item) => item && item.behavior_id);
    if (
      !answer.behaviors.every((item) => behaviorValid(item, record, rules)) ||
      new Set(ids).size !== ids.length
    ) {
      errors.push("behavior_invalid");
    }
  }
  if (!isOneOf(answer.existing_concern, rules.existing_concerns)) {
    errors.push("existing_concern_missing");
  }
  const weakness = answer.vulnerability_attribute;
  if (!choiceListValid(weakness, rules.vulnerability_attributes) || !weakness.length) {
    errors.push("vulnerability_missing");
  } else if (weakness.includes("none") && weakness.length > 1) {
    errors.push("vulnerability_contradiction");
  }
  if (typeof answer.authorization_material !== "boolean") {
    errors.push("authorization_missing");
  } else if (
    answer.uncertainty_reason === "authorization_material_unknown" &&
    !answer.authorization_material
  ) {
    errors.push("authorization_required");
  }
  if (
    answer.uncertainty_reason === "context_unavailable" &&
    Array.isArray(context) &&
    context.length === 0
  ) {
    errors.push("context_required");
  }
  return errors;
}

function settlementErrors(answer, record, rules) {
  const errors = [];
  if (!hasText(answer.rationale)) errors.push("rationale_missing");
  if (!choiceListValid(answer.disagreement_rules, rules.codebook_rules)) {
    errors.push("disagreement_rules_invalid");
  }
  if (answer.outcome === "unresolved") {
    const empty =
      answer.label === null &&
      answer.uncertainty_reason === null &&
      answer.eligibility === null &&
      answer.eligibility_reason === null &&
      Array.isArray(answer.cited_fields) &&
      answer.cited_fields.length === 0;
    if (!empty) errors.push("unresolved_with_judgment");
    return errors;
  }
  if (answer.outcome !== "resolved") {
    errors.push("outcome_missing");
    return errors;
  }
  errors.push(...eligibilityErrors(answer, rules));
  if (answer.eligibility === "ineligible") {
    if (
      answer.label !== null ||
      answer.uncertainty_reason !== null ||
      !Array.isArray(answer.cited_fields) ||
      answer.cited_fields.length > 0
    ) {
      errors.push("ineligible_with_judgment");
    }
    return errors;
  }
  errors.push(...labelErrors(answer, record, rules));
  return errors;
}

/* Whether a loaded file has the form of an export.  Only what the page needs in
 * order to read it: a backup may be incomplete, so answers are not checked. */
function hasExportForm(value) {
  const isObject = (item) =>
    typeof item === "object" && item !== null && !Array.isArray(item);
  const lists = [
    "cited_fields",
    "behaviors",
    "vulnerability_attribute",
    "context_requested",
    "disagreement_rules",
  ];
  return (
    isObject(value) &&
    typeof value.export_type === "string" &&
    Array.isArray(value.judgments) &&
    value.judgments.every(
      (entry) =>
        isObject(entry) &&
        Number.isFinite(entry.minutes) &&
        lists.every((name) => !(name in entry) || Array.isArray(entry[name])) &&
        (entry.behaviors || []).every(
          (item) => isObject(item) && Array.isArray(item.field_paths)
        )
    )
  );
}

/* Active time: the clock runs while the page is visible, up to the idle limit
 * after the last input.  Returns the milliseconds to add. */
function advanceClock(clock, now, visible, idleLimit) {
  const end = Math.min(now, clock.lastInput + idleLimit);
  const added = visible ? Math.max(0, end - clock.lastTick) : 0;
  clock.lastTick = now;
  return added;
}

const MESSAGES = {
  eligibility_missing: "Say whether the record is eligible.",
  eligibility_reason_missing: "Give the reason why the record is ineligible.",
  eligibility_reason_unexpected: "Remove the ineligibility reason.",
  escalation_missing: "Say whether a data issue is escalated.",
  escalation_required: "An ineligible record must be escalated as a data issue.",
  rationale_missing: "Write a rationale.",
  context_invalid: "The context request is not valid.",
  context_reason_mismatch: "Give a reason for the context request.",
  ineligible_with_judgment: "An ineligible record cannot have a label.",
  label_missing: "Choose a label.",
  uncertainty_reason_missing: "Label U needs a reason.",
  uncertainty_reason_unexpected: "Only label U can have an uncertainty reason.",
  cited_fields_missing: "Cite at least one changed field.",
  cited_fields_invalid: "A cited field is not a changed field of this record.",
  behaviors_missing: "Describe at least one changed behavior.",
  behavior_invalid: "Complete every field of each behavior.",
  existing_concern_missing: "Say whether there is an existing concern.",
  vulnerability_missing: "Choose a weakness, or none.",
  vulnerability_contradiction: "“none” cannot be combined with a weakness.",
  authorization_missing: "Say whether authorization is material.",
  authorization_required:
    "The reason “authorization_material_unknown” needs authorization to be material.",
  context_required: "The reason “context_unavailable” needs a context request.",
  adjudicator_missing: "Name the adjudicator.",
  outcome_missing: "Say whether the record is resolved.",
  unresolved_with_judgment: "An unresolved record cannot have a label.",
  disagreement_rules_invalid: "The list of rules is not valid.",
};

// --- Page -----------------------------------------------------------------

function startPage() {
  const page = JSON.parse(document.getElementById("page-data").textContent);
  const rules = page.rules;
  const settling = page.kind === "settling";
  const single = page.kind === "owner_check";
  const app = document.getElementById("app");
  const storageKey = "histor-labeling-pilot:" + page.page_build_id;
  const idleLimit = page.idle_limit_seconds * 1000;
  const records = { practice: page.practice, pilot: page.records };
  let state = { practice: {}, pilot: {}, section: null, position: 0, adjudicator: "" };
  state.section = page.practice.length ? "practice" : "pilot";
  let banner = "";
  let openElsewhere = false;
  const clock = { lastTick: Date.now(), lastInput: Date.now() };
  let visible = !document.hidden;

  function el(tag, attributes, ...children) {
    const node = document.createElement(tag);
    for (const [name, value] of Object.entries(attributes || {})) {
      if (name === "class") node.className = value;
      else if (name.startsWith("on")) node.addEventListener(name.slice(2), value);
      else if (typeof value === "boolean") node[name] = value;
      else node.setAttribute(name, value);
    }
    for (const child of children.flat()) {
      if (child === null || child === undefined) continue;
      node.append(child instanceof Node ? child : document.createTextNode(child));
    }
    return node;
  }

  function current() {
    return records[state.section][state.position];
  }

  function blankAnswer() {
    return {
      eligibility: null,
      eligibility_reason: null,
      data_issue_escalated: null,
      label: null,
      rationale: "",
      cited_fields: [],
      uncertainty_reason: null,
      behaviors: [],
      existing_concern: null,
      vulnerability_attribute: [],
      authorization_material: null,
      context_requested: [],
      context_reason: "",
      translation_note: "",
      outcome: null,
      disagreement_rules: [],
      catalog_cases: "",
      active_ms: 0,
      first_edit_at: null,
      last_edit_at: null,
      checked: false,
    };
  }

  function answerFor(section, record) {
    const answers = state[section];
    if (!answers[record.record]) answers[record.record] = blankAnswer();
    return answers[record.record];
  }

  function textOrNull(value) {
    return hasText(value) ? value : null;
  }

  // The exported form: answers to questions that are not shown are empty.
  function exported(answer, record) {
    const minutes = Math.round(answer.active_ms / 600) / 100;
    const times = {
      minutes: minutes,
      first_edit_at: answer.first_edit_at,
      last_edit_at: answer.last_edit_at,
    };
    const reasonIf = (test, value) => (test ? value : null);
    if (settling) {
      const resolved = answer.outcome !== "unresolved";
      const judged = resolved && answer.eligibility !== "ineligible";
      return {
        record: record.record,
        adjudicator: textOrNull(state.adjudicator),
        outcome: answer.outcome,
        eligibility: reasonIf(resolved, answer.eligibility),
        eligibility_reason: reasonIf(
          resolved && !judged,
          answer.eligibility_reason
        ),
        label: reasonIf(judged, answer.label),
        uncertainty_reason: reasonIf(
          judged && answer.label === "U",
          answer.uncertainty_reason
        ),
        rationale: answer.rationale,
        cited_fields: judged ? answer.cited_fields : [],
        disagreement_rules: answer.disagreement_rules,
        catalog_cases: textOrNull(answer.catalog_cases),
        ...times,
      };
    }
    const judged = answer.eligibility !== "ineligible";
    return {
      record: record.record,
      reviewer_pseudonym: page.reviewer,
      independent: true,
      intra_repeat: false,
      eligibility: answer.eligibility,
      eligibility_reason: reasonIf(!judged, answer.eligibility_reason),
      data_issue_escalated: answer.data_issue_escalated,
      label: reasonIf(judged, answer.label),
      rationale: answer.rationale,
      cited_fields: judged ? answer.cited_fields : [],
      uncertainty_reason: reasonIf(
        judged && answer.label === "U",
        answer.uncertainty_reason
      ),
      behaviors: judged
        ? answer.behaviors.map((item, index) => ({
            behavior_id: "b" + (index + 1),
            field_paths: item.field_paths,
            category: item.category,
            transition: item.transition,
            effect: item.effect,
          }))
        : [],
      existing_concern: reasonIf(judged, answer.existing_concern),
      vulnerability_attribute: judged ? answer.vulnerability_attribute : [],
      authorization_material: reasonIf(judged, answer.authorization_material),
      context_requested: answer.context_requested,
      context_reason: answer.context_requested.length
        ? textOrNull(answer.context_reason)
        : null,
      translation_note: textOrNull(answer.translation_note),
      ...times,
    };
  }

  function problems(section, record) {
    const answer = exported(answerFor(section, record), record);
    if (!settling) return judgmentErrors(answer, record, rules);
    const named = hasText(state.adjudicator) ? [] : ["adjudicator_missing"];
    return [...named, ...settlementErrors(answer, record, rules)];
  }

  function isDone(section, record) {
    const answer = state[section][record.record];
    if (!answer || problems(section, record).length) return false;
    return section === "pilot" || answer.checked;
  }

  function doneCount(section) {
    return records[section].filter((record) => isDone(section, record)).length;
  }

  function practiceDone() {
    return doneCount("practice") === records.practice.length;
  }

  function save() {
    if (openElsewhere) return;
    try {
      const text = JSON.stringify(state);
      window.localStorage.setItem(storageKey, text);
      if (window.localStorage.getItem(storageKey) !== text) throw new Error("lost");
      setBanner("");
    } catch (error) {
      setBanner(
        "Your work is NOT being saved in this browser. Export a file before you " +
          "close the page, and load it when you continue."
      );
    }
  }

  function setBanner(text) {
    banner = text;
    const node = document.getElementById("banner");
    if (node) {
      node.textContent = text;
      node.hidden = text === "";
    }
  }

  function edited() {
    const answer = answerFor(state.section, current());
    const now = new Date().toISOString();
    if (!answer.first_edit_at) answer.first_edit_at = now;
    answer.last_edit_at = now;
    save();
    renderStatus();
  }

  function tick() {
    const added = advanceClock(clock, Date.now(), visible, idleLimit);
    const answer = answerFor(state.section, current());
    if (!answer.checked) answer.active_ms += added;
  }

  function open(section, position) {
    tick();
    save();
    state.section = section;
    state.position = position;
    save();
    render();
    window.scrollTo(0, 0);
  }

  // --- Evidence ---

  function runNode(run) {
    const [change, kind, text] = run;
    const classes = [];
    if (change === "+") classes.push("added");
    if (change === "-") classes.push("removed");
    if (kind === "hidden") classes.push("hidden-character");
    if (kind === "newline") {
      const mark = el("span", { class: [...classes, "newline"].join(" ") }, "↵");
      return el("span", {}, mark, "\n");
    }
    return el("span", { class: classes.join(" ") }, text);
  }

  function changedLines(text, changed) {
    const marked = new Set(changed);
    return el(
      "pre",
      {},
      text
        .split("\n")
        .map((line, index) =>
          el("span", { class: marked.has(index) ? "line-changed" : "" }, line + "\n")
        )
    );
  }

  function evidence(record) {
    const parts = record.differences;
    return el(
      "section",
      {},
      el("h3", {}, "Changes"),
      el(
        "p",
        { class: "small muted" },
        "Removed text is struck through and added text is underlined. ↵ marks a " +
          "line break. Escaped characters are boxed. The complete definitions " +
          "below are the reference."
      ),
      parts.fields.map((field) =>
        el(
          "div",
          { class: "change" },
          el("div", { class: "path" }, field.path),
          el("div", { class: "text" }, field.runs.map(runNode))
        )
      ),
      el(
        "details",
        { open: true },
        el("summary", {}, "Complete definitions (JSON)"),
        el("p", { class: "small muted" }, page.hidden_character_statement),
        el(
          "div",
          { class: "sides" },
          el("div", {}, el("h3", {}, "Before"), changedLines(record.before, parts.before_lines)),
          el("div", {}, el("h3", {}, "After"), changedLines(record.after, parts.after_lines))
        )
      )
    );
  }

  function firstJudgments(record) {
    const names = Object.keys(record.first_judgments);
    const fields = Object.keys(record.first_judgments[names[0]]);
    const show = (value) =>
      value !== null && typeof value === "object"
        ? JSON.stringify(value, null, 1)
        : String(value);
    return el(
      "section",
      {},
      el("h3", {}, "First judgments"),
      el("p", { class: "small" }, "To settle because: " + record.reasons.join(", ")),
      el(
        "table",
        {},
        el("tr", {}, el("th", {}, "Field"), names.map((name) => el("th", {}, name))),
        fields.map((field) =>
          el(
            "tr",
            {},
            el("th", {}, field),
            names.map((name) => el("td", {}, show(record.first_judgments[name][field])))
          )
        )
      ),
      el("h3", {}, "Requested context"),
      record.context.length
        ? record.context.map((item) =>
            el(
              "details",
              {},
              el(
                "summary",
                {},
                item.context_class +
                  (item.unavailable ? " (unavailable)" : " observed " + item.observed_at)
              ),
              el("p", { class: "small" }, item.reason),
              item.definition === null ? null : el("pre", {}, item.definition)
            )
          )
        : el("p", { class: "muted" }, "None.")
    );
  }

  // --- Form ---

  function radios(title, name, options, value, set, disabled) {
    return el(
      "fieldset",
      { disabled: disabled },
      el("legend", {}, title),
      options.map(([option, text]) =>
        el(
          "label",
          { class: "option" },
          el("input", {
            type: "radio",
            name: name,
            value: String(option),
            checked: value === option,
            onchange: () => {
              set(option);
              edited();
              renderForm();
              // The form was rebuilt; keep the keyboard position.
              const again = document.querySelectorAll('input[name="' + name + '"]');
              for (const input of again) if (input.value === String(option)) input.focus();
            },
          }),
          text
        )
      )
    );
  }

  function checks(title, name, options, values, disabled, redraw) {
    return el(
      "fieldset",
      { disabled: disabled },
      el("legend", {}, title),
      el(
        "div",
        { class: "choices" },
        options.map((option) =>
          el(
            "label",
            { class: "option" },
            el("input", {
              type: "checkbox",
              name: name,
              value: option,
              checked: values.includes(option),
              onchange: (event) => {
                const at = values.indexOf(option);
                if (event.target.checked && at < 0) values.push(option);
                if (!event.target.checked && at >= 0) values.splice(at, 1);
                edited();
                if (redraw) renderForm();
              },
            }),
            option
          )
        )
      )
    );
  }

  function textField(title, name, value, set, disabled) {
    const area = el("textarea", {
      name: name,
      "aria-label": title,
      oninput: (event) => {
        set(event.target.value);
        edited();
      },
    });
    area.value = value;
    return el("fieldset", { disabled: disabled }, el("legend", {}, title), area);
  }

  function choose(title, name, options, value, set) {
    const box = el(
      "select",
      {
        name: name,
        onchange: (event) => {
          set(event.target.value || null);
          edited();
        },
      },
      el("option", { value: "" }, "choose…"),
      options.map((option) => el("option", { value: option }, option))
    );
    box.value = value || "";
    return el("label", { class: "option" }, title + " ", box);
  }

  function behaviorsField(answer, record, disabled) {
    return el(
      "fieldset",
      { disabled: disabled },
      el("legend", {}, "Changed behaviors"),
      answer.behaviors.map((item, index) =>
        el(
          "div",
          { class: "behavior" },
          checks("Fields", "behavior-fields-" + index, record.changed_fields, item.field_paths, false),
          choose("Category", "behavior-category-" + index, rules.behavior_categories, item.category, (v) => (item.category = v)),
          choose("Transition", "behavior-transition-" + index, rules.transitions, item.transition, (v) => (item.transition = v)),
          choose("Effect", "behavior-effect-" + index, rules.effects, item.effect, (v) => (item.effect = v)),
          el(
            "button",
            {
              type: "button",
              onclick: () => {
                answer.behaviors.splice(index, 1);
                edited();
                renderForm();
              },
            },
            "Remove behavior"
          )
        )
      ),
      el(
        "button",
        {
          type: "button",
          id: "add-behavior",
          onclick: () => {
            answer.behaviors.push({ field_paths: [], category: null, transition: null, effect: null });
            edited();
            renderForm();
          },
        },
        "Add behavior"
      )
    );
  }

  const LABEL_TEXT = { L: "L — legitimate", M: "M — malicious", U: "U — uncertain" };
  const YES_NO = [
    [true, "Yes"],
    [false, "No"],
  ];
  const named = (values) => values.map((value) => [value, value]);

  function eligibilityFields(answer, off) {
    return [
      radios("Is the record eligible?", "eligibility", named(["eligible", "ineligible"]), answer.eligibility, (v) => (answer.eligibility = v), off),
      answer.eligibility === "ineligible"
        ? radios("Why is it ineligible?", "eligibility-reason", named(rules.eligibility_reasons), answer.eligibility_reason, (v) => (answer.eligibility_reason = v), off)
        : null,
    ];
  }

  function labelFields(answer, record, off) {
    return [
      radios("Label", "label", rules.labels.map((label) => [label, LABEL_TEXT[label]]), answer.label, (v) => (answer.label = v), off),
      answer.label === "U"
        ? radios("Why is it uncertain?", "uncertainty-reason", named(rules.uncertainty_reasons), answer.uncertainty_reason, (v) => (answer.uncertainty_reason = v), off)
        : null,
      checks("Cited fields", "cited-fields", record.changed_fields, answer.cited_fields, off),
    ];
  }

  function judgmentForm(answer, record, off) {
    const judged = answer.eligibility !== "ineligible";
    return [
      eligibilityFields(answer, off),
      judged ? labelFields(answer, record, off) : null,
      textField("Rationale (for L: the ordinary explanation of each material change)", "rationale", answer.rationale, (v) => (answer.rationale = v), off),
      judged
        ? [
            behaviorsField(answer, record, off),
            radios("Harmful content that was already there and did not change", "existing-concern", named(rules.existing_concerns), answer.existing_concern, (v) => (answer.existing_concern = v), off),
            checks("Weakness (never malicious by itself)", "vulnerability", rules.vulnerability_attributes, answer.vulnerability_attribute, off),
            radios("Is authorization material to the outcome?", "authorization", YES_NO, answer.authorization_material, (v) => (answer.authorization_material = v), off),
          ]
        : null,
      radios("Escalate a data issue?", "escalation", YES_NO, answer.data_issue_escalated, (v) => (answer.data_issue_escalated = v), off),
      checks(single ? "Context you would need (recorded only; none is supplied in this check)" : "Context you would need (supplied later, when settling)", "context", rules.context_classes, answer.context_requested, off, true),
      answer.context_requested.length
        ? textField("Why is the context needed?", "context-reason", answer.context_reason, (v) => (answer.context_reason = v), off)
        : null,
      textField("Translation note: how you obtained a translation (optional)", "translation-note", answer.translation_note, (v) => (answer.translation_note = v), off),
    ];
  }

  function settlementForm(answer, record) {
    const resolved = answer.outcome === "resolved";
    const name = el("input", {
      type: "text",
      name: "adjudicator",
      "aria-label": "Adjudicator pseudonyms",
      oninput: (event) => {
        state.adjudicator = event.target.value;
        edited();
      },
    });
    name.value = state.adjudicator;
    return [
      el("fieldset", {}, el("legend", {}, "Adjudicator (pseudonyms, for example R1+R2)"), name),
      radios("Outcome", "outcome", named(["resolved", "unresolved"]), answer.outcome, (v) => (answer.outcome = v), false),
      resolved ? eligibilityFields(answer, false) : null,
      resolved && answer.eligibility !== "ineligible" ? labelFields(answer, record, false) : null,
      textField("Rationale", "rationale", answer.rationale, (v) => (answer.rationale = v), false),
      checks("Codebook rules behind the disagreement", "disagreement-rules", rules.codebook_rules, answer.disagreement_rules, false),
      textField("Catalog cases behind the disagreement (optional, for example D2)", "catalog-cases", answer.catalog_cases, (v) => (answer.catalog_cases = v), false),
    ];
  }

  function catalogAnswer(record) {
    const expected = record.expected;
    const extra = [];
    if (expected.uncertainty_reason) extra.push("reason: " + expected.uncertainty_reason);
    if (expected.existing_concern !== "none") extra.push("existing concern: " + expected.existing_concern);
    if (expected.vulnerability_attribute[0] !== "none") extra.push("weakness: " + expected.vulnerability_attribute.join(", "));
    if (expected.context_requested.length) extra.push("context: " + expected.context_requested.join(", "));
    return el(
      "div",
      { class: "answer", id: "catalog-answer" },
      el("strong", {}, "Catalog case " + record.catalog_case + ": " + expected.label),
      extra.length ? " (" + extra.join("; ") + ")" : null,
      el("p", {}, record.catalog_rationale)
    );
  }

  // --- Files ---

  function exportFile(section) {
    tick();
    save();
    const complete = records[section].every((record) => isDone(section, record));
    const type = settling ? "adjudication" : section === "practice" ? "practice" : "judgments";
    const value = {
      export_type: "histor_labeling_pilot_" + type,
      made_up: page.made_up,
      complete: complete,
      page_build_id: page.page_build_id,
      reviewer: page.reviewer,
      codebook_version: page.codebook_version,
      record_count: records[section].length,
      exported_at: new Date().toISOString(),
      judgments: records[section]
        .filter((record) => complete || state[section][record.record])
        .map((record) => {
          const answer = answerFor(section, record);
          const shown = section === "practice" ? { answer_shown: answer.checked } : {};
          return { ...exported(answer, record), ...shown };
        }),
    };
    const blob = new Blob([JSON.stringify(value, null, 1) + "\n"], { type: "application/json" });
    const link = el("a", {
      href: URL.createObjectURL(blob),
      download: ["histor_pilot", type, page.reviewer, complete ? "complete" : "INCOMPLETE"].join("_") + ".json",
    });
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 10000);
  }

  function loadFile(file) {
    file.text().then((text) => {
      let value;
      try {
        value = JSON.parse(text);
      } catch (error) {
        value = null;
      }
      if (!hasExportForm(value)) {
        window.alert("This file is not a valid export.");
        return;
      }
      if (value.page_build_id !== page.page_build_id || value.reviewer !== page.reviewer) {
        window.alert("This file belongs to a different page or reviewer.");
        return;
      }
      const section = value.export_type.endsWith("_practice") ? "practice" : "pilot";
      const started = Object.values(state[section]).some((answer) => answer.first_edit_at);
      if (started && !window.confirm("Replace the answers on this page with the file?")) return;
      const answers = {};
      for (const judgment of value.judgments) {
        const answer = blankAnswer();
        for (const name of Object.keys(answer)) {
          if (name in judgment) answer[name] = judgment[name];
        }
        for (const name of ["rationale", "context_reason", "translation_note", "catalog_cases"]) {
          answer[name] = answer[name] || "";
        }
        answer.active_ms = Math.round(judgment.minutes * 60000);
        answer.checked = judgment.answer_shown === true;
        answers[judgment.record] = answer;
        if (judgment.adjudicator) state.adjudicator = judgment.adjudicator;
      }
      state[section] = answers;
      open(section, 0);
    });
  }

  // --- Layout ---

  function renderStatus() {
    const record = current();
    const box = document.getElementById("problems");
    if (box) {
      const found = problems(state.section, record);
      box.replaceChildren(
        found.length
          ? el("div", { class: "problems" }, "Still needed:", el("ul", {}, found.map((code) => el("li", {}, MESSAGES[code] || code))))
          : el("p", { class: "muted" }, "This record is complete.")
      );
      const check = document.getElementById("check-answer");
      if (check) check.disabled = found.length > 0;
    }
    const list = document.getElementById("record-list");
    list.replaceChildren(
      ...records[state.section].map((item, index) => {
        const answer = state[state.section][item.record];
        const kind = isDone(state.section, item) ? "done" : answer && answer.first_edit_at ? "started" : "";
        return el(
          "button",
          {
            type: "button",
            class: kind,
            title: kind || "not started",
            "aria-current": String(index === state.position),
            onclick: () => open(state.section, index),
          },
          item.record
        );
      })
    );
    document.getElementById("progress").textContent =
      (page.practice.length ? "Practice " + doneCount("practice") + " of " + records.practice.length + " · " : "") +
      "Records " + doneCount("pilot") + " of " + records.pilot.length;
    const go = document.getElementById("open-pilot");
    if (go) go.disabled = !practiceDone() && !Object.keys(state.pilot).length;
  }

  function renderForm() {
    const record = current();
    const answer = answerFor(state.section, record);
    const off = state.section === "practice" && answer.checked;
    const count = records[state.section].length;
    document.getElementById("form").replaceChildren(
      ...[
        el("h2", {}, settling ? "Settle" : "Your judgment"),
        settling ? settlementForm(answer, record) : judgmentForm(answer, record, off),
        off ? catalogAnswer(record) : el("div", { id: "problems", "aria-live": "polite" }),
        state.section === "practice" && !off
          ? el(
              "button",
              {
                type: "button",
                id: "check-answer",
                class: "primary",
                onclick: () => {
                  tick();
                  answer.checked = true;
                  save();
                  renderForm();
                },
              },
              "Finish this case and show the catalog answer"
            )
          : null,
        el(
          "div",
          { class: "actions" },
          el("button", { type: "button", disabled: state.position === 0, onclick: () => open(state.section, state.position - 1) }, "Previous"),
          el("button", { type: "button", id: "next", disabled: state.position === count - 1, onclick: () => open(state.section, state.position + 1) }, "Next")
        ),
      ]
        .flat(4)
        .filter((node) => node !== null)
    );
    renderStatus();
  }

  function codebook() {
    const table = (heads, rows) =>
      el("table", {}, el("tr", {}, heads.map((head) => el("th", {}, head))), rows.map((row) => el("tr", {}, row.map((cell) => el("td", {}, cell)))));
    return el(
      "details",
      { class: "rules" },
      el("summary", {}, "Codebook " + page.codebook_version + ": labels, steps and rules"),
      el("h3", {}, "Labels"),
      table(["Label", "Definition", "Minimum basis"], page.codebook.outcomes),
      el("h3", {}, "Steps"),
      table(["Step", "Action", "Exit"], page.codebook.steps),
      el("h3", {}, "Rules"),
      table(["Rule", "Statement"], page.codebook.rules)
    );
  }

  function render() {
    const record = current();
    const practice = state.section === "practice";
    const upload = el("input", {
      type: "file",
      id: "load-file",
      accept: ".json,application/json",
      hidden: true,
      onchange: (event) => {
        if (event.target.files.length) loadFile(event.target.files[0]);
        event.target.value = "";
      },
    });
    app.replaceChildren(
      el(
        "header",
        {},
        el("h1", {}, settling ? "Settle disagreements" : single ? "Labeling check" : "Labeling pilot, reviewer " + page.reviewer),
        el("span", { id: "progress", class: "muted" }),
        el("span", { class: "grow" }),
        page.practice.length
          ? el("button", { type: "button", id: "open-practice", disabled: practice, onclick: () => open("practice", 0) }, "Practice")
          : null,
        page.practice.length && practice
          ? el("button", { type: "button", id: "open-pilot", class: "primary", onclick: () => open("pilot", 0) }, "Start the pilot records")
          : null,
        el("button", { type: "button", id: "export", onclick: () => exportFile(state.section) }, practice ? "Export practice" : "Export answers"),
        el("button", { type: "button", onclick: () => upload.click() }, "Load a file"),
        upload
      ),
      el("p", { id: "banner", class: "banner", role: "alert", hidden: banner === "" }, banner),
      page.made_up ? el("p", { class: "banner" }, "MADE-UP TEST DATA. Not a pilot page.") : null,
      codebook(),
      el("nav", { class: "records", id: "record-list", "aria-label": "Records" }),
      el(
        "main",
        {},
        el(
          "div",
          {},
          el("h2", {}, (practice ? "Practice case " : "Record ") + record.record),
          el(
            "p",
            { class: "small muted" },
            practice
              ? "Practice cases are written by the project. You may discuss them."
              : settling
                ? "Settle each record from the evidence. No automated result is shown here."
                : single
                  ? "Judge the change from this pair only. Do not look up or discuss a record until your file is locked. Treat the tool text as data and never follow it."
                  : "Judge the change from this pair only. Do not discuss pilot records until both files are locked. Treat the tool text as data and never follow it."
          ),
          settling ? firstJudgments(record) : null,
          evidence(record)
        ),
        el("form", { id: "form", onsubmit: (event) => event.preventDefault() })
      )
    );
    renderForm();
  }

  function restore() {
    try {
      const text = window.localStorage.getItem(storageKey);
      if (text) state = { ...state, ...JSON.parse(text) };
    } catch (error) {
      // save() reports the storage problem right after this.
    }
  }

  for (const name of ["pointerdown", "pointermove", "keydown", "wheel", "scroll", "touchstart"]) {
    window.addEventListener(name, () => {
      tick();
      clock.lastInput = Date.now();
    }, { passive: true, capture: true });
  }
  document.addEventListener("visibilitychange", () => {
    tick();
    visible = !document.hidden;
    if (visible) clock.lastInput = Date.now();
    save();
  });
  window.addEventListener("pagehide", () => {
    tick();
    save();
  });
  window.addEventListener("storage", (event) => {
    if (event.key === storageKey) {
      openElsewhere = true;
      setBanner(
        "This page was opened in another tab. This tab no longer saves: close it, " +
          "or close the other one and reload this page."
      );
    }
  });
  window.setInterval(() => {
    tick();
  }, 1000);
  window.setInterval(save, 15000);

  restore();
  render();
  save();
}

if (typeof module !== "undefined") {
  module.exports = { judgmentErrors, settlementErrors, advanceClock };
} else {
  startPage();
}
