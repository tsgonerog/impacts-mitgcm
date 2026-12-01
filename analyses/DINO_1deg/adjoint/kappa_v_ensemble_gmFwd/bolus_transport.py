#!/usr/bin/env python3
"""What the eddy parameterisation carries across a latitude: the GM bolus streamfunction and its heat transport,
offline, from the forward model's own tensor (2026-11-30).

    CAMPAIGN_NAME=kappa_v_heat_sec43N python bolus_transport.py table      # stats/*.csv, *.json and a printed table
    CAMPAIGN_NAME=kappa_v_heat_sec43N python bolus_transport.py figures

WHY. The cost of the heat-transport adjoints (code_tap/cost_atlantic_heat.F, cost_atl_quantity = 'heat') is the
transport by the Eulerian velocity: rho cp * theta * v, summed over one row and the whole column. The forward model
also runs GM/Redi (GM_background_K = 571 m2/s, ldd97), whose eddy-induced (bolus) velocity v* moves heat across the
same row. The advisor asked on 2026-11-19 for the cost to become theta (v + v*) and for the overturning
streamfunction to include the bolus transport. This script measures what is at stake before the cost is changed.

WHAT IT READS. The gm_bolus_diagnostics runs (MITgcm_c69m/mysetups/DINO_1deg/input/variants/gm_bolus_diagnostics/):
five years from each member's year-330 state, the window of the heat-transport adjoints, with three monthly-mean
streams: dynDiag (THETA, VVEL), gmDiag (GM_Kwy) and heatDiag (ADVy_TH, DFyE_TH, VVELTH, VVELMASS).

THE BOLUS STREAMFUNCTION. The forward model uses the skew-flux form (GM_AdvForm unset) with the isopycnal
diffusivity equal to the thickness diffusivity (GM_isopycK defaults to GM_background_K), so the tensor element the
model applies is K_32 = (K_redi + K_gm) S_y taper = 2 K S_y taper (gmredi_calc_tensor.F), and

    psi*(i, j, k) = GM_Kwy / 2      [m2/s]

is K S_y taper, the bolus streamfunction, at the tracer column, on the upper interface of level k (like WVEL). It is
averaged to the southern face of the row (the face the cost integrates across; the advective form computes it there
directly, gmredi_calc_psi_bolus.F) and masked where the face is not wet above and below the interface. Then, as in
gmredi_residual_flow.F,

    v*(k) = (psi*(k+1) - psi*(k)) / (drF hFacS)        transport of the cell: (psi*(k+1) - psi*(k)) dxG

so the bolus overturning above interface k+1 is sum_i psi*(k+1) dxG, in the convention of campaign.overturning
(cumulative northward transport from the surface), and the bolus heat transport across the row is
rho cp sum_i sum_k theta_face (psi*(k+1) - psi*(k)) dxG with theta_face the mean of the two rows, the product the
cost uses for the Eulerian part.

WHAT THE MODEL ITSELF APPLIES. In the skew-flux form with equal diffusivities the off-diagonal element of the
meridional flux cancels (GM_ExtraDiag is false), so the model's own parameterised heat flux across a face is the
down-gradient one, -(K_22 + diffKhT) d(theta)/dy, the diagnostic DFyE_TH. Zonally and vertically integrated it equals
the bolus advection of heat plus the diffusion of temperature along isopycnals (plus diffKhT); both are tabulated.
ADVy_TH is the advective flux by the Eulerian velocity under the model's scheme 33; VVELTH the centred product the
cost accumulates.

Output: analysis/gm_bolus_transport/{stats,figures}/ on scratch.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import campaign as c

OUT = c.OUTPUTS / 'analysis' / 'gm_bolus_transport'
STATS, FIGS = OUT / 'stats', OUT / 'figures'
TAG = '%s_ReMax2_from330yrPk_gmDiag'
PW = c.RHO0 * c.CP / 1e15                     # degC m3/s -> PW
DIFFKH = 500.0                                # diffKhT of the forward namelists (m2/s)
WINDOWS = {'5yr': None, 'last_month': 1}      # the whole window, and the month the cost averages over


def diag_run(run):
    """The gm_bolus_diagnostics run directory of a member (unfiled, or filed under a campaign directory)."""
    root = c.OUTPUTS / 'runs' / 'forward'
    hits = sorted(list(root.glob('*_%s_run*' % (TAG % run))) + list(root.glob('*/*_%s_run*' % (TAG % run))))
    return hits[-1] if hits else None


def iterations(d):
    return sorted(int(p.name.split('.')[1]) for p in Path(d).glob('gmDiag.*.meta'))


def means(d, last=None):
    """Time means of the fields over the run's monthly records (the last `last` of them, or all)."""
    its = iterations(d)
    its = its[-last:] if last else its
    acc = {}
    for it in its:
        for prefix, fields in (('dynDiag', ('THETA', 'VVEL')), ('gmDiag', ('GM_Kwy',)),
                               ('heatDiag', ('ADVy_TH', 'DFyE_TH', 'VVELTH', 'VVELMASS'))):
            base = Path(d) / ('%s.%010d' % (prefix, it))
            for f in fields:
                a = c.read_record(base, f)
                acc[f] = a if f not in acc else acc[f] + a
    return {k: v / len(its) for k, v in acc.items()}, len(its)


