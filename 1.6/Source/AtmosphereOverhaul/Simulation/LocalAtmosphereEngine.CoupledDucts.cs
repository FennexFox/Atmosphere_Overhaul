using System;
using System.Collections.Generic;
using UnityEngine;

namespace AtmosphereOverhaul.Simulation
{
    internal enum ExperimentalDuctSolverMode
    {
        Legacy = 0, RhsOnly = 1, CoupledCoarse = 2
    }

    public sealed partial class LocalAtmosphereEngine
    {
        // Process-local development switch, deliberately independent of profiling and
        // the existing solver flags. Not persisted; legacy is the default on startup.
        internal static volatile ExperimentalDuctSolverMode ExperimentalDuctMode;
        private const double CoupledDuctRhsRelaxation = 0.2;
        private const int CoupledCoarseEvery = 8;

        // Allocate only for the opt-in path. Rebuild the port mapping at each solve;
        // do not cache topology across solves until invalidation rules are established.
        private float[] coupledDuctRhs;
        private Dictionary<int, int> coupledDuctPortSlots;
        private int[] coupledDuctCells, coupledDuctGrilleSlots;
        private double[] coupledDuctSums;
        private int coupledDuctCellCount;

        private bool HasActiveDuctCoupling()
        {
            DuctNetwork net = Ducts;
            if (net == null || !net.Prepared) return false;
            for (int g = 0; g < net.Grilles.Length; g++)
                if (net.GrilleComponent[g] >= 0 && net.GrilleIsOpen(g)) return true;
            return false;
        }

        private void PrepareCoupledDuctRhs(DuctNetwork net, float[] rhs)
        {
            using (LocalAtmosphereProfiler.Scope profile = LocalAtmosphereProfiler.Begin(LocalAtmosphereProfileEvent.CoupledDuctRhsPrepare))
            {
            int n = net.Grilles.Length;
            if (net.Fs.Length != n || rhs.Length != Size)
                throw new InvalidOperationException("Unexpected coupled duct RHS dimensions.");
            if (coupledDuctRhs == null || coupledDuctRhs.Length != Size)
                coupledDuctRhs = new float[Size];
            // Base RHS stays unmodified, including during exceptions, nozzle solves,
            // residual measurement and coarse correction. Only port entries change.
            Array.Copy(rhs, coupledDuctRhs, Size);
            if (coupledDuctPortSlots == null) coupledDuctPortSlots = new Dictionary<int, int>(n);
            else coupledDuctPortSlots.Clear();
            if (coupledDuctCells == null || coupledDuctCells.Length < n)
            {
                coupledDuctCells = new int[n];
                coupledDuctGrilleSlots = new int[n];
                coupledDuctSums = new double[n];
            }
            coupledDuctCellCount = 0;
            for (int g = 0; g < n; g++)
            {
                int c = net.Grilles[g].Port;
                if ((uint)c >= (uint)Size)
                    throw new InvalidOperationException("Invalid coupled duct port index.");
                int slot;
                if (!coupledDuctPortSlots.TryGetValue(c, out slot))
                {
                    slot = coupledDuctCellCount++;
                    coupledDuctPortSlots.Add(c, slot);
                    coupledDuctCells[slot] = c;
                }
                coupledDuctGrilleSlots[g] = slot;
            }
            }
        }

        private void RefreshCoupledDuctRhs(DuctNetwork net, float[] rhs)
        {
            using (LocalAtmosphereProfiler.Scope profile = LocalAtmosphereProfiler.Begin(LocalAtmosphereProfileEvent.CoupledDuctRhsRefresh))
            {
            Array.Clear(coupledDuctSums, 0, coupledDuctCellCount);
            for (int g = 0; g < net.Grilles.Length; g++)
            {
                double f = net.Fs[g];
                if (double.IsNaN(f) || double.IsInfinity(f))
                    throw new InvalidOperationException("Nonfinite lagged duct flow.");
                coupledDuctSums[coupledDuctGrilleSlots[g]] += f;
            }
            for (int slot = 0; slot < coupledDuctCellCount; slot++)
            {
                int c = coupledDuctCells[slot];
                // Fs already uses the native pressure equation's units. Positive
                // flow leaves the atmospheric cell. Sum before casting to float.
                float value = (float)(rhs[c] - coupledDuctSums[slot]);
                if (float.IsNaN(value) || float.IsInfinity(value))
                    throw new InvalidOperationException("Nonfinite effective duct RHS.");
                coupledDuctRhs[c] = value;
            }
            }
        }

