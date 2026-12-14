using System;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // Only the authenticated B v1 replay can request four-port seed inspection.
        private void RequireR02SeedLayout(DuctPreparationIdentity.Response response,CoupledCoarseSystem basis)
        {
            PreparationNeed(Width==250 && Height==250 && response.PortCells.Length==4 && basis.Groups.Length==3,
                "R02 seed shape");
            int[] ports={9*Width+96,9*Width+103,19*Width+96,29*Width+96};
            for(int i=0;i<ports.Length;i++)
                PreparationNeed(response.PortCells[i]==ports[i] && response.Open[i],"R02 open port");
            foreach(int center in new[]{ports[0],ports[2],ports[3]})
            {
                var group=Array.Find(basis.Groups,g=>Array.IndexOf(g.Cells,center)>=0);
                PreparationNeed(group!=null && group.Cells.Length==35,"R02 seed enclosure");
                for(int dz=-2;dz<=2;dz++) for(int dx=-4;dx<=2;dx++)
                    PreparationNeed(Array.IndexOf(group.Cells,center+dz*Width+dx)>=0,"R02 seed room cell");
            }
        }

        // Only compact strings and private field copies cross the synchronization
        // boundary. Reassemble in the original order with the same formatter.
        internal sealed class TerminalFields
        {
            private readonly System.Collections.Generic.List<(string Prefix, string Name, float[] Values)> parts =
                new System.Collections.Generic.List<(string, string, float[])>(9);

            internal void Capture(StringBuilder b, string name, float[] values)
            {
                parts.Add((b.ToString(), name, (float[])values.Clone()));
                b.Clear();
            }

            internal string Render(string tail)
            {
                var b = new StringBuilder();
                foreach (var part in parts)
                {
                    b.Append(part.Prefix);
                    B04FieldArray(b, part.Name, part.Values);
                }
                return b.Append(tail).ToString();
            }
        }

        // Regression-only observation, never a dispatch authority. A selected
        // snapshot is consumed by the main thread only after synchronization.
        private Action<long,DuctPreparationIdentity.Response,CoupledCoarseSystem,RestrictedAtmosphericSupport.Decision[],AffineDynamicSolve.Result,double[]>
            DirectReferenceObserver(RegressionSolveTrace trace,AffineDispatch dispatch,float[] baseRhs)
        {
            if(trace==null || !trace.DirectReference || trace.SpeedStart != 0)return null;
            int ordinal=trace.Completed+1;
            trace.DirectReferenceRows=null; trace.DirectReferenceError=null;
            trace.DeferredFields=null;
            bool selected=dispatch.FanCandidate
                ? trace.SelectFanReference(ordinal)
                : ordinal==1 || ordinal==20 || ordinal==40 || (trace.R02Rooms>0 && ordinal==100);
            if(!selected)return null;
            return (serial,response,basis,atmospheric,result,exact)=>{
                try
                {
                    var a=result.Solve.Final;
                    var b=new StringBuilder("{\"schema\":\"ao.b10.direct-terminal.v1\",\"solve\":").Append(ordinal)
                        .Append(",\"generation\":").Append(serial).Append(",\"width\":").Append(Width).Append(",\"height\":").Append(Height);
                    B04Number(b,"paPerUnit",response.PaPerUnit); B04Number(b,"fPerQ",response.FPerQ);
                    B04IntArray(b,"portCells",response.PortCells); B04IntArray(b,"order",response.Order);
                    if(trace.ImmediateFan) B04IntArray(b,"components",response.Components);
                    var fields=trace.Coast || trace.StagedFan ? new TerminalFields() : null;
                    void Field(string name, float[] values)
                    {
                        if(fields==null) B04FieldArray(b,name,values);
                        else fields.Capture(b,name,values);
                    }
                    if(trace.ImmediatePoweredFan) Field("omega",a.Omega);
                    B04IntArray(b,"counts",response.Counts); B04IntArray(b,"starts",response.Starts); B04IntArray(b,"offsets",response.Offsets);
                    B04Vector(b,"open",response.Open.Length,i=>response.Open[i]?1:0);
                    B04DoubleArray(b,"packedY",response.Y); B04DoubleArray(b,"f0",response.F0);
                    B04DoubleArray(b,"exactFlow",exact); B04DoubleArray(b,"recordedFlow",Ducts.FRecorded);
                    Field("pressure",a.Pressure); Field("mask",a.Mask);
                    Field("x",a.X); Field("z",a.Z); Field("alpha",a.Alpha);
                    Field("beta",a.Beta); Field("pn",a.Pn); Field("rhs",a.Rhs);
                    b.Append(",\"coarseGroups\":[");
                    if(a.CoarseGroups!=null)for(int g=0;g<a.CoarseGroups.Length;g++)
                    {
                        if(g!=0)b.Append(','); var cells=a.CoarseGroups[g]; MatrixTraceArray(b,cells.Length,i=>cells[i]);
                    }
                    b.Append(']').Append(",\"ductGroups\":[");
                    if(basis!=null)for(int g=0;g<basis.Groups.Length;g++)
                    {
                        if(g!=0)b.Append(','); var cells=basis.Groups[g].Cells; MatrixTraceArray(b,cells.Length,i=>cells[i]);
                    }
                    b.Append(']');
                    if(trace.ImmediateFan || result.Solve.Schedule==DynamicGuardedSolve.NumericalSchedule.DetachedNoCoarse192Then100)
                    {
                        b.Append(",\"numericalSchedule\":\"").Append(result.Solve.Schedule).Append("\",\"scheduleTransitions\":[");
                        for(int j=0;j<result.Solve.Transitions.Count;j++)
                        {
                            var t=result.Solve.Transitions[j]; if(j!=0)b.Append(',');
                            b.Append("{\"sweep\":").Append(t.CompletedSweeps).Append(",\"before\":").Append(t.BeforeEpoch)
                                .Append(",\"after\":").Append(t.AfterEpoch).Append(",\"change\":").Append((int)t.Change).Append('}');
                        }
                        b.Append(']');
                    }
                    // Only selected passive no-coarse solves opt in.
                    // Serialize the actual detached input before each window and its output.
                    if(result.Solve.Windows[0].CapturedInput!=null)
                    {
                        B04FieldArray(b,"omega",a.Omega);
                        b.Append(",\"windowWitness\":[");
                        for(int j=0;j<result.Solve.Windows.Count;j++)
                        {
                            var window=result.Solve.Windows[j]; var input=window.CapturedInput;
                            if(j!=0)b.Append(',');
                            b.Append("{\"first\":").Append(window.FirstSweep).Append(",\"last\":").Append(window.LastSweep)
                                .Append(",\"epoch\":").Append(window.Epoch);
                            B04IntArray(b,"ports",input.Ports);
                            B04FieldArray(b,"pressureIn",input.Pressure); B04FieldArray(b,"pressureOut",window.Solve.Pressure);
                            B04FieldArray(b,"x",input.X); B04FieldArray(b,"z",input.Z);
                            B04FieldArray(b,"beta",input.Beta); B04FieldArray(b,"rhs",input.Rhs);
                            B04DoubleArray(b,"flowIn",input.InitialFlow); B04DoubleArray(b,"flowOut",window.Solve.Flow);
                            b.Append('}');
                        }
                        b.Append(']').Append(",\"epochTransitions\":[");
                        for(int j=0;j<result.Solve.Transitions.Count;j++)
                        {
                            var t=result.Solve.Transitions[j]; if(j!=0)b.Append(',');
                            b.Append("{\"sweep\":").Append(t.CompletedSweeps).Append(",\"before\":").Append(t.BeforeEpoch)
                                .Append(",\"after\":").Append(t.AfterEpoch).Append(",\"change\":").Append((int)t.Change)
                                .Append(",\"final\":").Append(t.IsFinal?"true":"false").Append('}');
                        }
                        b.Append(']');
                    }
                    if(dispatch.JetCandidate)
                    {
                        // The historical independent nonlinear reference
                        // consumes this source-law discriminator, not an authorization.
                        b.Append(",\"protocol\":\"b05-v4-jet\"");
                        B04FieldArray(b,"baseRhs",baseRhs);
                        B04Number(b,"nozzlePaPerUnit",nozzlePaPerUnit); B04Number(b,"nozzleAmbientPa",nozzleAmbientPa);
                        b.Append(",\"nozzlePumps\":[");
                        for(int j=0;j<nozzlePumps.Count;j++)
                        {
                            var pump=nozzlePumps[j]; if(j!=0)b.Append(',');
                            b.Append("{\"inlet\":").Append(pump.Inlet).Append(",\"outlet\":").Append(pump.Outlet)
                                .Append(",\"pinInlet\":").Append(pump.PinInlet?"true":"false").Append(",\"pinOutlet\":").Append(pump.PinOutlet?"true":"false");
                            B04Number(b,"requested",pump.Requested); B04Number(b,"head",pump.Head);
                            B04Number(b,"sweptPerPa",pump.SweptPerPa); B04Number(b,"rate",pump.Rate);
                            B04IntArray(b,"footprint",pump.InletCells); B04FieldArray(b,"weights",pump.InletWeights); b.Append('}');
                        }
                        b.Append(']');
                    }
                    trace.DirectReferenceRows=b.Append('}').ToString();
                    trace.DeferredFields=fields;
                }
                catch(Exception ex) { trace.DirectReferenceError=ex.ToString(); }
            };
        }
    }
}
