# Part VII / Part V 数学正誤表(v7.3 監査)

**状態:** 非規範(non-normative)の監査記録。本文(TeX)は保存資料として**変更しない**。
**対象 Issue:** #28 #29 #30 #31 #32 #33(追跡: #34)
**検証スクリプト:** `NRMOIntegrated/tools/check_part7_math.py`(`python3 tools/check_part7_math.py` → `ALL CHECKS PASSED`)

## 適用範囲と権威

- 対象は同じ定理を載せた2つの章。
  - **Part VII**: `NRMOIntegrated/chapters/ch_part7_mathematical_formalisation.tex`(arXiv 版。冒頭で "Reproduced verbatim" と明記)
  - **Part V**: `NRMOIntegrated/chapters/ch33_theoretical_foundation_v4.tex`(monograph 版 "v4 corrected")
- 両章は `NRMO_Complete_v5_5.tex`(歴史的ビルド)と `NRMO_Integrated_System_v7_3.tex`(現行の publication of record)の両方に含まれる。
- `NORMATIVE_CANON.md` §1 に従い、歴史的資料は破壊せず保存し、権威関係を明示する。この正誤表は本文を上書きしない。本文と食い違う箇所は、この正誤表の側を**監査上の訂正**として読む。
- **方針:** 案B(本文は保存し、正誤表として追記)。反映先・CI・E4-4・E4-5・E6・版番号は決定済み(「決定済み」節)。
- 以下の「検証」欄は `tools/check_part7_math.py` のチェック名。

---

## 正誤表

### E1 定理1 Ruin Dilution(Issue #28)

- **所在:** ch_part7 L177–247(証明 L205–227)/ ch33 L140–181
- **誤り**
  1. 「$\mathbb{E}[\tau_F\mid\tau_F<\infty]$ は有限(有限の既約連鎖の有界到達時間)」は誤り。吸収状態を持つ連鎖は既約でない。履歴依存の方針では条件付き期待値が無限になりうる。
  2. ch_part7 (40.6) で $\{\tau_F<\infty\}$ と $\{\tau_F\le T\}$ を混同している。
  3. 条件付けは $q=0$ のとき確率0の事象への条件付けになる。本文 "Design choice" 段落が避けたいと言っている問題そのもの。
- **修正後の命題**($q\in[0,1]$ に拡張。$S$ の有限性も不要)

  > 任意の(履歴依存・確率的)方針 $\pi$ について $q=P_\pi(\tau_F<\infty)\in[0,1]$、$r\le R_{\max}$ とする。このとき $U(\pi)\le(1-q)R_{\max}$。特に $q=1$ なら $U(\pi)\le0$。

- **修正後の証明**(条件付けを使わない)

  $t\ge\tau_F$ で $r_t=0$ なので $\sum_{t=0}^{T-1}r_t\le R_{\max}\min(\tau_F,T)$。$\{\tau_F=\infty\}$ 上では $\le R_{\max}T$。よって

  $$\mathbb{E}_\pi\Big[\tfrac1T\textstyle\sum_{t<T}r_t\Big]\le R_{\max}\,\mathbb{E}\Big[\tfrac{\min(\tau_F,T)}{T}\mathbf 1_{\{\tau_F<\infty\}}\Big]+(1-q)R_{\max}.$$

  被積分関数は $\le1$ で、$\{\tau_F<\infty\}$ 上で各点 $\to0$。優収束定理により第1項は $\to0$。ゆえに $\liminf\le\limsup\le(1-q)R_{\max}$。∎
- (ii) は (i) の自明な系であり、内容は正しい。
- **含意:** 定理2の $M^*$ では $\theta>0$ の定常方針はすべて $q=1$ なので $U=0$(E3-5、E6 に関係)。
- **検証:** `e6_positive_hazard_ruin`(一定ハザードで長期の破滅確率が1に近づく)

### E2 補題1 実行可能性(Issue #29)

