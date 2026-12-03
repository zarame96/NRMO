# Part VII / Part V 数学修正 — 実装指示書(Opus 推論 → Sonnet 実装)

**対象 Issue:** #28 #29 #30 #31 #32 #33(追跡: #34)
**作成:** 2026-12-03(推論担当: Opus)。**実装担当:** Sonnet。
**状態:** Phase 1 は今すぐ実行可。Phase 2 は Human Sovereign の判断待ち(§6)。

この文書は「何を、どこに、どの数学で直すか」をすべて確定させたものです。実装者は数学を再導出する必要はありません。**ここに書かれた式・数値・文言を写し、§5 の検証を通すこと**が仕事です。疑義があれば実装を止めて報告してください(勝手に数学を変えない)。

---

## 0. 前提として確認済みの事実(実装者は再調査不要)

1. **同じ定理が2か所にある。**
   - Part VII: `NRMOIntegrated/chapters/ch_part7_mathematical_formalisation.tex`(arXiv 版、"Reproduced verbatim" と明記、L22–23)
   - Part V: `NRMOIntegrated/chapters/ch33_theoretical_foundation_v4.tex`(monograph 版、"v4 corrected")
2. **定理3は Part V が既に正しい。** Part V の定理3命題(ch33 L294–312)は (i)(ii)(iii) とも正しく、Correction note(ch33 L284–292)で「v3 の命題は符号が逆だった」と自ら記録している。**Part VII の命題(ch_part7 L456–484)はその修正前の古い版が残ったもの**。
3. **定理1・補題1・定理2・定理4 の誤りは Part V と Part VII の両方にある。**
4. **TeX を変えると CI と出版記録に波及する。**
   - `parts/part7_mathematical.tex` と `parts/part5_theoretical.tex` は `NRMO_Complete_v5_5.tex`(v5.5/v7.2 の歴史的ビルド)と `NRMO_Integrated_System_v7_3.tex`(現行の publication of record)の**両方**から `\input` されている。
   - `.github/workflows/build-nrmo-pdf.yml` は、`NRMOIntegrated/**/*.tex` が1つでも変わると、`NRMO_Complete_v5_5.pdf` と `NRMO_Integrated_System_v7_2.pdf` の**両方が同じ PR で更新されていること**を要求する(されていなければ失敗)。**新規 .tex の追加でも発火する。**
   - v7.3 は "FINAL — PUBLICATION OF RECORD"。本文変更は publication-of-record の変更であり、リポジトリの慣行上 Human Sovereign の決定記録(`docs/V7_3_PUBLICATION_*_DECISION.md` 型)が必要。
5. `NORMATIVE_CANON.md` §1: 歴史的資料は破壊せず保存し、権威関係を明示する方針。

**結論(推奨):** 保存資料を書き換えない。Phase 1 で TeX 非接触の正誤表と検証スクリプトを作る。TeX への反映(Phase 2)は判断が出てから別 PR。

---

## 1. Phase 1 のスコープ(今回やること / やらないこと)

### やること
| # | ファイル | 内容 |
|---|---|---|
| D1 | `NRMOIntegrated/docs/PART7_MATH_ERRATA.md`(新規) | §3 の各項目を「誤り → 正しい命題/証明 → 根拠」の形で記載した正誤表 |
| D2 | `NRMOIntegrated/tools/check_part7_math.py`(新規) | §4 の数値主張を assert で検証する標準ライブラリのみのスクリプト |
| D3 | PR 本文 | `Refs #28 #29 #30 #31 #32 #33 #34`(**Fixes は使わない**。TeX 未修正のため Issue は閉じない) |

