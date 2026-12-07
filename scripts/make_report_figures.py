"""Figures for the final technical report (docs/report/), IEEE column width.

Same data as scripts/make_figures.py (tracked, verified docs/results/*.json),
but without in-figure titles or footnotes: the LaTeX captions carry them.

Training curves and learned-gate histograms come from the step 4.5 runs
(runs/ is gitignored). The first call extracts them into the tracked file
docs/results/report-training-history.json; later calls read that file, so
the figures can be rebuilt without runs/. Nothing is retrained.

  python scripts/make_report_figures.py
"""
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT/'docs/results'
OUT = ROOT/'docs/report/figures'
HIST = RES/'report-training-history.json'
STEP45 = 'runs/step4.5-seeds.vyq2h2nf'
BLUE, ORANGE, AQUA = '#2a78d6', '#eb6834', '#1baf7a'
NEUTRAL, INK, MUTED, GRID = '#8a8984', '#0b0b0b', '#52514e', '#e4e3df'
COL_W = 3.45  # IEEE single-column width in inches
GATE_ORDER = ['FALSE', 'A_AND_B', 'A_AND_NOT_B', 'A', 'NOT_A_AND_B', 'B', 'XOR', 'OR',
              'NOR', 'XNOR', 'NOT_B', 'A_OR_NOT_B', 'NOT_A', 'NOT_A_OR_B', 'NAND', 'TRUE']  # Table 1 IDs 0..15

plt.rcParams.update({
    'font.size': 8, 'axes.labelsize': 8, 'xtick.labelsize': 7, 'ytick.labelsize': 7,
    'legend.fontsize': 7, 'axes.edgecolor': MUTED, 'axes.labelcolor': INK, 'xtick.color': MUTED,
    'ytick.color': MUTED, 'axes.spines.top': False, 'axes.spines.right': False,
    'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.6, 'axes.axisbelow': True,
    'savefig.bbox': 'tight', 'savefig.pad_inches': 0.02, 'legend.frameon': False,
    'pdf.fonttype': 42,
})


def load(name):
    return json.loads((RES/name).read_text())


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT/f'{name}.pdf', metadata={'CreationDate': None})
    fig.savefig(OUT/f'{name}.png', dpi=200)
    plt.close(fig)


def training_history():
    """Per-seed history and gate histogram for the step 4.5 control/lambda-0.3 pairs."""
    if HIST.exists():
        return json.loads(HIST.read_text())
    runs = {}
    for seed in (1, 2, 3, 4):
        for kind in ('control', 'penalty'):
            path = ROOT/STEP45/f'seed_{seed}_{kind}/metrics.json'
            m = json.loads(path.read_text())
            runs[f'seed_{seed}_{kind}'] = dict(
                metrics_path=str(path.relative_to(ROOT)),
                metrics_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                act_weight=m['args']['act_weight'], act_mode=m['args']['act_mode'],
                history=m['history'], gate_histogram=m['gate_histogram'],
                validation=m['validation'])
    data = dict(source='step 4.5 matched control (lambda 0) / batch-mean lambda 0.3 runs, seeds 1-4',
                note='classification_loss and activity_term are epoch means over training minibatches; '
                     'accuracies are on the 270 validation images; test evaluation deferred',
                runs=runs)
    HIST.write_text(json.dumps(data, indent=1) + '\n')
    return data


def training_curves(hist):
    runs = hist['runs']
    fig, axes = plt.subplots(1, 3, figsize=(2*COL_W + 0.3, 1.75))
    for kind, color, label in (('control', NEUTRAL, r'control ($\lambda$=0)'),
                               ('penalty', BLUE, r'batch-mean $\lambda$=0.3')):
        for seed in (1, 2, 3, 4):
            h = runs[f'seed_{seed}_{kind}']['history']
            ep = [r['epoch'] for r in h]
            kw = dict(color=color, lw=1.0, alpha=0.85, marker='o', ms=2,
                      label=label if seed == 1 else None)
            axes[0].plot(ep, [r['classification_loss'] for r in h], **kw)
            axes[1].plot(ep, [100*r['validation_hard_acc'] for r in h], **kw)
            if kind == 'penalty':
                axes[2].plot(ep, [r['activity_term'] for r in h], **kw)
    axes[0].set_ylabel(r'training $\mathcal{L}_{\mathrm{CE}}$')
    axes[1].set_ylabel('validation hard acc. (%)')
    axes[1].set_ylim(60, 96)
    axes[2].set_ylabel(r'training $\mathcal{L}_{\mathrm{act}}$')
    for ax, tag in zip(axes, 'abc'):
        ax.set_xlabel('epoch')
        ax.set_title(f'({tag})', loc='left', fontsize=8, color=INK)
    axes[0].legend(loc='upper right')
    fig.tight_layout(w_pad=1.2)
    save(fig, 'training-curves')


