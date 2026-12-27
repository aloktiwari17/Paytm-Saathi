"""Plots for the Kaggle walkthrough. Drawing them requires no model or network."""
from html import escape
import json
from math import isfinite
from statistics import mean, pstdev

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, PercentFormatter

if __package__:
    from .language_policy import example, score
    from .policy import scenario
else:
    from language_policy import example, score
    from policy import scenario


INK, MUTED, GRID = '#142a40', '#51657a', '#dfe7ee'
TEAL, RUST, BLUE, PURPLE = '#08796c', '#bb4b30', '#285dc0', '#7551ad'


def _axes(ax, title, grid='y'):
    ax.set_facecolor('white')
    ax.set_title(title, loc='left', fontsize=12, weight='bold', color=INK, pad=13)
    ax.spines[:].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis=grid, color=GRID, linewidth=.8)
    ax.tick_params(length=0, pad=7, colors=MUTED, labelsize=10)


def _figure(rows, cols, size):
    return plt.subplots(rows, cols, figsize=size, facecolor='white', layout='constrained')


def _labels(ax, bars, labels):
    ax.bar_label(bars, labels=labels, padding=5, color=INK, fontsize=10, weight='medium')


def demo_group(flat=False):
    """Hand-written alternatives, scored by the same rules as the trainer."""
    brief, correct = example(scenario('loan', 'hinglish', 3, 'demo'))
    replies = [correct, correct.replace('16000', '4000'),
               correct.split('.')[0] + '.', correct + ' Loan approved!']
    if flat:
        replies[0] = correct.replace('01-04', '01-05')
    rewards = [score(brief, text) for text in replies]
    spread = pstdev(rewards)
    return dict(domain='loan', language='hinglish', approved=brief['approved'], replies=[
        dict(text=text, complete=True, reward=r, advantage=(r - mean(rewards)) / (spread + 1e-5))
        for text, r in zip(replies, rewards)
    ])


def demo_figure(sizes, group):
    fig = plt.figure(figsize=(10, 5.3), layout='constrained', facecolor='white')
    layout = fig.add_gridspec(2, 2, height_ratios=[1, 2.3], hspace=.12, wspace=.08)
    ax = fig.add_subplot(layout[0, :])
    _axes(ax, f"Practice data   /   {sum(sizes.values()):,} synthetic examples", 'x')
    left = 0
    for key, color in zip(('sft', 'grpo', 'validation', 'frozen'), (BLUE, TEAL, PURPLE, MUTED)):
        n = sizes[key]
        ax.barh(0, n, left=left, height=.78, color=color)
        ax.text(left + n / 2, 0, f"{key.upper() if key in ('sft', 'grpo') else key.title()}\n{n:,}",
                color='white', ha='center', va='center', fontsize=10, weight='medium')
        left += n
    ax.set(xlim=(0, left), xticks=[], yticks=[])
    names = ['A  Galat date' if group['replies'][0]['reward'] < 0 else 'A  Sahi jawab',
             'B  Galat amount', 'C  Date gayab', 'D  Jhootha promise']
    for i, (field, title, limit) in enumerate([
            ('reward', '1   Har jawab ka score', 1.5),
            ('advantage', '2   Group ke hisaab se signal', 2.5)]):
        ax = fig.add_subplot(layout[1, i])
        _axes(ax, title, 'x')
        values = [r[field] for r in group['replies']]
        ax.axvline(0, color=MUTED, lw=1)
        bars = ax.barh(range(4), values, height=.48, color=[TEAL if v > 0 else RUST for v in values])
        _labels(ax, bars, [f'{v:+.2f}' if v else '0' for v in values])
        ax.set_yticks(range(4), names if not i else list('ABCD'))
        ax.set(xlim=(-limit, limit), xticks=[-1, 0, 1] if not i else [-2, -1, 0, 1, 2])
        ax.invert_yaxis()
    return fig


