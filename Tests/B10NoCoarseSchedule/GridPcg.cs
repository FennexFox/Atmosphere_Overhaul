using System;
using System.Collections.Generic;

namespace AtmosphereOverhaul.Simulation
{

internal sealed partial class GridOnlyGmres
{
    private readonly double[,] symmetricResponse;

    private static double[,] CreateSymmetricResponse(double[,] raw)
    {
        int count = raw.GetLength(0);
        var symmetric = new double[count, count];
        for (int i = 0; i < count; i++)
        {
            Need(raw[i, i] >= 0d, "PCG response diagonal sign");
            symmetric[i, i] = raw[i, i];
            for (int j = i + 1; j < count; j++)
            {
                double a = raw[i, j], b = raw[j, i];
                // Match GuardedPortBlock's affine compatibility rule for
                // finite, nonpositive pairs and preserve structural zeros.
                Need(a <= 0d && b <= 0d && (a == b || (a != 0d && b != 0d &&
                    Math.Abs(BitConverter.DoubleToInt64Bits(a) - BitConverter.DoubleToInt64Bits(b)) <= 4)),
                    "PCG asymmetric/nonpassive response");
                symmetric[i, j] = symmetric[j, i] = SymmetricAverage(a, b);
            }
        }
        return symmetric;
    }

    private static double SymmetricAverage(double a, double b)
        => a == b ? a : 0.5d * a + 0.5d * b;

    private static double AddLower(double a, double b)
        => b == 0d ? a : Math.BitDecrement(a + b);

    private double GridRowMargin(GuardedPortBlock.Input input, int cell)
    {
        double margin = diagonal[cell];
        if (IsActive(input, cell - 1)) margin = AddLower(margin, -input.X[cell - 1]);
        if (IsActive(input, cell + 1)) margin = AddLower(margin, -input.X[cell]);
        if (IsActive(input, cell - width)) margin = AddLower(margin, -input.Z[cell - width]);
        if (IsActive(input, cell + width)) margin = AddLower(margin, -input.Z[cell]);
        return margin;
    }

    private void RequirePositiveRowMargins(GuardedPortBlock.Input input)
    {
        // Off-diagonals are nonpositive, including after combining duplicate
        // port cells and faces. The row sum is diagonal minus the off-diagonal
        // absolute sum. Round each addition down for a strict lower bound.
        var portMargins = new Dictionary<int, double>();
        for (int i = 0; i < input.Ports.Length; i++)
        {
            int cell = input.Ports[i];
            if (!portMargins.TryGetValue(cell, out double margin)) margin = GridRowMargin(input, cell);
            for (int j = 0; j < input.Ports.Length; j++)
                margin = AddLower(margin, symmetricResponse[i, j]);
            portMargins[cell] = margin;
        }
        foreach (int cell in cells)
        {
            if (!portMargins.TryGetValue(cell, out double margin)) margin = GridRowMargin(input, cell);
            if (!Finite(margin) || margin <= 0d) Need(false, "PCG nonpositive row margin at " + cell);
        }
    }

    private static void FactorCoarseCholesky(double[,] factor)
    {
        int count = factor.GetLength(0);
        for (int i = 0; i < count; i++)
            for (int j = 0; j <= i; j++)
            {
                // The two projected entries can round differently by row.
                double value = SymmetricAverage(factor[i, j], factor[j, i]);
                for (int k = 0; k < j; k++) value -= factor[i, k] * factor[j, k];
                if (i == j)
                {
                    Need(Finite(value) && value > 0d, "PCG nonpositive coarse pivot");
                    factor[i, i] = Math.Sqrt(value);
                }
                else
                {
                    factor[i, j] = value / factor[j, j];
                    Need(Finite(factor[i, j]), "PCG nonfinite coarse factor");
                }
            }
    }

    private static void SolveCoarseCholesky(double[,] factor, double[] coefficients)
    {
        for (int i = 0; i < coefficients.Length; i++)
        {
            for (int j = 0; j < i; j++) coefficients[i] -= factor[i, j] * coefficients[j];
            coefficients[i] /= factor[i, i];
        }
        for (int i = coefficients.Length - 1; i >= 0; i--)
        {
            for (int j = i + 1; j < coefficients.Length; j++) coefficients[i] -= factor[j, i] * coefficients[j];
            coefficients[i] /= factor[i, i];
        }
    }

