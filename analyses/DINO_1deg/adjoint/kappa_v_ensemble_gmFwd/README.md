# `kappa_v_ensemble_gmFwd/` — the κ_v ensemble and the 5-year adjoint under the current configuration

**Third generation since 2026-11-11: the full-column heat transport from the year-330 states.** After the leg extension (`leg_convergence.py`; six members settled at year 330, the 32× member's volume transport still rising with its deep ocean, the 0.25× member's still easing down, both documented) the campaign was rerun with the cost decided with the advisor on 2026-11-03, the meridional heat transport over the whole column, at eight northern rows 5–7° apart (`submit_heat_campaign.sh`, campaigns `kappa_v_heat_sec{20N,26N,32N,38N,43N,48N,54N,60N}`, jobs 31990–32201; `campaign.py` entries with `units='PW'`, `niter0=5797440`, `legs_from='kappa_v_legs_extension'`). All 212 jobs ended on 2026-11-13 without a failure; each row was filed and analysed with the chain of `run_analysis.sh` as it finished, and `compare_sections.py` drew the eight-row comparison into `analysis/cost_sections_heat/`. The adaptations the heat cost needed (2026-11-12/13): `jproxy(v, g, th)` takes the temperature field; the noise floor of a PW campaign is the deseasonalised monthly std (`campaign.noise_sigma`); a finite-difference check counts as resolved by its one-sided spread alone; `make_films.py` keeps its split level at 848 m for a full-column cost; `compare_sections.py` has a colour per row. The 43 N row carries two κ_v lobe checks (`fd_checks/data_diffkrBox{,South}FD*_from330yrPk`, jobs 32202–32205): the uniform κ_v check of the heat cost is a cancellation of two lobes at 38–43 N, and the lobes themselves are predicted to 0.2 % (north) and −27 % (south). The notes' Section 8 (impacts-docs) has the results.

**Tropical and southern rows since 2026-11-30.** The advisor asked on 2026-11-19 for rows in the tropics and in the southern hemisphere before the surrogate is trained. Five campaigns in the same design from the same year-330 states: `kappa_v_heat_sec10N` (row 110), `_sec10S` (90), `_sec20S` (80), `_sec25S` (74, compared with the Sverdrup campaign of that row) and `_sec30S` (69); jobs 32237–32366: the five reference adjoints 32237–32241 first, then per row seven members and the standard eighteen sweeps, 32242–32266 for 10 N, 32267–32291 for 10 S, 32292–32316 for 20 S, 32317–32341 for 25 S and 32342–32366 for 30 S. `submit_heat_campaign.sh` gained `STAGE=reference` and `STAGE=rest` so that the five reference adjoints could be put at the head of the queue; `HEAT_SECTIONS` in `campaign.py` now lists thirteen rows south to north, which `compare_sections.py` and `build_explorer.py --merge` follow (thirteen rows no longer fit one published explorer page: split by hemisphere). Rows south of 30 S cross the Deacon cell and wait for the GM bolus velocity in the cost.

**Four campaigns, one suite (two since 2026-10-13, four since 2026-10-20), one per cost section.** Every
script here reads `CAMPAIGN_NAME` from the environment: `kappa_v_ensemble_gmFwd` is the September
campaign described below, with the cost section at 26 N (`jsec=127`, upper 982 m);
`kappa_v_ensemble_gmFwd_sec43N`, **the default**, is its rerun with the section moved to the
overturning maximum — `jsec=148` (row centre 43.21 N), upper 848 m (`kmaxdepth=24`) — after the
advisor pointed out on the deck's overturning slide that the cell is cored near 43 N, not 26 N;
`kappa_v_ensemble_gmFwd_sec60N` (`jsec=175`, row centre 59.77 N, upper 982 m: subpolar, the OSNAP
latitudes) and `kappa_v_ensemble_gmFwd_sec25S` (`jsec=74`, row centre 25.15 S, upper 848 m: north of
the Deacon cell) are the two sections the advisor asked for on 2026-10-15, to give the surrogate a
more diverse set of sensitivity fields and to see how the patterns change with latitude; the setup
README says how each row and depth was chosen. Since 2026-10-20 the section is a `data.cost` setting
(`cost_atl_jsec`, `cost_atl_kmaxdepth`), which `submit_campaign.sh` passes through `IMPACTS_COST_JSEC` /
`IMPACTS_COST_KMAXDEPTH`, so the last two campaigns ran from one build (jobs 31621–31646 and 31647–31672, submitted 2026-10-20) and their run
directories end in `_sec60N` / `_sec25S`. All four differentiate the same eight states (the legs below), so whatever
differs between them is the cost section; **`compare_sections.py` compares them** (its figures, table
and four-panel film go to `analysis/cost_sections/`).

