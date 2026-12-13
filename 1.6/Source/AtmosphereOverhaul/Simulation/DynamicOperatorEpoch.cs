using System;

namespace AtmosphereOverhaul.Simulation
{
    // B02: diagnostic contract only. No native dispatch, mutation or cache yet.
    // Ownership is per solve/transaction. A lease refers to the exact captured
    // represented rows, response, support and topology, not to pressure itself.
    internal sealed class DynamicOperatorEpoch
    {
        [Flags]
        internal enum Change
        {
            None = 0, Atmosphere = 1, Rhs = 2, Response = 4,
            Support = 8, Topology = 16, Relaxation = 32, Configuration = 64,
            Initial = 128
        }

        internal sealed class Topology
        {
            internal long AirStamp, DuctPrepareSerial;
            internal int[] GrilleComponents;
            internal bool[] GrilleOpen;
        }

        // Reference identity also prevents using a lease from another tracker.
        internal sealed class Lease
        {
            internal readonly long Version;
            internal Lease(long version) { Version = version; }
        }

        private sealed class Snapshot
        {
            internal int Width, Height;
            internal float[] Mask, X, Z, Alpha, Beta, Pn, Rhs, Omega;
            internal float JacobiWeight;
            internal int[] Ports, GrilleComponents, AdditionalBlockCells;
            internal bool[] GrilleOpen;
            internal double[,] Y;
            internal double[] F0;
            internal int[][] Groups;
            internal long AirStamp, DuctPrepareSerial;
            internal double PaPerUnit, FPerQ, PressureLimitPa, FlowLimitQ;
            internal bool CertifyCombinedDominance, DiscardPortStoreFloorTrial;
        }

        private Snapshot current;
        internal Lease Current { get; private set; }