def psi_bolus_face(kwy, g):
    """psi* (m2/s) at the southern face of every cell, on the level interfaces: (Nr+1, Ny, Nx), zero at the surface
    and at the floor. Interface k is the top of level k."""
    nr = kwy.shape[0]
    wet = g['wetS']
    P = np.zeros((nr + 1,) + kwy.shape[1:])
    P[1:nr, 1:, :] = 0.25 * (kwy[1:, :-1, :] + kwy[1:, 1:, :]) * (wet[:-1, 1:, :] & wet[1:, 1:, :])
    return P


def decompose(m, g, dyc):
    """Per row j (its southern face): heat transports in PW, per level and summed, and the two streamfunctions in Sv."""
    area = g['DXG'][None] * g['DRF'][:, None, None] * g['hFacS']          # the face of each cell
    th = m['THETA']
    thf = np.zeros_like(th)
    thf[:, 1:, :] = 0.5 * (th[:, :-1, :] + th[:, 1:, :])
    P = psi_bolus_face(m['GM_Kwy'], g)
    tb = (P[1:] - P[:-1]) * g['DXG'][None]                                 # bolus transport of each cell, m3/s
    dthdy = np.zeros_like(th)
    dthdy[:, 1:, :] = (th[:, 1:, :] - th[:, :-1, :]) / dyc[None, 1:, :]
    lev = dict(                                                           # (k, j): PW per level
        eulerian=PW * (m['VVELTH'] * area).sum(axis=2),
        eulerian_means=PW * (thf * m['VVEL'] * area).sum(axis=2),         # product of the monthly means, for the check
        bolus=PW * (thf * tb).sum(axis=2),
        advective_scheme=PW * m['ADVy_TH'].sum(axis=2),
        diffusive_model=PW * m['DFyE_TH'].sum(axis=2),
        diffusive_explicit=PW * (-DIFFKH * dthdy * area).sum(axis=2))
    out = {k: v.sum(axis=0) for k, v in lev.items()}
    out['residual'] = out['eulerian'] + out['bolus']
    out['gmredi_model'] = out['diffusive_model'] - out['diffusive_explicit']
    out['isopycnal_diffusion'] = out['gmredi_model'] - out['bolus']
    out['model_total'] = out['advective_scheme'] + out['diffusive_model']
    psi_e = c.overturning(m['VVEL'], g)                                    # (k, j), above interface k+1
    psi_b = (P[1:] * g['DXG'][None]).sum(axis=2) / 1e6
    vol = dict(eulerian_sv=(m['VVEL'] * area).sum(axis=(0, 2)) / 1e6, bolus_sv=tb.sum(axis=(0, 2)) / 1e6)
    return out, lev, psi_e, psi_b, vol


def rows():
    """The cost rows of the heat generation, south to north: (name, 0-based row)."""
    return [(c.COST_SECTION[n]['sec_name'], c.COST_SECTION[n]['jsec']) for n in c.HEAT_SECTIONS]


