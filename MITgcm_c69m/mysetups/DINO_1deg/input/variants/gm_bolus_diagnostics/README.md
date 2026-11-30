# `gm_bolus_diagnostics/` — what the eddy parameterisation carries across a latitude

One question, one run per member (the `data.diagnostics` sibling is the same file under each tag, because a variant stages the siblings of its own tag). The cost of the heat-transport adjoints is the transport by the Eulerian velocity,
`rho cp v theta` summed over a row. The forward model also runs GM/Redi (`GM_background_K = 571`, `ldd97`), whose
eddy-induced (bolus) velocity `v*` moves heat across the same row; the advisor asked on 2026-11-19 for the cost to
become `theta (v + v*)` and for the overturning streamfunction to include the bolus transport. Before the cost is
changed, this group measures how much is at stake: the bolus streamfunction and its heat transport at every row,
offline, from the model's own tensor.

| Tag | What it is |
| --- | --- |
| `REF_ReMax2_from330yrPk_gmDiag` | the reference member, five years from its year-330 pickup (run 31982): the window of the heat-transport adjoints |
| `M<k>_ReMax2_from330yrPk_gmDiag`, k = 1..7 | the seven members the same way, each from its own year-330 pickup (runs 31983-31989) |

The namelist is `kappa_v_ensemble/data_REF_ReMax2_from280yrPk` with `nIter0=5797440`; the `data.diagnostics` sibling
is the live file plus two monthly-mean streams:

- `gmDiag`: `GM_Kwx`, `GM_Kwy`, `GM_Kwz`, `GM_Kvy`. The model uses the skew-flux form with the isopycnal diffusivity
  equal to the thickness diffusivity, so `K_32 = 2 K S_y` times the taper, and `GM_Kwy / 2` is the bolus
  streamfunction (m2/s) at the tracer column on the upper interface of each level. `v* = (psi(k+1) - psi(k)) / drF`
  after averaging to the southern face. `GM_PsiY` exists as a diagnostic but is filled only in the advective form.
- `heatDiag`: `ADVy_TH`, `DFyE_TH` (the meridional advective and diffusive heat fluxes the model applies; the second
  holds the horizontal part of GM/Redi and `diffKhT`), `VVELTH` and `VVELMASS`.

Submit from the setup directory:

```bash
IMPACTS_TEST_CASE=gm_bolus_diagnostics/REF_ReMax2_from330yrPk_gmDiag IMPACTS_DURATION_DAYS=1830 \
IMPACTS_PICKUP_RUN_DIR=<run 31982's directory> IMPACTS_PICKUP_ITER=5797440 \
  ../../../tools/submit.sh scripts/submit_frd.sh
```

`analyses/DINO_1deg/adjoint/kappa_v_ensemble_gmFwd/bolus_transport.py` reads the run.
