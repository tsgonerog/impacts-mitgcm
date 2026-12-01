# `stability_study/` — adjoint half: what makes the adjoint blow up, and what holds it

Started 2026-09-09 on branch `dino-stability-study`; the forward half is
[`../../../input/variants/stability_study/`](../../../input/variants/stability_study/).
All `from180yrPk_*` files were derived from `baseline/data_from180yrPk_visc2x`
(removed on 2026-09-12) with the lines their headers name changed; the `_gm*`
tags carry `data.pkg`, `data.gmredi` (the spin-up's, K = 571 with the ldd97
taper — the live `input_tap/data.gmredi` was a different file until 2026-09-11,
K = 1000 with dm95) and, for `_gmOn`, a `data.autodiff` sibling with
`useGMRediInAdMode=.TRUE.`. Growth is read from the `ADJ*` dumps (there is no
adjoint monitor stream): wet-RMS of `ADJtheta` per dump.

**Removed on 2026-09-12.** Thirteen tags of this study no longer gave the
configuration of their runs and were removed (git history has them):
`from180yrPk_viscRef`, `from180yrPk_viscRef_vort3`, `from180yrPk_visc2x_gmOn`,
`from180yrPk_viscRef_gmOn`, `from180yrPk_visc2x_gmFwd`,
`from180yrPk_viscRef_gmFwd`, `from180yrPk_visc2x_approxAdv`,
`from180yrPk_viscRef_approxAdv`, `M7_lastHalfYr`, `M7_lastHalfYr_adv30`,
`M7_lastHalfYr_ReMax2`, `M7_lastHalfYr_approxAdv` and `thetaPatchFD_gmOff`.
Without a `data.pkg` of their own the GM-free rows would now stage GM/Redi; the
2026-09-09 `_gmOn` runs staged the K = 1000 `data.gmredi`, not the sibling they
now carry; and the 2026-09-09 `_gmFwd` and `_approxAdv` runs used builds that
half-applied or ignored their switches. Runs 31152–31159 were deleted with
them, and 31166–31168, 31176 and 31247–31252, which the stability note's
figures and `fd_summary.py` read, later the same day (provenance for all of
them in `logs/deleted_run_records/` of the scratch output tree). The table keeps the removed rows as
the record of what their runs showed; the tags still here are
`from180yrPk_viscRef_ReMax2` and the 2026-09-11 rows.

**Two facts about the configuration every earlier adjoint ran with.** The
spin-up ran with GM/Redi on (`input/data.pkg`) and every adjoint with it off
(`input_tap/data.pkg`), unchanged since the initial import; and MITgcm's
`useApproxAdvectionInAdMode` (DST3 without its flux limiter in the adjoint
sweep) is inert in the Tapenade build, because `gad_advection.F` guards it with
`ALLOW_AUTODIFF_TAMC`, a TAF-only macro (`gad_calc_rhs.F` uses
`ALLOW_AUTODIFF`, but with multi-dimensional advection the horizontal fluxes
come from `gad_advection`): runs 31158/31159 are byte-identical to 31140/31152.