def adjoint_fc():
    """fc of each heat campaign's reference and member adjoints, where the campaign's table exists or the run printed it."""
    out = {}
    for n in c.HEAT_SECTIONS:
        sec = c.COST_SECTION[n]['sec_name']
        p = c.OUTPUTS / 'analysis' / n / 'stats' / 'fc_gradient.csv'
        if p.exists():
            fg = pd.read_csv(p).set_index('run')
            out[sec] = {r: float(fg.fc[r]) for r in fg.index}
            continue
        try:
            for j, role, tag in c._job_map(n):
                if role.startswith(('reference adjoint', 'member adjoint')):
                    r = 'REF' if role.startswith('reference') else tag.split('/')[-1].split('_')[0]
                    d = c.run_dir(int(j))
                    v = c.first_fc(d) if d else None
                    if v is not None:
                        out.setdefault(sec, {})[r] = float(v)
        except Exception as e:      # a campaign without a job map yet
            print('  no fc for', n, '(%s)' % e)
    return out


def table(**_):
    for d in (STATS, FIGS):
        d.mkdir(parents=True, exist_ok=True)
    g = c.grid()
    lat = g['lat']
    face = np.r_[lat[0], 0.5 * (lat[:-1] + lat[1:])]
    fc = adjoint_fc()
    by_row, by_lat, prov = [], [], {}
    for run in c.RUN_ORDER:
        d = diag_run(run)
        if d is None or not iterations(d):
            print('%s: no gm_bolus_diagnostics run yet' % run)
            continue
        dyc = c.read_mds(Path(d) / 'DYC')
        prov[run] = dict(run_dir=d.name, months=len(iterations(d)))
        for wname, last in WINDOWS.items():
            m, n = means(d, last)
            tot, lev, psi_e, psi_b, vol = decompose(m, g, dyc)
            np.savez_compressed(STATS / ('fields_%s_%s.npz' % (run, wname)), psi_eulerian=psi_e, psi_bolus=psi_b,
                                **{'heat_level_' + k: v for k, v in lev.items()}, **{'heat_' + k: v for k, v in tot.items()},
                                lat_face=face, lat_centre=lat, RF=g['RF'])
            for j in range(len(lat)):
                by_lat.append(dict(run=run, window=wname, j0=j, lat_centre=float(lat[j]), lat_face=float(face[j]),
                                   **{k: float(v[j]) for k, v in tot.items()}, **{k: float(v[j]) for k, v in vol.items()}))
            for sec, j in rows():
                below = -g['RF'][1:] > 300
                kE = int(np.nanargmax(np.where(below, np.abs(psi_e[:, j]), np.nan)))
                r = dict(run=run, factor=c.FACTOR[run], window=wname, months=n, section=sec, jsec=j + 1,
                         lat_centre=float(lat[j]), **{k: float(v[j]) for k, v in tot.items()},
                         bolus_over_eulerian=float(tot['bolus'][j] / tot['eulerian'][j]),
                         psi_eulerian_extreme_sv=float(psi_e[kE, j]), psi_extreme_interface_m=float(-g['RF'][kE + 1]),
                         psi_bolus_there_sv=float(psi_b[kE, j]),
                         psi_bolus_extreme_sv=float(psi_b[np.nanargmax(np.abs(psi_b[:, j])), j]),
                         psi_bolus_extreme_interface_m=float(-g['RF'][int(np.nanargmax(np.abs(psi_b[:, j]))) + 1]),
                         net_volume_eulerian_sv=float(vol['eulerian_sv'][j]), net_volume_bolus_sv=float(vol['bolus_sv'][j]),
                         adjoint_fc=fc.get(sec, {}).get(run, np.nan))
                by_row.append(r)
    if not by_row:
        return
    df = pd.DataFrame(by_row)
    df.to_csv(STATS / 'bolus_by_row.csv', index=False)
    pd.DataFrame(by_lat).to_csv(STATS / 'bolus_by_latitude.csv', index=False)
    (STATS / 'provenance.json').write_text(json.dumps(dict(
        runs=prov, rho_cp=c.RHO0 * c.CP, diffKhT=DIFFKH,
        definition='heat transports in PW across the southern face of each row, whole column; eulerian = rho cp sum '
                   'VVELTH dxG drF hFacS (the product the cost accumulates); bolus = rho cp sum theta_face '
                   '(psi*(k+1) - psi*(k)) dxG with psi* = GM_Kwy / 4 summed over the two rows of the face; residual = '
                   'eulerian + bolus; diffusive_model = rho cp sum DFyE_TH; gmredi_model = diffusive_model minus the '
                   'explicit diffKhT part; advective_scheme = rho cp sum ADVy_TH (scheme 33)'), indent=1))
    cols = ['section', 'eulerian', 'bolus', 'residual', 'bolus_over_eulerian', 'gmredi_model', 'isopycnal_diffusion',
            'advective_scheme', 'model_total', 'adjoint_fc', 'psi_eulerian_extreme_sv', 'psi_extreme_interface_m',
            'psi_bolus_there_sv']
    with pd.option_context('display.width', 260, 'display.max_columns', 40, 'display.float_format', '{:.4f}'.format):
        for wname in WINDOWS:
            for run in ('REF',):
                s = df[(df.run == run) & (df.window == wname)]
                if len(s):
                    print('\n%s, %s (PW; psi in Sv)' % (run, wname))
                    print(s[cols].to_string(index=False))
        s = df[df.window == '5yr'].pivot(index='section', columns='run', values='bolus_over_eulerian')
        print('\nbolus / eulerian heat transport, 5-yr mean, by member')
        print(s.reindex([r[0] for r in rows()])[[r for r in c.RUN_ORDER if r in s.columns]].to_string())
    print('wrote', STATS / 'bolus_by_row.csv')


