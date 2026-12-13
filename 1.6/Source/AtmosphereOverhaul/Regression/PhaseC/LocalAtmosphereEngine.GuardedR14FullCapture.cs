#if AO_B10_BOUNDED
using System;
using System.IO;
using System.Text;
using UnityEngine;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        private const int R14FullMagic = 0x31524f41; // AOR1
        private const int R14FullCandidateSweeps = 24;
        private const string R14FullSave = "989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD";

        private MemoryStream GuardedR14FullInput(string root,GuardedPortBlock.Input input,int divisor,
            LocalAtmosphereSettings settings,float sky)
        {
            MemoryStream capture=null;
            try
            {
                GuardedPortNeed(input.Width==250 && input.Height==250 && input.Sweeps==23 && input.Omega==null
                    && input.JacobiWeight==1f && input.PressureLimitPa==16d && input.FlowLimitQ==32d
                    && input.Ports.Length==4 && input.Ports[0]==2346 && input.Ports[1]==2355
                    && input.Ports[2]==4846 && input.Ports[3]==7346 && (divisor==1 || divisor==128)
                    && string.Equals(GuardedPortRequest("BASE_SHA256"),R14FullSave,StringComparison.OrdinalIgnoreCase),
                    "full R14-C capture scope");
                GuardedPortNeed(settings!=null && float.IsFinite(sky) && sky>=0
                    && float.IsFinite(settings.CompressibleSorOmega) && float.IsFinite(settings.CompressibleSorOmegaScale)
                    && float.IsFinite(OmegaSweepFactor),"full R14-C missing relaxation settings");

                // The original coarse builder has already ensured connectivity.
                // Compute the SOR24 map for the detached candidate without
                // installing a cache or changing the measured Jacobi solve.
                GuardedPortNeed(!airMoverConnectivityDirty && airMoverComponents?.Length==Size
                    && airMoverComponentCount.Count==airMoverComponentUnroofed.Count
                    && airMoverComponentCount.Count==airMoverComponentExtent.Count,"full R14-C relaxation connectivity");
                float fixedOmega=settings.CompressibleSorOmega;
                float scale=Mathf.Max(0f,settings.CompressibleSorOmegaScale);
                int extentCap=OmegaSweepFactor>0f ? Math.Max(3,Mathf.RoundToInt(OmegaSweepFactor*R14FullCandidateSweeps)) : int.MaxValue;

                capture=new MemoryStream();
                using(var writer=new BinaryWriter(capture,Encoding.UTF8,true))
                {
                    writer.Write(R14FullMagic);writer.Write(1);
                    writer.Write(typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
                    writer.Write(Path.GetFileName(root.TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar)));
                    writer.Write(R14FullSave);
                    writer.Write(input.Width);writer.Write(input.Height);writer.Write(divisor);
                    writer.Write(input.Sweeps);writer.Write(R14FullCandidateSweeps);
                    writer.Write(input.PaPerUnit);writer.Write(input.FPerQ);
                    writer.Write(input.PressureLimitPa);writer.Write(input.FlowLimitQ);
                    writer.Write(input.JacobiWeight);writer.Write(fixedOmega);writer.Write(scale);writer.Write(sky);writer.Write(extentCap);
                    GuardedR14FullWriteIndices(writer,input.Ports);
                    writer.Write(input.CoarseGroups.Length);
                    foreach(int[] group in input.CoarseGroups) GuardedR14FullWriteIndices(writer,group);
                    GuardedR14FullWriteIndices(writer,RegressionGuardedRegionCells);
                    foreach(double value in input.F0) writer.Write(value);
                    foreach(double value in input.InitialFlow) writer.Write(value);
                    for(int g=0;g<input.Ports.Length;g++)
                    for(int h=0;h<input.Ports.Length;h++) writer.Write(input.Y[g,h]);
                    foreach(var field in new[]{input.Pressure,input.Mask,input.X,input.Z,input.Alpha,input.Beta,input.Pn,input.Rhs})
                        foreach(float value in field) writer.Write(value);
                    for(int c=0;c<Size;c++)
                    {
                        int component=airMoverComponents[c];
                        float value=1f;
                        if(fixedOmega>0f) value=Mathf.Clamp(fixedOmega,1f,1.95f);
                        else if(component>0 && component<airMoverComponentCount.Count && airMoverComponentCount[component]>0)
                        {
                            float beta=sky*airMoverComponentUnroofed[component]/airMoverComponentCount[component];
                            value=1f+scale*(SorOmegaFor(Math.Min(airMoverComponentExtent[component],extentCap),beta)-1f);
                        }
                        writer.Write(Mathf.Clamp(value,1f,1.95f));
                    }
                }
                return capture;
            }
            catch(Exception error)
            {
                capture?.Dispose();
                GuardedR14FullError(root,error);
                return null;
            }
        }

        private static void GuardedR14FullWriteIndices(BinaryWriter writer,int[] values)
        {
            writer.Write(values.Length);
            foreach(int value in values) writer.Write(value);
        }

        private static void GuardedR14FullPublish(string root,MemoryStream capture,float[] pressure,double[] flow)
        {
            string path=Path.Combine(root,"result","b10-r14c-full.bin"), temporary=path+".tmp";
            bool ownsTemporary=false;
            try
            {
                using(var file=new FileStream(temporary,FileMode.CreateNew,FileAccess.Write,FileShare.None))
                using(var writer=new BinaryWriter(file))
                {
                    ownsTemporary=true;
                    capture.Position=0;
                    capture.CopyTo(file);
                    foreach(float value in pressure) writer.Write(value);
                    foreach(double value in flow) writer.Write(value);
                }
                File.Move(temporary,path);
            }
            catch(Exception error)
            {
                if(ownsTemporary) try { File.Delete(temporary); } catch { }
                GuardedR14FullError(root,error);
            }
        }

        private static void GuardedR14FullError(string root,Exception error)
        {
            // The host checks the receipt independently. Observation failure
            // must not change the original control's acceptance or rollback.
            try { File.WriteAllText(Path.Combine(root,"result","b10-r14c-full-error.txt"),error.ToString()); }
            catch { }
        }
    }
}
#endif