        private static void Need(bool ok, string reason)
        {
            if (!ok) throw new InvalidOperationException("DynamicOperatorEpoch: " + reason);
        }
        private static bool Finite(double v) => !double.IsNaN(v) && !double.IsInfinity(v);
        private static float[] Floats(float[] a, int n, string name)
        {
            Need(a != null && a.Length == n, name + " shape");
            // Construct the diagnostic only on failure. The successful scan
            // still checks every value, in order. The non-detached view
            // is only used synchronously by Observe/RequireCurrent under single ownership.
            foreach (float v in a)
                if (!Finite(v)) Need(false, name + " nonfinite");
            return a;
        }
        private static T[] Copy<T>(T[] a, int n, string name)
        {
            Need(a != null && a.Length == n, name + " shape");
            return (T[])a.Clone();
        }
        private static void DetachFloats(Snapshot s)
        {
            s.Mask = (float[])s.Mask.Clone();
            s.X = (float[])s.X.Clone();
            s.Z = (float[])s.Z.Clone();
            s.Alpha = (float[])s.Alpha.Clone();
            s.Beta = (float[])s.Beta.Clone();
            s.Pn = (float[])s.Pn.Clone();
            s.Rhs = (float[])s.Rhs.Clone();
            if (s.Omega != null) s.Omega = (float[])s.Omega.Clone();
        }
        private static Snapshot Capture(GuardedPortBlock.Input a, Topology t)
        {
            Need(a != null && t != null && a.Width >= 3 && a.Height >= 3 &&
                 (long)a.Width * a.Height <= GuardedPortBlock.MaxCells, "grid shape");
            int n = a.Width * a.Height, m = a.Ports == null ? 0 : a.Ports.Length;
            Need(m > 0 && m <= GuardedPortBlock.MaxPorts, "port count");
            Need(a.Y != null && a.Y.GetLength(0) == m && a.Y.GetLength(1) == m, "Y shape");
            Need(GuardedPortBlock.ValidJacobiWeight(a), "invalid Jacobi weight");
            var s = new Snapshot {
                Width = a.Width, Height = a.Height,
                Mask = Floats(a.Mask, n, "mask"), X = Floats(a.X, n, "X"), Z = Floats(a.Z, n, "Z"),
                Alpha = Floats(a.Alpha, n, "alpha"), Beta = Floats(a.Beta, n, "beta"),
                Pn = Floats(a.Pn, n, "pn"), Rhs = Floats(a.Rhs, n, "rhs"),
                Omega = a.Omega == null ? null : Floats(a.Omega, n, "omega"), JacobiWeight = a.JacobiWeight,
                Ports = Copy(a.Ports, m, "ports"), Y = (double[,])a.Y.Clone(), F0 = Copy(a.F0, m, "F0"),
                GrilleComponents = Copy(t.GrilleComponents, m, "grille components"),
                GrilleOpen = Copy(t.GrilleOpen, m, "grille open"),
                AirStamp = t.AirStamp, DuctPrepareSerial = t.DuctPrepareSerial,
                PaPerUnit = a.PaPerUnit, FPerQ = a.FPerQ, PressureLimitPa = a.PressureLimitPa,
                FlowLimitQ = a.FlowLimitQ, CertifyCombinedDominance = a.CertifyCombinedDominance,
                DiscardPortStoreFloorTrial = a.DiscardPortStoreFloorTrial
            };
            foreach (int p in s.Ports) Need(p >= 0 && p < n, "port index");
            foreach (double v in s.Y) Need(Finite(v), "Y nonfinite");
            foreach (double v in s.F0) Need(Finite(v), "F0 nonfinite");
            Need(Finite(s.PaPerUnit) && s.PaPerUnit > 0, "scale/limit");
            Need(Finite(s.FPerQ) && s.FPerQ > 0, "scale/limit");
            Need(Finite(s.PressureLimitPa) && s.PressureLimitPa > 0, "scale/limit");
            Need(Finite(s.FlowLimitQ) && s.FlowLimitQ > 0, "scale/limit");
            if (a.AdditionalBlockCells != null)
            {
                Need(a.AdditionalBlockCells.Length > 0 && a.AdditionalBlockCells.Length <= GuardedPortBlock.MaxBlockCells, "block support shape");
                s.AdditionalBlockCells = (int[])a.AdditionalBlockCells.Clone();
                foreach (int c in s.AdditionalBlockCells) Need(c >= 0 && c < n, "block cell index");
            }
            if (a.CoarseGroups != null)
            {
                s.Groups = new int[a.CoarseGroups.Length][];
                for (int i = 0; i < s.Groups.Length; i++)
                {
                    var group = a.CoarseGroups[i];
                    Need(group != null && group.Length > 0, "coarse group shape");
                    s.Groups[i] = (int[])group.Clone();
                    foreach (int c in s.Groups[i]) Need(c >= 0 && c < n, "coarse cell index");
                }
            }
            // This snapshot is not an SPD/eligibility certificate. The solver's
            // validation remains mandatory, including its passive F0 guard.
            return s;
        }
        // Both operands passed the finite scan. Scalar comparison preserves
        // signed-zero equality without generic Equals in the full-grid loop.
        private static bool Same(float[] a, float[] b)
        {
            if (a == null || b == null) return a == b;
            if (a.Length != b.Length) return false;
            for (int i = 0; i < a.Length; i++) if (a[i] != b[i]) return false;
            return true;
        }
        private static bool Same<T>(T[] a, T[] b) where T : IEquatable<T>
        {
            if (a == null || b == null) return a == b;
            if (a.Length != b.Length) return false;
            for (int i = 0; i < a.Length; i++) if (!a[i].Equals(b[i])) return false;
            return true;
        }
        private static bool SameGroups(int[][] a, int[][] b)
        {
            if (a == null || b == null) return a == b;
            if (a.Length != b.Length) return false;
            for (int i = 0; i < a.Length; i++) if (!Same(a[i], b[i])) return false;
            return true;
        }
        private static bool SameMatrix(double[,] a, double[,] b)
        {
            if (a.GetLength(0) != b.GetLength(0) || a.GetLength(1) != b.GetLength(1)) return false;
            for (int i = 0; i < a.GetLength(0); i++)
                for (int j = 0; j < a.GetLength(1); j++) if (a[i,j] != b[i,j]) return false;
            return true;
        }
        private static Change Difference(Snapshot a, Snapshot b)
        {
            if (a == null) return Change.Initial;
            Change c = Change.None;
            if (a.Width != b.Width || a.Height != b.Height || !Same(a.Mask,b.Mask) ||
                !Same(a.X,b.X) || !Same(a.Z,b.Z) || !Same(a.Alpha,b.Alpha) || !Same(a.Beta,b.Beta))
                c |= Change.Atmosphere;
            if (!Same(a.Pn,b.Pn) || !Same(a.Rhs,b.Rhs)) c |= Change.Rhs;
            if (!Same(a.Ports,b.Ports) || !SameMatrix(a.Y,b.Y) || !Same(a.F0,b.F0)) c |= Change.Response;
            if (!SameGroups(a.Groups,b.Groups) || !Same(a.AdditionalBlockCells,b.AdditionalBlockCells)) c |= Change.Support;
            if (a.AirStamp != b.AirStamp || a.DuctPrepareSerial != b.DuctPrepareSerial ||
                !Same(a.GrilleComponents,b.GrilleComponents) || !Same(a.GrilleOpen,b.GrilleOpen)) c |= Change.Topology;
            if (!Same(a.Omega,b.Omega) || a.JacobiWeight != b.JacobiWeight) c |= Change.Relaxation;
            if (a.PaPerUnit != b.PaPerUnit || a.FPerQ != b.FPerQ || a.PressureLimitPa != b.PressureLimitPa ||
                a.FlowLimitQ != b.FlowLimitQ || a.CertifyCombinedDominance != b.CertifyCombinedDominance ||
                a.DiscardPortStoreFloorTrial != b.DiscardPortStoreFloorTrial) c |= Change.Configuration;
            return c;
        }