# ---------------------------------------------------------------- figures
def _mark_rows(ax, y, fs=7):
    g = c.grid()
    for sec, j in rows():
        ax.axvline(0.5 * (g['lat'][j - 1] + g['lat'][j]), color=c.MUTED, lw=0.6, ls=(0, (2, 2)), zorder=1)
        ax.annotate(sec.replace(' ', ''), (0.5 * (g['lat'][j - 1] + g['lat'][j]), y), xycoords=('data', 'axes fraction'),
                    ha='center', va='bottom', fontsize=fs, color=c.INK2, rotation=90)


def fig_overturning(run='REF', wname='5yr'):
    """Eulerian, bolus and residual overturning of one member, latitude against depth."""
    import cmocean
    z = np.load(STATS / ('fields_%s_%s.npz' % (run, wname)))
    lat, rf = z['lat_face'], z['RF']
    pe, pb = z['psi_eulerian'], z['psi_bolus']
    fig, axs = plt.subplots(1, 3, figsize=(14.2, 3.9), sharey=True, constrained_layout=True)
    # the bolus cell is a few Sv: on the Eulerian scale it would be two faint contours, so it has its own, four times finer
    for ax, P, title, lev in zip(axs, (pe, pb, pe + pb),
                                 ('Eulerian velocity  v', 'bolus velocity  v*  (GM), on its own scale', 'residual  v + v*'),
                                 (np.arange(-12, 12.1, 1.0), np.arange(-3, 3.01, 0.25), np.arange(-12, 12.1, 1.0))):
        cf = ax.contourf(lat, rf[1:], P, levels=lev, cmap=cmocean.cm.balance, extend='both')
        ax.contour(lat, rf[1:], P, levels=lev, colors='k', linewidths=0.25, alpha=0.5)
        _mark_rows(ax, 1.01)
        ax.set_title(title, fontsize=10, pad=24)
        ax.set_xlabel('latitude')
        ax.set_ylim(-4000, 0)
        ax.grid(False)
        cb = fig.colorbar(cf, ax=ax, pad=0.015, fraction=0.05, ticks=lev[::4])
        cb.ax.tick_params(labelsize=7.5)
        cb.set_label('[Sv]', fontsize=8)
    axs[0].set_ylabel('depth [m]')
    fig.suptitle('Depth-space overturning of the %s, years 330-335: what the mean flow carries, what the eddy '
                 'parameterisation adds, and their sum' % ('reference' if run == 'REF' else c.LABEL[run]), fontsize=10)
    fig.savefig(FIGS / ('bolus_overturning_%s.png' % run), bbox_inches='tight')
    plt.close(fig)
    print('wrote', FIGS / ('bolus_overturning_%s.png' % run))