    private double[] CorrectPcg(GuardedPortBlock.Input input, int budget, int restart, Scratch scratch,
        double[] flow, Correction result)
    {
        scratch.EnsurePcgCapacity();
        double[] x = scratch.X, work = scratch.Work, residual = scratch.Residual;
        double[] preconditioned = scratch.Preconditioned, direction = scratch.Direction;
        // A same-sized topology change can turn previous free cells into fixed
        // neighbours. The stencil reads those entries even outside the new basis.
        Array.Clear(direction);
        Array.Clear(preconditioned);
        int steps = 0;
        while (steps < budget)
        {
            // Solve for a correction from the raw residual at the rounded
            // checkpoint. Only the correction operator is symmetrized.
            Apply(input, x, residual);
            result.MatrixProducts++;
            foreach (int cell in cells)
                residual[cell] = (double)input.Rhs[cell] + (double)input.Alpha[cell] * input.Pn[cell] - residual[cell];
            for (int g = 0; g < input.Ports.Length; g++) residual[input.Ports[g]] -= input.F0[g];
            bool hasResidual = HasPcgResidual(residual);
            if (!hasResidual) break;

            double previousRho = 0d;
            int cycle = Math.Min(restart, budget - steps);
            for (int j = 0; j < cycle && hasResidual; j++)
            {
                foreach (int cell in cells) preconditioned[cell] = residual[cell];
                Precondition(input, preconditioned, result);
                result.PreconditionerApplications++;
                double rho = Dot(residual, preconditioned);
                Need(Finite(rho) && rho > 0d, "PCG nonpositive preconditioned residual product");
                if (j == 0)
                {
                    foreach (int cell in cells) direction[cell] = preconditioned[cell];
                }
                else
                {
                    double beta = rho / previousRho;
                    Need(Finite(beta) && beta > 0d, "PCG invalid direction coefficient");
                    foreach (int cell in cells) direction[cell] = preconditioned[cell] + beta * direction[cell];
                }

                Apply(input, direction, work, symmetric: true);
                result.MatrixProducts++;
                double curvature = Dot(direction, work);
                Need(Finite(curvature) && curvature > 0d, "PCG nonpositive curvature");
                double alpha = rho / curvature;
                Need(Finite(alpha) && alpha > 0d, "PCG invalid step length");

                hasResidual = false;
                foreach (int cell in cells)
                {
                    x[cell] += alpha * direction[cell];
                    if (!(Math.Abs(x[cell]) * input.PaPerUnit <= input.PressureLimitPa))
                        Need(false, "PCG provisional pressure envelope at " + cell);
                    residual[cell] -= alpha * work[cell];
                    hasResidual |= residual[cell] != 0d;
                }
                RequirePcgWorkingFlow(input, x);
                previousRho = rho;
                steps++;
            }

            flow = StoreCheckpoint(input, scratch, steps, result);
            Checkpoint checkpoint = result.Checkpoints[^1];
            Need(Finite(checkpoint.RmsScaledResidualPa) && Finite(checkpoint.MaxScaledResidualPa),
                "PCG nonfinite stored raw residual");
        }
        return flow;
    }

    private bool HasPcgResidual(double[] residual)
    {
        foreach (int cell in cells)
            if (residual[cell] != 0d) return true;
        return false;
    }

    private static void RequirePcgWorkingFlow(GuardedPortBlock.Input input, double[] pressure)
    {
        for (int g = 0; g < input.Ports.Length; g++)
        {
            double flow = input.F0[g];
            for (int h = 0; h < input.Ports.Length; h++) flow += input.Y[g, h] * pressure[input.Ports[h]];
            if (!(Math.Abs(flow) / input.FPerQ <= input.FlowLimitQ))
                Need(false, "PCG provisional flow envelope at port=" + g);
        }
    }
}
}
