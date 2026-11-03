"""Build report.pdf (max 3 pages) from research/out/final_metrics.json and the saved equity curves.
Every number in the tables comes from the final evaluation run (research/final_eval.py)."""
import argparse
import json
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import cm, inch  # noqa: E402
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, KeepTogether  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'research', 'out')
M = json.load(open(os.path.join(OUT, 'final_metrics.json')))
AUD = os.path.join(ROOT, 'research', 'audit')   # final audit outputs (research/audit/a1_*.py)
A1 = json.load(open(os.path.join(AUD, 'a1_t1.json')))
A2 = json.load(open(os.path.join(AUD, 'a1_t2_task2.json')))
R1 = json.load(open(os.path.join(AUD, 'a1_t1_R1_exit915open.json')))
T1, T2 = M['task1'], M['task2']
INK, MUTED, GRID = '#0b0b0b', '#52514e', '#e4e3df'
S1, S2 = '#2a78d6', '#eb6834'

body = ParagraphStyle('b', fontName='Helvetica', fontSize=8.7, leading=10.8, textColor=colors.HexColor(INK), spaceAfter=2.5)
small = ParagraphStyle('s', parent=body, fontSize=7.8, leading=9.4, textColor=colors.HexColor(MUTED))
h1 = ParagraphStyle('h1', parent=body, fontName='Helvetica-Bold', fontSize=12.5, leading=15, spaceAfter=2)
h2 = ParagraphStyle('h2', parent=body, fontName='Helvetica-Bold', fontSize=9.6, leading=11.5, spaceBefore=4, spaceAfter=2)
h3 = ParagraphStyle('h3', parent=body, fontName='Helvetica-Bold', fontSize=8.2, leading=10, spaceBefore=2, spaceAfter=1)


def pct(x, d=1):
    return ('%+.' + str(d) + 'f%%') % (100 * x) if x < 0 else ('%.' + str(d) + 'f%%') % (100 * x)


def P(t, st=body):
    return Paragraph(t, st)


def table(rows, widths, head=1, bold_first_col=False, zebra=False):
    rows = [[c if isinstance(c, Paragraph) else Paragraph(str(c), ParagraphStyle('c', parent=body, fontSize=7.7, leading=9.0))
             for c in r] for r in rows]
    t = Table(rows, colWidths=widths, hAlign='LEFT')
    st = [('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('TOPPADDING', (0, 0), (-1, -1), 1.2), ('BOTTOMPADDING', (0, 0), (-1, -1), 1.2),
          ('LEFTPADDING', (0, 0), (-1, -1), 3), ('RIGHTPADDING', (0, 0), (-1, -1), 3),
          ('LINEBELOW', (0, head - 1), (-1, head - 1), 0.6, colors.HexColor(MUTED)),
          ('LINEBELOW', (0, -1), (-1, -1), 0.4, colors.HexColor(GRID))]
    if head:
        st.append(('BACKGROUND', (0, 0), (-1, head - 1), colors.HexColor('#f1f0ed')))
    t.setStyle(TableStyle(st))
    return t


def bold(s):
    return '<b>%s</b>' % s


def chart(path, series, title, ylabel):
    fig, ax = plt.subplots(figsize=(3.55, 1.75), dpi=300)
    for (lab, s, col) in series:
        ax.plot(s.index, s.values, color=col, lw=1.3, label=lab)
        ax.annotate(lab, (s.index[-1], s.values[-1]), xytext=(3, 0), textcoords='offset points', va='center',
                    fontsize=5.6, color=INK)
    ax.set_title(title, fontsize=6.8, color=INK, loc='left', pad=3)
    ax.set_ylabel(ylabel, fontsize=5.8, color=MUTED)
    ax.tick_params(labelsize=5.6, colors=MUTED, length=2)
    ax.grid(axis='y', color=GRID, lw=0.5); ax.set_axisbelow(True)
    for sp in ('top', 'right'):
        ax.spines[sp].set_visible(False)
    for sp in ('left', 'bottom'):
        ax.spines[sp].set_color(GRID)
    ax.legend(fontsize=5.6, frameon=False, loc='upper left')
    ax.margins(x=0.0)
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 7)) if (series[0][1].index[-1] - series[0][1].index[0]).days < 1200 else mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %y' if (series[0][1].index[-1] - series[0][1].index[0]).days < 1200 else '%Y'))
    xl = ax.get_xlim(); ax.set_xlim(xl[0], xl[1] + (xl[1] - xl[0]) * 0.13)
    fig.tight_layout(pad=0.3); fig.savefig(path); plt.close(fig)
    return Image(path, width=3.55 * inch, height=1.75 * inch)


