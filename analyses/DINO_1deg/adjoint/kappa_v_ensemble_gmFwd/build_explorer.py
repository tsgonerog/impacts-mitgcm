#!/usr/bin/env python3
"""The interactive depth-level explorer for the campaign's adjoint sensitivities.

    python build_explorer.py                      # -> analysis/<campaign>/explorer/
    python build_explorer.py --stride 12 --member-stride 24
    python build_explorer.py --out /some/where

WHY THIS EXISTS. A film has to choose a depth level, and the deck's films choose two (make_films.py
says which and why). Every other level of every three-dimensional dump is here: one page with a
variable selector, a depth slider over all 36 levels plus the column sum, a time slider that plays,
and a choice of colour scaling. Two datasets share the controls -- the reference adjoint's twelve
ADJ* dumps, and ADJtheta and ADJdiffkr for all eight kappa_v members side by side.

HOW THE DATA GETS INTO A WEB PAGE. Not as pre-rendered images: 12 variables x 37 levels x 31 frames
would be 13 000 PNGs. Each (dataset, variable) is instead ONE PNG used as a container -- a greyscale
image tiled (time down, level across), one pixel per grid cell, the field quantised to 0..254 about
127 with 255 reserved for land. The page decodes it once, and colours a 51x198 tile on a canvas
whenever the viewer moves a slider, so changing depth or time costs nothing. The physical value of a
pixel is (q - 127)/127 * scale, and the scales -- one per (frame, level), the 99.8th percentile of
|field| over the wet cells of that slice -- are in manifest.json, so the page can label a colourbar
in the dump's own units and can switch between per-slice scaling (the pattern at a level where the
amplitude is small) and one scale for the whole variable (amplitudes comparable across depth).

The tiled layout matters: the obvious `(nt*nz*ny, nx)` image is 220 968 pixels tall and browsers
refuse anything over 32 767 in a dimension, so the levels go across instead -- 1887 x 6138 for a
31-frame, 37-level variable, 2.4 MB of PNG.

THE MAP (2026-09-16). DINO's cells are square in metres, so their rows shrink in latitude towards the poles
(1.00 deg at the equator, 0.35 deg at 69 N). Drawing every cell the same size is therefore a Mercator map,
1 wide by 3.9 tall, with the subpolar basin about three times too tall. The page draws longitude-latitude by
default instead -- each row as tall as the latitude it spans, a degree of latitude the size of a degree of
longitude, 1 by 2.8 -- from the exact cell edges in the manifest (`lat_edges`, `lon_edges`), and keeps the
cell-for-cell layout one click away ("Grid cells") for grid-scale structure such as tile seams. Only the
drawing changes; the payloads are the same, so

    python build_explorer.py --page-only   # re-render index.html and manifest.json around existing payloads

FOUR COST SECTIONS ON ONE PAGE (2026-10-20). Each campaign builds its own explorer as above (CAMPAIGN_NAME
selects it); `--merge` then assembles the explorers of every campaign in campaign.SECTION_ORDER that has one into
analysis/cost_sections/explorer/: the payloads hard-linked under data/<section>/, one manifest whose datasets are
keyed "<kind>@<section>" and which carries `sections` (row, depth, latitude, campaign, reference run of each),
and the same page with a cost-section control that keeps the field, the level and the lead when the section
changes, so the four sections compare at one slice. `--merge --repo-copy` also copies the result into this
directory's explorer/ (ignored by git), which is what gets published.

EIGHT ROWS ON ONE PAGE (2026-11-18). The heat-transport generation (campaign.HEAT_SECTIONS: the cost over the full
column, 5-year adjoints from the year-330 states) builds each row's explorer with `--stride 24 --member-stride 24`,
120-day frames instead of 60, so that the merged page of eight rows (224 payloads, 197 MB) stays under the 256 MB a
published page can hold; `--merge` under one of those campaigns writes analysis/cost_sections_heat/explorer/. The
manifest's grid and sections carry `quantity`, `full_column` and `film_split_m` (make_films.KCOST's interface, 848 m,
where the level rule splits a full-column cost), and the page words its title, lede, section readouts and level notes
from them; the dataset notes take the window's start from campaign.NITER0. Published at
https://claude.ai/artifact/Vwvko5CUF2wA7eLews2r6H; the second generation's page (four sections, 60-day frames) stays
at https://claude.ai/artifact/W5fPa2DiJ4vPsan6QV78fx.

TIME RUNS BACKWARDS (2026-09-16). A dump ADJxxx.<N> is the adjoint at forward iteration N, so the backward
sweep writes the largest N first. Frame 0 is therefore the end of the window (lead 0.08 yr) and Play walks
back to lead 5 yr, as the deck's films do; until the fix of that day the frames ran the other way, forward
in model time, against the films.

WHAT THE DECK'S FILMS SHOW, AND HOW THE PAGE MATCHES THEM (2026-10-13). The deck's eight-member films
(make_films.py members) show the COLUMN SUM of ADJtheta / ADJdiffkr with ONE colour scale for all eight members
and all frames (the 99.5th percentile of |column sum| over all of them), every 60 days; the reference films show
two levels with one scale over both levels and all frames. Until 2026-10-13 this page defaulted to the 915 m
level, to a colour scale set by each panel's own frame and level (its 99.8th percentile), and to member frames
every 120 days, so the ensemble view looked nothing like slide 25: a different quantity (one level, not the
column sum), every member stretched to its own range (amplitude differences hidden, patterns exaggerated), and
a different frame set. Now the manifest carries, per variable, `lscale` (one scale per level: the 99.5th
percentile over all frames and, for the ensemble, all members) and `deck_film` (the scale and level(s) of the
film the deck embeds, read from animations/films_index.tsv so that it is the film's own number), the page's
default scale mode is "as in the deck's film", the ensemble opens on the column sum, and the member frames are
the film's 60-day ones. The per-slice quantisation is unchanged: a pixel is decoded with its own slice scale
and then coloured against the shared one, so the only residual difference from the film is that the 0.2 % of
cells above a slice's 99.8th percentile saturate at that percentile rather than at their value.

SERVING IT. Published as a claude.ai artifact the page just works. From a local copy it needs a
server, because a browser taints a canvas drawn from a `file://` image and then refuses to read the
pixels back; `explorer/serve.sh` starts one on port 8765.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

import campaign as c
import make_films as f

LAND = 255          # the quantised value reserved for a dry cell
ZERO = 127          # the quantised value of zero
TEMPLATE = Path(__file__).resolve().parent / 'explorer_template.html'
EXPLORER_VARS_MEMBER = f.MEMBER_VARS      # ADJtheta, ADJdiffkr

# make_films.py's units are LaTeX, for the film captions; a web page wants its own.
UNITS_HTML = {
    'ADJtheta': 'dJ / K', 'ADJsalt': 'dJ / (g kg\u207b\u00b9)',
    'ADJdiffkr': 'dJ / (m\u00b2 s\u207b\u00b9)',
    'ADJuvel': 'dJ / (m s\u207b\u00b9)', 'ADJvvel': 'dJ / (m s\u207b\u00b9)',
    'ADJwvel': 'dJ / (m s\u207b\u00b9)', 'ADJetan': 'dJ / m',
    'ADJqnet': 'dJ / (W m\u207b\u00b2)', 'ADJqsw': 'dJ / (W m\u207b\u00b2)',
    'ADJempmr': 'dJ / (kg m\u207b\u00b2 s\u207b\u00b9)',
    'ADJtaux': 'dJ / (N m\u207b\u00b2)', 'ADJtauy': 'dJ / (N m\u207b\u00b2)',
}


def _cmap_table():
    """256 RGB triples of the same diverging map the figures use, for the page's canvas."""
    cm = c.diverging_cmap()
    return [[int(round(255 * v)) for v in cm(i / 255.0)[:3]] for i in range(256)]


