# `gmStableAdjoint/` — GM/Redi with the taper MITgcm provides for a stable adjoint

Two files. `GMREDI_OPTIONS.h`: the setup's own (`code_tap/GMREDI_OPTIONS.h`) with
`GMREDI_WITH_STABLE_ADJOINT` defined. That flag compiles one more taper scheme into
`pkg/gmredi/gmredi_slope_limit.F`, selected at run time by
`GM_taper_scheme = 'stableGmAdjTap'` in `data.gmredi`: the isopycnal slope vector is
rescaled wherever its magnitude exceeds 0.002 and no taper is applied, "reducing non
linearity" of the tensor (the tree's comment). Without the flag that setting stops
the model.

Why it exists (2026-12-01). The adjoint of GM/Redi under the production taper
(`ldd97`) blows up within days of lead (runs 31155 and 31236 of 2026-09), so every
DINO adjoint keeps GM/Redi in the forward sweep only (`useGMRediInAdMode=.FALSE.`).
With the GM bolus velocity entering the cost (`cost_atl_bolus`), that approximation
leaves the dependence of the bolus velocity on the density field undifferentiated.
This build tests whether the stable taper lets GM/Redi stay in the reverse sweep.

Built by `scripts/build_tapAdj_gmStable.sh` into `build_tapAdj_gmStable/`
(`run_token=tapAdj_ckpAll_gmStable`), submitted with
`scripts/submit_tapAdj_gmStable.sh`; the namelists are
`input_tap/variants/stability_study/REF_from330yrPk_*`. The flag changes nothing
unless `data.gmredi` selects the scheme: with `ldd97` this build computes what the
default build computes.

`zero_adj_tap.F` (new file): `ZERO_ADJ_LOC_B`, the Tapenade adjoint of the tree's
`ZERO_ADJ_LOC`. Under the flag `do_oceanic_phys.F` calls that routine on the density
gradients the slopes are computed from; its adjoint zeroes their adjoints, which cuts
the dependence of the slopes on the state in the reverse sweep. The tree has the TAF
adjoint only (`pkg/autodiff/adzero_adj.F`), so without this file the build does not
link. An optional `data.gmstable` in the run directory (`zeroSlopeAdjoint = .FALSE.`)
keeps the adjoints, for the test of whether the slopes can be differentiated.
