# v7.3.1 構成案 — Part VII/V 正誤表の取り込み(計画。未実施)

> **追記 (2026-12-10):** Human Sovereign の決定により実施した。記録は `docs/V7_3_1_PUBLICATION_DECISION.md`。§3 の 2 は「v7.3.1 が置き換える (v7.3 は保存)」、3 は「Part XVI は同一ファイルなので既存のガードがそのまま両方を対象にする」。以下の本文は計画時のまま保存する。

**状態:** 計画のみ。**v7.3.1 のビルド・版指定は行っていない。**実施には Human Sovereign の「v7.3.1 を作る」決定が別途必要。
**根拠:** `docs/PART7_MATH_ERRATA.md`(決定済み節)、Issue #28〜#34。
**前例:** `docs/V7_3_PUBLICATION_OF_RECORD_DECISION.md`(版指定は決定記録 + frontmatter + README の組で行われた)。

## 1. v7.3.1 とは何か

- **範囲:** 数学的記述の誤りと言い過ぎの訂正注記(正誤表)を、現行の publication of record に加える**追補版**。
- **挙動は変わらない:** 仕様・実装の閾値や手順は一切変えない(E4-5 は式を保ち条件の読みを直すだけ)。第2レビューの A1〜A5・E8・E9 も記述の訂正だけで、挙動は変わらない。
- **含まれる内容(決定済み):**
  | 内容 | 出典 |
  |---|---|
  | E1〜E3(定理1、補題1、定理2 の訂正) | 正誤表 |
  | E4-1〜E4-3(定理3の命題・数値・「canonical」の撤回) | 正誤表 |
  | E4-4(定理3を命題3′ に格下げ) | 決定4 |
  | E4-5(式は保ち、条件を「$\le$」と読む) | 決定3 |
  | E5(定理4を命題4′ に置換) | 正誤表 |
  | E6(限界の明記。選択肢(c)) | 決定5 |
  | E7(文言の過大表現の訂正) | 正誤表 |
  | A1〜A5(第2レビュー 2026-12-09 の訂正: 報酬の読みを $r(s,a)$ の文字どおりに変更し数値を併記、$M^*$ で全方針 $U=0$、E2 の反例の範囲、E3-6 の境界、命題3′ の $\kappa\to0$ の極限) | 正誤表(第2レビュー) |
  | E8(実験の節: D1 の「57%」→62%、Abstract の範囲を基準ごとに、D3 の主張の弱化、D1 の交絡) | 正誤表(第2レビュー)、新規 Issue |
  | E9(その他: sup ノルム、Design choice、ラグランジアン議論、(A3) と $\varepsilon=0$、Remark の式、Case B の式、Algorithm 1、Part V「self-consistent」、Peters、定式化の欠落、ラグランジアン基準の枠組み) | 正誤表(第2レビュー) |
- **含まれない内容:**
  - 生涯破滅予算の台帳(→ **v7.4 への提案**。挙動が変わり Canon 改訂を伴う)。
  - Part I〜XVI の本文書き換え(案Bの原則: 保存資料は書き換えない)。
  - `NORMATIVE_CANON.md` の変更。
  - DecisionCompass 側のファイルの変更。

## 2. 変更ファイル一覧(実施時)

