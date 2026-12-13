using System;
using AtmosphereOverhaul.Simulation;

// B06-only transcription after the same-start RunAffine preflight. The four
// open ports form one component in grille order. No Burst or parallel timing.
internal sealed class VentPackedSweep
{
    private readonly GuardedPortBlock.Input a;
    private readonly float[] records, diagonal;

    internal VentPackedSweep(GuardedPortBlock.Input input, int[] order)
    {
        a = input;
        int w = a.Width;
        records = new float[6*a.Pressure.Length];
        for (int z = 1; z < a.Height-1; z++)
        for (int x = 1; x < w-1; x++)
        {
            int i = z*w+x, at = i*6;
            if (a.Mask[i] <= 0) continue;
            float l = a.X[i-1], r = a.X[i], d = a.Z[i-w], u = a.Z[i];
            float k = a.Omega[i] / (l + r + d + u + a.Alpha[i] + a.Beta[i]);
            records[at] = l*k;
            records[at+1] = r*k;
            records[at+2] = d*k;
            records[at+3] = u*k;
            records[at+4] = (a.Rhs[i] + a.Alpha[i]*a.Pn[i])*k;
            records[at+5] = 1f-a.Omega[i];
        }
        diagonal = new float[order.Length];
        for (int g = 0; g < order.Length; g++)
        {
            if (order[g] != g) throw new InvalidOperationException("B06 packed order");
            int i = a.Ports[g];
            // DuctPortDiagonal groups alpha + beta before adding to the face sum.
            diagonal[g] = a.X[i-1] + a.X[i] + a.Z[i-w] + a.Z[i] + (a.Alpha[i] + a.Beta[i]);
            if (!(diagonal[g] > 0 && float.IsFinite(diagonal[g])))
                throw new InvalidOperationException("B06 duct diagonal");
        }
    }

    private void Check(float value, ref double peak)
    {
        double pa = Math.Abs((double)value)*a.PaPerUnit;
        if (!(pa <= a.PressureLimitPa)) throw new InvalidOperationException("Packed pressure Pa=" + pa);
        peak = Math.Max(peak, pa);
    }

    internal void Sweep(float[] p, double[] working, ref double maxPa, ref double maxQ)
    {
        // Check each changed store. Fixed rows and the incoming seed were checked on entry.
        int w = a.Width;
        for (int color = 0; color < 2; color++)
        for (int z = 1; z < a.Height-1; z++)
        for (int x = ((1+z)&1) == color ? 1 : 2; x < w-1; x += 2)
        {
            int i = z*w+x, at = i*6;
            p[i] = records[at+5]*p[i] + records[at+4] + records[at]*p[i-1]
                + records[at+1]*p[i+1] + records[at+2]*p[i-w] + records[at+3]*p[i+w];
            Check(p[i], ref maxPa);
        }
        for (int g = 0; g < working.Length; g++)
        {
            int c = a.Ports[g];
            p[c] -= (float)(a.Omega[c]*working[g]/diagonal[g]);
            Check(p[c], ref maxPa);
        }
        for (int g = 0; g < working.Length; g++)
        {
            int c = a.Ports[g];
            double r = 1.0/diagonal[g], free = p[c] + working[g]*r;
            double sum = a.F0[g];
            for (int h = 0; h < working.Length; h++)
                if (h != g) sum += a.Y[g,h]*p[a.Ports[h]];
            double next = (sum + a.Y[g,g]*free)/(1.0 + a.Y[g,g]*r);
            p[c] = (float)(free - next*r);
            Check(p[c], ref maxPa);
            working[g] = next;
            double q = Math.Abs(next)/a.FPerQ;
            if (!(q <= a.FlowLimitQ)) throw new InvalidOperationException("Packed flow Q=" + q);
            maxQ = Math.Max(maxQ,q);
        }
    }
}
