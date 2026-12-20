using System;
using System.Collections.Generic;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        private static void RequireJet(bool ok, string why)
        { if (!ok) throw new InvalidOperationException("Nozzle jet: " + why); }
        private static bool IsFiniteNumber(double v) => !double.IsNaN(v) && !double.IsInfinity(v);
        private void CapturePumpIdentity(DynamicStateCheckpoint immutable,DynamicStateCheckpoint pressureBefore,NozzlePump[] pumps)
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
        private double JetRateLaw(NozzlePump p,double inlet,double outlet)
        {
            double q=Math.Max(0d,Math.Min(p.Requested,p.Requested-(p.Requested/(double)p.Head)*(outlet-inlet)));
            return Math.Min(q,p.SweptPerPa*Math.Max(0d,nozzleAmbientPa+inlet*nozzlePaPerUnit));
        }
        private float[] JetSourceRhs(float[] rhs,NozzlePump[] pumps,float[] rates)
        {
            var effective=(float[])rhs.Clone();
            for(int j=0;j<pumps.Length;j++)
            {
                var p=pumps[j];float q=rates[j];
                if(p.InletCells==null)effective[p.Inlet]-=q;
                else for(int i=0;i<p.InletCells.Length;i++)effective[p.InletCells[i]]-=q*p.InletWeights[i];
                effective[p.Outlet]+=q;
            }
            return effective;
        }
        // Local exact shared-inlet response with external neighbours held at the
        // current iterate. This is an update proposal, NOT a terminal solution.
        // Rate law is monotone in total extraction; the scalar bracket is bounded
        // by zero and sum(requests). No pressure writes, extra sweeps or global solve.
        private float[] ProposeJetRates(GuardedPortBlock.Input input,DuctPreparationIdentity.Response response,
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
                foreach(var pump in pumps)total+=JetRateLaw(pump,a,p[pump.Outlet]);
                if(total>mid)lo=mid;else hi=mid;
            }
            double inlet=free-resistance*.5*(lo+hi);
            var rates=new float[pumps.Length];
            for(int j=0;j<rates.Length;j++)
            {
                rates[j]=(float)JetRateLaw(pumps[j],inlet,p[pumps[j].Outlet]);
                RequireJet(IsFiniteNumber(rates[j]) && rates[j]>=0f && rates[j]<=pumps[j].Requested,"real jet proposed rate domain");
            }
            return rates;
        }

        // The pumps of one intake, with estimates of how far the pressure at
        // both ends moves for one unit of flow. They only damp the update: at
        // the fixed point each rate follows the jet law exactly.
        private sealed class JetGroup { internal int[] Pumps; internal double Inlet; internal double[] Outlet; }

        // A jet end in open air sees about ln(range/footprint)/2pi.
        private const double OpenAirJetResistance = .5;

        private JetGroup[] BuildJetGroups(NozzlePump[] pumps,float[] alpha,float[] beta)
        {
            EnsureEnclosures();
            var members=new SortedDictionary<int,List<int>>();
            for(int j=0;j<pumps.Length;j++)
            {
                if(!members.TryGetValue(pumps[j].Inlet,out var list))members.Add(pumps[j].Inlet,list=new List<int>());
                list.Add(j);
            }
            var shared=new Dictionary<int,double>();
            // A whole room moves together. Each jet assumes every other jet
            // works on the same room, so simultaneous updates stay damped.
            double Room(int e)
            {
                if(e<=0)return 0d;
                if(shared.TryGetValue(e,out double r))return r;
                double weight=0d;
                for(int n=0;n<enclosureCount[e];n++){int c=enclosureCells[enclosureStart[e]+n];weight+=alpha[c]+beta[c];}
                for(int k=0;k<enclosureBoundaryCount[e];k++)
                {
                    int b=enclosureBoundaryStart[e]+k;
                    weight+=boundaryAxisX[b]?FaceOpenX[boundaryFace[b]]:FaceOpenZ[boundaryFace[b]];
                }
                return shared[e]=weight>0d?members.Count/weight:0d;
            }
            var groups=new JetGroup[members.Count]; int g=0;
            foreach(var pair in members)
            {
                int[] list=pair.Value.ToArray();int room=enclosureOf[pair.Key];bool leaves=false;
                var outlet=new double[list.Length];
                for(int i=0;i<list.Length;i++)
                {
                    int e=enclosureOf[pumps[list[i]].Outlet];
                    if(e!=room){leaves=true;outlet[i]=Room(e);}
                }
                groups[g++]=new JetGroup{Pumps=list,Inlet=OpenAirJetResistance+(leaves?Room(room):0d),Outlet=outlet};
            }
            return groups;
        }

        // Update from the current iterate, which already holds the old rates.
        // The total is monotone, so one bracket per intake is enough.
        private float[] ProposeGeneralJetRates(NozzlePump[] pumps,JetGroup[] groups,float[] old,float[] p)
        {
            var rates=new float[pumps.Length];
            foreach(var group in groups)
            {
                var first=pumps[group.Pumps[0]];double inlet=0d,before=0d,lo=0d,hi=0d;
                if(first.InletCells==null)inlet=p[first.Inlet];
                else for(int i=0;i<first.InletCells.Length;i++)inlet+=(double)first.InletWeights[i]*p[first.InletCells[i]];
                foreach(int j in group.Pumps){hi+=pumps[j].Requested;if(old!=null)before+=old[j];}
                double Rate(int i,double total)
                {
                    var pump=pumps[group.Pumps[i]];double change=total-before;
                    return JetRateLaw(pump,inlet-group.Inlet*change,p[pump.Outlet]+group.Outlet[i]*change);
                }
                for(int k=0;k<48;k++)
                {
                    double mid=.5*(lo+hi),total=0d;
                    for(int i=0;i<group.Pumps.Length;i++)total+=Rate(i,mid);
                    if(total>mid)lo=mid;else hi=mid;
                }
                for(int i=0;i<group.Pumps.Length;i++)
                {
                    int j=group.Pumps[i];rates[j]=(float)Rate(i,.5*(lo+hi));
                    RequireJet(IsFiniteNumber(rates[j]) && rates[j]>=0f && rates[j]<=pumps[j].Requested,"general jet proposed rate domain");
                }
            }
            return rates;
        }
    }
}
