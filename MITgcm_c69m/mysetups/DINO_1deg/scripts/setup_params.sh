#!/bin/bash
# scripts/setup_params.sh -- what makes DINO_1deg different from the other
# setups, for the shared build and submit bodies (tools/lib/build_body.sh,
# tools/lib/submit_body.sh). Sourced by them, never executed; every build_*.sh
# and submit_*.sh definition beside this file gets these without repeating them.

# ---------- time stepping ----------
DELTA_T=1800              # s; IMPACTS_DURATION_DAYS -> nTimeSteps at this step
DURATION_KEY=nTimeSteps   # how input*/data states the run length (SOMA: endTime)
DAYS_PER_YEAR=366         # DINO's calendar: whole years label a run <n>yr

# ---------- generated-hook assertions (adjoint builds) ----------
# The hooks come from MITgcm_c69m/mods_tapenade_hooks/ (its README says how):
# one external call per output field, so every generated _B call has a fixed
# argument count whatever the configuration -- a scalar field hook carries
# fld, fldb, diagName, dumpName, myTime, myIter, myThid = 7; a C-grid vector
# pair 11; the etaN dump hook and the two adjoint-mode switches fld, fldb,
# myTime, myIter, myThid = 5. F77 would silently misalign a mismatch, so the
# build body counts each generated call's arguments after make. Changing a
# hook's argument list means touching the hook, its _B body, its flow_tap
# stanza (all in that directory) AND this list together.
HOOK_CHECKS=(
    "DUMMY_IN_STEPPING_XYZ_RL_B 7 dummy_in_stepping_tap_b.f"
    "DUMMY_IN_STEPPING_XY_RS_B 7 dummy_in_stepping_tap_b.f"
    "DUMMY_IN_STEPPING_UV_XYZ_RL_B 11 dummy_in_stepping_tap_b.f"
    "DUMMY_IN_STEPPING_UV_XY_RS_B 11 dummy_in_stepping_tap_b.f"
    "DUMMY_FOR_ETAN_TAP_B 5 integr_continuity_b.f"
    "AUTODIFF_INADMODE_SET_TAP_B 5 forward_step_b.f"
    "AUTODIFF_INADMODE_UNSET_TAP_B 5 forward_step_b.f"
)
# The compiled hook bodies (dummy_tap.f, the tree's stub file with the bodies
# appended) must still carry their five DUMP_ADJ_* calls (XYZ, XY, XYZ_UV,
# XY_UV and etaN); they vanish silently if the file loses its AD_CONFIG.h
# include.
DUMP_CALLS=5

# ---------- compiled-source assertions (adjoint builds) ----------
# Every DINO adjoint build must compile the approximate-advection replacement that
# input_tap/data.autodiff switches on (useApproxAdvectionInAdMode): for the horizontal
# and explicit vertical fluxes in mods_tapenade_hooks/gad_advection.F, for implicit
# vertical advection in code_tap/gad_implicit_r.F, each primal and adjoint. The name
# occurs in neither vendored file's preprocessed form (gad_advection.f loses the block
# to the TAMC guard, gad_implicit_r.f never had it), so its presence in each compiled
# file is the evidence. Each entry is "<name> <compiled file> ..."; the build body fails
# a build in which one of the files lacks the name. Since 2026-09-12, when the check
# of the approxAdv build became every build's.
COMPILED_NAME_CHECKS=(
    "useApproxAdvectionInAdMode gad_advection.f gad_advection_b.f gad_implicit_r.f gad_implicit_r_b.f"
    "cost_atl_jsec cost_readparms.f cost_atlantic_heat.f cost_atlantic_heat_b.f"
    "tileTransport cost_atlantic_heat.f cost_atlantic_heat_b.f"
    "cost_atl_quantity cost_readparms.f cost_atlantic_heat.f"
    "cost_atl_bolus cost_readparms.f cost_accumulate_mean.f cost_accumulate_mean_b.f"
)
# The fifth entry (since 2026-12-01): cost_atl_bolus of data.cost adds the GM bolus
# velocity to vVel in the products the cost integrates (code_tap/cost_accumulate_mean.F,
# a shadow of the pkg/cost file with one block added). The live data.cost sets the key,
# so a build without it would reject the namelist; the build body records cost_bolus=yes.
# The fourth entry (since 2026-10-31): the routine integrates volume or heat as
# cost_atl_quantity of data.cost says; a build without the key would reject the live
# data.cost at start-up. The build body records cost_quantities=volume,heat for it.
# The third entry (since 2026-10-29): the cost is the transport across the whole row in
# Sv (tileTransport is the sum each tile adds to objf_atl; the tree's form divided it by
# the tile's wet-cell count), so a build from an older cost_atlantic_heat.F fails here
# rather than reporting J in other units; the build body records cost_units=Sv.
# The second entry (since 2026-10-20): the cost section is a data.cost setting
# (cost_atl_jsec, cost_atl_kmaxdepth; code_tap/cost.h and cost_readparms.F, shadows
# of the pkg/cost files, and cost_atlantic_heat.F reads them), so every DINO
# adjoint build must compile that route -- the vendored files have the section as
# parameter statements and no such name. The build body records
# cost_section=namelist for a build that carries it, and the submit body applies
# IMPACTS_COST_JSEC / IMPACTS_COST_KMAXDEPTH only to such a build.

