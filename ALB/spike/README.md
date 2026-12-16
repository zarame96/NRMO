# ALB 理論実験（使い捨ての試作）

`NRMO_ALB_ARCHITECTURE_v0.2.md` §4 の数字を出したコード。研究用の試作。純攻撃モデルと終端処理の回帰試験は下記を参照。

- `spike.py` — 試験の場、ALB 成長率型（Kelly）、StrongEngine Ω Full との比較。`python3 spike.py 3000`（厳しい世界: `python3 spike.py 3000 wrong`）
- `levers.py` — 成長率を上げる方法（上限、張りすぎ、機会の数）
- `boss.py` — ALB ボス戦型（期限までに目標に届く確率を最大化）
- `real.py` — 実データ（作り手が作っていない世界）での検証。Ken French Data Library の
  `49_Industry_Portfolios_CSV.zip` と `F-F_Research_Data_Factors_CSV.zip` を取得・展開したディレクトリを渡す:
  `python3 real.py <dir> 2000`。データはリポジトリに含めない
- `randworld.py` — データのないランダムな世界（世界の性質を毎回ランダムに決め、エンジンには知らせない）: `python3 randworld.py 150 200`
- `learn.py` — 同じ世界で機会を順番に経験し、前の機会から世界を学ぶ: `python3 learn.py 150 200`
- `simil.py` — 似た萌芽を探し一本にまとめる記憶と、最初の機会がラスボスの場合: `python3 simil.py 60 240 1500`（得な種類が混ざる世界: `WORLD=mixed`）
- `sociable_alb.py` — 社交数の Loom 層を「似ている」の索引に使う（NRMO #38）。`SOC_CORE` に研究用コード `nrmo_v72_phase1/core` のパスを指定: `python3 sociable_alb.py 60 240`
- `sociable2.py` — 上の拡張: 水準のずれもまとめる軌道（状態の変化で区切る）と、失敗の面を手がかりに加える。萌芽の間の損得はどの記憶にも見せる: `python3 sociable2.py 60 240`
- `breakthrough.py` — 改善のない巡回は変える（D12）。停滞の検出（滞留時間つき）と、成功した道で次のやり方を選ぶ: `python3 breakthrough.py 300 400 [種]`
- `realtime.py` — リアルタイムエンジン（定跡と最善、D13）。読み直しの契機を比べる。`SIZE=1` で賭け金を見込みに合わせる: `python3 realtime.py 300 400 [種]`
- `multi.py` — 複数の定跡を同時に走らせる・すり減る前に休ませる: `python3 multi.py 300 400 [種]`
- `alloc.py` — §6.1 複数の勝ち筋に資源を配る（集中 / 個別 / 全体を同時に）。境目の掃引: `python3 alloc.py 200 600 [種]`、`python3 alloc.py sweep 30 600 505`
- `discover.py` — §6.2 勝ち筋を発見し、勝負の条件を変える（探す・ルールをスライド・ちゃぶ台返し・適応型、D14）: `python3 discover.py 300 300 [種]`
- `conductor.py` — §7 全部入りのエンジンと指揮者（D15）。型を混ぜた世界で、基本 / 全部入り / 指揮者つき を比較: `python3 conductor.py 500 400 [種]`
- `orchestra.py` — §7.1 オーケストレーター。資金と作業を同時に使え、役（演者・育て役・斥候・更新役）を並列に走らせる。`conductor.py` と同じ世界: `python3 orchestra.py 500 400 [種]`（§7.2 の不具合修正 PLANFIX・SEENFIX は既定で入っている。§7.1 の数字は両方を外した状態で、`read_eval.py` の A で再現できる）
- `read_eval.py` — §7.2 読みの比較（§7.1 のまま / 不具合修正 / すり減りを差し引く読み / ＋損失中は探らない / 完璧な読み＝上限）: `python3 read_eval.py 500 400 71 172 273`
- `shinobi_boss.py` — §7.3 本物の Shinobi（DC の core/shinobi_engine.py）と、Shinobi の仕組みで ALB の部品を束ねたものを、ボス戦（§4.3 の世界）で比較: `DC_ROOT=<DC> DC_CORE=<DC>/NRMOIntegrated/code/python/nrmo_v72_phase1/core python3 shinobi_boss.py 1500 [種] [base|wrong]`
- `boss_ceiling.py` — §7.3 ボス戦の上限（本当の得を教えたボス戦型）: `python3 boss_ceiling.py 1500 [種] [base|wrong]`
- `attack_eval.py` — §7.4 StrongEngine・MaxForwardEngine から取り出した攻めの部品を、オーケストレーターに一つずつ・全部・組み合わせで足して比較: `python3 attack_eval.py 500 400 71 172 273`。§7.5 の周辺機構の要素（P1〜P11）も同じスクリプトに入っている。§7.5 の表だけを出すには、名前で絞る: `python3 attack_eval.py 500 400 71 "B:" "B + ②⑬" "C:" "D:" " P"`
- `ruin_eval.py` — §7.6 吸収的破滅（初回割れで資金と費用を固定）、実行前の予算判定、乱数の固定で数え直す: `python3 ruin_eval.py 500 400 172 273 374`
- `entry_eval.py` — §7.7 攻めを初回半減で区切って測る（有利な筋への初投入の前後、引き直し予算の大きさ、世界ごとの対比較）: `python3 entry_eval.py 500 400 172 273 374`（確認は `python3 entry_eval.py 500 400 475 --only "B,B + ②⑬,B + ②⑬ + flip 20%"`）。§7.8 の累積初投入・共通世界・3×3 遷移も同じスクリプトが出す: `python3 entry_eval.py 500 400 576 677 778 --only "B,B + ②⑬,B + ②⑬ + flip 20%,B + ②⑬ + flip streak 2"`
- `clues.py` — 萌芽の形以外の手がかり（長く見る、結果のつながり、文脈の札）: `python3 clues.py 60 240`

