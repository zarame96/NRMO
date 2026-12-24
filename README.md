# NRMO — Non-Ruin Maximizing Objective

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.22018104.svg)](https://doi.org/10.5281/zenodo.22018104)

破滅を避け、前へ。停滞も死。

個人開発の意思決定フレームワークの理論一式。破滅（吸収状態）を避ける制約の内側で前進を最大化する。破滅には二種類ある——散る破滅（True Ruin、絶対・単一の終着点）と、腐る破滅（Passive Ruin、回避可能な窓が開いている間に、それを閉じる選択をしてしまうこと）。

## 最新版
**NRMO Integrated System v7.4**（`NRMOIntegrated/NRMO_Integrated_System_v7_4.pdf`）が現在の正式版（publication of record、2026-12-10指定）。v7.3.1 に規範の Part XVII「分野ごとの生涯破滅予算」を加え、`NORMATIVE_CANON.md` に §13 を追加した。挙動が変わる版（`NRMOIntegrated/docs/V7_4_ADOPTION_DECISION.md`）。v7.3.1（v7.3 + Part VII/V 正誤表）は直前版として、v7.3（2026-09-23指定）と v7.2 / v7.2 rev2 はそれ以前の版・歴史的ベースラインとして、そのまま保存されている。

## 構成
- `NRMOIntegrated/` — 理論文書（LaTeX/PDF）、シミュレーション、開発履歴、憲法・仕様書
  - `source/origin_2025-12-20/`、`source/origin_2025-12-23/` — NRMO の原型（2025年12月の最初期の論文と、その拡張の NRMO+ 論文）。原文のまま保存した歴史資料で、現在の規則ではない
- `ORIGIN.md` — NRMO の由来（Passive Pattern、Type ZERO から NRMO まで）
- `research/` — 検証・調査資料

実装（React/TypeScript PWA・Pythonエンジン）は別リポジトリ `DecisionCompass` で管理。

## v7.2の変更点
TimeHorizonLayerをNRMO CORE内部に統合。従来はdisplay-only(判定に無関与)だった多horizon評価を、実際の判定(veto)に反映させる改訂を行った。旧v7.1の設計は`NRMOIntegrated/archive/ch27_time_horizon_v7_1.tex`に保存。


## v7.2.1の変更点
Passive Ruin検知(v7.2)を実際にコードとして動かして検証したところ、長期horizon(20年)で検知感度が崩壊する問題を発見。差分方式(diff-in-diff)への変更で緩和した。詳細は`NRMOIntegrated/docs/v72_1_validation_record.md`。

## v7.4の変更点
一回ごとの破滅確率の上限は、一生の上限にならない（1% を 70 回で約 50%）。そこで分野ごと（健康・お金・人間関係・仕事）に生涯の破滅予算を持ち、年に一度切り出し、月に一度確かめる。生涯予算は増やせず、貯金は 1 年分まで、前借りなし、毎年の配分はゼロにしない。予算は許容集合を締めるだけで、前進が残らなければ保留（HOLD）。何を見ているか・何をしたいか・次に何が起きるかを必ず示す。既定値は一般統計から（お金は年 0.07%）。お金は露出から破滅確率に換える表で、年齢に応じた「立て直せる大きさ」までの露出上限として働く。数値実験では一生の破滅確率が 10.2% → 0.0%。実装は DecisionCompass（お金の分野）。正本は Part XVII と `NORMATIVE_CANON.md` §13。

## v7.3.1の変更点
v7.3 の全文をそのまま含み、Part VII の直後に「Part VII / Part V の正誤表」を1章加えた。定理の証明・数値・主張・実験の誤りと言い過ぎ（E1〜E9、第2レビューの A1〜A5）を記録する非規範の監査記録で、Part VII / V の本文は書き換えていない。挙動・閾値・手順は変わらず、`NORMATIVE_CANON.md` も変更していない。生涯破滅予算の台帳は v7.4 への提案として別建て。

## v7.3の変更点
NRMO v7.3 の運用仕様（Governance Kernel / Decision Support Specification）を新しい Part XVI「Production Contract Integration」として統合した。v7.3 原本（`NRMOIntegrated/source/v7.3/original/`）を Normative Canon および v7.2 / v7.2.1 と突き合わせて整理したもので、空の `A_allowed` なら HOLD、Norn の責務とドリフト分類、10段階の評価手順、標準出力フォーマット（A/B/C の3候補提示を含む）などを明文化している。Part I–XV は v7.2 / v7.2.1 の内容をそのまま引き継ぎ、`NORMATIVE_CANON.md` は変更していない。行ごとの対応は`NRMOIntegrated/docs/V7_3_DIFFERENTIAL_TABLE.md`、正式版指定の記録は`NRMOIntegrated/docs/V7_3_PUBLICATION_OF_RECORD_DECISION.md`。

## 状態
公開。未完成のまま、次に委ねる。

License: MIT。

---

## English

A personally developed decision theory framework. Its core idea: maximize forward progress within the constraint of avoiding ruin (an absorbing failure state). There are two kinds of ruin — True Ruin (a single, absolute terminal state) and Passive Ruin (choosing, while an avoidability window is still open, an action that closes it).

### Current version
**NRMO Integrated System v7.4** (`NRMOIntegrated/NRMO_Integrated_System_v7_4.pdf`) is the current publication of record (designated 2026-12-10). It is v7.3.1 plus the normative Part XVII, Lifetime Ruin Budget per Domain, and adds §13 to `NORMATIVE_CANON.md`; it changes behaviour (`NRMOIntegrated/docs/V7_4_ADOPTION_DECISION.md`). v7.3.1 (v7.3 plus the Part VII/V erratum) is preserved as the preceding publication, v7.3 (designated 2026-09-23) and v7.2 / v7.2 rev2 as historical baseline material.

### Contents
- `NRMOIntegrated/` — Theory documents (LaTeX/PDF), simulations, development history, constitution and specifications
  - `source/origin_2025-12-20/`, `source/origin_2025-12-23/` — The origin papers of NRMO (the earliest paper and its NRMO+ extension, December 2025), preserved verbatim as historical, non-normative material
- `ORIGIN.md` — Where NRMO came from (from Passive Pattern and Type ZERO to NRMO; in Japanese)
- `research/` — Validation and research materials

The implementation (React/TypeScript PWA + Python engine) is maintained in a separate repository, `DecisionCompass`.

### v7.2 changes
TimeHorizonLayer is now integrated into NRMO CORE itself. The previously display-only, multi-horizon evaluation now participates directly in the veto decision. The prior v7.1 design is preserved at `NRMOIntegrated/archive/ch27_time_horizon_v7_1.tex`.


### v7.2.1 changes
Running the v7.2 Passive Ruin detector for the first time revealed a long-horizon (20-year) sensitivity collapse. Mitigated via a delta-based (diff-in-diff) redesign. See `NRMOIntegrated/docs/v72_1_validation_record.md`.

### v7.4 changes
A per-decision bound on ruin is not a lifetime bound (1% seventy times is about 50%). NRMO now keeps a lifetime ruin budget per domain (health, money, relationships, work), cut out yearly and checked monthly. The lifetime budget never grows; carry-over is at most one year; no borrowing; the yearly allowance is never zero. The budget only narrows the admissible set; if no forward action remains, the result is HOLD. Every budget number is shown with what it sees, what it aims for and what happens next. Defaults come from general statistics (money: 0.07% a year). For money, a table converts exposure to ruin probability, so the budget works as an exposure cap up to what can be rebuilt at a given age. In the numerical experiment, lifetime ruin falls from 10.2% to 0.0%. Implemented in DecisionCompass (money domain). Normative text: Part XVII and `NORMATIVE_CANON.md` §13.

### v7.3.1 changes
Contains the full v7.3 text unchanged and adds one chapter directly after Part VII: the Erratum for Part VII and Part V. It is a non-normative audit record of errors and overstatements in proofs, figures, statements and experiments (E1–E9, second-review A1–A5); Part VII/V themselves are not rewritten. No behaviour, threshold or procedure changes, and `NORMATIVE_CANON.md` is unchanged. The lifetime ruin-budget ledger remains a separate v7.4 proposal.

### v7.3 changes
The NRMO v7.3 operational specification (Governance Kernel / Decision Support Specification) is integrated as a new Part XVI, "Production Contract Integration". It reconciles the located v7.3 original (`NRMOIntegrated/source/v7.3/original/`) against the Normative Canon and v7.2 / v7.2.1, and makes explicit rules such as HOLD on an empty `A_allowed`, Norn's responsibilities and drift classes, the ordered 10-step evaluation, and the standard output format (including the default A/B/C three-candidate presentation). Parts I–XV carry forward v7.2 / v7.2.1 content, and `NORMATIVE_CANON.md` is unchanged. See `NRMOIntegrated/docs/V7_3_DIFFERENTIAL_TABLE.md` for the row-by-row reconciliation and `NRMOIntegrated/docs/V7_3_PUBLICATION_OF_RECORD_DECISION.md` for the publication-of-record decision.

### Status
Public. Released unfinished, to be carried forward by whoever finds it.

License: MIT.
