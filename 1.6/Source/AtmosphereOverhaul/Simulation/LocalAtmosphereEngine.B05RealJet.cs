using System;
using System.Collections.Generic;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        private static bool B05Finite(double v) => !double.IsNaN(v) && !double.IsInfinity(v);
        private NozzlePump B05RequireRealJet(DuctNetwork net)
        {
            B04Need(B05JetTrial && net!=null && net.Prepared && !net.Recorded
                && net.Grilles.Length==2 && net.Skies.Length==0 && net.Fans.Length==0
                && net.ComponentCount==1 && net.NodeCount==8 && net.GrilleIsOpen(0) && net.GrilleIsOpen(1)
                && net.GrilleComponent[0]==0 && net.GrilleComponent[1]==0
                && nozzlePumps.Count>1 && nozzlePumps.Count<=39,"B05 real jet prepared topology");
            var first=nozzlePumps[0]; int inside=first.Inlet+4, outside=inside+7;
            B04Need(first.Inlet>Width && outside<Size-Width && first.Inlet/Width==outside/Width
                && ((net.Grilles[0].Port==inside && net.Grilles[1].Port==outside)
                    || (net.Grilles[1].Port==inside && net.Grilles[0].Port==outside)),"real jet port geometry");
            int id=enclosureOf[inside], comp=airMoverComponents[inside];
            B04Need(id>0 && comp>0 && IsSealedComponent(comp) && airMoverComponents[outside]>0
                && airMoverComponents[outside]!=comp && !IsSealedComponent(airMoverComponents[outside])
                && first.InletCells!=null && first.InletCells.Length==14 && first.InletWeights!=null
                && first.InletWeights.Length==14,"real jet shared footprint shape");
            var footprint=new HashSet<int>(); double sum=0d;
            for(int i=0;i<14;i++)
            {
                int c=first.InletCells[i];float w=first.InletWeights[i];
                B04Need(c>=0 && c<Size && footprint.Add(c) && enclosureOf[c]==id && airMoverComponents[c]==comp
                    && ObstacleMask[c]>0f && B05Finite(w) && w>0f,"real jet footprint member");sum+=w;
            }
            B04Need(footprint.Contains(first.Inlet) && Math.Abs(sum-1d)<=1e-6,"real jet footprint weights");
            var outlets=new HashSet<int>();
            foreach(var p in nozzlePumps)
            {
                B04Need(p.Inlet==first.Inlet && p.Outlet>Width && p.Outlet<Size-Width && outlets.Add(p.Outlet)
                    && p.Outlet%Width>=first.Inlet%Width-15 && p.Outlet%Width<=first.Inlet%Width-4
                    && Math.Abs(p.Outlet/Width-first.Inlet/Width)<=1 && ObstacleMask[p.Outlet]>0f
                    && airMoverComponents[p.Outlet]==airMoverComponents[outside]
                    && !p.PinInlet && !p.PinOutlet && p.PinInletPressure==0f && p.PinOutletPressure==0f
                    && p.Rate==0f && B05Finite(p.Requested) && p.Requested>0f && B05Finite(p.Head) && p.Head>0f
                    && B05Finite(p.SweptPerPa) && p.SweptPerPa>0f
                    && DynamicStateCheckpoint.Equal(p.InletCells,first.InletCells)
                    && DynamicStateCheckpoint.Equal(p.InletWeights,first.InletWeights),"real jet pump identity/domain");
            }
            B04Need(B05Finite(nozzlePaPerUnit) && nozzlePaPerUnit>0f && B05Finite(nozzleAmbientPa) && nozzleAmbientPa>0f,"real jet pressure scales");
            return first;
        }
        private void B05CaptureRealJetIdentity(DynamicStateCheckpoint immutable,DynamicStateCheckpoint pressureBefore,NozzlePump[] pumps)
        {
            foreach(var captured in pumps)
            {
                // Rate is the only mutable pump field owned by the transaction.
                var p=captured;
                immutable.ArraySlot(()=>p.InletCells);immutable.ArraySlot(()=>p.InletWeights);
                // Checkpoint scalars are immutable (restoration never called on this checkpoint).
                immutable.Scalar(()=>p.Inlet,v=>p.Inlet=v);immutable.Scalar(()=>p.Outlet,v=>p.Outlet=v);
                immutable.Scalar(()=>p.Requested,v=>p.Requested=v);immutable.Scalar(()=>p.Head,v=>p.Head=v);
                immutable.Scalar(()=>p.SweptPerPa,v=>p.SweptPerPa=v);
                immutable.Scalar(()=>p.PinInlet,v=>p.PinInlet=v);immutable.Scalar(()=>p.PinOutlet,v=>p.PinOutlet=v);
                immutable.Scalar(()=>p.PinInletPressure,v=>p.PinInletPressure=v);immutable.Scalar(()=>p.PinOutletPressure,v=>p.PinOutletPressure=v);
                pressureBefore.Scalar(()=>p.Rate,v=>p.Rate=v);
            }
        }
        private double B05JetLaw(NozzlePump p,double inlet,double outlet)
        {
            double q=Math.Max(0d,Math.Min(p.Requested,p.Requested-(p.Requested/(double)p.Head)*(outlet-inlet)));
            return Math.Min(q,p.SweptPerPa*Math.Max(0d,nozzleAmbientPa+inlet*nozzlePaPerUnit));
        }
        private float[] B05JetSourceRhs(float[] rhs,NozzlePump[] pumps,float[] rates)
        {
            var effective=(float[])rhs.Clone();
            for(int j=0;j<pumps.Length;j++)
            {
                var p=pumps[j];float q=rates[j];
                for(int i=0;i<p.InletCells.Length;i++)effective[p.InletCells[i]]-=q*p.InletWeights[i];
                effective[p.Outlet]+=q;
            }
            return effective;
        }
        // Local exact shared-inlet response with external neighbours held at the
        // current iterate. This is an update proposal, NOT a terminal solution.
        // Rate law is monotone in total extraction; the scalar bracket is bounded
        // by zero and sum(requests). No pressure writes, extra sweeps or global solve.
        private float[] B05JetRates(GuardedPortBlock.Input input,DuctPreparationIdentity.Response response,
            NozzlePump[] pumps,float[] p,float[] rhs)
        {
            var layout=AffinePortLayout.Build(response,Size);
            var local=new GuardedPortBlock.Input {Width=Width,Height=Height,Mask=ObstacleMask,Pressure=p,
                X=FaceOpenX,Z=FaceOpenZ,Alpha=input.Alpha,Beta=input.Beta,Pn=input.Pn,Rhs=rhs,
                Ports=layout.Ports,Y=layout.Y,F0=layout.F0,AdditionalBlockCells=input.AdditionalBlockCells};
            double free,resistance;
            GuardedPortBlock.SharedInletResponse(local,pumps[0].InletCells,pumps[0].InletWeights,out free,out resistance);
            double lo=0d,hi=0d;foreach(var pump in pumps)hi+=pump.Requested;
            for(int k=0;k<48;k++)
            {
                double mid=.5*(lo+hi), a=free-resistance*mid,total=0d;
                foreach(var pump in pumps)total+=B05JetLaw(pump,a,p[pump.Outlet]);
                if(total>mid)lo=mid;else hi=mid;
            }
            double inlet=free-resistance*.5*(lo+hi);
            var rates=new float[pumps.Length];
            for(int j=0;j<rates.Length;j++)
            {
                rates[j]=(float)B05JetLaw(pumps[j],inlet,p[pumps[j].Outlet]);
                B04Need(B05Finite(rates[j]) && rates[j]>=0f && rates[j]<=pumps[j].Requested,"real jet proposed rate domain");
            }
            return rates;
        }
        private void B05WriteJetRejectedTerminal(long ordinal,long generation,DuctPreparationIdentity.Response s,
            AffineDynamicSolve.Result result,List<float[]> updates,float[] baseRhs)
        {
            var a=result.Solve.Final;
            var b=B04Header("ao.b04.jet-terminal-rejected.v1",ordinal).Append(",\"generation\":").Append(generation)
                .Append(",\"width\":").Append(Width).Append(",\"height\":").Append(Height);
            B04Number(b,"paPerUnit",s.PaPerUnit);B04Number(b,"fPerQ",s.FPerQ);
            B04IntArray(b,"portCells",s.PortCells);B04IntArray(b,"order",s.Order);B04IntArray(b,"counts",s.Counts);
            B04IntArray(b,"starts",s.Starts);B04IntArray(b,"offsets",s.Offsets);B04Vector(b,"open",s.Open.Length,i=>s.Open[i]?1:0);
            B04DoubleArray(b,"packedY",s.Y);B04DoubleArray(b,"f0",s.F0);B04DoubleArray(b,"exactFlow",result.FullFlow);
            B04FieldArray(b,"pressure",a.Pressure);B04FieldArray(b,"mask",a.Mask);B04FieldArray(b,"x",a.X);B04FieldArray(b,"z",a.Z);
            B04FieldArray(b,"alpha",a.Alpha);B04FieldArray(b,"beta",a.Beta);B04FieldArray(b,"pn",a.Pn);B04FieldArray(b,"rhs",a.Rhs);
            B04FieldArray(b,"baseRhs",baseRhs);B05AppendNozzleState(b);B05WriteJetTerminal(b,updates,a.Pressure);
            // nozzlePumps[].rate remains the live zero. The discarded rates are
            // jetRateUpdates[-1], NOT a Record or transport receipt.
            GuardedWriteEvidence(B04Path("jet-terminal-rejected",ordinal),b.Append('}').ToString());
        }
        private void B05WriteJetTerminal(StringBuilder b,List<float[]> updates,float[] pressure)
        {
            b.Append(",\"jetRateUpdates\":[");
            for(int i=0;i<updates.Count;i++)
            {
                if(i>0)b.Append(',');var row=updates[i];MatrixTraceArray(b,row.Length,j=>row[j]);
            }
            b.Append(']');
            B04Number(b,"jetLoadedInlet",NozzleLoadedInlet(nozzlePumps[0],pressure));
            B04Vector(b,"jetLoadedOutlets",nozzlePumps.Count,j=>pressure[nozzlePumps[j].Outlet]);
            B04Vector(b,"jetTerminalLaw",nozzlePumps.Count,j=>B05JetLaw(nozzlePumps[j],NozzleLoadedInlet(nozzlePumps[j],pressure),pressure[nozzlePumps[j].Outlet]));
            b.Append(",\"legacyDiagnosticNozzleExcluded\":true");
        }
    }
}