        private void RefreshCoupledDuctFlows(DuctNetwork net, float[] p, double relaxation)
        {
            using (LocalAtmosphereProfiler.Scope profile = LocalAtmosphereProfiler.Begin(LocalAtmosphereProfileEvent.CoupledDuctFlowRefresh))
            {
            EnsureDuctScratch(net.Grilles.Length);
            net.EvaluateFlows(p, ductEval, null);
            int n = net.Grilles.Length;
            for (int g = 0; g < n; g++)
            {
                double exact = ductEval[g], previous = net.Fs[g];
                if (double.IsNaN(exact) || double.IsInfinity(exact)
                    || double.IsNaN(previous) || double.IsInfinity(previous))
                    throw new InvalidOperationException("Nonfinite coupled duct flow.");
                // For the final evaluation, copy the exact value rather than
                // performing an algebraically equivalent but rounded interpolation.
                double next = relaxation == 1.0 ? exact : previous + relaxation * (exact - previous);
                if (double.IsNaN(next) || double.IsInfinity(next))
                    throw new InvalidOperationException("Nonfinite relaxed duct flow.");
                ductEval[g] = next;
            }
            Array.Copy(ductEval, net.Fs, n);
            ductLastWasCoarse = false;
            }
        }

        // Experimental constant-line proposal for a complete closed captured
        // enclosure. Internal symmetric face terms cancel from the signed sum.
        // extraTerms are the NEGATIVE affine port-flow terms at the held endpoint;
        // extraDiagonal is the response of its internal grille to a uniform shift.
        // No native writes. Conservative cancellation margin; reject an uncertain
        // sign, a nonrepresentable uniform store, or a non-improving line step.
        private static float[] FrozenTerminalTargets(double[][] rows, double[] extraTerms,
            double extraDiagonal, double paPerUnit)
        {
            using (E4Timing.Scope timing = E4Timing.Begin(E4Timing.Event.FrozenTerminalTargets))
            {
            if (rows.Length == 0 || rows.Length > 512 || extraTerms.Length > 3 ||
                !CoupledCoarseFinite(paPerUnit) || paPerUnit <= 0d ||
                !CoupledCoarseFinite(extraDiagonal) || extraDiagonal < 0d)
                throw new InvalidOperationException("Invalid terminal projection support/scale.");
            var original = new float[rows.Length];
            double residual = 0d, magnitudeSum = 0d, diagonal = extraDiagonal;
            foreach (double t in extraTerms) { residual += t; magnitudeSum += Math.Abs(t); }
            for (int i = 0; i < rows.Length; i++)
            {
                double[] row = rows[i];
                double a = row[3], b = row[4], p = row[7];
                if (!CoupledCoarseFinite(a) || a <= 0d || b != 0d || !CoupledCoarseFinite(p) || (float)p != p)
                    throw new InvalidOperationException("Invalid terminal storage/pressure.");
                original[i] = (float)p;
                double t1 = row[6], t2 = a * row[5], t3 = -a * p;
                residual += t1; residual += t2; residual += t3;
                magnitudeSum += Math.Abs(t1) + Math.Abs(t2) + Math.Abs(t3);
                diagonal += a;
            }
            if (!CoupledCoarseFinite(residual) || !CoupledCoarseFinite(magnitudeSum) ||
                !CoupledCoarseFinite(diagonal) || diagonal <= 0d)
                throw new InvalidOperationException("Nonfinite terminal projection equation.");
            double ideal = residual / diagonal;
            if (!CoupledCoarseFinite(ideal) || Math.Abs(ideal) * paPerUnit > CoupledCoarseMaxShiftPa)
                return original;
            double maximum = 0d;
            foreach (float p in original) maximum = Math.Max(maximum, Math.Max(Math.Abs((double)p), Math.Abs(p + ideal)));
            double grid = CoupledCoarseStorageGrid(maximum);
            double shift = Math.Round(ideal / grid, MidpointRounding.ToEven) * grid;
            if (!CoupledCoarseFinite(shift) || shift == 0d || Math.Sign(shift) != Math.Sign(residual) ||
                Math.Abs(shift) * paPerUnit > CoupledCoarseMaxShiftPa) return original;
            // >1500 binary64 additions/products at the maximum support size.
            // An ample absolute error margin covers these sums and the affine
            // products; no tolerance permits a positive stored energy change.
            const double margin = 8192d * 2.2204460492503131e-16;
            double lower = Math.Abs(residual) - margin * Math.Max(1d, magnitudeSum);
            double upper = diagonal + margin * Math.Max(1d, diagonal);
            if (!(lower > 0d && Math.Abs(shift) * upper < 2d * lower)) return original;
            var target = new float[original.Length];
            for (int i = 0; i < target.Length; i++)
            {
                double p = original[i], value = p + shift;
                target[i] = (float)value;
                // TwoSum (same exact-add contract as coupled coarse uniform
                // storage): reject any lost binary64 or binary32 increment.
                double z = value - p;
                double error = (p - (value - z)) + (shift - z);
                if (!CoupledCoarseFinite(target[i]) || error != 0d || (double)target[i] != value) return original;
            }
            return target;
            }
        }