**The second generation (2026-11-01).** On 29 October 2026 `code_tap/cost_atlantic_heat.F` was rewritten (merged on
2026-10-31): J is the row transport in Sverdrups, each tile's sum added without the tree's per-tile wet-count
normalisation, so every `fc` is 15 to 25 times the first generation's, depending on the row, and the middle third is no longer
weighted 6 % less. All four sections were rerun on 2026-11-01, at one interface, 848 m (a decision of that morning; the
first submission of 26 N and 60 N at 982 m, jobs 31748–31773 and 31800–31829, was cancelled and deleted, records in
`logs/deleted_run_records/`): `kappa_v_ensemble_gmFwd_sec43N_Sv` (31774–31799), `_sec25S_Sv` (31830–31859),
`_sec26N_Sv848` (31885–31910) and `_sec60N_Sv848` (31911–31940), on the same legs, pickups and forcing files, with the
targeted Theta boxes of 60 N and 25 S in the chain, and the 2026-10-28 follow-ups as 31860–31884
(`kappa_v_operator_vs_state_Sv/`, `cost_section_sweep_Sv/`). `campaign.py` carries both
generations (`COST_SECTION[...]['units']`, `UNITS`, `OLD_CAMPAIGN`, a generation-aware `SECTION_ORDER` and `CROSS_DIR`,
`jproxy` in each form); a second-generation campaign's `PREV_GMFWD_5YR_JOB` is the first generation's reference
adjoint, so the suite's member metrics and `ref_vs_previous` compare the generations, and `validate_generations.py`
does so section by section (`analysis/cost_sections_Sv/validation_vs_tile/`; at 26 N and 60 N that comparison carries
the change of units and of depth together, at 43 N and 25 S the units alone). The first generation's runs and products stay on scratch
under their old names as the record; the deck and the notes report the second generation.

**What the four sections give in the second generation (2026-11-02; `analysis/cost_sections_Sv/stats/sections_table.csv`,
the cost in Sverdrups, 848 m at every section).** J at the reference is 7.44, 5.11, 5.87 and 1.62 Sv (43 N, 26 N, 60 N,
25 S), 54 (25 S) to 605 (26 N) times its monthly noise. Its dependence on κ_v keeps the first generation's shapes: a U with its minimum
at 4× at 43 N (0.66 of the reference) and at 2× at 26 N (0.85), a local maximum at the reference at 60 N (0.81 at
0.25×, 0.87 at 4×, 1.49 at 32×), a rise to 1.28× at 8× at 25 S. dJ/dκ_v at the reference is −1.23e5, −2.9e4, +1.45e4
and +1.94e4 per m² s⁻¹, against finite differences +14 %, +35 %, no signal (the ±10 % response is 0.6 σ at 60 N) and
−9 % (below twice the 25 S noise). The 60 N reference gradient changed sign with the interface: to 982 m it was −301 in
the old units. The 43 N and 60 N temperature sensitivities lose 83–90 % of their RMS within a year, the 26 N and 25 S
ones keep about twice as much at five years, while 43 N and 60 N accumulate twice the κ_v sensitivity. The northern
patterns correlate 0.23–0.39 (five-year temperature field; the κ_v gradient 0.71 between 26 N and 43 N, 0.15–0.17 to
60 N), and 25 S correlates with none of them (|r| ≤ 0.07). The member-vs-reference correlation of the one-year
temperature field is 0.85–0.99 at 25 S, 0.54–0.92 at 26 N and 43 N, 0.17–0.80 at 60 N, and the 60 N κ_v gradient
falls to |r| ≤ 0.05 from 2× up. The surface-flux gradients fail the finite-difference check at every section as
before. `validate_generations.py` says what moved between the generations; the paragraph below is the first
generation's record.

