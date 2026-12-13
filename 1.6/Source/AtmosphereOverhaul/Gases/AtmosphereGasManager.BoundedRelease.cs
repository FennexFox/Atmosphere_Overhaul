#if AO_B10_BOUNDED
using System;
using System.Globalization;
using System.Linq;
using AtmosphereOverhaul.Simulation;
using Verse;

namespace AtmosphereOverhaul.Gases
{
    public sealed partial class AtmosphereGasManager
    {
#if AO_B10_INTERVAL
        internal bool PauseHasMoverTransfers => pendingAirMoverGas.Count != 0;
#endif
        // Isolated final-sample withdrawal. This intervention is accounted
        // separately from the two real payment attempts at the original cell.
        internal string ReleaseBoundedBridge(DuctDeliveries ledger, int cell, string species, bool restored = false)
        {
            var gas = gases.Single(g => g.Def != null && g.Def.defName == species);
            if (scheduledGasTask != null || HasPendingDuctGas || (!restored && Ducts == null) || map.gasGrid == null
                || gas.Def.storageMode != AtmosphereGasStorageMode.VanillaGasGridBridge
                || gas.Def.backingVanillaGasType != GasType.BlindSmoke || gas.Def.maxDensity != 255f)
                throw new InvalidOperationException("Unsettled receiver or wrong bridge.");
            int owner = map.uniqueID;
            uint before = map.gasGrid.GetDirect(cell);
            Func<float> read = () => ReadGasDensity(gas, cell);
            Action<float> write = value => WriteGasDensity(gas, cell, value);
            Func<double> pay = () => ledger.Pay(owner, cell, species, true, true, gas.Def.maxDensity, read, write);
            int graphGives = Ducts?.GasGiveCarry.Count ?? 0;
            if (restored && (graphGives != 0 || Ducts?.Prepared == true))
                throw new InvalidOperationException("Conflicting restored graph.");
            double due = restored ? ledger.Due(cell, species) : Ducts.GasGiveCarry[species][1];
            if (read() != 255 || due < 1 || !double.IsFinite(due) || (!restored && !ledger.Collect(owner, Ducts, true))
                || ledger.Due(cell, species) != due || pay() != 0 || map.gasGrid.GetDirect(cell) != before)
                throw new InvalidOperationException("Missing saturated receiver or unsettled ownership.");
            write(250);
            uint freed = map.gasGrid.GetDirect(cell);
            if (freed != ((before & 0xffffff00u) | 250u))
                throw new InvalidOperationException("Independent release readback.");
            double paid = pay();
            uint after = map.gasGrid.GetDirect(cell);
            double second = pay();
            uint repeated = map.gasGrid.GetDirect(cell);
            double remaining = ledger.Due(cell, species);
            if (paid != Math.Min(5, Math.Floor(due)) || remaining != due - paid || second != 0
                || after != freed + (uint)paid || repeated != after || (Ducts?.GasGiveCarry.Count ?? 0) != 0
                || HasPendingDuctGas)
                throw new InvalidOperationException("Incorrect original-cell payment.");
            return string.Format(CultureInfo.InvariantCulture, "{0},{1},{2},{3},{4:R},{5:R},{6:R},{7:R},{8},{9}",
                before, freed, after, repeated, due, paid, remaining, second, Ducts?.GasGiveCarry.Count ?? 0,
                HasPendingDuctGas ? 1 : 0);
        }
    }
}
#endif