- **所在:** ch_part7 L271–293 / ch33 L192–213
- **誤り**
  1. 十分条件「$\pi^{\mathrm{hold}}(s)=a^*$ を全状態で使えば軌跡は $s^*$ に留まる」は、**初期状態が $s^*$ のときだけ**成立する。
  2. **反例:** $S=\{s_0,s^*,s_F\}$、初期状態 $s_0$、$s_0$ の全行動が確率 1/2 で $s_F$ へ遷移する。$s^*$ に自己ループがあっても、$T\ge1$ で $\Pi_{\mathrm{safe}}(T,0)=\emptyset$。
  3. (A2) は結論とほぼ同値の仮定で、補題の内容が薄い。(A3) $\varepsilon>0$ は不要($\varepsilon\ge0$ で成立する)。
- **修正後の補題**(制御不変集合。参考文献にある Blanchini 1999 の概念)

  > 初期分布を $\mu_0$ とする。$K\subseteq S\setminus S_F$ が存在して (a) $\mathrm{supp}\,\mu_0\subseteq K$、(b) 各 $s\in K$ に行動 $a(s)$ があって $P(K\mid s,a(s))=1$ を満たすとする。このとき定常方針 $\pi^{\mathrm{hold}}(s)=a(s)$ は $P(\tau_F<\infty)=0$ を満たし、全ての $T$ と $\varepsilon\ge0$ について $\pi^{\mathrm{hold}}\in\Pi_{\mathrm{safe}}(T,\varepsilon)$。

- **証明:** $s_0\in K$ a.s. と (b) から、帰納法で全ての $t$ について $s_t\in K$ a.s.。$K\cap S_F=\emptyset$ なので $\tau_F=\infty$ a.s.。∎
- 原文の十分条件は $K=\{s^*\}$、$\mu_0=\delta_{s^*}$ の特殊例である。
- **付随:** ch_part7 L627 の "Remark~3 of Lemma~1" は存在しない参照(Lemma 1 に Remark が無い)。
- **検証:** 数値チェックの対象外(論理上の反例)。

### E3 定理2 CMDP 分離(Issue #30)

- **所在:** ch_part7 L311–437、Discussion L757–764 / ch33 L225–280
- **E3-1 数値の誤り.** $\theta^*=(1-0.8^{0.1})/0.3=\mathbf{0.073557}$(≈0.0736)。$0.8^{0.1}=0.977933$(本文の 0.9777 は丸めの誤り)。本文の 0.0744 を代入すると $\Omega=0.2021\ne0.200$。修正後は $\Omega(\theta^*,10)=0.200000$。
  - 検証: `t2_theta_star`、`t2_omega_at_theta_star`、`t2_pdf_value_wrong`
- **E3-2 期待報酬式 (40.11) の誤り.** 本文の式は $\theta=1,T=10$ で 35、正しい値は 11.337。**正しい恒等式:**

  > 方針が何であれ(非定常・履歴依存を含む)、時刻 $t$ にリスク行動を取って生存している確率質量を $m_t=\mathbb{E}[\theta_t\mathbf 1_{\{\text{生存}\}}]$ とすると、期待報酬の増分は $m_t\,pR$、破滅確率の増分は $m_t(1-p)$。ゆえに
  > $$\mathbb{E}[\text{return}_T]=\frac{pR}{1-p}\,\Omega_T(\pi)\qquad\Big(\text{本例で } c=\tfrac{pR}{1-p}=11.667\Big).$$
  > 定常 $\theta$ では $\mathbb{E}[\text{return}_T]=c\,\big(1-(1-\theta(1-p))^T\big)$。

  - 報酬の読み方の注記: 原文「stays … earning $r=R$」を「生存時に報酬」と読んだ。「リスク行動を選んだ時点で報酬」と読むと $c=R/(1-p)$ になる。**比例関係と以下の結論は、どちらの読みでも不変。**
  - 検証: `t2_return_identity_stationary`、`t2_pdf_return_formula_wrong`、`t2_return_identity_nonstationary_mc`