def accuracy_vs_switching():
    sweep = load('step-4.4-penalty-strength-sweep.json')['rows']
    ablation = load('step-4.9-penalty-ablation.json')['rows']
    fig, ax = plt.subplots(figsize=(COL_W, 2.45))
    pts = sorted(((r['act_weight'], r['ref_toggle_rate'], 100*r['correct']/270) for r in sweep))
    ax.scatter([p[1] for p in pts], [p[2] for p in pts], s=18, color=AQUA, edgecolor='white',
               linewidth=0.8, label=r'$\lambda$ sweep, seed 0', zorder=3)
    offsets = {0.3: (-26, -3), 1: (5, 1), 0.1: (-6, -10), 0: (3, 4)}
    for lam, x, y in pts:
        if lam in offsets:
            ax.annotate(rf'$\lambda$={lam:g}', (x, y), textcoords='offset points', xytext=offsets[lam],
                        fontsize=6.5, color=MUTED)
    for key, color, marker, label in (('control', NEUTRAL, 'o', r'control, seeds 1–4'),
                                      ('batch', BLUE, 's', r'batch-mean $\lambda$=0.3, seeds 1–4'),
                                      ('sample', ORANGE, '^', r'per-sample $\lambda$=0.3, seeds 1–4')):
        xs = [r['runs'][key]['rate'] for r in ablation]
        ys = [100*r['runs'][key]['hard_correct']/270 for r in ablation]
        ax.scatter(xs, ys, s=18, marker=marker, color=color, edgecolor='white', linewidth=0.6,
                   label=label, zorder=3)
    ax.set_xlabel('logical switching (changes per gate per image pair)')
    ax.set_ylabel('validation accuracy (%)')
    ax.legend(loc='lower right', handletextpad=0.2, borderaxespad=0.2)
    save(fig, 'accuracy-vs-switching')


def survival():
    """Seed-1 lambda-0.3 reduction at each measurement stage."""
    lam = {float(c['label'][2:].replace('p', '.')): c
           for c in load('step-4.15-layer-targeting.json')['discovery']['candidates']
           if c['label'].startswith('U_')}
    energy = load('energy-pair-v1.json')['comparison']['logic_dynamic_energy_saving_percent']
    fig, ax = plt.subplots(figsize=(COL_W, 2.0))
    w = 0.38
    xs = sorted(lam)
    for i, l in enumerate(xs):
        c = lam[l]
        for off, v, color, label in ((-w/2, c['R_logical_pct'], NEUTRAL, 'logical gates'),
                                     (w/2, c['R_M1_pct'], BLUE, 'mapped core (M1)')):
            ax.bar(i + off, v, w*0.95, color=color, label=label if i == 0 else None)
            ax.annotate(f'{v:.1f}', (i + off, v), textcoords='offset points', xytext=(0, 1.5),
                        ha='center', fontsize=6.5, color=INK)
    i = xs.index(0.3)
    ax.plot([i + w/2 + 0.32], [energy], marker='D', ms=4, color=ORANGE, ls='none',
            label='est. logic energy')
    ax.annotate(f'{energy:.2f}', (i + w/2 + 0.32, energy), textcoords='offset points', xytext=(0, 3),
                ha='center', fontsize=6.5, color=INK)
    ctrl = load('step-4.15-layer-targeting.json')['discovery']['control_correct']
    ax.set_xticks(range(len(xs)), [rf'$\lambda$={l:g}' + f'\n{lam[l]["correct"]} vs {ctrl}'
                                   for l in xs])
    ax.set_xlim(-0.6, len(xs) - 0.25)
    ax.set_ylabel('reduction vs control (%)')
    ax.set_ylim(0, 18)
    # legend above the axes so it cannot cover the tall lambda=0.3 bar
    h, lab = ax.get_legend_handles_labels()
    order = [lab.index(x) for x in ('logical gates', 'mapped core (M1)', 'est. logic energy')]
    ax.legend([h[k] for k in order], [lab[k] for k in order], loc='lower left',
              bbox_to_anchor=(0.0, 1.0), ncol=3, borderaxespad=0.1,
              columnspacing=0.9, handletextpad=0.3, handlelength=1.2)
    ax.grid(axis='x', visible=False)
    save(fig, 'switching-survival')