def _edges(centre, corner):
    """Cell edges (n+1) from cell centres and one corner coordinate per cell.

    MITgcm's XG/YG are usually the south-west corner of a cell; this DINO grid's tile001.mitgrid stores the
    north-east one (XG = XC + 0.5 deg). Whichever it is, the missing outer edge is the reflection of the one
    corner about its centre, and every centre must then lie inside its own cell.
    """
    centre, corner = np.asarray(centre, float), np.asarray(corner, float)
    if np.all(corner > centre):
        e = np.concatenate([[2 * centre[0] - corner[0]], corner])
    else:
        e = np.concatenate([corner, [2 * centre[-1] - corner[-1]]])
    assert np.all((centre > e[:-1]) & (centre < e[1:])), 'cell centres do not lie between the derived edges'
    return e


def film_scales():
    """{film stem: colour scale} of the films make_films.py wrote (animations/films_index.tsv), so the page can
    reproduce a film's scale exactly; empty if the films have not been made yet."""
    p = f.INDEX
    out = {}
    if p.exists():
        for line in p.read_text().splitlines()[1:]:
            cols = line.split('\t')
            if len(cols) > 8 and '=' in cols[8]:
                out[cols[0]] = float(cols[8].split('=')[-1])
    return out


def grid_manifest():
    g = c.grid()
    return {'nx': int(g['XC'].shape[1]), 'ny': int(g['YC'].shape[0]),
            'lon': [round(float(v), 3) for v in g['XC'][0, :]],
            'lat': [round(float(v), 3) for v in g['YC'][:, 0]],
            'lon_edges': [round(float(v), 4) for v in _edges(g['XC'][0, :], g['XG'][0, :])],
            'lat_edges': [round(float(v), 4) for v in _edges(g['YC'][:, 0], g['YG'][:, 0])],
            'depth': [round(float(-v), 1) for v in g['RC']],
            'jsec': int(c.JSEC), 'kcost': int(c.KMAX),
            'cost_depth_m': round(float(-g['RF'][c.KMAX]), 1),      # the interface the cost integrates down to
            'lat_sec': round(float(g['YC'][c.JSEC, 0]), 2),
            # the heat generation (2026-11-11): the cost is a heat transport over the full column, so the page says
            # "full water column" instead of "upper N m" and names the quantity; the films' level rule still splits
            # the column at the earlier generations' interface, which the page's level notes name
            'quantity': c.COST_SECTION[c.CAMPAIGN].get('quantity', 'volume'),
            'full_column': bool(c.KMAX >= g['RC'].size),
            'film_split_m': round(float(-g['RF'][f.KCOST]), 1)}    # make_films.KCOST: the cost's levels, or 24 (848 m) for the full column


