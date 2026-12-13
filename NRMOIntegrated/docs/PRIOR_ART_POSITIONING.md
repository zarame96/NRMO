# NRMO 先行研究との位置づけ（v7.4 時点）

状態: 調査メモ（規範ではない）。NRMO を研究としてまとめるための第一歩。
対象: NRMO v7.4 と DecisionCompass の実装。
判定の意味:

- **既知**: 同じ考えが先行研究にすでにある。NRMO は引用して使う側。
- **一部既知**: 部品は既知。組み方や適用先が違う。
- **新規の候補**: 調べた範囲では同じものが見つからない。ただし未確認。主張する前に追加の文献調査が要る。

この表は「新しいと言ってよいもの」を絞るためのもの。新規の候補でも、効果の証拠はまだない。

## 1. 要素ごとの対応

| NRMO の要素 | 近い先行研究 | 判定 | 違い |
|---|---|---|---|
| 破滅は繰り返すと確率 1 に近づくので、生涯で上限を持つ（v7.4 §1） | Taleb「The Logic of Risk Taking」、Taleb ほか 予防原則論文（arXiv 1410.5787）。保険数理の破産理論（Cramér–Lundberg）、ギャンブラーの破産 | 既知 | NRMO は個人の決定ごとに予算を引く運用に落としている |
| 年齢で回復力 R(age) が下がり、許容露出も下がる | Bodie, Merton & Samuelson (1992)、Viceira (2001)、Cocco, Gomes & Maenhout (2005)。ライフサイクル投資 | 既知 | お金の領域の結論は、ライフサイクル投資とほぼ同じ。v7.4 の数値は理論導出ではなく、表による近似 |
| 露出→破滅確率の表を使い、確率予算を年齢別の露出上限と同じものにする | Kelly / 分数 Kelly とドローダウン確率（MacLean, Thorp & Ziemba）、リスク制約付き Kelly（Busseti, Ryu & Boyd） | 一部既知 | 先行研究は成長率と下落確率のトレードオフ。NRMO は生涯予算を年ごとに配る台帳として使う |
| 統治（許される手の集合）と実行（その中から選ぶ）を分ける。A_t = NRMO(X), a ∈ A_t | Safe RL の shielding（Alshiekh ほか 2018）、制約付き MDP（Altman 1999） | 既知 | shielding は機械の制御。NRMO は人の決定に同じ形を当てている |
| 領域ごとの生涯予算、年配分、月次確認、繰越 1 年まで、借りない、締めるだけ | 機会制約付き計画の「リスク配分」（Ono & Williams 2008、Blackmore, Ono & Williams 2011、Ono, Pavone ほか 2015）：全体の失敗確率の上限を、各段階の失敗確率に分けて配る。Saute RL（Sootla ほか 2022）：残りの安全予算を状態に入れて追う。CMDP の累積コスト制約（Altman 1999、Achiam ほか 2017） | 数学は既知 | 全体の上限を各段階に配り、残りを追う仕組みは既知。新しいのは、人の生涯の決定に当てはめたことと、運用の規則（借りない、締めるだけ、繰越 1 年、緩めるのは 24 時間待つ）だけ |
| 健康の予算 | Howard の micromort（1980「On making life and death decisions」）、HSE の受容可能リスク（R2P2, 2001）、年 100 万分の 1 の目安 | 既知 | 微小リスクの単位は既知。生涯予算として持つ明示的な枠組みは見つからない |
| 冷却期間（緩める変更は 24 時間待つ）、自分で決めたルール | Bryan, Karlan & Nelson (2010) のコミットメント装置、Loewenstein (2005) のホット・コールド共感ギャップ、ユリシーズ契約 | 既知 | 「締めるのは即時、緩めるのは待つ」という非対称は、コミットメント装置の典型 |
| 予算は結果でなく取ったリスクで数える | 意思決定分析の「結果でなく判断の質で評価する」 | 既知 | — |
| Passive Ruin：何もしないことによる破滅を、能動的な破滅と同じ扱いにする | 不作為バイアス（Ritov & Baron 1990, 1992）、Sunstein『Laws of Fear』（2005）のリスク対リスク | 一部既知 | 先行研究はバイアスの記述や政策論。個人の決定支援の規則として、不作為側にも同じ制限をかける形は新規の候補 |
| 不安（違和感）を主な信号として扱う | ソマティック・マーカー仮説（Bechara ほか 1997）、Kahneman & Klein (2009) の直観が信頼できる条件、Klein のプレモーテム（2007） | 一部既知 | ソマティック・マーカーには反論がある（Maia & McClelland 2004）。Kahneman & Klein によれば、直観が信頼できるのは予測可能な環境とフィードバックがある場合だけ。NRMO は不安を「立ち止まる合図」に限って使うべき |
| 規範としての透明性（何を見て、何を目指し、次に何が起きるかを示す） | 説明可能性の一般論 | 一部既知 | 決定支援の規範として必須にしている点は新規の候補だが、弱い |
| エルゴード性の議論 | Peters (2019) | 参照に注意 | 新規性や反証可能性への批判がある。主な根拠にはしない |