- **E3-3 「by convexity」の誤り.** $\Omega$ は $\theta$ の**凹**関数。一意性は $\Omega$ の連続・狭義単調増加(中間値の定理)から出る。また一意なのは**定常方針の中でだけ**。非定常方針を含めると、$\Omega=b$ を満たす方針はすべて最適。
- **E3-4 KKT 乗数.** $\lambda^*=c=pR/(1-p)\approx11.67$(定数)。$\mathcal L=(c-\lambda)\Omega+\lambda b$ なので、$\lambda=c$ では全方針がラグランジアン最大化解になる(ラグランジアン緩和は退化)。$\lambda>c$ なら $\theta=0$、$\lambda<c$ なら $\theta=1$。
- **E3-5 Remark(Interpretation)の誤り**(ch_part7 L421–429 / ch33 L274–280)。「$U(\pi^*)>0$」は、$U$ の定義(無限ホライズンの時間平均)では偽。定常 $\theta^*>0$ は $q=1$ なので E1 より $U(\pi^*)\le0$、実際は $U=0$。比較は**有限ホライズンの期待報酬**で行うべき: CMDP $=c\,b=2.3333$、NRMO $=0$。
  - 検証: `t2_cmdp_return_at_budget`
- **E3-6 Remark(Generality)の誤り**(ch_part7 L431–437)。「全ての $b\in(0,1)$ で $P=b$」は誤り。$b\ge\Omega(1,T)=0.97175$ では制約が効かず $\theta^*=1$。正しくは $P_{\pi^*}(\tau_F\le T)=\min(b,\Omega(1,T))$(>0 は保たれる)。
  - 検証: `t2_omega_unconstrained`
- **E3-7 Discussion "T2 scope" の式**(ch_part7 L757–764)。「$\theta^*(1-p)^T\ll1$」は意味をなさない。CMDP 最適の破滅確率は構成上 $b$ で、小ハザードでは $b\approx T\theta^*(1-p)$。「実務上の差が消えるのは $b$ が無視できるとき」と読む。
- **E3-8 主張の範囲(最重要).** 修正後の命題:

  > **定理2′(予算の飽和と零破滅許容).** $M^*$ において $b\in(0,\Omega(1,T))$ とすると、CMDP 最適方針の破滅確率はちょうど $b$、期待報酬は $c\,b$。NRMO($\varepsilon=0$)は $\theta=0$ を選び、破滅確率 0・期待報酬 0。CMDP に $b=0$ を与えると両者は一致する。

  「NRMO は Lagrangian CMDP から strictly separate する」という一般的主張は成り立たない。差は手法ではなく、予算 $b$ の選び方に由来する。

### E4 定理3 指数しきい値(Issue #31)

- **所在:** ch_part7 L456–484(命題)、L547–558(Remark)、L637–638(Algorithm)/ ch33 L353–360(Remark)、L419–420(Algorithm)
- **E4-1 命題の差し替え.** ch_part7 の (i)(ii)(iii) は、Part V で既に修正済みの v3 命題が残存したもの。ch33 L294–312 の v4 corrected 版の命題が正しい。

  | | Part VII(誤り) | 正しい命題(Part V v4) |
  |---|---|---|
  | (i) | $\Sigma(f)=(\varepsilon_{\mathrm{global}}-\varepsilon_{\mathrm{floor}})-\int f+C$(符号が証明と逆) | $\Sigma(f)=-\varepsilon_{\mathrm{floor}}+\int_0^1f$ |
  | (ii) | 「$\int f$ の**下限**は $\varepsilon_{\mathrm{floor}}$」 | $\sup_{f\in\mathcal F}\int f=\varepsilon_{\mathrm{global}}$(達成されない) |
  | (iii) | $\int f_\lambda-\varepsilon_{\mathrm{floor}}=O(1/\lambda)$ | $\varepsilon_{\mathrm{global}}-\int f_\lambda=\Delta\big(\tfrac1\lambda-\tfrac{e^{-\lambda}}{1-e^{-\lambda}}\big)=O(\Delta/\lambda)$ |

  - 検証: `t3_sup_not_inf`($\lambda=100$ で $\int f_\lambda=0.99\to\varepsilon_{\mathrm{global}}$。下限ではなく上限)
