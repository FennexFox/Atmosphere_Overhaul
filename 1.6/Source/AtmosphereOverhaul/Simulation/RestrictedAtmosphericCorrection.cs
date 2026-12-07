using System;
using System.Collections.Generic;

namespace AtmosphereOverhaul.Simulation
{
    // Pure proposal on a detached row capture of one classified enclosure.
    // No pressure writes here. Shared faces define A in double precision.
    internal static class RestrictedAtmosphericCorrection
    {
        internal const int Sweeps = 24;
        internal const double ShiftCapPa = 20000d;
        private const double Eps64 = 2.2204460492503131e-16, Eps32 = 1.1920928955078125e-7;
        internal sealed class Proposal
        {
            internal string Status, Reason;
            internal float[] Pressure;
            internal double[] Shifts;
            internal double ConstantShift, EnergyChange, SignedAfter, MaxShiftPa;
            // Diagnostics for the FINAL rounded candidate, not the committed iterate.
            // Early shift-cap rejections never reach this calculation.
            internal bool HasFinalCandidate;
            internal double CandidateLinear, CandidateQuadratic, CandidateEnergy,
                CandidateEnergyTolerance, CandidateSigned, CandidateScaleSum, CandidateMaxShiftPa;
        }

        private static bool Finite(double v) => !double.IsNaN(v) && !double.IsInfinity(v);
        private static Proposal Rejected(string reason, float[] initial)
            => new Proposal { Status = "Rejected", Reason = reason, Pressure = initial };

        // Same predicates and priority as the previous combined rejection guard.
        // This helper is source-linked in the test harness.
        internal static string FinalRejectionReason(double energy, double tolerance, double signedAfter, double scaleSum)
        {
            if (!Finite(energy) || !Finite(signedAfter) || !Finite(scaleSum))
                return "nonfinite_candidate";
            if (energy > tolerance) return "energy_increase";
            if (Math.Abs(signedAfter) > 64d * Eps32 * scaleSum) return "signed_residual";
            return null;
        }

