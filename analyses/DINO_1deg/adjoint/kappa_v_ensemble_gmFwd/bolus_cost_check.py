#!/usr/bin/env python3
"""Check of cost_atl_bolus (2026-12-01): the cost of a short adjoint run recomputed offline, with and without the
GM bolus velocity, from the run's own 5-day diagnostics.

    python bolus_cost_check.py <run with the option off> <run with the option on>

Both runs are of input_tap/variants/toolchain_validation/REF_ReMax2_gmFwd_approxAdv_from330yrPk_gmDiag5d, the same
section and quantity, no longer than lastinterval (so the cost is the mean over the whole run). From the second
run's dynDiag (THETA, VVEL) and gmDiag (GM_Kwy, VVELTH), averaged over all records:

    Eulerian  = the transport by vVel across the row (heat: rho cp sum VVELTH dxG drF hFacS; volume: sum VVEL ...)
    bolus     = the same with v* = (psi*(k+1) - psi*(k)) / (drF hFacS), psi* = GM_Kwy / 2 averaged to the face
                (bolus_transport.psi_bolus_face; code_tap/cost_accumulate_mean.F forms it the same way each step)

and compares: fc(off) with Eulerian, fc(on) - fc(off) with bolus. The offline bolus part multiplies 5-day means where
the model multiplies each step's fields, so the two agree to the covariance within 5 days, not to round-off. Writes
bolus_cost_check.txt into the second run's directory.
"""
import re
import sys
from pathlib import Path

import numpy as np

import campaign as c
import bolus_transport as bt


def cost_setting(d, key, default):
    m = re.search(r"^\s*%s\s*=\s*'?([\w.]+)'?" % key, (Path(d) / 'data.cost').read_text(), re.M | re.I)
    return m.group(1) if m else default


def main(d_off, d_on):
    d_off, d_on = Path(d_off), Path(d_on)
    g = c.grid(d_on)
    jsec = int(cost_setting(d_on, 'cost_atl_jsec', 148))
    kmax = int(cost_setting(d_on, 'cost_atl_kmaxdepth', 24))
    quantity = cost_setting(d_on, 'cost_atl_quantity', 'volume')
    for d in (d_off, d_on):
        assert int(cost_setting(d, 'cost_atl_jsec', 148)) == jsec and int(cost_setting(d, 'cost_atl_kmaxdepth', 24)) == kmax \
            and cost_setting(d, 'cost_atl_quantity', 'volume') == quantity, 'the two runs measure different costs'
    assert cost_setting(d_off, 'cost_atl_bolus', '.FALSE.').upper() == '.FALSE.' and cost_setting(d_on, 'cost_atl_bolus', '.FALSE.').upper() == '.TRUE.'
    its = sorted(int(p.name.split('.')[1]) for p in d_on.glob('gmDiag.*.meta'))
    acc = {}
    for it in its:
        for prefix, fields in (('dynDiag', ('THETA', 'VVEL')), ('gmDiag', ('GM_Kwy', 'VVELTH'))):
            for f in fields:
                a = c.read_record(d_on / ('%s.%010d' % (prefix, it)), f)
                acc[f] = a if f not in acc else acc[f] + a
    m = {k: v / len(its) for k, v in acc.items()}
    j = jsec - 1
    area = (g['DXG'][None] * g['DRF'][:, None, None] * g['hFacS'])[:kmax, j]
    P = bt.psi_bolus_face(m['GM_Kwy'], g)
    tb = ((P[1:] - P[:-1]) * g['DXG'][None])[:kmax, j]                    # bolus transport of each cell, m3/s
    thf = 0.5 * (m['THETA'][:kmax, j - 1] + m['THETA'][:kmax, j])
    if quantity == 'heat':
        scale, unit = c.RHO0 * c.CP / 1e15, 'PW'
        eul = scale * float((m['VVELTH'][:kmax, j] * area).sum())
        bol = scale * float((thf * tb).sum())
    else:
        scale, unit = 1e-6, 'Sv'
        eul = scale * float((m['VVEL'][:kmax, j] * area).sum())
        bol = scale * float(tb.sum())
    f_off, f_on = c.first_fc(d_off), c.first_fc(d_on)
    lines = ['cost_atl_bolus check: row %d (centre %.2f), %d levels, %s, %d records of 5 days' % (jsec, g['lat'][j], kmax, quantity, len(its)),
             '  option off: %s' % d_off.name, '  option on : %s' % d_on.name,
             '  fc (off)            = %+.8f %s    Eulerian, offline = %+.8f    ratio %.6f' % (f_off, unit, eul, f_off / eul),
             '  fc (on) - fc (off)  = %+.8f %s    bolus, offline    = %+.8f    ratio %.6f' % (f_on - f_off, unit, bol, (f_on - f_off) / bol),
             '  fc (on)             = %+.8f %s    bolus share of the Eulerian part: %+.1f %%' % (f_on, unit, 100 * (f_on - f_off) / f_off)]
    print('\n'.join(lines))
    (d_on / 'bolus_cost_check.txt').write_text('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:3])