        // Exact finite numeric comparison (signed zeros compare equal). No hash
        // collision, reported choke-change scalar, or stamp can hide a row change.
        // Invalid capture cannot replace the previously accepted snapshot/lease.
        internal Change Observe(GuardedPortBlock.Input a, Topology t)
        {
            // Validate and compare against a transient float view first. Most
            // observations are unchanged, so avoid cloning the full grid rows
            // unless this snapshot becomes the new owned epoch.
            Snapshot next = Capture(a,t);
            Change change = Difference(current,next);
            if (change == Change.None) return change;
            long version = Current == null ? 1 : checked(Current.Version + 1);
            var lease = new Lease(version);
            DetachFloats(next);
            current = next;
            Current = lease;
            return change;
        }

        // Check both lease identity and live rows: detects a mutation that did
        // not go through Observe. A future B transaction must also guarantee
        // single ownership between this check and use (no concurrent mutation).
        internal void RequireCurrent(Lease lease, GuardedPortBlock.Input a, Topology t)
        {
            Need(lease != null && ReferenceEquals(lease,Current), "stale lease");
            // Never publish this temporary view. Observe still captures detached
            // arrays before installing a lease. No mutation is permitted during
            // validation/comparison (existing single-owner transaction contract).
            Need(Difference(current,Capture(a,t)) == Change.None, "unobserved operator change");
        }

        // Diagnostic for the BeginChoke/EnsureChokeCandidates reset hypothesis.
        // Pass actual represented face or beta arrays at a named stage. This
        // tests consistency, not candidate membership or physical correctness.
        internal static void RequireChokeRepresentation(float[] basis, float[] multiplier, float[] represented)
        {
            Need(basis != null && multiplier != null && represented != null &&
                basis.Length == multiplier.Length && basis.Length == represented.Length, "choke shape");
            for (int i = 0; i < basis.Length; i++)
            {
                float b = basis[i], m = multiplier[i], r = represented[i];
                Need(Finite(b) && b >= 0 && Finite(m) && m >= 0 && m <= 1 && Finite(r), "choke coefficient");
                // Do not construct an indexed diagnostic on successful rows.
                if (r != b * m) Need(false, "choke representation mismatch at " + i);
            }
        }
    }
}