- **E4-2 Remark の数値.** 「$\lambda=3$ で33%未実現」は漸近値。定理3の正規化した $f_\lambda$ では厳密値 $\tfrac13-\tfrac{e^{-3}}{1-e^{-3}}=\mathbf{0.2809}$(28.1%)。仕様・実装が使う**正規化しない形** $\varepsilon_{\max}(B)=\varepsilon_{\mathrm{floor}}+\Delta(1-e^{-\kappa B})$ では $(1-e^{-3})/3=\mathbf{0.3167}$(31.7%)で、「33%」は実装の形にはほぼ合っている。Part V・Part VII の両方。
  - 検証: `t3_gap_exact_lambda3`、`t3_gap_unnormalized_lambda3`
- **E4-3 "canonical" の撤回.** 上限を達成する族は指数族に限らない。例: $g_k(x)=\varepsilon_{\mathrm{floor}}+\Delta(1-(1-x)^k)$ は $\mathcal F$ に属し、$\int g_k=\varepsilon_{\mathrm{floor}}+\Delta\big(1-\tfrac1{k+1}\big)$ で、同じく $O(1/k)$ で上限に近づく。一般に $(0,1]$ 上で各点 $\varepsilon_{\mathrm{global}}$ に収束する族は、優収束定理により上限に近づく。指数族はその**一例**にすぎない。
  - 検証: `t3_poly_family`
- **E4-4 $\Sigma$ は平均許容量であり、安全の基準ではない(決定済み).** 部分積分より $\Sigma(f)=-\varepsilon_{\mathrm{floor}}+\int_0^1 f$ で、「平均的な許容リスク」そのもの。最大化は最も緩い曲線を選ぶ。安全性は $B=0$ の $\varepsilon_{\mathrm{floor}}$ にしか現れない。したがって定理3は $\kappa$ の最適性を正当化できない。**決定:** 定理3を最適性の主張から**特性づけ**に格下げする。
  > **命題3′(特性づけ).** $f_\kappa(B)=\varepsilon_{\mathrm{floor}}+\Delta(1-e^{-\kappa B})$(正規化版も同様)について、平均許容リスク $\int_0^1 f_\kappa$ は $\kappa$ について狭義単調増加。$\kappa\to\infty$ で $\varepsilon_{\mathrm{global}}$ に近づき、取りこぼしは $\Delta(1-e^{-\kappa})/\kappa=O(\Delta/\kappa)$(正規化版は $\Delta(\tfrac1\kappa-\tfrac{e^{-\kappa}}{1-e^{-\kappa}})$)。$\kappa\to0$ で $\varepsilon_{\mathrm{floor}}$。

  $\kappa$ は利用者が選ぶリスク選好のパラメータ(Vision は利用者のもので NRMO のものではない)。$\kappa=3$ は慣用値であって最適値ではない。Part VII Discussion の「$\lambda$ は大きいほど常に良い」は撤回し、「大きいほど緩い」と読む。
  - 検証: `t3_mean_allowance_monotone_in_kappa`
- **E4-5 Algorithm 1 と R1-FIX 条件(決定済み).** `eps_t` の式に正規化 $1/(1-e^{-\lambda})$ が無い。現行式では $\varepsilon_t(B{=}1)=\varepsilon_{\mathrm{floor}}+\Delta(1-e^{-\lambda})$(λ=3 で $0.950\Delta$)で、R1-FIX 条件3(`chapters/ch34_r1fix_patch.tex`「$\varepsilon_{\max}(1)=\varepsilon_{\mathrm{global}}$」)および定理3のクラス $\mathcal F$($f(1)=\varepsilon_{\mathrm{global}}$)の等号と食い違う。**決定:** **式は変えず、条件を直す。** 正規化すると κ=3 で許容リスクが最大 $0.05\Delta$ 上がる(安全側の閾値が緩む)ので、正誤表ではやらない。条件3は $\varepsilon_{\max}(1)\le\varepsilon_{\mathrm{global}}$(上限であり、$\kappa\to\infty$ で近づく)、$\mathcal F$ は $f(1)\le\varepsilon_{\mathrm{global}}$ と読む。上限 $\varepsilon_{\mathrm{global}}$ と $O(1/\kappa)$ の速さは変わらない。更新手順は既に $\varepsilon_t=\min(\varepsilon_{\max}(B_t),\varepsilon_{\mathrm{global}})$ で、上限の読みと整合する。DecisionCompass の実装が同じ式かは、このリポジトリからは確認できない。
  - 検証: `t3_gap_unnormalized_lambda3`

