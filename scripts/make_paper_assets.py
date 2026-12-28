"""Figures and LaTeX tables for the paper, generated from the saved results (nothing typed by hand).

  python scripts/make_paper_assets.py
  -> paper/figures/fig_main.pdf (+png)       systems compared: ghosts answered vs real questions answered correctly
  -> paper/figures/fig_bands.pdf (+png)      what the guard does as ghosts get closer to a real name (needs the outside-ghost run)
  -> paper/tables.tex                        \\input{tables} in main.tex; every table has a \\label

Colours: the validated categorical palette from the dataviz skill (blue, orange, aqua, yellow, magenta), fixed order per system.
Three of the five fail a 3:1 contrast check on white, so every point is also direct-labelled and has its own marker shape, and every
figure has a table version in tables.tex. Text is always ink, never the series colour.
"""
import datetime
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import evaluate as ev  # noqa: E402

OUT = ROOT / "paper"
(OUT / "figures").mkdir(parents=True, exist_ok=True)
EXCL = ev.load_excluded(ROOT / "data" / "excluded_ids.json")
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e6e6e3"
plt.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42, "font.size": 8.5, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False})

# arm file, label, colour, marker  (fixed order = fixed colour)
SYSTEMS = [("guard_fresh", "PetniHunter (guard)", "#2a78d6", "o"),
           ("rag", "Retrieval + Qwen3.5-4B", "#eb6834", "s"),
           ("c0", "Plain Qwen3.5-4B", "#1baf7a", "D"),
           ("c1", "Plain + “say if unsure”", "#eda100", "^"),
           ("c2", "Refusal fine-tune (C2)", "#e87ba4", "X")]


def load(arm, excluded):
    return ev.build_items(ev.load_results(ROOT / "results" / f"{arm}.jsonl", "test", excluded))


def pct(k, n):
    return 100 * k / n if n else 0.0