def write_page(out, man):
    """manifest.json, index.html (the template with the manifest inlined) and serve.sh."""
    (out / 'manifest.json').write_text(json.dumps(man, separators=(',', ':')))
    html = TEMPLATE.read_text().replace('/*MANIFEST*/null', json.dumps(man, separators=(',', ':')))
    if c.UNITS == 'PW':   # the heat generation's page is told apart from the earlier ones by its name
        html = html.replace('<title>DINO Sensitivity Explorer</title>', '<title>DINO Heat-Transport Sensitivity Explorer</title>', 1)
    (out / 'index.html').write_text(html)
    (out / 'serve.sh').write_text(
        '#!/usr/bin/env bash\n'
        '# A browser refuses to read the pixels back out of a canvas drawn from a file:// image, so\n'
        '# this page needs a server even locally. Then open http://localhost:8765/\n'
        'cd "$(dirname "${BASH_SOURCE[0]}")" && exec python3 -m http.server 8765\n')
    (out / 'serve.sh').chmod(0o750)


def page_only(out=None):
    """Re-render the page around payloads already built: a new template or grid edges, same data."""
    out = Path(out or (c.ANALYSIS / 'explorer'))
    man = json.loads((out / 'manifest.json').read_text())
    man['grid'] = grid_manifest()
    fs = film_scales()
    for dsn, dsv in man['datasets'].items():
        for var, vi in dsv['vars'].items():
            df = vi.get('deck_film')
            if df and df.get('stem') in fs:
                df['scale'] = fs[df['stem']]
    write_page(out, man)
    print('rewrote %s and manifest.json around %d existing payloads'
          % (out / 'index.html', len(list((out / 'data').glob('*.png')))))


