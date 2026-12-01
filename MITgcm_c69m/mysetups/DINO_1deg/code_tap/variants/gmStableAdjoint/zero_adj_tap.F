#include "AUTODIFF_OPTIONS.h"

C     Three routines of the DINO_1deg test build gmStable (2026-12-01):
C       GMSTABLE_READ      the optional run-time file data.gmstable
C       ZERO_ADJ_LOC_B     the Tapenade adjoint of ZERO_ADJ_LOC
C       GMSTABLE_AD_TAPER  whether GMREDI_SLOPE_LIMIT uses the
C                          stable-adjoint taper at this moment
C     None of them is differentiated: they are compiled as they are.
C
C     data.gmstable, in the run directory, is a plain Fortran namelist
C     (no comment lines):
C        &GMSTABLE_NML
C         zeroSlopeAdjoint = .TRUE.,
C         stableTaperInAd  = .FALSE.,
C        /
C     zeroSlopeAdjoint :: .TRUE. (the default, and the tree's behaviour
C                         under GMREDI_WITH_STABLE_ADJOINT): the adjoints
C                         of the density gradients are set to zero, so
C                         the slopes are not differentiated
C     stableTaperInAd  :: .TRUE.: the taper 'stableGmAdjTap' replaces
C                         GM_taper_scheme while the reverse sweep runs
C                         (inAdMode), so the forward model keeps its own
C                         taper and the reverse sweep linearises about
C                         the clipped slopes (default .FALSE.)

CBOP
C     !ROUTINE: GMSTABLE_READ
C     !INTERFACE:
      SUBROUTINE GMSTABLE_READ( myThid )
C     !DESCRIPTION:
C     Read data.gmstable once, if it is there.
      IMPLICIT NONE
#include "SIZE.h"
#include "EEPARAMS.h"
      INTEGER myThid
      LOGICAL gmstIsRead, zeroSlopeAdjoint, stableTaperInAd
      COMMON /GMSTABLE_L/ gmstIsRead, zeroSlopeAdjoint, stableTaperInAd
      INTEGER iUnit, ioErr
      LOGICAL fileExists
      NAMELIST /GMSTABLE_NML/ zeroSlopeAdjoint, stableTaperInAd
CEOP
      IF ( .NOT.gmstIsRead ) THEN
       zeroSlopeAdjoint = .TRUE.
       stableTaperInAd  = .FALSE.
       INQUIRE( FILE='data.gmstable', EXIST=fileExists )
       IF ( fileExists ) THEN
        CALL MDSFINDUNIT( iUnit, myThid )
        OPEN( iUnit, FILE='data.gmstable', STATUS='OLD', IOSTAT=ioErr )
        IF ( ioErr.EQ.0 ) READ( iUnit, NML=GMSTABLE_NML, IOSTAT=ioErr )
        CLOSE( iUnit )
        IF ( ioErr.NE.0 ) THEN
         WRITE(errorMessageUnit,'(A)')
     &    'GMSTABLE_READ: data.gmstable is there but cannot be read'
         STOP 'ABNORMAL END: S/R GMSTABLE_READ'
        ENDIF
       ENDIF
       WRITE(standardMessageUnit,'(A,L2,A,L2)')
     &  ' GMSTABLE_READ: zeroSlopeAdjoint =', zeroSlopeAdjoint,
     &  ' , stableTaperInAd =', stableTaperInAd
       gmstIsRead = .TRUE.
      ENDIF
      RETURN
      END

      BLOCK DATA GMSTABLE_INIT
      LOGICAL gmstIsRead, zeroSlopeAdjoint, stableTaperInAd
      COMMON /GMSTABLE_L/ gmstIsRead, zeroSlopeAdjoint, stableTaperInAd
      DATA gmstIsRead / .FALSE. /
      END

CBOP
C     !ROUTINE: ZERO_ADJ_LOC_B
C     !INTERFACE:
      SUBROUTINE ZERO_ADJ_LOC_B(
     I                NrIn, fieldFwd,
     U                fieldFwdb,
     I                myThid )
C     !DESCRIPTION:
C     The Tapenade adjoint of ZERO_ADJ_LOC (pkg/autodiff/zero_adj.F).
C     The forward routine does nothing; its adjoint sets the adjoint of
C     the field to zero, as the TAF-named ADZERO_ADJ_LOC
C     (pkg/autodiff/adzero_adj.F) does. Tapenade has no source for it
C     (pkg/autodiff is not differentiated) and generates this call for
C     the external; pkg/tapenade provides no body.
C
C     DO_OCEANIC_PHYS calls ZERO_ADJ_LOC on sigmaX, sigmaY and sigmaR
C     under GMREDI_WITH_STABLE_ADJOINT: zeroing their adjoints cuts the
C     dependence of the isopycnal slopes on the state in the reverse
C     sweep, so that GM/Redi acts there with a given tensor ("to
C     stabilize pkg/gmredi adjoint", the tree's comment).
C     zeroSlopeAdjoint = .FALSE. in data.gmstable keeps the adjoints.
      IMPLICIT NONE
#include "SIZE.h"
#include "EEPARAMS.h"
      INTEGER NrIn, myThid
      _RL fieldFwd (1-OLx:sNx+OLx,1-OLy:sNy+OLy,NrIn)
      _RL fieldFwdb(1-OLx:sNx+OLx,1-OLy:sNy+OLy,NrIn)
      LOGICAL gmstIsRead, zeroSlopeAdjoint, stableTaperInAd
      COMMON /GMSTABLE_L/ gmstIsRead, zeroSlopeAdjoint, stableTaperInAd
      INTEGER i, j, k
CEOP
      CALL GMSTABLE_READ( myThid )
      IF ( zeroSlopeAdjoint ) THEN
       DO k=1,NrIn
        DO j=1-OLy,sNy+OLy
         DO i=1-OLx,sNx+OLx
          fieldFwdb(i,j,k) = 0. _d 0
         ENDDO
        ENDDO
       ENDDO
      ENDIF
      RETURN
      END

CBOP
C     !ROUTINE: GMSTABLE_AD_TAPER
C     !INTERFACE:
      LOGICAL FUNCTION GMSTABLE_AD_TAPER( myThid )
C     !DESCRIPTION:
C     .TRUE. while the reverse sweep runs and data.gmstable asks for the
C     stable-adjoint taper there. GMREDI_SLOPE_LIMIT (the copy in this
C     directory) asks each time it is called: in the forward sweep the
C     answer is .FALSE. and the taper is GM_taper_scheme; when the
C     reverse sweep re-runs the routine before differentiating it,
C     inAdMode is set and the answer is .TRUE.
      IMPLICIT NONE
#include "SIZE.h"
#include "EEPARAMS.h"
#include "AUTODIFF_PARAMS.h"
      INTEGER myThid
      LOGICAL gmstIsRead, zeroSlopeAdjoint, stableTaperInAd
      COMMON /GMSTABLE_L/ gmstIsRead, zeroSlopeAdjoint, stableTaperInAd
CEOP
      CALL GMSTABLE_READ( myThid )
      GMSTABLE_AD_TAPER = stableTaperInAd .AND. inAdMode
      RETURN
      END