StrongEngine は DecisionCompass のものを読み込む。`DC_ROOT` に DecisionCompass のチェックアウトを指定する。numpy が要る。

## 純攻撃モデル（2026-12-17、試作）

`orchestra.run("pure_attack", world, seed, T, goal=1.2, plans=log)` として使う。
`log` は空のリストを渡す。各期の選択先、投入率、作業、計画期間、予測スコアを記録する。
`Plan.spend` は計画を続けた場合の費用割合。毎期先頭の1手だけを実行して計算し直すため、各期の予定額を合算しない。

- 期限型は期末の目標達成確率、goal を省略した成長型は期待対数成長を近似する。中途到達とは別。資金の半減は評価用に記録し、選択の罰点にはしない。
- 投入率は0〜100%。資金と並行して、作業なし・探索・条件変更・予備の筋の引き直しを比較する。固定の作業予算、偵察周期、休止日数、連敗停止、乗換閾値は使わない。最終期に成果を持ち越せない作業は既存の並列・直列方式を含め除外する。旧表の再現は b51e2c7 を使用。
- 世界の真の型・真の得・将来乱数は選択器に渡さない。観測の初期誤差、すり減りの近似、条件変更の逓減率、計画期間の離散化、正規近似はモデル仮定。候補を絞った近似のため大域最適性やスコアの較正は未確認。実際の費用は資金に対して乗算。初回半減後は診断用に継続し、比較には半減時固定の成長率と生存条件付きの件数を使う。

```sh
cd ALB/spike
python3 -m unittest -v test_pure_attack
for seed in 71 913 1217; do python3 pure_eval.py 80 400 "$seed"; done
```

比較対象は同じ終端修正済みの B＋②⑬。§7.3 の単一機会のボス戦とは異なり、複数の筋を選べる §7 の世界を使う。