### E5 定理4 CVaR(Issue #32)

- **所在:** ch_part7 L563–618 / ch33 L364–402
- **E5-1** (i) は正しい。一般則 $\mathrm{CVaR}_\alpha(Z)\ge\mathbb E[Z]$ の特殊例。Case A の条件は $\alpha>1-P$ と書くのが正確($\alpha=1-P$ では $\mathrm{VaR}=0$ だが、CVaR は両式とも 1 で一致するので結論に影響しない)。
  - 検証: `t4_cvar_ge_p`
- **E5-2 (ii) の置き換え.**

  > **命題4′.** $Z=\mathbf 1_{\{\tau_F\le T\}}$ について $\mathrm{CVaR}_\alpha(Z)=\min\{1,\,P(Z{=}1)/(1-\alpha)\}$。よって $\varepsilon<1$ のとき $\mathrm{CVaR}_\alpha(Z)\le\varepsilon\iff P_\pi(\tau_F\le T)\le\varepsilon(1-\alpha)$。$S_F$ が吸収的なので $P_\pi(\tau_F\le T)=\sum_{s\in S_F}\sum_a\mu(s,a,T)$ は、時間展開した占有測度 $\mu$ の線形関数。したがって「期待報酬最大化 s.t. $\mathrm{CVaR}_\alpha(Z)\le\varepsilon$」は変数 $|S||A|(T+1)$ 個の LP であり、多項式時間で解ける。

  - 検証: `t4_cvar_bernoulli`
- **削除対象:** 計算量 $O(|S|^2|A|T\log(1/\varepsilon))$(導出なし)、対数凹性の仮定と "Applicability" 行(証明で未使用)、目的と制約が同じ量の定式化「min CVaR s.t. CVaR ≤ ε」。
- **範囲の注記:** 一般の累積コスト $Z$ では $\mathbb E[\max(Z-v,0)]$ は元の MDP の占有測度の線形関数でない(累積コストで状態拡張が必要。Chow & Pavone)。線形性の主張は破滅指示変数に限られる。
- **同じ表現が残る箇所:** Abstract(ch_part7 L48–49)、Contributions(L86)、Conclusion(L798)の "for log-concave distributions" / "Polynomial-time CVaR tractability"。

### E6 有限ホライズン制約と無限ホライズン目的のずれ(Issue #33)

- **所在:** Definition 40.2(L131–137)、Definition 40.3(L139–147)、Algorithm 1(L631–655)、Introduction(L65–72)
- **事実**
  1. 安全制約は有限 $T$、目的と定理1は無限ホライズン。$\Pi_{\mathrm{safe}}(T,\varepsilon)$ に属しても $q=P(\tau_F<\infty)=1$ でありうる($M^*$ で $\theta>0$ なら常にそう)。
  2. 各決定時の条件付きハザード $h_t$ が $\ge h>0$ で下から押さえられると $P(\tau_F<\infty)=1$。逆に $h_t\le\varepsilon_t$ かつ $\sum_t\varepsilon_t<\infty$ なら $P(\tau_F<\infty)\le\sum_t\varepsilon_t$(和集合上界)で、生存確率は $\ge\prod_t(1-\varepsilon_t)>0$。
  3. したがって Algorithm 1 で $\varepsilon_t\ge\varepsilon_{\mathrm{floor}}>0$ を毎期許すと、長期の破滅確率は1に近づきうる。これは Introduction(L68–71)が引く Peters (2019) の主張と同じ構造で、**本文内で自己矛盾の形になっている**。