def read_metrics(path):
    """One point per completed step. Ignore an in-flight final write during polling."""
    if not path.exists():
        return []
    points = {}
    for line in path.read_bytes().splitlines(keepends=True):
        if not line.endswith(b'\n'):
            continue
        row = json.loads(line)
        points[row['stage'], row['step']] = row
    return sorted(points.values(), key=lambda row: row['step'])


def progress_figure(rows):
    """SFT prose score and flat are placeholders. Only chart the measured SFT loss."""
    panels = [
        ('sft', 'loss', 'SFT   /   Example se fark (loss)', BLUE),
        ('grpo', 'score', 'GRPO   /   Average reward', TEAL),
        ('grpo', 'flat', 'GRPO   /   Same-score groups', RUST)]
    fig, axes = _figure(1, 3, (11.6, 3.4))
    for ax, (stage, field, title, color) in zip(axes, panels):
        _axes(ax, title)
        data = sorted((r['step'], r[field]) for r in rows if r['stage'] == stage)
        if not data:
            ax.text(.5, .5, 'Abhi data nahi hai', ha='center', color=MUTED, transform=ax.transAxes)
            ax.set(xticks=[], yticks=[])
            continue
        x, y = zip(*data)
        ax.plot(x, y, color=color, lw=2.2, marker='o', ms=5 if len(x) <= 25 else 2)
        ax.set_xlabel('Training step', color=MUTED)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
        ax.set_xlim(.7, max(x) + .7)
        if field == 'flat':
            ax.set(ylim=(-.05, 1.05), yticks=[0, .25, .5, .75, 1])
            ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
            label = f'{y[-1]:.0%}'
        else:
            if field == 'score':
                ax.set(ylim=(-1.1, 1.1), yticks=[-1, -.5, 0, .5, 1])
            else:
                ax.set_ylim(bottom=0, top=max([.1] + [v * 1.2 for v in y if isfinite(v)]))
            label = f'{y[-1]:.3f}'
        if isfinite(y[-1]):
            below = y[-1] > .7 * ax.get_ylim()[1]
            ax.annotate(label, data[-1], xytext=(0, -19 if below else 10), ha='center',
                        textcoords='offset points', color=color, weight='bold', fontsize=10)
    return fig


def group_table(group):
    """Model text is untrusted, including inside Kaggle display output."""
    lines = []
    for letter, item in zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ', group['replies']):
        text = escape(item['text']) + ('' if item['complete'] else ' [adhura]')
        lines.append(f"<tr><td>{letter}</td><td style='text-align:left'>{text}</td>"
                     f"<td>{item['reward']:+.2f}</td><td>{item['advantage']:+.2f}</td></tr>")
    return (f"<b>{escape(group['domain'])} · {escape(group['language'])}</b> &nbsp; "
            f"Approved message &nbsp; {escape(group['approved'])}"
            "<table style='width:100%;overflow-wrap:anywhere'><thead><tr><th></th>"
            "<th style='text-align:left'>Jawab</th><th>Reward</th><th>Signal</th></tr></thead>"
            "<tbody>" + ''.join(lines) + "</tbody></table>")


def comparison_figure(reports):
    names = list(reports)
    n = len(reports[names[0]])
    fig, axes = _figure(1, 2, (10, 3))
    for ax, counts in zip(axes, [False, True]):
        _axes(ax, f'Rules pass   /   {n} validation examples' if counts else 'Validation   /   Average reward', 'x')
        values = [sum(row['score'] >= .85 for row in reports[name]) if counts else
                  mean(row['score'] for row in reports[name]) for name in names]
        bars = ax.barh(names, values, height=.52, color=[MUTED, BLUE, TEAL])
        _labels(ax, bars, [f'{v}/{n}' if counts else f'{v:+.2f}' for v in values])
        ax.axvline(0, color=MUTED, lw=1)
        ax.set_xlim((0, n * 1.22) if counts else (-1.45, 1.45))
        if counts:
            ax.xaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
        ax.invert_yaxis()
    return fig