**What the four sections gave (2026-10-21; `analysis/cost_sections/stats/sections_table.csv`).** The cost's
dependence on κ_v changes shape and sign with latitude: a U with its minimum at 2–4× at 26 N and 43 N, a
maximum at the reference at 60 N (0.84 at 0.25×, 0.72 at 8×), a rise to 1.44× at 8× at 25 S; dJ/dκ_v at the
reference −2226, −7844, −301 and +1201 per m² s⁻¹ (26 N, 43 N, 60 N, 25 S), against finite differences
+21 %, +12 %, no signal (the ±10 % response is half the 60 N cost's noise, σ 1.8e-3) and −10 %. The
amplitudes stay within a factor of 2–3 of each other; the 43 N and 60 N temperature sensitivities lose 90 %
of their RMS within a year, the 26 N and 25 S ones keep two to three times as much at five, while 43 N and
60 N accumulate twice the κ_v sensitivity. The three northern patterns share the equatorial band and the
subtropical Rossby crests but correlate only 0.25–0.38 (five-year temperature field; the κ_v gradient 0.70
between 26 N and 43 N, 0.17 to 60 N), and the 25 S sensitivity, the southern mirror image, correlates with
none of them (|r| ≤ 0.08). How much κ_v changes a pattern depends on the section: the member-vs-reference
correlation of the one-year temperature field is 0.84–0.99 at 25 S, 0.55–0.93 at 26 N and 43 N, 0.25–0.78
at 60 N, and the 60 N κ_v gradient collapses to |r| ≤ 0.1 from 2× up. The surface-flux gradients fail the
finite-difference check at every section in the same way (the freshwater one about ten times too large). `overturning_maximum.py` makes and records that computation
(`stats/overturning_maximum.json`: the same row and interface in every decade of the spin-up 31203,
in the reference leg and in the 2026-09 adjoint's window). The rerun reuses the eight 10-year legs
31366–31373, the perturbed pickups and the forcing files of the September campaign (they belong to
the state, not to the section) and resubmits only the eight 5-year adjoints and the sixteen
finite-difference sweeps: `submit_campaign.sh` in its reuse mode (`CAMPAIGN_LEGS_FROM`, the default),
which copies the leg rows into the new `job_map.tsv` and refuses an executable whose `build_info.txt`
does not carry the campaign's `cost_section_jsec`. Jobs of 2026-10-13: reference adjoint 31553, members
M1–M7 31554–31560, κ_v ±10 % 31561/31562, forcing 31563–31570 (`fu`, `fv`, `qnet`, `empmr`; + then −),
Theta boxes 31571–31576 (deepN, midTrop, soUpper; + then −); runs filed under
`runs/adjoint/kappa_v_ensemble_gmFwd_sec43N/`, products under `analysis/kappa_v_ensemble_gmFwd_sec43N/`.
`campaign.COST_SECTION` holds what differs between the two (`JSEC`, `KMAX`, the section's name, the
overturning-index column, whether an earlier adjoint of the same cost exists), and the 26 N products
stay readable with `CAMPAIGN_NAME=kappa_v_ensemble_gmFwd`.

The vertical-diffusivity ensemble and the 5-year production adjoint rerun on 2026-09-13 with the setup
the 2026-09-12 cleanup left on `main`, with finite-difference checks of the adjoint gradients, and the
analysis of both for the neural-network surrogate (does κ_v have to be a surrogate input, and which
control gradients can be trusted as targets). Scripts, no notebook; products, figures and animations
go to scratch `analysis/kappa_v_ensemble_gmFwd/`.

**Status (2026-09-15): finished.** Every run completed and was filed, and `run_analysis.sh` (job 31413) produced the products, figures and animations. The runs and their products were moved back to `/scratch2` on 2026-09-15, where `job_map.tsv` is. The campaign's own spin-up, 31329 with its rerun last 61 days 31365, was deleted on 2026-09-16: every output file of both was byte-identical to the production spin-up 31203's first 170 years (`logs/deleted_run_records/spinup_170yr_viscRef_ReMax2__deletion_evidence.txt`). `campaign.py` names 31203 as the spin-up, `forward_state.py spinup` stops at year 170 so the recorded noise floor reproduces, and `job_map.tsv` keeps both rows as the record of what ran. The page is published at
https://claude.ai/artifact/XRXUEA839efXys3dNTn5KF (private until shared); rebuild it with `python3 build_page.py` and republish `page/`.

**Follow-up runs of 2026-10-28/29**, made to answer the questions of the meeting of 28 October and filed under
their own campaigns on scratch, each with a `README.md`, `job_map.tsv`, the result tables and figures; the scripts
that made them are `followup_20261028/` here (its README has the table of questions, runs and products):
`runs/adjoint/kappa_v_operator_vs_state/`
(31709–31716: the reference and 32× states each with its own and the other's κ_v in the adjoint, 30 d and 1 yr; the
amplitude of the sensitivity follows the state, with diffusion of the adjoint field a second factor of 0.69 by one
year), `runs/adjoint/cost_section_sweep/` (31721–31734: fourteen 1-yr adjoints with the cost every ~5° from 30 S to
60 N; the pattern decorrelates below 0.5 beyond 14–20° in the subtropics, 8–11° at 30–40 N and 5° from 43 N north; and
31720, the 8× member with the cost at its own maximum at 69 N, whose fields are uncorrelated with its 43 N ones),
`analysis/cost_sections/baselines/` (interpolation baselines on the 32 adjoints: 0.95–0.98 along κ_v, 0.07–0.68 across
sections) and, in the 43 N campaign, 31717/31718, the localised κ_v check (`input_tap/variants/fd_checks/README.md`).
The write-up is the meeting review page, https://claude.ai/artifact/CZGptTdunuHuRgTYNQhAzD.

## Scripts, in the order they are used

| Script | What it does |
| --- | --- |
| `submit_campaign.sh` | Submits the campaign as one dependency chain with `SCRATCH_ROOT=/scratch/$USER` (or, with `CAMPAIGN_SPINUP_JOB`/`CAMPAIGN_SPINUP_DIR`, from an existing run holding the year-170 pickup): the 170-year spin-up, the eight 10-year legs, the reference and seven member 5-year adjoints, the finite-difference forward sweeps, and the job that writes the perturbed pickups; writes `job_map.tsv` |
| `submit_heat_campaign.sh` | **The heat-transport generation** (2026-11-11): submits one campaign `kappa_v_heat_sec<lat>` of the third generation, the eight 5-yr adjoints and the finite-difference sweeps of one row, from the year-330 states of the extended legs (`analysis/kappa_v_legs_extension/`, chunk 3 runs 31982–31989) with `IMPACTS_COST_QUANTITY=heat`, `IMPACTS_COST_KMAXDEPTH=36` and the row's `IMPACTS_COST_JSEC`; the `*_from330yrPk` namelists; the Theta pickups perturbed from the reference's year-330 pickup (`analysis/kappa_v_legs_extension/perturbed_pickups/`), the forcing files of the first generation; starts `watch_campaign.sh` detached. Eight rows 5–7° apart, 20 N to 60 N (rows 120, 127, 134, 141, 148, 155, 164, 175), submitted 2026-11-11 as jobs 31990–32201 |
| `watch_campaign.sh` | Reports job state changes and cancels each finite-difference sweep once the model has printed its cost (writes `fd_fc_lines.tsv`) |
| `campaign.py` | Run registry (from `job_map.tsv`), grid and MDS readers, the cost proxy, metrics and figure style |
| `forward_state.py` | `spinup`: the cost proxy's internal variability from the spin-up's monthly `dynDiag`; `legs`: indices of the eight legs and, once `/scratch2` is readable, the comparison with 31203 |
| `adjoint_products.py` | Run verification, RMS by lead, member-against-reference metrics, fields at selected leads, control gradients, cost and gradient tables, the decomposition of each member's ΔJ, the finite-difference table, and the structure of the ∂J/∂κ_v target |
| `make_figures.py` | Figures (PNG) and two animations (GIF), each frame normalised to itself to show the pattern. `ref_ADJtheta_depth_lead_wide` (2026-09-16) draws the nine temperature-sensitivity maps of `ref_ADJtheta_depth_lead` in one row, grouped by lead, for the 16:9 deck `leg_drift` (2026-11-02) shows whether the legs have settled when the adjoints start: volume-mean temperature and the cost J over years 150-180 (12-month running means) and their trends over each leg's last three years against κ_v, with the numbers in `stats/leg_drift.csv` and the reference's own three-year trends in `stats/leg_drift_reference.json` |
| `leg_convergence.py` | **The stopping rule of the leg extension** (2026-11-10): from the monthly `dynDiag` of the spin-up, the eight legs and every extension chunk listed in `analysis/kappa_v_legs_extension/job_map.tsv` (runs 31966–31973 for years 180–230, 31974–31981 for years 230–280, 31982–31989 for years 280–330), the volume-mean temperature, the mean temperature above 500 m, the transport the previous cost measured and the full-column heat transport across the four sections, month by month, cached per run; then the trend of each over the member's last five years against the spin-up's own five-year trends over years 150–200, and the verdict: a member has settled when the heat transport across 43 N, the volume transport and the upper-500 m temperature each drift by less than three times the reference's own drift (`--window`, `--factor`). Writes `stats/leg_convergence.csv`, `stats/leg_convergence_reference.json` and `figures/leg_convergence.png` under `analysis/kappa_v_legs_extension/`, and compares the reference's extension with the spin-up's own years 180–200. Run after each chunk; the adjoints of the heat-transport campaign start when it reports every member settled, or the unconverged ones are documented or dropped |
| `make_films.py` | **Films of every `ADJ*` dump** (2026-09-16), each written twice: a multi-page PDF, one page per frame, which the beamer deck plays with the `animate` package, and a GIF. `profiles` measures the per-level RMS of every 3-D dump and draws `figures/adj_level_choice.png`; `reference` films all twelve dumps of run 31374; `members` films `ADJtheta` and `ADJdiffkr` for all eight members plus the two eight-panel films. One fixed colour scale per film, so growth and decay are visible — the opposite convention from `make_figures.py`'s GIFs. `--deck <dir>` drops the deck's copies into the slide deck's `figures/` — the six in `DECK_FILMS` and the two eight-panel films (all twelve reference films until 2026-09-16). Writes `animations/films_index.tsv` |
| `adjoint_waves.py` | **Adjoint Kelvin and Rossby waves** (2026-09-16), measured in `ADJtheta` at the upper level of the deck's temperature film (791 m for the 43 N campaign, 915 m for the 26 N one; `make_films.levels_of`) for all eight adjoints: `slices` caches the level at every dump (`cache/adjtheta_<level>m_<run>.npy`), `measure` writes arrival leads along the eastern wall, the equator and the western wall, the interior crossing speeds and, for comparison, the first-mode speed c₁ of each leg's stratification and the long Rossby speed βc₁²/f² (`stats/adjoint_waves.json`), `plot` draws `figures/adjoint_waves.png`. See below |
| `build_explorer.py`, `explorer_template.html` | **The interactive depth-level explorer** (2026-09-16): one page with a variable selector, a depth slider over all 36 levels plus the column sum, a time slider that plays, and a choice of colour scaling, for the reference adjoint's twelve dumps and for `ADJtheta`/`ADJdiffkr` across all eight members. Since 2026-10-13 it opens on what the deck's films show — the eight-member view on the column sum with the film's one scale for all members and frames, the reference view on the film's upper level with the film's scale — and the manifest carries, per variable, one scale per level (`lscale`, the film convention applied to any level) and the deck film's own scale (`deck_film`, read from `animations/films_index.tsv`, so build the films first). Build output in `explorer/` (ignored by git; the copy that matters is the one on scratch) |
| `overturning_maximum.py` | **Where the cell peaks** (2026-10-13): the maximum of the depth-space overturning streamfunction north of 20 N and below 300 m, from the monthly `dynDiag` of the spin-up, the reference leg, the adjoint window and each member's last year; writes `stats/overturning_maximum.json`. The row and interface it reports are the cost section's `jsec` and `kmaxdepth` since that day |
| `compare_sections.py` | **The four sections compared** (2026-10-20): `table` writes `stats/sections_table.csv` and `sections_summary.json` under `analysis/cost_sections/` (geometry and the spin-up's psi at each section, J, noise floor, dJ/dκ_v and its finite-difference error, the amplitude of the temperature sensitivity at 30 d / 1 yr / 5 yr, each member's pattern correlation with its reference, and the pattern correlations between the sections' reference adjoints); `figures` draws the sections on the overturning, J and dJ/dκ_v against κ_v per section, amplitude against lead, the 791 m and column-sum temperature-sensitivity maps and the control gradients per section (each map on its own scale, amplitude printed), the correlation matrices, the κ_v dependence per section and the finite-difference checks per section; `film` writes `animations/film_sections_theta.pdf/.gif`, the column sum of the temperature sensitivity of the four reference adjoints side by side (`--deck` copies it into the deck). Reads every campaign in `campaign.SECTION_ORDER` whose products exist, so it runs at any stage |
| `compare_sections.py corr` and the per-lead figures | **The rows compared lead for lead** (2026-11-30, asked for at the review of 2026-11-19): `table` now also correlates every dumped sensitivity (temperature, salinity, κ_v, both stresses, heat and freshwater flux) between the rows' reference adjoints at each cached lead; `corr` does only that, over every campaign whose *reference* adjoint has finished (it caches `fields_REF.npz` / `adxx_REF.npz` for a campaign whose own chain has not run), into `stats/sections_corr_reference.json`, so rows added to a generation are compared before their members end. Figures: `sections_pattern_corr_leads` (variables down, 30 d / 1 yr / 5 yr across, the diagonal left blank, a scale symmetric about zero; `_slide` is the cut of four variables with the leads as rows) and `sections_corr_vs_separation` (the same correlations against the distance between the two rows). The map grids take every row whose reference adjoint is in, and beyond eight rows are also written in two parts (`_south`: rows south of 15 N; `_north`). |
| `bolus_transport.py` | **What the GM bolus velocity carries across each row** (2026-11-30; the advisor asked on 2026-11-19 for θ·(v + v*) in the cost and the bolus transport in the streamfunction). Reads the eight `gm_bolus_diagnostics` forward runs (jobs 32368–32375: five years from each member's year-330 state with `GM_Kwy`, `ADVy_TH`, `DFyE_TH`, `VVELTH` written monthly; filed under `runs/forward/gm_bolus_diagnostics/`). The model uses the skew-flux form with equal diffusivities, so `GM_Kwy / 2` is the bolus streamfunction; averaged to the row's face it gives v*, the bolus overturning and ρ cp Σ θ v*. `table` writes `analysis/gm_bolus_transport/stats/bolus_by_row.csv` (thirteen rows × eight members × two windows), `bolus_by_latitude.csv` and the fields; `figures` draws the Eulerian, bolus and residual overturning, the heat transport against latitude with the rows' shares, and the cost against κ_v with and without the bolus part. The final month's Eulerian transport reproduces the adjoints' `fc` (83 pairs within 1e-4 PW). Result: at most 0.026 PW at the rows north of 30 S (70 % of the Eulerian part at 43 N in the reference, where that part is 0.029 PW; under 4 % from 25 S to 26 N), nearly the same in every member; a fifth to a third of the Eulerian transport in the southern channel; bolus cells of 1.3 Sv at 44 N and −2.8 Sv at 48 S. The cost itself is unchanged. |
| `bolus_cost_check.py` | **The check of `cost_atl_bolus`** (2026-12-01): `bolus_cost_check.py <run with the option off> <run with it on>` recomputes the cost of two short adjoint runs of `toolchain_validation/REF_ReMax2_gmFwd_approxAdv_from330yrPk_gmDiag5d` from the second run's own 5-day diagnostics, and compares `fc(off)` with the Eulerian transport and `fc(on) − fc(off)` with the bolus transport (heat or volume, any row and depth); writes `bolus_cost_check.txt` into the second run. Runs 32377–32382: ratios 0.9996–1.0000. |
| `diffkr_field.py` | **The κ_v control at the reference** (2026-11-02): the array `diffKr(i,j,k)` the adjoint differentiates, rebuilt from the reference adjoint's own `data`, `xx_diffkr` and `maskCtrlC` and checked (one value for both tracers, a zero perturbation, the control mask equal to the wet mask). Drawn in 3-D (the western half of the basin as a block cut along 26 W), in 2-D (the surface and the deepest wet level, the section at the cost row, the profile) and both on one page (`diffkr_field.png`), which `--notes <dir>` copies into the notes for their Section 4.1; all three go to `analysis/<campaign>/figures/`. The field is uniform by construction, 1.2e-5 m²/s in all 332 274 wet cells; the convective `ivdc_kappa` and the vertical GM/Redi term are added to it in `calc_3d_diffusivity.F` and are not drawn. DINO's `XG`/`YG` are the cells' north-east corners, not the south-west ones MITgcm usually writes; the script reads the side off the data |
| `workflow_schematic.py` | **The workflow of every run on one time axis** (2026-11-02): the spin-up 31203 (the reference forward run), the eight ten-year legs from its year 170, the adjoints of the four Sverdrup campaigns from the legs' year 180, the finite-difference checks and the follow-up adjoints of the review of 28 October, with what changes between runs and what each output is used for. Every value is read from the runs' staged namelists and the campaigns' `job_map.tsv`, and the script checks that each leg starts from the spin-up, that each adjoint starts from its own leg with its own κ_v, and that the reference leg's year-180 state is byte-identical to the spin-up's. Writes `analysis/<campaign>/figures/workflow_schematic.png`; `--notes <dir>` copies it into the notes (Figure 1) |
| `file_runs.py` | Files the run directories under `runs/{forward,adjoint}/kappa_v_ensemble_gmFwd/` and relinks the member adjoints' pickups |
| `build_page.py`, `page_style.css`, `page_text.py`, `page_setup_text.py` | Assemble the published page (build output in `page/`, ignored by git) |
| `previous_campaigns_reference.json` | The earlier campaigns' numbers the comparisons use (the 2026-08 and 2026-09-10 ensembles, the 2026-09-11 GM test), copied from scratch before `/scratch2` failed |

The namelists are `input/variants/kappa_v_ensemble/` (legs), `input_tap/variants/kappa_v_ensemble/`
(member adjoints) and `input_tap/variants/fd_checks/` (finite-difference sweeps) in the DINO setup.

## Which depth level a film of a 3-D dump shows

A map has to pick a level, and until 2026-09-16 the films picked 300 m and 1400 m by hand. The rule
now comes from the cost's own geometry: **J is the transport in the upper 982 m** (the upper 25 of 36
levels, `code_tap/cost_atlantic_heat.F`'s `kmaxdepth`), so inside that band a perturbation changes
the transport directly and below it only by changing the circulation. Each film therefore shows the
level of largest time-mean horizontal RMS **inside** 0–982 m and the level of largest RMS **below**
it, read off the `profiles` cache per variable:

| Dump | inside 982 m | below |
| --- | --- | --- |
| `ADJtheta`, `ADJsalt` | 915 m | 1844 m |
| `ADJuvel`, `ADJvvel` | 915 m | 3727 m |
| `ADJwvel` | 15 m | 1059 m |
| `ADJdiffkr` | 15 m | 1220 m |

`figures/adj_level_choice.png` draws the profiles with the chosen levels marked — that figure *is*
the explanation, and the deck uses it. For `ADJtheta`, 915 m carries 3.5 times the RMS that 300 m
does. Every other level is in the explorer.

## Whether a dump decays or accumulates — measured, not assumed

`make_films.py`'s `kind_of` reads it off the RMS-against-lead curve, so a caption cannot contradict
its own data. Ratio of RMS at 5 yr lead to RMS at the end of the cost window:

- **running totals**, peaking at the far end of the window: `ADJdiffkr` ×381, `ADJempmr` ×351,
  `ADJqnet` ×221 — the three controls that act at every time step;
- **neither**: `ADJtauy` ×11 (peaks 0.3 yr back), `ADJqsw` ×1.0 (peaks 1.7 yr back). Both are
  forcings this configuration barely has — DINO's wind file is zonal only, so τ_y is identically
  zero in the trajectory — and both are what the finite-difference check rejects most heavily;
- **adjoint state**, decaying backwards: `ADJtheta` ×0.18, `ADJsalt` ×0.18, `ADJwvel` ×0.056,
  `ADJetan` ×0.042, `ADJtaux` ×0.025, `ADJvvel` ×0.022, `ADJuvel` ×0.019.

The deck embeds the films of two running totals (`ADJdiffkr`, `ADJqnet`) and the eight-member `ADJdiffkr`
film with `poster=last`: their page 1 is 30 days before the end of the window, where the total holds only
3–16 % of its five-year RMS. The temperature, salinity and eight-member temperature films keep
`poster=first`.

**Every film and the explorer run backwards in model time.** A dump `ADJxxx.<N>` is the adjoint at
*forward* iteration N, so the backward sweep writes the largest N first (in run 31374 `ADJtheta.0003249840`
is the oldest file and `ADJtheta.0003162240` the newest). `make_films.py` and `build_explorer.py` both
take `c.ITERS[::stride][::-1]`: page 1, or frame 0, is lead 0.08 yr and the last is lead 5 yr.
`make_figures.py`'s GIFs step `c.ITERS[::-4]` and `[::-6]` the same way, from lead 0.01 yr. The explorer
ran forward in time until 2026-09-16.

## The films read as adjoint waves

The adjoint runs backwards in time with the transpose of the forward operator, so each wave of the
forward model has an adjoint counterpart travelling the other way as the lead grows. `adjoint_waves.py`
checks that reading against the dumps at the upper level of the deck's temperature film (791 m for the
43 N campaign, 915 m for the 26 N one; run 31553 unless stated; `stats/adjoint_waves.json`):

- **adjoint Kelvin waves.** From the section the sensitivity runs down the *eastern* wall — 40° N on
  day 5, 26° N on day 25, 5° N on day 60, 0.8 m/s by the 1 % threshold against a first-mode speed of
  1.9–2.2 m/s along that wall — and up the *western* wall to 50° N within ten days and no further
  (55° N only after 280 days): the reverse of forward Kelvin waves, which keep the coast on their
  right in the northern hemisphere. From 43° N the equator is far: in the reference run what reaches
  it stays below 1 % of the level maximum (0.7 % at the eastern end on day 70, 0.25 % at 25° W), so
  the fork at the western end of the equator, where the signal splits and runs poleward along the
  western wall in *both* hemispheres because the forward equatorial Kelvin wave is fed by coastal
  waves from both hemispheres, is seen only in the 32× member (the whole equator by day 55–65, 5° N
  and 10° S by day 60, 30° N and 20° S by day 80–85, just above the 1 % threshold); the front reaches
  the equator's eastern end from 2× up (day 50 at 2×, day 25 at 32×). The figure's second panel is
  the whole western wall, 40° S to 60° N, so the fork and the separate, stronger branch the section
  feeds directly (43° N northward, from lead 5 d) sit in one Hovmöller; until 2026-10-09 it showed the
  wall north of the section only.
- **adjoint Rossby waves.** Crests leave the western wall and move *east*; at 25° N and 25° S the lag
  of best correlation between 40.5° W and 20.5° W gives 1.6 and 2.0 cm/s (r = 0.95–0.96) against the
  long Rossby speed βc₁²/f² of 2.7–2.85 cm/s, and between 20° and 35° the measured 1.6–2.6 cm/s
  stand against 1.3–4.4 from theory (faster than theory at 35°, slower at 20°). The zonal-mean flow
  at 791 m is a few mm/s, so this is propagation, not advection. With the cost at 26 N the 25° N
  strip held the section's own imprint and its crossing speed could not be measured; at 43 N it can.
- **across the ensemble** the waves speed up with κ_v: c₁ at the equator rises from 1.90 m/s (0.25×)
  to 2.65 m/s (32×), the eastern-wall arrival at 10° N falls from 70 to 20 days, and the crossing at
  35° N rises from 1.8 to 3.1 cm/s against 1.2 to 2.1 cm/s from βc₁²/f².

The 26 N campaign (run 31374 at 915 m; `CAMPAIGN_NAME=kappa_v_ensemble_gmFwd`) showed the fuller
circuit in the reference run itself: the equator in 30 days down the eastern wall, its western end by
day 65, 45° N up the western wall by day 40, and the fork at the equator corner at 1–3 % of the level
maximum (5° N by day 70, 15° N by day 90, 10° S by day 80, 20° S by day 95); c₁ = 1.95 m/s there too.
The signal fed southward from 43 N is a smaller fraction of the level's maximum, which now sits on the
section at the western wall, so the same threshold is crossed later and not at all on the equator.

Arrival leads use a 1 % threshold of the level's largest value and the 5-day dump interval, so they
are good to about 5 days; the crossing speed is noisy where the cost section's own imprint dominates
the Hovmöller (25° N with the cost at 26 N) and at low latitude, and `adjoint_waves.json` gives its
correlation for each.

## Running the films and the explorer

```bash
PY=~/tools_and_software/miniforge3/envs/py38/bin/python3
DECK=~/Proj_ImPACTS/impacts-docs/references/dino_overturning_sensitivity/slides/figures
$PY make_films.py profiles                       # -> cache/level_rms_profiles.npz + the level figure
$PY make_films.py reference members --deck $DECK  # 30 films, ~35 min; the deck's six copies land in $DECK
CAMPAIGN_NAME=kappa_v_heat_sec43N $PY make_films.py costs --deck $DECK   # the two costs at one row side by side (a heat campaign; 2026-11-18)
$PY adjoint_waves.py                             # slices (~3 min), measure, plot
$PY build_explorer.py                            # -> analysis/<campaign>/explorer/ (50 MB; after make_films, which writes the film scales it reads)
CAMPAIGN_NAME=kappa_v_heat_sec43N $PY build_explorer.py --stride 24 --member-stride 24   # a heat row: 120-day frames (below)
CAMPAIGN_NAME=kappa_v_heat_sec43N $PY build_explorer.py --merge --repo-copy                # the generation's rows on one page
```

**Why the explorer and slide 25 used to disagree (fixed 2026-10-13).** The deck's eight-member films
show the *column sum* of the sensitivity with *one* colour scale for all eight members and all frames
(the 99.5th percentile of |column sum| over all of them), every 60 days. The explorer defaulted to the
915 m level, to a scale set by each panel's own frame and level (its 99.8th percentile), and to member
frames every 120 days, and its "whole variable" mode pooled the column-sum tile (units × m) with the
levels. So the same member looked different in the two: a different quantity, every panel stretched to its
own range (amplitude differences between members hidden, weak patterns exaggerated) and a different frame
set. Now the default scale mode is "as in the deck's films", the ensemble view opens on the column sum,
the member frames are the film's, and a shared scale never pools the column sum with the levels. What
still differs: a pixel is quantised about its own slice's 99.8th percentile and only then coloured against
the shared scale, so the 0.2 % of cells above that percentile saturate there rather than at their value; and
the reference view shows every other frame of a 30-day film. `--page-only` refreshes the film scales from
`films_index.tsv` without rebuilding the payloads.

The map is drawn on longitude and latitude by default, each grid row as tall as the latitude it spans
(1 wide by 2.74 tall); a **Grid cells** toggle draws every cell the same size instead, which on DINO's
isotropic grid is a Mercator map about three times too tall in the subpolar basin, kept for grid-scale
structure such as tile seams. The toggle is remembered per browser. A change to the page alone needs no
second pass over the dumps: `build_explorer.py --page-only` re-renders it around the existing payloads.

The explorer needs a server even locally — a browser refuses to read the pixels back out of a canvas
drawn from a `file://` image — so `explorer/serve.sh` starts one on port 8765. It is also published
at <https://claude.ai/artifact/W5fPa2DiJ4vPsan6QV78fx> (the second generation, merged over the four sections, since 2026-11-02), which is the link the
slide deck carries; the first generation's merged explorer stays at <https://claude.ai/artifact/M14dASutpLo9EohDruuwwL> as the record.
The heat-transport generation (2026-11-18) has a page of its own, <https://claude.ai/artifact/Vwvko5CUF2wA7eLews2r6H>: the eight rows of
`campaign.HEAT_SECTIONS` merged, each built with `--stride 24 --member-stride 24` (120-day frames, so that the 224
payloads, 197 MB, stay under the 256 MB a published page holds) and merged under `CAMPAIGN_NAME=kappa_v_heat_sec43N`;
its title, lede, section readouts and level notes say that the cost is the heat transport over the full column (the
manifest's `quantity`, `full_column` and `film_split_m`, the 848 m interface where `make_films.py` splits a full-column
cost for the level rule), and its local copy is `analysis/cost_sections_heat/explorer/`. The progress deck of
19 November links it; `slides/` keeps the second generation's.
