using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
using AtmosphereOverhaul.RimWorld;
using AtmosphereOverhaul.Debugging;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        private DuctNetwork b04PendingNetwork;
        private long b04PendingOrdinal, b04PendingGeneration;
        private static void B04Need(bool ok, string why)
        { if (!ok) throw new InvalidOperationException("B04Affine: " + why); }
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

        // Both accepted refinement protocols now use the same native partition
        // reader and detached mixed assembly. Keep fixture-specific admission
        // and the exact historical support sizes; no new activation here.
        private int[][] B06JointAggregateGroups(CoupledCoarseSystem basis,
            RestrictedAtmosphericSupport.Decision[] atmospheric,long ordinal)
        {
            B04Need(basis!=null && atmospheric!=null,"native joint aggregate input");
            var duct=Array.ConvertAll(basis.Groups,g=>g.Cells);
            var parts=Array.ConvertAll(duct,ReadPreparedDuctPartition);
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

        private void B04RequireAtmosphericBasis(float[] physicalX,float[] physicalZ,CoupledCoarseSystem basis,
            RestrictedAtmosphericSupport.Decision[] expected)
        {
            if(expected==null)return;
            var current=PreparedAtmosphericBasis(physicalX,physicalZ,basis);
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
            var request=boundary ? B05Request : default(AffineRegressionRequest);
            B04Need(!request.IsHighSeedTracer || ((run.Ordinal==1 || request.Repeat) && !request.IsAdmission && request.Tracer && request.IsTransport),"high seed tracer ordinal/scope");
            int[][] overflowOriginal=null,overflowProposal=null;
            B04Need(!(inject || overflowRequested || request.IsAdmission) || run.Ordinal==1,"fault ordinal");
            var solvePolicy=boundary ? AffineRegressionSolvePolicy.ForValidatedScope(request,run.Ordinal)
                : default(AffineRegressionSolvePolicy);
            bool admissionWitness=solvePolicy.AdmissionWitness;
            bool detachedWitness=solvePolicy.DetachedWitness;
            bool highSeedTracer=solvePolicy.HighSeedTracer;
            double recordLimit=projection?.1d:boundary?solvePolicy.RecordLimitQ:B04TransportLimitQ;
            var recordPolicy=new AffineDynamicSolve.RecordPolicy(recordLimit,!admissionWitness && (!boundary || solvePolicy.CanRecord));
            // Exercise the independent passive candidate kernel under the
            // existing authenticated nominal regression only. Special protocols
            // retain their explicit historical route. No production dispatch.
            bool passiveCandidate=boundary && request.Kind==AffineRegressionProtocol.R10
                && !inject && !overflowRequested && B04Field("TEMPORAL_PROBE","0")
                && ProductionAffineScheduleEligible(settings);
            bool initialCoarse=solvePolicy.InitialCoarse;
            bool firstTransport=solvePolicy.FirstTransport;
            int updatesCompleted=0;
            var pressureBefore=CaptureAffinePressureCheckpoint(net);
            var coefficientsBefore=DynamicChokeCheckpoint(beta,rhs);
            var immutable=new DynamicStateCheckpoint();
            bool recordStarted=false, published=false; long serial=0; string pathEvidence=B04Path("record",run.Ordinal);
            int passiveWindows=0, passiveTransitions=0, passiveGroups=0;
            MemoryStream b06Buffer=null; BinaryWriter b06Proof=null;
            var b06Updates=projection?new List<string>():null;
            string b06Terminal=null;
            string b06Initialization=null;
            long b06LayoutStart=-1,b06LayoutEnd=-1;
            var b06Publication=projection?new RegressionEvidencePublication():null;
            B07Mark(0);
            try
            {
                B04Need(!File.Exists(pathEvidence) && !File.Exists(pathEvidence+".tmp"),"duplicate Record evidence");
                serial=AcquireDynamicPreparation(net);
                var omega=EnsureSorOmegaMap(sky,B04FixedOmegaTrial?B04TrialOmega:settings.CompressibleSorOmega,
                    Math.Max(0f,settings.CompressibleSorOmegaScale),iterations);
                if(B04FixedOmegaTrial)
                    B04Need(Array.TrueForAll(omega,value=>value==B04TrialOmega),"fixed omega map mismatch");
                CaptureAffineFixedInputs(immutable,alpha,pn,omega);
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
                    atmospheric=PreparedAtmosphericBasis(physicalX,physicalZ,basis);
                    int ductGroupCount=groups.Length;
                    if(B06R10Trial || B06VentAggregateTrial)
                    {
                        if(passiveCandidate)
                        {
                            groups=BuildPreparedPassiveGroups(basis,atmospheric);
                            B06RequireJointAggregateGroups(basis,atmospheric,run.Ordinal,groups);
                        }
                        else groups=B06JointAggregateGroups(basis,atmospheric,run.Ordinal);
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
                                Array.ConvertAll(overflowDuct,ReadPreparedDuctPartition),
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
                require();
                var input=BuildPreparedAffineInput(iterations,alpha,beta,pn,effectiveRhs,omega,groups,extraBlock,
                    pressureLimit,flowLimit,B06FanLongTrial && B04Field("B07B_PACING","PreTickV1"));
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
                    b06Proof.Write(B06WitnessMagic);
                    var witness=new GuardedPortBlock.Input { Width=Width,Height=Height,Sweeps=iterations,
                        Pressure=Pressure.Read,Mask=ObstacleMask,Alpha=alpha,Pn=pn,Ports=Array.ConvertAll(net.Grilles,g=>g.Port),
                        Y=MatrixTracePortMatrix(net),F0=(double[])net.F0s.Clone(),InitialFlow=initialFlow,CoarseGroups=groups };
                    B03bCandidateWriteInitial(b06Proof,B04Root(),witness,h,dt,toSolver,k,beta,rhs,net,
                        (start,end)=>{ b06LayoutStart=start; b06LayoutEnd=end; });
                }
                if(admissionWitness)
                {
                    // Record the original 20Q initial contract before any trial override.
                    require();
                    B08WriteInitialAdmission(run.Ordinal,serial,net,response,input,initialFlow,solvePolicy,dt);
                    require();
                    if(solvePolicy.StopStage==AffineRegressionStopStage.BeforeSweep)
                        throw new InvalidOperationException("B08 R01 admission witness stop before sweep");
                    B04Need(run.Ordinal==1 && input.FlowLimitQ==B05FlowLimitQ
                        && input.PressureLimitPa==B05PressureLimitPa && recordLimit==B05RecordLimitQ
                        && !recordStarted && !published && !net.Recorded && dynamicPreparationReceipt==null,
                        "B08 detached scope/entry");
                    // Only this local Input is changed. Run copies it into the guarded
                    // detached solver/epoch. All other guards and live settings stay unchanged.
                    input.FlowLimitQ=solvePolicy.ScratchLimitQ;
                }
                if(highSeedTracer)
                {
                    B04Need(initialCoarse==(run.Ordinal==1) && input.FlowLimitQ==B05FlowLimitQ && input.PressureLimitPa==B05PressureLimitPa
                        && recordLimit==B09HighSeedScratchQ && !recordStarted && !published && !net.Recorded
                        && dynamicPreparationReceipt==null && B04Field("B07B_PACING","PreTickV1")
                        && B04Field("B07B_ACCOUNTING","SelectedV1"),"high seed tracer scope/entry");
                    input.FlowLimitQ=solvePolicy.ScratchLimitQ;
                }
                if(firstTransport)
                {
                    B04Need(input.FlowLimitQ==B05FlowLimitQ && input.PressureLimitPa==B05PressureLimitPa
                        && recordLimit==B05RecordLimitQ && !recordStarted && !published && !net.Recorded
                        && dynamicPreparationReceipt==null && B04Field("B07B_PACING","PreTickV1"),
                        "B08 first transport scope/entry");
                    input.FlowLimitQ=solvePolicy.ScratchLimitQ;
                }
                B07Mark(2);
                AffineDynamicSolve.Result result;
                if(projection && (B06ImmediateRequested || B06BoundedRequested))
                {
#if AO_B10_GMRES
                    B04Need(input.Omega!=null && input.Sweeps==24 && input.CoarseGroups!=null
                        && input.Ports==null && input.Y==null && input.F0==null,
                        "B06 pinned reference input");
                    var seedResponse=CaptureDynamicResponse(net).Capture();
                    var seedLayout=AffinePortLayout.Build(seedResponse,Size);
                    var seedPressure=(float[])Pressure.Read.Clone();
                    var seedFlow=(double[])net.Fs.Clone();
                    var seedInput=new GuardedPortBlock.Input {
                        Width=input.Width,Height=input.Height,Sweeps=4,Pressure=seedPressure,Mask=input.Mask,
                        Alpha=input.Alpha,Beta=input.Beta,Pn=input.Pn,Rhs=input.Rhs,X=input.X,Z=input.Z,Omega=input.Omega,
                        // The historical first four SOR sweeps precede the first
                        // coarse opportunity; retain the shared support on the candidate input.
                        CoarseGroups=null,Ports=seedLayout.Ports,Y=seedLayout.Y,F0=seedLayout.F0,
                        InitialFlow=seedLayout.ProjectFlows(seedFlow),PaPerUnit=seedLayout.PaPerUnit,FPerQ=seedLayout.FPerQ,
                        PressureLimitPa=input.PressureLimitPa,FlowLimitQ=input.FlowLimitQ,CertifyCombinedDominance=true
                    };
                    var seed=GuardedPortBlock.SolveAffine(seedInput);
                    B04Need(seed.Frames.Count==4 && seed.Frames.TrueForAll(f=>f.CoarseRows==null),"B06 four-sweep seed");
                    var seedFlowOut=new double[net.Grilles.Length];
                    net.EvaluateFlows(seed.Pressure,seedFlowOut,null);
                    float[] seedXBefore=(float[])FaceOpenX.Clone(),seedZBefore=(float[])FaceOpenZ.Clone();
                    float[] seedBetaBefore=(float[])beta.Clone(),seedRhsBefore=(float[])rhs.Clone();
                    var seedUpdate=DynamicUpdateActual(seed.Pressure,beta,rhs,h,dt,toSolver,k,4,false,b06Proof);
                    B06RequirePinnedImmediateSeed(b06Buffer,b06LayoutStart,b06LayoutEnd,omega,seed.Pressure,seedFlowOut,beta,rhs);
                    int seedChangeMask=!DynamicStateCheckpoint.Equal(seedXBefore,FaceOpenX)
                        || !DynamicStateCheckpoint.Equal(seedZBefore,FaceOpenZ)
                        || !DynamicStateCheckpoint.Equal(seedBetaBefore,beta) ? 1 : 0;
                    if(!DynamicStateCheckpoint.Equal(seedRhsBefore,rhs)) seedChangeMask|=2;
                    b06Initialization=B06ImmediateSeedReceipt(seed,seedPressure,seedFlow,seedUpdate,
                        B06HashCurrentSeed(seed.Pressure,seedFlowOut,beta,rhs),seedChangeMask);
                    input.Pressure=seed.Pressure;
                    initialFlow=seedFlowOut;
#else
                    throw new InvalidOperationException("B06 pinned projection schedule unavailable in this build");
#endif
                }
                if(passiveCandidate)
                {
                    long epochStart=0; float[] baseBefore=null;
                    result=RunPreparedPassiveAffine(input,serial,net,settings,basis,atmospheric,physicalX,physicalZ,
                        beta,rhs,h,dt,toSolver,k,require,initialFlow,
                        ()=>{ epochStart=B07DetailStamp(); },
                        ()=>{ if(epochAudit!=null) baseBefore=(float[])rhs.Clone(); },
                        (update,nextRhs)=>{
                            long auditStart=B07DetailStamp();
                            if(epochAudit!=null)
                                epochAudit.Add(B05EpochAudit(update,FaceOpenX,FaceOpenZ,beta,nextRhs,baseBefore,rhs));
                            B07DetailElapsed(auditStart,true);
                        },()=>{ updatesCompleted++; B07DetailElapsed(epochStart,false); },
                        B07CoreObserver(),B07EvaluationObserver());
                }
                else
                    result=AffineDynamicSolve.Run(input,serial,()=>CaptureDynamicResponse(net),require,initialFlow,u=>{
                    long b07EpochStart=B07DetailStamp();
                    float[] baseBefore=null;
                    effectiveRhs=AdvancePreparedAffineEpoch(u,beta,rhs,effectiveRhs,h,dt,toSolver,k,
                        ()=>{ if(epochAudit!=null) baseBefore=(float[])rhs.Clone(); },
                        projection?(Action<float[],int>)((p,sweep)=>b06Updates.Add(DynamicUpdateActual(p,beta,rhs,h,dt,toSolver,k,sweep,false,b06Proof))):null,
                        updatePressure=>{
                            B04RequireAtmosphericBasis(physicalX,physicalZ,basis,atmospheric);
                            if(B06R10Trial || B06VentAggregateTrial) B06RequireJointAggregateGroups(basis,atmospheric,run.Ordinal,groups);
                            if(realJet)
                            {
                                jetRate=B05JetRates(input,response,jetPumps,updatePressure,rhs);jetRates.Add(jetRate);
                                return B05JetSourceRhs(rhs,jetPumps,jetRate);
                            }
                            if(positive)
                            {
                                nozzleRate=NozzleLoadedRate(nozzle,updatePressure);
                                nozzleRates.Add(nozzleRate);
                                return NozzleSourceRhs(rhs,nozzle,nozzleRate);
                            }
                            return effectiveRhs;
                        },(update,nextRhs)=>{
                            long b07AuditStart=B07DetailStamp();
                            if(epochAudit!=null)
                                epochAudit.Add(B05EpochAudit(update,FaceOpenX,FaceOpenZ,beta,nextRhs,baseBefore,rhs));
                            B07DetailElapsed(b07AuditStart,true);
                        });
                    updatesCompleted++;
                    B07DetailElapsed(b07EpochStart,false);
                },(p,f)=>{ net.EvaluateFlows(p,f,null); if(projection) B03bLiveCheckPressure(p,net.PaPerUnit,"B06 affine evaluation"); },
                    fault=="AfterUpdate"?DynamicGuardedSolve.Fault.AfterUpdate:DynamicGuardedSolve.Fault.None,B07CoreObserver(),B07EvaluationObserver(),initializeCoarse:initialCoarse,detachedHighSeed:solvePolicy.HighSeedEnvelope,
                    requirePassive:b06Initialization!=null,captureWindows:B06BoundedRequested,
                    immediate:B06ImmediateRequested,captureImmediateInputs:B06ImmediateRequested,interiorMic:B06BoundedRequested);
                if(B06BoundedRequested)
                    B06RequireBoundedSchedule(result);
                else if(b06Initialization!=null)
                    B04Need(result.Solve.Windows.Count==7 && result.Solve.Transitions.Count==6
                        && result.Solve.Windows[6].LastSweep==7,"B06 Immediate schedule contract");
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
                    B04Need(corrections==(groups==null || B06BoundedRequested?0:3),"joint correction cadence");
                }
                var exact=RequirePreparedAffineTerminal(net,result,serial,pressureBefore,beta,effectiveRhs);
                if(projection)
                {
                    B03bLiveCheckSample(net,final.Pressure,exact,3,B06ImmediateRequested?7:iterations);
                    var probe=DynamicChokeCheckpoint(beta,rhs);
                    try { b06Terminal=DynamicUpdateActual(final.Pressure,beta,rhs,h,dt,toSolver,k,B06ImmediateRequested?7:iterations,true,b06Proof); }
                    finally { probe.Restore(); }
                    B04Need(probe.Matches() && pressureBefore.Matches() && immutable.Matches(),"B06 terminal probe restoration");
                }
                if(detachedWitness)
                {
                    // Export the rejected candidate before applying the unchanged terminal
                    // flow screen. A screen failure is NOT the expected diagnostic stop.
                    B08WriteDetachedTerminal(run.Ordinal,serial,net,response,result,exact,solvePolicy,dt);
                    require();
                    B04Need(pressureBefore.Matches() && !net.Recorded && dynamicPreparationReceipt==null
                        && !recordStarted && !published,"B08 detached terminal changed live pressure/Record");
                }
                if(solvePolicy.CheckInitialCoarse)
                {
                    int initialized=0;
                    foreach(var window in result.Solve.Windows) if(window.Solve.InitialCoarseApplied) initialized++;
                    B04Need(initialized==(initialCoarse?1:0) && result.Solve.Windows[0].Solve.InitialCoarseApplied==initialCoarse,
                        "R01 initial coarse cadence");
                }
                if(solvePolicy.Transport)
                    B04Need(final.FlowLimitQ==solvePolicy.ScratchLimitQ
                        && final.PressureLimitPa==B05PressureLimitPa && recordLimit==solvePolicy.RecordLimitQ,
                        "B08 first-only terminal policy");
                // This distinct numerical witness has no Record authorization.
                // Stop before the Record-only limit, not by raising that limit.
                if(solvePolicy.StopStage==AffineRegressionStopStage.DetachedBeforeRecordScreen)
                {
                    B04Need(final.FlowLimitQ==B09HighSeedScratchQ && final.PressureLimitPa==B05PressureLimitPa
                        && recordLimit==B05RecordLimitQ && !recordStarted && !published && !net.Recorded,"high seed detached terminal scope");
                    throw new InvalidOperationException("B09 R01 high seed detached witness stop before Record");
                }
                recordPolicy.RequireLimit(exact,net.FPerQ);
                if(solvePolicy.StopStage==AffineRegressionStopStage.DetachedAfterRecordScreen)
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
                B04Need(!admissionWitness && (!boundary || solvePolicy.CanRecord),"B08 admission witness cannot publish");
                B04Need(RequireAffineDispatch()!=null,"affine Record without selected route");
                Action publishRates=null;
                if(realJet || positive) publishRates=()=>{
                    if(realJet)for(int j=0;j<jetPumps.Length;j++)jetPumps[j].Rate=jetRate[j];
                    if(positive)nozzle.Rate=nozzleRate;
                };
                PublishAffineRecord(net,result,exact,recordPolicy,B06ImmediateRequested?7:iterations,publishRates,ref recordStarted);
                B04Need(fault!="AfterRecord","injected after Record receipt");
                if(run.Sampled)
                {
                    // No lagged RHS in this solver: use the actual exact pre-Record flow.
                    TryCaptureCoupledDiagnosticSample(run,net,Pressure.Read,exact,true,mode);
                    B04Need(run.FinalValid && run.Recorded,"invalid final diagnostics");
                }
                B07Mark(5);
                B04WriteRecord(pathEvidence,run.Ordinal,serial,response,basis,result,net,atmospheric,physicalX,physicalZ,nozzleRates,terminalLaw,rhs,jetRates,epochAudit,solvePolicy); published=true;
                if(passiveCandidate)
                {
                    passiveWindows=result.Solve.Windows.Count;
                    passiveTransitions=result.Solve.Transitions.Count;
                    passiveGroups=groups.Length;
                }
                if(projection)
                {
                    B03bCandidateWriteFinal(b06Proof,b06Buffer,beta,rhs,Pressure.Read,exact,net);
                    B06WriteWitness(run.Ordinal,result,net,b06Buffer,b06Updates,b06Terminal,b06Publication,b06Initialization);
                }
                B07Mark(6);
                session.Complete(run);
                if(projection) b06RecordComplete=true;
                else { b04PendingNetwork=net; b04PendingOrdinal=run.Ordinal; b04PendingGeneration=serial; }
                B07Mark(7);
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
                if(projection) b06Publication.Rollback(errors);
                try {
                    if(published && File.Exists(pathEvidence)) File.Delete(pathEvidence);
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

            if (passiveCandidate)
            {
                try
                {
                    File.AppendAllText(Path.Combine(B04Root(), "result", "b10-passive-kernel.csv"),
                        FormattableString.Invariant($"{run.Ordinal},{serial},{passiveWindows},{passiveTransitions},{passiveGroups}\n"));
                }
                catch (Exception ex) when (ex is IOException || ex is UnauthorizedAccessException)
                {
                    Verse.Log.Warning($"[AtmosphereOverhaul] Passive-kernel evidence could not be appended for Record {run.Ordinal}: {ex.Message}");
                }
            }
            return LocalAtmosphereSolverPath.CoupledRhsSor;
        }

    }
}