| Tag | Setting | 30 d from the 180-yr pickup |
| --- | --- | --- |
| (31140) | 2× viscosity, GM off — the reference adjoint | rms(`ADJtheta`) 2.3e-4 → 4.3e-4 over 30 d |
| `viscRef` | reference viscosity, GM off | 31152: the same curve (4.2e-4) |
| `viscRef_vort3` | + `selectVortScheme=3` | 31153: the same curve |
| `viscRef_ReMax2` | + `viscAhReMax=2.` | 31163: the same curve (4.2e-4), finite; the floor is differentiated (`AUTODIFF_DISABLE_REYNOLDS_SCALE` undefined) and costs nothing here |
| `visc2x_gmOn` | GM on in both sweeps | 31154: a transient burst at lead 15 d (rms 1.7e-3, max 0.35), damped again by lead 25 d |
| `viscRef_gmOn` | reference viscosity, GM on in both sweeps | 31155: **explodes** — rms 4e-3 at lead 10 d, 0.15 at 15 d, 1e4 at 20 d, 1e6 at 25 d |
| `visc2x_gmFwd`, `viscRef_gmFwd` | GM on in the forward sweep, off in the adjoint sweep (`useGMRediInAdMode=.FALSE.`) | 31156/31157: **blew up at both viscosities** (rms 1e30 by lead 25 d), but both ran the `-nocheckpoint` build, where the switch half-applies: the split `DO_OCEANIC_PHYS_BWD` replays the GM-on branch taped in the forward sweep and runs `GMREDI_CALC_TENSOR_B`, while the joint `GMREDI_XTRANSPORT_B` reads the flipped flag and skips the flux adjoint. They do not test the approximation; the 2026-09-11 rows below do. The switch half-applied because that build's list of 2026-09-02 split `do_oceanic_phys`; the list of 2026-09-12 keeps it checkpointed (`tools/tapenade_profiling/README.md`, section 4) |
| `visc2x_approxAdv`, `viscRef_approxAdv` | `useApproxAdvectionInAdMode=.TRUE.`, `ckpAll` build | 31158/31159: byte-identical to 31140/31152 (the switch is inert, see above) |
| `M7_lastHalfYr` | kappa member M7's namelist restarted at iteration 3241296, the monthly pickup its 5-yr adjoint 31046 wrote 183 d before its end: the same trajectory and cost window, so the last 183 d of that adjoint, which blew up 132 d before the end | 31166 (`ckpAll`, 183 d): `fc` and all 36 dumps **byte-identical to 31046** — the blow-up reproduced: rms(`ADJtheta`) 1.09e-4 at lead 110 d, 4.0e-4 at 125 d, 2.6e-2 at 140 d (max 5.8) |
| `M7_lastHalfYr_adv30` | the same with the unlimited DST3 scheme 30 for T and S in both sweeps | 31167: **no blow-up** — rms decays smoothly 1.36e-4 → 8.5e-5 at 170 d (max 3.7e-3); `fc` 0.5125 against 0.5102, a 0.45 % change of the forward |
| `M7_lastHalfYr_ReMax2` | the same with `viscAhReMax=2.` | 31168: the blow-up at the same lead, halved (1.1e-2 at 140 d); `fc` changes by 0.04 % |
| `M7_lastHalfYr_approxAdv` | the control's namelist (scheme 33 in the forward sweep) with a `data.autodiff` sibling setting `useApproxAdvectionInAdMode=.TRUE.`, run with `build_tapAdj_approxAdv.sh` / `submit_tapAdj_approxAdv.sh` (2026-09-10): scheme 30 in the adjoint sweep only | 31176 (`ckpAll`, 183 d, 1 h 24): **`fc` byte-identical to the control** (the forward trajectory is untouched) and **no blow-up** — rms(`ADJtheta`) 9.9e-5 at lead 125 d, 8.3e-5 at 175 d, within 1 % of 31167's curve; `adxx_theta`/`adxx_salt` correlate with 31167's at 0.999 (rms difference 4–5 %), `adxx_diffkr` at 0.991 (13 %) |
| `from180yrPk_viscRef_ReMax2_gmFwd` | the live 2026-09-10 namelist with GM in the forward sweep only: `data.pkg` `useGMRedi=.TRUE.`, the spin-up's `data.gmredi` (K=571, `ldd97`), the live `data.autodiff` (`useGMRediInAdMode=.FALSE.`); `approxAdv` build, from the REF_ReMax2 leg's year-180 pickup (31205, deleted 2026-09-12); 2026-09-11 | 31234 (30 d, daily dumps): stable, 12 min 44 like the GM-free control 31235; `fc` 0.32230 against 0.35800 without GM; fields within 2.4 % RMS of 31235 (correlation ≥ 0.9997). 31237 (5 yr, 14 h 28): stable; `fc` 0.329392 against 0.335016 (31206); fields 41–43 % RMS from 31206 (`adxx_theta` correlation 0.91, `adxx_diffkr` 0.94) |
| `from180yrPk_viscRef_ReMax2_gmOn` | the same with GM in both sweeps (a `data.autodiff` sibling with `useGMRediInAdMode=.TRUE.`) | 31236: `fc` bitwise equal to 31234's; **blows up** from one cell (k=7, 88 m, 39.5° S, western boundary) at lead 4 d, e-folding about 4 h, infinite by lead 25 d: GM's own adjoint, not the limiter |
| `REFp10_ReMax2_gmFwd`, `REFm10_ReMax2_gmFwd` | κ_v +10 % and −10 % with GM in the forward sweep; forward sweep only, cancelled once `fc` is printed | 31238/31239: dJ/dκ_v = −2.001e3 for the GM model (the one-sided differences agree to 0.02 %), against −2.738e3 for the GM-free model (31231/31232) |
| `thetaPatchFD_gmFwd`, `thetaPatchFD_gmOff` | forward sweeps from copies of the year-180 pickup with Theta raised or lowered in one box (deep North Atlantic 40–50° N below 1.5 km, ±0.016 K; tropics 0–10° N at 0.5–1.5 km, ±0.035 K; upper Southern Ocean 40–60° S above 0.5 km, ±0.5 K), written by `perturb_pickup.py` to scratch `analysis/gm_in_adjoint/perturbed_pickups/`; cancelled once `fc` is printed | GM model 31241–31246, GM-free model 31247–31252: the finite differences in the table below |