def fig_heat(run='REF', wname='5yr'):
    """Heat transport against latitude: Eulerian (the present cost), bolus, their sum; and the size of the bolus
    part at the cost rows."""
    df = pd.read_csv(STATS / 'bolus_by_latitude.csv')
    s = df[(df.run == run) & (df.window == wname)].sort_values('j0')
    br = pd.read_csv(STATS / 'bolus_by_row.csv')
    r = br[(br.run == run) & (br.window == wname)]
    fig, axs = plt.subplots(1, 2, figsize=(13.6, 4.2), gridspec_kw=dict(width_ratios=[1.55, 1]))
    ax = axs[0]
    x = s.lat_face.values
    ax.plot(x, s.eulerian, color=c.SERIES[0], label='Eulerian  ρ cp θ v  (the present cost)')
    ax.plot(x, s.bolus, color=c.SERIES[1], label='bolus  ρ cp θ v*')
    ax.plot(x, s.residual, color=c.INK, lw=1.9, label='residual  ρ cp θ (v + v*)')
    ax.plot(x, s.gmredi_model, color=c.MUTED, lw=1.0, ls=(0, (4, 2)), label='GM/Redi flux the model applies (down-gradient form)')
    ax.axhline(0, color=c.AXIS_C, lw=0.8)
    _mark_rows(ax, 0.01)
    ax.set_xlabel('latitude')
    ax.set_ylabel('northward heat transport, whole column [PW]')
    ax.set_xlim(x[1], x[-1])
    ax.legend(loc='lower right', bbox_to_anchor=(1.0, 0.1), fontsize=8)
    ax = axs[1]                      # the rows as horizontal bars, south at the bottom, the share printed in one column
    n = np.arange(len(r))
    ax.barh(n + 0.2, r.eulerian, height=0.4, color=c.SERIES[0], label='Eulerian')
    ax.barh(n - 0.2, r.bolus, height=0.4, color=c.SERIES[1], label='bolus')
    xr = max(abs(r.eulerian).max(), abs(r.bolus).max())
    for i, (e, b) in enumerate(zip(r.eulerian, r.bolus)):
        ax.annotate('%+.3f PW  (%+.0f %%)' % (b, 100 * b / e), (1.02, i), xycoords=('axes fraction', 'data'), ha='left',
                    va='center', fontsize=7.5, color=c.SERIES[1] if abs(b / e) >= 0.1 else c.INK2,
                    weight='bold' if abs(b / e) >= 0.1 else 'normal')
    ax.axvline(0, color=c.AXIS_C, lw=0.8)
    ax.set_yticks(n)
    ax.set_yticklabels(list(r.section), fontsize=8)
    ax.set_xlim(-1.08 * xr, 1.08 * xr)
    ax.set_xlabel('[PW]')
    ax.set_title('at the cost rows; right: the bolus part (share of the Eulerian)', fontsize=9.5, loc='left')
    ax.legend(fontsize=8, loc='lower right')
    ax.grid(axis='y', visible=False)
    fig.suptitle('Heat carried across each latitude by the mean flow and by the eddy parameterisation: %s, years 330-335'
                 % ('reference' if run == 'REF' else c.LABEL[run]), fontsize=10, y=1.0)
    fig.tight_layout()
    fig.savefig(FIGS / ('bolus_heat_transport_%s.png' % run))
    plt.close(fig)
    print('wrote', FIGS / ('bolus_heat_transport_%s.png' % run))


