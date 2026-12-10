using System;
using System.IO;
using AtmosphereOverhaul.RimWorld;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // One isolated measured solve only. Full represented float32 fields,
        // never a timing sample. No observer allocations for ordinary solves.
        private sealed class B03bObservation : IDisposable
        {
            internal readonly MemoryStream Buffer = new MemoryStream();
            internal readonly BinaryWriter Writer;
            internal string Path;
            internal int Sweeps, AirStamp, EnclosureStamp;
            internal float Ambient, Discharge;
            internal DuctNetwork Net;
            internal DynamicStateCheckpoint FixedInputs;
            internal B03bObservation() { Writer = new BinaryWriter(Buffer); }
            public void Dispose() { Writer.Dispose(); }
        }
        private B03bObservation b03bObservation;
        private static void B03bNeed(bool ok, string reason)
        { if (!ok) throw new InvalidOperationException("B03b observation: " + reason); }
        private static void B03bFloats(BinaryWriter w, float[] a)
        { foreach (float v in a) w.Write(v); }
        private static void B03bInts(BinaryWriter w, int[] a)
        { w.Write(a.Length); foreach (int v in a) w.Write(v); }
        private static void B03bDoubles(BinaryWriter w, double[] a)
        { foreach (double v in a) w.Write(v); }
        private void B03bFixedTopology(B03bObservation o)
        {
            B03bNeed(ReferenceEquals(Ducts,o.Net) && Ducts.Prepared && !airMoverConnectivityDirty
                && airMoverConnectivityStamp==o.AirStamp && enclosureStamp==o.EnclosureStamp
                && AmbientSurfacePressurePa==o.Ambient && OpeningDischargeCoefficient==o.Discharge,
                "topology changed during fixed observation");
        }
        private void B03bState(BinaryWriter w, float[] beta, float[] rhs)
        {
            w.Write(chokeCandidateStamp); w.Write(chokeAny); w.Write(chokeActive);
            B03bInts(w,chokeCandidate); B03bInts(w,chokeHoleCells);
            B03bFloats(w,FaceOpenX); B03bFloats(w,FaceOpenZ); B03bFloats(w,beta); B03bFloats(w,rhs);
            B03bFloats(w,chokeX); B03bFloats(w,chokeZ); B03bFloats(w,chokeSky);
        }
        private void B03bObserveBegin(int iterations, LocalAtmosphereSettings settings,
            ExperimentalDuctSolverMode mode, float h, float dt, float toSolver, float k,
            float[] alpha,float[] beta,float[] pn,float[] rhs)
        {
            // Candidate has its own wire and never starts a MatrixTrace observer.
            if (DynamicGuardedRequested || B06Requested) return;
            // Save initialization / unarmed solves are intentionally excluded.
            if (B03bLiveOwned) B03bNeed(GuardedPortRequest("B03B_LIVE")=="1" && GuardedPortRequest("B03B_OBSERVE")=="1"
                && matrixTraceSolve!=null && AmbientSurfacePressurePa==B03bLiveAmbientPa,"live observation ownership");
            if (GuardedPortRequest("B03B_OBSERVE")!="1" || matrixTraceSolve==null) return;
            B03bNeed(GuardedPortRequest("B03B_MANUFACTURED")=="0","retired manufactured probe; use verified checkpoint");
            B03bNeed(b03bObservation==null && matrixTraceSolve.SolvesStarted==1 && !DynamicGuardedRequested
                && GuardedPortRequest("GUARDED_PORT")=="0" && GuardedPortRequest("OPERATION")=="run"
                && GuardedPortRequest("FIXTURE")=="C" && GuardedPortRequest("SCENARIO")=="Default"
                && GuardedPortRequest("MEASURE")=="1" && GuardedPortRequest("WARMUP")=="0"
                && GuardedPortRequest("PROFILE")=="Off" && GuardedPortRequest("MATRIX_TRACE")=="1"
                && string.Equals(GuardedPortRequest("BASE_SHA256"),"66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d",StringComparison.OrdinalIgnoreCase)
                && (B03bLiveOwned ? GuardedPortRequest("DUCT_PRESSURE_PA")=="1" && GuardedPortRequest("LOBE_PRESSURE_DIFFERENCE_PA")=="1600"
                    : GuardedPortRequest("DUCT_PRESSURE_PA")=="200" && GuardedPortRequest("LOBE_PRESSURE_DIFFERENCE_PA")=="200")
                && (mode==ExperimentalDuctSolverMode.Legacy || mode==ExperimentalDuctSolverMode.CoupledCoarse)
                && !ExperimentalMultiAggregateBasis && UseEnclosureDeflation && ChokeEvery==4 && DeflationEvery==8,
                "unsupported measurement request");
            foreach(string flag in new[]{"FROZEN_PRESSURE","FROZEN_COUPLED","FROZEN_POST_SMOOTH","FROZEN_TERMINAL_PROJECTION",
                "ATMOSPHERIC_CORRECTION","VENT_TRANSITION","MULTI_AGGREGATE","TEMPORAL_PROBE","E4_TIMING","C_BASE_SWEEP"})
                B03bNeed(GuardedPortRequest(flag)=="0","conflicting probe "+flag);
            B03bNeed(GuardedPortRequest("NATIVE_PROBE")=="None","conflicting native probe");
            bool sor=settings.CompressibleSolver>=.5f;
            B03bNeed(iterations==(sor?24:23) && !(sor && mode==ExperimentalDuctSolverMode.Legacy && settings.CompressibleAdaptive>=.5f),"fixed sweep budget");
            var net=Ducts;
            B03bNeed(net!=null && net.Prepared && !net.Recorded && net.Grilles.Length==2 && net.ComponentCount==1
                && net.Skies.Length==0 && net.RegressionImpedanceDivisor==1 && nozzlePumps.Count==0 && chokeActive
                && enclosureOf!=null && enclosureHole!=null && !airMoverConnectivityDirty && enclosureStamp==airMoverConnectivityStamp
                && Size<=131072,"unsupported prepared scope");
            foreach(var a in new[]{ObstacleMask,RoofMask,alpha,beta,pn,rhs,FaceOpenX,FaceOpenZ,chokeBaseX,chokeBaseZ,chokeBaseSky,chokeX,chokeZ,chokeSky})
                B03bNeed(a!=null && a.Length==Size,"field length");
            B03bNeed(enclosureOf.Length==Size && enclosureHole.Length==Size,"enclosure field length");
            for(int f=0;f<net.Fans.Length;f++) B03bNeed(net.FanSpeed[f]==0 && net.RegressionFanSpin(f)==0,"active fan");
            for(int g=0;g<net.Grilles.Length;g++) B03bNeed(net.GrilleIsOpen(g) && net.Grilles[g].Floor && net.GrilleComponent[g]==0 && net.F0s[g]==0,"nonpassive grille");
            string root=GuardedPortRequest("ROOT");
            B03bNeed(!string.IsNullOrEmpty(root) && File.Exists(Path.Combine(root,"ao-regression.marker")),"missing isolation marker");
            string path=Path.Combine(root,"result","b03b-observation.bin");
            B03bNeed(!File.Exists(path) && !File.Exists(path+".tmp"),"duplicate observation");
            var o=new B03bObservation {Path=path,Sweeps=iterations,Net=net,AirStamp=airMoverConnectivityStamp,EnclosureStamp=enclosureStamp,
                Ambient=AmbientSurfacePressurePa,Discharge=OpeningDischargeCoefficient};
            // The header describes fixed inputs for every event; certify that
            // they do not change. This snapshot is compared, never restored.
            var fixedInputs=new DynamicStateCheckpoint();
            fixedInputs.ArraySlot(()=>ObstacleMask);fixedInputs.ArraySlot(()=>RoofMask);
            fixedInputs.ArraySlot(()=>enclosureOf);fixedInputs.ArraySlot(()=>enclosureHole);
            fixedInputs.ArraySlot(()=>alpha);fixedInputs.ArraySlot(()=>pn);
            fixedInputs.ArraySlot(()=>chokeBaseX);fixedInputs.ArraySlot(()=>chokeBaseZ);fixedInputs.ArraySlot(()=>chokeBaseSky);
            fixedInputs.ArraySlot(()=>net.Ys);fixedInputs.ArraySlot(()=>net.F0s);fixedInputs.ArraySlot(()=>net.GrilleComponent);
            fixedInputs.Scalar(()=>net.PaPerUnit,v=>net.PaPerUnit=v);fixedInputs.Scalar(()=>net.FPerQ,v=>net.FPerQ=v);
            o.FixedInputs=fixedInputs;
            b03bObservation=o; var w=o.Writer;
            w.Write(0x42303342); w.Write(2);
            w.Write(typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
            w.Write(Path.GetFileName(root.TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar)));
            w.Write(mode.ToString()); w.Write(Width); w.Write(Height); w.Write(iterations); w.Write(o.AirStamp); w.Write(o.EnclosureStamp);
            w.Write(h); w.Write(dt); w.Write(1f/toSolver); w.Write(k); w.Write(AmbientSurfacePressurePa); w.Write(OpeningDischargeCoefficient);
            w.Write(net.PaPerUnit); w.Write(net.FPerQ);
            foreach(var g in net.Grilles) w.Write(g.Port);
            var y=MatrixTracePortMatrix(net); for(int g=0;g<2;g++)for(int j=0;j<2;j++)w.Write(y[g,j]);
            B03bDoubles(w,net.F0s);
            B03bFloats(w,ObstacleMask); B03bFloats(w,RoofMask); B03bInts(w,enclosureOf);
            foreach(bool hole in enclosureHole)w.Write(hole);
            B03bFloats(w,alpha); B03bFloats(w,pn);
            B03bFloats(w,chokeBaseX); B03bFloats(w,chokeBaseZ); B03bFloats(w,chokeBaseSky);
            B03bState(w,beta,rhs);
            B03bObserveSample(0,0);
        }
        private void B03bObserveSample(int stage,int sweep)
        {
            var o=b03bObservation;if(o==null)return;
            B03bFixedTopology(o);
            var w=o.Writer;var net=o.Net;var p=Pressure.Read;
            w.Write((byte)1);w.Write(stage);w.Write(sweep);
            B03bFloats(w,p);
            var f=new double[2];net.EvaluateFlows(p,f,null);
            B03bDoubles(w,f);B03bDoubles(w,net.Fs);
            w.Write(net.Recorded);B03bDoubles(w,net.FRecorded);B03bDoubles(w,net.PortEvalUnits);
            try { B03bLiveCheckSample(net,p,f,stage,sweep); }
            catch (InvalidOperationException rejection)
            {
                // Keep a complete offending sample, never a success trailer.
                // The guard still throws before any further solver work.
                if (!B03bLiveOwned) throw;
                try
                {
                    w.Flush();
                    B03bNeed(o.Buffer.Length<=128L*1024*1024,"rejected observation cap");
                    string rejected=Path.Combine(Path.GetDirectoryName(o.Path),"b03b-live-rejected-prefix.bin");
                    using(var file=new FileStream(rejected+".tmp",FileMode.CreateNew,FileAccess.Write))
                    { o.Buffer.Position=0;o.Buffer.CopyTo(file); }
                    File.Move(rejected+".tmp",rejected);
                }
                catch (Exception exportFailure)
                { throw new InvalidOperationException(rejection.Message+"; rejected-prefix export failed",exportFailure); }
                throw;
            }
        }
        private float B03bObserveChoke(float[] p,float[] rhs,float[] beta,float h,float dt,float toPascals,float k,int sweep,bool terminal=false)
        {
            var o=b03bObservation;
            if(o==null)return UpdateChoke(p,rhs,beta,h,dt,toPascals,k);
            B03bFixedTopology(o);B03bNeed(o.FixedInputs.Matches(),"fixed update input changed");var w=o.Writer;
            w.Write((byte)2);w.Write(sweep);w.Write(terminal);
            B03bFloats(w,p);B03bFloats(w,VelocityX.Read);B03bFloats(w,VelocityZ.Read);B03bFloats(w,Temperature.Read);
            B03bState(w,beta,rhs);
            float change=UpdateChoke(p,rhs,beta,h,dt,toPascals,k);
            B03bLiveCheckOperator(beta,rhs);
            w.Write(change);B03bState(w,beta,rhs);B03bFixedTopology(o);
            B03bNeed(o.FixedInputs.Matches(),"fixed input changed by update");
            return change;
        }
        private void B03bObserveEnd(LocalAtmosphereSolverPath path,float[] beta,float[] rhs,float h,float dt,float toSolver,float k)
        {
            var o=b03bObservation;if(o==null)return;
            try
            {
                B03bNeed(LastSolveSweeps==o.Sweeps && o.Net.Recorded,"missing final solve/record");
                B03bObserveSample(3,LastSolveSweeps);
                // The terminal call is hypothetical, after the actual Record.
                // Do not run a new sweep or repack. Restore even on exception.
                var c=DynamicChokeCheckpoint(beta,rhs);
                c.ArraySlot(()=>Pressure.Read);c.ArraySlot(()=>Pressure.Write);
                c.ArraySlot(()=>o.Net.Fs);c.ArraySlot(()=>o.Net.FRecorded);c.ArraySlot(()=>o.Net.PortEvalUnits);
                c.Scalar(()=>o.Net.Recorded,v=>o.Net.Recorded=v);
                c.Scalar(()=>LastSolveSweeps,v=>LastSolveSweeps=v);c.Scalar(()=>ductLastWasCoarse,v=>ductLastWasCoarse=v);
                try { B03bObserveChoke(Pressure.Read,rhs,beta,h,dt,1f/toSolver,k,LastSolveSweeps,true); }
                finally { c.Restore(); }
                B03bNeed(c.Matches(),"terminal restoration");
                B03bFixedTopology(o);B03bNeed(o.FixedInputs.Matches(),"fixed input changed at terminal");
                var w=o.Writer;w.Write((byte)3);w.Write(path.ToString());w.Write(true);B03bState(w,beta,rhs);
                B03bObserveSample(4,LastSolveSweeps);w.Write((byte)255);w.Flush();
                B03bNeed(o.Buffer.Length<=128L*1024*1024,"observation cap");
                // Existing regression result directory is measurement-owned.
                Directory.CreateDirectory(Path.GetDirectoryName(o.Path));
                using(var f=new FileStream(o.Path+".tmp",FileMode.CreateNew,FileAccess.Write))
                { o.Buffer.Position=0;o.Buffer.CopyTo(f); }
                File.Move(o.Path+".tmp",o.Path);
                if (B03bLiveOwned) b03bLiveObservationComplete=true;
            }
            finally { b03bObservation=null;o.Dispose(); }
        }
    }
}
