using System;
using System.Collections.Generic;
using System.Linq;
namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        private static void Check(bool ok, string msg) { if(!ok) throw new Exception(msg); }
        private static void Near(double a,double b,double tol=1e-9) => Check(double.IsFinite(a)&&double.IsFinite(b)&&Math.Abs(a-b)<=tol,$"{a:R} != {b:R} (tol {tol})");
        private static LocalAtmosphereEngine Fixture(params int[][] groups)
        {
            var e=new LocalAtmosphereEngine(); int n=e.Size;
            e.ObstacleMask=new float[n]; e.compAlpha=new float[n]; e.compBeta=new float[n]; e.compPn=new float[n]; e.compRhs=new float[n]; e.FaceOpenX=new float[n]; e.FaceOpenZ=new float[n];
            e.airMoverComponents=new int[n]; e.airMoverComponentStart=new List<int>{0}; e.airMoverComponentCount=new List<int>{0}; e.airMoverOpenComponents=new List<bool>{true};
            var cells=new List<int>();
            for(int g=0;g<groups.Length;g++) { e.airMoverComponentStart.Add(cells.Count); e.airMoverComponentCount.Add(groups[g].Length); e.airMoverOpenComponents.Add(false); foreach(int c in groups[g]) { cells.Add(c); e.airMoverComponents[c]=g+1; e.ObstacleMask[c]=1; e.compAlpha[c]=.25f; } }
            e.airMoverComponentCells=cells.ToArray(); e.Pressure=new Buffers{Read=new float[n],Write=new float[n]}; return e;
        }
        private DuctNetwork Net(int[] ports,int[][] blocks,double[] ys) => DuctNetwork.Make(Width,Height,ports,blocks,ys);
        private static double[] Conductance(params double[] g) { double sum=g.Sum(); return g.SelectMany((v,i)=>g.Select((w,j)=>(i==j?v:0)-v*w/sum)).ToArray(); }
        // Independent dense full-cell operator, then explicit projection. This
        // intentionally does not use GroupOf or native boundary accumulation.
        private void VerifyProjection(DuctNetwork d,CoupledCoarseSystem s)
        {
            var B=new double[Size,Size]; var b=new double[Size];
            for(int i=0;i<Size;i++) { B[i,i]=compAlpha[i]+compBeta[i]; b[i]=compRhs[i]+(double)compAlpha[i]*compPn[i]; }
            void Edge(int a,int c,double v) { B[a,a]+=v; B[c,c]+=v; B[a,c]-=v; B[c,a]-=v; }
            for(int i=0;i<Size;i++) { if(i%Width<Width-1) Edge(i,i+1,FaceOpenX[i]); if(i+Width<Size) Edge(i,i+Width,FaceOpenZ[i]); }
            for(int k=0;k<d.ComponentCount;k++) for(int i=0;i<d.ComponentGrilleCount[k];i++) for(int j=0;j<d.ComponentGrilleCount[k];j++) {
                int row=d.ComponentGrilles[d.ComponentGrilleStart[k]+i], col=d.ComponentGrilles[d.ComponentGrilleStart[k]+j]; B[d.Grilles[row].Port,d.Grilles[col].Port]+=d.Ys[d.ComponentYOffset[k]+i*d.ComponentGrilleCount[k]+j]; }
            for(int i=0;i<d.Grilles.Length;i++) b[d.Grilles[i].Port]-=d.F0[i];
            var r=EvaluateCoupledCoarseResidual(d,s);
            for(int i=0;i<s.Groups.Length;i++) {
                double want=0; foreach(int c in s.Groups[i].Cells) { double v=b[c]; for(int j=0;j<Size;j++) v-=B[c,j]*s.P[j]; want+=v; } Near(r[i],want,1e-8);
                for(int j=0;j<s.Groups.Length;j++) { double v=0; foreach(int a in s.Groups[i].Cells) foreach(int c in s.Groups[j].Cells) v+=B[a,c]; Near(s.Matrix[i,j],v); }
            }
        }
        private static void SingleAndMultiple()
        {
            var e=Fixture(new[]{7,8},new[]{9,10}); var p=e.Pressure.Read;
            p[7]=10;p[8]=9;p[9]=2;p[10]=3;p[13]=1;
            e.FaceOpenX[7]=.5f;e.FaceOpenX[8]=.125f;e.FaceOpenX[9]=.75f;e.FaceOpenZ[7]=.0625f;e.compBeta[8]=.125f;
            e.compPn[7]=1;e.compRhs[9]=.25f;
            var d=e.Net(new[]{7,7,8,9,13},new[]{new[]{3,0,4,1,2}},Conductance(.2,.3,.1,.4,.5)); d.F0[0]=.1;d.F0[3]=-.1;
            var s=e.BuildCoupledCoarseSystem(d,p,out _); Check(s.Groups.Length==2,"two groups"); e.VerifyProjection(d,s); Check(s.Matrix[0,1]<0,"off-diagonal");
            var old=(float[])p.Clone(); var res=e.ApplyCoupledCoarseCorrection(d,p,true); Check(res.Status==CoupledCoarseStatus.Accepted,"accept two rooms"); Check(res.ResidualAfter<1e-5,"coarse residual"); Near(p[13],old[13]); Near(p[8]-p[7],old[8]-old[7],1e-6); Near(p[10]-p[9],old[10]-old[9],1e-6);
            var exact=new double[d.Fs.Length]; d.EvaluateFlows(p,exact,null); Check(exact.SequenceEqual(d.Fs),"committed exact Fs");
            e=Fixture(new[]{7,8}); p=e.Pressure.Read;p[7]=10;p[8]=10;d=e.Net(new[]{7,13},new[]{new[]{0,1}},Conductance(.2,.3));
            s=e.BuildCoupledCoarseSystem(d,p,out _); Check(s.Groups.Length==1,"one group"); e.VerifyProjection(d,s); Check(e.ApplyCoupledCoarseCorrection(d,p,false).Status==CoupledCoarseStatus.Accepted,"single accepted");
        }
        private static void SelectionAndDisconnected()
        {
            var e=Fixture(new[]{7,8},new[]{9,10},new[]{13,14}); e.airMoverOpenComponents[3]=true;
            var d=e.Net(new[]{7,9,13,8},new[]{new[]{0},new[]{1,2}},new[]{0d,.2,-.2,-.2,.2}); d.Open[0]=false;d.Open[3]=false;
            var s=e.BuildCoupledCoarseSystem(d,e.Pressure.Read,out _); Check(s.Groups.Length==2,"closed port remains candidate; open excluded"); Near(s.Matrix[0,1],0); e.VerifyProjection(d,s);
            Check(s.PortGroup[2]==-1,"open group fixed"); Check(s.PortGroup[3]==0,"disconnected port candidate");
            e.nozzlePumps.Add(new Pump{Inlet=13,Outlet=9,InletCells=new[]{8}}); // no Rate field: deliberately zero/no forcing
            Check(e.BuildCoupledCoarseSystem(d,e.Pressure.Read,out var reason)==null && reason=="no_eligible_closed_duct_component","nozzle footprint/outlet excluded");
            e.nozzlePumps.Clear();d=e.Net(Array.Empty<int>(),Array.Empty<int[]>(),Array.Empty<double>());
            Check(e.ApplyCoupledCoarseCorrection(d,e.Pressure.Read,false).Status==CoupledCoarseStatus.Skipped,"empty net");
        }
        private static void DenseAndLimit()
        {
            Check(TrySolveCoupledCoarseDense(new double[,]{{0,2},{1,3}},new[]{4d,7},out var x),"pivot"); Near(x[0],1);Near(x[1],2);
            Check(!TrySolveCoupledCoarseDense(new double[,]{{1,1},{1,1}},new[]{1d,1},out _),"singular");
            Check(!TrySolveCoupledCoarseDense(new double[,]{{1,0},{0,1e-13}},new[]{1d,1},out _),"relative pivot");
            Check(!TrySolveCoupledCoarseDense(new double[,]{{double.NaN}},new[]{1d},out _),"NaN");
            Check(!TrySolveCoupledCoarseDense(new double[,]{{1}},new[]{double.PositiveInfinity},out _),"infinite RHS");
            var e=Fixture(new[]{7},new[]{9}); e.compRhs[7]=1000;e.compRhs[9]=-500;
            var d=e.Net(new[]{7,9},new[]{new[]{0},new[]{1}},new[]{0d,0}); var r=e.ApplyCoupledCoarseCorrection(d,e.Pressure.Read,true);
            Check(r.Status==CoupledCoarseStatus.Accepted,"limited accept"); Near(r.MaxShiftPa,20000,1e-8); Near(e.Pressure.Read[7],-2*e.Pressure.Read[9],1e-5); Near(e.Pressure.Read[7]*12d,20000,.002);
        }
        private static void BacktrackingAndRollback()
        {
            // Inject an intentionally inconsistent derivative: actual response 3x
            // the declared operator. Full trial increases residual; half reduces.
            var e=Fixture(new[]{7});e.compAlpha[7]=1;e.compRhs[7]=1;
            var d=e.Net(new[]{7},new[]{new[]{0}},new[]{0d});d.OverrideFlow=p=>new[]{2d*p[7]};
            var r=e.ApplyCoupledCoarseCorrection(d,e.Pressure.Read,true);Check(r.Status==CoupledCoarseStatus.Accepted&&r.Trials==2,"backtracking");Near(r.Relaxation,.5);Near(e.Pressure.Read[7],.5);Near(d.Fs[0],1);
            e=Fixture(new[]{7});e.compAlpha[7]=1;e.compRhs[7]=1; d=e.Net(new[]{7},new[]{new[]{0}},new[]{0d});d.Fs[0]=7;d.OverrideFlow=p=>new[]{-2d*p[7]};
            var old=(float[])e.Pressure.Read.Clone();r=e.ApplyCoupledCoarseCorrection(d,e.Pressure.Read,false);Check(r.Status==CoupledCoarseStatus.Rejected&&r.Trials==8,"reject all");Check(old.SequenceEqual(e.Pressure.Read),"rollback p");Near(d.Fs[0],7);
            d.OverrideFlow=p=>p[7]==0?new[]{0d}:new[]{double.NaN};r=e.ApplyCoupledCoarseCorrection(d,e.Pressure.Read,false);Check(r.Status==CoupledCoarseStatus.Error,"nonfinite trial");Check(old.SequenceEqual(e.Pressure.Read),"error rollback");Near(d.Fs[0],7);
        }
        private static void RhsAndFinalFlow()
        {
            foreach(bool sor in new[]{true,false}) {
                var e=Fixture(new[]{7,8});e.compRhs[7]=10;e.compRhs[8]=3;var original=(float[])e.compRhs.Clone();var d=e.Net(new[]{7,7,13},new[]{new[]{0,1,2}},Conductance(.2,.3,.4)); e.Ducts=d;d.Fs[0]=2;d.Fs[1]=3;d.Fs[2]=-5;
                e.PrepareCoupledDuctRhs(d,e.compRhs);e.RefreshCoupledDuctRhs(d,e.compRhs);Near(e.coupledDuctRhs[7],5);Near(e.coupledDuctRhs[8],3);e.RefreshCoupledDuctRhs(d,e.compRhs);Near(e.coupledDuctRhs[7],5);Check(original.SequenceEqual(e.compRhs),"base RHS preserved");
                e.ductLastWasCoarse=true;var path=e.SolveCoupledCompressibleIterations(2,new LocalAtmosphereSettings{CompressibleSolver=sor?1:0},0,e.compAlpha,e.compBeta,e.compPn,e.compRhs,ExperimentalDuctSolverMode.RhsOnly,-1);
                Check(path==(sor?LocalAtmosphereSolverPath.CoupledRhsSor:LocalAtmosphereSolverPath.CoupledRhsJacobi),"path");Check(e.sweepInputs.Count==(sor?4:2),"passes");if(sor) Check(e.sweepInputs[0].SequenceEqual(e.sweepInputs[1])&&e.sweepInputs[2].SequenceEqual(e.sweepInputs[3]),"same RHS red/black");
                // Initial lagged sum is 5. After the first sweep p[7]=1,
                // the two port flows sum to .4*(.2+.3)/.9 = 2/9.
                // With 0.2 flow relaxation the second sweep uses 10-(.8*5+.2*2/9).
                Near(e.sweepInputs[0][7],5);
                Near(e.sweepInputs[sor?2:1][7],10-(.8*5+.2*2/9),1e-6);
                Near(e.Pressure.Read[7],2); Check(original.SequenceEqual(e.compRhs),"base unchanged across solve");
                var exact=new double[3];d.EvaluateFlows(e.Pressure.Read,exact,null);Check(exact.SequenceEqual(d.Fs)&&exact.SequenceEqual(d.FRecorded)&&e.records==1,"final exact recording seam");
            }
        }
        private static void MultiAggregate()
        {
            var e=Fixture(new[]{7,8,9},new[]{10});
            e.aggregateOf=new int[e.Size];
            e.aggregateCells=new[]{7,8,9,10};
            e.aggregateStart=new List<int>{0,0,1,2,3};
            e.aggregateCount=new List<int>{0,1,1,1,1};
            for(int i=0;i<4;i++) e.aggregateOf[7+i]=i+1;
            e.FaceOpenX[7]=e.FaceOpenX[8]=.01f;
            e.FaceOpenX[9]=.1f;
            var d=e.Net(new[]{9,10,13,9},new[]{new[]{0,1,2,3}},Conductance(.2,.3,.4,.1));
            var p=e.Pressure.Read; p[7]=-10;p[9]=10;p[13]=1;
            var s=e.BuildCoupledCoarseSystem(d,p,out _);
            Check(s.Groups.Length==2,"flag off keeps component basis");
            e.ExperimentalMultiAggregateBasis=true;
            s=e.BuildCoupledCoarseSystem(d,p,out _);
            Check(s.Groups.Length==4 && s.Groups[0].Component==s.Groups[2].Component
                && s.Groups[0].Aggregate==1 && s.Groups[2].Aggregate==3,"refined basis IDs");
            e.VerifyProjection(d,s);
            Check(s.PortGroup[0]==2 && s.PortGroup[3]==2 && s.PortGroup[2]==-1,"duplicate and fixed port mapping");
            Check(e.TryRefineCoupledComponent(1,new[]{7,8,9},2)==null,"reserve budget");
            var res=e.ApplyCoupledCoarseCorrection(d,p,true);
            Check(res.Status==CoupledCoarseStatus.Accepted && res.ResidualAfter<1e-5,"refined correction");
            Near(p[13],1);
            e.aggregateOf[10]=3; e.aggregateCount[3]=2;
            s=e.BuildCoupledCoarseSystem(d,p,out _);
            Check(s.Groups.Length==2 && s.Groups[0].Aggregate==0,"cross-component aggregate fallback");
            e.aggregateOf[10]=4; e.aggregateCount[3]=1;
            e.aggregateCells[1]=7;
            s=e.BuildCoupledCoarseSystem(d,p,out _);
            Check(s.Groups.Length==2,"malformed native membership fallback");
        }
        private static void StoredEnergyFallback()
        {
            var e=Fixture(new[]{7,8}); var p=e.Pressure.Read;
            p[7]=-0.013095693662762642f; p[8]=-0.0050791469402611256f;
            e.compAlpha[7]=e.compAlpha[8]=.0003f;
            e.compRhs[7]=-0.03049582988023758f; e.compRhs[8]=0.03049042634665966f;
            e.FaceOpenX[7]=1f;
            var d=e.Net(new[]{7},new[]{new[]{0}},new[]{0d});
            var s=e.BuildCoupledCoarseSystem(d,p,out _);
            var r=EvaluateCoupledCoarseResidual(d,s);
            Check(TrySolveCoupledCoarseDense(s.Matrix,r,out var delta),"solve");
            var original=SnapshotCoupledCoarsePressure(s);
            var residual=SnapshotCoupledCoarseCellResidual(s);
            var flow=(double[])s.Flow.Clone(); var ports=new[]{(double)p[7]};
            Check(TryApplyCoupledCoarseShift(s,original,delta,1d),"ordinary step");
            EvaluateCoupledCoarseResidual(d,s);
            Check(!CoupledCoarseStoredEnergyNonIncreasing(d,s,original,residual,flow,ports),"rounded ascent detected");
            RestoreCoupledCoarsePressure(s,original);
            e.ExperimentalMultiAggregateBasis=true;
            var result=e.ApplyCoupledCoarseCorrection(d,p,true);
            Check(result.Status==CoupledCoarseStatus.Accepted && result.Reason=="uniform_storage_step" && result.Trials==1,"uniform fallback accepted");
            Near((double)p[7]-original[0][0],(double)p[8]-original[0][1],0);
            Check(result.ResidualAfter<1e-10,"projected residual after uniform step");
            Check(CoupledCoarseStoredEnergyNonIncreasing(d,s,original,residual,flow,ports),"stored energy decreases");
            Near(result.MaxShiftPa,Math.Abs((double)p[7]-original[0][0])*d.PaPerUnit,0);
            Near(d.Fs[0],0,0);
            // At a binade crossing, adding a coarser lattice increment can
            // leave a fine-lattice original unrepresentable. Fail closed.
            p[7]=1f; p[8]=MathF.BitDecrement(1f);
            original=SnapshotCoupledCoarsePressure(s);
            Check(!TryApplyCoupledCoarseUniformStorage(s,original,new[]{.125d},d.PaPerUnit,out _),"unrepresentable crossing rejected");
            RestoreCoupledCoarsePressure(s,original);
            Near(p[7],1f,0); Near(p[8],MathF.BitDecrement(1f),0);
            Near(CoupledCoarseStorageGrid(1d),Math.Pow(2,-23),0);
            Near(CoupledCoarseStorageGrid(0d),Math.Pow(2,-149),0);
        }
        private static void FrozenPostSmoothSchedule()
        {
            foreach (bool post in new[]{false,true})
            {
                var e=Fixture(new[]{7,8}); e.compRhs[7]=10; e.compRhs[8]=3;
                var d=e.Net(new[]{7,13},new[]{new[]{0,1}},Conductance(.2,.3)); e.Ducts=d;
                e.FrozenPostSmoothActive=post;
                var path=e.SolveCoupledCompressibleIterations(24,new LocalAtmosphereSettings(),0,e.compAlpha,e.compBeta,e.compPn,e.compRhs,ExperimentalDuctSolverMode.CoupledCoarse,-1);
                Check(path==LocalAtmosphereSolverPath.CoupledCoarseSor,"SOR dispatch");
                Check(e.sweepInputs.Count==48 && e.LastSolveSweeps==24,"matched sweep count");
                Check(e.frozenCorrectionSweeps.SequenceEqual(post?new[]{4,12,20}:new[]{8,16,24}),"coarse schedule");
                Check(e.frozenPostSmoothSweep==(post?24:0),"pre-recording snapshot");
                var exact=new double[d.Fs.Length]; d.EvaluateFlows(e.Pressure.Read,exact,null);
                Check(e.records==1 && d.Recorded && exact.SequenceEqual(d.FRecorded),"final exact flow");
            }
            foreach (var settings in new[]{new LocalAtmosphereSettings{CompressibleSolver=0},new LocalAtmosphereSettings()})
            {
                var e=Fixture(new[]{7,8});e.Ducts=e.Net(new[]{7,13},new[]{new[]{0,1}},Conductance(.2,.3));
                e.FrozenPostSmoothActive=true;
                bool rejected=false;
                try { e.SolveCoupledCompressibleIterations(settings.CompressibleSolver==0?24:23,settings,0,e.compAlpha,e.compBeta,e.compPn,e.compRhs,ExperimentalDuctSolverMode.CoupledCoarse,-1); }
                catch (InvalidOperationException) { rejected=true; }
                Check(rejected && e.sweepInputs.Count==0 && e.records==0,"unsupported schedule rejected before local sweeps");
            }
        }
        private static void FrozenTerminalProposal()
        {
            double[] Row(float p, float rhs) { var r = new double[20]; r[3]=1d; r[6]=rhs; r[7]=p; return r; }
            var rows = new[]{Row(1f,2f),Row(2f,3f)};
            var target = FrozenTerminalTargets(rows, new double[0],0d,1d);
            Check(target.SequenceEqual(new[]{2f,3f}),"exact uniform line minimizer");
            Check(rows[0][7]==1d && rows[1][7]==2d,"detached proposal");
            target = FrozenTerminalTargets(rows,new[]{-1d},1d,1d);
            Check(target[0]-1f==target[1]-2f && Math.Abs(target[0]-1f-1d/3d)<1e-6,"conditional port response");
            target = FrozenTerminalTargets(new[]{Row(1f,1f),Row(2f,2f)},new[]{1e-15},0d,1d);
            Check(target.SequenceEqual(new[]{1f,2f}),"uncertain/tiny step is a no-op");
            target = FrozenTerminalTargets(new[]{Row(float.Epsilon,2f),Row(1f,2f)},new double[0],0d,1d);
            Check(target.SequenceEqual(new[]{float.Epsilon,1f}),"nonrepresentable uniform step is a no-op");
        }
        public static int Main()
        {
            Action[] tests={SingleAndMultiple,SelectionAndDisconnected,DenseAndLimit,BacktrackingAndRollback,RhsAndFinalFlow,DiagnosticFailureAndPressureMean,ProfilerConcurrentSnapshot,MultiAggregate,StoredEnergyFallback,FrozenPostSmoothSchedule,FrozenTerminalProposal};
            int failed=0;foreach(var t in tests) { try { t();Console.WriteLine("PASS "+t.Method.Name); } catch(Exception ex) { failed++;Console.Error.WriteLine("FAIL "+t.Method.Name+": "+ex); } }
            Console.WriteLine($"{tests.Length-failed}/{tests.Length} test groups passed (native partials with test stubs)");return failed==0?0:1;
        }
    }
}