def fig_members(wname='5yr'):
    """The cost against kappa_v at every row, with and without the bolus part."""
    br = pd.read_csv(STATS / 'bolus_by_row.csv')
    br = br[br.window == wname]
    runs = [r for r in c.RUN_ORDER if r in set(br.run)]
    if len(runs) < 3:
        return
    secs = [r[0] for r in rows()]
    ncol = 5
    nrow = int(np.ceil(len(secs) / ncol))
    fig, axs = plt.subplots(nrow, ncol, figsize=(2.75 * ncol, 2.35 * nrow + 0.5), squeeze=False, sharex=True)
    for ax, sec in zip(axs.ravel(), secs):
        s = br[br.section == sec].set_index('run').loc[runs]
        ax.plot(s.factor, s.eulerian, 'o-', ms=3, color=c.SERIES[0], label='Eulerian (the present cost)')
        ax.plot(s.factor, s.residual, 'o-', ms=3, color=c.INK, label='with the bolus part')
        ax.set_xscale('log', base=2)
        ax.axhline(0, color=c.AXIS_C, lw=0.8)
        ax.set_title(sec, fontsize=9)
        ax.tick_params(labelsize=7.5)
    for ax in axs.ravel()[len(secs):]:
        ax.axis('off')
    axs[0, 0].legend(fontsize=7, loc='best')
    fig.supxlabel('κ_v as a multiple of the reference', fontsize=9)
    fig.supylabel('heat transport across the row [PW]', fontsize=9)
    fig.suptitle('The cost against κ_v at every row, with and without the heat carried by the bolus velocity (years 330-335)',
                 fontsize=10)
    fig.tight_layout()
    fig.savefig(FIGS / 'bolus_cost_vs_kappa.png')
    plt.close(fig)
    print('wrote', FIGS / 'bolus_cost_vs_kappa.png')


def fig_cost_rows(wname='last_month'):
    """The cost of the heat-transport adjoints against kappa_v at every row: the Eulerian transport over the last
    month of the window, from the diagnostic runs (which reproduce the adjoints' fc), so that all thirteen rows and
    eight members are on one figure whether or not a row's adjoints have all ended."""
    br = pd.read_csv(STATS / 'bolus_by_row.csv')
    br = br[br.window == wname]
    runs = [r for r in c.RUN_ORDER if r in set(br.run)]
    secs = [r[0] for r in rows()]
    fig, axs = plt.subplots(2, 7, figsize=(13.2, 4.6), squeeze=False, sharex=True)
    for ax, sec in zip(axs.ravel(), secs):
        s = br[br.section == sec].set_index('run').loc[runs]
        south = sec.endswith('S')
        col = c.SERIES[1] if south else c.SERIES[0]
        ax.plot(s.factor, s.eulerian, 'o-', ms=3.2, color=col)
        ax.plot([1.0], [s.eulerian['REF']], 'o', ms=6, mfc='none', mec=c.INK, mew=1.1)
        ax.set_xscale('log', base=2)
        ax.axhline(0, color=c.AXIS_C, lw=0.8)
        ax.set_title(sec, fontsize=9.5, color=col, weight='bold')
        ax.tick_params(labelsize=7.5)
        ax.set_xticks([0.25, 1, 4, 16])
        ax.set_xticklabels(['¼', '1', '4', '16'])
    for ax in axs.ravel()[len(secs):]:
        ax.axis('off')
    fig.supxlabel('κ_v as a multiple of the reference (circle: the reference)', fontsize=9)
    fig.supylabel('northward heat transport across the row [PW]', fontsize=9)
    fig.tight_layout()
    fig.savefig(FIGS / 'cost_vs_kappa_rows.png', dpi=200)
    plt.close(fig)
    print('wrote', FIGS / 'cost_vs_kappa_rows.png')


def figures(**_):
    c.setup_style()
    FIGS.mkdir(parents=True, exist_ok=True)
    if not (STATS / 'bolus_by_row.csv').exists():
        table()
    if (STATS / 'fields_REF_5yr.npz').exists():
        fig_overturning()
        fig_heat()
    fig_members()
    fig_cost_rows()


if __name__ == '__main__':
    steps = sys.argv[1:] or ['table', 'figures']
    for s in steps:
        {'table': table, 'figures': figures}[s]()