def merge(out=None, repo_copy=False):
    """One explorer for every cost section that has its own (analysis/<campaign>/explorer/manifest.json)."""
    import os
    out = Path(out or (c.OUTPUTS / 'analysis' / c.CROSS_DIR / 'explorer'))
    (out / 'data').mkdir(parents=True, exist_ok=True)
    man = None
    sections, datasets = [], {}
    total, nfiles = 0, 0
    for name in c.SECTION_ORDER:
        src = c.OUTPUTS / 'analysis' / name / 'explorer'
        mp = src / 'manifest.json'
        if not mp.exists():
            print('  %-32s no explorer yet, left out' % name)
            continue
        m = json.loads(mp.read_text())
        cs = c.COST_SECTION[name]
        key = 'sec' + cs['sec_name'].replace(' ', '')                     # sec25S, sec26N, sec43N, sec60N
        g = m['grid']
        ref_job = next((int(r.split('run ')[-1]) for r in [m['datasets']['reference']['label']] if 'run ' in r), None)
        sections.append({'key': key, 'label': cs['sec_name'].replace(' N', '°N').replace(' S', '°S'), 'campaign': name,
                         'jsec': g['jsec'], 'kcost': g['kcost'], 'cost_depth_m': g['cost_depth_m'], 'lat_sec': g['lat_sec'],
                         'quantity': g.get('quantity', 'volume'), 'full_column': g.get('full_column', False),
                         'film_split_m': g.get('film_split_m', g['cost_depth_m']),
                         'ref_job': ref_job, 'built': m['built'],
                         'note': '; '.join(s for s in (
                             '%s, 5-year adjoints from the year-%d states' % (
                                 'heat transport over the full column' if c.UNITS == 'PW'
                                 else 'volume transport above %d m' % round(g['cost_depth_m']),
                                 round(c.NITER0 / c.STEPS_PER_YEAR)),
                             {'sec43N': 'the overturning maximum of the reference; production since 2026-10-13',
                              'sec26N': 'the original section (every run up to job 31434)',
                              'sec60N': 'subpolar, the OSNAP latitudes (2026-10-20)',
                              'sec25S': 'north of the Deacon cell (2026-10-20)'}.get(key, '')) if s)})
        (out / 'data' / key).mkdir(exist_ok=True)
        for dsn, dsv in m['datasets'].items():
            d = json.loads(json.dumps(dsv))
            d['section'], d['kind'] = key, dsn
            for var, vi in d['vars'].items():
                files = {None: vi['file']} if 'file' in vi else dict(vi['files'])
                for run, rel in files.items():
                    newrel = 'data/%s/%s' % (key, Path(rel).name)
                    dst = out / newrel
                    if dst.exists() or dst.is_symlink():
                        dst.unlink()
                    try:
                        os.link(src / rel, dst)
                    except OSError:
                        shutil.copy2(src / rel, dst)
                    total += dst.stat().st_size
                    nfiles += 1
                    if run is None:
                        vi['file'] = newrel
                    else:
                        vi['files'][run] = newrel
            datasets['%s@%s' % (dsn, key)] = d
        if man is None:
            grid = dict(g)
            for k in ('jsec', 'kcost', 'cost_depth_m', 'lat_sec', 'quantity', 'full_column', 'film_split_m'):
                grid.pop(k, None)
            man = {'built': __import__('datetime').date.today().isoformat(), 'campaign': c.CROSS_DIR,
                   'grid': grid, 'cmap': m['cmap'], 'sections': [], 'datasets': {}}
        print('  %-32s %s: %d datasets' % (name, key, len(m['datasets'])))
    if man is None:
        raise SystemExit('no campaign has an explorer to merge')
    man['sections'], man['datasets'] = sections, datasets
    write_page(out, man)
    print('\nwrote %s  (%d sections, %d payloads, %.1f MB of data, index.html %.2f MB)'
          % (out, len(sections), nfiles, total / 1e6, (out / 'index.html').stat().st_size / 1e6))
    if repo_copy:
        dst = Path(__file__).resolve().parent / 'explorer'
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(out, dst)
        print('copied to %s (ignored by git; the copy that is published)' % dst)


