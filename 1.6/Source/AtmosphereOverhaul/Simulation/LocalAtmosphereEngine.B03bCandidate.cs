using System;
using System.IO;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        private bool b03bCandidateComplete;
        // Candidate-only boundary proof. Same field encoding as observation v2,
        // but a distinct magic and event cadence. No full-cycle authorization.
        private void B03bCandidateWriteInitial(BinaryWriter w,string root,GuardedPortBlock.Input a,
            float h,float dt,float toSolver,float k,float[] beta,float[] rhs,DuctNetwork net)
        {
            B03bLiveCheckSample(net,a.Pressure,a.InitialFlow,0,0);
            DynamicNeed(Size==62500 && Width==250 && Height==250 && enclosureOf!=null
                && enclosureHole!=null && enclosureOf.Length==Size && enclosureHole.Length==Size,"candidate geometry");
            w.Write(0x42303344);w.Write(a.JacobiWeight==1f?2:3);
            w.Write(typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
            w.Write(Path.GetFileName(root.TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar)));
            w.Write("RhsOnly");w.Write(Width);w.Write(Height);w.Write(a.Sweeps);
            w.Write(airMoverConnectivityStamp);w.Write(enclosureStamp);
            w.Write(h);w.Write(dt);w.Write(1f/toSolver);w.Write(k);w.Write(AmbientSurfacePressurePa);w.Write(OpeningDischargeCoefficient);
            w.Write(net.PaPerUnit);w.Write(net.FPerQ);
            foreach(int c in a.Ports)w.Write(c);
            for(int i=0;i<2;i++)for(int j=0;j<2;j++)w.Write(a.Y[i,j]);
            B03bDoubles(w,a.F0);B03bFloats(w,a.Mask);B03bFloats(w,RoofMask);B03bInts(w,enclosureOf);
            foreach(bool hole in enclosureHole)w.Write(hole);
            B03bFloats(w,a.Alpha);B03bFloats(w,a.Pn);B03bFloats(w,chokeBaseX);B03bFloats(w,chokeBaseZ);B03bFloats(w,chokeBaseSky);
            // Wire v3 is weighted projection only; v2 controls retain exact layout.
            if(a.JacobiWeight!=1f)w.Write(a.JacobiWeight);
            w.Write(a.CoarseGroups==null?0:a.CoarseGroups.Length);
            if(a.CoarseGroups!=null)foreach(int[] group in a.CoarseGroups)B03bInts(w,group);
            B03bState(w,beta,rhs);B03bFloats(w,a.Pressure);B03bDoubles(w,a.InitialFlow);
        }
    }
}