### やらないこと(スコープガード)
- `NRMOIntegrated/**/*.tex` を一切変更・追加しない(CI §0-4 が発火する)。
- PDF を再生成・変更しない。
- `.github/workflows/` を変更しない。
- Issue を閉じない。Issue へのコメントはユーザーの指示があるときだけ。
- §3 に無い「改善」を加えない(特に定理3の Σ の再設計、#33 の方式選択は著者判断)。

---

## 2. D1 の書式

```
# Part VII / Part V 数学正誤表(v7.3 監査)
状態: 非規範(non-normative)の監査記録。本文は保存資料として変更しない。…
## 適用範囲と権威(§0 の要約)
## 正誤表
### E1 定理1 …(Issue #28)
- 所在: ch_part7 Lxxx–yyy / ch33 Lxxx–yyy
- 誤り:
- 修正後の命題:
- 修正後の証明:
- 検証: check_part7_math.py の該当チェック名
…
## 未解決(著者判断が必要)
## 検証の限界
```
数式は GitHub Markdown の `$...$` / `$$...$$` で書く。行番号は §3 の値を使う(実装前に `grep -n` で再確認し、ずれていれば実際の値に直す)。

---

## 3. 確定した修正内容(写す対象)

### E1 定理1 Ruin Dilution(#28)
- 所在: ch_part7 L177–247(証明 L205–227)/ ch33 L140–181
- **誤り**
  1. 「$\mathbb{E}[\tau_F\mid\tau_F<\infty]$ は有限(有限の既約連鎖の有界到達時間)」— 吸収状態を持つ連鎖は既約でない。履歴依存方針では条件付き期待値は無限になりうる。
  2. ch_part7 (40.6) で $\{\tau_F<\infty\}$ と $\{\tau_F\le T\}$ を混同。
  3. 条件付けは $q=0$ のとき確率0の事象への条件付けになる(本文 "Design choice" 段落が避けたいと言っている問題そのもの)。
- **修正後の命題**($q\in[0,1]$ に拡張。$S$ の有限性も不要)
  > 任意の(履歴依存・確率的)方針 $\pi$ について $q=P_\pi(\tau_F<\infty)\in[0,1]$、$r\le R_{\max}$ とする。このとき $U(\pi)\le(1-q)R_{\max}$。特に $q=1$ なら $U(\pi)\le 0$。
- **修正後の証明**(条件付けを使わない)
  > $t\ge\tau_F$ で $r_t=0$ なので $\sum_{t=0}^{T-1}r_t\le R_{\max}\min(\tau_F,T)$。$\{\tau_F=\infty\}$ 上では $\le R_{\max}T$。よって
  > $$\mathbb{E}_\pi\Big[\tfrac1T\textstyle\sum_{t<T}r_t\Big]\le R_{\max}\,\mathbb{E}\Big[\tfrac{\min(\tau_F,T)}{T}\mathbf 1_{\{\tau_F<\infty\}}\Big]+(1-q)R_{\max}.$$
  > 被積分関数は $\le1$ で、$\{\tau_F<\infty\}$ 上で各点 $\to0$。優収束定理により第1項 $\to0$。$\liminf\le\limsup\le(1-q)R_{\max}$。∎
- (ii) は (i) の自明な系であることを明記(内容は正しい)。
- **含意(注記として書く):** 定理2の $M^*$ では $\theta>0$ の定常方針はすべて $q=1$ なので $U=0$。→ E3-5 と #33 に関係。

### E2 補題1 実行可能性(#29)
- 所在: ch_part7 L271–293 / ch33 L192–213
- **誤り**
  1. 十分条件「$\pi^{\mathrm{hold}}(s)=a^*$ を全状態で使えば軌跡は $s^*$ に留まる」は**初期状態が $s^*$ のときだけ**成立。
  2. **反例:** $S=\{s_0,s^*,s_F\}$、初期状態 $s_0$、$s_0$ の全行動が確率 1/2 で $s_F$ へ。$s^*$ に自己ループがあっても $\Pi_{\mathrm{safe}}(T,0)=\emptyset$(T≥1)。
  3. (A2) は結論とほぼ同値の仮定で、(A3) $\varepsilon>0$ は不要($\varepsilon\ge0$ で成立)。
- **修正後の補題**(制御不変集合;参考文献に既にある Blanchini 1999 の概念)
  > 初期分布を $\mu_0$ とする。$K\subseteq S\setminus S_F$ が存在して (a) $\mathrm{supp}\,\mu_0\subseteq K$、(b) 各 $s\in K$ に行動 $a(s)$ があって $P(K\mid s,a(s))=1$ を満たすとする。このとき定常方針 $\pi^{\mathrm{hold}}(s)=a(s)$ は $P(\tau_F<\infty)=0$ を満たし、全ての $T$ と $\varepsilon\ge0$ について $\pi^{\mathrm{hold}}\in\Pi_{\mathrm{safe}}(T,\varepsilon)$。
- **証明:** $s_0\in K$ a.s. と (b) から帰納法で $s_t\in K$ a.s.(全 $t$)。$K\cap S_F=\emptyset$。∎
- 原文の十分条件は $K=\{s^*\}$、$\mu_0=\delta_{s^*}$ の特殊例であることを書く。
- **付随:** ch_part7 L627 の "Remark~3 of Lemma~1" は存在しない参照(Lemma 1 に Remark が無い)。正誤表に記載。

### E3 定理2 CMDP 分離(#30)
- 所在: ch_part7 L311–437、Discussion L757–764 / ch33 L225–280
- **E3-1 数値:** $\theta^*=(1-0.8^{0.1})/0.3=\mathbf{0.073557}$(≈0.0736)。$0.8^{0.1}=0.977933$(本文の 0.9777 は丸め誤り)。本文の 0.0744 を代入すると $\Omega=0.2021\ne0.200$。修正後 $\Omega(\theta^*,10)=0.200000$。
- **E3-2 期待報酬式 (40.11) は誤り。** 本文式は $\theta=1,T=10$ で 35、正しくは 11.337。**正しい恒等式:**
  > 方針が何であれ(非定常・履歴依存を含む)、時刻 $t$ にリスク行動を取って生存している確率質量を $m_t=\mathbb{E}[\theta_t\mathbf 1_{\{\text{生存}\}}]$ とすると、期待報酬は $m_t pR$、破滅確率の増分は $m_t(1-p)$。ゆえに
  > $$\mathbb{E}[\text{return}_T]=\frac{pR}{1-p}\,\Omega_T(\pi)\qquad(\text{本例で } c=\tfrac{pR}{1-p}=11.667).$$
  > 定常 $\theta$ では $\mathbb{E}[\text{return}_T]=c\,(1-(1-\theta(1-p))^T)$。
  - 報酬の解釈注記: 原文「stays … earning $r=R$」を「生存時に報酬」と読んだ。「リスク行動を選んだ時点で報酬」と読むと $c=R/(1-p)$ になるが、**比例関係と以下の結論はどちらの読みでも不変**。
- **E3-3 「by convexity」は誤り。** $\Omega$ は $\theta$ の**凹**関数。一意性は $\Omega$ の連続・狭義単調増加(中間値の定理)から出る。また**一意なのは定常方針の中でだけ**。非定常方針を含めると $\Omega=b$ を満たす方針はすべて最適。
- **E3-4 KKT 乗数:** $\lambda^*=c=pR/(1-p)\approx11.67$(定数)。$\mathcal L=(c-\lambda)\Omega+\lambda b$ なので、$\lambda=c$ では全方針がラグランジアン最大化解になる(ラグランジアン緩和は退化)。$\lambda>c$ なら $\theta=0$、$\lambda<c$ なら $\theta=1$。
- **E3-5 Remark(Interpretation, ch_part7 L421–429 / ch33 L274–280)の誤り:** 「$U(\pi^*)>0$」は $U$ の定義(無限ホライズン時間平均)では偽。定常 $\theta^*>0$ は $q=1$ なので E1 より $U(\pi^*)\le0$、実際 $U=0$。比較は**有限ホライズンの期待報酬**で行うべき: CMDP $=c\,b=2.3333$、NRMO $=0$。
- **E3-6 Remark(Generality, L431–437)の誤り:** 「全ての $b\in(0,1)$ で $P=b$」は誤り。$b\ge\Omega(1,T)=0.97175$ では制約が効かず $\theta^*=1$。正しくは $P_{\pi^*}(\tau_F\le T)=\min(b,\Omega(1,T))$(>0 は保たれる)。
- **E3-7 Discussion "T2 scope"(L757–764)の式「$\theta^*(1-p)^T\ll1$」は意味をなさない。** CMDP 最適の破滅確率は構成上 $b$。小ハザードでは $b\approx T\theta^*(1-p)$。「実務上の差が消えるのは $b$ が無視できるとき」と書き換える。
- **E3-8 主張の範囲(最重要):** 修正後の命題文を次とする。
  > **定理2′(予算の飽和と零破滅許容).** $M^*$ において $b\in(0,\Omega(1,T))$ とすると、CMDP 最適方針の破滅確率はちょうど $b$、期待報酬は $c\,b$。NRMO($\varepsilon=0$)は $\theta=0$ を選び、破滅確率 0・期待報酬 0。CMDP に $b=0$ を与えると両者は一致する。

  「NRMO は Lagrangian CMDP から strictly separate する」という一般的主張は**削除**。差は手法ではなく予算 $b$ の選び方に由来する、と明記。

### E4 定理3 指数しきい値(#31)
- 所在: ch_part7 L456–484(命題)、L547–558(Remark)、L637–638(Algorithm)/ ch33 L353–360(Remark)、L419–420(Algorithm)
- **E4-1 命題の差し替え:** ch_part7 の (i)(ii)(iii) を **ch33 L294–312 の v4 corrected 版の命題**に置き換えるのが正。正誤表には両者を並べ、「Part VII は Part V で修正済みの v3 命題が残存」と記載。正しい命題:
  - (i) $\Sigma(f)=-\varepsilon_{\mathrm{floor}}+\int_0^1f$(最大化 ⇔ $\int f$ 最大化)
  - (ii) $\sup_{f\in\mathcal F}\int f=\varepsilon_{\mathrm{global}}$、達成されず、$f_\lambda$ が $\lambda\to\infty$ で近づく
  - (iii) $\varepsilon_{\mathrm{global}}-\int f_\lambda=\Delta\big(\tfrac1\lambda-\tfrac{e^{-\lambda}}{1-e^{-\lambda}}\big)=O(\Delta/\lambda)$
- **E4-2 Remark の数値:** 「λ=3 で 33% 未実現」は漸近値。厳密値は $\tfrac13-\tfrac{e^{-3}}{1-e^{-3}}=\mathbf{0.2809}$(28.1%)。Part V・Part VII 両方。
- **E4-3 "canonical" の撤回:** 上限を達成する族は指数族に限らない。例: $g_k(x)=\varepsilon_{\mathrm{floor}}+\Delta(1-(1-x)^k)$ は $\mathcal F$ に属し、$\int g_k=\varepsilon_{\mathrm{floor}}+\Delta\big(1-\tfrac1{k+1}\big)$ で同じく $O(1/k)$ で近づく。一般に $(0,1]$ 上で各点 $\to\varepsilon_{\mathrm{global}}$ な族は優収束定理で上限に近づく。「指数族は上限に近づく族の一例」と弱める。
- **E4-4 未解決として記載のみ(修正しない):** Σ の最大化は $B>0$ の全域で許容リスクを $\varepsilon_{\mathrm{global}}$ に近づける(最も緩い方向)。安全性は $B=0$ の $\varepsilon_{\mathrm{floor}}$ にしか現れない。Σ を「感度」と呼ぶ動機づけは著者確認事項。
- **E4-5 Algorithm 1 の式:** `eps_t` に正規化 $1/(1-e^{-\lambda})$ が無く、$B_t\in[0,1]$ の正規化も未定義。現行式では $\varepsilon_t(B{=}1)=\varepsilon_{\mathrm{floor}}+\Delta(1-e^{-\lambda})$(λ=3 で $0.950\Delta$)。定理3の $f_\lambda$ と一致させるか、差を注記する(どちらにするかは Phase 2 で著者判断)。

### E5 定理4 CVaR(#32)
- 所在: ch_part7 L563–618 / ch33 L364–402
- **E5-1 (i) は正しい。** 一般則 $\mathrm{CVaR}_\alpha(Z)\ge\mathbb E[Z]$ の特殊例と注記。Case A の条件は $\alpha>1-P$ と書くのが正確($\alpha=1-P$ では $\mathrm{VaR}=0$ だが CVaR は両式とも 1 で一致するので結論に影響なし)。
- **E5-2 (ii) の置き換え:**
  > **命題4′.** $Z=\mathbf 1_{\{\tau_F\le T\}}$ について $\mathrm{CVaR}_\alpha(Z)=\min\{1,\,P(Z{=}1)/(1-\alpha)\}$。よって $\varepsilon<1$ のとき $\mathrm{CVaR}_\alpha(Z)\le\varepsilon\iff P_\pi(\tau_F\le T)\le\varepsilon(1-\alpha)$。$S_F$ が吸収的なので $P_\pi(\tau_F\le T)=\sum_{s\in S_F}\sum_a\mu(s,a,T)$ は時間展開した占有測度 $\mu$ の線形関数。したがって「期待報酬最大化 s.t. $\mathrm{CVaR}_\alpha(Z)\le\varepsilon$」は変数 $|S||A|(T+1)$ 個の LP であり、多項式時間で解ける。
- **削除するもの:** 計算量 $O(|S|^2|A|T\log(1/\varepsilon))$(導出なし。具体値は書かず「LP の多項式時間解法」とする)、対数凹性の仮定と "Applicability" 行(証明で未使用)、目的と制約が同じ量の定式化「min CVaR s.t. CVaR ≤ ε」。
- **範囲の注記:** 一般の累積コスト $Z$ では $\mathbb E[\max(Z-v,0)]$ は元の MDP の占有測度の線形関数でない(累積コストで状態拡張が必要、Chow & Pavone)。線形性の主張は破滅指示変数に限定。
- Abstract(L48–49)・Contributions(L86)・Conclusion(L798)の "for log-concave distributions" / "Polynomial-time CVaR tractability" も正誤表で訂正対象として列挙。

### E6 ホライズンのずれ(#33)
- 所在: Definition 40.2(L131–137)、Definition 40.3(L139–147)、Algorithm 1(L631–655)、Introduction(L65–72)
- **事実(正誤表に書く):**
  1. 安全制約は有限 $T$、目的と定理1は無限ホライズン。$\Pi_{\mathrm{safe}}(T,\varepsilon)$ に属しても $q=P(\tau_F<\infty)=1$ でありうる($M^*$ で $\theta>0$ なら常にそう)。
  2. 各決定時の条件付きハザード $h_t$ が $\ge h>0$ で下から押さえられると $P(\tau_F<\infty)=1$。$h_t\le\varepsilon_t$ かつ $\sum_t\varepsilon_t<\infty$ なら $P(\tau_F<\infty)\le\sum_t\varepsilon_t$(和集合上界)、かつ生存確率 $\ge\prod_t(1-\varepsilon_t)>0$。
  3. したがって Algorithm 1 で $\varepsilon_t\ge\varepsilon_{\mathrm{floor}}>0$ を毎期許すと、長期の破滅確率は 1 に近づきうる。これは Introduction(L68–71)が引く Peters (2019) の主張と同じ構造で、**本文内で自己矛盾の形になっている**。
- **選択肢(著者判断。実装者は列挙のみ):** (a) $\varepsilon_{\mathrm{floor}}=0$ とし $B_t\to0$ で許容を閉じる、(b) 累積リスク予算 $\sum_t\varepsilon_t\le\varepsilon_{\mathrm{total}}$ を導入、(c) 保証を「$T$ 期ごと」と明記し長期 $q=1$ の可能性を限界として書く。

### E7 文言の過大表現(#34 にまとめて記載)
- ch_part7 L36 "We prove four results with full rigor"、L788 "proved with full mathematical rigour"、L39–49 の T2/T4 要約 → 正誤表の「本文を改訂する場合の文言修正案」節に列挙(「四つの結果を示す。うち定理2は例示、定理4(ii)は破滅指示変数に限定」)。

---

## 4. D2 `tools/check_part7_math.py` の仕様

- 標準ライブラリのみ(`math`, `random`, `sys`)。`python3 tools/check_part7_math.py` で実行、全通過で `ALL CHECKS PASSED` と exit 0、失敗は内容を表示し exit 1。
- 先頭 docstring に「Part VII/Part V 正誤表(docs/PART7_MATH_ERRATA.md)の数値主張を検証する。本文の値は意図的に誤り値として残している」と書く。
- チェック一覧(許容誤差 `1e-6` 以下、MC は 4σ 以内):

| 名前 | 内容 | 期待値 |
|---|---|---|
| `t2_theta_star` | $(1-0.8^{0.1})/0.3$ | 0.0735574 |
| `t2_omega_at_theta_star` | $\Omega(\theta^*,10)$ | 0.2 |
| `t2_pdf_value_wrong` | $\Omega(0.0744,10)$ が 0.2 から 1e-3 以上ずれる | True |
| `t2_omega_unconstrained` | $1-0.7^{10}$ | 0.9717525 |
| `t2_return_identity_stationary` | θ∈{1,0.5,θ*} で $\sum_t(1-0.3\theta)^{t-1}\theta pR$ と $c\,\Omega$ が一致 | 一致 |
| `t2_pdf_return_formula_wrong` | θ=1 で本文 (40.11) が 35、正値 11.337 | 不一致を確認 |
| `t2_return_identity_nonstationary_mc` | 履歴依存方針 θ_t=clip(0.05+0.1·(リスク回数)+0.03t) で MC(N=200000, seed 固定)、$\mathbb E[\text{return}]$ と $c\hat\Omega$ が一致 | 4σ 以内 |
| `t2_cmdp_return_at_budget` | $c\,b$ | 2.333333 |
| `t3_gap_exact_lambda3` | $1/3-e^{-3}/(1-e^{-3})$ | 0.2809376 |
| `t3_sup_not_inf` | λ=100 で $\int f_\lambda$(Δ=1, floor=0)が 0.99 付近(→1 = 上限) | 0.99 ± 1e-6 |
| `t3_poly_family` | $\int g_k=1-1/(k+1)$ を数値積分(台形 10^5 分割)で確認、k=2,5,20 | 一致 |
| `t4_cvar_bernoulli` | $\mathrm{CVaR}_\alpha=\min(1,P/(1-\alpha))$ を、離散分布の上側 $(1-\alpha)$ 裾平均の直接計算と比較(P∈{0.05,0.3}, α∈{0.5,0.8,0.95}) | 一致 |
| `t4_cvar_ge_p` | 上記全てで CVaR ≥ P | True |
| `e6_positive_hazard_ruin` | ハザード 0.022067 一定で $1-(1-h)^{N}$ が N=10^4 で >0.999999 | True |
| `e6_summable_budget` | $\varepsilon_t=0.01/t^2$ で $\prod(1-\varepsilon_t)$(t≤10^5)が $1-\sum\varepsilon_t$ 以上かつ >0.98 | True |

---

## 5. 実装手順と検証(Sonnet はこの順に実行)

1. `git status` で作業ツリーが clean、ブランチが `ccr-a4ed0d7b-7khfai` であることを確認。
2. §3 の各「所在」行番号を `grep -n` で再確認(ずれていたら実値を使う)。
3. D2 を作成し実行 → `ALL CHECKS PASSED` を確認。**失敗したら §3 の数値ではなく実装を疑い、それでも合わなければ止めて報告。**
4. D1 を作成。各 E 項目に D2 のチェック名を対応付ける。
5. スコープ確認: `git diff --name-only` が `NRMOIntegrated/docs/PART7_MATH_ERRATA.md` と `NRMOIntegrated/tools/check_part7_math.py`(とこの指示書)だけであること。`.tex`・`.pdf`・workflow が含まれていたら中止。
6. `python3 NRMOIntegrated/validate_nrmo_integrated_v72.py --check-provenance` が通ることを確認(CI と同じ)。
   **注意:** このスクリプトは実行のたびに `NRMOIntegrated/validation_results.json` を上書きし、既存の記録(約100行)を消す。実行後は必ず `git checkout -- NRMOIntegrated/validation_results.json` で戻し、**このファイルをコミットしない**。
7. コミット → push → PR #27 の本文に Phase 1 の要約と `Refs #28 … #34` を追記(または新規 PR。ブランチ規則に従う)。

---

## 6. Phase 2(決定済みの事項と、残りの判断待ち)

Human Sovereign が #34 で決める事項:

1. **反映方式**: 案A(本文修正)/ 案B(本文保存 + erratum 章の追加)。推奨は **案B**。→ **2026-12-03 ユーザーが案Bを選択済み**(Phase 1 の成果物は案B の土台)。Part VII は "verbatim" 転載と明記されており、本文修正はその表示と矛盾する。
2. **反映先**: v7.3 の本文(publication of record の変更)か、次版(v7.4 等)か。→ **2026-12-03 決定: v7.3 には入れない(次版へ)**。独立 TeX を `errata/` に作成済み。
3. **CI の扱い**(→ **2026-12-03 決定: 過去版PDFを更新する。実施済み**): 新規 .tex の追加でも `build-nrmo-pdf.yml` が v5.5/v7.2 の PDF 更新を要求する。(a) 歴史的 PDF を再生成してコミットする、(b) 判定条件を「v5.5 ビルドに含まれる .tex の変更」に限定するようワークフローを修正する、のどちらか。
4. E4-4(Σ の動機)、E4-5(Algorithm の式)、E6(累積リスクの方式)の著者判断。

案B の実装(2026-12-03 決定を反映済み): v7.3 には取り込まない。`errata/ch_part7_math_erratum.tex`(章本体)と `errata/PART7_MATH_ERRATUM.tex`(単独ビルド)を作成し、`NRMO_Complete_v5_5.pdf` と `NRMO_Integrated_System_v7_2.pdf` を再生成した(CI の対応PDF更新規則)。次版は `\input{errata/ch_part7_math_erratum.tex}` で取り込める。残りの判断待ちは 4(E4-4、E4-5、E6)と次版の番号。
