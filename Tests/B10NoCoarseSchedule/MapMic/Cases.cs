using System;
using System.Collections.Generic;
using System.Linq;
using Block = AtmosphereOverhaul.Simulation.GuardedPortBlock;
using MapKind = AtmosphereOverhaul.Simulation.AffineCycleAdmission.MapKind;

namespace AtmosphereOverhaul.Simulation
{
    internal enum LocalAtmosphereProfileEvent { DuctNetworkAdvection, CoupledCoarseAssembly, CoupledCoarseResidual, DuctsEndSolve }

    internal static class LocalAtmosphereProfiler
    {
        internal struct Scope : IDisposable { public void Dispose() { } }
        internal static Scope Begin(LocalAtmosphereProfileEvent _) => default;
    }

    public sealed partial class LocalAtmosphereEngine
    {
        private const float Ambient = 101325f;
        internal const float B03bExpectedAmbientPa = Ambient;
        private const double PaPerUnit = 6, FPerQ = .2;
        private readonly int Width, Height = 24;
        private int Size => Width * Height;
        private readonly float[] ObstacleMask, RoofMask, FaceOpenX, FaceOpenZ;
        private readonly float[] compAlpha, compBeta, compPn, compRhs, chokeBaseX, chokeBaseZ;
        private readonly (float[] Read, float[] Write) Pressure;
        private readonly DuctNetwork Ducts;
        private readonly int[] room, airMoverComponents, airMoverComponentCells;
        private readonly List<int> airMoverComponentStart, airMoverComponentCount;
        private readonly List<bool> airMoverOpenComponents = new List<bool> { false, false, true };
        private readonly bool airMoverConnectivityDirty;
        private readonly int airMoverConnectivityStamp = 1;
        private readonly int inside, outside;
        private readonly DuctPreparationIdentity dynamicPreparation = new DuctPreparationIdentity();
        private DuctPreparationIdentity.Lease dynamicPreparationLease;
        private DuctPreparationIdentity.Receipt dynamicPreparationReceipt;
        private AffineDispatch dispatch;
        private bool ductLastWasCoarse;
        private int LastSolveSweeps;
        private double[] ductEval = Array.Empty<double>(), ductShift, ductPort;
        private sealed class Nozzle { internal int Inlet, Outlet; internal int[] InletCells; }
        private readonly List<Nozzle> nozzlePumps = new List<Nozzle>();

        private LocalAtmosphereEngine(int roomWidth)
        {
            Width = roomWidth + 6;
            ObstacleMask = new float[Size]; RoofMask = new float[Size];
            FaceOpenX = new float[Size]; FaceOpenZ = new float[Size];
            compAlpha = new float[Size]; compBeta = new float[Size];
            compPn = new float[Size]; compRhs = new float[Size];
            Pressure = (new float[Size], new float[Size]);
            airMoverComponents = new int[Size];
            room = new int[roomWidth * 20];
            inside = Cell(4, 2); outside = Cell(1, 2);
            for (int z = 2, i = 0; z < 22; z++)
                for (int x = 4; x < roomWidth + 4; x++)
                {
                    int c = room[i++] = Cell(x, z);
                    ObstacleMask[c] = RoofMask[c] = compAlpha[c] = 1;
                    airMoverComponents[c] = 1;
                    if (x > 4) FaceOpenX[c - 1] = 1;
                    if (z > 2) FaceOpenZ[c - Width] = 1;
                }
            ObstacleMask[outside - 1] = ObstacleMask[outside] = FaceOpenX[outside - 1] = compAlpha[outside] = 1;
            compBeta[outside] = 2;
            airMoverComponents[outside - 1] = airMoverComponents[outside] = 2;
            airMoverComponentCells = room.Concat(new[] { outside - 1, outside }).ToArray();
            airMoverComponentStart = new List<int> { 0, 0, room.Length };
            airMoverComponentCount = new List<int> { 0, room.Length, 2 };
            chokeBaseX = (float[])FaceOpenX.Clone();
            chokeBaseZ = (float[])FaceOpenZ.Clone();
            Ducts = new DuctNetwork(Width, Height, Enumerable.Range(outside, inside - outside + 1).ToArray(),
                new[] { new DuctNetwork.GrilleSpec { Id = 1, Duct = inside, Port = inside, Floor = true },
                        new DuctNetwork.GrilleSpec { Id = 2, Duct = outside, Port = outside, Floor = true } },
                Array.Empty<DuctNetwork.FanSpec>());
        }

