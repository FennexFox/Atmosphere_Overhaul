using System;
using System.IO;
using AtmosphereOverhaul.RimWorld;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // B05b admission only. The shared affine transaction remains in
        // SolveAffineNativeCore; no separate sweep, epoch, Record or rollback.
        private static bool B05Trial => B04Field("B05_AFFINE","v1");
        private bool B05Requested => B05Trial && ActiveCoupledDiagnosticsIdentity!=null;
        private const double B05PressureLimitPa=GuardedPortBlock.MaxPa, B05FlowLimitQ=20d, B05RecordLimitQ=6d;
        private void B05Validate(int iterations,LocalAtmosphereSettings settings,ExperimentalDuctSolverMode mode)
        {
            string root=B04Root(); string arm=GuardedPortRequest("SCENARIO");
            B04Need(B05Requested && !B04Requested && !DynamicGuardedRequested && !B03bLiveOwned
                && iterations==24 && settings.CompressibleSolver>=.5f && UseEnclosureDeflation
                && ChokeEvery==4 && DeflationEvery==8 && !ExperimentalMultiAggregateBasis && !FrozenPostSmoothActive
                && nozzlePumps.Count==0 && (arm=="R11Sky" || arm=="R11Open")
                && mode==ExperimentalDuctSolverMode.RhsOnly && B04Field("SOLVER","RhsOnly")
                && B04Field("FIXTURE","C") && B04Field("OPERATION","run") && B04Field("PROFILE","Off")
                && B04Field("WARMUP","0") && B04Field("MEASURE","40") && B04Field("ROOM_WIDTH","12")
                && B04Field("ROOM_HEIGHT","12") && B04Field("CORRIDOR_LENGTH","9") && B04Field("CORRIDOR_WIDTH","1")
                && B04Field("DUCT_PRESSURE_PA","200") && B04Field("LOBE_PRESSURE_DIFFERENCE_PA","200")
                && B04Field("NATIVE_PROBE","None") && B04Field("STIFFNESS_DIVISOR","0") && B04Field("JACOBI_SWEEPS","0")
                && string.Equals(GuardedPortRequest("BASE_SHA256"),"66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D",StringComparison.OrdinalIgnoreCase)
                && !string.IsNullOrEmpty(root) && File.Exists(Path.Combine(root,"ao-regression.marker"))
                && File.ReadAllText(Path.Combine(root,"ao-regression.marker")).Trim()=="ao-regression-v1","B05 isolated R11 scope");
            foreach(string flag in new[]{"MATRIX_TRACE","FROZEN_PRESSURE","FROZEN_COUPLED","FROZEN_POST_SMOOTH",
                "FROZEN_TERMINAL_PROJECTION","ATMOSPHERIC_CORRECTION","VENT_TRANSITION","MULTI_AGGREGATE",
                "TEMPORAL_PROBE","E4_TIMING","C_BASE_SWEEP","GUARDED_PORT","B03B_OBSERVE","B03B_MANUFACTURED",
                "B03B_LIVE","B03B_TRANSPORT","B03B_WEIGHTED_JACOBI","DYNAMIC_PORT"})
                B04Need(B04Field(flag,"0"),"B05 conflicting probe "+flag);
            foreach(string flag in new[]{"B04_AFFINE","B04_ARM","B04_FAULT","B04_SOURCE_ENVELOPE","B04_FIXED_OMEGA",
                "B04_ENVELOPE_DIAG","B04_CONTROL_ROWS","B05_CONTROL_ROWS"})
                B04Need(string.IsNullOrEmpty(GuardedPortRequest(flag)),"B05 conflicting request "+flag);
        }
        private void B05RequirePreparedSky(DuctNetwork net)
        {
            B04Need(net!=null && net.Prepared && !net.Recorded && net.Grilles.Length==2 && net.Skies.Length==1
                && net.Fans.Length==0 && net.ComponentCount==1 && net.NodeCount==8
                && net.SkyActive(0) && net.SkyOpen[0]>.5f && net.SkyKey[0]>=0,"B05 prepared cowl topology");
            int g=net.SkyGrille[0];
            B04Need(g>=0 && g<2 && !net.GrilleIsOpen(g) && net.GrilleIsOpen(1-g)
                && net.Grilles[g].Port==net.Skies[0].Duct && net.GrilleComponent[g]==0 && net.GrilleComponent[1-g]==0,
                "B05 cowl/room grille ownership");
        }
        // R11Open only: expand the existing implicit block, NOT the coarse basis.
        // Use the actual roofed enclosure (including the opened wall cell).
        // Boundary faces stay in the represented diagonal and residual.
        private int[] B05OpenBlockCells(DuctNetwork net,int[][] coarseGroups)
        {
            if(!B04Field("SCENARIO","R11Open"))return null;
            int active=net.Grilles[1-net.SkyGrille[0]].Port;
            int id=enclosureOf[active], component=airMoverComponents[active];
            B04Need(id>0 && component>0 && !IsSealedComponent(component),"B05 open block enclosure");
            var cells=new System.Collections.Generic.List<int>(); bool crossing=false;
            for(int c=0;c<Size;c++)if(enclosureOf[c]==id)
            {
                B04Need(c%Width>0 && c%Width<Width-1 && c/Width>0 && c/Width<Height-1
                    && ObstacleMask[c]>0 && RoofMask[c]>.5f && airMoverComponents[c]==component,"B05 open block membership");
                B04Need(c!=net.Grilles[net.SkyGrille[0]].Port,"B05 open block closed grille");
                if(coarseGroups!=null)foreach(int[] g in coarseGroups)
                    B04Need(Array.IndexOf(g,c)<0,"B05 open block overlaps coarse support");
                if(c!=active)cells.Add(c);
                B04Need(cells.Count<GuardedPortBlock.MaxBlockCells,"B05 open block cap");
                crossing |= (enclosureOf[c-1]!=id && FaceOpenX[c-1]>0f) || (enclosureOf[c+1]!=id && FaceOpenX[c]>0f)
                    || (enclosureOf[c-Width]!=id && FaceOpenZ[c-Width]>0f) || (enclosureOf[c+Width]!=id && FaceOpenZ[c]>0f);
            }
            B04Need(cells.Count>0 && crossing,"B05 open block requires real boundary crossing");
            return cells.ToArray();
        }
        private void B05RequireDuctBasis(CoupledCoarseSystem basis,string skip)
        {
            bool open=B04Field("SCENARIO","R11Open");
            B04Need(open ? basis==null && skip=="no_eligible_closed_duct_component"
                : basis!=null && basis.Groups.Length==1 && basis.Groups[0].Cells.Length==35 && skip==null,
                "B05 actual duct basis eligibility: "+skip);
        }
    }
}
