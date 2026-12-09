using System;
using System.IO;
using AtmosphereOverhaul.RimWorld;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        private void B05RequirePreparedSky(DuctNetwork net)
        {
            B04Need(net!=null && net.Prepared && !net.Recorded && net.Grilles.Length==2 && net.Skies.Length==1
                && net.Fans.Length==0 && net.ComponentCount==1 && net.NodeCount==8
                && net.SkyActive(0) && net.SkyOpen[0]>.5f && net.SkyKey[0]>=0,"B05 prepared cowl topology");
            int g=net.SkyGrille[0];
            B04Need(g>=0 && g<2 && !net.GrilleIsOpen(g) && net.GrilleIsOpen(1-g)
                && net.Grilles[g].Port==net.Skies[0].Duct && net.GrilleComponent[g]==0 && net.GrilleComponent[1-g]==0,
                "B05 cowl/room grille ownership");
        }
        // Exact manufactured pump only. Real pins, availability limit and multiple
        // pumps remain outside this admission; do not broaden it for actual jets.
        private NozzlePump B05RequireR12Pump(DuctNetwork net)
        {
            B04Need(B05NozzleTrial && net!=null && net.Prepared && !net.Recorded
                && net.Grilles.Length==2 && net.Skies.Length==0 && net.Fans.Length==0
                && net.ComponentCount==1 && net.NodeCount==8 && net.GrilleIsOpen(0) && net.GrilleIsOpen(1)
                && net.GrilleComponent[0]==0 && net.GrilleComponent[1]==0 && nozzlePumps.Count==1,
                "B05 nozzle prepared topology");
            var pump=nozzlePumps[0];
            bool outlet=B04Field("SCENARIO","R12Outlet");
            B04Need(pump.Requested==(B05ZeroTrial?0f:0.02f) && pump.Rate==0f && pump.Head==100f && pump.SweptPerPa==0f
                && !pump.PinInlet && !pump.PinOutlet && pump.PinInletPressure==0f && pump.PinOutletPressure==0f,
                "B05 pressure-only pump state");
            B04Need(outlet ? pump.InletCells==null && pump.InletWeights==null
                : pump.InletCells!=null && pump.InletCells.Length==13 && pump.InletWeights!=null
                  && pump.InletWeights.Length==pump.InletCells.Length,"B05 pump footprint shape");
            int inside=outlet?pump.Outlet:pump.Inlet+1, outside=outlet?pump.Inlet:pump.Outlet;
            B04Need(inside>0 && inside<Size && outside>=0 && outside<Size && outside==inside+7
                && inside/Width==outside/Width && (outlet || pump.Inlet/Width==inside/Width)
                && ((net.Grilles[0].Port==inside && net.Grilles[1].Port==outside)
                    || (net.Grilles[1].Port==inside && net.Grilles[0].Port==outside)),"B05 actual nozzle endpoints");
            int id=enclosureOf[inside], comp=airMoverComponents[inside];
            B04Need(id>0 && comp>0 && IsSealedComponent(comp) && airMoverComponents[outside]>0
                && airMoverComponents[outside]!=comp && !IsSealedComponent(airMoverComponents[outside]),"B05 nozzle endpoint topology");
            if(!outlet)
            {
                var seen=new System.Collections.Generic.HashSet<int>(); double sum=0d;
                for(int j=0;j<pump.InletCells.Length;j++)
                {
                    int c=pump.InletCells[j]; float weight=pump.InletWeights[j];
                    B04Need(c>=0 && c<Size && seen.Add(c) && enclosureOf[c]==id && airMoverComponents[c]==comp
                        && ObstacleMask[c]>0f && weight>0f && !float.IsInfinity(weight),"B05 nozzle spread membership");
                    sum+=weight;
                }
                B04Need(seen.Contains(pump.Inlet) && seen.Contains(inside) && Math.Abs(sum-1d)<=1e-6,"B05 nozzle spread weights");
            }
            return pump;
        }
        private void B05RequirePreparedBoundary(DuctNetwork net)
        {
            if(B06R10Trial) B06RequireR10Passive(net);
            else if(B05JetTrial) B05RequireRealJet(net); else if(B05NozzleTrial) B05RequireR12Pump(net); else B05RequirePreparedSky(net);
        }
        // B06 R10 uses the same bounded affine transaction, but neither sky nor
        // nozzle admission. Passive does not imply zero F0 after transport.
        private void B06RequireR10Passive(DuctNetwork net)
        {
            B04Need(B06R10Trial && net!=null && net.Prepared && !net.Recorded
                && net.Grilles.Length==2 && net.ComponentCount==1 && net.NodeCount==8
                && net.Skies.Length==0 && net.Fans.Length==0 && nozzlePumps.Count==0
                && net.Grilles[0].Port==2578 && net.Grilles[1].Port==2585
                && net.Grilles[0].Floor && net.Grilles[1].Floor
                && net.GrilleIsOpen(0) && net.GrilleIsOpen(1)
                && net.GrilleComponent[0]==0 && net.GrilleComponent[1]==0
                && net.F0s.Length==2,"B06 R10 passive topology");
            double f0=net.F0s[0], f1=net.F0s[1];
            B04Need(B05Finite(f0) && B05Finite(f1)
                && Math.Abs(f0+f1)<=1e-10*Math.Max(1d,Math.Max(Math.Abs(f0),Math.Abs(f1))),
                "B06 R10 balanced intercept");
        }
        // The actual nozzle-touched enclosure remains ineligible for coarse
        // correction. Reuse only the bounded implicit local block, including
        // the two ordinary active ports. No change to A's eligibility.
        private int[] B05NozzleBlockCells(DuctNetwork net,int[][] coarseGroups)
        {
            var pump=B05JetTrial?B05RequireRealJet(net):B05RequireR12Pump(net);
            bool outlet=B04Field("SCENARIO","R12Outlet");
            int inside=B05JetTrial?pump.Inlet+4:outlet?pump.Outlet:pump.Inlet+1;
            int outside=B05JetTrial?inside+7:outlet?pump.Inlet:pump.Outlet;
            int id=enclosureOf[inside], component=airMoverComponents[inside];
            var cells=new System.Collections.Generic.List<int>(); int count=0;
            for(int c=0;c<Size;c++)if(enclosureOf[c]==id)
            {
                B04Need(c%Width>0 && c%Width<Width-1 && c/Width>0 && c/Width<Height-1
                    && ObstacleMask[c]>0 && RoofMask[c]>.5f && airMoverComponents[c]==component
                    && c!=outside,"B05 nozzle block membership");
                if(coarseGroups!=null)foreach(int[] g in coarseGroups)
                    B04Need(Array.IndexOf(g,c)<0,"B05 nozzle block overlaps coarse support");
                count++; if(c!=inside)cells.Add(c);
                B04Need(count+1<=GuardedPortBlock.MaxBlockCells,"B05 nozzle block cap");
            }
            B04Need(count==35 && cells.Count==34,"B05 nozzle actual 35-cell enclosure");
            return cells.ToArray();
        }
        // R11Open / R12 only: expand the existing implicit block, NOT the coarse basis.
        // Use the actual roofed enclosure (including the opened wall cell).
        // Boundary faces stay in the represented diagonal and residual.
        private int[] B05OpenBlockCells(DuctNetwork net,int[][] coarseGroups)
        {
            if(B05NozzleTrial)return B05NozzleBlockCells(net,coarseGroups);
            if(!B04Field("SCENARIO","R11Open"))return null;
            int active=net.Grilles[1-net.SkyGrille[0]].Port;
            int id=enclosureOf[active], component=airMoverComponents[active];
            B04Need(id>0 && component>0 && !IsSealedComponent(component),"B05 open block enclosure");
            var cells=new System.Collections.Generic.List<int>(); bool crossing=false;
            for(int c=0;c<Size;c++)if(enclosureOf[c]==id)
            {
                B04Need(c%Width>0 && c%Width<Width-1 && c/Width>0 && c/Width<Height-1
                    && ObstacleMask[c]>0 && RoofMask[c]>.5f && airMoverComponents[c]==component,"B05 open block membership");
                B04Need(c!=net.Grilles[net.SkyGrille[0]].Port,"B05 open block closed grille");
                if(coarseGroups!=null)foreach(int[] g in coarseGroups)
                    B04Need(Array.IndexOf(g,c)<0,"B05 open block overlaps coarse support");
                if(c!=active)cells.Add(c);
                B04Need(cells.Count<GuardedPortBlock.MaxBlockCells,"B05 open block cap");
                crossing |= (enclosureOf[c-1]!=id && FaceOpenX[c-1]>0f) || (enclosureOf[c+1]!=id && FaceOpenX[c]>0f)
                    || (enclosureOf[c-Width]!=id && FaceOpenZ[c-Width]>0f) || (enclosureOf[c+Width]!=id && FaceOpenZ[c]>0f);
            }
            B04Need(cells.Count>0 && crossing,"B05 open block requires real boundary crossing");
            return cells.ToArray();
        }
        private const float B05RateDefectLimit=1e-6f;
        // At a fixed point the old free-pressure recovery cancels its local
        // resistance denominator. Evaluate the existing clipped law at the
        // represented (loaded) endpoints, without a second pressure write.
        private static float NozzleLoadedInlet(NozzlePump pump,float[] p)
        {
            if(pump.InletCells==null)return p[pump.Inlet];
            float inlet=0f;
            for(int i=0;i<pump.InletCells.Length;i++)inlet+=pump.InletWeights[i]*p[pump.InletCells[i]];
            return inlet;
        }
        private static float NozzleLoadedRate(NozzlePump pump,float[] p)
        {
            float rate=SolveNozzleRate(pump.Requested,pump.Head,p[pump.Outlet]-NozzleLoadedInlet(pump,p),0f);
            B04Need(!float.IsNaN(rate) && !float.IsInfinity(rate) && rate>=0f && rate<=pump.Requested,"nozzle rate domain");
            return rate;
        }
        // The native deflation/volume-source convention is -q at inlet and
        // +q at outlet. Full represented diagonal is handled by the solver.
        private static float[] NozzleSourceRhs(float[] baseRhs,NozzlePump pump,float rate)
        {
            var effective=(float[])baseRhs.Clone();
            if(pump.InletCells==null)effective[pump.Inlet]-=rate;
            else for(int i=0;i<pump.InletCells.Length;i++)effective[pump.InletCells[i]]-=rate*pump.InletWeights[i];
            effective[pump.Outlet]+=rate;
            return effective;
        }
        private void B05RequireDuctBasis(CoupledCoarseSystem basis,string skip)
        {
            bool open=B05NozzleTrial || B04Field("SCENARIO","R11Open");
            B04Need(open ? basis==null && skip=="no_eligible_closed_duct_component"
                : basis!=null && basis.Groups.Length==1 && basis.Groups[0].Cells.Length==35 && skip==null,
                "B05 actual duct basis eligibility: "+skip);
        }
    }
}
