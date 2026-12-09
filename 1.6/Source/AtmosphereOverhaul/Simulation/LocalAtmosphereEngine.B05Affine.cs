using System;
using System.IO;
using AtmosphereOverhaul.RimWorld;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // B05 boundary and pressure-only nozzle admission. The shared affine transaction remains in
        // SolveAffineNativeCore; no separate sweep, epoch, Record or rollback.
        private static bool B05ZeroTrial => B04Field("B05_AFFINE","v2-zero");
        private static bool B05PositiveTrial => B04Field("B05_AFFINE","v3-source");
        private static bool B05JetTrial => B04Field("B05_AFFINE","v4-jet");
        private static bool B05NozzleTrial => B05ZeroTrial || B05PositiveTrial || B05JetTrial;
        private static bool B08R01DetachedTrial => B04Field("B05_AFFINE","v8-r01-detached");
        private static bool B08R01Trial => B04Field("B05_AFFINE","v7-r01-admission") || B08R01DetachedTrial;
        // Owner-approved first-solve diagnostic only; never a live admission cap.
        private const double B08DetachedFlowLimitQ=64d;
        private static bool B08R01TransportTrial => B04Field("B05_AFFINE","v9-r01-first-transport");
        private static bool B08R01HighPressureTrial => B08R01Trial || B08R01TransportTrial;
        private static bool B06R10Trial => B04Field("B05_AFFINE","v6-r10-aggregate") || B08R01HighPressureTrial;
        private static bool B05Trial => B04Field("B05_AFFINE","v1") || B05NozzleTrial || B06R10Trial;
        private bool B05Requested => B05Trial && ActiveCoupledDiagnosticsIdentity!=null;
        private const double B05PressureLimitPa=GuardedPortBlock.MaxPa, B05FlowLimitQ=20d, B05RecordLimitQ=6d;
        private void B05Validate(int iterations,LocalAtmosphereSettings settings,ExperimentalDuctSolverMode mode)
        {
            string root=B04Root(); string arm=GuardedPortRequest("SCENARIO");
            string jetFault=GuardedPortRequest("B05_JET_FAULT");
            B04Need(string.IsNullOrEmpty(jetFault) || (B05JetTrial && arm=="R12Jet"
                && (jetFault=="AfterUpdate" || jetFault=="AfterRecord")), "B05 fault outside real jet scope");
            B04Need(B05Requested && !B06Trial && !B04Requested && !DynamicGuardedRequested && !B03bLiveOwned
                && iterations==24 && settings.CompressibleSolver>=.5f && UseEnclosureDeflation
                && ChokeEvery==4 && DeflationEvery==8 && !ExperimentalMultiAggregateBasis && !FrozenPostSmoothActive
                && (B05JetTrial ? arm=="R12Jet" && nozzlePumps.Count>1 && nozzlePumps.Count<=39
                    : B05NozzleTrial ? nozzlePumps.Count==1 && (B05ZeroTrial ? arm=="R12Zero" : arm=="R12Inlet" || arm=="R12Outlet")
                    : nozzlePumps.Count==0 && (B06R10Trial ? arm=="R10" : arm=="R11Sky" || arm=="R11Open"))
                && (!B06R10Trial || (arm=="R10" && Width==250 && Height==250
                    && B04Field("FAN_SCHEDULE","0:0") && B04Field("VENT_SCHEDULE","0:0")
                    && B04Field("DOOR_SCHEDULE","0:0") && B04Field("GRILLE_SCHEDULE","0:1")
                    && B04Field("DUCT_SCHEDULE","0:1") && B04Field("GRILLE_PORT","insideA")))
                && mode==ExperimentalDuctSolverMode.RhsOnly && B04Field("SOLVER","RhsOnly")
                && B04Field("FIXTURE","C") && B04Field("OPERATION","run") && B04Field("PROFILE","Off")
                && B04Field("WARMUP","0") && B04Field("MEASURE","40") && B04Field("ROOM_WIDTH","12")
                && B04Field("ROOM_HEIGHT","12") && B04Field("CORRIDOR_LENGTH","9") && B04Field("CORRIDOR_WIDTH","1")
                && B04Field("DUCT_PRESSURE_PA",B08R01HighPressureTrial?"600":"200") && B04Field("LOBE_PRESSURE_DIFFERENCE_PA","200")
                && B04Field("NATIVE_PROBE","None") && B04Field("STIFFNESS_DIVISOR","0") && B04Field("JACOBI_SWEEPS","0")
                && string.Equals(GuardedPortRequest("BASE_SHA256"),"66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D",StringComparison.OrdinalIgnoreCase)
                && !string.IsNullOrEmpty(root) && File.Exists(Path.Combine(root,"ao-regression.marker"))
                && File.ReadAllText(Path.Combine(root,"ao-regression.marker")).Trim()=="ao-regression-v1","B05 isolated boundary/zero scope");
            B04Need(!B08R01HighPressureTrial || (B06R10Trial && B04Field("TEMPORAL_PROBE","0")
                && B04Field("B06_AGGREGATE_OVERFLOW","0") && B04Field("B07_TIMING","Off")
                && B04Field("B07B_PACING",B08R01TransportTrial?"PreTickV1":"Off") && B04Field("B07B_ACCOUNTING","Off")
                && B04Field("DYNAMIC_PORT_FAULT","None") && B04Field("GUARDED_PORT_FAULT","None")),
                "B08 R01 admission witness excludes other probes");
            bool affineTemporal = B06R10Trial && B04Field("TEMPORAL_PROBE","1");
            string overflowRequest=GuardedPortRequest("B06_AGGREGATE_OVERFLOW");
            B04Need(string.IsNullOrEmpty(overflowRequest) || overflowRequest=="0" ||
                (overflowRequest=="1" && B06R10Trial && !affineTemporal),"B06 aggregate overflow outside isolated R10 scope");
            B04Need(!affineTemporal || (settings.EnableTemporalPatches>0f
                && settings.PatchActivationIntervalTicks==6 && settings.PatchSubstepTicks==3),"B06 temporal settings");
            foreach(string flag in new[]{"MATRIX_TRACE","FROZEN_PRESSURE","FROZEN_COUPLED","FROZEN_POST_SMOOTH",
                "FROZEN_TERMINAL_PROJECTION","ATMOSPHERIC_CORRECTION","VENT_TRANSITION","MULTI_AGGREGATE",
                "TEMPORAL_PROBE","E4_TIMING","C_BASE_SWEEP","GUARDED_PORT","B03B_OBSERVE","B03B_MANUFACTURED",
                "B03B_LIVE","B03B_TRANSPORT","B03B_WEIGHTED_JACOBI","DYNAMIC_PORT"})
                B04Need(B04Field(flag,flag=="TEMPORAL_PROBE" && affineTemporal ? "1" : "0"),"B05 conflicting probe "+flag);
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
        // Exact manufactured pump only. Real pins, availability limit and multiple
        // pumps remain outside this admission; do not broaden it for actual jets.
        private NozzlePump B05RequireR12Pump(DuctNetwork net)
        {
            B04Need(B05NozzleTrial && net!=null && net.Prepared && !net.Recorded
                && net.Grilles.Length==2 && net.Skies.Length==0 && net.Fans.Length==0
                && net.ComponentCount==1 && net.NodeCount==8 && net.GrilleIsOpen(0) && net.GrilleIsOpen(1)
                && net.GrilleComponent[0]==0 && net.GrilleComponent[1]==0 && nozzlePumps.Count==1,
                "B05 nozzle prepared topology");
            var pump=nozzlePumps[0];
            bool outlet=B04Field("SCENARIO","R12Outlet");
            B04Need(pump.Requested==(B05ZeroTrial?0f:0.02f) && pump.Rate==0f && pump.Head==100f && pump.SweptPerPa==0f
                && !pump.PinInlet && !pump.PinOutlet && pump.PinInletPressure==0f && pump.PinOutletPressure==0f,
                "B05 pressure-only pump state");
            B04Need(outlet ? pump.InletCells==null && pump.InletWeights==null
                : pump.InletCells!=null && pump.InletCells.Length==13 && pump.InletWeights!=null
                  && pump.InletWeights.Length==pump.InletCells.Length,"B05 pump footprint shape");
            int inside=outlet?pump.Outlet:pump.Inlet+1, outside=outlet?pump.Inlet:pump.Outlet;
            B04Need(inside>0 && inside<Size && outside>=0 && outside<Size && outside==inside+7
                && inside/Width==outside/Width && (outlet || pump.Inlet/Width==inside/Width)
                && ((net.Grilles[0].Port==inside && net.Grilles[1].Port==outside)
                    || (net.Grilles[1].Port==inside && net.Grilles[0].Port==outside)),"B05 actual nozzle endpoints");
            int id=enclosureOf[inside], comp=airMoverComponents[inside];
            B04Need(id>0 && comp>0 && IsSealedComponent(comp) && airMoverComponents[outside]>0
                && airMoverComponents[outside]!=comp && !IsSealedComponent(airMoverComponents[outside]),"B05 nozzle endpoint topology");
            if(!outlet)
            {
                var seen=new System.Collections.Generic.HashSet<int>(); double sum=0d;
                for(int j=0;j<pump.InletCells.Length;j++)
                {
                    int c=pump.InletCells[j]; float weight=pump.InletWeights[j];
                    B04Need(c>=0 && c<Size && seen.Add(c) && enclosureOf[c]==id && airMoverComponents[c]==comp
                        && ObstacleMask[c]>0f && weight>0f && !float.IsInfinity(weight),"B05 nozzle spread membership");
                    sum+=weight;
                }
                B04Need(seen.Contains(pump.Inlet) && seen.Contains(inside) && Math.Abs(sum-1d)<=1e-6,"B05 nozzle spread weights");
            }
            return pump;
        }
        private void B05RequirePreparedBoundary(DuctNetwork net)
        {
            if(B06R10Trial) B06RequireR10Passive(net);
            else if(B05JetTrial) B05RequireRealJet(net); else if(B05NozzleTrial) B05RequireR12Pump(net); else B05RequirePreparedSky(net);
        }
        // B06 R10 uses the same bounded affine transaction, but neither sky nor
        // nozzle admission. Passive does not imply zero F0 after transport.
        private void B06RequireR10Passive(DuctNetwork net)
        {
            B04Need(B06R10Trial && net!=null && net.Prepared && !net.Recorded
                && net.Grilles.Length==2 && net.ComponentCount==1 && net.NodeCount==8
                && net.Skies.Length==0 && net.Fans.Length==0 && nozzlePumps.Count==0
                && net.Grilles[0].Port==2578 && net.Grilles[1].Port==2585
                && net.Grilles[0].Floor && net.Grilles[1].Floor
                && net.GrilleIsOpen(0) && net.GrilleIsOpen(1)
                && net.GrilleComponent[0]==0 && net.GrilleComponent[1]==0
                && net.F0s.Length==2,"B06 R10 passive topology");
            double f0=net.F0s[0], f1=net.F0s[1];
            B04Need(B05Finite(f0) && B05Finite(f1)
                && Math.Abs(f0+f1)<=1e-10*Math.Max(1d,Math.Max(Math.Abs(f0),Math.Abs(f1))),
                "B06 R10 balanced intercept");
        }
        // The actual nozzle-touched enclosure remains ineligible for coarse
        // correction. Reuse only the bounded implicit local block, including
        // the two ordinary active ports. No change to A's eligibility.
        private int[] B05NozzleBlockCells(DuctNetwork net,int[][] coarseGroups)
        {
            var pump=B05JetTrial?B05RequireRealJet(net):B05RequireR12Pump(net);
            bool outlet=B04Field("SCENARIO","R12Outlet");
            int inside=B05JetTrial?pump.Inlet+4:outlet?pump.Outlet:pump.Inlet+1;
            int outside=B05JetTrial?inside+7:outlet?pump.Inlet:pump.Outlet;
            int id=enclosureOf[inside], component=airMoverComponents[inside];
            var cells=new System.Collections.Generic.List<int>(); int count=0;
            for(int c=0;c<Size;c++)if(enclosureOf[c]==id)
            {
                B04Need(c%Width>0 && c%Width<Width-1 && c/Width>0 && c/Width<Height-1
                    && ObstacleMask[c]>0 && RoofMask[c]>.5f && airMoverComponents[c]==component
                    && c!=outside,"B05 nozzle block membership");
                if(coarseGroups!=null)foreach(int[] g in coarseGroups)
                    B04Need(Array.IndexOf(g,c)<0,"B05 nozzle block overlaps coarse support");
                count++; if(c!=inside)cells.Add(c);
                B04Need(count+1<=GuardedPortBlock.MaxBlockCells,"B05 nozzle block cap");
            }
            B04Need(count==35 && cells.Count==34,"B05 nozzle actual 35-cell enclosure");
            return cells.ToArray();
        }
        // R11Open / R12 only: expand the existing implicit block, NOT the coarse basis.
        // Use the actual roofed enclosure (including the opened wall cell).
        // Boundary faces stay in the represented diagonal and residual.
        private int[] B05OpenBlockCells(DuctNetwork net,int[][] coarseGroups)
        {
            if(B05NozzleTrial)return B05NozzleBlockCells(net,coarseGroups);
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
        private const float B05RateDefectLimit=1e-6f;
        // At a fixed point the old free-pressure recovery cancels its local
        // resistance denominator. Evaluate the existing clipped law at the
        // represented (loaded) endpoints, without a second pressure write.
        private static float NozzleLoadedInlet(NozzlePump pump,float[] p)
        {
            if(pump.InletCells==null)return p[pump.Inlet];
            float inlet=0f;
            for(int i=0;i<pump.InletCells.Length;i++)inlet+=pump.InletWeights[i]*p[pump.InletCells[i]];
            return inlet;
        }
        private static float NozzleLoadedRate(NozzlePump pump,float[] p)
        {
            float rate=SolveNozzleRate(pump.Requested,pump.Head,p[pump.Outlet]-NozzleLoadedInlet(pump,p),0f);
            B04Need(!float.IsNaN(rate) && !float.IsInfinity(rate) && rate>=0f && rate<=pump.Requested,"nozzle rate domain");
            return rate;
        }
        // The native deflation/volume-source convention is -q at inlet and
        // +q at outlet. Full represented diagonal is handled by the solver.
        private static float[] NozzleSourceRhs(float[] baseRhs,NozzlePump pump,float rate)
        {
            var effective=(float[])baseRhs.Clone();
            if(pump.InletCells==null)effective[pump.Inlet]-=rate;
            else for(int i=0;i<pump.InletCells.Length;i++)effective[pump.InletCells[i]]-=rate*pump.InletWeights[i];
            effective[pump.Outlet]+=rate;
            return effective;
        }
        private void B05RequireDuctBasis(CoupledCoarseSystem basis,string skip)
        {
            bool open=B05NozzleTrial || B04Field("SCENARIO","R11Open");
            B04Need(open ? basis==null && skip=="no_eligible_closed_duct_component"
                : basis!=null && basis.Groups.Length==1 && basis.Groups[0].Cells.Length==35 && skip==null,
                "B05 actual duct basis eligibility: "+skip);
        }
    }
}