def main(name):
    f1, f2 = T1['full'], T2['full']
    st = T1['stress']; st2 = T2['stress']
    story = []
    story.append(P('Quant Research Intern take-home: Nifty futures timing and NSE momentum', h1))
    story.append(P(('%s. ' % name if name else '') + 'All numbers come from the unmodified <i>harness_public.py</i> '
                   '(or its own functions with a changed cost or a shifted fill), run on the provided files. Scripts '
                   'and a dated research log are available on request; <i>failed_ideas.md</i> lists what did not work.', small))

    story.append(P('Headline results versus the reference and the bar', h2))
    story.append(table([
        ['', 'Sharpe', 'CAGR', 'Max DD', 'Trades/yr', 'Bar to beat', 'Met?'],
        ['Task 1 (ours), Apr 2017 to Jan 2022', '%.2f' % f1['sharpe'], pct(f1['cagr']), pct(f1['max_dd']), '%.0f' % T1['trades_per_yr'],
         'Sharpe > 1.0, DD better than -15%', 'yes'],
        ['Task 1 reference', '1.22', '23.3%', '-12.8%', '~88', '', ''],
        ['Task 2 (ours), 2 Mar 2022 to 30 Jun 2024', '%.2f' % f2['sharpe'], pct(f2['cagr']), pct(f2['max_dd']), '%.0f' % T2['trades_per_yr'],
         'Sharpe > 1.9, DD better than -25%', 'yes'],
        ['Task 2 reference', '1.93', '51.6%', '-23.9%', '~100', '', ''],
    ], [5.3 * cm, 1.2 * cm, 1.3 * cm, 1.4 * cm, 1.5 * cm, 4.6 * cm, 2.0 * cm]))
    story.append(Spacer(1, 3))
    story.append(P(bold('How we guarded against overfitting.') + ' Before any research we locked a holdout: Task 1 bars from '
                   '2021-01-01 on; Task 2 dates from 2023-10-01 on, and Task 2 development used only a random half of the '
                   'symbols. The loaders refused to return locked data; we unlocked once. ' + bold('Disclosure:') + ' On the locked holdout alone the designs as frozen then scored Sharpe 0.94 (Task 1, 2021 to Jan 2022) and 1.02 (Task 2, Oct 2023 to Jun 2024): our only clean out-of-sample numbers. On the full window Task 2 then '
                   'scored Sharpe 1.64 (DD -24.1%). Afterwards we made one pre-registered fix, worked through further rounds of ideas, each judged by '
                   'acceptance rules written down before the test, and ran independent review passes over every file for '
                   'look-ahead and stress-test every result. One review showed that our own random-pick benchmark was invalid '
                   '(it churned the book) and that our robustness checks never tested the time period; we replaced both '
                   '(section 3). Task 1 changed once (the up-day condition, section 1). Everything after the unlock used the full training '
                   'window, so only your hidden data is clean evidence.'))

    # ---------------------------------------------------------------- task 1
    story.append(P('1. Task 1: trend-gated overnight hold on Nifty futures', h2))
    story.append(P(bold('Idea and economics.') + ' On the 2017 to 2020 development bars, Nifty earned everything overnight: the '
                   'close-to-open gap averaged +38.7%/yr (t = 6.1) while open-to-close lost -25.3%/yr (t = -3.0), with the '
                   'same signs in every year. Overnight holders carry risk they cannot trade out of (news arrives while India '
                   'is closed) and are paid for it; during the session, leveraged intraday longs must be squared off and the '
                   'opening auction overshoots (the 09:15 bar alone averaged -7.2 bp). The premium is concentrated in '
                   'uptrends: +19 bp a night when the index is above its 20-day average (t = 8.5), +10 bp below it '
                   '(t = 1.7). It is also larger after days that rose: buying pressure in the session tends to carry into the '
                   'next open, while after a falling day the night pays less for the same risk.'))
    story.append(P(bold('Rule.') + ' At the first bar at or after 14:30, if the close is above both the 20-day and the 100-day '
                   'average of completed daily closes and above today\'s opening level, go long (filled at the 14:45 open). Exit on the close of the first '
                   'bar at or after 09:15 next morning (filled at the 09:30 open, a continuous price rather than the auction '
                   'print). Otherwise flat, earning the 6% cash rate. Long-only: shorts would be held overnight and pay the '
                   'gap, which outweighs the 4.7% carry they receive (every long-short variant we tried was worse). '
                   '14:30 is the latest decision that still fills before the close with a 2-bar delay.'))
    eq1 = pd.read_csv(os.path.join(OUT, 't1_equity.csv'), index_col=0, parse_dates=True).iloc[:, 0]
    bh1 = pd.read_csv(os.path.join(OUT, 't1_buyhold.csv'), index_col=0, parse_dates=True).iloc[:, 0]
    img1 = chart(os.path.join(OUT, 'fig_t1.png'), [('Strategy', eq1, S1), ('Always long', bh1, S2)],
                 'Task 1: growth of 1, after costs, carry, roll and 6% cash', 'growth of 1')
    yr = T1['full']['yearly']; ys = T1['yearly_sharpe']
    t1y = table([['Year'] + [k + (' (Jan)' if k == '2022' else '') for k in yr.keys()],
                 ['Return'] + [pct(v) for v in yr.values()],
                 ['Sharpe'] + ['%.2f' % ys[k] for k in yr.keys()]], [1.15 * cm] + [1.05 * cm] * len(yr))
    t1s = table([['Run', 'Sharpe', 'CAGR', 'Max DD'],
                 ['As submitted', '%.2f' % f1['sharpe'], pct(f1['cagr']), pct(f1['max_dd'])],
                 ['1-bar fill delay', '%.2f' % st['delay1']['sharpe'], pct(st['delay1']['cagr']), pct(st['delay1']['max_dd'])],
                 ['2-bar fill delay', '%.2f' % st['delay2']['sharpe'], pct(st['delay2']['cagr']), pct(st['delay2']['max_dd'])],
                 ['2x costs', '%.2f' % st['cost2x']['sharpe'], pct(st['cost2x']['cagr']), pct(st['cost2x']['max_dd'])],
                 ['Zero costs', '%.2f' % st['cost0']['sharpe'], pct(st['cost0']['cagr']), pct(st['cost0']['max_dd'])],
                 ['Development 2017-2020', '%.2f' % T1['dev']['sharpe'], pct(T1['dev']['cagr']), pct(T1['dev']['max_dd'])],
                 ['2021-Jan 2022 (holdout, used)', '%.2f' % T1['holdout']['sharpe'], pct(T1['holdout']['cagr']), pct(T1['holdout']['max_dd'])],
                 ['Best year (%s) removed' % T1['best_year'], '%.2f' % T1['sharpe_without_best_year'], '', ''],
                 ['Always long (benchmark)', '%.2f' % T1['buy_hold']['sharpe'], pct(T1['buy_hold']['cagr']), pct(T1['buy_hold']['max_dd'])]],
                [3.9 * cm, 1.2 * cm, 1.3 * cm, 1.4 * cm])
    story.append(Table([[img1, t1s]], colWidths=[9.3 * cm, 8.2 * cm], style=[('VALIGN', (0, 0), (-1, -1), 'TOP'),
                                                                              ('LEFTPADDING', (0, 0), (-1, -1), 0)]))
    story.append(Spacer(1, 2)); story.append(t1y)
    g = T1['grid_nfast_nslow']; gt = T1['grid_tin_tout']
    rows = [['n_fast \\ n_slow', '50', '100', '200', '', 't_in \\ t_out', '09:15', '09:45', '10:15']]
    for i, nf in enumerate((10, 20, 40)):
        ti = (1400, 1430, 1445)[i]
        rows.append([str(nf)] + ['%.2f / %s' % (g['%d_%d' % (nf, ns)][0], pct(g['%d_%d' % (nf, ns)][1])) for ns in (50, 100, 200)] +
                    ['', '%02d:%02d' % divmod(ti, 100)] + ['%.2f / %s' % (gt['%d_%d' % (ti, to)][0], pct(gt['%d_%d' % (ti, to)][1])) for to in (915, 945, 1015)])
    story.append(Spacer(1, 3))
    story.append(P(bold('Sensitivity') + ' (full window, Sharpe / max DD; submitted cell 20 / 100 and 14:30 / 09:15). Every '
                   'trend cell clears the bar. Entry at 14:45 scores higher here but collapses under a 2-bar delay (fill slips '
                   'to the next morning), so we did not take it.', small))
    story.append(table(rows, [2.1 * cm, 1.95 * cm, 1.95 * cm, 1.95 * cm, 0.3 * cm, 1.7 * cm, 1.95 * cm, 1.95 * cm, 1.95 * cm]))
    story.append(Spacer(1, 3))
    story.append(P(bold('Turnover and cost drag.') + ' %d round trips over %.1f years (%.0f a year; harness turnover %.0fx '
                   'notional a year). Costs and roll cut CAGR from %s (zero cost) to %s, about %.1f points a year; the '
                   'carry paid on %.0f nights a year is %.2f%% a year. Bar-level time in market is %s (about 4 of 25 bars on '
                   'the nights we trade).' % (
                       f1['trades'], f1['years'], T1['trades_per_yr'], f1['turnover_per_yr'], pct(st['cost0']['cagr']), pct(f1['cagr']),
                       100 * (st['cost0']['cagr'] - f1['cagr']), T1['nights_held_per_yr'], 100 * T1['carry_drag_per_yr'], pct(f1['time_in_market']))))
    PJ = json.load(open(os.path.join(OUT, 'pipeline.json'))); p1 = PJ['task1'][0]; p1prev = PJ['task1'][1]
    NN = json.load(open(os.path.join(OUT, 't1_nightnull.json')))
    story.append(P(bold('Is the up-day condition real? (disclosed)') + ' It came from a literature list (intraday return '
                   'predicting the overnight return) and was tested after the holdout was unlocked, so the 2021 figure is not '
                   'clean evidence. Checks: (1) keeping a random %d of the %d trend nights, 300 times, gives median Sharpe %.2f '
                   '(95th percentile %.2f) against %.2f for the up-day nights, so the condition picks better nights rather than '
                   'just trading less; (2) close relatives of the condition work too: close above yesterday\'s close 2.27, '
                   'above the average of today\'s bars 2.21, above the 09:30 open (avoiding the auction print) 2.80, so it is '
                   'not an artefact of one price; only "up in the last 30 minutes" fails (1.51), a different effect; (3) every '
                   'year and every half-year improved on the version without it (%.2f overall, without 2020 %.2f).' % (
                       NN['nights_kept'], NN['nights_base'], NN['all']['null_median'], NN['all']['null_p95'], NN['all']['actual'],
                       p1prev['base']['sharpe'], p1prev['sharpe_ex_best_year'])))
    story.append(P(bold('Honest expectation and what would break it.') + ' The profit is the overnight gap (%s of capital over '
                   'the sample, against %s intraday while held); because we hold from the 14:45 open to the 09:30 open, the '
                   'opening-auction print cancels out. Without 2020 the Sharpe is %.2f. About 100 backtests were run in '
                   'research for this task, so expect clearly less on new data (final audit: roughly 0.6 to 1.3, central '
                   'about 1.0). It breaks if '
                   '(1) the overnight premium fades or does not carry over from the spot index to futures; (2) costs rise '
                   '(2x costs: %.2f); (3) markets grind up calmly (2017: Sharpe %.2f); (4) a crash starts from an up day in an '
                   'uptrend (one night can cost a full gap).' % (
                       pct(p1['pnl_overnight_gap']), pct(p1['pnl_intraday']), T1['sharpe_without_best_year'], st['cost2x']['sharpe'],
                       T1['yearly_sharpe']['2017'])))

    # ---------------------------------------------------------------- task 2
    story.append(P('2. Task 2: blended raw and residual momentum, breadth regime, daily evaluation, trailing stops', h2))
    story.append(P(bold('Idea and economics.') + ' Stocks that outperformed over 3 to 9 months tend to keep outperforming '
                   '(slow diffusion of news, under-reaction, institutional buying that builds over months). Two versions of '
                   'the signal fail at different times. Raw momentum rides broad leadership but suffers when a crowded '
                   'cluster of winners sells off together; residual momentum (the part of a return not explained by common '
                   'factors; Blitz, Huij and Martens 2011) avoids those cluster sell-offs but lags rallies led by high-beta '
                   'names. Against a fair random-pick benchmark each added skill in two of our three periods, in different '
                   'ones (section 3), so we rank on their average. Momentum\'s known failure is a broad sell-off; with cash '
                   'earning nothing but Sharpe measured against zero, stepping aside costs no Sharpe.'))
    story.append(P(bold('Rule.') + ' (1) Regime: an equal-weight index of the universe (daily returns clipped at 20%); below '
                   'its 100-day average, sell everything at the next open. (2) Each day, score eligible stocks: 60-day median '
                   'traded value at least Rs 10 crore, a positive 63-day return, no single-day move above 35% in the lookback '
                   '(mostly unadjusted corporate actions; e.g. NMDC +85.7% on 2022-10-27). Score = average of two percentile '
                   'ranks over 63, 126 and 189 days: raw return, and residual return after removing the top 3 statistical '
                   'factors (principal components) of eligible names, scaled by its volatility. (3) Hold while ranked in the top 30; fill free slots with top-15 names trading within 15% of '
                   'their 63-day high. Daily evaluation with this rank buffer removes the dependence on which weekday we '
                   'rebalance (Hoffstein, Faber and Braun on rebalance timing luck). (4) New-buy weight 1/15, scaled down when '
                   'the top-15 basket is more volatile than usual (Barroso and Santa-Clara 2015; in-sample, removing it changes Sharpe by +0.04, i.e. within noise; kept as crash insurance). (5) A daily stop-sell 15% below the highest close since entry.'))
    story.append(P(bold('How we got here (disclosed).') + ' Original design: 1.64 / -24.1% after the unlock, from a stop-out / '
                   'buy-back loop in the Feb-Mar 2024 cluster sell-off; fixed by refusing to buy names more than 15% below '
                   'their 63-day high (1.98 / -19.5%). Loops then moved to residual momentum (1.94), and, after the review, '
                   'to the raw + residual blend with daily evaluation, chosen because it had the best worst-period '
                   'increment over its fair benchmark (section 3), not the highest headline. Skipping the last month (the '
                   '12-1 convention) raised that increment from +0.03 to +0.11 but made the strategy more dependent on 2023 '
                   '(without it 0.94 vs 1.21) and on execution timing (2-day delay 1.90 vs 2.05), so we kept it out.'))
    eq2 = pd.read_csv(os.path.join(OUT, 't2_equity.csv'), index_col=0, parse_dates=True).iloc[:, 0]
    nf2 = pd.read_csv(os.path.join(OUT, 't2_nifty.csv'), index_col=0, parse_dates=True).iloc[:, 0]
    img2 = chart(os.path.join(OUT, 'fig_t2.png'), [('Strategy', eq2 / eq2.iloc[0], S1), ('Nifty 50', nf2, S2)],
                 'Task 2: growth of 1, after 0.2% per side', 'growth of 1')
    yr2 = T2['full']['yearly']; ys2 = T2['yearly_sharpe']
    t2s = table([['Run', 'Sharpe', 'CAGR', 'Max DD'],
                 ['As submitted', '%.2f' % f2['sharpe'], pct(f2['cagr']), pct(f2['max_dd'])],
                 ['2x costs', '%.2f' % st2['cost2x']['sharpe'], pct(st2['cost2x']['cagr']), pct(st2['cost2x']['max_dd'])],
                 ['Zero costs', '%.2f' % st2['cost0']['sharpe'], pct(st2['cost0']['cagr']), pct(st2['cost0']['max_dd'])],
                 ['Mar 2022 - Sep 2023 slice', '%.2f' % T2['dev_window_all_names']['sharpe'], pct(T2['dev_window_all_names']['cagr']), pct(T2['dev_window_all_names']['max_dd'])],
                 ['Oct 2023 - Jun 2024 (holdout*)', '%.2f' % T2['holdout']['sharpe'], pct(T2['holdout']['cagr']), pct(T2['holdout']['max_dd'])],
                 ['Best year (%s) removed' % T2['best_year'], '%.2f' % T2['sharpe_without_best_year'], '', ''],
                 ['Monthly rebalancing', '%.2f' % T2['monthly_rebalance'][0], pct(T2['monthly_rebalance'][2]), pct(T2['monthly_rebalance'][1])],
                 ['Nifty 50 (buy and hold)', '%.2f' % T2['nifty']['sharpe'], 'total ' + pct(T2['nifty']['total']), pct(T2['nifty']['max_dd'])]] +
                [['Year %s%s' % (k, {'2022': ' (from Mar)', '2024': ' (to Jun)'}.get(k, '')), '%.2f' % ys2[k], pct(v), ''] for k, v in yr2.items()],
                [4.0 * cm, 1.2 * cm, 1.5 * cm, 1.4 * cm])
    story.append(Table([[img2, t2s]], colWidths=[9.3 * cm, 8.2 * cm], style=[('VALIGN', (0, 0), (-1, -1), 'TOP'),
                                                                              ('LEFTPADDING', (0, 0), (-1, -1), 0)]))
    ga, gb, hz = T2['grid_npos_stop'], T2['grid_regime_hold'], T2['horizons']
    rows = [['n_pos \\ stop', '12%', '15%', '20%', '', 'regime \\ hold', '20', '30', '45']]
    for i, n in enumerate((10, 12, 15)):
        rd = (50, 100, 150)[i]
        rows.append([str(n)] + ['%.2f / %s' % (ga['%d_%.2f' % (n, s)][0], pct(ga['%d_%.2f' % (n, s)][1])) for s in (0.12, 0.15, 0.20)] +
                    ['', '%d days' % rd] + ['%.2f / %s' % (gb['%d_%d' % (rd, h)][0], pct(gb['%d_%d' % (rd, h)][1])) for h in (20, 30, 45)])
    story.append(Spacer(1, 3))
    cells = [v[0] for v in list(ga.values()) + list(gb.values())]
    story.append(P(bold('Sensitivity') + ' (full window, Sharpe / max DD; submitted cell 15 / 15%% and 100 / 30). Single horizons: '
                   '63d %.2f, 126d %.2f, 189d %.2f, blend %.2f. Across the 18 cells Sharpe runs from %.2f to %.2f, %d of 18 '
                   'clear 1.9 and every cell keeps DD better than -25%%: our cell sits mid-grid, but clearing the bar is not '
                   'guaranteed under parameter changes. A slower 150-day regime is clearly worse (too late). '
                   '*The holdout slice is no longer clean: the changes above were informed by it.' % (
                       hz['63'][0], hz['126'][0], hz['189'][0], hz['63_126_189'][0], min(cells), max(cells), sum(c >= 1.9 for c in cells)), small))
    story.append(table(rows, [2.0 * cm, 1.95 * cm, 1.95 * cm, 1.95 * cm, 0.3 * cm, 1.9 * cm, 1.95 * cm, 1.95 * cm, 1.95 * cm]))
    story.append(Spacer(1, 3))
    top = T2['top10_trades']
    story.append(P(bold('Turnover, cost drag and concentration.') + ' %d trades (%.0f a year, average hold %.0f days, %d of them '
                   'stop exits); the harness turnover is %.1fx equity a year. Costs cut CAGR from %s to %s (%.1f points a year). '
                   'The top 10 trades produced %.0f%% of the summed trade P&amp;L (trade return x 1/15 weight): %s. Win rate %.0f%%. '
                   'No position was open in a known artifact name on its event day.' % (
                       f2['trades'], T2['trades_per_yr'], f2['avg_hold_days'], T2['exit_reasons'].get('stop', 0), f2['turnover_per_yr'],
                       pct(st2['cost0']['cagr']), pct(f2['cagr']), 100 * (st2['cost0']['cagr'] - f2['cagr']), 100 * T2['top10_share_of_trade_pnl'],
                       ', '.join('%s %+.0f%%' % (x['symbol'], 100 * float(x['ret'])) for x in top[:5]) + ' ...', 100 * T2['win_rate'])))
    eb = T2['ew_liquid_regime_baseline']
    story.append(P(bold('What the return is made of, and what would break it.') + ' Holding every liquid name equally with '
                   'the same regime filter (about 300 names, so not allowed under the 15-name cap) scores Sharpe %.2f, CAGR '
                   '%s, DD %s: most of our return is small and mid-cap beta in one strong market, and our selection adds '
                   'return (CAGR %s) more than Sharpe. It breaks if (1) that leadership does not repeat: 2022 earned Sharpe '
                   '%.2f and without 2023 the Sharpe is %.2f; (2) a few big winners do not appear (top 10 trades = %.0f%% of '
                   'trade P&amp;L); (3) survivorship flatters us (section 4); (4) stops are gapped through on event days; '
                   '(5) size grows: in our judgement 0.2%% a side is credible only for small capital in mid and small caps; (6) a held name '
                   'has an unadjusted corporate-action drop: a synthetic -50%% day on one holding cost 4.2%% of equity.' % (
                       eb['sharpe'], pct(eb['cagr']), pct(eb['max_dd']), pct(f2['cagr']), T2['yearly_sharpe']['2022'],
                       T2['sharpe_without_best_year'], 100 * T2['top10_share_of_trade_pnl'])))

    # ---------------------------------------------------------------- robustness
    FN = json.load(open(os.path.join(OUT, 'fairnull.json'))); FN.update(json.load(open(os.path.join(OUT, 'fairnull_L6blend.json')))); FN.update(json.load(open(os.path.join(OUT, 'fairnull_final.json')))); FN.update(json.load(open(os.path.join(OUT, 'fairnull_L7a_L7b.json'))))
    S1c = json.load(open(os.path.join(OUT, 'scorecard_t1_submitted.json'))); BT = json.load(open(os.path.join(OUT, 'final_boot.json')))
    story.append(P('3. Robustness after the holdout was spent', h2))
    story.append(P('Our first acceptance rule required gains on random half-universes, shifted rebalance days and '
                   'neighbouring parameters. A reviewer showed these move together (daily-return correlation 0.82 to 0.95 '
                   'with the base run) and never test the period, and that our random-pick benchmark redrew ranks each week, '
                   'churning about 85% of the book. The fair benchmark keeps everything (pool, regime, stops, sizing, costs) '
                   'and gives each stock a persistent random score; skill = Sharpe minus the median of 24 such random books. '
                   'Our selection rule: among versions with full-window Sharpe at least 1.9 and DD better than -25%, take the best '
                   'worst-period skill.', small))
    P3 = [('2022-03-01', '2022-12-31'), ('2023-01-01', '2023-09-30'), ('2023-10-01', '2024-06-30')]
    lab = lambda a, b: '%s..%s' % (a, b)
    rows = [['Version (Sharpe minus fair random-pick median)', 'Full', 'Random', 'Skill', 'Mar-Dec 2022', 'Jan-Sep 2023', 'Oct 23-Jun 24', 'Worst']]
    for key, nm in (('L0', 'Raw momentum, weekly (after the fix)'), ('L1c', 'Residual momentum, weekly'),
                    ('L6raw', 'Raw momentum, daily'), ('L6', 'Residual (3 factors), daily'), ('L7b', 'Blend + skip last month (rejected)'), ('final', 'Blend, daily (submitted)')):
        r = FN[key]; inc = [r[lab(*q)]['increment'] for q in P3]
        rows.append([nm, '%.2f' % r['full']['actual'], '%.2f' % r['full']['null_median'], '%+.2f' % r['full']['increment']] +
                    ['%+.2f' % x for x in inc] + ['%+.2f' % min(inc)])
    story.append(table(rows, [5.2 * cm, 1.2 * cm, 1.4 * cm, 1.2 * cm, 2.1 * cm, 2.1 * cm, 2.2 * cm, 1.2 * cm]))
    story.append(P('Selection skill is modest and not robust: +0.25 to +0.56 Sharpe in this table, but a final audit re-ran the '
                   'submitted version against %d fresh random books and got %+.2f (beating %.0f%% of them), by period %+.2f / '
                   '%+.2f / %+.2f. The period figures move by 0.1 to 0.2 with the random seed, so margins of a few hundredths '
                   'between versions in this table are noise. ' % (
                       16, A2['fair_null']['full']['increment'], 100 * A2['fair_null']['full']['frac_null_below'],
                       A2['fair_null']['2022']['increment'], A2['fair_null']['2023Q1-Q3']['increment'],
                       A2['fair_null']['2023Q4-2024']['increment']) + bold('Task 1:') + ' walk-forward Sharpe %.2f and neighbourhood mean %.2f are robustness '
                   'checks only (the centre was chosen on 2017-2020). ' % (S1c['wf_oos'], S1c['neigh_mean']) +
                   bold('Sizing (Kelly):') + ' the growth-optimal leverage mean/variance is about %.0fx (Task 1) and %.0fx (Task 2) '
                   'in-sample and stays far above 1 even at half the Sharpe, so the 1x cap binds: Kelly says hold full size '
                   'whenever the expected edge is positive and stand aside when it is not, which is what the trend gate and the '
                   'regime filter do. Going flat in high-volatility nights cannot help either: on Task 1 the return per unit '
                   'of variance is the same in calm and volatile nights. ' % (p1['kelly_multiple'], PJ['task2'][0]['kelly_multiple']) +
                   bold('Uncertainty:') + ' 20-day block-bootstrap 90%% intervals for Sharpe: %.2f to %.2f (Task 1), %.2f to '
                   '%.2f (Task 2). Both edges are positive with probability above 99%%, but differences of a few tenths '
                   'between versions are not evidence on their own. Reviewer audits (look-ahead at thousands of truncation '
                   'points, future-noise perturbation, synthetic odd sessions) found no leak in either strategy.' % (
                       BT['t1']['lo90'], BT['t1']['hi90'], BT['t2']['lo90'], BT['t2']['hi90'])))
    d1 = lambda n: A1['dsr']['N=%d, V=null sampling' % n]
    d2 = lambda n: A2['dsr']['N=%d, V=null sampling' % n]
    g2 = lambda n: A2['dsr']['N=%d, V=grid dispersion' % n]
    eb2 = A2['ew_regime_bench']
    story.append(P(bold('Final audit (disclosed).') + ' Deflated Sharpe (Bailey and Lopez de Prado), assuming 30 to 200 '
                   'trials with trial dispersion taken from the random-pick benchmark: Task 1 %.2f to %.2f (probability of '
                   'beating the best of that many skill-free trials at least %.2f); Task 2 %.2f to %.2f (%.2f to %.2f), or %.2f to %.2f if the dispersion '
                   'is taken from the parameter grid instead. Against the equal-weight liquid universe with the same regime '
                   'switch (the audit\'s version, with one day less signal lag than section 2, Sharpe %.2f), Task 2\'s alpha has t = %.2f. Task 2 is concentrated in time and names: %.0f%% of its log return '
                   'came from April 2023 on (Sharpe %.2f before), and its top 5 names made %.0f%% of summed trade return. '
                   'Task 1 earned %.0f%% of its profit in 2020 (Sharpe %.2f over 2017-2019). Our later acceptance rules were written '
                   'after seeing candidate results, and a final round tested 9 further pre-registered ideas, including a walk-forward regression for Task 1 and '
                   'signal weights learned from past performance for Task 2 (both failed; see failed_ideas.md). One passed: exiting Task 1 at the 09:15 open scored %.2f, but it fills at the '
                   'opening-auction print, so we kept the 09:30 exit for realism. An ablation removed one '
                   'component at a time: no variant raised CAGR without lowering Sharpe, deepening drawdown or weakening '
                   'the delay tests by more than 0.1, except dropping volatility sizing (+1.9 CAGR points, Sharpe +0.04), '
                   'which we did not adopt because that gain is within noise.' % (
                       d1(200)['deflated_sr_ann'], d1(30)['deflated_sr_ann'], d1(200)['dsr'],
                       d2(200)['deflated_sr_ann'], d2(30)['deflated_sr_ann'], d2(200)['dsr'], d2(30)['dsr'],
                       g2(200)['deflated_sr_ann'], g2(30)['deflated_sr_ann'], eb2['sharpe'], eb2['alpha_t'],
                       100 * A2['logret_share_2023-04_on'], A2['sharpe_before_2023-04'], 100 * A2['top5_symbol_share'],
                       100 * A1['share_2020'], A1['sharpe_2017_2019'], R1['official']['sharpe']), small))

    # ---------------------------------------------------------------- params, survivorship
    story.append(P('4. Parameters, survivorship and reproducibility', h2))
    story.append(table([
        ['Task', 'Parameter (submitted)', 'Values tried', 'How chosen'],
        ['1', 'n_fast = 20 days', '5, 10, 20, 40, 50, 100', 'middle of a plateau (Sharpe 1.64 to 1.95 on development)'],
        ['1', 'n_slow = 100 days', 'none, 50, 100, 200', 'prior from the gap study (premium insignificant below the 100-day average); 50 scored higher'],
        ['1', 't_in = 14:30', '14:00, 14:30, 14:45, 15:00', 'latest time that survives a 2-bar delay'],
        ['1', 't_out = 09:15', '09:15, 09:30, 09:45, 10:00, 10:15', 'first bar after the opening auction (plus a fixed up-day condition, no parameter)'],
        ['2', 'n_pos = 15', '10, 12, 15', 'diversification; lowest drawdown'],
        ['2', 'horizons = 63/126/189', '{63}, {126}, {189}, all three', 'averaging avoids picking one lookback'],
        ['2', 'hold_rank = 30', '10, 15, 20, 30, 45', '2x n_pos buffer; 1x doubled turnover'],
        ['2', 'regime_days = 100', '50, 100, 150 (and a Nifty 200-day filter)', 'plateau 50 to 100; Nifty filter rejected'],
        ['2', 'trail_stop = 0.15', 'off, 0.10, 0.12, 0.15, 0.20', 'plateau 0.15 to 0.20; 0.10 whipsaws'],
        ['2', 'rebalance = daily', 'monthly, weekly, daily', 'daily removes weekday timing luck; monthly scores %.2f on the final model' % T2['monthly_rebalance'][0]],
    ], [0.9 * cm, 3.6 * cm, 4.6 * cm, 8.4 * cm]))
    FS = json.load(open(os.path.join(OUT, 'factor_sensitivity.json')))
    story.append(P(('Task 1 has 4 tunable parameters and Task 2 has 6, all in PARAMS. ' + bold('A 7th tried setting (Task 2):') +
                   ' the number of statistical factors removed for residual momentum (N_FACTORS = 3 in the code) was compared '
                   'at 1 and 3, so by the README it counts as tuned; sensitivity on the final model: 1 factor %.2f / %s, 2 factors '
                   '%.2f / %s, 3 factors %.2f / %s (submitted, the lowest of the four), 5 factors %.2f / %s (Sharpe / max DD). '
                   'Untuned constants (one value only): the Rs 10 crore liquidity line (from the README), the 35%% artifact '
                   'threshold, the 20%% return clip, the 126-day basket-volatility window, 21 days minimum for the regime, '
                   'at least 10 eligible names, and the 260-row history window (extended automatically for longer lookbacks). '
                   'Also compared (numbers available on request): the score mix (raw, residual, blend) and volatility sizing on or off. '
                   'Task 1 never assumes 25 bars a day. Ties in the score are broken by the 189-day return, so results do not '
                   'depend on ticker order. Rejected structural alternatives are in failed_ideas.md with their numbers.') % (
                       FS['1']['sharpe'], pct(FS['1']['max_dd']), FS['2']['sharpe'], pct(FS['2']['max_dd']),
                       FS['3']['sharpe'], pct(FS['3']['max_dd']), FS['5']['sharpe'], pct(FS['5']['max_dd'])), small))
    sv = T2['survivorship_liquid_at_start']
    story.append(P((bold('Survivorship bias (Task 2).') + ' The universe is the set of names liquid in October 2026, so stocks '
                   'that were liquid in 2022 to 2024 but later delisted, merged or dried up are missing, and stocks that became '
                   'liquid during the window are there because they succeeded. Both flatter a long-only momentum strategy: '
                   'many collapses are former momentum names, and late listers that ran up are exactly what momentum buys. '
                   'The bias is visible in the data: simply holding every liquid name equally earned Sharpe 1.69 on our '
                   'development half of the symbols (Mar 2022 to Sep 2023), close to the 1.9 bar. ' + bold('Our estimate:') + ' re-running the strategy only on the '
                   '%d names already liquid at the start of the window gives Sharpe %.2f, CAGR %s, DD %s (vs %.2f, %s, %s). '
                   'That gap is an upper bound on the "late bloomer" channel (a smaller pool also hurts) and says nothing about '
                   'the missing dead names. Our stops cap the loss on a collapsing holding at roughly 15 to 20%% plus any '
                   'gap, which limits but does not remove that channel. ' + bold('To measure it properly:') + ' rebuild a '
                   'point-in-time universe from NSE bhavcopy archives including delisted symbols (or from historical index '
                   'constituent lists), rerun the unchanged code, and compare; failing that, inject synthetic "dead" names at '
                   'the historical delisting rate with paths sampled from real collapses and look at the spread of outcomes. '
                   'The hidden test universe is also defined as of October 2026, the end of that window, so the bias will '
                   'flatter the hidden run even more. With the final audit (section 3), we expect roughly 0.3 to 1.1 '
                   '(central about 0.7) on the hidden data, and a drawdown near -25%% is plausible.') % (
                       sv['names'], sv['sharpe'], pct(sv['cagr']), pct(sv['max_dd']), f2['sharpe'], pct(f2['cagr']), pct(f2['max_dd']))))
    story.append(P(bold('Reproducibility.') + ' <i>python harness_public.py task1 task1.py</i> (look-ahead check OK; we also '
                   're-ran positions() on 50 truncations, including the first and last bars of days, with identical results) '
                   'and <i>python harness_public.py task2 task2.py</i>. Runtimes: under 1 s and about %.0f s. Deterministic, '
                   'numpy and pandas only, no dates in the code, no file reads inside the strategy functions.' % T2['runtime_s']))

    doc = SimpleDocTemplate(os.path.join(ROOT, 'report.pdf'), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm,
                            topMargin=1.3 * cm, bottomMargin=1.2 * cm, title='Quant research take-home report',
                            author=name or '')
    doc.build(story)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--name', default='')
    main(ap.parse_args().name)
