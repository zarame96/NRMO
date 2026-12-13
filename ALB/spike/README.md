# ALB 理論実験（使い捨ての試作）

`NRMO_ALB_ARCHITECTURE_v0.2.md` §4 の数字を出したコード。製品コードではない。テストもない。

- `spike.py` — 試験の場、ALB 成長率型（Kelly）、StrongEngine Ω Full との比較。`python3 spike.py 3000`（厳しい世界: `python3 spike.py 3000 wrong`）
- `levers.py` — 成長率を上げる方法（上限、張りすぎ、機会の数）
- `boss.py` — ALB ボス戦型（期限までに目標に届く確率を最大化）

StrongEngine は DecisionCompass のものを読み込む。`DC_ROOT` に DecisionCompass のチェックアウトを指定する。numpy が要る。
