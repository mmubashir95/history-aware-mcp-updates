# Step 08 verification checklist

- [x] Validate source records, row counts, local hashes and candidate population.
- [x] Reconstruct all candidate histories and repeat using the offset index;
  compare all 215,945 records.
- [x] Generate eligibility, duplicate, diversity, scanner, annotation, field,
  distribution, exclusion and scenario artifacts for the full population.
- [x] Validate assembled table and reconcile prior-audit reference counts.
- [x] Compare full repeated assessment, cluster and selected-field records.
- [x] Generate a provisional research report and source/output manifest.
- [x] Run the complete test suite, Ruff and formatting checks.
- [x] Complete the fresh sequential reproduction and compare its final outputs;
  the existing validated index and scanner rescan were reused.
- [x] Count known annotation changes at eligible target pairs and reproduce the
  result; retain unknown coverage and exclude annotation-only events explicitly.
- [x] Count description-only whitespace and ISO-date pattern candidates and
  reproduce the counts without automatically calling them trivial.
- [x] Record the acceptance audit and refresh the manifest after changes;
  remaining methodological and review limitations are recorded there.
- [ ] Obtain independent review and owner decisions on unresolved research rules.

Status: implementation and full-data analysis generated; verification remains
incomplete. The manifest and research report are deliberately marked provisional.
