"""NRMO Part VII (Mathematical Formalisation) -- the four theorems drawn as curves.

Every curve is computed from a formula printed in NRMO Integrated System v7.3,
Chapter 40 (Theorems 40.4, 40.8, 40.11, 40.13 and Algorithm 1).

  python3 nrmo_math.py          -> nrmo_math.png (static) and nrmo_math.mp4 (animated)
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager, animation

HERE = os.path.dirname(os.path.abspath(__file__))
for f in ("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf",
          "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"):
    if os.path.exists(f):
        font_manager.fontManager.addfont(f)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=f).get_name()
        break
plt.rcParams["axes.unicode_minus"] = False

# ---- parameters from Theorem 40.8's explicit MDP M* ----
R, p, T, b = 5.0, 0.7, 10, 0.20
theta_star = (1 - (1 - b) ** (1 / T)) / (1 - p)          # eq. (40.12) = 0.0744


def omega(theta, t):                                      # eq. (40.9)
    return 1 - (1 - theta * (1 - p)) ** t


BG, FG, GRID = "#0d1117", "#e6edf3", "#30363d"
GREEN, RED, BLUE, ORANGE, PURPLE, GOLD = (
    "#3fb950", "#ff7b72", "#58a6ff", "#f0883e", "#d2a8ff", "#f2cc60")

# ---- panel 1 data: sample paths of M* with theta = 1 (always risky) ----
rng = np.random.default_rng(7)
TT = 40
NPATH = 24
paths = np.zeros((NPATH, TT + 1))
ruin_t = np.full(NPATH, -1)
for i in range(NPATH):
    alive = True
    for t in range(1, TT + 1):
        if alive:
            if rng.random() < (1 - p):
                alive = False
                ruin_t[i] = t
            else:
                paths[i, t] = paths[i, t - 1] + R
                continue
        paths[i, t] = paths[i, t - 1]

# ---- panel 4 data ----
x = np.linspace(0, 1, 400)
lams = [1, 3, 10, 30]


def f_lam(x, lam, lo=0.0, hi=1.0):
    d = hi - lo
    return lo + d * (1 - np.exp(-lam * x)) / (1 - np.exp(-lam))


# ---- panel 5 data ----
alphas = [0.5, 0.8, 0.95]
q = np.linspace(0, 1, 400)

fig = plt.figure(figsize=(19.2, 10.8), dpi=100, facecolor=BG)
axs = fig.subplots(2, 3).ravel()
fig.subplots_adjust(left=0.05, right=0.985, top=0.835, bottom=0.07, wspace=0.22, hspace=0.38)
fig.text(0.5, 0.965, "NRMO の数学 ― 4つの定理を曲線で見る",
         color=FG, ha="center", fontsize=30, fontweight="bold")
fig.text(0.5, 0.925, "NRMO Integrated System v7.3  Part VII(第40章)の式から計算。  "
         "モデル:2状態MDP  R=5, p=0.7, T=10, 予算 b=0.20",
         color="#9fb0c3", ha="center", fontsize=16)


def style(ax, title, sub, xl, yl):
    ax.set_facecolor(BG)
    for s in ax.spines.values():
        s.set_color(GRID)
    ax.tick_params(colors="#9fb0c3", labelsize=12)
    ax.grid(color=GRID, lw=.6, alpha=.7)
    ax.set_title(title, color=FG, fontsize=18, fontweight="bold", loc="left", pad=26)
    ax.text(0, 1.03, sub, transform=ax.transAxes, color="#9fb0c3", fontsize=12.5, va="bottom")
    ax.set_xlabel(xl, color="#9fb0c3", fontsize=13)
    ax.set_ylabel(yl, color="#9fb0c3", fontsize=13)


def draw(frac):
    """Draw all panels with the x-range revealed up to fraction `frac` (0..1]."""
    for a in axs:
        a.clear()

    # 1: single trajectories stop at ruin (non-ergodicity)
    ax = axs[0]
    style(ax, "① 一本の軌道は破滅で止まる", "常にリスクを取る方針(θ=1)の累積報酬  ― 非エルゴード性",
          "時刻 t", "累積報酬")
    tmax = max(1, int(round(TT * frac)))
    tt = np.arange(tmax + 1)
    for i in range(NPATH):
        ax.plot(tt, paths[i, :tmax + 1], color=BLUE, lw=1, alpha=.45)
        if 0 < ruin_t[i] <= tmax:
            ax.plot(ruin_t[i], paths[i, ruin_t[i]], "x", color=RED, ms=7, mew=2)
    ax.plot(tt, paths[:, :tmax + 1].mean(0), color=GOLD, lw=3, label="平均(アンサンブル)")
    ax.plot([0, tmax], [0, 0], color=GREEN, lw=3, label="θ=0(安全に留まる)")
    ax.plot([], [], "x", color=RED, label="破滅 sF に到達")
    ax.set_xlim(0, TT)
    ax.set_ylim(-3, 60)
    ax.legend(facecolor=BG, edgecolor=GRID, labelcolor=FG, fontsize=11, loc="upper left")

    # 2: ruin probability Omega(theta, t)
    ax = axs[1]
    style(ax, "② 破滅確率は時間とともに 1 に近づく",
          r"$\Omega(\theta,T)=1-(1-\theta(1-p))^{T}$  (式 40.9)", "期間 T", r"$P(\tau_F\leq T)$")
    tm = np.linspace(0, 40, 400)
    tm = tm[tm <= 40 * frac]
    for th, c, lb in [(1, RED, "θ=1"), (.5, ORANGE, "θ=0.5"),
                      (theta_star, GOLD, f"θ*={theta_star:.4f}(CMDP最適)"), (0, GREEN, "θ=0(NRMO)")]:
        ax.plot(tm, omega(th, tm), color=c, lw=3, label=lb)
    ax.axhline(b, color="#9fb0c3", ls="--", lw=1.5)
    ax.text(40, b + .02, "予算 b=0.20", color="#9fb0c3", ha="right", fontsize=12)
    ax.axvline(T, color=GRID, lw=1.5)
    ax.set_xlim(0, 40)
    ax.set_ylim(-.02, 1.02)
    ax.legend(facecolor=BG, edgecolor=GRID, labelcolor=FG, fontsize=11, loc="center right")

    # 3: CMDP separation (T = 10)
    ax = axs[2]
    style(ax, "③ CMDP は予算を使い切り、NRMO は 0",
          "T=10。CMDP最適は Ω=b の点 θ*、NRMOは θ=0 (定理2)", "リスク行動の確率 θ", r"$P(\tau_F\leq 10)$")
    th = np.linspace(0, 1, 400)
    th = th[th <= frac]
    ax.plot(th, omega(th, T), color=RED, lw=3)
    ax.axhline(b, color="#9fb0c3", ls="--", lw=1.5)
    if frac > .25:
        ax.plot([theta_star], [b], "o", color=GOLD, ms=13)
        ax.annotate(f"CMDP最適  θ*={theta_star:.4f}\nΩ={omega(theta_star, T):.3f}=b",
                    (theta_star, b), (0.25, 0.42), color=GOLD, fontsize=13,
                    arrowprops=dict(arrowstyle="->", color=GOLD))
        ax.plot([0], [0], "o", color=GREEN, ms=13)
        ax.annotate("NRMO  θ=0\nΩ=0(ε=0 を満たす)", (0, 0), (0.25, 0.1), color=GREEN, fontsize=13,
                    arrowprops=dict(arrowstyle="->", color=GREEN))
    if frac > .95:
        ax.annotate("θ=1 では Ω=0.972", (1, omega(1, T)), (.62, .72), color=RED, fontsize=12,
                    arrowprops=dict(arrowstyle="->", color=RED))
    ax.set_xlim(0, 1)
    ax.set_ylim(-.02, 1.02)

    # 4: exponential threshold family
    ax = axs[3]
    style(ax, "④ 指数しきい値:λ→∞ で階段関数に近づく",
          r"$f_\lambda(x)=\varepsilon_{floor}+\Delta\,(1-e^{-\lambda x})/(1-e^{-\lambda})$  (定理3)",
          "リソース残量 B (0=危険, 1=安全)", "許容リスク ε(B) (0〜1 に正規化)")
    xs = x[x <= frac]
    cols = [BLUE, GREEN, GOLD, RED]
    for lam, c in zip(lams, cols):
        ax.plot(xs, f_lam(xs, lam), color=c, lw=3, label=f"λ={lam}" + ("  ← 実用値" if lam == 3 else ""))
    ax.plot([0, 0, 1], [0, 1, 1], color="#9fb0c3", ls="--", lw=1.5, label="上限:階段関数 f*")
    ax.text(.98, .06, r"面積の取りこぼし $=\Delta/\lambda$:λ=3 で約33%",
            transform=ax.transAxes, color="#9fb0c3", ha="right", fontsize=12)
    ax.set_xlim(0, 1)
    ax.set_ylim(-.02, 1.05)
    ax.legend(facecolor=BG, edgecolor=GRID, labelcolor=FG, fontsize=11, loc="center right")

    # 5: CVaR >= P(ruin)
    ax = axs[4]
    style(ax, "⑤ CVaR は破滅確率を必ず上から押さえる",
          r"$\mathrm{CVaR}_\alpha(Z)\geq P(Z=1)$  (定理4)  Z=破滅の指示変数", "破滅確率 P(Z=1)", "CVaRα(Z)")
    qq = q[q <= frac]
    ax.plot(qq, qq, color="#9fb0c3", ls="--", lw=2, label="P(Z=1)")
    for a_, c in zip(alphas, [BLUE, GOLD, RED]):
        # Case A (alpha >= 1-P): CVaR=1 ; Case B: CVaR = P/(1-alpha)
        cv = np.where(a_ >= 1 - qq, 1.0, qq / (1 - a_))
        ax.plot(qq, cv, color=c, lw=3, label=f"CVaR  α={a_}")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.05)
    ax.legend(facecolor=BG, edgecolor=GRID, labelcolor=FG, fontsize=11, loc="lower right")

    # 6: ruin dilution ceiling
    ax = axs[5]
    style(ax, "⑥ 破滅の希釈:到達できる報酬の天井",
          r"$U(\pi)\leq(1-q)R_{max}$  (定理1)  q=破滅確率", "破滅確率 q", "時間平均報酬の上限 U")
    qq = q[q <= frac]
    ax.fill_between(q, (1 - q) * R, R * 1.05, color=RED, alpha=.13)
    ax.plot(qq, (1 - qq) * R, color=GOLD, lw=3.5)
    ax.text(.04, 4.9, "到達できない領域", color=RED, fontsize=14)
    ax.text(.06, 0.6, "q を下げるほど天井が上がる\nq=0:NRMOが目指す端", color="#9fb0c3", fontsize=12.5)
    ax.plot([0], [R], "o", color=GREEN, ms=12)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, R * 1.05)

    fig.canvas.draw()


if __name__ == "__main__":
    draw(1.0)
    fig.savefig(os.path.join(HERE, "nrmo_math.png"), facecolor=BG)
    print("png ok")

    FR = 120
    HOLD = 48

    def upd(i):
        draw(min(1.0, (i + 1) / FR))
        return []

    ani = animation.FuncAnimation(fig, upd, frames=FR + HOLD, blit=False)
    ani.save(os.path.join(HERE, "nrmo_math.mp4"),
             writer=animation.FFMpegWriter(fps=24, codec="libx264",
                                           extra_args=["-pix_fmt", "yuv420p", "-crf", "20"]))
    print("mp4 ok")