def board_breakdown():
    blocks = load('step-4.11-board-activity-ranking.json')['blocks']
    groups = {'UART counters: logic + carry': 0, 'UART counters: registers': 0,
              'clock (counted once)': 0, 'other interface / I/O': 0, 'DLGN core (network)': 0}
    for b in blocks:
        name, t = b['block'], b['timed']
        if name == 'core':
            groups['DLGN core (network)'] += t
        elif name == 'clock':
            groups['clock (counted once)'] += t/2   # pad net and global net carry the same signal
        elif name.endswith('.register'):
            groups['UART counters: registers'] += t
        elif name.split('.')[0] in ('idle_count', 'rx_timer', 'tx_timer'):
            groups['UART counters: logic + carry'] += t
        else:
            groups['other interface / I/O'] += t
    total = sum(groups.values())
    items = sorted(groups.items(), key=lambda kv: kv[1])
    fig, ax = plt.subplots(figsize=(COL_W, 1.55))
    ys = range(len(items))
    bars = ax.barh(ys, [100*v/total for _, v in items], color=BLUE, height=0.6)
    bars[0].set_color(ORANGE)
    for b, (_, v) in zip(bars, items):
        ax.annotate(f'{100*v/total:.1f}%', (b.get_width(), b.get_y() + b.get_height()/2),
                    textcoords='offset points', xytext=(2, 0), va='center', fontsize=7, color=INK)
    ax.set_yticks(list(ys), [k for k, _ in items])
    ax.set_xlabel('share of routed-board timed transitions (%)')
    ax.set_xlim(0, 62)
    ax.grid(axis='y', visible=False)
    save(fig, 'board-switching-breakdown')


def gate_histogram(hist):
    runs = hist['runs']
    fig, ax = plt.subplots(figsize=(COL_W, 1.9))
    w = 0.4
    for off, kind, color, label in ((-w/2, 'control', NEUTRAL, r'control ($\lambda$=0)'),
                                    (w/2, 'penalty', BLUE, r'batch-mean $\lambda$=0.3')):
        mean = [sum(runs[f'seed_{s}_{kind}']['gate_histogram'][g] for s in (1, 2, 3, 4))/4
                for g in GATE_ORDER]
        ax.bar([i + off for i in range(16)], mean, w*0.95, color=color, label=label)
    labels = ['0', r'$a\wedge b$', r'$a\wedge\neg b$', r'$a$', r'$\neg a\wedge b$', r'$b$', 'XOR',
              r'$a\vee b$', 'NOR', 'XNOR', r'$\neg b$', r'$a\vee\neg b$', r'$\neg a$', r'$\neg a\vee b$',
              'NAND', '1']
    ax.set_xticks(range(16), labels, rotation=60, ha='right', fontsize=6.5)
    ax.set_ylabel('gates per model\n(mean of 4 seeds)')
    ax.legend(loc='upper center', ncol=2, borderaxespad=0.0)
    ax.set_ylim(0, 560)
    ax.grid(axis='x', visible=False)
    save(fig, 'gate-histogram')


def main():
    hist = training_history()
    training_curves(hist)
    accuracy_vs_switching()
    survival()
    board_breakdown()
    gate_histogram(hist)
    print('wrote', sorted(p.name for p in OUT.iterdir()))


if __name__ == '__main__':
    main()
