using System;
using System.IO;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // The manufactured input is never installed as the live atmosphere.
        // Only the existing choke mutation set is exercised, then restored.
        private void B03bManufacturedProbe(B03bObservation o,float[] beta,float[] rhs,
            float h,float dt,float toPascals,float k)
        {
            if(GuardedPortRequest("B03B_MANUFACTURED")!="1")return;
            B03bFixedTopology(o);
            B03bNeed(o.FixedInputs.Matches() && DynamicUnit(chokeX) && DynamicUnit(chokeZ)
                && DynamicUnit(chokeSky) && !chokeAny,"manufactured requires unit control state");
            DynamicCheckChoke(beta);
            const float ambient=2000f, depression=-1000f, velocity=1f, temperature=20f;
            int code=-1;
            for(int z=1;z<Height-1 && code<0;z++)
                for(int x=1;x<Width-1 && code<0;x++)
                {
                    int c=z*Width+x;
                    if(ObstacleMask[c]<=0 || enclosureOf[c]<=0)continue;
                    for(int axis=0;axis<2;axis++)
                    {
                        if((axis==0 && x>=Width-2)||(axis==1 && z>=Height-2))continue;
                        int nb=c+(axis==0?1:Width);
                        if(ObstacleMask[nb]<=0 || enclosureOf[nb]<=0 || (axis==0?FaceOpenX[c]:FaceOpenZ[c])<.5f)continue;
                        bool port=false;foreach(var g in o.Net.Grilles)if(g.Port==c || g.Port==nb)port=true;
                        if(!port){code=c*2+axis;break;}
                    }
                }
            B03bNeed(code>=0,"manufactured internal face missing");
            int i=code>>1, other=i+((code&1)==0?1:Width);
            var p=new float[Size];var vx=new float[Size];var vz=new float[Size];var t=new float[Size];
            p[other]=depression/toPascals;
            var v=(code&1)==0?vx:vz;v[i]=velocity;v[other]=velocity;
            for(int c=0;c<Size;c++)t[c]=temperature;
            var workBeta=(float[])beta.Clone();var workRhs=(float[])rhs.Clone();
            // Snapshot named live coefficient/cache state plus all live fields
            // that the detached test is forbidden to change.
            var live=DynamicChokeCheckpoint(beta,rhs);
            live.ArraySlot(()=>Pressure.Read);live.ArraySlot(()=>Pressure.Write);
            live.ArraySlot(()=>VelocityX.Read);live.ArraySlot(()=>VelocityX.Write);
            live.ArraySlot(()=>VelocityZ.Read);live.ArraySlot(()=>VelocityZ.Write);
            live.ArraySlot(()=>Temperature.Read);live.ArraySlot(()=>Temperature.Write);
            live.ArraySlot(()=>o.Net.Fs);live.ArraySlot(()=>o.Net.FRecorded);live.ArraySlot(()=>o.Net.PortEvalUnits);
            live.Scalar(()=>o.Net.Recorded,b=>o.Net.Recorded=b);
            live.Scalar(()=>LastSolveSweeps,b=>LastSolveSweeps=b);
            live.Scalar(()=>ductLastWasCoarse,b=>ductLastWasCoarse=b);
            using(var buffer=new MemoryStream())
            using(var w=new BinaryWriter(buffer))
            {
                string root=GuardedPortRequest("ROOT");
                string path=Path.Combine(root,"result","b03b-manufactured.bin");
                B03bNeed(!File.Exists(path) && !File.Exists(path+".tmp"),"duplicate manufactured proof");
                w.Write(0x4230334D);w.Write(2);
                w.Write(typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
                w.Write(Path.GetFileName(root.TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar)));
                w.Write(code);w.Write(ambient);w.Write(depression);w.Write(velocity);w.Write(temperature);
                B03bState(w,beta,rhs);
                try
                {
                    for(int step=0;step<3;step++)
                    {
                        if(step==1)Array.Clear(p,0,p.Length);
                        // Explicit invalidation, NOT a claim that a topology event occurred.
                        if(step==2)chokeCandidateStamp=int.MinValue;
                        w.Write(step);B03bState(w,workBeta,workRhs);
                        float change=UpdateChokeWithInputs(p,workRhs,workBeta,h,dt,toPascals,k,ambient,vx,vz,t);
                        w.Write(change);B03bState(w,workBeta,workRhs);
                        B03bFixedTopology(o);B03bNeed(o.FixedInputs.Matches(),"manufactured fixed inputs changed");
                        var factors=(code&1)==0?chokeX:chokeZ;
                        var faces=(code&1)==0?FaceOpenX:FaceOpenZ;
                        var bases=(code&1)==0?chokeBaseX:chokeBaseZ;
                        if(step==0)B03bNeed(factors[i]>.0001f && factors[i]<.1f && workRhs[i]>rhs[i],"manufactured nonunit/RHS transition missing");
                        if(step==1)B03bNeed(factors[i]>.0001f && factors[i]<.2f,"manufactured recovery missing");
                        DynamicCheckChoke(workBeta);
                        if(step==2)B03bNeed(factors[i]==1f && faces[i]==bases[i] && change>0f && !chokeAny,
                            "reset reconciliation did not restore represented operator/repack signal");
                    }
                }
                finally {live.Restore();}
                B03bNeed(live.Matches() && o.FixedInputs.Matches(),"manufactured rollback mismatch");
                B03bFixedTopology(o);DynamicCheckChoke(beta);
                w.Write(true);B03bState(w,beta,rhs);w.Write((byte)255);w.Flush();
                B03bNeed(buffer.Length<=128L*1024*1024,"manufactured evidence cap");
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                using(var f=new FileStream(path+".tmp",FileMode.CreateNew,FileAccess.Write))
                {buffer.Position=0;buffer.CopyTo(f);}
                File.Move(path+".tmp",path);
            }
        }
    }
}