def _tiles(run_dir, var, its, three):
    """(payload (nt*ny, nlev*nx) uint8, scale (nt, nlev) float32, level labels, |values| pooled per level).

    Level `nz` of a three-dimensional variable is the mass-weighted column sum, the quantity the
    still maps and the ensemble panel films show; it is carried as one more tile so the slider can
    reach it without the page having to add 36 numbers itself. The pooled |values| (one float32 array
    per level over every frame's wet cells) are what the per-level scales are taken from, across
    members for the ensemble.
    """
    g = c.grid()
    m = c.mask(var)
    nz = g['RC'].size if three else 1
    nlev = nz + 1 if three else 1
    ny, nx = g['YC'].shape
    wcol = m.any(axis=0) if three else m
    q = np.full((len(its) * ny, nlev * nx), LAND, np.uint8)
    sc = np.zeros((len(its), nlev), np.float32)
    pooled = [[] for _ in range(nlev)]
    for n, it in enumerate(its):
        a = c.read_mds(c.dump_base(run_dir, var, it), np.float32).astype(np.float64)
        slices = ([(k, a[k], m[k]) for k in range(nz)] +
                  [(nz, np.where(m, a, 0.0).sum(axis=0), wcol)]) if three else [(0, a, m)]
        for k, fld, w in slices:
            if not w.any():
                continue
            v = np.abs(fld[w])
            pooled[k].append(v.astype(np.float32))
            s = float(np.percentile(v, 99.8)) or float(v.max())
            sc[n, k] = s
            tile = np.full((ny, nx), LAND, np.uint8)
            tile[w] = (np.clip(np.round(fld[w] / s * 127.0) + ZERO, 0, 254).astype(np.uint8)
                       if s > 0 else ZERO)
            q[n * ny:(n + 1) * ny, k * nx:(k + 1) * nx] = tile
    labels = ([('%d m' % round(-g['RC'][k])) for k in range(nz)] + ['column sum']) if three \
        else ['surface']
    pooled = [np.concatenate(v) if v else np.zeros(0, np.float32) for v in pooled]
    return q, sc, labels, pooled


def level_scales(pooled_lists):
    """One scale per level, the film convention: the 99.5th percentile of |field| over every frame (and every
    member when several pooled lists are given) at that level."""
    nlev = len(pooled_lists[0])
    out = []
    for k in range(nlev):
        v = np.concatenate([pl[k] for pl in pooled_lists])
        out.append(float('%.4g' % (float(np.percentile(v, 99.5)) or (float(v.max()) if v.size else 0.0))) if v.size else 0.0)
    return out