# ---------- naming a run of the live namelist ----------
# The live input*/data has no tag of its own, so a run of it would be named by
# duration alone. Derive the <start>_<viscosity> tokens from the namelist the
# way the 2026-08-18 scratch rename did (vocabulary: root README, "Namelist
# variants"): nIter0 -> from_rest / from<N>yrPk (366-day years at dT=1800);
# viscAhDfile/viscAhZfile -> viscRef (dino_viscAhD.bin, both) / visc2x (_2p00,
# both) / viscD2x_Zref (D doubled, Z at reference); a scalar viscAhGrid with no
# files -> viscGrid<value> (1.8E-2 -> viscGrid1p8e-2); viscAhReMax -> _ReMax<v> and a
# tempAdvScheme other than 33 -> _adv<n> are appended (2026-09-09), and _gmFwd when the
# data.pkg beside the namelist turns GM/Redi on while the data.autodiff beside it keeps GM
# out of the adjoint sweep (2026-09-11; a forward namelist has no data.autodiff and gets no
# GM token), and _approxAdv when that data.autodiff sets useApproxAdvectionInAdMode and
# tempAdvScheme is 33, the flux-limited scheme the switch replaces in the adjoint sweep
# (2026-09-12; the submit body drops a token the run token already carries, as the
# approxAdv build's did from 2026-09-10 to 2026-09-12). Anything unrecognised gives
# liveData, so the name never claims a setting the script could not read.
run_suffix_from_namelist() {
  local dir gm= ax=
  dir=$(dirname "$1")
  if [[ -f "$dir/data.pkg" && -f "$dir/data.autodiff" ]] \
     && grep -qiE '^[[:space:]]*useGMRedi[[:space:]]*=[[:space:]]*\.?t' "$dir/data.pkg" \
     && grep -qiE '^[[:space:]]*useGMRediInAdMode[[:space:]]*=[[:space:]]*\.?f' "$dir/data.autodiff"; then
    gm=_gmFwd
  fi
  if [[ -f "$dir/data.autodiff" ]] \
     && grep -qiE '^[[:space:]]*useApproxAdvectionInAdMode[[:space:]]*=[[:space:]]*\.?t' "$dir/data.autodiff"; then
    ax=_approxAdv
  fi
  awk -F'[=, ]+' -v gm="$gm" -v ax="$ax" '
    { sub(/^[[:space:]]+/, ""); k=tolower($1) }   # strip the indent, else $1 is empty
    k=="niter0"      {n=$2+0}
    k=="viscahdfile" {d=$2; gsub(/\047/,"",d)}
    k=="viscahzfile" {z=$2; gsub(/\047/,"",z)}
    k=="viscahgrid"  {g=$2}
    k=="viscahremax" {r=$2}
    k=="tempadvscheme" {a=$2}
    END {
      spd=48*366
      s = (n==0) ? "from_rest" : ((n%spd==0) ? "from" n/spd "yrPk" : "liveData")
      if      (d=="dino_viscAhD.bin"      && z=="dino_viscAhD.bin")      v="viscRef"
      else if (d=="dino_viscAhD_2p00.bin" && z=="dino_viscAhD_2p00.bin") v="visc2x"
      else if (d=="dino_viscAhD_2p00.bin" && z=="dino_viscAhD.bin")      v="viscD2x_Zref"
      else if (d=="" && z=="" && g!="") { v=g; gsub(/\./,"p",v); gsub(/E/,"e",v); v="viscGrid" v }
      else v="liveData"
      if (r!="") { rr=r; sub(/\.0*$/,"",rr); gsub(/\./,"p",rr); v=v "_ReMax" rr }   # viscAhReMax=2. -> _ReMax2 (since 2026-09-09)
      if (a!="" && a!=33) v=v "_adv" a                                              # tempAdvScheme other than 33 -> _adv<n>
      print s "_" v gm ((a==33) ? ax : "")                                         # _approxAdv only where there is a scheme to replace
    }' "$1"
}

