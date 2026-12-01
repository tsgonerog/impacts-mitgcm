#!/usr/bin/env python3
"""Figures of the tests of 2026-12-01: the GM bolus term in the cost, and GM/Redi in the reverse sweep.

    CAMPAIGN_NAME=kappa_v_heat_sec43N python reverse_sweep_figures.py        # all three figures

The runs are short adjoints from the reference member's year-330 state with the heat transport at 43 N as the cost
(input_tap/variants/toolchain_validation/ and stability_study/REF_from330yrPk_*; job map and numbers in
analysis/gm_in_adjoint/reverse_sweep_test_20261201/ on scratch, summary in CLAUDE.md). Three figures, into that
directory's figures/:

  bolus_adjoint_sees.png   the temperature sensitivity 30 days before the end of the window, and what adding the
                           bolus term to the cost changes in it: in the production adjoint (GM/Redi out of the
                           reverse sweep, the bolus velocity a given field) and in the adjoint that differentiates
                           the slopes
  gm_reverse_stability.png the size of the temperature sensitivity against lead for four forms of the reverse sweep
  bolus_fd_ratios.png      adjoint / finite difference for five perturbations, three adjoints, cost with the bolus term
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import campaign as c

ROOT = c.OUTPUTS / 'runs' / 'adjoint'
OUT = c.OUTPUTS / 'analysis' / 'gm_in_adjoint' / 'reverse_sweep_test_20261201'
FIGS = OUT / 'figures'
N0 = 5797440                                   # the year-330 state
STEPS_PER_DAY = 48


def rd(job):
    hits = sorted(list(ROOT.glob('*_run%d' % job)) + list(ROOT.glob('*/*_run%d' % job)))
    return hits[0]


def dump(job, var, lead_d, ndays):
    return c.read_mds(c.dump_base(rd(job), var, N0 + (ndays - lead_d) * STEPS_PER_DAY), np.float32).astype(float)


def colsum(a, m):
    return np.where(m.any(axis=0), np.where(m, a, 0.0).sum(axis=0), np.nan)


def fig_adjoint_sees():
    g = c.grid()
    m = c.mask('ADJtheta')
    base = dump(32377, 'ADJtheta', 30, 30)
    d_prod = dump(32378, 'ADJtheta', 30, 30) - base
    d_diff = dump(32399, 'ADJtheta', 30, 30) - dump(32398, 'ADJtheta', 30, 30)
    A, B, D = colsum(base, m), colsum(d_prod, m), colsum(d_diff, m)
    va = c.robust_sym(A, 99.5)
    vd = c.robust_sym(D, 99.5)
    w = c.weights('ADJtheta')[m]
    r = lambda x: c.rms(x[m], w)
    fig, axs = plt.subplots(1, 3, figsize=(9.4, 3.9), sharey=True)
    panels = [(A, va, 'the sensitivity itself\n(cost without the bolus term)'),
              (B, vd, 'what the bolus term adds:\npresent adjoint (v* taken as given)'),
              (D, vd, 'what the bolus term adds:\nadjoint following the slopes')]
    for ax, (F, v, title) in zip(axs, panels):
        pm = ax.pcolormesh(g['XC'], g['YC'], np.ma.masked_invalid(F) / v, cmap=c.diverging_cmap(), vmin=-1, vmax=1,
                           shading='auto', rasterized=True)
        ax.plot(g['XC'][147], g['YC'][147], color=c.INK, lw=1.1)
        ax.set_ylim(10, 70)
        ax.set_title(title, fontsize=9.5)
        ax.text(0.97, 0.97, '±%.1e' % v, transform=ax.transAxes, ha='right', va='top', fontsize=8, color=c.INK2,
                bbox=dict(fc=c.SURFACE, ec='none', alpha=0.85, pad=1.5))
        ax.set_xlabel('longitude')
        ax.grid(False)
    axs[0].set_ylabel('latitude')
    axs[1].text(0.03, 0.03, 'change: %.0f %% of the sensitivity' % (100 * r(d_prod) / r(base)), transform=axs[1].transAxes,
                fontsize=8, color=c.INK, bbox=dict(fc=c.SURFACE, ec='none', alpha=0.85, pad=1.5))
    axs[2].text(0.03, 0.03, 'change: %.0f %% of the sensitivity' % (100 * r(d_diff) / r(dump(32398, 'ADJtheta', 30, 30))),
                transform=axs[2].transAxes, fontsize=8, color=c.INK, bbox=dict(fc=c.SURFACE, ec='none', alpha=0.85, pad=1.5))
    cb = fig.colorbar(pm, ax=axs, shrink=0.8, pad=0.015, ticks=[-1, 0, 1])
    cb.set_label('fraction of the amplitude printed in each panel', fontsize=8)
    fig.suptitle('Sensitivity of the heat transport at 43 N to temperature 30 days earlier, summed over the column',
                 fontsize=10, y=1.0)
    fig.savefig(FIGS / 'bolus_adjoint_sees.png', dpi=200, bbox_inches='tight')
    plt.close(fig)
    print('wrote', FIGS / 'bolus_adjoint_sees.png')


def fig_stability():
    """Four forms of GM/Redi in the reverse sweep: the size of the temperature sensitivity against lead. Drawn small,
    with the curves labelled directly, because it sits in half a slide."""
    m = c.mask('ADJtheta')
    w = c.weights('ADJtheta')[m]
    runs = [(32388, 30, c.MUTED, (0, (3, 2)), 1.8), (32420, 366, c.SERIES[1], '-', 2.0),
            (32396, 366, c.SERIES[2], '-', 4.0), (32395, 366, c.SERIES[0], '-', 1.6)]
    fig, ax = plt.subplots(figsize=(5.6, 3.7))
    for job, ndays, col, ls, lw in runs:
        d = rd(job)
        its = sorted(int(p.name.split('.')[1]) for p in d.glob('ADJtheta.*.meta'))
        lead = np.array([(N0 + ndays * STEPS_PER_DAY - it) / STEPS_PER_DAY for it in its])
        r = np.array([c.rms(c.read_mds(c.dump_base(d, 'ADJtheta', it), np.float32).astype(float)[m], w) for it in its])
        o = np.argsort(lead)
        ax.plot(lead[o], np.clip(r[o], None, 1e3), color=col, ls=ls, lw=lw, zorder=2 if job == 32396 else 3)
    ax.set_yscale('log')
    ax.set_ylim(1e-5, 1e3)
    ax.set_xlim(0, 366)
    ax.set_xlabel('lead: days before the end of the cost window')
    ax.set_ylabel('size of the temperature sensitivity')
    ax.axhspan(1e-2, 1e3, color=c.GRID_C, alpha=0.5, lw=0)
    ax.text(360, 1.5e-2, 'blown up', ha='right', va='bottom', fontsize=8.5, color=c.INK2)
    kw = dict(fontsize=8.5, va='center')
    ax.text(34, 60, 'GM unchanged in the\nbackward sweep', color=c.INK2, ha='left', **kw)
    ax.text(160, 6, 'gentler GM scheme,\nbackward sweep only', color=c.SERIES[1], ha='left', **kw)
    ax.text(110, 1.1e-3, 'gentler GM scheme in both sweeps', color=c.SERIES[2], ha='left', **kw)
    ax.text(110, 3.2e-4, 'slopes held fixed (same line)', color=c.SERIES[0], ha='left', **kw)
    fig.tight_layout()
    fig.savefig(FIGS / 'gm_reverse_stability.png', dpi=220)
    plt.close(fig)
    print('wrote', FIGS / 'gm_reverse_stability.png')


def fd_ratios():
    """adjoint / finite difference for the cost with the bolus term: {perturbation: [production, frozen, differentiated]}"""
    g = c.grid()
    wet = g['wetC']
    jobs = {}
    for l in (OUT / 'job_map.tsv').read_text().splitlines()[1:]:
        j, what = l.split('\t')[:2]
        if what.startswith('FD 30 d: '):
            jobs[what[len('FD 30 d: '):]] = int(j)
    fc = lambda k: c.first_fc(rd(jobs[k]))
    adj = [32378, 32393, 32399]

    def adxx(j, v):
        x = c.read_mds(rd(j) / (v + '.0000000000'))
        return x.reshape((-1,) + wet.shape)[0] if x.ndim > 3 else x

    out = {}
    fdc = 0.5 * (fc('kappa_p10, bolus1') - fc('kappa_m10, bolus1'))
    out['κ_v +10 %\neverywhere'] = [float(adxx(j, 'adxx_diffkr')[wet].sum()) * 0.1 * c.KAPPA0 / fdc for j in adj]
    labels = {'deepN': 'θ box 40–50 N\nbelow 1500 m', 'deepNN': 'θ box 45–60 N\nbelow 1500 m',
              'midTrop': 'θ box 0–10 N\n500–1500 m', 'soUpper': 'θ box 40–60 S\n0–500 m'}
    for n, lab in labels.items():
        k0, k1, j0, j1, i0, i1 = c.THETA_BOXES[n]['box']
        d = np.zeros(wet.shape)
        d[k0:k1, j0:j1, i0:i1] = c.THETA_BOXES[n]['amp']
        d *= wet
        fdc = 0.5 * (fc('theta_%s_p, bolus1' % n) - fc('theta_%s_m, bolus1' % n))
        out[lab] = [float((adxx(j, 'adxx_theta') * d).sum()) / fdc for j in adj]
    return out


def fig_fd():
    R = fd_ratios()
    labs = list(R)
    names = ['present adjoint (no GM in the backward sweep)', 'GM in the backward sweep, slopes held fixed',
             'GM in the backward sweep, following the slopes']
    cols = [c.MUTED, c.SERIES[0], c.SERIES[1]]
    fig, ax = plt.subplots(figsize=(7.6, 3.6))
    x = np.arange(len(labs))
    for i, (nm, col) in enumerate(zip(names, cols)):
        y = np.array([R[l][i] for l in labs])
        ax.bar(x + (i - 1) * 0.26, y - 1.0, 0.24, bottom=1.0, color=col, label=nm)
        for xx, yy in zip(x + (i - 1) * 0.26, y):
            ax.text(xx, yy + (0.006 if yy >= 1 else -0.006), '%.2f' % yy, ha='center', va='bottom' if yy >= 1 else 'top',
                    fontsize=7.5, color=c.INK2)
    ax.axhline(1.0, color=c.INK, lw=1.0)
    ax.set_xticks(x)
    ax.set_xticklabels(labs, fontsize=8.5)
    ax.set_ylim(0.88, 1.2)
    ax.set_ylabel('adjoint / finite difference')
    ax.legend(fontsize=8, frameon=False, loc='upper right')
    ax.grid(axis='x', visible=False)
    fig.tight_layout()
    fig.savefig(FIGS / 'bolus_fd_ratios.png', dpi=200)
    plt.close(fig)
    print('wrote', FIGS / 'bolus_fd_ratios.png')
    for l in labs:
        print('  %-32s %s' % (l.replace('\n', ' '), ' '.join('%.3f' % v for v in R[l])))


if __name__ == '__main__':
    c.setup_style()
    FIGS.mkdir(parents=True, exist_ok=True)
    fig_adjoint_sees()
    fig_stability()
    fig_fd()
