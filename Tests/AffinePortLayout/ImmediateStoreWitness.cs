using System;
using System.Linq;
using AtmosphereOverhaul.Simulation;
using Input = AtmosphereOverhaul.Simulation.GuardedPortBlock.Input;

internal static partial class Cases
{
    private static void ImmediateStoreWitness()
    {
        // B10-0071 Normal C1, generation 35, window 4, sweep 1.
        // b10-port-block-rejected-0035.csv SHA-256
        // 0B7E74886DBCC3F9C50BE7A8D02DEBABF8A954A4FD94842A77479DEA7D3D0F01.
        // Each row is cell, diagonal, RHS, alpha, Pn, beta, then four face weights.
        double[][] rows =
        {
            new[] {2346d, 4.00029993057251, -0.005956019274890423, 0.0003000000142492354, -0.007886032573878765, 0d, 1d, 1d, 1d, 1d},
            new[] {2355d, 4.2002997398376465, -0.002779722213745117, 0.0003000000142492354, -0.005878118332475424, 0.20000000298023224, 1d, 1d, 1d, 1d},
            new[] {4846d, 4.00029993057251, -0.005827208515256643, 0.0003000000142492354, -0.008412567898631096, 0d, 1d, 1d, 1d, 1d},
            new[] {7346d, 3.0002999305725098, -0.003157141851261258, 0.0003000000142492354, -0.008360040374100208, 0d, 0d, 1d, 1d, 1d}
        };
        double[] before = {-0.11085059493780136, -0.008046277798712254, -0.10932538658380508, -0.10313772410154343};
        double[] trial = {-0.11085059493780136, -0.008046277798712254, -0.10932538658380508, -0.10313771665096283};
        double[] neighbours =
        {
            -0.10637497901916504, -0.11658401787281036, -0.11321704834699631, -0.10963872075080872,
            -0.016157738864421844, 0.008133767172694206, 0.005063058342784643, -0.008232817985117435,
            -0.10834943503141403, -0.11135421693325043, -0.11037751287221909, -0.10927064716815948,
            0d, -0.1030292958021164, -0.10470107197761536, -0.10219090431928635
        };
        const double lower = 1.0660524800883186E-19, upper = 1.0660806559289203E-19;
        const int width = 250, height = 32, count = width * height;
        var input = new Input
        {
            Width = width, Height = height, Sweeps = 1,
            Pressure = new float[count], Mask = new float[count], Alpha = new float[count],
            Beta = new float[count], Pn = new float[count], Rhs = new float[count],
            X = new float[count], Z = new float[count],
            Ports = rows.Select(r => (int)r[0]).ToArray(),
            F0 = new[] {-0.005839344434214377, 0.014087145457862613, -0.0056396444743118486, -0.0026081565493363866},
            Y = new[,]
            {
                {0.133406065198015, -0.019167439293951864, -0.05711931295203156, -0.05711931295203156},
                {-0.019167439293951864, 0.05750231788185561, -0.019167439293951864, -0.019167439293951864},
                {-0.05711931295203156, -0.019167439293951864, 0.133406065198015, -0.05711931295203156},
                {-0.05711931295203156, -0.019167439293951864, -0.05711931295203156, 0.133406065198015}
            },
            PaPerUnit = 1900d, FPerQ = 0.101325d, FlowLimitQ = 40d,
            CertifyCombinedDominance = true
        };

        // The CSV contains post-smoothing block operands only. Use synthetic
        // neighbour rows with diagonal 1024 and RHS chosen to leave their exact
        // captured pressure through one Jacobi sweep. Keep the original port
        // coordinates and faces. The envelope scales are synthetic. The rest
        // of the map and the Native evaluator are outside this reconstruction.
        for (int i = 0; i < rows.Length; i++)
        {
            var row = rows[i];
            int cell = input.Ports[i];
            input.Mask[cell] = 1f;
            input.Pressure[cell] = (float)before[i];
            input.Rhs[cell] = (float)row[2];
            input.Alpha[cell] = (float)row[3];
            input.Pn[cell] = (float)row[4];
            input.Beta[cell] = (float)row[5];
            input.X[cell - 1] = (float)row[6];
            input.X[cell] = (float)row[7];
            input.Z[cell - width] = (float)row[8];
            input.Z[cell] = (float)row[9];

            int[] adjacent = {cell - 1, cell + 1, cell - width, cell + width};
            for (int k = 0; k < adjacent.Length; k++)
            {
                float face = (float)row[6 + k];
                if (face == 0f) continue;
                int neighbour = adjacent[k];
                float stored = (float)neighbours[4 * i + k];
                input.Mask[neighbour] = 1f;
                input.Pressure[neighbour] = stored;
                input.Alpha[neighbour] = 1024f - face;
                input.Rhs[neighbour] = 1024f * stored - face * input.Pressure[cell];
            }
        }
        input.InitialFlow = new[]
        {
            -0.00833751267847782, 0.019821561659549694, -0.007847221820172546, -0.0036368271608993256
        };
        var initialPressure = (float[])input.Pressure.Clone();
        var initialFlow = (double[])input.InitialFlow.Clone();
        GuardedPortBlock.BlockEnergyWitness rejection = null;
        try { GuardedPortBlock.SolveAffine(input); }
        catch (InvalidOperationException error)
        {
            Check(error.Message == "GuardedPortBlock: uncertified stored block energy", error.Message);
            rejection = error.Data[GuardedPortBlock.BlockEnergyWitnessKey] as GuardedPortBlock.BlockEnergyWitness;
        }
        Check(rejection != null && rejection.Width == width && rejection.Sweep == 1
            && rejection.Ports.SequenceEqual(input.Ports) && rejection.Rows.Length == rows.Length
            && rejection.Rows.Zip(rows, (a, b) => a.SequenceEqual(b)).All(equal => equal)
            && rejection.Before.SequenceEqual(before) && rejection.After.SequenceEqual(trial)
            && rejection.Neighbours.SequenceEqual(neighbours) && rejection.Lower == lower && rejection.Upper == upper,
            "generation 35 strict rejection did not reproduce the captured block operands and energy interval");
        Check(input.Pressure.SequenceEqual(initialPressure) && input.InitialFlow.SequenceEqual(initialFlow),
            "generation 35 strict rejection changed caller stores");

        input.DiscardPortStoreFloorTrial = true;
        var solved = GuardedPortBlock.SolveAffine(input);
        var frame = solved.Frames.Single();
        Check(frame.BlockSkippedEnergy && frame.BlockSkippedEnergyUpper == upper && frame.EnergyUpper == 0d
            && frame.Before.SequenceEqual(before) && frame.After.SequenceEqual(before)
            && frame.Neighbours.SequenceEqual(neighbours),
            "generation 35 opt-in did not discard the captured positive-energy port proposal");
        Check(solved.Pressure.SequenceEqual(initialPressure) && solved.Flow.SequenceEqual(initialFlow)
            && frame.Flow.SequenceEqual(initialFlow) && input.Pressure.SequenceEqual(initialPressure)
            && input.InitialFlow.SequenceEqual(initialFlow),
            "generation 35 opt-in changed the retained pressure or flow");
        Check(frame.MaxPressurePa == initialPressure.Max(p => Math.Abs((double)p)) * input.PaPerUnit
            && frame.MaxFlowQ == initialFlow.Max(f => Math.Abs(f)) / input.FPerQ,
            "generation 35 opt-in changed the pressure or flow envelope maxima");

        // Check the Immediate admission predicate using the captured port
        // layout in a 250x250 scope descriptor. This does not run the grid solve.
        var scope = new Input
        {
            Width = 250, Height = 250, Ports = (int[])input.Ports.Clone(),
            PressureLimitPa = GuardedPortBlock.MaxPa, FlowLimitQ = 40d,
            CoarseGroups = new[] {new[] {input.Ports[0]}}, DiscardPortStoreFloorTrial = true
        };
        var topology = new DynamicOperatorEpoch.Topology
        {
            GrilleOpen = new[] {true, true, true, true}, GrilleComponents = new[] {0, 0, 0, 0}
        };
        Action requireWorking = () => DynamicGuardedSolve.RequireVentFloorScope(scope, topology, GuardedPortBlock.SeedPolicy.WorkingOnly);
        requireWorking();
        topology.GrilleComponents[3] = 1;
        Reject(requireWorking, "Immediate port floor topology");
        topology.GrilleComponents[3] = 0;
        topology.GrilleOpen[3] = false;
        Reject(requireWorking, "Immediate port floor topology");
        topology.GrilleOpen[3] = true;
        scope.Ports[3]++;
        Reject(requireWorking, "Immediate port floor requires B v4 VentCycle");
        scope.Ports[3]--;
        Reject(() => DynamicGuardedSolve.RequireVentFloorScope(scope, topology, GuardedPortBlock.SeedPolicy.DetachedFourPort),
            "Immediate port floor requires B v4 VentCycle");
    }
}
