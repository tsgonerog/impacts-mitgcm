#!/bin/bash
# Build the Tapenade ADJOINT with MITgcm's stable-adjoint GM/Redi taper compiled in.
# A TEST build (2026-12-01): can GM/Redi stay in the reverse sweep?
#   sources : code_tap/variants/gmStableAdjoint/ + code_tap/  ->  build_tapAdj_gmStable/mitgcmuv_tap_adj
#
# The variant directory holds one file, GMREDI_OPTIONS.h with GMREDI_WITH_STABLE_ADJOINT
# defined, which compiles the taper scheme 'stableGmAdjTap' into gmredi_slope_limit.F
# (its README says what the scheme does and why this build exists). Everything else is
# the default build: every call checkpointed, the scheme-30 replacement, the hooks.
# With GM_taper_scheme = 'ldd97' in data.gmredi this build computes what
# build_tapAdj_ckpAll computes; the namelists that select the stable taper and keep
# GM/Redi in the reverse sweep are input_tap/variants/stability_study/REF_from330yrPk_*,
# submitted with scripts/submit_tapAdj_gmStable.sh and IMPACTS_ALLOW_EXACT_ADJOINT=1.
#
# This file says WHAT to build; HOW is tools/lib/build_body.sh.
set -euo pipefail
SETUP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

BUILD_DIR=build_tapAdj_gmStable
BUILD_MODE=tapAdj
PARALLEL=mpi
MODS=(../code_tap/variants/gmStableAdjoint ../code_tap)    # the variant FIRST
TAP_EXTRA=""
CKP=ckpAll;     CKP_NOTE="every call inside a step checkpointed (Tapenade default)"
VARIANT=gmStable;  VARIANT_NOTE="code_tap/variants/gmStableAdjoint/ compiled ahead of code_tap/ (GMREDI_WITH_STABLE_ADJOINT); pair with submit_tapAdj_gmStable.sh"
RUN_TOKEN=tapAdj_ckpAll_gmStable

post_build_checks() {
    if ! grep -qi "slopeMax *= *2" gmredi_slope_limit.f || grep -q "Need to compile wth" gmredi_slope_limit.f; then
        echo "ERROR: the compiled gmredi_slope_limit.f lacks the stable-adjoint taper;"
        echo "       check the -mods order (code_tap/variants/gmStableAdjoint must come first)."
        exit 1
    fi
    echo "OK: the compiled gmredi_slope_limit.f carries the stable-adjoint taper."
}

source "$SETUP_DIR/../../../tools/lib/build_body.sh"
