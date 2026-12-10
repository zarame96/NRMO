# NRMO v7.3.1 — Publication of Record Decision

**Decision date:** 2026-12-10.
**Decision maker:** Human Sovereign (repository owner, `zarame96`),
recorded in chat directly to this session ("NRMO Version 更新を").
**Decision:** NRMO Integrated System **v7.3.1** is created and becomes the
current **publication of record**.
**Superseded publication-of-record status:** NRMO Integrated System v7.3
(designated 2026-09-23).
**Preservation rule:** v7.3 (`NRMO_Integrated_System_v7_3.tex` / `.pdf`)
remains fully preserved, unmodified, as the immediately preceding
publication. Nothing in it is deleted or rewritten.
**Basis:** `docs/PART7_ERRATUM_V7_3_1_PLAN.md` (the v7.3.1 plan, §3 items
1–3), `docs/PART7_MATH_ERRATA.md` (decided sections), Issues #28–#34 and
the second review of 2026-12-09.

---

## 1. What v7.3.1 is

v7.3 plus one non-normative chapter: **"Erratum for Part VII and Part V:
Mathematical Audit of v7.3"** (`errata/ch_part7_math_erratum.tex`),
inserted directly after Part VII. It records errors and overstatements in
the proofs, numerical values, statements and experiments of Part VII and
Part V (E1–E9, second-review corrections A1–A5).

- Part VII and Part V themselves are **not edited**. Where they and the
  erratum disagree, the erratum is the audit correction.
- **No behavioural change.** No threshold, procedure or implementation
  requirement changes (E4-5 keeps the formula and corrects the reading of
  the conditions only).
- `NORMATIVE_CANON.md` is unchanged.
- The lifetime ruin-budget ledger remains a **v7.4 proposal** and is not
  part of v7.3.1.

## 2. Answers to the plan's open questions (§3)

1. **Create v7.3.1:** yes (this decision).
2. **v7.3.1 replaces v7.3 as publication of record:** yes, following the
   plan's recommendation — a publication of record that omits known,
   documented errors would otherwise carry authority. v7.3 is preserved.
3. **Part XVI consistency guard:** Part XVI is byte-identical in v7.3.1
   (same `parts/part16_v73_production_contract.tex`), so
   `tools/check_v73_consistency.py` covers both builds unchanged.

## 3. Files

| File | Change |
|---|---|
| `NRMO_Integrated_System_v7_3_1.tex` (new) | Copy of the v7.3 master. Title, date, PDF metadata and running head say v7.3.1; adds the v7.3.1 Build Notice and `\input{errata/ch_part7_math_erratum.tex}` after Part VII. The v7.3 master's header comment is kept verbatim as lineage. |
| `frontmatter/v731_build_notice.tex` (new) | What is new, what is unchanged, limits. Included only by the v7.3.1 master. |
| `NRMO_Integrated_System_v7_3_1.pdf` (new) | Built with `pdflatex` ×3 + `makeindex`, 547 pages (v7.3: 537). |
| `errata/ch_part7_math_erratum.tex` | Header comment only: now `\input` by v7.3.1. Body unchanged. |
| `README.md`, `../README.md` | Current publication of record → v7.3.1; v7.3 listed as the preceding publication. |
| `.github/workflows/validate-v73-publication.yml` | Also builds and checks v7.3.1 (the v7.3 checks are kept). |
| `NRMO_Complete_v5_5.pdf`, `NRMO_Integrated_System_v7_2.pdf` | Regenerated because `.tex` sources changed (paired-PDF rule of `build-nrmo-pdf.yml`). Their sources are not edited. |

## 4. Checks run (2026-12-10)

- `pdflatex` fatal errors: 0. Remaining undefined-reference warnings are
  the same pre-existing ones as the v7.3 build.
- `tools/check_pdf_page_bounds.py NRMO_Integrated_System_v7_3_1.pdf`: OK.
- `tools/check_part7_math.py`: 33 checks, all passed.
- `tools/check_v73_original_sources.py`: OK.
- `tools/check_v73_consistency.py`: OK.

## 5. Guardrails

- This is a **publication-identity** decision. It is not an approval of
  the mathematical content of Part VII/V or of the erratum; the erratum
  itself is a text audit with numerical checks, not a formal
  verification or literature cross-check.
- No normative classification changes. Item 5b is not re-opened.
- Does not touch `NORMATIVE_CANON.md`.
- Does not write to `zarame96/DecisionCompass`.
- Adds no v7.4 content.

---

*Recorded under the NRMO Founding Charter's authority order
(`Human Sovereign → Vision → NRMO → Engines → Implementations`).*
