using System;
using System.Collections.Generic;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // First opt-in increment: one frozen regression solve only. No public
        // tuning change, no Legacy/RhsOnly dispatch change, no flow refresh.
        private void ApplyRestrictedAtmosphericCorrection(CoupledCoarseSystem system)
        {
            var s = frozenPressure;
            if (s == null || !s.Enabled || !s.AtmosphericCorrection) return;
            try
            {
                if (!UseEnclosureDeflation)
                    throw new InvalidOperationException("Atmospheric correction disabled by UseEnclosureDeflation.");
                if (system.P != Pressure.Read || s.DuctCells == null || s.AtmosphericReport != null)
                    throw new InvalidOperationException("Invalid atmospheric correction boundary.");
                var decisions=ClassifyAtmosphericSupports(s,system);
                var plans=new List<RestrictedAtmosphericCorrection.Proposal>();
                var selected=new List<RestrictedAtmosphericSupport.Decision>();
                var b=new StringBuilder();
                var net=Ducts;
                int total=0;
                b.Append("{\"sweep\":").Append(LastSolveSweeps).Append(",\"paPerUnit\":");
                MatrixTraceNumber(b,net.PaPerUnit);
                b.Append(",\"portPressureBefore\":"); MatrixTraceArray(b,s.Ports.Length,i=>Pressure.Read[s.Ports[i]]);
                b.Append(",\"ductPressureBefore\":"); MatrixTraceArray(b,s.DuctCells.Length,i=>Pressure.Read[s.DuctCells[i]]);
                b.Append(",\"workingFlowBefore\":"); MatrixTraceArray(b,s.Ports.Length,i=>net.Fs[i]);
                b.Append(",\"recordedFlowBefore\":"); MatrixTraceArray(b,s.Ports.Length,i=>net.FRecorded[i]);
                b.Append(",\"recordedPressureBefore\":"); MatrixTraceArray(b,s.Ports.Length,i=>net.PortEvalUnits[i]);
                b.Append(",\"recordedBefore\":").Append(net.Recorded?"true":"false");
                b.Append(",\"regions\":[");
                foreach (var d in decisions)
                {
                    if (!d.Eligible) continue;
                    total+=d.Cells.Length;
                    if (total>RestrictedAtmosphericSupport.MaxCells)
                        throw new InvalidOperationException("Atmospheric diagnostic total cell cap.");
                    var rows=FrozenPressureRows.Capture(Width,Height,d.Cells,
                        ObstacleMask,RoofMask,FaceOpenX,FaceOpenZ,s.Ports,
                        compAlpha,compBeta,compPn,compRhs,Pressure.Read,StoredPressurePa,
                        enclosureOf,aggregateOf,enclosureCount,aggregateCount,externalDivergence,Temperature.Read);
                    var plan=RestrictedAtmosphericCorrection.Propose(Width,rows,d.Aggregates,net.PaPerUnit);
                    if (plans.Count!=0) b.Append(',');
                    b.Append("{\"enclosure\":").Append(d.Enclosure).Append(",\"status\":");
                    MatrixTraceString(b,plan.Status); b.Append(",\"reason\":"); MatrixTraceString(b,plan.Reason);
                    b.Append(",\"rowsBefore\":"); FrozenWriteRows(b,rows);
                    b.Append(",\"physicalFaces\":[");
                    for(int i=0;i<d.Cells.Length;i++)
                    {
                        if(i!=0)b.Append(',');
                        int c=d.Cells[i];
                        MatrixTraceArray(b,4,k=>k==0?s.SupportPhysicalX[c-1]:k==1?s.SupportPhysicalX[c]:
                            k==2?s.SupportPhysicalZ[c-Width]:s.SupportPhysicalZ[c]);
                    }
                    b.Append("],\"ventFaces\":[");
                    for(int i=0;i<d.Cells.Length;i++)
                    {
                        if(i!=0)b.Append(',');
                        int c=d.Cells[i];
                        MatrixTraceArray(b,4,k=>k==0?chokeBaseX[c-1]:k==1?chokeBaseX[c]:
                            k==2?chokeBaseZ[c-Width]:chokeBaseZ[c]);
                    }
                    b.Append("],\"pressureAfter\":"); MatrixTraceArray(b,d.Cells.Length,i=>plan.Pressure[i]);
                    if(plan.Status=="Accepted")
                    {
                        b.Append(",\"aggregateShifts\":"); MatrixTraceArray(b,plan.Shifts.Length,i=>plan.Shifts[i]);
                        b.Append(",\"constantShift\":"); MatrixTraceNumber(b,plan.ConstantShift);
                        b.Append(",\"energyChange\":"); MatrixTraceNumber(b,plan.EnergyChange);
                        b.Append(",\"signedAfter\":"); MatrixTraceNumber(b,plan.SignedAfter);
                        b.Append(",\"maxShiftPa\":"); MatrixTraceNumber(b,plan.MaxShiftPa);
                    }
                    b.Append('}');
                    selected.Add(d); plans.Add(plan);
                }
                if(plans.Count==0) throw new InvalidOperationException("No eligible atmospheric support.");
                b.Append("],\"outsidePressureUnchanged\":true}");
                string report=b.ToString();
                if(Encoding.UTF8.GetByteCount(report)>500000)
                    throw new InvalidOperationException("Atmospheric report byte cap.");
                // All proposals and bounded serialization precede any writes.
                // Each accepted enclosure is disjoint by classifier construction.
                // Rejected proposals leave the original iterate unchanged.
                var original=(float[])system.P.Clone();
                var expected=(float[])original.Clone();
                for(int g=0;g<plans.Count;g++)
                    if(plans[g].Status=="Accepted")
                        for(int i=0;i<selected[g].Cells.Length;i++)
                            expected[selected[g].Cells[i]]=plans[g].Pressure[i];
                try
                {
                    for(int g=0;g<plans.Count;g++)
                        if(plans[g].Status=="Accepted")
                            for(int i=0;i<selected[g].Cells.Length;i++)
                                system.P[selected[g].Cells[i]]=plans[g].Pressure[i];
                    // Check actual writes, including all uncaptured cells, bitwise.
                    for(int i=0;i<Size;i++)
                        if(BitConverter.SingleToInt32Bits(system.P[i])!=BitConverter.SingleToInt32Bits(expected[i]))
                            throw new InvalidOperationException("Atmospheric write verification failed.");
                    s.AtmosphericReport=report;
                }
                catch
                {
                    Array.Copy(original,system.P,Size);
                    throw;
                }
            }
            catch(Exception ex) { FrozenFail(s,ex); }
        }
    }
}