**Verdict.** The adjoint blow-ups of this setup are the adjoint of the DST3
flux limiter (scheme 33): bursts with 1–3-day e-folding seeded where the
tracer field is nearly uniform (the limiter's ratio Rjm/Rj is then wildly
sensitive), which viscosity only delays — the kappa members that blew up were
all 2× runs. The cure is the unlimited DST3 (`tempAdvScheme=saltAdvScheme=30`,
what ECCO uses for the same reason): it removes the M7 blow-up outright. The
stock adjoint-only form of the same cure, `useApproxAdvectionInAdMode`,
keeps the forward at 33 but is inert in the plain builds (the
`ALLOW_AUTODIFF_TAMC` guard in `gad_advection.F`) and, being a run-time
branch, can only act in a checkpoint-everything build (`gad_advection` and
`gad_calc_rhs` are in the `-nocheckpoint` list, where the taped forward
control flow keeps the limiter). **Built and tested 2026-09-10** as
`code_tap/variants/approxAdvection/` + `build_tapAdj_approxAdv.sh` (the guard
widened, and the same swap added to `gad_implicit_r.F` for the implicit
vertical advection, which the stock switch never covered): run 31176 above —
the forward stays scheme 33 to the last bit and the adjoint does not blow up.
So the two stable routes are scheme 30 in both sweeps (exact adjoint of a
smooth model, the live `input*/data`) and scheme 33 forward with scheme 30 in
the adjoint sweep (the approximate adjoint, ECCO's `useApproxAdvectionInAdMode`
practice, 1.5× slower because it must be a `ckpAll` build); which forward
scheme to run was a physics choice, see the setup README's "Scheme 30 or
scheme 33" — decided 2026-09-10 for the second route, the default pair from then on. What scheme 33 cannot have is a finite-difference-verifiable
adjoint at this viscosity: `grdchk_repair/` runs 31177–31179.

**Since 2026-09-12 every DINO adjoint build takes the second route.** The
widened guard is `mods_tapenade_hooks/gad_advection.F` (patch `0003` of the
upstream proposal) and the implicit-vertical swap `code_tap/gad_implicit_r.F`,
so the `approxAdv` build was merged into `ckpAll`, the default pair: 31263
against 31259 (5 d, the live namelist) is EQUIVALENT. The `-nocheckpoint` list
of that day keeps the routines recorded before the switch checkpointed and
gives the same adjoint 1.41× faster (31276 against 31269, 30 d,
`from180yrPk_viscRef_ReMax2_gmFwd`). The submit body refuses an adjoint
namelist without the switches its settings need, so the rows with GM/Redi in
both sweeps (`*_gmOn`) run only when the exact adjoint is asked for:

