# Part X 実装記述の正誤表(非規範、#36)

この文書は規範ではありません。Part X(`chapters/ch_part10_implementation.tex`)の本文は、履歴保存の原則に従って書き換えず、記述と実装の対応をここにまとめます。v7.3 のパッチ記録(`source/v7.3/original/NRMO_SYSTEM_v7_3_PATCH.md` §5-1)が「PDF 側の訂正作業を要する」とした未解決項目への対応です。

確認日は 2026-12-09、確認対象は DecisionCompass の main `4b01b67` と、このリポジトリの `v52_codebase/` です。

## 1. Engine Auxiliary Modules(Part X L423-452)

| PDF の記述 | 実在 | 区分 |
|---|---|---|
| `engine/shinobi.py`(256行)、狙いどころの事前探索 | DecisionCompass の `NRMOIntegrated/code/python/nrmo_v72_phase1/core/shinobi_engine.py`。12ユニット(P-Core 4 / E-Core 8)の加重投票と Thompson Sampling 学習器 | パスと説明が異なる |
| `engine/norn.py`(265行) | 存在しない。Operator としての Norn は DecisionCompass の `decisioncompass/audit/norn.py`(決裁後の観測) | 存在しない |
| `engine/map_layer.py`(363行)、世界を8レジームに分類し `MODE_PARAMS` を駆動 | `core/map_layer.py` は L1(直近5)/ L2(中期30)/ L3(イベント)の**多層キャッシュ**。8レジームの分類器ではない | 別物 |
| `engine/omega_v52_adapter.py`(358行) | 存在しない | 存在しない |
| モード別の重み `prod_w`(RETREAT 0.70 / BUFFER 0.85 / PROBE 0.92 / NEUTRAL 1.00 / RACE 1.10) | このリポジトリの `v52_codebase/engine/omega_full.py` にのみ存在(シミュレーション)。DecisionCompass の本番経路には存在しない | シミュレーション専用 |

Part X と Part XII の v2.5 の数値(score 0.566→0.629、PROBE の重み 0.92)は、シミュレーションの中での結果です。現実の結果での検証はありません。

## 2. Shinobi の3つの意味

| 出典 | 意味 |
|---|---|
| Canon v7.3 §4.8 | 正面衝突を避け、露出を抑え、観察しながら進む補助層(概念) |
| 実装(`shinobi_engine.py`) | 12ユニットの投票による行動の選択。DecisionCompass では助言として候補の並べ替えに使う |
| Part XVI(`parts/part16_v73_production_contract.tex` L678) | 歴史的な実装固有のタスクルーター。Canon の Norn と混同しない |

この3つは同じ名前の別物として読んでください。Canon §4.8 の性質(低露出、観察)を実装が保証しているわけではありません。

## 3. 現実側での対応(DecisionCompass、2026-12-09)

| 課題 | 対応 |
|---|---|
| zarame96/DecisionCompass#140 | 危険側の自己申告を中心に寄せない(near-ruin 検知が届くように) |
| zarame96/DecisionCompass#141 | advisory の状態(MAPLayer の記憶など)を利用者ごとに分離 |
| zarame96/DecisionCompass#142 | Shinobi の助言を決定的にし、結果に未接続の学習器を無効化 |
| zarame96/DecisionCompass#143 | 悪化の持続(予兆)を検知し、止めずに露出の上限を段階的に下げる |
| zarame96/DecisionCompass#144 | 判断パラメータの出所(simulation / heuristic)を一覧化し、トレースに記録 |

Part X が説明する「段階的なモード切替」は本番には無く、本番の段階的な応答は #143 の予兆による露出上限で実装されています。