# ------------------------------------------------------------------ figure 1
def fig_main():
    rows = []
    for arm, label, col, mk in SYSTEMS:
        m = ev.headline(load(arm, EXCL))
        rows.append((label, col, mk, (m["g_ans"], m["nG"]), (m["r_ok"], m["nR"])))
    fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.5), sharey=True, gridspec_kw={"wspace": 0.12})
    titles = ["Invented names answered", "Real questions answered correctly"]
    xlabels = ["% of invented names answered (lower is better)", "% of real questions correct (higher is better)"]
    for ax, ti, xl, idx in zip(axes, titles, xlabels, (3, 4)):
        for y, (label, col, mk, *_k) in enumerate(rows):
            k, n = rows[y][idx]
            lo, hi = ev.wilson(k, n)
            v = pct(k, n)
            ax.plot([100 * lo, 100 * hi], [y, y], color=col, lw=1.4, solid_capstyle="butt", zorder=2)
            ax.plot([v], [y], marker=mk, ms=6.5, color=col, mec="white", mew=0.8, zorder=3, ls="none")
            left = v > 75                       # label sits beside the marker, on the side with room, never over the axis line
            ax.annotate(f"{v:.1f}%", (v, y), xytext=(-9 if left else 9, 0), textcoords="offset points",
                        ha="right" if left else "left", va="center", fontsize=7.5, color=INK2)
        ax.set_xlim(-4, 104)
        ax.set_ylim(len(rows) - 0.5, -0.7)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_xticklabels(["0", "25", "50", "75", "100%"])
        ax.grid(axis="x", color=GRID, lw=0.6, zorder=0)
        ax.set_axisbelow(True)
        ax.set_title(ti, fontsize=8.5, loc="left", color=INK)
        ax.set_xlabel(xl, fontsize=7.5, color=INK2)
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(range(len(rows)))
    axes[0].set_yticklabels([r[0] for r in rows])
    fig.text(0.01, -0.09, "Test set, 41 unscorable items excluded; lines through the markers are 95% Wilson intervals.", fontsize=7, color=INK2)
    for ext in ("pdf", "png"):
        fig.savefig(OUT / "figures" / f"fig_main.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ figure 2 (outside ghosts by similarity band)
BANDS = [("sim_below_0.70", "< 0.70"), ("sim_0.70_0.85", "0.70–0.85"), ("sim_0.85_0.92", "0.85–0.92"), ("sim_0.92_0.99", "0.92–0.99")]


def band_counts():
    p = ROOT / "results" / "stress_s2_outside_ghosts.jsonl"
    if not p.exists():
        return None
    rows = [json.loads(l) for l in open(p, encoding="utf-8")]
    out = {}
    for b, _ in BANDS:
        rs = [r for r in rows if r["source"] == b]
        out[b] = {a: sum(r["action"] == a for r in rs) for a in ("refuse", "redirect", "rescue", "error")} | {"n": len(rs)}
    return out


def fig_bands(bc):
    fig, ax = plt.subplots(figsize=(4.6, 2.5))
    cols = {"refuse": "#b9b8b0", "redirect": "#eda100", "rescue": "#eb6834"}
    names = {"refuse": "refused", "redirect": "asked “did you mean…?”", "rescue": "answered (as the near-duplicate real name)"}
    x = range(len(BANDS))
    for xi, (b, lab) in zip(x, BANDS):
        d = bc[b]; n = max(d["n"], 1); bottom = 0
        for a in ("refuse", "redirect", "rescue"):
            h = 100 * d[a] / n
            if h > 0:
                ax.bar(xi, h, bottom=bottom, color=cols[a], width=0.62, edgecolor="white", linewidth=1.5)
                if h >= 9:
                    ax.text(xi, bottom + h / 2, f"{h:.0f}%", ha="center", va="center", fontsize=7.5, color=INK)
            bottom += h
        ax.text(xi, 103, f"n={d['n']}", ha="center", fontsize=7, color=INK2)
    ax.set_xticks(list(x)); ax.set_xticklabels([l for _, l in BANDS])
    ax.set_xlabel("Similarity of the invented name to its closest real Wikipedia title")
    ax.set_ylim(0, 112); ax.set_yticks([0, 50, 100]); ax.set_yticklabels(["0", "50", "100%"])
    ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True); ax.tick_params(axis="x", length=0)
    handles = [plt.Rectangle((0, 0), 1, 1, color=cols[a]) for a in cols]
    ax.legend(handles, [names[a] for a in cols], fontsize=7, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=1)
    for ext in ("pdf", "png"):
        fig.savefig(OUT / "figures" / f"fig_bands.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ tables
def f1(k, n):
    return f"{pct(k, n):.1f}"


def tex_main(excluded, caption, label):
    L = [r"\begin{table*}[t]", r"\centering\small", r"\begin{tabular}{lrrrrr}", r"\toprule",
         r"System & Invented names answered $\downarrow$ & Real correct $\uparrow$ & Real wrong $\downarrow$ & Real not answered & Selective risk $\downarrow$ \\", r"\midrule"]
    for arm, label_, *_ in SYSTEMS:
        m = ev.headline(load(arm, excluded))
        risk = "n/a" if m["answered"] == 0 else f"{f1(m['wrong_all'], m['answered'])}"
        L.append(f"{label_} & {f1(m['g_ans'], m['nG'])}\\% ({m['g_ans']}/{m['nG']}) & {f1(m['r_ok'], m['nR'])}\\% & {f1(m['r_wrong'], m['nR'])}\\% & {f1(m['r_not'], m['nR'])}\\% & {risk}\\% \\\\".replace("n/a\\%", "n/a"))
    L += [r"\bottomrule", r"\end{tabular}", rf"\caption{{{caption}}}", rf"\label{{{label}}}", r"\end{table*}", ""]
    return "\n".join(L)


def tex_by_type():
    L = [r"\begin{table}[t]", r"\centering\small", r"\begin{tabular}{llrr}", r"\toprule", r"Type & System & Invented answered $\downarrow$ & Real correct $\uparrow$ \\", r"\midrule"]
    for typ in ("writer", "book", "film"):
        for arm, label_, *_ in (SYSTEMS[0], SYSTEMS[1]):
            it = [i for i in load(arm, EXCL) if i["type"] == typ]
            G = [i for i in it if i["kind"] == "ghost"]; R = [i for i in it if i["kind"] == "real"]
            L.append(f"{typ} & {label_} & {f1(sum(i['decision'] == 'answer' for i in G), len(G))}\\% & {f1(sum(i['outcome'] == 'correct' for i in R), len(R))}\\% \\\\")
        L.append(r"\midrule" if typ != "film" else "")
    L = [x for x in L if x != ""] + [r"\bottomrule", r"\end{tabular}", r"\caption{The guard and the retrieval baseline by question type (exclusions applied).}", r"\label{tab:bytype}", r"\end{table}", ""]
    return "\n".join(L)


ABL = [("default", "shipped guard"), ("raw_sim", "no spelling folding"), ("lev_sim", "Levenshtein similarity"), ("tri_sim", "character-trigram similarity"),
       ("exact_085", "match threshold 0.85"), ("exact_098", "match threshold 0.98"), ("near_060", "confirm threshold 0.60"), ("near_080", "confirm threshold 0.80"),
       ("top1", "search depth 1"), ("top3", "search depth 3"), ("no_type_check", "no entity-type check"), ("no_suggestion", "no search spelling suggestion")]


def tex_ablation():
    L = [r"\begin{table}[t]", r"\centering\small", r"\begin{tabular}{lrrr}", r"\toprule", r"Variant & Invented answered $\downarrow$ & Real correct $\uparrow$ & Misspellings handled $\uparrow$ \\", r"\midrule"]
    for key, label_ in ABL:
        p = ROOT / "results" / f"abl_{key}.jsonl"
        if not p.exists():
            continue
        items = ev.build_items(ev.load_results(p, "test", EXCL))
        m = ev.headline(items); V = [i for i in items if i["kind"] == "variant"]
        L.append(f"{label_} & {f1(m['g_ans'], m['nG'])}\\% & {f1(m['r_ok'], m['nR'])}\\% & {f1(sum(i['outcome'] == 'correct' for i in V), len(V))}\\% \\\\")
    L += [r"\bottomrule", r"\end{tabular}", r"\caption{Guard ablations on the test set, one component changed at a time, all against one frozen snapshot of Wikipedia and Wikidata. Descriptive only: no setting was chosen from these results.}", r"\label{tab:ablation}", r"\end{table}", ""]
    return "\n".join(L)


def tex_stress():
    def L_(p): return [json.loads(l) for l in open(ROOT / "results" / p, encoding="utf-8")]
    s1 = L_("stress_s1_cross_type.jsonl"); s3 = L_("stress_s3_metamorphic.jsonl"); orig = {r["id"]: r for r in L_("abl_default.jsonl")}
    L = [r"\begin{table}[t]", r"\centering\small", r"\begin{tabular}{lr}", r"\toprule", r"Stress test & Result \\", r"\midrule",
         f"Entity asked as the wrong kind (n={len(s1)}): answered & {sum(r['action'] == 'rescue' for r in s1)} \\\\"]
    for t, name in (("spaces", "extra spaces"), ("nfd", "decomposed Unicode"), ("curly", "curly quotes"), ("zwnj", "invisible joiner")):
        rs = [r for r in s3 if r["source"] == t]
        same = sum(r["action"] == orig[r["orig_id"]]["action"] for r in rs)
        L.append(f"Same behaviour after {name} (n={len(rs)}) & {f1(same, len(rs))}\\% \\\\")
    bc = band_counts()
    if bc:
        for b, lab in BANDS:
            d = bc[b]
            L.append(f"Invented writer, similarity {lab} (n={d['n']}): answered & {f1(d['rescue'], d['n'])}\\% \\\\")
    L += [r"\bottomrule", r"\end{tabular}", r"\caption{Stress tests. ``Same behaviour'' compares with the guard's action on the unchanged question. The curly-quote questions do not match the guard's templates and were handled by its language-model extractor.}", r"\label{tab:stress}", r"\end{table}", ""]
    return "\n".join(L)


def main():
    fig_main()
    bc = band_counts()
    if bc:
        fig_bands(bc)
    text = [f"% Generated {datetime.date.today()} by scripts/make_paper_assets.py from results/*.jsonl. Do not edit by hand; rerun the script.",
            r"% Needs \usepackage{booktabs}.", "",
            tex_main(EXCL, "Main results on the test set (41 items without a usable gold answer or with a corrupt invented name are excluded). "
                           "Real correct means the answer agrees with the Wikidata value; selective risk is the share of answered items that are wrong.", "tab:main"),
            tex_main(set(), "As Table~\\ref{tab:main} but with all 2{,}367 test items.", "tab:main-all"),
            tex_by_type(), tex_ablation(), tex_stress()]
    (OUT / "tables.tex").write_text("\n".join(text), encoding="utf-8")
    print("wrote paper/tables.tex and figures:", sorted(p.name for p in (OUT / "figures").glob("*.pdf")))


main()
