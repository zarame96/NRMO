# NRMO v7.4 — Adoption and Publication of Record Decision

**Decision date:** 2026-12-10.
**Decision maker:** Human Sovereign (repository owner, `zarame96`), recorded in chat directly to this
session ("採択します"; scope chosen: adoption record + v7.4 build).
**Decision:** the lifetime ruin budget per domain (`docs/V7_4_LIFETIME_BUDGET_PROPOSAL.md` §0–6b) is
**adopted**. NRMO Integrated System **v7.4** is created and becomes the current **publication of record**.
**Superseded publication-of-record status:** NRMO Integrated System v7.3.1 (designated 2026-12-10).
**Preservation rule:** v7.3.1, v7.3 and earlier masters and PDFs remain unmodified.

---

## 1. What v7.4 is

v7.3.1 plus one **normative** Part: **Part XVII, "Lifetime Ruin Budget per Domain"**
(`parts/part17_v74_lifetime_ruin_budget.tex`), placed after Part XVI, with a v7.4 Build Notice
(`frontmatter/v74_build_notice.tex`).

- **Behavioural change.** The budget narrows the admissible set (tighten-only, over the whole admissible
  set; no forward action left ⇒ HOLD).
- **Canon amended:** `NORMATIVE_CANON.md` §13. The skill package copy (`skill/nrmo/references/NORMATIVE_CANON.md`) is a pinned snapshot and is updated only with a new skill release.
  §1–§12 are unchanged; the governance–execution separation `a_t ∈ A_t` is unchanged.
- Part VII and Part V and the erratum chapter are **not edited**. v7.4 addresses erratum item E6
  (horizon mismatch).

## 2. Defaults adopted (general statistics, per the owner's instruction of 2026-12-10)

| Item | Default |
|---|---|
| Money: yearly budget | 0.07% (personal bankruptcy filings 2024, 76,309 / ~105M adults) |
| Money: lifetime (40 years) | ≈ 2.8% |
| Money: ruin | loss (exposure × loss of position) > recovery capacity R(age) |
| R(age) | (retire − age) / (retire − 22), clipped to 0.05–1; retire 65 |
| Money: exposure→ruin table | proposal §6b.1 (cash / index / single / margin / crypto) |
| Health: voluntary added annual death risk | 1e-4 default, 1e-3 ceiling, < 1e-6 negligible (HSE) |
| Cross-domain | ×1.5 for a year after job loss, then ×1.1 |
| Allocation | equal yearly; carry-over ≤ 1 year; no borrowing; yearly allowance never zero |
| Relationships / work | record only |

The owner may tighten any default at any time; loosening follows the cold-review rule (24 hours).

## 3. Evidence considered

- Numerical experiment (`tools/sim_v74_budget.py`, seed 20261210): lifetime ruin 10.2% under the current
  per-decision rule vs 0.0% under this rule, at a cost of 0.07 in exposure taken (proposal §6b.3).
- Reference implementation: DecisionCompass PR #155 (money domain, private build, on device), with
  unit tests and real on-device engine checks.

## 4. Open after adoption

- Health budget enforcement in applications (defaults adopted; not implemented).
- Cross-domain coupling in applications (default adopted; not implemented).
- Refining the exposure→ruin table and R(age) with better data; adding events rarer than 0.07%/year.
- Proposal §7 robustness experiments (estimation error, age on/off).

## 5. Checks

- `pdflatex` ×3 + `makeindex`: 0 fatal errors; 555 pages; Part XVII in the TOC.
- `tools/check_pdf_page_bounds.py`: no page-boundary overflow.
- `tools/check_part7_math.py`, `tools/check_v73_consistency.py`, `tools/check_v73_original_sources.py`: pass.
- CI: `validate-v73-publication.yml` builds and checks v7.4 as well.