def build(out=None, stride=12, member_stride=12):
    g = c.grid()
    out = Path(out or (c.ANALYSIS / 'explorer'))
    (out / 'data').mkdir(parents=True, exist_ok=True)
    # Frame 0 is the end of the window and the frames walk back to lead 5 yr, the order the adjoint
    # computes them in and the order of the deck's films (make_films.py): a dump ADJxxx.<N> carries the
    # FORWARD iteration N, so the backward sweep writes the largest N first.
    its = c.ITERS[::stride][::-1]
    mits = c.ITERS[::member_stride][::-1]
    man = {
        'built': __import__('datetime').date.today().isoformat(),
        'campaign': c.CAMPAIGN,
        'grid': grid_manifest(),
        'cmap': _cmap_table(),
        'datasets': {},
    }
    total = 0

    # ---- the reference adjoint: every ADJ* dump ------------------------------------------------
    d = c.run_dir(c.ADJ_JOB['REF'])
    y0 = round(c.NITER0 / c.STEPS_PER_YEAR)   # the window's start: year 180 for the generations from the legs, 330 for the heat generation
    ref = {'label': 'reference adjoint, run %d' % c.ADJ_JOB['REF'],
           'note': 'the reference adjoint, 5 years from the year-%d state of the reference leg; '
                   '%d frames %d days apart' % (y0, len(its), 5 * stride),
           'leads': [round(float(v), 3) for v in c.lead_years(its)],
           'panels': 'single', 'vars': {}}
    fs = film_scales()
    for var in f.INFO:
        three = var in c.ADJ_3D
        what, _latex_units = f.INFO[var]
        kind, peak, ratio = f.kind_of(var)
        q, sc, labels, pooled = _tiles(d, var, its, three)
        name = 'data/reference_%s.png' % var
        Image.fromarray(q, 'L').save(out / name, format='PNG', optimize=True)
        total += (out / name).stat().st_size
        film_levels = [int(k) for k in f.levels_of(var)] if three else [0]
        stem = 'film_' + var.replace('ADJ', '')
        ref['vars'][var] = {
            'label': what, 'units': UNITS_HTML[var],
            'file': name, 'nlev': len(labels), 'levels': labels,
            'scale': [[float('%.4g' % v) for v in row] for row in sc],
            'lscale': level_scales([pooled]),
            'kind': kind, 'film_levels': film_levels if three else [],
            # the film the deck embeds (or the campaign's animations/ holds): its levels, its own colour scale
            # (one number over both levels and every frame, from films_index.tsv), its frame spacing
            'deck_film': {'levels': film_levels, 'sum': False, 'scale': fs.get(stem),
                          'stride_days': 5 * f.FILM_STRIDE.get(var, f.DEFAULT_STRIDE), 'stem': stem},
            'three': bool(three),
        }
        print('  reference %-10s %s  %.2f MB' % (var, str(q.shape), (out / name).stat().st_size / 1e6), flush=True)
    man['datasets']['reference'] = ref

    # ---- the ensemble: two variables, all eight members ----------------------------------------
    ens = {'label': 'the \u03ba\u1d65 ensemble, runs %d\u2013%d' % (c.ADJ_JOB['M1'], c.ADJ_JOB['M7']),
           'note': 'all eight members at once, each its own 5-year adjoint from its own leg\'s '
                   'year-%d state; %d frames %d days apart' % (y0, len(mits), 5 * member_stride),
           'leads': [round(float(v), 3) for v in c.lead_years(mits)],
           'panels': 'members',
           'members': [{'run': r, 'factor': c.FACTOR[r], 'job': c.ADJ_JOB[r], 'label': c.LABEL[r]}
                       for r in c.RUN_ORDER],
           'vars': {}}
    for var in EXPLORER_VARS_MEMBER:
        what, _latex_units = f.INFO[var]
        kind, _p, _r = f.kind_of(var)
        stem = 'film_members_' + var.replace('ADJ', '')
        entry = {'label': what, 'units': UNITS_HTML[var], 'files': {}, 'scale': {},
                 'kind': kind, 'three': True,
                 'film_levels': [int(k) for k in f.levels_of(var)],       # the per-member films' two levels
                 # the eight-member film of the deck: the column sum, one scale for all members and frames
                 'deck_film': {'levels': [], 'sum': True, 'scale': fs.get(stem),
                               'stride_days': 5 * member_stride, 'stem': stem}}
        pooled_all = []
        for r in c.RUN_ORDER:
            q, sc, labels, pooled = _tiles(c.run_dir(c.ADJ_JOB[r]), var, mits, True)
            pooled_all.append(pooled)
            name = 'data/%s_%s.png' % (r, var)
            Image.fromarray(q, 'L').save(out / name, format='PNG', optimize=True)
            total += (out / name).stat().st_size
            entry['files'][r] = name
            entry['scale'][r] = [[float('%.4g' % v) for v in row] for row in sc]
            entry['nlev'], entry['levels'] = len(labels), labels
            print('  member %-4s %-10s %.2f MB' % (r, var, (out / name).stat().st_size / 1e6), flush=True)
        entry['lscale'] = level_scales(pooled_all)        # over all eight members and every frame, per level
        if entry['deck_film']['scale'] is None:            # no film index yet: the same convention, computed here
            entry['deck_film']['scale'] = entry['lscale'][-1]
        ens['vars'][var] = entry
    man['datasets']['ensemble'] = ens

    write_page(out, man)
    print('\nwrote %s  (%d payloads, %.1f MB of data, index.html %.2f MB)'
          % (out, len(list((out / "data").glob("*.png"))), total / 1e6,
             (out / 'index.html').stat().st_size / 1e6))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=None)
    ap.add_argument('--stride', type=int, default=12, help='dumps between frames, reference (5 d each)')
    ap.add_argument('--member-stride', type=int, default=12, help='dumps between frames, members (12 = the 60-day frames of the deck film; 24 until 2026-10-13)')
    ap.add_argument('--page-only', action='store_true', help='re-render the page around existing payloads')
    ap.add_argument('--merge', action='store_true', help='one page for every cost section that has an explorer (-> analysis/cost_sections/explorer/)')
    ap.add_argument('--repo-copy', action='store_true', help='with --merge: also copy the result into this directory\'s explorer/')
    a = ap.parse_args()
    c.setup_style()
    c.ensure_dirs()
    if a.merge:
        merge(a.out, a.repo_copy)
    elif a.page_only:
        page_only(a.out)
    else:
        build(a.out, a.stride, a.member_stride)
