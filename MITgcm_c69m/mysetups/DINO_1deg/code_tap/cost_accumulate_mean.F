#include "COST_OPTIONS.h"
#ifdef ALLOW_GMREDI
# include "GMREDI_OPTIONS.h"
#endif

      SUBROUTINE cost_accumulate_mean( myThid )
C     *==========================================================*
C     | SUBROUTINE cost_accumulate_mean                          |
C     | o accumulate mean state for cost evalualtion             |
C     *==========================================================*
      IMPLICIT NONE

C     == Global variables ===
#include "SIZE.h"
#include "EEPARAMS.h"
#include "PARAMS.h"
#include "DYNVARS.h"
#include "GRID.h"

#include "cost.h"
#ifdef ALLOW_GMREDI
# include "GMREDI.h"
#endif

C     == Routine arguments ==
C     myThid - Thread number for this instance of the routine.
      INTEGER myThid

#ifdef ALLOW_COST
C     == Local variables
      INTEGER i, j, k
      INTEGER bi, bj
      _RL     deltaTfrac
#ifdef ALLOW_GMREDI
C     DINO_1deg (2026-12-01), for cost_atl_bolus:
      INTEGER km1, kp1
      _RL     maskm1, maskp1
      _RL     bolFac, psiUp, psiLo, vBolus
#endif

      deltaTfrac = deltaTClock/lastinterval

C--   Calculate cost function on tile of this instance
      DO bj = myByLo(myThid), myByHi(myThid)
        DO bi = myBxLo(myThid), myBxHi(myThid)
          DO k = 1, Nr
            DO j=1,sNy
              DO i=1,sNx
                cMeanTheta(i,j,k,bi,bj) = cMeanTheta(i,j,k,bi,bj)
     &                + theta(i,j,k,bi,bj) * deltaTfrac
                cMeanUVel(i,j,k,bi,bj) = cMeanUVel(i,j,k,bi,bj)
     &               + uVel(i,j,k,bi,bj) * deltaTfrac
                cMeanVVel(i,j,k,bi,bj) = cMeanVVel(i,j,k,bi,bj)
     &               + vVel(i,j,k,bi,bj) * deltaTfrac

                cMeanThetaUVel(i,j,k,bi,bj) =
     &               cMeanThetaUVel(i,j,k,bi,bj)
     &               + halfRL*(theta(i,j,k,bi,bj)+theta(i-1,j,k,bi,bj))
     &                 *uvel(i,j,k,bi,bj)
     &                 *maskW(i,j,k,bi,bj)*maskC(i,j,k,bi,bj)
     &                 *deltaTfrac
                cMeanThetaVVel(i,j,k,bi,bj) =
     &               cMeanThetaVVel(i,j,k,bi,bj)
     &               + halfRL*(theta(i,j,k,bi,bj)+theta(i,j-1,k,bi,bj))
     &                 *vvel(i,j,k,bi,bj)
     &                 *maskS(i,j,k,bi,bj)*maskC(i,j,k,bi,bj)
     &                 *deltaTfrac
              ENDDO
            ENDDO
          ENDDO
        ENDDO
      ENDDO

#ifdef ALLOW_GMREDI
C     DINO_1deg (2026-12-01): the GM bolus (eddy-induced) velocity added
C     to vVel in the two meridional products, when data.cost sets
C     cost_atl_bolus, so that cost_atlantic_heat.F integrates the
C     transport by v + v* without a change of its own.
C
C     The forward model uses the skew-flux form of GM/Redi, in which
C     the element of the tensor that the model applies is
C       Kwy = ( GM_isopycK + GM_skewflx*GM_background_K ) * SlopeY*taper
C     (gmredi_calc_tensor.F), at the tracer column on the upper
C     interface of level k. The bolus streamfunction is the thickness
C     part of it, bolFac*Kwy with
C       bolFac = GM_skewflx*GM_background_K
C              / ( GM_isopycK + GM_skewflx*GM_background_K )
C     (one half with the defaults); this holds for constant
C     coefficients, which is what DINO_1deg runs. It is averaged to the
C     southern face of the cell from the two tracer columns and masked
C     where the face is not wet on both sides of the interface, and
C       v*(k) = ( psi*(k+1) - psi*(k) ) / ( drF(k)*hFacS(k) )
C     as in gmredi_residual_flow.F; psi* is zero at the surface and at
C     the floor, so v* carries no net volume across a column.
C
C     In the reverse sweep GM/Redi is switched off
C     (useGMRediInAdMode=.FALSE.): the adjoint of the tensor is not
C     run, so Kwy acts here as a field given by the forward sweep. The
C     gradient holds the advection of theta by that given v* and omits
C     the dependence of v* on the density field. For that reason the
C     block is not guarded by useGMRedi, which is .FALSE. while the
C     reverse sweep re-runs this routine; cost_readparms.F refuses
C     cost_atl_bolus without GM/Redi in the forward model.
      IF ( cost_atl_bolus ) THEN
       bolFac = GM_skewflx*GM_background_K
     &        / ( GM_isopycK + GM_skewflx*GM_background_K )
       DO bj = myByLo(myThid), myByHi(myThid)
        DO bi = myBxLo(myThid), myBxHi(myThid)
         DO k = 1, Nr
          km1 = MAX(k-1,1)
          kp1 = MIN(k+1,Nr)
          maskm1 = oneRL
          maskp1 = oneRL
          IF ( k.EQ.1  ) maskm1 = zeroRL
          IF ( k.EQ.Nr ) maskp1 = zeroRL
          DO j=1,sNy
           DO i=1,sNx
            psiUp = bolFac*halfRL
     &            *( Kwy(i,j-1,k,bi,bj) + Kwy(i,j,k,bi,bj) )
     &            *maskS(i,j,km1,bi,bj)*maskS(i,j,k,bi,bj)*maskm1
            psiLo = bolFac*halfRL
     &            *( Kwy(i,j-1,kp1,bi,bj) + Kwy(i,j,kp1,bi,bj) )
     &            *maskS(i,j,k,bi,bj)*maskS(i,j,kp1,bi,bj)*maskp1
            vBolus = ( psiLo - psiUp )
     &             *recip_drF(k)*_recip_hFacS(i,j,k,bi,bj)
            cMeanVVel(i,j,k,bi,bj) = cMeanVVel(i,j,k,bi,bj)
     &           + vBolus * deltaTfrac
            cMeanThetaVVel(i,j,k,bi,bj) =
     &           cMeanThetaVVel(i,j,k,bi,bj)
     &           + halfRL*(theta(i,j,k,bi,bj)+theta(i,j-1,k,bi,bj))
     &             *vBolus
     &             *maskS(i,j,k,bi,bj)*maskC(i,j,k,bi,bj)
     &             *deltaTfrac
           ENDDO
          ENDDO
         ENDDO
        ENDDO
       ENDDO
      ENDIF
#endif /* ALLOW_GMREDI */

#endif

      RETURN
      END