        internal static Proposal Propose(int width, double[][] rows, int[][] aggregates, double paPerUnit)
        {
            int n = rows.Length, m = aggregates.Length;
            if (n == 0 || n > RestrictedAtmosphericSupport.MaxCells || m == 0 || m > n ||
                width < 3 || !Finite(paPerUnit) || paPerUnit <= 0d)
                throw new InvalidOperationException("Invalid atmospheric proposal dimensions/scale.");
            var slots = new Dictionary<int,int>(n);
            var p = new float[n]; var group = new int[n]; var neighbors = new int[n,4];
            var b = new double[n]; var alpha = new double[n];
            for (int i = 0; i < n; i++)
            {
                var row = rows[i];
                if (row == null || row.Length != FrozenPressureRows.Columns)
                    throw new InvalidOperationException("Malformed atmospheric row.");
                foreach (double x in row) if (!Finite(x)) throw new InvalidOperationException("Nonfinite atmospheric row.");
                int c = (int)row[0];
                if (c != row[0] || c < 0 || (i > 0 && rows[i-1][0] >= c) ||
                    row[3] <= 0 || row[3] != rows[0][3] || row[4] != 0)
                    throw new InvalidOperationException("Invalid atmospheric row storage/membership.");
                slots.Add(c,i); p[i]=(float)row[7]; group[i]=-1;
                alpha[i]=row[3]; b[i]=row[6]+row[3]*row[5];
            }
            for (int g=0;g<m;g++)
            {
                if (aggregates[g].Length == 0) throw new InvalidOperationException("Empty aggregate.");
                foreach (int c in aggregates[g])
                {
                    int i;
                    if (!slots.TryGetValue(c,out i) || group[i]>=0)
                        throw new InvalidOperationException("Invalid aggregate membership.");
                    group[i]=g;
                }
            }
            var diagonal=new double[m]; var off=new SortedDictionary<int,double>[m];
            var coarseRhs=new double[m]; var residual=new double[n];
            for (int g=0;g<m;g++) off[g]=new SortedDictionary<int,double>();
            for (int i=0;i<n;i++)
            {
                int c=(int)rows[i][0], g=group[i];
                if (g<0) throw new InvalidOperationException("Incomplete aggregate partition.");
                diagonal[g]+=alpha[i];
                double r=b[i]-alpha[i]*p[i];
                for (int d=0;d<4;d++)
                {
                    double w=rows[i][9+d]; neighbors[i,d]=-1;
                    if (w<0) throw new InvalidOperationException("Negative atmospheric face.");
                    if (w==0) continue;
                    int nb=d==0?c-1:d==1?c+1:d==2?c-width:c+width, j;
                    if (!slots.TryGetValue(nb,out j) || rows[j][9+(d^1)]!=w)
                        throw new InvalidOperationException("Crossing/asymmetric atmospheric face.");
                    neighbors[i,d]=j;
                    r+=w*((double)p[j]-p[i]);
                    int h=group[j];
                    if (h!=g)
                    {
                        diagonal[g]+=w;
                        double value; off[g].TryGetValue(h,out value);
                        off[g][h]=value+w;
                    }
                }
                residual[i]=r; coarseRhs[g]+=r;
            }
            var shifts=new double[m];
            if (m==1) shifts[0]=coarseRhs[0]/diagonal[0];
            else
                for (int sweep=0;sweep<Sweeps;sweep++)
                    for (int g=0;g<m;g++)
                    {
                        double v=coarseRhs[g];
                        foreach (var pair in off[g]) v+=pair.Value*shifts[pair.Key];
                        shifts[g]=v/diagonal[g];
                    }
            var p1=new float[n]; double signed=0, storage=0;
            for (int i=0;i<n;i++)
            {
                double shift=shifts[group[i]];
                if (!Finite(shift) || Math.Abs(shift)*paPerUnit>ShiftCapPa)
                    return Rejected("aggregate_shift_cap",p);
                p1[i]=(float)((double)p[i]+shift);
                if (!Finite(p1[i]) || Math.Abs((double)p1[i]-p[i])*paPerUnit>ShiftCapPa)
                    return Rejected("aggregate_float_cap",p);
                // Internal face terms cancel; sum the actual rounded p1.
                signed+=b[i]-alpha[i]*p1[i]; storage+=alpha[i];
            }
            double constant=signed/storage;
            if (!Finite(constant) || Math.Abs(constant)*paPerUnit>ShiftCapPa)
                return Rejected("constant_shift_cap",p);
            var p2=new float[n]; var delta=new double[n]; double max=0;
            for (int i=0;i<n;i++)
            {
                p2[i]=(float)((double)p1[i]+constant);
                delta[i]=(double)p2[i]-p[i];
                max=Math.Max(max,Math.Abs(delta[i])*paPerUnit);
                if (!Finite(p2[i]) || max>ShiftCapPa ||
                    Math.Abs(shifts[group[i]]+constant)*paPerUnit>ShiftCapPa ||
                    Math.Abs((double)p2[i]-p1[i])*paPerUnit>ShiftCapPa)
                    return Rejected("combined_shift_cap",p);
            }
            double linear=0, quadratic=0, signedAfter=0, scaleSum=0, qMax=0;
            var q=new double[n];
            for (int i=0;i<n;i++)
            {
                linear+=delta[i]*residual[i];
                quadratic+=alpha[i]*delta[i]*delta[i];
                double r=b[i]-alpha[i]*p2[i], diag=alpha[i], absOff=0;
                for (int d=0;d<4;d++)
                {
                    int j=neighbors[i,d]; if(j<0) continue;
                    double w=rows[i][9+d];
                    r+=w*((double)p2[j]-p2[i]); diag+=w; absOff+=w*Math.Abs(p2[j]);
                    if(j>i) {double diff=delta[i]-delta[j]; quadratic+=w*diff*diff;}
                }
                signedAfter+=r;
                q[i]=Math.Abs(b[i])+diag*Math.Abs(p2[i])+absOff;
                qMax=Math.Max(qMax,q[i]);
            }
            foreach(double v in q) scaleSum+=Math.Max(v,1e-12*Math.Max(1d,qMax));
            double energy=-linear+0.5d*quadratic;
            double tol=64d*Eps64*Math.Max(1d,Math.Max(Math.Abs(linear),Math.Abs(quadratic)));
            string reason = FinalRejectionReason(energy, tol, signedAfter, scaleSum);
            var result = reason != null ? Rejected(reason,p) :
                new Proposal { Status="Accepted", Pressure=p2, Shifts=shifts,
                    ConstantShift=constant, EnergyChange=energy, SignedAfter=signedAfter, MaxShiftPa=max };
            result.HasFinalCandidate = true;
            result.CandidateLinear = linear;
            result.CandidateQuadratic = quadratic;
            result.CandidateEnergy = energy;
            result.CandidateEnergyTolerance = tol;
            result.CandidateSigned = signedAfter;
            result.CandidateScaleSum = scaleSum;
            result.CandidateMaxShiftPa = max;
            return result;
        }
    }
}