# ---------- naming the cost section of an adjoint run ----------
# The section (code_tap/cost_atlantic_heat.F) is cost_atl_jsec / cost_atl_kmaxdepth
# of the staged data.cost since 2026-10-20 (a parameter statement, and so a
# property of the build, until then), and nothing in a tag says which section a
# run measured: the submit body appends _sec<label> to every adjoint run
# directory's name, the label from this function, given the 1-based row. The
# rows in use are named by the row's centre, as the project has always named
# them (jsec=127 "26 N", centre 26.05 N; 148 "43 N", 43.21 N; 175 "60 N",
# 59.77 N; 74 "25 S", 25.15 S); any other row is named by its number, so the
# name never claims a latitude nobody checked. Runs before 2026-10-20 carry no
# token: every one up to job 31434 measured 26 N, 31553-31578 and 31616 43 N
# (their build_info.txt says so, cost_section_jsec=).
cost_section_token() {
  case "$1" in
    127) echo sec26N ;;
    148) echo sec43N ;;
    175) echo sec60N ;;
    74)  echo sec25S ;;
    # the heat-transport generation of 2026-11-11: eight northern rows 5-7 degrees apart
    120) echo sec20N ;;
    134) echo sec32N ;;
    141) echo sec38N ;;
    155) echo sec48N ;;
    164) echo sec54N ;;
    # its tropical and southern rows of 2026-11-30 (the advisor's request of 2026-11-19); 25 S is row 74 above
    110) echo sec10N ;;
    90)  echo sec10S ;;
    80)  echo sec20S ;;
    69)  echo sec30S ;;
    *)   echo "jsec$1" ;;
  esac
}

# ---------- naming the quantity of an adjoint run's cost (since 2026-10-31) ----------
# cost_atl_quantity of the staged data.cost: 'volume' (the production cost, Sv) gets
# no token, so every run name stays as it was; 'heat' (the heat transport, PW) gets
# _heat, after the section token.
cost_quantity_token() {
  case "$1" in
    heat) echo heat ;;
    *)    echo "" ;;
  esac
}