| # | ファイル | 変更内容 |
|---|---|---|
| 1 | `NRMOIntegrated/NRMO_Integrated_System_v7_3_1.tex`(新規) | `NRMO_Integrated_System_v7_3.tex` の複製。Part VII の直後(`\input{parts/part7_mathematical.tex}` の次)に `\input{errata/ch_part7_math_erratum.tex}` を追加。表題・版表記を v7.3.1 に更新。 |
| 2 | `NRMOIntegrated/frontmatter/` の該当4ファイルの v7.3.1 版 | 版表記・提供経緯(Build Notice、Final Build Statement、Version Manifest、Publication Provenance)に「v7.3 に正誤表1章を追加」と追記。v7.3 の記述は歴史的資料として保存。 |
| 3 | `NRMOIntegrated/docs/V7_3_1_PUBLICATION_DECISION.md`(新規) | 版指定の決定記録(前例の構成に従う)。**Human Sovereign の決定日・決定者を記録する。** |
| 4 | `NRMOIntegrated/README.md`、`README.md` | 現行正式版の記述を v7.3.1 に更新(v7.3 は直前版として保存)。 |
| 5 | `.github/workflows/validate-v73-publication.yml` | v7.3.1 のビルド検証を追加(既存の v7.3 検証は残す)。 |
| 6 | `NRMOIntegrated/NRMO_Integrated_System_v7_3_1.pdf`(新規) | CI と同じ手順で生成。 |
| 7 | `NRMOIntegrated/NRMO_Complete_v5_5.pdf`、`NRMO_Integrated_System_v7_2.pdf` | `.tex` を変更するため、`build-nrmo-pdf.yml` の対応PDF規則により再生成が必要。 |
| 8 | `NRMOIntegrated/tools/check_part7_math.py` | 第2レビューで拡張済み(報酬の2つの読み、E8 の割合など)。v7.3.1 の検証手順に組み込む。 |

## 3. 実施前に確定が必要な事項

1. Human Sovereign が「v7.3.1 を作る」ことを決定する(日付・決定者を `V7_3_1_PUBLICATION_DECISION.md` に記録)。
2. v7.3 が引き続き「publication of record」か、v7.3.1 が置き換えるか。
   - 推奨: **v7.3.1 が置き換える**(正誤表を含まない版が正式版のままだと、既知の誤りを含む版が権威を持つため)。ただし v7.3 は削除せず、歴史的ベースラインとして保存する。
3. `Part XVI` の整合性ガード(`tools/check_v73_consistency.py`)が v7.3.1 を対象にするか。

## 4. 実施手順(承認後)

1. v7.3.1 の `.tex` と frontmatter を作成する(上表 #1〜#2)。
2. `pdflatex` ×3 でビルドし、致命的エラーが 0 であることと、ページ境界ガード(`tools/check_pdf_page_bounds.py`)を確認する。
3. `tools/check_part7_math.py` と `check_v73_original_sources.py`、`check_v73_consistency.py` を実行する。
4. 決定記録と README を更新する(#3〜#4)。
5. 過去版PDF(v5.5/v7.2)を再生成する(#7)。**注意:** 再生成のたびに、前回生成以降に入ったソース変更が PDF に反映される。
6. PR を作り、CI(`build-and-verify`、`validate-v73`、`provenance`)がすべて成功することを確認する。

## 5. v7.4 への提案(別建て。採否は未決)

> **追記 (2026-12-10):** 台帳案は所有者との検討で見直した (使い切ると動けなくなる、見直しで予算が増え続ける等)。現在の案は `docs/V7_4_LIFETIME_BUDGET_PROPOSAL.md` (分野ごとの生涯予算 + 年・月の配分)。以下は当時のまま保存する。

- **生涯破滅予算の台帳:** 実行した行動のリスク上界(命題4′ の CVaR 上界)を累積台帳 $L_t$ に記録し、$\varepsilon_t=\min(\varepsilon_{\max}(B_t),\varepsilon_{\mathrm{total}}-L_{t-1})$ とする。予算切れ後は hold 方針と SAFE_EXIT のみ。
- **要判断:** $\varepsilon_{\mathrm{total}}$ の値、予算切れ後に許容が $\varepsilon_{\mathrm{floor}}$ を下回ることの是非(「麻痺の回避」と「生涯の安全」の優先順位)。
- **必要な作業:** Canon の改訂、Part の新設または拡張、実装仕様(DecisionCompass)の変更提案、台帳の数値検証。
- これは **v7.3.1 には含めない**。

## 6. リスクと注意

- 版指定は publication-identity の決定であり、数学的内容の承認ではない。正誤表自体も本文のみに基づく監査で、形式検証・文献照合は未実施。
- 過去版PDFの再生成は、巻全体の PDF を差し替える大きな変更になる(2026-12-03 の再生成で 511 → 515 ページ)。
- 実装(DecisionCompass)が正規化しない $\varepsilon_{\max}$ を使っているかは未確認。E4-5 の読みの前提になっている。
