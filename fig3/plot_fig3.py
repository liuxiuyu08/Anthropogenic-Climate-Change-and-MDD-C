"""Fig. 3 """
import argparse
import csv
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


ROOT = Path(__file__).resolve().parent
COLOURS = {'Age': '#FF9896', 'Wealth': '#427AB2', 'Residence': '#F09148'}


def read_table(path):
    with path.open(encoding='utf-8-sig', newline='') as file:
        rows = sorted(csv.DictReader(file), key=lambda row: int(row['plot_order']))
    if [row['dimension'] for row in rows] != ['Age'] * 2 + ['Wealth'] * 5 + ['Residence'] * 2:
        raise ValueError('Expected two age groups, five wealth groups and two residence groups.')
    return rows


def draw(rows):
    plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'DejaVu Sans'],
                         'font.size': 8, 'pdf.fonttype': 42})
    fig, (left, right) = plt.subplots(1, 2, sharey=True, figsize=(8, 5),
                                     gridspec_kw={'width_ratios': [1.25, 1]})
    fig.subplots_adjust(left=.16, right=.98, bottom=.12, top=.87, wspace=.10)

    positions, labels = [], []
    previous = None
    for row in rows:
        group = row['dimension']
        colour = COLOURS[group]
        if group != previous:
            positions.append(len(labels))
            labels.append(group)
            previous = group
        y = len(labels)
        positions.append(y)
        labels.append(row['subgroup'].replace('Young Children', 'Young\nChildren'))

        baseline = float(row['baseline_percent'])
        shifted = float(row['shifted_attainment_percent'])
        low = float(row['shifted_ci_low_percent'])
        high = float(row['shifted_ci_high_percent'])
        loss = Decimal(row['relative_loss_percent'])

        left.hlines(y, shifted, baseline, color=colour, linewidth=2, alpha=.8)
        left.errorbar(shifted, y, xerr=[[shifted-low], [high-shifted]], fmt='o',
                      color=colour, markersize=5, capsize=2, zorder=3)
        left.plot(baseline, y, 'o', markerfacecolor='white', markeredgecolor=colour,
                  markersize=6, markeredgewidth=1.3, zorder=4)
        left.annotate(f"{float(row['change_pp']):.2f}", ((baseline+shifted)/2, y),
                      xytext=(0, 5), textcoords='offset points', ha='center')

        right.barh(y, float(loss), height=.68, color=colour, edgecolor=colour, alpha=.68, zorder=2)
        right.annotate(str(loss.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)), (float(loss), y),
                       xytext=(4, 0), textcoords='offset points', va='center')

    left.set_yticks(positions, labels)
    for tick in left.get_yticklabels():
        if tick.get_text() in COLOURS:
            tick.set_fontweight('bold')
    left.set_ylim(len(labels)-.4, -.6)
    left.tick_params(axis='y', length=0, pad=5)
    right.tick_params(axis='y', left=False, labelleft=False)
    for panel, letter, title in zip((left, right), 'ab', ('MDD-C attainment (%)', 'Relative loss from baseline (%)')):
        panel.set(xlim=(0, 33), xticks=(0, 10, 20, 30), xlabel=title)
        panel.grid(axis='x', color='.88', linestyle='--', linewidth=.6)
        panel.set_axisbelow(True)
        panel.spines[['top', 'right']].set_visible(False)
        panel.text(0, 1.13, letter, transform=panel.transAxes, fontsize=12, fontweight='bold')
    right.spines['left'].set_visible(False)
    left.legend(handles=[Line2D([], [], marker='o', linestyle='', color='.25',
                               markerfacecolor='white', label='Baseline'),
                         Line2D([], [], marker='o', linestyle='', color='.25',
                                label='After a 1-s.d. increase in R95p')],
                loc='lower left', bbox_to_anchor=(0, 1), ncol=2, frameon=False)
    return fig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT / 'Fig3_plot_data.csv')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'output')
    args = parser.parse_args()
    fig = draw(read_table(args.input))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output_dir / 'Fig3.pdf')
    fig.savefig(args.output_dir / 'Fig3.png', dpi=600)
    plt.close(fig)


if __name__ == '__main__':
    main()