# ---------- the pickup an adjoint run starts from ----------
# stage_pickups in every DINO adjoint submit definition calls link_pickup, in the
# staged run directory. The iteration is the staged namelist's nIter0, so a run
# cannot link a pickup its namelist does not start from (IMPACTS_PICKUP_ITER
# still overrides it); a run from rest links nothing. The run directory is
# IMPACTS_PICKUP_RUN_DIR or, when that is unset, the production spin-up 31203 --
# but only for a namelist of that spin-up's settings: any other namelist is
# refused rather than started silently from the production state, and has to
# name its run (the 2x spin-up 30983 for the visc2x variants, a kappa leg for its
# member). Since 2026-09-12; until then every adjoint definition hard-coded
# 30983's year-180 pickup, which the live namelist had not matched since
# 2026-09-09.
PRODUCTION_SPINUP_RUN=runs/forward/spinup_200yr_viscRef_ReMax2/DINO_1deg_frd_200yr_from_rest_viscRef_ReMax2_run31203
PRODUCTION_SPINUP_SETTINGS=viscRef_ReMax2
link_pickup() {
  local it dir settings
  it=${IMPACTS_PICKUP_ITER:-$(awk -F'[=, ]+' '{ sub(/^[[:space:]]+/, "") } tolower($1)=="niter0" {n=$2+0} END {print n+0}' data)}
  if (( it == 0 )); then
    echo "nIter0 = 0: a run from rest, no pickup linked"; return 0
  fi
  if [[ -n "${IMPACTS_PICKUP_RUN_DIR:-}" ]]; then
    dir=$IMPACTS_PICKUP_RUN_DIR
  else
    settings="_$(run_suffix_from_namelist "$PWD/data")_"
    if [[ "$settings" != *"_${PRODUCTION_SPINUP_SETTINGS}_"* ]]; then
      echo "ERROR: the staged namelist (${settings//_/ }) does not have the settings of the production"
      echo "       spin-up ($PRODUCTION_SPINUP_SETTINGS), the default pickup source. Name the run to start from"
      echo "       with IMPACTS_PICKUP_RUN_DIR (for a visc2x namelist, the 2x spin-up 30983)."
      exit 1
    fi
    dir=$SCRATCH_ROOT/DINO_1deg_outputs/$PRODUCTION_SPINUP_RUN
  fi
  it=$(printf '%010d' "$it")
  if [[ ! -f "$dir/pickup.$it.data" ]]; then
    echo "ERROR: $dir has no pickup.$it.data (nIter0 of the staged namelist)"; exit 1
  fi
  ln -s "$dir/pickup.$it.data" "pickup.$it.data"
  ln -s "$dir/pickup.$it.meta" "pickup.$it.meta"
  echo "pickup: $dir/pickup.$it"
}

# ---------- the adjoint is the approximate one, by design ----------
# DINO's adjoint keeps GM/Redi, where data.pkg turns it on, out of the adjoint sweep
# (useGMRediInAdMode=.FALSE.; since 2026-09-11) and linearises the flux-limited DST3
# (scheme 33) as the unlimited DST3 (scheme 30) there (useApproxAdvectionInAdMode=.TRUE.;
# since 2026-09-10): the exact adjoint of either blows up (stability_study: 31236 for GM,
# 31166 against 31167 for the limiter). Both are data.autodiff switches that every DINO
# adjoint build honours, so no build name can say which adjoint a run is; this makes it
# explicit by refusing a staged adjoint namelist that does not set them. An exact adjoint
# is then a deliberate choice, IMPACTS_ALLOW_EXACT_ADJOINT=1, as the records that need one
# are (stability_study/*_gmOn, grdchk_repair/*_approxAdvOff). The submit body calls this in
# the run directory once the namelists are staged (since 2026-09-12).
check_staged_namelists() {
  [[ "$RUN_MODE" == tapAdj ]] || return 0
  if [[ "${IMPACTS_ALLOW_EXACT_ADJOINT:-0}" == 1 ]]; then
    echo "NOTE: IMPACTS_ALLOW_EXACT_ADJOINT=1: the adjoint-mode switches are not required"
    return 0
  fi
  local missing=""
  if grep -qiE '^[[:space:]]*useGMRedi[[:space:]]*=[[:space:]]*\.?t' data.pkg 2>/dev/null \
     && ! grep -qiE '^[[:space:]]*useGMRediInAdMode[[:space:]]*=[[:space:]]*\.?f' data.autodiff 2>/dev/null; then
    missing="$missing useGMRediInAdMode=.FALSE."
  fi
  if grep -qiE '^[[:space:]]*(temp|salt)AdvScheme[[:space:]]*=[[:space:]]*33([^0-9]|$)' data \
     && ! grep -qiE '^[[:space:]]*useApproxAdvectionInAdMode[[:space:]]*=[[:space:]]*\.?t' data.autodiff 2>/dev/null; then
    missing="$missing useApproxAdvectionInAdMode=.TRUE."
  fi
  if [[ -n "$missing" ]]; then
    echo "ERROR: DINO's adjoint is the approximate one by design, but the staged data.autodiff does not set:$missing"
    echo "       Set it, or ask for the exact adjoint deliberately with IMPACTS_ALLOW_EXACT_ADJOINT=1."
    exit 1
  fi
  echo "OK: the staged namelists set DINO's adjoint-mode switches (GM/Redi forward sweep only, scheme 30 in the adjoint sweep)."
}