```bash
IMPACTS_ALLOW_EXACT_ADJOINT=1 IMPACTS_TEST_CASE=stability_study/from180yrPk_viscRef_ReMax2_gmOn \
IMPACTS_DURATION_DAYS=30 ../../../tools/submit.sh scripts/submit_tapAdj.sh
```

A row without its own `data.pkg` or `data.autodiff` stages the live file (GM/Redi
in the forward sweep since 2026-09-11; scheme 30 in the adjoint sweep of every
build since 2026-09-12). The rows for which that changed the configuration were
removed on 2026-09-12 (see the top of this README). Of the tags left, every
2026-09-11 row carries the `data.pkg` it needs, and `from180yrPk_viscRef_ReMax2`,
which carries none, gives the configuration of its 2026-09-12 runs 31279 and
31282 but not of 31163 (2026-09-09, GM-free and exact).

The 2026-09-11 rows started from the year-180 pickup of the REF_ReMax2 forward
leg 31205, which was deleted on 2026-09-12 with the κ_v ensembles (provenance
in `logs/deleted_run_records/`); their own runs 31234–31239 and 31241–31246 are
still on scratch. Repeating the runs of `from180yrPk_viscRef_ReMax2_gmFwd`,
`…_gmOn` or `REFp10/REFm10_ReMax2_gmFwd` first reruns that leg
(`input/variants/kappa_v_ensemble/data_REF_ReMax2`, 10 yr from the 2× spin-up
30983's year-170 pickup) and names its run directory in
`IMPACTS_PICKUP_RUN_DIR`. `thetaPatchFD_gmFwd` reads the perturbed copies of
31205's pickup, which are still on scratch under
`analysis/gm_in_adjoint/perturbed_pickups/`.

**GM/Redi in the forward sweep only (2026-09-11).** Adjoint minus finite
difference, in % of the finite difference (`fd_summary.py` in
`analyses/DINO_1deg/adjoint/gm_in_adjoint/`; 31206, 31231/31232 and
31247–31252 were deleted on 2026-09-12, so the script no longer reruns and its
output `fd_summary.md` in scratch `analysis/gm_in_adjoint/` is the record):

| Check | GM model | GM-free model | 31237, GM in the forward sweep (vs GM / vs GM-free) | 31206, production (vs GM / vs GM-free) |
| --- | --- | --- | --- | --- |
| dJ/dκ_v | −2.001e3 | −2.738e3 | −2.451e3: +22 % / −10 % | −3.310e3: +65 % / +21 % |
| θ, deep North Atlantic | −5.580e-3 | −5.210e-3 | −4.426e-3: −21 % / −15 % | −5.096e-3: −9 % / −2 % |
| θ, tropics | +4.837e-3 | +5.003e-3 | +5.031e-3: +4 % / +1 % | +5.070e-3: +5 % / +1 % |
| θ, upper Southern Ocean | +2.583e-3 | +3.988e-3 | +3.755e-3: +45 % / −6 % | +3.676e-3: +42 % / −8 % |

GM in the forward sweep gives the GM model's trajectory and cost and a much
better κ_v gradient, but its temperature sensitivities still follow the GM-free
model (within 1–15 % of its differences), consistent with an adjoint sweep that
carries no GM linearisation, which cannot be added (31236). **Adopted for production on
2026-09-11**: the live `input_tap/` now runs this configuration (runs named
`_gmFwd`), and `../baseline/data_from180yrPk_viscRef_ReMax2_gmOff` keeps the
GM-free one.

The `M7_*` restarts started from the monthly pickup 3241296 that member M7's
adjoint 31046 wrote (`IMPACTS_PICKUP_RUN_DIR` at that run,
`IMPACTS_PICKUP_ITER=3241296`). Their variants were removed on 2026-09-12 (git
history has them), and 31046 and the restarts were deleted later the same day
(provenance in `logs/deleted_run_records/`).

## Can GM/Redi stay in the reverse sweep? (2026-12-01)

The adjoint of GM/Redi under the production taper (`ldd97`) blows up within days of lead (31155, 31236), so the
production adjoint keeps GM/Redi in the forward sweep only. MITgcm provides a taper meant for a stable adjoint,
`stableGmAdjTap` (slopes rescaled above 0.002, no taper), behind the compile flag `GMREDI_WITH_STABLE_ADJOINT`;
the build `build_tapAdj_gmStable` carries it (`code_tap/variants/gmStableAdjoint/`). These tags test it from the
reference member's year-330 state, the state of the heat-transport adjoints:

| Tag | Sweeps with GM/Redi | Taper | Slopes in the reverse sweep |
| --- | --- | --- | --- |
| `REF_from330yrPk_gmOn` | both | `ldd97` | differentiated (the control: the configuration that blew up in 2026-09) |
| `REF_from330yrPk_gmOn_frozenSlope` | both | `ldd97` | adjoints zeroed: the tensor of the forward sweep acts in the reverse sweep |
| `REF_from330yrPk_gmOn_stableTap` | both | `stableGmAdjTap` | adjoints zeroed (MITgcm's stable adjoint as designed) |
| `REF_from330yrPk_gmOn_stableTap_fullSlope` | both | `stableGmAdjTap` | differentiated |
| `REF_from330yrPk_gmOn_adStableTap` | both | `ldd97` forward, `stableGmAdjTap` in the reverse sweep only (`stableTaperInAd`) | differentiated |
| `REF_from330yrPk_gmFwd_stableTap` | forward only | `stableGmAdjTap` | GM/Redi is not in the reverse sweep |

All run in the `gmStable` build. Under `GMREDI_WITH_STABLE_ADJOINT` the model also zeroes the adjoints of the density
gradients that the slopes are computed from (`ZERO_ADJ_LOC` in `do_oceanic_phys.F`: "cuts adjoint dependency from
slope to state"); the build's `zero_adj_tap.F` supplies that routine's Tapenade adjoint and reads the optional
`data.gmstable` each `gmOn` tag carries (`zeroSlopeAdjoint`), so that zeroing and taper can be tested separately.

The `gmOn` tags carry a `data.autodiff` with `useGMRediInAdMode = .TRUE.` and are submitted with
`IMPACTS_ALLOW_EXACT_ADJOINT=1`; the `stableTap` tags carry a `data.gmredi` with the taper. The taper is one
setting for both sweeps, so a `stableTap` run's forward model is not the model the legs were spun up with.

**Results (2026-12-01; heat cost at 43 N, no bolus term unless said).**

| Tag | 30 days | 1 year | Forward model |
| --- | --- | --- | --- |
| `gmOn` | blows up at 20–25 d of lead (32388) | – | production |
| `gmOn_frozenSlope` | stable (32389; 9–10 % from the production adjoint) | stable (32395) | production (`fc` identical) |
| `gmOn_stableTap` | stable (32390) | – | changed |
| `gmOn_stableTap_fullSlope` | stable (32391; with the bolus cost 32394) | stable (32396; with the bolus cost 32397) | changed: `fc` 0.0201 against 0.0224 PW after a year |
| `gmOn_adStableTap` | stable (32398; with the bolus cost 32399), within 2 % of finite differences for the cost with the bolus term | **blows up at 90–115 d of lead** from surface cells on the northern wall (32420, 32421, cancelled once seen) | production (`fc` identical) |

Finite differences at 30 days: jobs 32400–32419 (`fd_checks/REFp10`, `REFm10` and `thetaPatchFD` from year 330 with
`IMPACTS_COST_BOLUS` 0 and 1). The numbers, the job map and the outputs of the comparison scripts are under
`analysis/gm_in_adjoint/reverse_sweep_test_20261201/` on scratch; `CLAUDE.md` has the summary and the decision (a
cost differentiated through the bolus term is not pursued).