        private int Cell(int x, int z) => z * Width + x;
        private int AirMoverComponentOf(int cell) => airMoverComponents[cell];
        private void EnsureAirMoverConnectivity() => Check(!airMoverConnectivityDirty, "fixture connectivity not settled");
        private static void PreparationNeed(bool condition, string label) => Check(condition, label);
        private AffineDispatch RequireAffineDispatch() => dispatch;
        private bool DynamicGuardedRequested => false;
        private static bool GuardedSame(float[] a, float[] b) => a.SequenceEqual(b);
        private static bool GuardedSame(double[] a, double[] b) => a.SequenceEqual(b);

        private static void Check(bool condition, string label)
        {
            if (!condition) throw new InvalidOperationException(label);
        }

        private static void Reject(Action action, string message)
        {
            try { action(); }
            catch (InvalidOperationException error) when (error.Message.Contains(message, StringComparison.Ordinal)) { return; }
            throw new Exception("Missing rejection for " + message);
        }

        private DuctPreparationIdentity.Response CaptureDynamicResponse(DuctNetwork net)
        {
            Check(net == Ducts && net.Prepared, "response requires original prepared owner");
            return new DuctPreparationIdentity.Response {
                AirStamp = airMoverConnectivityStamp, PortIds = net.Grilles.Select(g => g.Id).ToArray(),
                PortCells = net.Grilles.Select(g => g.Port).ToArray(), Open = new[] { net.GrilleIsOpen(0), net.GrilleIsOpen(1) },
                Components = net.GrilleComponent, Order = net.ComponentGrilles, Counts = net.ComponentGrilleCount,
                Starts = net.ComponentGrilleStart, Offsets = net.ComponentYOffset, Y = net.Ys, F0 = net.F0s,
                PaPerUnit = net.PaPerUnit, FPerQ = net.FPerQ
            };
        }

        private double Row(float[] p, ReadOnlySpan<float> x, int c, double portFlow)
        {
            float diagonal = x[c - 1] + x[c] + FaceOpenZ[c - Width] + FaceOpenZ[c] + compAlpha[c] + compBeta[c];
            return (double)diagonal * p[c] - (double)x[c - 1] * p[c - 1] - (double)x[c] * p[c + 1]
                - (double)FaceOpenZ[c - Width] * p[c - Width] - (double)FaceOpenZ[c] * p[c + Width] + portFlow;
        }

