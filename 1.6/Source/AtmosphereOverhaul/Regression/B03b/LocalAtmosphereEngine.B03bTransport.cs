using System;
using System.IO;
using System.Security.Cryptography;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // One replay, one authorized projection, one existing transport step.
        // This is deliberately not a production transport policy.
        internal bool B03bTransportAuthorized { get; private set; }
        private static string B03bTransportDirectory => Path.Combine(GuardedPortRequest("ROOT"), "result");
        private static string B03bTransportHash(byte[] proof, bool candidate, bool weighted, bool boundedEpoch = false)
        {
            B03bNeed(proof.Length > 98 && proof.Length <= 128L * 1024 * 1024, "transport proof size");
            using (var m = new MemoryStream(proof, false))
            using (var r = new BinaryReader(m))
            using (var sha = SHA256.Create())
            {
                if (boundedEpoch)
                    B03bNeed(candidate && !weighted && r.ReadInt32() == 0x42303633, "bounded epoch transport header");
                int magic = r.ReadInt32(); int version = r.ReadInt32();
                B03bNeed(magic == (candidate ? 0x42303344 : 0x42303342) && version == (weighted ? 3 : 2), "transport proof wire");
                string mvid = r.ReadString(), id = r.ReadString();
                B03bNeed(mvid == typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D")
                    && id == Path.GetFileName(GuardedPortRequest("ROOT").TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar)), "transport proof identity");
                int offset = (int)m.Position;
                sha.TransformBlock(proof, 0, boundedEpoch ? 12 : 8, proof, 0);
                sha.TransformFinalBlock(proof, offset, proof.Length - offset);
                return BitConverter.ToString(sha.Hash).Replace("-", "").ToLowerInvariant();
            }
        }
        private void B03bAuthorizeTransport(bool candidate)
        {
            string weight = GuardedPortRequest("B03B_WEIGHTED_JACOBI");
            bool weighted = weight == "1";
            B03bNeed(!B03bTransportAuthorized && B03bLiveOwned && (weight == "0" || weight == "1")
                && LastSolveSweeps == (weighted ? 23 : 24) && (!weighted || candidate)
                && GuardedPortRequest("B03B_TRANSPORT") == "1" && GuardedPortRequest("JACOBI_SWEEPS") == (weighted ? "23" : "0")
                && GuardedPortRequest("DYNAMIC_PORT_FAULT") == "None"
                && (!candidate || GuardedPortRequest("DYNAMIC_PORT_COARSE") == "1"), "unsupported transport scope");
            string mode = GuardedPortRequest("SOLVER");
            // Digests extracted from the accepted 0020/0024 raw binaries,
            // excluding only the two per-launch identity strings.
            string expected = mode == "Legacy" ? "f284cbc9be36e32bfd3118cda87471c02345be65e0bd0ba3568eb7cb5df534fe"
                : mode == "CoupledCoarse" ? "181584f2e3dff08aa4a54cf60e874a6ad0cb9b9b48a47b14a09b6dfdb921bd17"
                : mode == "RhsOnly" && candidate ? (weighted ? "8f93f1273cba0201608cd85e19573d340d80b034f2d1af0d23f7e397f73d816c"
                    : "6df42372437ccd1f7d0a4077c719ee196f1bb91c620ca79bac0939ce5d4b0fc3") : null;
            var proof = File.ReadAllBytes(Path.Combine(B03bTransportDirectory, candidate ? "b03b-candidate.bin" : "b03b-observation.bin"));
            string actual = B03bTransportHash(proof, candidate, weighted);
            B03bNeed(expected != null && actual == expected, "transport projection differs from accepted reference: " + actual);
            B03bLiveCheckSample(Ducts, Pressure.Read, Ducts.FRecorded, 3, LastSolveSweeps);
            // Legacy performs a rounded Record at its historical cadence.
            // Its exact accepted proof binds that behavior, not candidate equality.
            if (candidate)
            {
                B03bNeed(GuardedSame(Ducts.FRecorded, Ducts.Fs), "transport recorded/working flow mismatch");
                for (int g = 0; g < Ducts.Grilles.Length; g++)
                    B03bNeed(Ducts.PortEvalUnits[g] == Pressure.Read[Ducts.Grilles[g].Port], "transport record pressure mismatch");
            }
            GuardedWriteEvidence(Path.Combine(B03bTransportDirectory, "b03b-transport-authorized.json"),
                "{\"schema\":\"ao.b03b-transport-authorized.v1\",\"runId\":\"" + Directory.GetParent(B03bTransportDirectory).Name
                + "\",\"assemblyMvid\":\"" + typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D")
                + "\",\"solver\":\"" + mode + "\",\"projectionSha256\":\"" + actual + "\",\"sweeps\":" + (weighted ? "23" : "24")
                + (weighted ? ",\"weightedJacobi\":true" : "") + ",\"transportAuthorized\":true}");
            B03bTransportAuthorized = true;
        }
        private static void B03bTransportWrite(string path, Action<BinaryWriter> action)
        {
            using (var f = new FileStream(path + ".tmp", FileMode.CreateNew, FileAccess.Write))
            using (var w = new BinaryWriter(f)) action(w);
            File.Move(path + ".tmp", path);
        }
        private static void B03bTransportHeader(BinaryWriter w, int stage)
        {
            w.Write(0x42303354); w.Write(1); w.Write(stage);
            w.Write(typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
            w.Write(Directory.GetParent(B03bTransportDirectory).Name);
        }
        private void B03bTransportCheckField(LocalAtmosphereSettings settings)
        {
            B03bLiveCheckStoredField();
            double cap = settings.MaxWindSpeed;
            B03bNeed(LiveFinite(cap) && cap > 0 && cap <= 120, "transport wind cap");
            for (int i = 0; i < Size; i++)
            {
                double x = VelocityX.Read[i], z = VelocityZ.Read[i], t = Temperature.Read[i];
                double vapor = Moisture.Read[i], mist = Mist.Read[i];
                B03bNeed(LiveFinite(x) && LiveFinite(z) && LiveFinite(t) && LiveFinite(vapor) && LiveFinite(mist),
                    "transport nonfinite field cell=" + i);
                if (ObstacleMask[i] <= 0) continue;
                B03bNeed(x*x+z*z <= (cap+.001)*(cap+.001)
                    && t >= settings.MinimumTemperatureCelsius && t <= 100 && vapor >= 0 && mist >= 0
                    && Oxygen.Read[i] <= 100, "transport field outside one-cycle envelope cell=" + i);
            }
        }
        // Actual FinishStep data, immediately before existing Advect. No
        // transport formula is changed and no synthetic network is substituted.
        private void B03bTransportBeforeAdvect(DuctNetwork net, LocalAtmosphereSettings settings, double dt, int substeps)
        {
            B03bNeed(B03bTransportAuthorized && !net.Prepared && net.Recorded && net.NodeCount == 8
                && net.Grilles.Length == 2 && net.Skies.Length == 0 && net.Fans.Length == 0
                && net.KeyCount == 1 && net.ChainCount == 0
                && substeps == 1 && dt == (double).2f && net.FPerQ == .101325, "transport passive FinishStep scope");
            B03bTransportCheckField(settings);
            var balance = new double[net.KeyCount]; var magnitude = new double[net.KeyCount];
            var portAbs = new double[2];
            for (int g = 0; g < 2; g++)
            {
                double q = net.GrilleQ[g]; int key = net.GrilleKey[g];
                portAbs[g] = AmbientSurfacePressurePa + StoredPressureAt(net.Grilles[g].Port);
                B03bNeed(key >= 0 && key < net.KeyCount && LiveFinite(q) && Math.Abs(q) <= .1
                    && q == net.FRecorded[g] / net.FPerQ && LiveFinite(portAbs[g]) && portAbs[g] >= 1000
                    && Math.Abs(q)*dt*DuctNetwork.Pstd/(DuctNetwork.CellVolume*portAbs[g]) <= .1,
                    "transport actual grille exchange");
                balance[key] += q; magnitude[key] += Math.Abs(q);
            }
            for (int c = 0; c < net.ChainCount; c++)
            {
                int a = net.ChainStart[c], b = net.ChainEnd[c]; double q = net.ChainQ[c];
                B03bNeed(a >= 0 && a < net.KeyCount && b >= 0 && b < net.KeyCount && LiveFinite(q)
                    && Math.Abs(q) <= .1 && (a != b || q == 0), "transport actual chain flow");
                balance[a] -= q; balance[b] += q; magnitude[a] += Math.Abs(q); magnitude[b] += Math.Abs(q);
            }
            for (int k = 0; k < net.KeyCount; k++)
                B03bNeed(Math.Abs(balance[k]) <= 1e-12 + 1e-9*magnitude[k], "transport key balance");
            for (int n = 0; n < net.NodeCount; n++)
                B03bNeed(LiveFinite(net.NodePressureAbs[n]) && net.NodePressureAbs[n] >= 1000
                    && net.NodePressureAbs[n] <= 4000 && net.NodeAmount[n] == .5, "transport node pressure/amount");
            B03bTransportWrite(Path.Combine(B03bTransportDirectory, "b03b-transport-before.bin"), w => {
                B03bTransportHeader(w, 1); w.Write(dt); w.Write(substeps); w.Write(net.FPerQ);
                w.Write(net.KeyCount); w.Write(net.NodeCount); w.Write(net.ChainCount);
                B03bInts(w, net.GrilleKey); B03bInts(w, net.ChainStart); B03bInts(w, net.ChainEnd);
                B03bInts(w, net.KeyNode); B03bInts(w, net.NodeKey); B03bInts(w, net.NodeChain);
                foreach (var v in new[] { net.GrilleQ, net.ChainQ, net.FRecorded, net.PortEvalUnits, net.NodePressureAbs, net.NodeAmount, portAbs }) B03bDoubles(w, v);
                for (int k = 0; k < 4; k++) { B03bDoubles(w, ductFields[k]); for (int g = 0; g < 2; g++) w.Write(ductSource[k][g]); }
                w.Write((byte)255);
            });
        }
        private void B03bTransportAfterAdvect(DuctNetwork net)
        {
            // Check raw stores before the ordinary nonfinite/clamp recovery.
            for (int k = 0; k < 4; k++)
            {
                foreach (double v in ductFields[k]) B03bNeed(LiveFinite(v) && (k == 0 ? v >= -273.15 && v <= 100 : v >= 0 && (k != 3 || v <= 100)), "transport raw node field");
                for (int g = 0; g < 2; g++) B03bNeed(LiveFinite(ductOut[k][g]), "transport raw outlet content");
            }
            B03bTransportWrite(Path.Combine(B03bTransportDirectory, "b03b-transport-advect.bin"), w => {
                B03bTransportHeader(w, 2);
                for (int k = 0; k < 4; k++) { B03bDoubles(w, ductFields[k]); for (int g = 0; g < 2; g++) w.Write(ductOut[k][g]); }
                w.Write((byte)255);
            });
        }
        internal void B03bTransportFinalField(LocalAtmosphereSettings settings, DuctNetwork net)
        {
            B03bTransportCheckField(settings);
            B03bNeed(B03bTransportAuthorized && Ducts == null && !net.Prepared && net.Recorded && net.Readout != null,
                "transport final network state");
            B03bTransportWrite(Path.Combine(B03bTransportDirectory, "b03b-transport-final.bin"), w => {
                B03bTransportHeader(w, 3); w.Write(Size); w.Write(settings.MaxWindSpeed); w.Write(settings.MinimumTemperatureCelsius);
                foreach (var a in new[] { StoredPressurePa, ObstacleMask, VelocityX.Read, VelocityZ.Read, Temperature.Read, Moisture.Read, Mist.Read }) B03bFloats(w, a);
                foreach (byte v in Oxygen.Read) w.Write(v);
                foreach (var a in new[] { net.NodeT, net.NodeVapor, net.NodeMist, net.NodeOxygen, net.NodePressureAbs, net.GrilleQ, net.ChainQ }) B03bDoubles(w, a);
                w.Write((byte)255);
            });
        }
    }
}
