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
                   'and a dated research log are in the repository; <i>failed_ideas.md</i> lists what did not work.', small))

    story.append(P('Headline results versus the reference and the bar', h2))
    story.append(table([
        ['', 'Sharpe', 'CAGR', 'Max DD', 'Trades/yr', 'Bar to beat', 'Met?'],
        ['Task 1 (ours), Apr 2017 to Jan 2022', '%.2f' % f1['sharpe'], pct(f1['cagr']), pct(f1['max_dd']), '%.0f' % T1['trades_per_yr'],
         'Sharpe > 1.0, DD better than -15%', 'yes'],
        ['Task 1 reference', '1.22', '23.3%', '-12.8%', '~88', '', ''],
        ['Task 2 (ours), 2 Mar 2022 to 30 Jun 2024', '%.2f' % f2['sharpe'], pct(f2['cagr']), pct(f2['max_dd']), '%.0f' % T2['trades_per_yr'],
         'Sharpe > 1.9, DD better than -25%', 'yes, narrowly'],
        ['Task 2 reference', '1.93', '51.6%', '-23.9%', '~100', '', ''],
    ], [5.3 * cm, 1.2 * cm, 1.3 * cm, 1.4 * cm, 1.5 * cm, 4.6 * cm, 2.0 * cm]))
    story.append(Spacer(1, 3))
    story.append(P(bold('How we guarded against overfitting.') + ' Before any research we locked a holdout: Task 1 bars from '
                   '2021-01-01 on; Task 2 dates from 2023-10-01 on, and Task 2 development used only a random half of the '
                   'symbols (the other half validated). The loaders refused to return locked data. We chose parameters from '
                   'plateaus and economic priors, not the best grid cell, and unlocked once at the end. ' + bold('Disclosure:') +
                   ' Task 2 then scored Sharpe 1.64 (DD -24.1%) on the full window. We traced the drawdown to a design '
                   'inconsistency and made one pre-registered fix, with no new parameter (section 2). That fix was informed by '
                   'the holdout, so for Task 2 the holdout is no longer clean evidence: only your hidden data is.'))

    # ---------------------------------------------------------------- task 1
    story.append(P('1. Task 1: trend-gated overnight hold on Nifty futures', h2))
    story.append(P(bold('Idea and economics.') + ' On the 2017 to 2020 development bars, Nifty earned everything overnight: the '
                   'close-to-open gap averaged +38.7%/yr (t = 6.1) while open-to-close lost -25.3%/yr (t = -3.0), with the '
                   'same signs in every year. Overnight holders carry risk they cannot trade out of (news arrives while India '
                   'is closed) and are paid for it; during the session, leveraged intraday longs must be squared off and the '
                   'opening auction overshoots (the 09:15 bar alone averaged -7.2 bp). The premium is concentrated in '
                   'uptrends: +19 bp a night when the index is above its 20-day average (t = 8.5), +10 bp below it '
                   '(t = 1.7). A classic trend follower held long earns this, but pays it back intraday. Splitting a channel '
                   'breakout\'s P&amp;L: overnight gaps +81% of capital, intraday bars -30%.'))
    story.append(P(bold('Rule.') + ' At the first bar at or after 14:30, if the close is above both the 20-day and the 100-day '
                   'average of completed daily closes, go long (filled at the 14:45 open). Exit on the close of the first '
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
                 ['Locked holdout 2021-Jan 2022', '%.2f' % T1['holdout']['sharpe'], pct(T1['holdout']['cagr']), pct(T1['holdout']['max_dd'])],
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
    story.append(P(bold('What would break it.') + ' (1) The overnight premium fading, e.g. if price discovery moves into the '
                   'session or the opening auction changes; the holdout year already showed the edge roughly halving (Sharpe '
                   '2.08 in development, 0.94 in 2021). (2) Costs: at 2x costs Sharpe falls to %.2f because we trade most '
                   'nights. (3) Calm, grinding bull markets: 2017 earned about the cash rate (Sharpe %.2f). (4) Profit '
                   'concentration in volatile years: without 2020, Sharpe is %.2f. (5) A long, sharp crash that starts '
                   'from an uptrend (one bad night costs up to a full gap).' % (
                       st['cost2x']['sharpe'], T1['yearly_sharpe']['2017'], T1['sharpe_without_best_year'])))

    # ---------------------------------------------------------------- task 2
    story.append(P('2. Task 2: multi-horizon momentum with a breadth regime switch and trailing stops', h2))
    story.append(P(bold('Idea and economics.') + ' Stocks that outperformed over 3 to 9 months tend to keep outperforming '
                   '(slow diffusion of news, under-reaction, institutional buying that builds over months). Its known failure '
                   'is a broad sell-off, when recent winners fall hardest. With cash earning nothing but Sharpe measured '
                   'against zero, stepping aside in a falling market costs no Sharpe. In development every momentum flavour '
                   'had a positive monthly rank IC (0.03 to 0.06) but none was distinguishable from the others in 18 months, '
                   'so we blend horizons instead of picking one.'))
    story.append(P(bold('Rule.') + ' (1) Regime: an equal-weight index of the whole universe (daily returns clipped at '
                   '20%); below its 100-day average, sell everything at the next open. (2) Weekly, on the first trading '
                   'day, score each eligible stock by the mean percentile rank of its 63, 126 and 189-day returns. Eligible '
                   'means 60-day median traded value at least Rs 10 crore, a positive 63-day return, and no single-day move '
                   'above 35% inside the lookback (that is a corporate action or bad data, since NSE price bands are at most '
                   '20%; e.g. NMDC +85.7% on 2022-10-27). (3) Hold while ranked in the top 30; buy the best-ranked names in '
                   'the top 15 at 1/15 of equity each, but only if the name trades within 15% of its 63-day high. '
                   '(4) Every day a stop-sell 15% below the highest close since entry.'))
    story.append(P(bold('The disclosed fix.') + ' Our first frozen version lacked the "within 15%% of its 63-day high" '
                   'clause. In the Feb to Mar 2024 sell-off inside the momentum cluster (PSU, rail, power names) the broad '
                   'universe fell only 7%%, so the regime never switched; stops fired, and the next weekly rebalance bought the '
                   'same still top-ranked names back, which stopped out again (one name three times). The clause makes '
                   'buying consistent with our own exit rule. It changed development results by +0.01 Sharpe on both halves '
                   '(no such episode there) and the full window from 1.64 / -24.1%% to %.2f / %s.' % (f2['sharpe'], pct(f2['max_dd']))))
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
    story.append(P(bold('Sensitivity') + ' (full window, Sharpe / max DD; submitted cell 15 / 15%% and 100 / 30). Single horizons: '
                   '63d %.2f, 126d %.2f, 189d %.2f, blend %.2f. Honest reading: every cell keeps DD better than -25%%, but our '
                   'cell is near the top of the grid and most neighbours sit between 1.5 and 1.95, so clearing 1.9 is not '
                   'robust to parameter changes. Plan on 1.5 to 2.0. A slower 150-day regime is clearly worse (too late). '
                   '*The holdout slice is no longer clean: the fix above was found by looking at it.' % (
                       hz['63'][0], hz['126'][0], hz['189'][0], hz['63_126_189'][0]), small))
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
    story.append(P(bold('What would break it.') + ' (1) A sell-off confined to the momentum cluster that the breadth regime does '
                   'not see: Feb to Mar 2024 still cost %s. (2) Gap-downs through stops on event days (stops fill at the open). '
                   '(3) Fast V-shaped reversals: the regime exits near the low and re-enters late. (4) Fewer big winners: '
                   'without the top 10 trades most of the profit is gone, and without 2023 Sharpe is %.2f. (5) Unadjusted '
                   'demergers in a held name book a real loss of up to one position (6.7%%); our rule only blocks buying after '
                   'such a jump. (6) Larger size: 0.2%% per side understates impact in mid caps.' % (
                       pct(f2['max_dd']), T2['sharpe_without_best_year'])))

    # ---------------------------------------------------------------- params, survivorship
    story.append(P('3. Parameters, survivorship and reproducibility', h2))
    story.append(table([
        ['Task', 'Parameter (submitted)', 'Values tried', 'How chosen'],
        ['1', 'n_fast = 20 days', '5, 10, 20, 40, 50, 100', 'middle of a plateau (Sharpe 1.64 to 1.95 on development)'],
        ['1', 'n_slow = 100 days', 'none, 50, 100, 200', 'prior from the gap study (premium insignificant below the 100-day average); 50 scored higher'],
        ['1', 't_in = 14:30', '14:00, 14:30, 14:45, 15:00', 'latest time that survives a 2-bar delay'],
        ['1', 't_out = 09:15', '09:15, 09:45, 10:15', 'first bar after the opening auction'],
        ['2', 'n_pos = 15', '10, 12, 15', 'diversification; lowest drawdown'],
        ['2', 'horizons = 63/126/189', '{63}, {126}, {189}, blend', 'blend avoids picking one lookback'],
        ['2', 'hold_rank = 30', '10, 15, 20, 30, 45', '2x n_pos buffer; 1x doubled turnover'],
        ['2', 'regime_days = 100', '50, 100, 150 (and a Nifty 200-day filter)', 'plateau 50 to 100; Nifty filter rejected'],
        ['2', 'trail_stop = 0.15', 'off, 0.10, 0.12, 0.15, 0.20', 'plateau 0.15 to 0.20; 0.10 whipsaws'],
        ['2', 'rebalance = weekly', 'monthly, weekly', 'weekly better on both development halves'],
    ], [0.9 * cm, 3.6 * cm, 4.6 * cm, 8.4 * cm]))
    story.append(P('Six tunable parameters per task, all in PARAMS. Untuned constants: the Rs 10 crore liquidity line (from the README) '
                   'and the 35% artifact threshold (from NSE price bands). Task 1 never assumes 25 bars a day. Structural alternatives we '
                   'tried and rejected (long-short trend, breakout entries, soft regime, volatility-adjusted scores and more) are in '
                   'failed_ideas.md with their numbers.', small))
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
                   'flatter the hidden run even more. We treat a Sharpe near 1.5 as the realistic expectation.') % (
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