        private LocalAtmosphereSolverPath SolveCoupledCompressibleIterations(int iterations,
            LocalAtmosphereSettings settings, float sky, float[] alpha, float[] beta, float[] pn, float[] rhs,
            ExperimentalDuctSolverMode mode, int profileGeneration)
        {
            DuctNetwork net = Ducts;
            var diagnosticSession = System.Threading.Volatile.Read(ref coupledDiagnosticSession);
            var diagnosticRun = diagnosticSession != null && diagnosticSession.Enabled ? diagnosticSession.Begin() : null;
            try
            {
                return RunCoupledCompressibleIterations(iterations, settings, sky, alpha, beta, pn, rhs,
                    mode, profileGeneration, net, diagnosticSession, diagnosticRun);
            }
            catch
            {
                if (diagnosticRun != null) diagnosticSession.Fail();
                throw;
            }
        }

        private LocalAtmosphereSolverPath RunCoupledCompressibleIterations(int iterations,
            LocalAtmosphereSettings settings, float sky, float[] alpha, float[] beta, float[] pn, float[] rhs,
            ExperimentalDuctSolverMode mode, int profileGeneration, DuctNetwork net,
            CoupledDiagnosticSession diagnosticSession, CoupledDiagnosticRun diagnosticRun)
        {
            bool sor = settings.CompressibleSolver >= 0.5f;
            float[] omegaMap = sor ? EnsureSorOmegaMap(sky, settings.CompressibleSorOmega,
                Mathf.Max(0f, settings.CompressibleSorOmegaScale), iterations) : null;
            // A measurement-owned, opt-in C candidate. Ordinary coupled and
            // legacy paths keep their existing dispatch and arithmetic.
            if (Environment.GetEnvironmentVariable("AO_REGRESSION_GUARDED_PORT") == "1")
            {
                if (diagnosticRun == null) throw new InvalidOperationException("GuardedPortBlock requires a measurement-owned diagnostic session.");
                return RunGuardedPortBlock(iterations, omegaMap, alpha, beta, pn, rhs, mode, net, diagnosticSession, diagnosticRun
#if AO_B10_BOUNDED
                    , settings, sky
#endif
                );
            }
            B04CaptureControlRows(false, net, iterations, sor, mode, omegaMap, alpha, beta, pn, rhs, diagnosticRun);
            bool postSmooth = FrozenPostSmoothActive;
            if (postSmooth && (!sor || iterations != 24 || !UseEnclosureDeflation || mode != ExperimentalDuctSolverMode.CoupledCoarse))
                throw new InvalidOperationException("Post-smoothing requires CoupledCoarse SOR24 with enclosure deflation.");
            PrepareCoupledDuctRhs(net, rhs);
            LastSolveSweeps = 0;
            if (sor && (sorRowDelta == null || sorRowDelta.Length != Height))
                sorRowDelta = new float[Height];

            // Experimental fixed-sweep paths. Match the v4 local sweep schedule:
            // fixed unpacked sweeps, legacy nozzle edges, no iterative choke update
            // or legacy deflation. Initial setup/choke and finalization stay shared.
            for (int iteration = 0; iteration < iterations; iteration++)
            {
                RefreshCoupledDuctRhs(net, rhs);
                if (iteration == 0) MatrixTraceCBaseSweep(true, omegaMap, coupledDuctRhs);
                if (sor && iterations == 24 && UseEnclosureDeflation && mode == ExperimentalDuctSolverMode.CoupledCoarse)
                    FrozenRoundoffStage("beforeSweep", iteration + 1, omegaMap, coupledDuctRhs);
                if (sor)
                {
                    float[] p = Pressure.Read;
                    CompressibleSorPass(p, alpha, beta, pn, coupledDuctRhs, omegaMap, sorRowDelta, 0);
                    CompressibleSorPass(p, alpha, beta, pn, coupledDuctRhs, omegaMap, sorRowDelta, 1);
                    SolveNozzlePressureEdges(p, omegaMap);
                    RefreshCoupledDuctFlows(net, p, CoupledDuctRhsRelaxation);
                }
                else
                {
                    float[] read = Pressure.Read, write = Pressure.Write;
                    CompressibleSweepPass(read, write, alpha, beta, pn, coupledDuctRhs);
                    SolveNozzlePressureEdges(write, null);
                    RefreshCoupledDuctFlows(net, write, CoupledDuctRhsRelaxation);
                    Pressure.SwapReadWrite();
                }
                LastSolveSweeps = iteration + 1;
                B03bObserveSample(1, LastSolveSweeps);
                if (iteration == 0) MatrixTraceCBaseSweep(false, omegaMap, coupledDuctRhs);
                if (sor && iterations == 24 && UseEnclosureDeflation && mode == ExperimentalDuctSolverMode.CoupledCoarse)
                    FrozenRoundoffStage("afterSweep", LastSolveSweeps);
                // Coarse evaluation sees the base RHS and the completed pressure
                // field, not the lagged effective RHS or Jacobi's previous buffer.
                // A successful correction refreshes Fs for the next sweep.
                if (mode == ExperimentalDuctSolverMode.CoupledCoarse
                    && (postSmooth ? LastSolveSweeps == 4 || LastSolveSweeps == 12 || LastSolveSweeps == 20
                        : LastSolveSweeps % CoupledCoarseEvery == 0 || LastSolveSweeps == iterations))
                {
                    var matrixTraceCorrection = MatrixTraceBefore("coupled_coarse", LastSolveSweeps);
                    CoupledCoarseResult outcome = ApplyCoupledCoarseCorrection(net, Pressure.Read,
                        diagnosticRun != null && diagnosticRun.Sampled);
                    FrozenCoupledAfter(outcome);
                    if (sor && iterations == 24 && UseEnclosureDeflation) FrozenRoundoffStage("afterCorrection", LastSolveSweeps);
                    MatrixTraceAfter(matrixTraceCorrection, outcome);
                    B03bObserveSample(2, LastSolveSweeps);
                    if (diagnosticRun != null)
                    {
                        outcome.DiagnosticSweep = LastSolveSweeps;
                        diagnosticRun.Corrections.Add(outcome);
                    }
                    LocalAtmosphereProfiler.RecordCoupledCoarseOutcome(profileGeneration, outcome.Status);
                }
            }

            if (postSmooth) FrozenCoupledPostSmooth();

            // Do not ship intermediate relaxed flows to transport. This matches
            // v4 final recording, not the v3 RHS-only control's relaxed recording.
            double[] preFinalLagged = diagnosticRun != null && diagnosticRun.Sampled ? (double[])net.Fs.Clone() : null;
            using (LocalAtmosphereProfiler.Scope finalFlowProfile = LocalAtmosphereProfiler.Begin(LocalAtmosphereProfileEvent.CoupledDuctFinalFlow))
            {
                float[] finalPressure = Pressure.Read;
                for (int g = 0; g < net.Grilles.Length; g++)
                {
                    float p = finalPressure[net.Grilles[g].Port];
                    if (float.IsNaN(p) || float.IsInfinity(p))
                        throw new InvalidOperationException("Nonfinite final duct port pressure.");
                }
                RefreshCoupledDuctFlows(net, finalPressure, 1.0);
                DuctsEndSolve(finalPressure);
            }
            B04CaptureControlRows(true, net, iterations, sor, mode, omegaMap, alpha, beta, pn, rhs, diagnosticRun);
            if (diagnosticRun != null)
            {
                if (diagnosticRun.Sampled)
                    TryCaptureCoupledDiagnosticSample(diagnosticRun, net, Pressure.Read, preFinalLagged, sor, mode);
                diagnosticSession.Complete(diagnosticRun);
            }
            if (mode == ExperimentalDuctSolverMode.CoupledCoarse)
                return sor ? LocalAtmosphereSolverPath.CoupledCoarseSor : LocalAtmosphereSolverPath.CoupledCoarseJacobi;
            return sor ? LocalAtmosphereSolverPath.CoupledRhsSor : LocalAtmosphereSolverPath.CoupledRhsJacobi;
        }
    }
}
