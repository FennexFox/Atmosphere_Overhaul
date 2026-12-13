using System;
using AtmosphereOverhaul.Simulation;

// Exact sparse LDLᵀ in natural grid order for the atmospheric interior block.
// The caller selects nonport cells and owns the coupled operator and guards.
internal sealed class InteriorFactor
{
    private const int MaxLowerEntries = 1_048_576;
    private const long MaxWork = 16_000_000;

    private readonly int[] starts, rows;
    private readonly double[] lower, diagonal;

    // Includes the diagonal. Work counts one diagonal update per lower entry
    // and all updates to earlier stored entries in its column during factorization.
    internal int Nonzeros => diagonal.Length + lower.Length;
    internal long Work { get; }

    internal InteriorFactor(GuardedPortBlock.Input a, int[] cells, int[] index)
    {
        int count = cells.Length;
        long size = (long)a.Width * a.Height;
        if (a.Width < 3 || a.Height < 3 || size > GuardedPortBlock.MaxCells ||
            count > size || index.Length != size || a.Mask.Length != size ||
            a.X.Length != size || a.Z.Length != size || a.Alpha.Length != size || a.Beta.Length != size)
            throw new InvalidOperationException("interior factor grid bounds");

        starts = new int[count + 1];
        var parent = new int[count];
        var marks = new int[count];
        Array.Fill(parent, -1);
        Array.Fill(marks, -1);
        int entries = 0;
        long work = 0;
        for (int row = 0; row < count; row++)
        {
            int cell = cells[row];
            if (cell < a.Width || cell >= size - a.Width || cell % a.Width == 0 ||
                cell % a.Width == a.Width - 1 || (row > 0 && cell <= cells[row - 1]) || index[cell] != row ||
                !float.IsFinite(a.Mask[cell]) || a.Mask[cell] <= 0 || a.Beta[cell] != 0 ||
                !float.IsFinite(a.Alpha[cell]) || a.Alpha[cell] <= 0 ||
                !ValidFace(a.X[cell - 1]) || !ValidFace(a.X[cell]) ||
                !ValidFace(a.Z[cell - a.Width]) || !ValidFace(a.Z[cell]))
                throw new InvalidOperationException($"invalid interior factor row at cell {cell}");

            marks[row] = row;
            if (a.X[cell - 1] > 0)
                CountPath(Previous(cell - 1, row, cells, index), row, parent, marks, starts, ref entries, ref work);
            if (a.Z[cell - a.Width] > 0)
                CountPath(Previous(cell - a.Width, row, cells, index), row, parent, marks, starts, ref entries, ref work);
            if (entries > MaxLowerEntries || work > MaxWork)
                throw new InvalidOperationException($"interior factor budget at cell {cell}: " +
                    $"{entries} lower entries (limit {MaxLowerEntries}), {work} updates (limit {MaxWork})");
        }

        // The symbolic pass bounds both sparse storage and numeric work before
        // allocating the factor. Each column lists its later rows in order.
        for (int i = 0; i < count; i++) starts[i + 1] += starts[i];
        Work = work;
        rows = new int[entries];
        lower = new double[entries];
        diagonal = new double[count];
        Factor(a, cells, index, parent, marks);
    }

    private static bool ValidFace(float face) => float.IsFinite(face) && face >= 0;

    private static int Previous(int cell, int row, int[] cells, int[] index)
    {
        int previous = index[cell];
        if (previous != -1 && (previous < 0 || previous >= row || cells[previous] != cell))
            throw new InvalidOperationException($"invalid interior factor index at cell {cell}");
        return previous;
    }

    private static void CountPath(int column, int row, int[] parent, int[] marks, int[] counts,
        ref int entries, ref long work)
    {
        if (column < 0) return;
        // Walk from an original neighbour to the current row. Every new
        // ancestor contributes one distinct filled entry in this row.
        while (marks[column] != row)
        {
            marks[column] = row;
            if (parent[column] < 0) parent[column] = row;
            entries++;
            work += ++counts[column + 1];
            column = parent[column];
        }
    }

    private static int OrderPath(int column, int row, int[] parent, int[] marks, int[] order, int first)
    {
        int length = 0;
        while (marks[column] != row)
        {
            marks[column] = row;
            order[length++] = column;
            column = parent[column];
        }
        // Insert the path ahead of any shared ancestors already in the order.
        while (length > 0) order[--first] = order[--length];
        return first;
    }

    private void Factor(GuardedPortBlock.Input a, int[] cells, int[] index, int[] parent, int[] marks)
    {
        int count = cells.Length;
        var next = new int[count];
        Array.Copy(starts, next, count);
        Array.Fill(marks, -1);
        var order = new int[count];
        var values = new double[count];
        for (int row = 0; row < count; row++)
        {
            int cell = cells[row];
            int west = index[cell - 1], south = index[cell - a.Width];
            int first = count;
            marks[row] = row;
            if (west >= 0 && a.X[cell - 1] > 0)
            {
                values[west] = -a.X[cell - 1];
                first = OrderPath(west, row, parent, marks, order, first);
            }
            if (south >= 0 && a.Z[cell - a.Width] > 0)
            {
                values[south] = -a.Z[cell - a.Width];
                first = OrderPath(south, row, parent, marks, order, first);
            }

            double pivot = GuardedPortBlock.InteriorDiagonal(a, cell);
            for (int i = first; i < count; i++)
            {
                int column = order[i];
                double value = values[column];
                values[column] = 0d;
                int slot = next[column]++;
                for (int j = starts[column]; j < slot; j++)
                    values[rows[j]] -= lower[j] * value;
                double coefficient = value / diagonal[column];
                pivot -= coefficient * value;
                rows[slot] = row;
                lower[slot] = coefficient;
            }
            if (!double.IsFinite(pivot) || pivot <= 0d)
                throw new InvalidOperationException($"nonpositive or nonfinite interior factor pivot at cell {cell}");
            diagonal[row] = pivot;
        }
    }

    internal void Solve(double[] vector)
    {
        int count = diagonal.Length;
        if (vector.Length != count) throw new ArgumentException("interior factor solve length", nameof(vector));
        for (int column = 0; column < count; column++)
            for (int j = starts[column]; j < starts[column + 1]; j++)
                vector[rows[j]] -= lower[j] * vector[column];
        for (int i = 0; i < count; i++) vector[i] /= diagonal[i];
        for (int column = count - 1; column >= 0; column--)
            for (int j = starts[column]; j < starts[column + 1]; j++)
                vector[column] -= lower[j] * vector[rows[j]];
    }
}

namespace AtmosphereOverhaul.Simulation
{
    internal static partial class GuardedPortBlock
    {
        internal static float InteriorDiagonal(Input a, int cell) => Diag(a, cell);
    }
}
