using System;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // Largest imbalance of storage, sources, faces, sky and duct flow at the stored
        // pressure, in Pa: for one cell, and for the sum over one closed room.
        internal (double cell, double room) BalanceError(DuctNetwork net, float acceleration, float dt)
        {
            double toPa = acceleration * AirDensity * CellMetres / dt;
            double P(int c) => StoredPressurePa[c] / toPa;
            var duct = new double[Size];
            for (int k = 0; k < net.ComponentCount; k++)
            {
                int n = net.ComponentGrilleCount[k], first = net.ComponentGrilleStart[k], off = net.ComponentYOffset[k];
                for (int a = 0; a < n; a++)
                {
                    int g = net.ComponentGrilles[first + a];
                    double flow = net.F0s[g];
                    for (int b = 0; b < n; b++) flow += net.Ys[off + a * n + b] * P(net.Grilles[net.ComponentGrilles[first + b]].Port);
                    duct[net.Grilles[g].Port] += flow;
                }
            }
            double[] sum = new double[enclosureStart.Count], weight = new double[enclosureStart.Count];
            double cell = 0d, room = 0d;
            for (int z = 1; z < Height - 1; z++)
                for (int x = 1; x < Width - 1; x++)
                {
                    int i = z * Width + x;
                    if (ObstacleMask[i] <= 0f) continue;
                    double l = FaceOpenX[i - 1], r = FaceOpenX[i], d = FaceOpenZ[i - Width], u = FaceOpenZ[i], p = P(i);
                    double error = compRhs[i] + (double)compAlpha[i] * (compPn[i] - p) - compBeta[i] * p - duct[i]
                        + l * (P(i - 1) - p) + r * (P(i + 1) - p) + d * (P(i - Width) - p) + u * (P(i + Width) - p);
                    cell = Math.Max(cell, Math.Abs(error) / (l + r + d + u + compAlpha[i] + compBeta[i]) * toPa);
                    sum[enclosureOf[i]] += error;
                    weight[enclosureOf[i]] += compAlpha[i] + compBeta[i];
                }
            for (int e = 1; e < sum.Length; e++) if (weight[e] > 0d) room = Math.Max(room, Math.Abs(sum[e]) / weight[e] * toPa);
            return (cell, room);
        }
    }
}