- **検証:** `e6_positive_hazard_ruin`、`e6_summable_budget`
- **決定(2段階):** (a) $\varepsilon_{\mathrm{floor}}=0$ は**不採用**($\varepsilon_{\mathrm{floor}}>0$ は意図された設計。R1-FIX 条件2と「True Ruin as Hard Constraint」不変条件)。なお $\varepsilon_t$ は許容の上限であって実際に負うリスクではなく、実ハザードが十分小さければ問題は起きない。
  1. **今(選択肢(c)):** Algorithm 1 の保証は期間 $T$ ごとのもので、長期の破滅確率は抑えていない(実ハザードが下から押さえられる場合は 1 に近づきうる)と限界を明記する。
  2. **v7.4 への提案(選択肢(b))。未採用:** 生涯の破滅予算の台帳。実行した行動のリスク上界(命題4′ の CVaR 上界)を累積台帳 $L_t$ に記録し、$\varepsilon_t=\min(\varepsilon_{\max}(B_t),\varepsilon_{\mathrm{total}}-L_{t-1})$ とする。予算を使い切ったら hold 方針と SAFE_EXIT だけを許す(存在は修正後の補題1で保証)。見積りが妥当な上界なら、生涯の破滅確率は和集合上界で $\varepsilon_{\mathrm{total}}$ 以下。予算切れ後は許容が $\varepsilon_{\mathrm{floor}}$ を下回る(「麻痺の回避」と「生涯の安全」の優先順位の問題)。価値判断なので Human Sovereign の決定事項で、Canon の改訂を伴う。

### E7 文言の過大表現(Issue #34)

本文を改訂する場合の文言修正案。

| 所在 | 現行 | 修正案 |
|---|---|---|
| ch_part7 L36 | "We prove four results with full rigor" | 「四つの結果を示す。ただし定理2は例示的構成、定理4(ii)は破滅指示変数に限定される」 |
| ch_part7 L788 | "four theorems proved with full mathematical rigour" | 同上 |
| ch_part7 L39–49 | T2 を一般的な分離、T4 を対数凹分布の多項式時間性と要約 | E3-8、E5-2 の命題に合わせる |

---

## 決定済み(2026-12-03、ユーザー)

1. **反映先**: v7.3 の本文には**入れない**。正誤表の章は独立した TeX として用意し、次の版が `\input` で取り込む。
   - 章本体: `NRMOIntegrated/errata/ch_part7_math_erratum.tex`(英語。amsmath のみ使用)
   - 単独ビルド: `NRMOIntegrated/errata/PART7_MATH_ERRATUM.tex` → `PART7_MATH_ERRATUM.pdf`
   - `NRMO_Integrated_System_v7_3.tex` と `NRMO_Complete_v5_5.tex` からは `\input` していない。
2. **CI**: `build-nrmo-pdf.yml` の「`.tex` を変えたら過去版PDFも更新」規則に従い、`NRMO_Complete_v5_5.pdf` と `NRMO_Integrated_System_v7_2.pdf` を現行ソースから再生成する(同一内容)。
   - 注意: 前回生成(2026-09-15)より後に入ったソース変更(v7.3 公式版化の注記、各章の修正)も、再生成のたびに PDF に反映される。正誤表が原因ではない。
3. **E4-5**: 式は変えず、条件を「$\le$」に直す。
4. **E4-4**: 定理3を最適性から特性づけに格下げ。$\kappa$ は利用者が選ぶリスク選好。
5. **E6**: 今は限界を明記(選択肢(c))。生涯破滅予算の台帳は v7.4 への提案(未採用)。
6. **版番号**: 正誤表と上記の文言・格下げ(挙動を変えない)は **v7.3.1**。台帳(挙動が変わる。Canon 改訂を伴う)は **v7.4**。構成案は `docs/PART7_ERRATUM_V7_3_1_PLAN.md`。

## 未解決

- v7.4 の台帳の採否と $\varepsilon_{\mathrm{total}}$ の値(Human Sovereign)。
- DecisionCompass の実装が、正規化しない $\varepsilon_{\max}$ を使っているかの確認。

## 検証の限界

- 本文のみに基づく手計算と数値確認。形式検証(Lean/Coq)、文献照合、LaTeX 全文の再読は未実施。
- 数値チェックが通ることは、主張の**数値部分**の確認であり、E2 の反例や E3-3 の凹性などの論理的主張を機械的に検証したものではない。
