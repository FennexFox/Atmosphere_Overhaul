using System;
using System.Collections.Generic;
using System.IO;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        internal static bool B03bRollbackRequestAllowed(string fault,string coarse,string jacobi)
            => fault=="None" || ((fault=="Update" || fault=="Scratch" || fault=="Record")
                && coarse=="1" && GuardedPortRequest("B03B_TRANSPORT")=="0"
                && ((jacobi=="0" && GuardedPortRequest("B03B_WEIGHTED_JACOBI")=="0")
                    || (jacobi=="23" && GuardedPortRequest("B03B_WEIGHTED_JACOBI")=="1")));

        // Independent audit of the actual owned mutation set. This deliberately
        // does not use DynamicStateCheckpoint's cloned values or Matches result.
        // ReferenceEquals is evaluated against held entry references in process;
        // the offline reader compares every represented array/scalar byte.
        private sealed class B03bRollbackAudit
        {
            private readonly List<string> names=new List<string>();
            private readonly List<Func<Array>> getters=new List<Func<Array>>();
            private readonly List<Array> originals=new List<Array>();
            private readonly Action<BinaryWriter> scalars;
            internal readonly byte[] Entry;
            internal B03bRollbackAudit(LocalAtmosphereEngine e,DuctNetwork n,float[] beta,float[] rhs,float[] omega)
            {
                Add("X",()=>e.FaceOpenX);Add("Z",()=>e.FaceOpenZ);Add("beta",()=>beta);Add("rhs",()=>rhs);
                Add("mx",()=>e.chokeX);Add("mz",()=>e.chokeZ);Add("ms",()=>e.chokeSky);
                Add("bx",()=>e.chokeBaseX);Add("bz",()=>e.chokeBaseZ);Add("bs",()=>e.chokeBaseSky);
                Add("faces",()=>e.chokeCandidate);Add("holes",()=>e.chokeHoleCells);
                Add("pressureRead",()=>e.Pressure.Read);Add("pressureWrite",()=>e.Pressure.Write);
                Add("Fs",()=>n.Fs);Add("FRecorded",()=>n.FRecorded);Add("PortEvalUnits",()=>n.PortEvalUnits);
                Add("ductPort",()=>e.ductPort);Add("ductEval",()=>e.ductEval);Add("ductShift",()=>e.ductShift);
                // Read-only sentinels for this transaction, not additional rollback ownership.
                Add("mask",()=>e.ObstacleMask);Add("alpha",()=>e.compAlpha);Add("pn",()=>e.compPn);Add("omega",()=>omega);
                Add("roof",()=>e.RoofMask);Add("enc",()=>e.enclosureOf);Add("encHole",()=>e.enclosureHole);
                Add("vx",()=>e.VelocityX.Read);Add("vz",()=>e.VelocityZ.Read);Add("temperature",()=>e.Temperature.Read);
                Add("Y",()=>n.Ys);Add("F0",()=>n.F0s);Add("components",()=>n.GrilleComponent);
                Add("componentGrilles",()=>n.ComponentGrilles);Add("componentCounts",()=>n.ComponentGrilleCount);
                Add("componentStarts",()=>n.ComponentGrilleStart);Add("componentOffsets",()=>n.ComponentYOffset);
                scalars=w=>{
                    w.Write(e.chokeCandidateStamp);w.Write(e.chokeAny);w.Write(e.chokeActive);
                    w.Write(n.Recorded);w.Write(e.ductLastWasCoarse);w.Write(e.LastSolveSweeps);
                    w.Write(n.Prepared);w.Write(ReferenceEquals(e.Ducts,n));w.Write(e.airMoverConnectivityDirty);
                    w.Write(e.airMoverConnectivityStamp);w.Write(e.enclosureStamp);
                };
                Entry=Capture();
            }
            private void Add(string name,Func<Array> get)
            { names.Add(name);getters.Add(get);originals.Add(get()); }
            internal byte[] Capture()
            {
                using(var stream=new MemoryStream())using(var w=new BinaryWriter(stream))
                {
                    w.Write(names.Count);
                    for(int i=0;i<names.Count;i++)
                    {
                        var a=getters[i]();w.Write(names[i]);w.Write(ReferenceEquals(a,originals[i]));
                        if(a==null){w.Write((byte)0);w.Write(-1);continue;}
                        w.Write((byte)(a is float[]?1:a is double[]?2:a is int[]?3:a is bool[]?4:0));
                        w.Write(a.Length);
                        if(a is float[] f)B03bFloats(w,f);
                        else if(a is double[] d)B03bDoubles(w,d);
                        else if(a is int[] ints)foreach(int v in ints)w.Write(v);
                        else if(a is bool[] flags)foreach(bool v in flags)w.Write(v);
                        else throw new InvalidOperationException("B03b rollback audit: unsupported array type");
                    }
                    scalars(w);w.Flush();return stream.ToArray();
                }
            }
            internal void Write(string path,string root,string fault,byte[] failed,byte[] restored,
                MemoryStream prefix,int evaluations,float[] lastPressure,double[] lastFlow)
            {
                // The candidate prefix is the actual coefficient event stream up
                // to the injected fault, never a successful-candidate trailer.
                using(var f=new FileStream(path+".tmp",FileMode.CreateNew,FileAccess.Write))
                using(var w=new BinaryWriter(f))
                {
                    w.Write(0x42303352);w.Write(1);
                    w.Write(typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
                    w.Write(Path.GetFileName(root.TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar)));
                    w.Write(fault);w.Write(evaluations);
                    foreach(byte[] b in new[]{Entry,failed,restored,prefix.ToArray()})
                    { DynamicNeed(b!=null && b.Length<=128*1024*1024,"rollback proof cap");w.Write(b.Length);w.Write(b); }
                    DynamicNeed(lastPressure!=null&&lastFlow!=null,"missing scratch observation");
                    w.Write(lastPressure.Length);B03bFloats(w,lastPressure);
                    w.Write(lastFlow.Length);B03bDoubles(w,lastFlow);w.Write((byte)255);
                }
                File.Move(path+".tmp",path);
            }
        }
    }
}
