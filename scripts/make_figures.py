"""Step 4.8: presentation/report figures from tracked result files only.

Reads docs/results/*.json (verified steps) and writes PNG + PDF to
docs/figures/. No experiment is rerun. Switching counts are not energy.

  python scripts/make_figures.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT/'docs/results'
OUT = ROOT/'docs/figures'
BLUE, ORANGE, AQUA = '#2a78d6', '#eb6834', '#1baf7a'
NEUTRAL, INK, MUTED, GRID = '#8a8984', '#0b0b0b', '#52514e', '#e4e3df'

plt.rcParams.update({
    'font.size': 11, 'axes.edgecolor': MUTED, 'axes.labelcolor': INK, 'xtick.color': MUTED,
    'ytick.color': MUTED, 'axes.spines.top': False, 'axes.spines.right': False,
    'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.8, 'axes.axisbelow': True,
    'figure.dpi': 150, 'savefig.bbox': 'tight', 'legend.frameon': False,
})


def load(name):
    return json.loads((RES/name).read_text())


def save(fig, name):
    OUT.mkdir(exist_ok=True)
    for ext in ('png', 'pdf'):
        fig.savefig(OUT/f'{name}.{ext}', metadata={'CreationDate': None} if ext == 'pdf' else None)
    plt.close(fig)


def accuracy_vs_switching():
    sweep = load('step-4.4-penalty-strength-sweep.json')['rows']
    ablation = load('step-4.9-penalty-ablation.json')['rows']
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    pts = sorted(((r['act_weight'], r['ref_toggle_rate'], 100*r['correct']/270) for r in sweep))
    ax.scatter([p[1] for p in pts], [p[2] for p in pts], s=46, color=AQUA, edgecolor='white',
               linewidth=1.5, label='λ sweep (0–1), seed 0', zorder=3)
    offsets = {0.3: (-44, -4), 1: (8, 2), 0.1: (-8, -16)}
    for lam, x, y in pts:
        if lam in offsets:
            ax.annotate(f'λ={lam:g}', (x, y), textcoords='offset points', xytext=offsets[lam],
                        fontsize=9, color=MUTED)
    for key, color, label in (('control', NEUTRAL, 'control (λ=0), seeds 1–4'),
                              ('batch', BLUE, 'batch-mean λ=0.3, seeds 1–4'),
                              ('sample', ORANGE, 'per-sample λ=0.3, seeds 1–4')):
        xs = [r['runs'][key]['rate'] for r in ablation]
        ys = [100*r['runs'][key]['hard_correct']/270 for r in ablation]
        ax.scatter(xs, ys, s=46, color=color, edgecolor='white', linewidth=1.5, label=label, zorder=3)
    ax.set_xlabel('Logical switching (changes per gate per image pair)')
    ax.set_ylabel('Validation accuracy (%)')
    ax.set_title('Accuracy vs logical switching across λ and seeds', loc='left', color=INK)
    ax.legend(loc='lower right', fontsize=9)
    save(fig, 'accuracy-vs-switching')


def survival():
    pair = load('step-4.5-repeated-seeds.json')['rows']
    seed1 = next(r for r in pair if r['seed'] == 1)
    probe = load('step-4.13-screening-probe.json')['metrics']
    m1 = 100*(1 - probe['penalty']['M1']/probe['control']['M1'])
    m2 = 100*(1 - probe['penalty']['M2']/probe['control']['M2'])
    ranking = load('step-4.11-board-activity-ranking.json')
    core_once = next(b for b in ranking['blocks'] if b['block'] == 'core')['timed']
    core_share = core_once / ranking['total_with_clock_once']
    stages = [('Logical gates\n(NumPy)', seed1['relative_switching_reduction_percent']),
              ('Mapped core\ntoggles (M1)', m1), ('Mapped core,\nfanout-weighted (M2)†', m2),
              ('Board total\n(estimate*)', m1*core_share)]
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    xs = range(len(stages))
    bars = ax.bar(xs, [v for _, v in stages], color=BLUE, width=0.6)
    bars[-1].set_color('white'); bars[-1].set_edgecolor(BLUE); bars[-1].set_hatch('///')
    for b, (_, v) in zip(bars, stages):
        ax.annotate(f'{v:.2f}%' if v < 1 else f'{v:.1f}%', (b.get_x() + b.get_width()/2, v),
                    textcoords='offset points', xytext=(0, 4), ha='center', fontsize=10, color=INK)
    ax.set_xticks(list(xs), [s for s, _ in stages], fontsize=9)
    ax.set_ylabel('Switching reduction, λ=0.3 vs control (%)')
    ax.set_title('How much of the saving survives (seed 1, λ=0.3 diagnostic)', loc='left', color=INK)
    ax.text(0, -0.36, f'*Not measured: mapped M1 × core share of routed-board transitions, clock counted once '
            f'({100*core_share:.2f}%; historical model, 8 UART requests).\n'
            '†2.37% excluding an input-register load difference. λ=0.3 seed 1 fails the 1-point accuracy rule. '
            'Routed timed core (step 4.14) pending.', transform=ax.transAxes, fontsize=7.5, color=MUTED)
    save(fig, 'switching-survival')


def board_breakdown():
    blocks = load('step-4.11-board-activity-ranking.json')['blocks']
    groups = {'UART counters: next-state logic + carry': 0, 'UART counters: registers': 0,
              'Clock (counted once)': 0, 'Other interface / I/O': 0, 'DLGN core (network)': 0}
    for b in blocks:
        name, t = b['block'], b['timed']
        if name == 'core':
            groups['DLGN core (network)'] += t
        elif name == 'clock':
            groups['Clock (counted once)'] += t/2   # pad net and global net carry the same signal
        elif name.endswith('.register'):
            groups['UART counters: registers'] += t
        elif name.split('.')[0] in ('idle_count', 'rx_timer', 'tx_timer'):
            groups['UART counters: next-state logic + carry'] += t
        else:
            groups['Other interface / I/O'] += t
    total = sum(groups.values())
    items = sorted(groups.items(), key=lambda kv: kv[1])
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ys = range(len(items))
    bars = ax.barh(ys, [100*v/total for _, v in items], color=BLUE, height=0.6)
    for b, (_, v) in zip(bars, items):
        ax.annotate(f'{100*v/total:.1f}%', (b.get_width(), b.get_y() + b.get_height()/2),
                    textcoords='offset points', xytext=(4, 0), va='center', fontsize=10, color=INK)
    ax.set_yticks(list(ys), [k for k, _ in items], fontsize=9)
    ax.set_xlabel('Share of routed-board timed transitions (%)')
    ax.set_title('Where the board switches (8 requests, 12 MHz)', loc='left', color=INK)
    ax.grid(axis='y', visible=False)
    save(fig, 'board-switching-breakdown')


def gray_counters():
    s = load('step-4.11-gray-counters.json')['summary']
    metrics = [('Interface flip-flops\n(mostly counters)', 'interface_ff_timed'), ('Interface\nLUT outputs', 'interface_lut_timed'),
               ('Interface\ncarry', 'interface_carry_timed'), ('Board total\n(clock once)', 'board_timed_clock_once')]
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    w = 0.36
    for i, (_, key) in enumerate(metrics):
        b, g = s[key]['binary']['mean']/1e6, s[key]['gray']['mean']/1e6
        ax.bar(i - w/2 - 0.01, b, w, color=BLUE, label='binary counters' if i == 0 else None)
        ax.bar(i + w/2 + 0.01, g, w, color=ORANGE, label='Gray counters' if i == 0 else None)
        rel = 100*s[key]['relative_change']
        ax.annotate(f'{rel:+.1f}%' if abs(rel) < 10 else f'{rel:+.0f}%', (i + w/2, g), textcoords='offset points', xytext=(0, 4),
                    ha='center', fontsize=10, color=INK)
    ax.set_xticks(range(len(metrics)), [m for m, _ in metrics], fontsize=9)
    ax.set_ylabel('Timed transitions (millions, mean of 3 seeds)')
    ax.set_title('Gray counters: fewer register flips, more board switching', loc='left', color=INK)
    ax.legend(loc='upper left', fontsize=9)
    save(fig, 'gray-counters')


def lambda_tradeoff():
    """Proposal Sec. VI trade-off across lambda for seed 1, in switching units (no energy)."""
    d = load('step-4.15-layer-targeting.json')['discovery']
    pts = sorted((float(c['label'][2:].replace('p', '.')), c['correct'], c['R_logical_pct'], c['R_M1_pct'],
                  c['eligible']) for c in d['candidates'] if c['label'].startswith('U_'))
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    w = 0.36
    for i, (lam, correct, logical, mapped, ok) in enumerate(pts):
        ax.bar(i - w/2 - 0.01, logical, w, color=NEUTRAL, label='logical gates (NumPy)' if i == 0 else None)
        ax.bar(i + w/2 + 0.01, mapped, w, color=BLUE, label='mapped core toggles (zero-delay sim)' if i == 0 else None)
        ax.annotate(f'{logical:.1f}%', (i - w/2, logical), textcoords='offset points', xytext=(0, 3),
                    ha='center', fontsize=9, color=INK)
        ax.annotate(f'{mapped:.1f}%', (i + w/2, mapped), textcoords='offset points', xytext=(0, 3),
                    ha='center', fontsize=9, color=INK)
    labels = [f'λ = {lam:g}\n{correct}/270 vs {d["control_correct"]}\n'
              f'{"within 1 pt" if ok else "fails 1-pt rule"}' for lam, correct, _, _, ok in pts]
    ax.set_xticks(range(len(pts)), labels, fontsize=9)
    ax.set_ylabel('Switching reduction vs control (%)')
    ax.set_title('λ trade-off, seed 1: logical vs mapped-core switching', loc='left', color=INK, fontsize=11)
    ax.legend(loc='upper left', fontsize=9)
    ax.grid(axis='x', visible=False)
    save(fig, 'lambda-tradeoff-seed1')


def main():
    accuracy_vs_switching()
    survival()
    board_breakdown()
    gray_counters()
    lambda_tradeoff()
    print('wrote', sorted(p.name for p in OUT.iterdir()))


if __name__ == '__main__':
    main()