## 2. 新規の候補（主張してよいかもしれないもの）

1. **個人の決定に対する、領域別の生涯破滅予算の運用規則。** 予算を配る数学はリスク配分（Ono ほか）と Saute RL ですでにある。新しいのは、人の生涯に当てはめた形と、借入禁止・締めるだけ・繰越 1 年・冷却つきの緩和という規則の組み合わせだけ。
2. **露出→破滅確率の表によって、確率予算と年齢別の露出上限を一致させる作り。** 結果は既知（ライフサイクル投資）と一致するので、新しいのは「導き方と、他の領域へ広げられる形」の方。
3. **Passive Ruin を能動的な破滅と対称に扱う規則。**
4. **統治と実行の分離を、人の決定支援に当てはめた実装**（DecisionCompass）。shielding の人間版として書ける。

逆に、新規と言ってはいけないもの：

- 生涯の破滅上限という考えそのもの（Taleb、破産理論）。
- 年齢で危険資産を減らす結論（ライフサイクル投資）。
- 冷却期間とコミットメント（行動経済学）。

## 3. まだ調べていないもの

- 実行時保証（Simplex アーキテクチャ、Sha 2001）の原論文。
- 個人向けのリスク予算アプリや金融ウェルネスの実例。
- 医療の意思決定支援で、患者ごとに累積リスクを予算化するもの（放射線被ばくの累積線量管理など）。

## 4. 次の一歩

- 上の「まだ調べていないもの」を埋める。特に累積線量管理。
- 新規の候補 1〜4 だけを残した、10 ページ程度の中核文書を書く。
- 効果の証拠は別の課題。本人の記録（非公開）を使った前後比較の計画は、DecisionCompass 側のログ仕様に従う。

## 参考文献

