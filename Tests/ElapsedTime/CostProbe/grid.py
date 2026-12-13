"""Keep the adjacent triangular result in a register across contiguous cells."""


def apply(base, project, sim, patch):
    solve = """        foreach (int c in cells)
            v[c] = (v[c] - left[c] * v[c - 1] - down[c] * v[c - width]) / pivot[c];
        for (int row = cells.Length - 1; row >= 0; row--)
        {
            int c = cells[row];
            v[c] = (v[c] - left[c + 1] * v[c + 1] - down[c + width] * v[c + width]) / pivot[c];
        }"""
    # Factor construction guarantees a nonempty ordered interior cell list.
    # At gaps read the original neighbor, including its actual sign of zero.
    fast = """        if (Probe.Fast)
        {
            int previous = -1;
            double adjacent = 0;
            foreach (int c in cells)
            {
                if (c - 1 != previous) adjacent = v[c - 1];
                adjacent = (v[c] - left[c] * adjacent - down[c] * v[c - width]) / pivot[c];
                v[c] = adjacent;
                previous = c;
            }
            previous = -1;
            for (int row = cells.Length - 1; row >= 0; row--)
            {
                int c = cells[row];
                if (c + 1 != previous) adjacent = v[c + 1];
                adjacent = (v[c] - left[c + 1] * adjacent - down[c + width] * v[c + width]) / pivot[c];
                v[c] = adjacent;
                previous = c;
            }
        }
        else
        {
"""
    patch(project / 'GeneralizedGmres.cs', solve, fast + solve + '\n        }')
