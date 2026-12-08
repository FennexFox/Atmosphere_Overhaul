using System;
using System.Collections.Generic;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // Measurement-owned, explicitly enabled development path. No frozen
        // fixture dependency, and no changes to the default/Legacy/RhsOnly path.
        private sealed class RuntimeAtmosphericSession
        {
            internal bool Enabled = true;
            internal string Error;
            internal int ReportBytes;
            internal float[] PhysicalX, PhysicalZ;
            internal List<string> Corrections;
            internal readonly List<string> Solves = new List<string>();
        }
        private RuntimeAtmosphericSession runtimeAtmospheric;
        internal void StartRuntimeAtmosphericCorrection()
        {
            if (runtimeAtmospheric != null && runtimeAtmospheric.Enabled)
                throw new InvalidOperationException("Runtime atmospheric session already active.");
            runtimeAtmospheric = new RuntimeAtmosphericSession();
        }
        internal void StopRuntimeAtmosphericCorrection()
        {
            if (runtimeAtmospheric != null) runtimeAtmospheric.Enabled = false;
        }

        private void RuntimeAtmosphericBeforeVent()
        {
            var s = runtimeAtmospheric;
            if (s == null || !s.Enabled) return;
            if (s.Corrections != null || s.Solves.Count >= 500)
                throw new InvalidOperationException("Runtime atmospheric solve capture bounds.");
            using (E4Timing.Scope timing = E4Timing.Begin(E4Timing.Event.AtmosphericPhysicalSnapshot))
            {
            s.Corrections = new List<string>();
            // Physical faces must be captured before vent conductance and choke,
            // never reconstructed from the final effective stencil.
            s.PhysicalX = (float[])FaceOpenX.Clone();
            s.PhysicalZ = (float[])FaceOpenZ.Clone();
            }
        }

        private void RuntimeAtmosphericEnd(LocalAtmosphereSolverPath path)
        {
            var s = runtimeAtmospheric;
            if (s == null || !s.Enabled) return;
            using (E4Timing.Scope timing = E4Timing.Begin(E4Timing.Event.AtmosphericSolveReport))
            {
            if (s.Corrections == null)
                throw new InvalidOperationException("Missing runtime atmospheric solve start.");
            var b = new StringBuilder();
            b.Append("{\"solve\":").Append(s.Solves.Count + 1)
                .Append(",\"sweeps\":").Append(LastSolveSweeps).Append(",\"path\":");
            MatrixTraceString(b, path.ToString());
            b.Append(",\"corrections\":[").Append(string.Join(",", s.Corrections)).Append("]}");
            s.Solves.Add(b.ToString());
            s.Corrections = null; s.PhysicalX = null; s.PhysicalZ = null;
            }
        }

        private void ApplyRuntimeAtmosphericCorrection(DuctNetwork net, float[] p,
            CoupledCoarseSystem system, string skip)
        {
            var s = runtimeAtmospheric;
            if (s == null || !s.Enabled || s.Error != null) return;
            using (E4Timing.Scope timing = E4Timing.Begin(E4Timing.Event.AtmosphericTotal))
            try
            {
                if (s.Corrections == null || s.PhysicalX == null || s.PhysicalZ == null
                    || s.Corrections.Count >= 64 || p != Pressure.Read || net != Ducts
                    || (system != null && system.P != p) || (system == null && string.IsNullOrEmpty(skip)))
                    throw new InvalidOperationException("Invalid runtime atmospheric boundary.");
                var b = new StringBuilder();
                b.Append("{\"sweep\":").Append(LastSolveSweeps).Append(",\"coupledSkip\":");
                MatrixTraceString(b, skip);
                if (!UseEnclosureDeflation)
                {
                    s.Corrections.Add(b.Append(",\"status\":\"disabled\",\"decisions\":{},\"regions\":[]}").ToString());
                    return;
                }

                // Refresh native partition if its connectivity version changed.
                // The classifier still checks the CURRENT three face fields and
                // full reverse membership, even if native topology was cached.
                RestrictedAtmosphericSupport.Decision[] decisions;
                using (E4Timing.Scope supportTiming = E4Timing.Begin(E4Timing.Event.AtmosphericSupport))
                {
                    EnsureEnclosures();
                    decisions = ClassifyAtmosphericSupports(s.PhysicalX, s.PhysicalZ, system);
                }
                var reasons = new SortedDictionary<string,int>(StringComparer.Ordinal);
                var selected = new List<RestrictedAtmosphericSupport.Decision>();
                int cells = 0;
                foreach (var d in decisions)
                {
                    int count; reasons.TryGetValue(d.Reason, out count);
                    reasons[d.Reason] = count + 1;
                    if (!d.Eligible) continue;
                    selected.Add(d); cells += d.Cells.Length;
                }
                b.Append(",\"decisions\":{"); bool first = true;
                foreach (var pair in reasons)
                {
                    if (!first) b.Append(','); first = false;
                    MatrixTraceString(b, pair.Key); b.Append(':').Append(pair.Value);
                }
                b.Append('}');
                // Same bounded numerical domain as the frozen increment.
                // Never silently truncate the set of eligible enclosures.
                if (cells > RestrictedAtmosphericSupport.MaxCells || net.Grilles.Length > FrozenPressureRows.MaxPorts)
                {
                    s.Corrections.Add(b.Append(",\"status\":\"limit\",\"regions\":[]}").ToString());
                    return;
                }
                if (selected.Count == 0)
                {
                    s.Corrections.Add(b.Append(",\"status\":\"no_eligible\",\"regions\":[]}").ToString());
                    return;
                }
                var ports = new int[net.Grilles.Length];
                for (int g=0; g<ports.Length; g++) ports[g] = net.Grilles[g].Port;
                var plans = new List<RestrictedAtmosphericCorrection.Proposal>();
                b.Append(",\"status\":\"evaluated\",\"regions\":[");
                foreach (var d in selected)
                {
                    double[][] rows;
                    using (E4Timing.Scope rowsTiming = E4Timing.Begin(E4Timing.Event.AtmosphericRows))
                        rows = FrozenPressureRows.Capture(Width, Height, d.Cells,
                        ObstacleMask, RoofMask, FaceOpenX, FaceOpenZ, ports,
                        compAlpha, compBeta, compPn, compRhs, p, StoredPressurePa,
                        enclosureOf, aggregateOf, enclosureCount, aggregateCount,
                        externalDivergence, Temperature.Read);
                    RestrictedAtmosphericCorrection.Proposal plan;
                    using (E4Timing.Scope proposalTiming = E4Timing.Begin(E4Timing.Event.AtmosphericProposal))
                        plan = RestrictedAtmosphericCorrection.Propose(Width, rows, d.Aggregates, net.PaPerUnit);
                    if (plans.Count != 0) b.Append(',');
                    plans.Add(plan);
                    b.Append("{\"enclosure\":").Append(d.Enclosure).Append(",\"cells\":").Append(d.Cells.Length)
                        .Append(",\"aggregates\":").Append(d.Aggregates.Length).Append(",\"status\":");
                    MatrixTraceString(b, plan.Status); b.Append(",\"reason\":"); MatrixTraceString(b, plan.Reason);
                    if (plan.Status == "Accepted")
                    {
                        b.Append(",\"energyChange\":"); MatrixTraceNumber(b, plan.EnergyChange);
                        b.Append(",\"signedAfter\":"); MatrixTraceNumber(b, plan.SignedAfter);
                        b.Append(",\"maxShiftPa\":"); MatrixTraceNumber(b, plan.MaxShiftPa);
                    }
                    else if (plan.Status != "Rejected")
                        throw new InvalidOperationException("Unknown atmospheric proposal outcome.");
                    if (plan.HasFinalCandidate)
                    {
                        // Nonfinite diagnostics are serialized as null by MatrixTraceNumber.
                        // Never serialize rejected pressure as though it were committed.
                        b.Append(",\"candidate\":{\"linear\":"); MatrixTraceNumber(b, plan.CandidateLinear);
                        b.Append(",\"quadratic\":"); MatrixTraceNumber(b, plan.CandidateQuadratic);
                        b.Append(",\"energy\":"); MatrixTraceNumber(b, plan.CandidateEnergy);
                        b.Append(",\"energyTolerance\":"); MatrixTraceNumber(b, plan.CandidateEnergyTolerance);
                        b.Append(",\"signedAfter\":"); MatrixTraceNumber(b, plan.CandidateSigned);
                        b.Append(",\"scaleSum\":"); MatrixTraceNumber(b, plan.CandidateScaleSum);
                        b.Append(",\"maxShiftPa\":"); MatrixTraceNumber(b, plan.CandidateMaxShiftPa);
                        b.Append('}');
                    }
                    b.Append('}');
                }
                // All proposals and evidence are prepared before any pressure writes.
                // Verify the entire actual field; no transport/flow arrays are written.
                using (E4Timing.Scope reportTiming = E4Timing.Begin(E4Timing.Event.AtmosphericReportAndVerification))
                {
                string report = b.Append("],\"outsidePressureUnchanged\":true}").ToString();
                int bytes = Encoding.UTF8.GetByteCount(report);
                if (bytes > 128000 || bytes > 12*1024*1024 - s.ReportBytes)
                    throw new InvalidOperationException("Runtime atmospheric correction record cap.");
                var original = (float[])p.Clone();
                var expected = (float[])original.Clone();
                for (int g=0; g<plans.Count; g++)
                    if (plans[g].Status == "Accepted")
                        for (int i=0; i<selected[g].Cells.Length; i++)
                            expected[selected[g].Cells[i]] = plans[g].Pressure[i];
                try
                {
                    using (E4Timing.Scope commitTiming = E4Timing.Begin(E4Timing.Event.AtmosphericCommit))
                    {
                    for (int g=0; g<plans.Count; g++)
                        if (plans[g].Status == "Accepted")
                            for (int i=0; i<selected[g].Cells.Length; i++)
                                p[selected[g].Cells[i]] = plans[g].Pressure[i];
                    }
                    for (int i=0; i<Size; i++)
                        if (BitConverter.SingleToInt32Bits(p[i]) != BitConverter.SingleToInt32Bits(expected[i]))
                            throw new InvalidOperationException("Runtime atmospheric pressure write verification failed.");
                    s.Corrections.Add(report);
                    s.ReportBytes += bytes;
                }
                catch
                {
                    Array.Copy(original, p, Size);
                    throw;
                }
                }
            }
            catch (Exception ex)
            {
                // All following corrections are disabled. The independent
                // evidence validator rejects this run rather than hiding a fault.
                s.Error = ex.GetType().Name + ": " + ex.Message;
            }
        }

        internal string ExportRuntimeAtmosphericCorrection(string runId, int mapId)
        {
            var s = runtimeAtmospheric;
            if (s == null || s.Enabled)
                throw new InvalidOperationException("Missing stopped runtime atmospheric session.");
            var b = new StringBuilder();
            b.Append("{\"schema\":\"ao.runtime-atmospheric.v2\",\"runId\":"); MatrixTraceString(b, runId);
            b.Append(",\"assemblyMvid\":");
            MatrixTraceString(b, typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
            b.Append(",\"mapId\":").Append(mapId).Append(",\"enabled\":false,\"error\":");
            MatrixTraceString(b, s.Error);
            b.Append(",\"unfinishedSolve\":").Append(s.Corrections != null ? "true" : "false");
            b.Append(",\"solves\":[").Append(string.Join(",", s.Solves)).Append("]}");
            string json = b.ToString();
            if (Encoding.UTF8.GetByteCount(json) > 16*1024*1024-3)
                throw new InvalidOperationException("Runtime atmospheric export byte cap.");
            return json;
        }
    }
}