- Achiam, J., Held, D., Tamar, A. & Abbeel, P. (2017). Constrained Policy Optimization. ICML. https://arxiv.org/abs/1705.10528
- Alshiekh, M. et al. (2018). Safe Reinforcement Learning via Shielding. AAAI-18. https://arxiv.org/abs/1708.08611
- Altman, E. (1999). *Constrained Markov Decision Processes*. Chapman & Hall/CRC. https://www.routledge.com/Constrained-Markov-Decision-Processes/Altman/p/book/9781315140223
- Bechara, A., Damasio, H., Tranel, D. & Damasio, A. R. (1997). Deciding advantageously before knowing the advantageous strategy. *Science* 275, 1293–1295. https://pubmed.ncbi.nlm.nih.gov/9036851/
- Blackmore, L., Ono, M. & Williams, B. C. (2011). Chance-Constrained Optimal Path Planning With Obstacles. *IEEE Transactions on Robotics* 27(6), 1080–1094. https://dspace.mit.edu/handle/1721.1/80914
- Bodie, Z., Merton, R. C. & Samuelson, W. F. (1992). Labor supply flexibility and portfolio choice in a life cycle model. *JEDC* 16, 427–449.
- Bryan, G., Karlan, D. & Nelson, S. (2010). Commitment Devices. *Annual Review of Economics* 2, 671–698. https://doi.org/10.1146/annurev.economics.102308.124324
- Busseti, E., Ryu, E. K. & Boyd, S. (2016). Risk-Constrained Kelly Gambling. https://arxiv.org/abs/1603.06183
- Cocco, J., Gomes, F. & Maenhout, P. (2005). Consumption and Portfolio Choice over the Life Cycle. *RFS* 18(2), 491–533. https://ideas.repec.org/a/oup/rfinst/v18y2005i2p491-533.html
- HSE (2001). *Reducing risks, protecting people*. https://www.hse.gov.uk/enforce/expert/index.htm
- Howard, R. A. (1980). On making life and death decisions. In *Societal Risk Assessment*.
- Kahneman, D. & Klein, G. (2009). Conditions for intuitive expertise: a failure to disagree. *American Psychologist* 64, 515–526. https://pubmed.ncbi.nlm.nih.gov/19739881/
- Klein, G. (2007). Performing a Project Premortem. *Harvard Business Review* 85(9), 18–19.
- Loewenstein, G. (2005). Hot-cold empathy gaps and medical decision making. *Health Psychology* 24(4 Suppl), S49–S56. https://pubmed.ncbi.nlm.nih.gov/16045419/
- MacLean, L. C., Thorp, E. O. & Ziemba, W. T. Good and bad properties of the Kelly criterion. https://www.stat.berkeley.edu/~aldous/157/Papers/Good_Bad_Kelly.pdf
- Maia, T. V. & McClelland, J. L. (2004). A reexamination of the evidence for the somatic marker hypothesis. *PNAS*. https://stanford.edu/~jlmcc/papers/MaiaMcC04.pdf
- Ono, M. & Williams, B. C. (2008). Iterative Risk Allocation (MIT technical report). https://dspace.mit.edu/handle/1721.1/40804
- Ono, M., Pavone, M., Kuwata, Y. & Balaram, J. (2015). Chance-constrained dynamic programming with application to risk-aware robotic space exploration. *Autonomous Robots* 39(4), 555–571. https://web.stanford.edu/~pavone/papers/Ono.Pavone.ae.Auro15.pdf
- Peters, O. (2019). The ergodicity problem in economics. *Nature Physics* 15, 1216–1221. https://doi.org/10.1038/s41567-019-0732-0
- Ritov, I. & Baron, J. (1990). Reluctance to vaccinate: omission bias and ambiguity. *JBDM* 3, 263–277.
- Ritov, I. & Baron, J. (1992). Status-quo and omission biases. *Journal of Risk and Uncertainty* 5, 49–61. https://doi.org/10.1007/BF00208786
- Sootla, A. et al. (2022). Saute RL: Almost Surely Safe Reinforcement Learning Using State Augmentation. ICML. https://proceedings.mlr.press/v162/sootla22a.html
- Sunstein, C. R. (2005). *Laws of Fear: Beyond the Precautionary Principle*. Cambridge UP. https://hls.harvard.edu/bibliography/laws-of-fear-beyond-the-precautionary-principle
- Taleb, N. N. et al. (2014). The Precautionary Principle (with Application to the Genetic Modification of Organisms). https://arxiv.org/abs/1410.5787
- Viceira, L. M. (2001). Optimal portfolio choice for long-horizon investors with nontradable labor income. *Journal of Finance* 56(2), 433–470.

注: 一部の文献は要旨と二次資料で確認しただけ。引用する前に原文を確認すること。
