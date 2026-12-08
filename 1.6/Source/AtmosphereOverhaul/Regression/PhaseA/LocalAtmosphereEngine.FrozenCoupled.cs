using System;
using System.Collections.Generic;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // E1b is a restricted conditional reference, not a full-map solve.
        // The outside grille pressure is an observed boundary value at each
        // snapshot. Only the two complete roofed components are unknowns.
        private const int FrozenCoupledMaxCells = 512, FrozenCoupledMaxSnapshots = 18;
        private void FrozenCoupledPhysical(FrozenPressureSession s)
        {
            if (s.DuctCells == null) return;
            s.SupportPhysicalX = (float[])FaceOpenX.Clone();
            s.SupportPhysicalZ = (float[])FaceOpenZ.Clone();
            if (s.Cells.Length + s.DuctCells.Length > FrozenCoupledMaxCells ||
                s.DuctCells.Length != 35 || s.Ports.Length != 2 || Ducts.Skies.Length != 0)
                throw new InvalidOperationException("Unsupported frozen coupled geometry.");
            // Atmospheric faces only; unlike the nonducted support, this
            // enclosure intentionally contains one grille. Port membership is
            // checked separately, including the external grille.
            var set = FrozenPressureRows.CheckSupport(Width, Height, s.DuctCells,
                ObstacleMask, RoofMask, FaceOpenX, FaceOpenZ, new int[0]);
            int inside = 0;
            foreach (int port in s.Ports) if (set.Contains(port)) inside++;
            if (inside != 1) throw new InvalidOperationException("Expected one internal and one external grille.");
            foreach (int cell in s.Cells) if (set.Contains(cell))
                throw new InvalidOperationException("Overlapping frozen supports.");
            s.DuctPhysicalFaces = new double[s.DuctCells.Length][];
            for (int k = 0; k < s.DuctCells.Length; k++)
            {
                int i = s.DuctCells[k];
                s.DuctPhysicalFaces[k] = new double[] { FaceOpenX[i-1], FaceOpenX[i], FaceOpenZ[i-Width], FaceOpenZ[i] };
            }
        }

        // Called with the actual system and residual from the production
        // assembly, never a second independently rebuilt native coarse basis.
        private void FrozenCoupledBefore(CoupledCoarseSystem system, double[] residual)
        {
            var s = frozenPressure;
            if (s == null || !s.Enabled || s.DuctCells == null) return;
            try { FrozenCoupledSnapshot(s, "before", LastSolveSweeps, system, residual, null); }
            catch (Exception ex) { FrozenFail(s, ex); }
        }

        // Call after ApplyCoupledCoarseCorrection returns, including rollback.
        private void FrozenCoupledAfter(CoupledCoarseResult result)
        {
            var s = frozenPressure;
            if (s == null || !s.Enabled || s.DuctCells == null) return;
            try { FrozenCoupledSnapshot(s, "after", LastSolveSweeps, null, null, result); }
            catch (Exception ex) { FrozenFail(s, ex); }
        }

        private void FrozenCoupledPostSmooth()
        {
            var s = frozenPressure;
            if (s == null || !s.Enabled || !s.PostSmooth) return;
            using (E4Timing.Scope timing = E4Timing.Begin(E4Timing.Event.FrozenTerminalTotal))
            {
            float[] old = null;
            try
            {
                FrozenCoupledSnapshot(s, "postSmooth", LastSolveSweeps, null, null, null);
                if (!s.TerminalProjection) return;
                // Bounded diagnostic experiment, not a generic production pass.
                // Only the two already validated captured enclosures are changed.
                double[][] isolated = FrozenReadRows(s);
                double[][] duct = FrozenPressureRows.Capture(Width, Height, s.DuctCells,
                    ObstacleMask, RoofMask, FaceOpenX, FaceOpenZ, new int[0],
                    compAlpha, compBeta, compPn, compRhs, Pressure.Read, StoredPressurePa,
                    enclosureOf, aggregateOf, enclosureCount, aggregateCount, externalDivergence, Temperature.Read);
                var net = Ducts;
                int inside = Array.BinarySearch(s.DuctCells, s.Ports[0]) >= 0 ? 0 : 1;
                if (Array.BinarySearch(s.DuctCells, s.Ports[inside]) < 0 ||
                    Array.BinarySearch(s.DuctCells, s.Ports[1-inside]) >= 0)
                    throw new InvalidOperationException("Invalid terminal port membership.");
                double[,] y = MatrixTracePortMatrix(net);
                float[] p = Pressure.Read;
                var a = FrozenTerminalTargets(isolated, new double[0], 0d, net.PaPerUnit);
                var d = FrozenTerminalTargets(duct, new double[] { -net.F0s[inside],
                    -y[inside,0] * p[s.Ports[0]], -y[inside,1] * p[s.Ports[1]] },
                    y[inside,inside], net.PaPerUnit);
                old = (float[])p.Clone();
                for (int k = 0; k < a.Length; k++) p[s.Cells[k]] = a[k];
                for (int k = 0; k < d.Length; k++) p[s.DuctCells[k]] = d[k];
                // No relaxed/recorded flow writes here. The existing final exact
                // refresh handles both ports once, using the new stored pressure.
                FrozenCoupledSnapshot(s, "terminal", LastSolveSweeps, null, null, null);
                FrozenRoundoffStage("afterTerminal", LastSolveSweeps);
                if (s.RoundoffError != null) throw new InvalidOperationException(s.RoundoffError);
            }
            catch (Exception ex)
            {
                if (old != null) Array.Copy(old, Pressure.Read, old.Length);
                FrozenFail(s, ex);
            }
            }
        }

        private void FrozenCoupledSnapshot(FrozenPressureSession s, string stage, int sweep,
            CoupledCoarseSystem system, double[] residual, CoupledCoarseResult? result)
        {
            if (s.DuctCells == null) return;
            using (E4Timing.Scope timing = E4Timing.Begin(E4Timing.Event.FrozenCoupledSnapshot))
            {
            if (s.CoupledSnapshots.Count >= FrozenCoupledMaxSnapshots ||
                s.Solves != 1 || nozzlePumps.Count != 0 || AmbientSurfacePressurePa != s.Ambient)
                throw new InvalidOperationException("Frozen coupled capture bounds or state.");
            var net = Ducts;
            var ports = FrozenPortCells();
            if (ports.Length != 2 || net.Skies.Length != 0)
                throw new InvalidOperationException("Changed coupled port/sky support.");
            for (int k = 0; k < ports.Length; k++)
                if (ports[k] != s.Ports[k] || !net.GrilleIsOpen(k))
                    throw new InvalidOperationException("Changed coupled port membership/opening.");
            // Capture the actual base RHS and effective stencil for BOTH supports
            // at every observation. E1a row helper validates each complete
            // enclosure; the port exclusion argument is empty for the duct room.
            double[][] isolated = FrozenReadRows(s);
            double[][] duct = FrozenPressureRows.Capture(Width, Height, s.DuctCells,
                ObstacleMask, RoofMask, FaceOpenX, FaceOpenZ, new int[0],
                compAlpha, compBeta, compPn, compRhs, Pressure.Read, StoredPressurePa,
                enclosureOf, aggregateOf, enclosureCount, aggregateCount, externalDivergence, Temperature.Read);
            var b = new StringBuilder();
            b.Append("{\"stage\":"); MatrixTraceString(b, stage);
            b.Append(",\"sweep\":").Append(sweep).Append(",\"isolated\":"); FrozenWriteRows(b, isolated);
            b.Append(",\"duct\":"); FrozenWriteRows(b, duct);
            b.Append(",\"ports\":"); MatrixTraceArray(b, ports.Length, i => ports[i]);
            b.Append(",\"F0\":"); MatrixTraceArray(b, ports.Length, i => net.F0s[i]);
            b.Append(",\"Y\":"); MatrixTraceMatrix(b, MatrixTracePortMatrix(net));
            b.Append(",\"paPerUnit\":"); MatrixTraceNumber(b, net.PaPerUnit);
            b.Append(",\"fPerQ\":"); MatrixTraceNumber(b, net.FPerQ);
            b.Append(",\"portPressure\":"); MatrixTraceArray(b, ports.Length, i => Pressure.Read[ports[i]]);
            var exact = new double[ports.Length]; net.EvaluateFlows(Pressure.Read, exact, null);
            b.Append(",\"exactFlow\":"); MatrixTraceArray(b, ports.Length, i => exact[i]);
            b.Append(",\"workingFlow\":"); MatrixTraceArray(b, ports.Length, i => net.Fs[i]);
            b.Append(",\"recorded\":").Append(net.Recorded ? "true" : "false");
            b.Append(",\"recordedFlow\":"); MatrixTraceArray(b, ports.Length, i => net.FRecorded[i]);
            b.Append(",\"recordedPressure\":"); MatrixTraceArray(b, ports.Length, i => net.PortEvalUnits[i]);
            if (system != null)
            {
                b.Append(",\"groups\":[");
                for (int g = 0; g < system.Groups.Length; g++)
                {
                    if (g != 0) b.Append(',');
                    var group = system.Groups[g];
                    b.Append("{\"component\":").Append(group.Component).Append(",\"cells\":");
                    MatrixTraceArray(b, group.Cells.Length, k => group.Cells[k]);
                    b.Append('}');
                }
                b.Append("],\"coarseMatrix\":"); MatrixTraceMatrix(b, system.Matrix);
                b.Append(",\"projectedResidual\":"); MatrixTraceArray(b, residual.Length, i => residual[i]);
                FrozenWriteAtmosphericSupport(b, s, system);
                if (s.AtmosphericCorrection)
                {
                    if (s.AtmosphericReport == null)
                        throw new InvalidOperationException("Missing atmospheric correction report.");
                    b.Append(",\"atmosphericCorrection\":").Append(s.AtmosphericReport);
                    s.AtmosphericReport = null;
                }
            }
            if (result.HasValue)
            {
                var r = result.Value;
                b.Append(",\"status\":"); MatrixTraceString(b, r.Status.ToString());
                b.Append(",\"reason\":"); MatrixTraceString(b, r.Reason);
                b.Append(",\"residualBefore\":"); MatrixTraceNumber(b, r.ResidualBefore);
                b.Append(",\"residualAfter\":"); MatrixTraceNumber(b, r.ResidualAfter);
                b.Append(",\"relaxation\":"); MatrixTraceNumber(b, r.Relaxation);
                b.Append(",\"maxShiftPa\":"); MatrixTraceNumber(b, r.MaxShiftPa);
            }
            string snapshot = b.Append('}').ToString();
            // Bounded per-snapshot allocation; aggregate export has its own cap.
            if (Encoding.UTF8.GetByteCount(snapshot) > 800000)
                throw new InvalidOperationException("Frozen coupled snapshot byte cap.");
            s.CoupledSnapshots.Add(snapshot);
            }
        }

        internal string ExportFrozenCoupled(string runId, int mapId, int tick)
        {
            var s = frozenPressure;
            if (s == null || s.DuctCells == null)
                throw new InvalidOperationException("Missing frozen coupled session.");
            var b = new StringBuilder();
            b.Append("{\"schema\":\"ao.frozen-pressure-coupled-restricted.v1\",\"runId\":"); MatrixTraceString(b, runId);
            b.Append(",\"assemblyMvid\":"); MatrixTraceString(b, typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
            b.Append(",\"mapId\":").Append(mapId).Append(",\"width\":").Append(Width).Append(",\"height\":").Append(Height)
                .Append(",\"startTick\":").Append(s.StartTick).Append(",\"exportTick\":").Append(tick)
                .Append(",\"enabled\":").Append(s.Enabled ? "true" : "false").Append(",\"error\":"); MatrixTraceString(b, s.Error);
            b.Append(",\"path\":"); MatrixTraceString(b, s.Path);
            b.Append(",\"sweeps\":").Append(s.Sweeps).Append(",\"ductPhysicalFaces\":"); FrozenWriteRows(b, s.DuctPhysicalFaces);
            if (s.PostSmooth) b.Append(",\"frozenPostSmooth\":true");
            if (s.TerminalProjection) b.Append(",\"frozenTerminalProjection\":true");
            b.Append(",\"snapshots\":[").Append(string.Join(",", s.CoupledSnapshots)).Append("]}");
            string json = b.ToString();
            if (Encoding.UTF8.GetByteCount(json) > 16 * 1024 * 1024 - 3)
                throw new InvalidOperationException("Frozen coupled export byte cap.");
            return json;
        }
    }
}