        private void Run(bool mic, bool changeEpochs)
        {
            var net = Ducts;
            var kind = AffineCycleAdmission.MapDomain(net.ComponentCount, net.Grilles.Length, net.Fans.Length, net.Skies.Length, true);
            Check(kind == MapKind.PassivePair && Block.SeparatedPorts(inside, outside, Width), "passive map route");
            var decision = AffineCycleAdmission.AssessTopology(true, true, true, Width, Height, net.NodeCount,
                net.Grilles.Length, 0, net.Fans.Length, net.Skies.Length, false, false, true);
            var selected = CaptureIndependentPassiveDispatch(decision, (int)ExperimentalDuctSolverMode.RhsOnly,
                Block.MaxPa, 20d, 6d, false, backend: AffineBackend.BoundedInterior, mapOwner: kind);
            dispatch = BindIndependentPassiveGraph(selected, decision, net);
            Check(dispatch.Graph == net && dispatch.MapOwner == MapKind.PassivePair && !dispatch.ObserveRegression &&
                dispatch.SeedPolicy == Block.SeedPolicy.WorkingOnly, "trace-free typed dispatch");
            Reject(() => CaptureIndependentPassiveDispatch(decision, (int)ExperimentalDuctSolverMode.RhsOnly,
                Block.MaxPa, 20d, 6d, true, backend: AffineBackend.BoundedInterior, mapOwner: kind), "unobserved WorkingOnly");
            RequireBoundedSupportBudget(dispatch.Graph, dispatch.MapOwner);
            var cycle = new BoundedDuctCycle(net);
            var attempt = dynamicPreparation.Begin(net);
            var temperature = Enumerable.Repeat(20f, Size).ToArray();
            net.GrilleRoomResistance = new[] { .5 * .2 * Ambient / (DuctNetwork.CellVolume * room.Length), 0d };
            net.PrepareStep(Pressure.Read, Ambient, temperature, new float[Size], new float[Size], ObstacleMask, .2, PaPerUnit, FPerQ);
            Check(net.Prepared && !net.Recorded && net.GrilleIsOpen(0) && net.GrilleIsOpen(1), "real prepared response");
            DuctPreparationIdentity.Response Capture() => CaptureDynamicResponse(net);
            var lease = dynamicPreparationLease = dynamicPreparation.Publish(attempt, net, Capture());
            dynamicPreparation.AcquireSolve(lease, net, Capture());
            void Require() => RequireDynamicPreparation(net);

            var basis = BuildCoupledCoarseSystem(net, Pressure.Read, out string skip);
            Check(skip == null && basis.Groups.Length == 1 && basis.PortGroup.SequenceEqual(new[] { 0, -1 }), "sealed and exterior support");
            var groups = BuildPreparedPassiveGroups(basis, PreparedAtmosphericBasis(chokeBaseX, chokeBaseZ, basis));
            Check(AffineCycleAdmission.MapSupports(kind, net.ComponentCount, net.Grilles.Length, basis.Groups.Length, groups.Length > 0, default)
                && groups.Length == 1 && groups[0].SequenceEqual(room), "native admission support partition");
            bool fits = InteriorFactor.Fits(Width, room.Where(c => c != inside).ToArray(), 2, out long fill, out long work);
            long budgetWork = work + 2 * (2 * fill + room.Length - 1);
            Check(fits != mic && (budgetWork > 16000000) == mic, "wrong preselected factor budget");

            // Manufacture a nonuniform represented solution with the raw affine response.
            // The independent row check below bounds the rounding error of its float RHS.
            var reference = new float[Size];
            foreach (int c in room) reference[c] = 1f + (c % 17 - 8) * .03125f;
            reference[outside] = -.5f;
            int face = room[17];
            var portReference = new double[2];
            void SetRhs(Span<float> rhs, ReadOnlySpan<float> x)
            {
                net.EvaluateFlows(reference, portReference, null);
                foreach (int c in room) rhs[c] = (float)Row(reference, x, c, c == inside ? portReference[0] : 0d);
                rhs[outside] = (float)Row(reference, x, outside, portReference[1]);
            }
            SetRhs(compRhs, FaceOpenX);
            var originalRhs = (float[])compRhs.Clone();
            var originalX = (float[])FaceOpenX.Clone();
            var initialFlow = new double[2];
            net.EvaluateFlows(Pressure.Read, initialFlow, null);
            var input = new Block.Input { Width = Width, Height = Height, Sweeps = 24, Pressure = Pressure.Read,
                Mask = ObstacleMask, Alpha = compAlpha, Beta = compBeta, Pn = compPn, Rhs = compRhs,
                X = FaceOpenX, Z = FaceOpenZ, Omega = Enumerable.Repeat(1f, Size).ToArray(), JacobiWeight = 1,
                CoarseGroups = groups, PressureLimitPa = dispatch.PressureLimitPa, FlowLimitQ = dispatch.ScratchLimitQ };
            int updates = 0, fullCalls = 0, portCalls = 0;
            int[] updateEnds = { 4, 8, 12, 16, 20, 23 };
            DynamicGuardedSolve.ScopedStep update = u => {
                Check(u.CompletedSweeps == updateEnds[updates] && u.IsFinal == (updates == 5), "update cadence");
                if (changeEpochs)
                {
                    u.X[face] -= .0625f;
                    reference[inside] += .03125f;
                    SetRhs(u.Rhs, u.X);
                }
                updates++;
            };
            var result = AffineDynamicSolve.RunPassiveCandidate(input, lease.Generation, Capture, Require, initialFlow, null,
                (p, f) => { fullCalls++; net.EvaluateFlows(p, f, null); }, interiorMic: dispatch.Backend == AffineBackend.BoundedInterior,
                evaluatePortUnits: (p, f) => { portCalls++; net.EvaluateFlowsAtPortUnits(p, f); }, scopedUpdate: update);
            var solve = result.Solve;
            int factors = changeEpochs ? 7 : 1;
            Check(solve.Schedule == DynamicGuardedSolve.InteriorSchedule && solve.Final.Sweeps == 24 && updates == 6 &&
                solve.Windows.Count == 7 && solve.FinalEpoch == factors && solve.FactorBuilds == factors &&
                solve.Transitions.Count == 6 && fullCalls == 1 && portCalls > 24, "trace-free schedule and independent full evaluator");
            var change = changeEpochs ? DynamicOperatorEpoch.Change.Atmosphere | DynamicOperatorEpoch.Change.Rhs : DynamicOperatorEpoch.Change.None;
            Check(solve.Transitions.All(t => t.Change == change && t.AfterEpoch - t.BeforeEpoch == (changeEpochs ? 1 : 0)), "operator transitions");
            Check(mic ? solve.BoundedBuilds == 0 && solve.BoundedNonzeros == 0 && solve.TriangularVisits == 0 &&
                solve.LiftVisits == 0 && solve.MicRows == room.Length + 1 && solve.MicSteps > 0 && solve.MicSteps <= 24 * 64 && solve.MicCapped == 0
                : solve.BoundedBuilds == factors && solve.BoundedNonzeros > 0 && solve.MicRows == 0 && solve.MicSteps == 0, "backend and work accounting");
            Check(solve.Windows.All(w => w.CapturedInput == null && w.Solve.Cells == null && w.FactorEpoch == w.Epoch) &&
                solve.Windows.SelectMany(w => w.Solve.Frames).All(f => f.Before == null && f.After == null && f.CoarseRows == null &&
                    !f.BlockSkippedEnergy && !f.CoarseSkippedEnergy &&
                    (f.ResidualGuardUsed ? f.BlockResidualAfter <= f.BlockResidualLimit : double.IsFinite(f.EnergyUpper) && f.EnergyUpper <= 0)),
                "stored window guards");

            var final = solve.Final;
            var exact = new double[2];
            net.EvaluateFlows(final.Pressure, exact, null);
            Check(exact.SequenceEqual(result.FullFlow) && Math.Abs(exact[0]) > 1e-5 && Math.Abs(exact.Sum()) < 1e-10,
                "nonzero, balanced terminal flow");
            double maxError = 0, maxResidual = 0;
            foreach (int c in room.Append(outside))
            {
                maxError = Math.Max(maxError, Math.Abs((double)final.Pressure[c] - reference[c]) * PaPerUnit);
                double flow = c == inside ? exact[0] : c == outside ? exact[1] : 0d;
                maxResidual = Math.Max(maxResidual, Math.Abs(Row(final.Pressure, final.X, c, flow) - final.Rhs[c]) * PaPerUnit);
            }
            Check(maxError < .0001 && maxResidual < .0001 && exact.Zip(portReference, (a, b) => Math.Abs(a - b) / FPerQ).Max() < .0001,
                $"manufactured terminal mismatch {maxError:R} Pa / {maxResidual:R} Pa residual");
            Check(FaceOpenX.SequenceEqual(originalX) && compRhs.SequenceEqual(originalRhs) && Pressure.Read.All(p => p == 0) && !net.Recorded,
                "detached result changed caller before Record");

            if (mic && changeEpochs)
            {
                Reject(() => AffineDynamicSolve.RunPassiveCandidate(input, lease.Generation, Capture, Require, initialFlow, null,
                    (p, f) => net.EvaluateFlows(p, f, null), interiorMic: true,
                    scopedUpdate: u => u.X[face] = float.NaN), "nonfinite");
                Check(FaceOpenX.SequenceEqual(originalX) && compRhs.SequenceEqual(originalRhs) && !net.Recorded && net.PendingGas.Count == 0,
                    "rejected coefficient escaped detached solve");
            }

            var policy = new AffineDynamicSolve.RecordPolicy(dispatch.RecordLimitQ, true);
            bool recorded = false;
            PublishAffineRecord(net, result, exact, policy, 24, null, ref recorded);
            Check(recorded && LastSolveSweeps == 24 && Pressure.Read.SequenceEqual(final.Pressure), "native stored Record input");
            ConsumeDynamicFinish(net);
            net.FinishStep(Ambient);
            Check(!net.Prepared && net.Recorded && net.FRecorded.SequenceEqual(exact) &&
                net.GrilleQ.SequenceEqual(exact.Select(f => f / FPerQ)) && net.PortEvalUnits.SequenceEqual(result.PortUnits), "native Record/Finish");
            cycle.Enqueue(net, new DuctGasStep { ChainQ = (double[])net.ChainQ.Clone(), GrilleQ = (double[])net.GrilleQ.Clone(),
                Amount = (double[])net.NodeAmount.Clone(), PortAbs = result.PortUnits.Select(p => Ambient + p * PaPerUnit).ToArray(),
                Dt = net.LastDt, Substeps = net.Substeps(net.ChainQ, net.GrilleQ, net.NodeAmount, net.LastDt) });
            cycle.RequireQueued(net, net, true);
            Console.WriteLine($"{(mic ? "MIC" : "direct")}: support={room.Length}, direct work bound={budgetWork}, epochs={factors}, " +
                $"steps={solve.MicSteps}, maxError={maxError:R} Pa, raw residual={maxResidual:R} Pa, Record/Finish/queue pass");
        }

        private static void Main()
        {
            new LocalAtmosphereEngine(60).Run(mic: false, changeEpochs: false);
            new LocalAtmosphereEngine(140).Run(mic: true, changeEpochs: false);
            new LocalAtmosphereEngine(140).Run(mic: true, changeEpochs: true);
        }
    }
}
