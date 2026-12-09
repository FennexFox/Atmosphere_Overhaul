using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
using AtmosphereOverhaul.RimWorld;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // Explicit measurement-only protocol. RhsOnly is the existing diagnostic
        // carrier, as in B03b; the actual B04 block and coarse schedule is separate.
        private static bool B06VentTrial => B04Field("B04_AFFINE", "v3-b06-vent");
        private static bool B06FanLongTrial => B06VentTrial && B04Field("B04_ARM","FanLong");
        private static bool B06VentAggregateTrial => B06VentTrial && (B04Field("B04_ARM","OpenAggregate") || B04Field("B04_ARM","CycleAggregate"));
        private bool B04Requested => (B04Field("B04_AFFINE", "v1") || B04Field("B04_AFFINE", "v2") || B06VentTrial)
            && (ActiveCoupledDiagnosticsIdentity != null || ActiveRegressionSolveTrace != null);
        private bool B04ActiveRequested => B04Requested && GuardedPortRequest("B04_ARM") != "R09";
        private DuctNetwork b04PendingNetwork;
        private long b04PendingOrdinal, b04PendingGeneration;
        private const double B04FirstTrialPressurePa = 500d, B04FlowLimitQ = 40d, B04TransportLimitQ = 4d;
        // 0013 direct reference exceeded the first-trial screen on a closed
        // nonducted support. Only the exact joint B-v4 measurement may use
        // the existing core hard cap; no change to passive or default paths.
        private static bool B04SourceEnvelope => B06VentTrial || (B04Field("B04_AFFINE","v2") && B04Field("B04_SOURCE_ENVELOPE","1"));
        private static double B04PressureLimitPa => B04SourceEnvelope ? GuardedPortBlock.MaxPa : B04FirstTrialPressurePa;
        // 0015: one explicit, fixture-bounded fixed relaxation trial. Reuse
        // the upstream fixedOmega option; never write a global/user setting.
        private const float B04TrialOmega = 1.65f;
        private static bool B04FixedOmegaTrial => B06VentTrial || B04Field("B04_FIXED_OMEGA","1.65");

        private static void B04Need(bool ok, string why)
        { if (!ok) throw new InvalidOperationException("B04Affine: " + why); }
        private static string B04Root() => GuardedPortRequest("ROOT");
        private static bool B04Field(string key, string expected) => GuardedPortRequest(key) == expected;
        private void B04Validate(int iterations, LocalAtmosphereSettings settings, ExperimentalDuctSolverMode mode)
        {
            string root = B04Root(), arm = GuardedPortRequest("B04_ARM");
            bool inactive = arm == "R09";
            B04Need(string.IsNullOrEmpty(GuardedPortRequest("B05_JET_FAULT")),"B05 fault outside B05 scope");
            string fault = GuardedPortRequest("B04_FAULT");
            B04Need(string.IsNullOrEmpty(fault) || (arm=="R06" && B04SourceEnvelope && B04FixedOmegaTrial
                && (fault=="AfterUpdate" || fault=="AfterRecord")
                && string.IsNullOrEmpty(GuardedPortRequest("B04_ENVELOPE_DIAG"))), "fault outside bounded R06 scope");
            B04Need(string.IsNullOrEmpty(GuardedPortRequest("B04_SOURCE_ENVELOPE"))
                || (!inactive && B04SourceEnvelope), "source-envelope request outside joint active scope");
            B04Need(string.IsNullOrEmpty(GuardedPortRequest("B04_FIXED_OMEGA"))
                || (!inactive && B04SourceEnvelope && B04FixedOmegaTrial), "fixed omega outside joint active source-envelope scope");
            B04Need(B04Requested && !B06Trial && !B05Trial && string.IsNullOrEmpty(GuardedPortRequest("B05_CONTROL_ROWS")) && !DynamicGuardedRequested && !B03bLiveOwned && iterations == 24
                && settings.CompressibleSolver >= .5f && UseEnclosureDeflation && ChokeEvery == 4 && DeflationEvery == 8
                && !ExperimentalMultiAggregateBasis && !FrozenPostSmoothActive && nozzlePumps.Count == 0
                && B04Field("OPERATION", "run") && B04Field("PROFILE", "Off") && B04Field("WARMUP", "0")
                && B04Field("MEASURE", B06FanLongTrial ? "350" : "40") && B04Field("ROOM_WIDTH", "12") && B04Field("ROOM_HEIGHT", "12")
                && B04Field("CORRIDOR_LENGTH", "9") && B04Field("CORRIDOR_WIDTH", "1")
                && B04Field("DUCT_PRESSURE_PA", "200") && B04Field("LOBE_PRESSURE_DIFFERENCE_PA", "200")
                && !string.IsNullOrEmpty(root) && File.Exists(Path.Combine(root, "ao-regression.marker"))
                && File.ReadAllText(Path.Combine(root, "ao-regression.marker")).Trim() == "ao-regression-v1", "isolated scope");
            foreach (string flag in new[]{"MATRIX_TRACE","FROZEN_PRESSURE","FROZEN_COUPLED","FROZEN_POST_SMOOTH",
                "FROZEN_TERMINAL_PROJECTION","ATMOSPHERIC_CORRECTION","VENT_TRANSITION","MULTI_AGGREGATE",
                "TEMPORAL_PROBE","E4_TIMING","C_BASE_SWEEP","GUARDED_PORT","B03B_OBSERVE","B03B_MANUFACTURED",
                "B03B_LIVE","B03B_TRANSPORT","B03B_WEIGHTED_JACOBI","DYNAMIC_PORT","B04_CONTROL_ROWS"})
                B04Need(flag == "B04_CONTROL_ROWS" ? string.IsNullOrEmpty(GuardedPortRequest(flag)) : B04Field(flag,"0"), "incompatible probe " + flag);
            B04Need(B04Field("NATIVE_PROBE","None") && B04Field("STIFFNESS_DIVISOR","0") && B04Field("JACOBI_SWEEPS","0"), "override");
            if (inactive)
            {
                B04Need(B04Field("B04_AFFINE", "v1") && mode == ExperimentalDuctSolverMode.CoupledCoarse && B04Field("SOLVER","CoupledCoarse")
                    && B04Field("FIXTURE","C") && B04Field("SCENARIO","R09") && ActiveRegressionSolveTrace != null
                    && string.Equals(GuardedPortRequest("BASE_SHA256"),"66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D",StringComparison.OrdinalIgnoreCase), "R09 scope");
                return;
            }
            if (B06VentTrial)
            {
                B06ValidateVentRequest(arm,mode);
                return;
            }
            B04Need((arm == "R05" || arm == "R06" || arm == "R07" || arm == "R08")
                && mode == ExperimentalDuctSolverMode.RhsOnly && B04Field("SOLVER","RhsOnly")
                && B04Field("FIXTURE","B") && B04Field("SCENARIO","Default") && ActiveCoupledDiagnosticsIdentity != null
                && string.Equals(GuardedPortRequest("BASE_SHA256"),"989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD",StringComparison.OrdinalIgnoreCase)
                && B04Field("VENT_SCHEDULE","0:0") && B04Field("FAN_SCHEDULE",arm == "R08" ? "0:0" : "0:100")
                && B04Field("DOOR_SCHEDULE",arm == "R05" ? "0:0,10:1,30:0" : "0:0")
                && B04Field("GRILLE_PORT",arm == "R07" ? "outside" : "insideA")
                && B04Field("GRILLE_SCHEDULE",arm == "R06" || arm == "R07" ? "0:1,10:0,30:1" : "0:1")
                && B04Field("DUCT_SCHEDULE",arm == "R08" ? "0:1,10:0,30:1" : "0:1"), "B v4 schedule/scope");
        }

        // Explicit B06 regression-only protocol; do not admit arbitrary schedules.
        private void B06ValidateVentRequest(string arm,ExperimentalDuctSolverMode mode)
        {
            string vent=arm=="Open" || arm=="OpenAggregate" ? "0:1" : arm=="Cycle" || arm=="CycleAggregate" ? "0:0,10:1,30:0" : "0:0";
            string fan=B06FanLongTrial ? "0:0,50:10,100:50,150:100,250:0" : arm=="FanRamp" ? "0:0,8:10,16:50,24:100,32:0" : "0:0";
            B04Need((arm=="Closed" || arm=="Open" || arm=="Cycle" || arm=="FanRamp" || B06VentAggregateTrial || B06FanLongTrial)
                && Width==250 && Height==250 && mode==ExperimentalDuctSolverMode.RhsOnly
                && ActiveCoupledDiagnosticsIdentity!=null && B04Field("SOLVER","RhsOnly")
                && B04Field("FIXTURE","B") && B04Field("SCENARIO","Default")
                && string.Equals(GuardedPortRequest("BASE_SHA256"),"989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD",StringComparison.OrdinalIgnoreCase)
                && B04Field("VENT_SCHEDULE",vent) && B04Field("FAN_SCHEDULE",fan)
                && B04Field("DOOR_SCHEDULE","0:0") && B04Field("GRILLE_PORT","insideA")
                && B04Field("GRILLE_SCHEDULE","0:1") && B04Field("DUCT_SCHEDULE","0:1"), "B06 vent request scope");
            foreach(string flag in new[]{"B04_FAULT","B04_SOURCE_ENVELOPE","B04_FIXED_OMEGA","B04_ENVELOPE_DIAG","B05_AFFINE","B06_PROJECTION"})
                B04Need(string.IsNullOrEmpty(GuardedPortRequest(flag)),"B06 vent conflicting protocol "+flag);
        }
        private void B06RequireVentBasis(DuctNetwork net,CoupledCoarseSystem basis,long ordinal)
        {
            bool open=B06VentOpen(ordinal);
            B04Need(net.NodeCount==42 && net.ComponentCount==1 && net.Grilles.Length==4
                && net.Fans.Length==1 && net.Skies.Length==0 && basis!=null && basis.Groups.Length==3,
                "B06 B-v4 prepared basis");
            int[] expected={2346,2355,4846,7346};
            var seen=new HashSet<int>();
            for(int g=0;g<net.Grilles.Length;g++)
            {
                int c=net.Grilles[g].Port, k=Array.IndexOf(expected,c), group=basis.PortGroup[g];
                B04Need(k>=0 && seen.Add(c) && net.GrilleIsOpen(g) && net.GrilleComponent[g]==0,
                    "B06 B-v4 port ownership");
                if(k==1) B04Need(group==-1,"B06 outside exclusion");
                else B04Need(group>=0 && group<basis.Groups.Length
                    && Array.IndexOf(basis.Groups[group].Cells,c)>=0
                    && basis.Groups[group].Cells.Length==(k==3?(open?31:15):35),"B06 actual vent support");
            }
        }

        private static bool B06VentOpen(long ordinal)
        {
            string arm=GuardedPortRequest("B04_ARM");
            return arm=="Open" || arm=="OpenAggregate" ||
                ((arm=="Cycle" || arm=="CycleAggregate") && ordinal>10 && ordinal<=30);
        }

        // Read the existing complete-enclosure duct membership from the
        // native aggregate cache. No new eligibility or geometry predicate.
        private int[][] B06NativeDuctPartition(int[] cells)
        {
            B04Need(cells!=null && cells.Length>0 && cells.Length<=GuardedPortBlock.MaxCoarseCells &&
                enclosureOf!=null && enclosureOf.Length==Size && aggregateOf!=null && aggregateOf.Length==Size &&
                aggregateCells!=null && aggregateStart.Count==aggregateCount.Count,
                "native aggregate cache");
            B04Need(cells[0]>=0 && cells[0]<Size,"native duct support cell");
            int enclosure=enclosureOf[cells[0]];
            B04Need(enclosure>0 && enclosure<enclosureCount.Count && enclosureCount[enclosure]==cells.Length,
                "native complete duct enclosure");
            var ids=new SortedSet<int>();
            foreach(int cell in cells)
            {
                B04Need(cell>=0 && cell<Size && enclosureOf[cell]==enclosure &&
                    aggregateOf[cell]>0 && aggregateOf[cell]<aggregateCount.Count,"native aggregate owner");
                ids.Add(aggregateOf[cell]);
            }
            var parts=new List<int[]>();
            foreach(int id in ids)
            {
                int start=aggregateStart[id],count=aggregateCount[id];
                B04Need(start>=0 && count>0 && count<=cells.Length && start<=aggregateCells.Length-count,
                    "native aggregate range");
                var members=new int[count]; Array.Copy(aggregateCells,start,members,0,count); Array.Sort(members);
                foreach(int cell in members)
                    B04Need(cell>=0 && cell<Size && aggregateOf[cell]==id && enclosureOf[cell]==enclosure,
                        "native reverse aggregate owner");
                parts.Add(members);
            }
            return parts.ToArray();
        }
        // Both accepted refinement protocols now use the same native partition
        // reader and detached mixed assembly. Keep fixture-specific admission
        // and the exact historical support sizes; no new activation here.
        private int[][] B06JointAggregateGroups(CoupledCoarseSystem basis,
            RestrictedAtmosphericSupport.Decision[] atmospheric,long ordinal)
        {
            B04Need(basis!=null && atmospheric!=null,"native joint aggregate input");
            var duct=Array.ConvertAll(basis.Groups,g=>g.Cells);
            var parts=Array.ConvertAll(duct,B06NativeDuctPartition);
            bool ventTrial=B06VentAggregateTrial,open=ventTrial && B06VentOpen(ordinal);
            int targets=0;
            for(int groupIndex=0;groupIndex<duct.Length;groupIndex++)
            {
                if(!open || Array.IndexOf(duct[groupIndex],7346)<0)
                {
                    B04Need(parts[groupIndex].Length==1,"unexpected fixture duct partition");
                    continue;
                }
                targets++;
                B04Need(duct[groupIndex].Length==31 && parts[groupIndex].Length==3,"vent native aggregate count");
                int rooms=0,vent=0,ported=0;
                foreach(int[] members in parts[groupIndex])
                {
                    if(members.Length==15) { rooms++; if(Array.IndexOf(members,7346)>=0) ported++; }
                    else if(members.Length==1 && members[0]==7345) vent++;
                    else B04Need(false,"unexpected vent aggregate shape");
                }
                B04Need(rooms==2 && vent==1 && ported==1,"vent native aggregate partition");
            }
            B04Need(targets==(open?1:0),"vent refinement target count");
            if(ventTrial)
                foreach(var decision in atmospheric) B04Need(decision.Aggregates.Length==1,"vent atmospheric partition");
            var groups=AffineDynamicSolve.BuildJointAggregateBasis(Size,duct,parts,
                Array.ConvertAll(atmospheric,d=>d.Cells),Array.ConvertAll(atmospheric,d=>d.Aggregates));
            int total=0; foreach(var members in groups) total+=members.Length;
            B04Need(ventTrial ? groups.Length==(open?6:5) && total==(open?264:263) :
                duct.Length==1 && atmospheric.Length==2 && groups.Length==13 && total==495,
                "joint aggregate fixture bounds");
            return groups;
        }
        private void B06RequireJointAggregateGroups(CoupledCoarseSystem basis,
            RestrictedAtmosphericSupport.Decision[] atmospheric,long ordinal,int[][] expected)
        {
            var current=B06JointAggregateGroups(basis,atmospheric,ordinal);
            B04Need(current.Length==expected.Length,"joint aggregate count changed inside solve");
            for(int groupIndex=0;groupIndex<current.Length;groupIndex++)
                B04Need(DynamicStateCheckpoint.Equal(current[groupIndex],expected[groupIndex]),"joint aggregate changed inside solve");
        }

        // A's existing strict support selector owns eligibility; no new region
        // predicate and no second independent correction on the same cells.
        private RestrictedAtmosphericSupport.Decision[] B04AtmosphericBasis(float[] physicalX,float[] physicalZ,CoupledCoarseSystem basis)
        {
            var groups = new List<RestrictedAtmosphericSupport.Decision>();
            foreach(var d in ClassifyAtmosphericSupports(physicalX,physicalZ,basis))
                if(d.Eligible) groups.Add(d);
            return groups.ToArray();
        }
        private void B04RequireAtmosphericBasis(float[] physicalX,float[] physicalZ,CoupledCoarseSystem basis,
            RestrictedAtmosphericSupport.Decision[] expected)
        {
            if(expected==null)return;
            var current=B04AtmosphericBasis(physicalX,physicalZ,basis);
            B04Need(current.Length==expected.Length,"atmospheric support count changed inside solve");
            for(int i=0;i<current.Length;i++)
            {
                B04Need(current[i].Enclosure==expected[i].Enclosure && DynamicStateCheckpoint.Equal(current[i].Cells,expected[i].Cells),
                    "atmospheric support changed inside solve");
                if(B06R10Trial || B06VentAggregateTrial)
                {
                    B04Need(current[i].Aggregates.Length==expected[i].Aggregates.Length,
                        "joint atmospheric aggregate count changed inside solve");
                    for(int g=0;g<current[i].Aggregates.Length;g++)
                        B04Need(DynamicStateCheckpoint.Equal(current[i].Aggregates[g],expected[i].Aggregates[g]),
                            "joint atmospheric aggregate membership changed inside solve");
                }
            }
        }
        private LocalAtmosphereSolverPath SolveAffineNative(int iterations,LocalAtmosphereSettings settings,float sky,
            float h,float dt,float toSolver,float k,float[] alpha,float[] beta,float[] pn,float[] rhs,ExperimentalDuctSolverMode mode,
            float[] physicalX,float[] physicalZ)
        {
            try { return SolveAffineNativeCore(iterations,settings,sky,h,dt,toSolver,k,alpha,beta,pn,rhs,mode,physicalX,physicalZ); }
            catch { AbandonDynamicPreparation(); throw; }
        }
        private LocalAtmosphereSolverPath SolveAffineNativeCore(int iterations,LocalAtmosphereSettings settings,float sky,
            float h,float dt,float toSolver,float k,float[] alpha,float[] beta,float[] pn,float[] rhs,ExperimentalDuctSolverMode mode,
            float[] physicalX,float[] physicalZ)
        {
            bool projection=B06Requested;
            bool boundary=B05Requested;
            if(projection) B06Validate(iterations,settings,mode);
            else if(boundary) B05Validate(iterations,settings,mode); else B04Validate(iterations,settings,mode);
            bool joint=projection || boundary || B06VentTrial || B04Field("B04_AFFINE","v2");
            double pressureLimit=projection?2000d:boundary?B05PressureLimitPa:B04PressureLimitPa;
            double flowLimit=projection?.1d:boundary?B05FlowLimitQ:B04FlowLimitQ;
            double recordLimit=projection?.1d:boundary?B05RecordLimitQ:B04TransportLimitQ;
            B04Need(joint ? physicalX!=null && physicalZ!=null : physicalX==null && physicalZ==null,"physical face capture policy");
            if (!boundary && B04Field("B04_ARM","R09"))
            {
                B04Need(!HasActiveDuctCoupling() && dynamicPreparationLease == null,"inactive dispatch must not acquire affine lease");
                long ordinal=ActiveRegressionSolveTrace.Completed+1L;
                var path=SolveLegacyCompressibleIterations(iterations,settings,sky,h,dt,toSolver,k,alpha,beta,pn,rhs);
                var b=B04Header("ao.b04.inactive.v1",ordinal); b.Append(",\"path\":"); MatrixTraceString(b,path.ToString());
                GuardedWriteEvidence(B04Path("inactive",ordinal),b.Append('}').ToString());
                return path;
            }
            var net=Ducts; var session=System.Threading.Volatile.Read(ref coupledDiagnosticSession);
            B04Need(session!=null && session.Enabled && b04PendingNetwork==null && HasActiveDuctCoupling()
                && net!=null && net.Prepared && !net.Recorded
                && net.RegressionImpedanceDivisor==1 && Size<=GuardedPortBlock.MaxCells,"active preparation/previous Finish");
            if(projection) B06RequirePassive(net);
            else if(boundary) B05RequirePreparedBoundary(net);
            else B04Need(net.Grilles.Length==4 && net.Skies.Length==0 && net.Fans.Length==1,"B04 topology");
            foreach(var g in net.Grilles) B04Need(g.Floor,"unsupported non-floor grille");
            var run=session.Begin();
            B04Need(projection?run.Ordinal==1 && run.Sampled:run.Ordinal>=1 && run.Ordinal<=(B06FanLongTrial?350:40),"measurement ordinal");
            string fault=GuardedPortRequest(boundary?"B05_JET_FAULT":"B04_FAULT");
            bool jetFault=boundary && !string.IsNullOrEmpty(fault);
            NozzlePump[] faultPumps=null; float[] faultBefore=null, faultRequested=null;
            List<float[]> faultProposals=null;
            bool inject=!string.IsNullOrEmpty(fault);
            bool overflowRequested=boundary && B06R10Trial && B04Field("B06_AGGREGATE_OVERFLOW","1");
            bool admissionWitness=boundary && B08R01Trial;
            bool detachedWitness=admissionWitness && B08R01DetachedTrial;
            bool firstTransport=boundary && B08R01TransportTrial && run.Ordinal==1;
            int[][] overflowOriginal=null,overflowProposal=null;
            B04Need(!(inject || overflowRequested || admissionWitness) || run.Ordinal==1,"fault ordinal");
            int updatesCompleted=0;
            var pressureBefore=new DynamicStateCheckpoint();
            pressureBefore.ArraySlot(()=>Pressure.Read); pressureBefore.ArraySlot(()=>Pressure.Write);
            pressureBefore.ArraySlot(()=>net.Fs); pressureBefore.ArraySlot(()=>net.FRecorded); pressureBefore.ArraySlot(()=>net.PortEvalUnits);
            pressureBefore.ArraySlot(()=>ductPort,v=>ductPort=v); pressureBefore.ArraySlot(()=>ductEval,v=>ductEval=v); pressureBefore.ArraySlot(()=>ductShift,v=>ductShift=v);
            pressureBefore.Scalar(()=>net.Recorded,v=>net.Recorded=v); pressureBefore.Scalar(()=>ductLastWasCoarse,v=>ductLastWasCoarse=v);
            pressureBefore.Scalar(()=>LastSolveSweeps,v=>LastSolveSweeps=v);
            var coefficientsBefore=DynamicChokeCheckpoint(beta,rhs);
            var immutable=new DynamicStateCheckpoint();
            bool recordStarted=false, published=false; long serial=0; string pathEvidence=B04Path("record",run.Ordinal);
            MemoryStream b06Buffer=null; BinaryWriter b06Proof=null;
            var b06Updates=projection?new List<string>():null;
            string b06Terminal=null;
            B07Mark(0);
            try
            {
                B04Need(!File.Exists(pathEvidence) && !File.Exists(pathEvidence+".tmp"),"duplicate Record evidence");
                serial=AcquireDynamicPreparation(net);
                var omega=EnsureSorOmegaMap(sky,B04FixedOmegaTrial?B04TrialOmega:settings.CompressibleSorOmega,
                    Math.Max(0f,settings.CompressibleSorOmegaScale),iterations);
                if(B04FixedOmegaTrial)
                    B04Need(Array.TrueForAll(omega,value=>value==B04TrialOmega),"fixed omega map mismatch");
                immutable.ArraySlot(()=>ObstacleMask); immutable.ArraySlot(()=>alpha); immutable.ArraySlot(()=>pn); immutable.ArraySlot(()=>omega);
                immutable.ArraySlot(()=>RoofMask); immutable.ArraySlot(()=>enclosureOf); immutable.ArraySlot(()=>enclosureHole);
                immutable.ArraySlot(()=>chokeBaseX); immutable.ArraySlot(()=>chokeBaseZ); immutable.ArraySlot(()=>chokeBaseSky);
                immutable.ArraySlot(()=>VelocityX.Read); immutable.ArraySlot(()=>VelocityZ.Read); immutable.ArraySlot(()=>Temperature.Read);
                if(boundary)
                {
                    // Sky-specific preparation data is immutable until Finish.
                    // The existing lease also checks the represented Y/F0.
                    immutable.ArraySlot(()=>net.SkyOpen); immutable.ArraySlot(()=>net.SkyWindHeadPa);
                    immutable.ArraySlot(()=>net.SkyKey); immutable.ArraySlot(()=>net.SkyGrille);
                    immutable.ArraySlot(()=>net.SkyQ);
                }
                // The admitted manufactured pump stays unchanged during the detached
                // solve. Publish its terminal rate only with the pressure/Record transaction.
                NozzlePump nozzle=null;
                bool realJet=boundary && B05JetTrial;
                NozzlePump[] jetPumps=realJet?nozzlePumps.ToArray():null;
                List<float[]> jetRates=realJet?new List<float[]>():null;
                float[] jetRate=null;
                if(realJet)
                {
                    B05CaptureRealJetIdentity(immutable,pressureBefore,jetPumps);
                    if(jetFault)
                    {
                        faultPumps=jetPumps; faultBefore=Array.ConvertAll(jetPumps,p=>p.Rate);
                        faultRequested=Array.ConvertAll(jetPumps,p=>p.Requested); faultProposals=jetRates;
                    }
                }
                else if(boundary && B05NozzleTrial)
                {
                    nozzle=B05RequireR12Pump(net);
                    var captured=nozzle;
                    if(captured.InletCells!=null)immutable.ArraySlot(()=>captured.InletCells);
                    if(captured.InletWeights!=null)immutable.ArraySlot(()=>captured.InletWeights);
                    pressureBefore.Scalar(()=>captured.Rate,v=>captured.Rate=v);
                }
                bool positive=boundary && B05PositiveTrial;
                List<float> nozzleRates=positive?new List<float>():null;
                float nozzleRate=positive?NozzleLoadedRate(nozzle,Pressure.Read):0f;
                if(positive)nozzleRates.Add(nozzleRate);
                float[] effectiveRhs=positive?NozzleSourceRhs(rhs,nozzle,nozzleRate):rhs;
                B07Mark(1);
                string skip; var basis=BuildCoupledCoarseSystem(net,Pressure.Read,out skip);
                if(boundary) B05RequireDuctBasis(basis,skip);
                else B04Need(basis!=null && basis.Groups.Length>0,"expected eligible support: "+skip);
                if(B06VentTrial) B06RequireVentBasis(net,basis,run.Ordinal);
                var groups=basis==null?new int[0][]:Array.ConvertAll(basis.Groups,g=>(int[])g.Cells.Clone());
                RestrictedAtmosphericSupport.Decision[] atmospheric=null;
                if(joint)
                {
                    // Existing preparation owns the current enclosure/aggregate cache.
                    // R10 and B-v4 vent trials exposed slow differential modes.
                    // Only those bounded protocols use the shared native aggregate partition.
                    // No overlapping basis, new geometry classifier or relaxed cap.
                    atmospheric=B04AtmosphericBasis(physicalX,physicalZ,basis);
                    int ductGroupCount=groups.Length;
                    if(B06R10Trial || B06VentAggregateTrial)
                    {
                        groups=B06JointAggregateGroups(basis,atmospheric,run.Ordinal);
                        if(overflowRequested)
                        {
                            // Regression-only manufactured partition. Preserve the exact
                            // admitted 495 cells; split one actual atmospheric indicator
                            // into five nonempty disjoint subsets. Exercise the real cap
                            // in the shared assembler while the Native owner holds its lease.
                            B04Need(groups.Length==13 && atmospheric.Length==2 &&
                                atmospheric[0].Aggregates.Length==1 && groups[1].Length==163 &&
                                DynamicStateCheckpoint.Equal(groups[1],atmospheric[0].Aggregates[0]),
                                "overflow probe expected R10 partition");
                            overflowOriginal=groups;
                            var overflowParts=Array.ConvertAll(atmospheric,d=>d.Aggregates);
                            var splitMembers=groups[1];
                            var splitParts=new int[5][];
                            for(int splitIndex=0;splitIndex<4;splitIndex++)splitParts[splitIndex]=new[]{splitMembers[splitIndex]};
                            splitParts[4]=new int[splitMembers.Length-4];
                            Array.Copy(splitMembers,4,splitParts[4],0,splitParts[4].Length);
                            overflowParts[0]=splitParts;
                            var proposalList=new List<int[]>();
                            proposalList.Add(groups[0]); proposalList.AddRange(splitParts);
                            for(int proposalIndex=2;proposalIndex<groups.Length;proposalIndex++)proposalList.Add(groups[proposalIndex]);
                            overflowProposal=proposalList.ToArray();
                            B04Need(overflowProposal.Length==GuardedPortBlock.MaxCoarseGroups+1,"overflow probe group count");
                            var overflowDuct=Array.ConvertAll(basis.Groups,g=>g.Cells);
                            // No mutation of native aggregate cache or any physical field.
                            AffineDynamicSolve.BuildJointAggregateBasis(Size,overflowDuct,
                                Array.ConvertAll(overflowDuct,B06NativeDuctPartition),
                                Array.ConvertAll(atmospheric,d=>d.Cells),overflowParts);
                            throw new InvalidOperationException("B06 aggregate overflow unexpectedly accepted");
                        }
                    }
                    else
                    {
                        var joined=new List<int[]>(groups);
                        foreach(var d in atmospheric)joined.Add((int[])d.Cells.Clone());
                        groups=joined.ToArray();
                    }
                    int total=0; foreach(var cells in groups)total+=cells.Length;
                    B04Need((projection || boundary || atmospheric.Length>0) &&
                        groups.Length<=GuardedPortBlock.MaxCoarseGroups && total<=GuardedPortBlock.MaxCoarseCells,
                        "joint basis bounds/eligibility");
                    if(B06R10Trial)
                        B04Need(ductGroupCount==1 && atmospheric.Length==2 && groups.Length==13 && total==495,
                            "R10 expected native aggregate support");
                }
                // Null, not an empty array, is the core's no-coarse contract.
                if(groups.Length==0) groups=null;
                var extraBlock=boundary?B05OpenBlockCells(net,groups):null;
                var response=CaptureDynamicResponse(net).Capture();
                Action require=()=> { RequireDynamicPreparation(net);
                    B04Need(immutable.Matches(),"fixed input/topology changed");
                    if(realJet)
                    {
                        B05RequireRealJet(net);
                        B04Need(jetPumps.Length==nozzlePumps.Count,"real jet count changed");
                        for(int j=0;j<jetPumps.Length;j++)B04Need(ReferenceEquals(jetPumps[j],nozzlePumps[j]),"real jet identity changed");
                    }
                    else if(boundary && B05NozzleTrial)
                        B04Need(ReferenceEquals(nozzle,B05RequireR12Pump(net)),"nozzle identity changed");
                    else
                    {
                        B04Need(nozzlePumps.Count==0,"unexpected nozzle");
                        if(boundary) B05RequirePreparedBoundary(net);
                    } };
                require(); DynamicCheckChoke(beta);
                var input=new GuardedPortBlock.Input {Width=Width,Height=Height,Sweeps=iterations,Pressure=Pressure.Read,
                    Mask=ObstacleMask,Alpha=alpha,Beta=beta,Pn=pn,Rhs=effectiveRhs,X=FaceOpenX,Z=FaceOpenZ,Omega=omega,
                    CoarseGroups=groups,AdditionalBlockCells=extraBlock,PressureLimitPa=pressureLimit,FlowLimitQ=flowLimit,
                    DiscardPortStoreFloorTrial=B06FanLongTrial && B04Field("B07B_PACING","PreTickV1")};
                if(realJet)
                {
                    jetRate=B05JetRates(input,response,jetPumps,Pressure.Read,rhs);jetRates.Add(jetRate);
                    effectiveRhs=B05JetSourceRhs(rhs,jetPumps,jetRate);input.Rhs=effectiveRhs;
                }
                // Selected affine receipts only; no state mutation and no extra solve.
                var epochAudit=(projection || boundary) && !inject && B04Selected(run.Ordinal)?new List<string>():null;
                var initialFlow=(double[])net.Fs.Clone();
                if(projection)
                {
                    B06RequirePassive(net);
                    b06Buffer=new MemoryStream(); b06Proof=new BinaryWriter(b06Buffer);
                    // Distinct outer magic; reuse the retained passive field encoding only.
                    b06Proof.Write(0x42303631);
                    var witness=new GuardedPortBlock.Input { Width=Width,Height=Height,Sweeps=iterations,
                        Pressure=Pressure.Read,Mask=ObstacleMask,Alpha=alpha,Pn=pn,Ports=Array.ConvertAll(net.Grilles,g=>g.Port),
                        Y=MatrixTracePortMatrix(net),F0=(double[])net.F0s.Clone(),InitialFlow=initialFlow,CoarseGroups=groups };
                    B03bCandidateWriteInitial(b06Proof,B04Root(),witness,h,dt,toSolver,k,beta,rhs,net);
                }
                if(admissionWitness)
                {
                    // Record the original 20Q initial contract before any trial override.
                    require();
                    B08WriteInitialAdmission(run.Ordinal,serial,net,response,input,initialFlow,recordLimit,dt);
                    require();
                    if(!detachedWitness)
                        throw new InvalidOperationException("B08 R01 admission witness stop before sweep");
                    B04Need(run.Ordinal==1 && input.FlowLimitQ==B05FlowLimitQ
                        && input.PressureLimitPa==B05PressureLimitPa && recordLimit==B05RecordLimitQ
                        && !recordStarted && !published && !net.Recorded && dynamicPreparationReceipt==null,
                        "B08 detached scope/entry");
                    // Only this local Input is changed. Run copies it into the guarded
                    // detached solver/epoch. All other guards and live settings stay unchanged.
                    input.FlowLimitQ=B08DetachedFlowLimitQ;
                }
                if(firstTransport)
                {
                    B04Need(input.FlowLimitQ==B05FlowLimitQ && input.PressureLimitPa==B05PressureLimitPa
                        && recordLimit==B05RecordLimitQ && !recordStarted && !published && !net.Recorded
                        && dynamicPreparationReceipt==null && B04Field("B07B_PACING","PreTickV1"),
                        "B08 first transport scope/entry");
                    input.FlowLimitQ=B08DetachedFlowLimitQ;
                }
                B07Mark(2);
                var result=AffineDynamicSolve.Run(input,serial,()=>CaptureDynamicResponse(net),require,initialFlow,u=>{
                    long b07EpochStart=B07DetailStamp();
                    B04Need(GuardedSame(u.X,FaceOpenX)&&GuardedSame(u.Z,FaceOpenZ)&&GuardedSame(u.Beta,beta)&&GuardedSame(u.Rhs,effectiveRhs),"live/scratch epoch mismatch");
                    DynamicRequireUpdateState(beta,chokeCandidateStamp);
                    var baseBefore=epochAudit==null?null:(float[])rhs.Clone();
                    var updatePressure=u.CopyPressure();
                    if(projection)
                        b06Updates.Add(DynamicUpdateActual(updatePressure,beta,rhs,h,dt,toSolver,k,u.CompletedSweeps,false,b06Proof));
                    else DynamicApplyChoke(updatePressure,beta,rhs,h,dt,toSolver,k,_=>{});
                    B04RequireAtmosphericBasis(physicalX,physicalZ,basis,atmospheric);
                    if(B06R10Trial || B06VentAggregateTrial) B06RequireJointAggregateGroups(basis,atmospheric,run.Ordinal,groups);
                    if(realJet)
                    {
                        jetRate=B05JetRates(input,response,jetPumps,updatePressure,rhs);jetRates.Add(jetRate);
                        effectiveRhs=B05JetSourceRhs(rhs,jetPumps,jetRate);
                    }
                    else if(positive)
                    {
                        nozzleRate=NozzleLoadedRate(nozzle,updatePressure);
                        nozzleRates.Add(nozzleRate);
                        effectiveRhs=NozzleSourceRhs(rhs,nozzle,nozzleRate);
                    }
                    long b07AuditStart=B07DetailStamp();
                    if(epochAudit!=null)
                        epochAudit.Add(B05EpochAudit(u,FaceOpenX,FaceOpenZ,beta,effectiveRhs,baseBefore,rhs));
                    B07DetailElapsed(b07AuditStart,true);
                    Array.Copy(FaceOpenX,u.X,Size); Array.Copy(FaceOpenZ,u.Z,Size); Array.Copy(beta,u.Beta,Size); Array.Copy(effectiveRhs,u.Rhs,Size);
                    updatesCompleted++;
                    B07DetailElapsed(b07EpochStart,false);
                },(p,f)=>{ net.EvaluateFlows(p,f,null); if(projection) B03bLiveCheckPressure(p,net.PaPerUnit,"B06 affine evaluation"); },
                    fault=="AfterUpdate"?DynamicGuardedSolve.Fault.AfterUpdate:DynamicGuardedSolve.Fault.None,B07CoreObserver(),B07EvaluationObserver());
                B07Mark(3);
                var final=result.Solve.Final;
                require(); DynamicCheckChoke(beta);
                B04RequireAtmosphericBasis(physicalX,physicalZ,basis,atmospheric);
                if(B06R10Trial || B06VentAggregateTrial) B06RequireJointAggregateGroups(basis,atmospheric,run.Ordinal,groups);
                if(joint)
                {
                    int corrections=0;
                    foreach(var window in result.Solve.Windows) foreach(var frame in window.Solve.Frames)
                    {
                        if(frame.CoarseRows==null)continue;
                        int row=0;
                        for(int g=0;g<groups.Length;g++) foreach(int c in groups[g])
                        {
                            B04Need(row<frame.CoarseRows.Length && frame.CoarseRows[row][0]==c && frame.CoarseRows[row][1]==g,
                                "joint correction membership"); row++;
                        }
                        B04Need(row==frame.CoarseRows.Length,"joint correction coverage"); corrections++;
                    }
                    B04Need(corrections==(groups==null?0:3),"joint correction cadence");
                }
                B04Need(result.Generation==serial && pressureBefore.Matches() && GuardedSame(final.X,FaceOpenX)
                    && GuardedSame(final.Z,FaceOpenZ)&&GuardedSame(final.Beta,beta)&&GuardedSame(final.Rhs,effectiveRhs),"terminal represented state");
                var exact=new double[net.Grilles.Length]; net.EvaluateFlows(final.Pressure,exact,null);
                B04Need(GuardedSame(exact,result.FullFlow),"terminal exact flow");
                if(projection)
                {
                    B03bLiveCheckSample(net,final.Pressure,exact,3,iterations);
                    var probe=DynamicChokeCheckpoint(beta,rhs);
                    try { b06Terminal=DynamicUpdateActual(final.Pressure,beta,rhs,h,dt,toSolver,k,iterations,true,b06Proof); }
                    finally { probe.Restore(); }
                    B04Need(probe.Matches() && pressureBefore.Matches() && immutable.Matches(),"B06 terminal probe restoration");
                }
                if(detachedWitness)
                {
                    // Export the rejected candidate before applying the unchanged terminal
                    // flow screen. A screen failure is NOT the expected diagnostic stop.
                    B08WriteDetachedTerminal(run.Ordinal,serial,net,response,result,exact,recordLimit,dt);
                    require();
                    B04Need(pressureBefore.Matches() && !net.Recorded && dynamicPreparationReceipt==null
                        && !recordStarted && !published,"B08 detached terminal changed live pressure/Record");
                }
                if(B08R01TransportTrial)
                    B04Need(final.FlowLimitQ==(firstTransport?B08DetachedFlowLimitQ:B05FlowLimitQ)
                        && final.PressureLimitPa==B05PressureLimitPa && recordLimit==B05RecordLimitQ,
                        "B08 first-only terminal policy");
                foreach(double f in exact) B04Need(Math.Abs(f)/net.FPerQ<=recordLimit,"terminal flow exceeds transport screen");
                if(admissionWitness)
                    throw new InvalidOperationException("B08 R01 detached witness stop before Record");
                float terminalLaw=positive?NozzleLoadedRate(nozzle,final.Pressure):0f;
                B04Need(!positive || (nozzleRates.Count==7 && Math.Abs(terminalLaw-nozzleRate)<=B05RateDefectLimit
                    && GuardedSame(final.Rhs,NozzleSourceRhs(rhs,nozzle,nozzleRate))),"terminal nozzle rate/source mismatch");
                if(realJet)
                {
                    B04Need(jetRates.Count==7 && GuardedSame(final.Rhs,B05JetSourceRhs(rhs,jetPumps,jetRate)),"terminal real jet RHS mismatch");
                    double inlet=NozzleLoadedInlet(jetPumps[0],final.Pressure);
                    for(int j=0;j<jetPumps.Length;j++)
                    {
                        double law=B05JetLaw(jetPumps[j],inlet,final.Pressure[jetPumps[j].Outlet]);
                        if(Math.Abs(law-jetRate[j])>B05RateDefectLimit)
                        {
                            // Capture the discarded candidate without publishing pressure or rate.
                            // Observation failure cannot turn rejection into acceptance.
                            string detail="";
                            try { B05WriteJetRejectedTerminal(run.Ordinal,serial,response,result,jetRates,rhs); }
                            catch(Exception e) { detail=" captureError="+e.Message; }
                            throw new InvalidOperationException("terminal real jet rate mismatch index="+j+" rate="+jetRate[j]+" law="+law+detail);
                        }
                    }
                }
                B07Mark(4);
                B04Need(!admissionWitness,"B08 admission witness cannot publish");
                recordStarted=true;
                if(realJet)for(int j=0;j<jetPumps.Length;j++)jetPumps[j].Rate=jetRate[j];
                if(positive)nozzle.Rate=nozzleRate;
                Array.Copy(final.Pressure,Pressure.Read,Size); Array.Copy(exact,net.Fs,exact.Length);
                LastSolveSweeps=iterations; ductLastWasCoarse=false; DuctsEndSolve(Pressure.Read);
                B04Need(net.Recorded && GuardedSame(net.FRecorded,exact) && GuardedSame(net.PortEvalUnits,result.PortUnits)
                    && GuardedSame(Pressure.Read,final.Pressure),"Record mismatch");
                MarkDynamicRecorded(net);
                B04Need(fault!="AfterRecord","injected after Record receipt");
                if(run.Sampled)
                {
                    // No lagged RHS in this solver: use the actual exact pre-Record flow.
                    TryCaptureCoupledDiagnosticSample(run,net,Pressure.Read,exact,true,mode);
                    B04Need(run.FinalValid && run.Recorded,"invalid final diagnostics");
                }
                B07Mark(5);
                B04WriteRecord(pathEvidence,run.Ordinal,serial,response,basis,result,net,atmospheric,physicalX,physicalZ,nozzleRates,terminalLaw,rhs,jetRates,epochAudit); published=true;
                if(projection)
                {
                    B03bCandidateWriteFinal(b06Proof,b06Buffer,beta,rhs,Pressure.Read,exact,net);
                    B06WriteWitness(run.Ordinal,result,net,b06Buffer,b06Updates,b06Terminal);
                }
                B07Mark(6);
                session.Complete(run);
                if(projection) b06RecordComplete=true;
                else { b04PendingNetwork=net; b04PendingOrdinal=run.Ordinal; b04PendingGeneration=serial; }
                B07Mark(7);
                return LocalAtmosphereSolverPath.CoupledRhsSor;
            }
            catch(Exception ex)
            {
                // Diagnostic only. Capture the live represented coefficients before
                // rollback, NOT the discarded scratch iterate. Never allow an
                // observation failure to prevent the existing recovery path.
                string envelopeCaptureError=null;
                // FanLong is already an exact, isolated B-v4 request. Capture
                // its pressure-envelope rejection without changing the guard,
                // scratch algorithm, publication or existing R06 opt-in.
                var blockWitness=B06FanLongTrial ? ex.Data[GuardedPortBlock.BlockEnergyWitnessKey]
                    as GuardedPortBlock.BlockEnergyWitness : null;
                if(!recordStarted && serial>0 && joint &&
                    ((B06FanLongTrial && (blockWitness!=null || ex.Message.Contains("pressure envelope"))) ||
                    (B04Field("B04_ARM","R06") && B04Field("B04_ENVELOPE_DIAG","1")
                        && ex.Message.Contains("pressure envelope"))))
                {
                    try { B04WriteEnvelopeSnapshot(run.Ordinal,serial,net,alpha,beta,pn,rhs,dt,toSolver,h); }
                    catch(Exception captureError) { envelopeCaptureError=captureError.ToString(); }
                }
                bool recordedAtFault=net.Recorded;
                bool receiptAtFault=dynamicPreparationReceipt!=null;
                var stageAtFault=dynamicPreparation==null?DuctPreparationIdentity.Stage.Empty:dynamicPreparation.CurrentStage;
                var errors=new List<Exception>();
                // The fault observer owns no live state. Record rate values before restoring
                // the existing checkpoint; a rejected scratch proposal is not a Record.
                float[] faultAt=faultPumps==null?null:Array.ConvertAll(faultPumps,p=>p.Rate);
                try { coefficientsBefore.Restore(); } catch(Exception e) { errors.Add(e); }
                try { pressureBefore.Restore(); } catch(Exception e) { errors.Add(e); }
                try { AbandonDynamicPreparation(); } catch(Exception e) { errors.Add(e); }
                try { session.Fail(); } catch(Exception e) { errors.Add(e); }
                bool coefficientsRestored=coefficientsBefore.Matches(), pressureRestored=pressureBefore.Matches(), fixedInputsUnchanged=immutable.Matches();
                bool leaseRetired=dynamicPreparationLease==null && dynamicPreparationReceipt==null
                    && dynamicPreparation!=null && dynamicPreparation.CurrentStage==DuctPreparationIdentity.Stage.Empty;
                bool noPending=b04PendingNetwork==null && b04PendingOrdinal==0 && b04PendingGeneration==0;
                bool restored=errors.Count==0 && coefficientsRestored && pressureRestored && fixedInputsUnchanged;
                if(inject || overflowRequested || admissionWitness) restored=restored && leaseRetired && noPending && !net.Recorded && !published;
                float[] faultAfter=faultPumps==null?null:Array.ConvertAll(faultPumps,p=>p.Rate);
                bool faultMembership=faultPumps!=null && faultPumps.Length==nozzlePumps.Count;
                if(faultMembership) for(int j=0;j<faultPumps.Length;j++)
                    faultMembership &= ReferenceEquals(faultPumps[j],nozzlePumps[j]);
                if(jetFault) restored=restored && faultMembership && DynamicStateCheckpoint.Equal(faultBefore,faultAfter);
                try {
                    if(published && File.Exists(pathEvidence)) File.Delete(pathEvidence);
                    if(projection) B06DeleteWitness(run.Ordinal);
                    var b=B04Header("ao.b04.rejection.v1",run.Ordinal).Append(",\"generation\":").Append(serial)
                        .Append(",\"recordStarted\":").Append(recordStarted?"true":"false")
                        .Append(",\"ownedRestored\":").Append(restored?"true":"false").Append(",\"reason\":");
                    MatrixTraceString(b,ex.ToString());
                    if(blockWitness!=null)
                    {
                        b.Append(",\"blockEnergyWitness\":{\"windowSweep\":").Append(blockWitness.Sweep)
                            .Append(",\"updatesCompleted\":").Append(updatesCompleted);
                        B04Number(b,"energyLower",blockWitness.Lower); B04Number(b,"energyUpper",blockWitness.Upper);
                        B04IntArray(b,"ports",blockWitness.Ports); B04DoubleArray(b,"before",blockWitness.Before);
                        B04DoubleArray(b,"after",blockWitness.After); B04DoubleArray(b,"neighbours",blockWitness.Neighbours);
                        B04DoubleArray(b,"f0",blockWitness.F0);
                        int count=blockWitness.Ports.Length;
                        B04Vector(b,"y",count*count,j=>blockWitness.Y[j/count,j%count]);
                        b.Append(",\"rows\":[");
                        for(int j=0;j<blockWitness.Rows.Length;j++)
                        {
                            if(j>0)b.Append(','); var row=blockWitness.Rows[j];
                            MatrixTraceArray(b,row.Length,witnessColumn=>row[witnessColumn]);
                        }
                        b.Append("]}");
                    }
                    if(inject || overflowRequested || admissionWitness) {
                        b.Append(",\"fault\":"); MatrixTraceString(b,admissionWitness?(detachedWitness?"R01Detached":"R01Admission"):overflowRequested?"GroupCap":fault);
                        b.Append(",\"stageAtFault\":"); MatrixTraceString(b,stageAtFault.ToString());
                        b.Append(",\"updatesCompleted\":").Append(updatesCompleted)
                            .Append(",\"recordedAtFault\":").Append(recordedAtFault?"true":"false")
                            .Append(",\"receiptAtFault\":").Append(receiptAtFault?"true":"false")
                            .Append(",\"recordedAfterRollback\":").Append(net.Recorded?"true":"false")
                            .Append(",\"coefficientsRestored\":").Append(coefficientsRestored?"true":"false")
                            .Append(",\"pressureAndRecordRestored\":").Append(pressureRestored?"true":"false")
                            .Append(",\"fixedInputsUnchanged\":").Append(fixedInputsUnchanged?"true":"false")
                            .Append(",\"leaseRetired\":").Append(leaseRetired?"true":"false")
                            .Append(",\"noPendingHandoff\":").Append(noPending?"true":"false")
                            .Append(",\"published\":").Append(published?"true":"false");
                    }
                    if(overflowRequested && overflowOriginal!=null && overflowProposal!=null)
                    {
                        b.Append(",\"aggregateGroupCap\":").Append(GuardedPortBlock.MaxCoarseGroups);
                        b.Append(",\"aggregateCellCap\":").Append(GuardedPortBlock.MaxCoarseCells);
                        b.Append(",\"originalGroups\":[");
                        for(int witnessIndex=0;witnessIndex<overflowOriginal.Length;witnessIndex++)
                        {
                            if(witnessIndex>0)b.Append(','); var witnessMembers=overflowOriginal[witnessIndex];
                            MatrixTraceArray(b,witnessMembers.Length,witnessMemberIndex=>witnessMembers[witnessMemberIndex]);
                        }
                        b.Append("],\"proposedGroups\":[");
                        for(int witnessIndex=0;witnessIndex<overflowProposal.Length;witnessIndex++)
                        {
                            if(witnessIndex>0)b.Append(','); var witnessMembers=overflowProposal[witnessIndex];
                            MatrixTraceArray(b,witnessMembers.Length,witnessMemberIndex=>witnessMembers[witnessMemberIndex]);
                        }
                        b.Append(']');
                    }
                    if(jetFault && faultPumps!=null)
                    {
                        b.Append(",\"jetMembershipRestored\":").Append(faultMembership?"true":"false");
                        B04Vector(b,"jetOutlets",faultPumps.Length,j=>faultPumps[j].Outlet);
                        B04FieldArray(b,"jetRequested",faultRequested);
                        B04FieldArray(b,"jetRatesBefore",faultBefore); B04FieldArray(b,"jetRatesAtFault",faultAt);
                        B04FieldArray(b,"jetRatesAfter",faultAfter);
                        b.Append(",\"jetRateProposals\":[");
                        for(int j=0;j<faultProposals.Count;j++)
                        { if(j>0)b.Append(','); var row=faultProposals[j]; MatrixTraceArray(b,row.Length,rateIndex=>row[rateIndex]); }
                        b.Append(']');
                    }
                    if(envelopeCaptureError!=null) { b.Append(",\"envelopeCaptureError\":"); MatrixTraceString(b,envelopeCaptureError); }
                    GuardedWriteEvidence(B04Path("reject",run.Ordinal),b.Append('}').ToString());
                } catch(Exception e) { errors.Add(e); }
                if(!restored || errors.Count>0) { errors.Insert(0,ex); throw new AggregateException("B04 affine recovery/evidence failure",errors); }
                throw;
            }
            finally { if(b06Proof!=null)b06Proof.Dispose(); else if(b06Buffer!=null)b06Buffer.Dispose(); }
        }

    }
}
