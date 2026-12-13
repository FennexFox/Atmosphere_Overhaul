using System;
using System.Collections.Generic;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // Read actual native arrays; never rebuild a second coupled basis.
        private RestrictedAtmosphericSupport.Decision[] ClassifyAtmosphericSupports(FrozenPressureSession s, CoupledCoarseSystem system)
        {
            if (system == null) throw new InvalidOperationException("Missing frozen coupled operator.");
            return ClassifyAtmosphericSupports(s.SupportPhysicalX, s.SupportPhysicalZ, system);
        }

        private RestrictedAtmosphericSupport.Decision[] ClassifyAtmosphericSupports(
            float[] physicalX, float[] physicalZ, CoupledCoarseSystem system, RestrictedAtmosphericSupport.Scratch scratch = null)
        {
            var net = Ducts;
            if (net == null || !net.Prepared)
                throw new InvalidOperationException("Missing prepared coupled operator.");
            var ports = new List<int>();
            foreach (var grille in net.Grilles) ports.Add(grille.Port); // Includes closed grilles.
            var nozzles = new List<int>();
            foreach (var pump in nozzlePumps)
            {
                nozzles.Add(pump.Inlet); nozzles.Add(pump.Outlet);
                if (pump.InletCells != null) nozzles.AddRange(pump.InletCells);
            }
            // Check that the native basis map really describes its actual groups.
            var basis = RestrictedAtmosphericSupport.Scratch.ResetBasis(Size, scratch);
            // A null system is permitted only at the actual coarse dispatch's
            // explicit skip; no coupled basis will be applied at this boundary.
            if (system != null)
            {
                for (int g = 0; g < system.Groups.Length; g++)
                    foreach (int c in system.Groups[g].Cells)
                    {
                        if ((uint)c >= (uint)Size || basis[c] >= 0)
                            throw new InvalidOperationException("Invalid native coupled group.");
                        basis[c] = g;
                    }
                if (system.GroupOf == null || system.GroupOf.Length != Size)
                    throw new InvalidOperationException("Missing native coupled group map.");
                for (int i = 0; i < Size; i++)
                    if (basis[i] != system.GroupOf[i])
                        throw new InvalidOperationException("Native coupled group map mismatch.");
            }
            return RestrictedAtmosphericSupport.Classify(Width, Height,
                ObstacleMask, RoofMask, compAlpha, compBeta, compPn, compRhs, Pressure.Read,
                FaceOpenX, FaceOpenZ, physicalX, physicalZ, chokeBaseX, chokeBaseZ,
                enclosureOf, enclosureCells, enclosureStart, enclosureCount,
                aggregateOf, aggregateCells, aggregateStart, aggregateCount, ports, nozzles, basis, scratch);
        }

        private void FrozenWriteAtmosphericSupport(StringBuilder b, FrozenPressureSession s, CoupledCoarseSystem system)
        {
            var decisions = ClassifyAtmosphericSupports(s, system);
            // Report all decisions; keep full cell/aggregate lists only for the
            // two declared fixture enclosures. No unsupported region becomes PASS.
            int isolated = enclosureOf[s.Cells[0]], duct = enclosureOf[s.DuctCells[0]];
            if (isolated <= 0 || duct <= 0 || isolated == duct ||
                !decisions[isolated-1].Eligible || decisions[duct-1].Eligible)
                throw new InvalidOperationException("Unexpected fixture support classification.");
            var selected = decisions[isolated-1].Cells;
            if (selected.Length != s.Cells.Length)
                throw new InvalidOperationException("Isolated support count mismatch.");
            for (int i = 0; i < selected.Length; i++)
                if (selected[i] != s.Cells[i]) throw new InvalidOperationException("Isolated support membership mismatch.");
            b.Append(",\"supportAudit\":{\"isolatedEnclosure\":").Append(isolated)
                .Append(",\"ductEnclosure\":").Append(duct).Append(",\"decisions\":[");
            for (int j = 0; j < decisions.Length; j++)
            {
                if (j > 0) b.Append(',');
                var d = decisions[j];
                b.Append("{\"enclosure\":").Append(d.Enclosure).Append(",\"reason\":");
                MatrixTraceString(b, d.Reason);
                if (d.Enclosure == isolated)
                {
                    b.Append(",\"cells\":"); MatrixTraceArray(b, d.Cells.Length, k => d.Cells[k]);
                    b.Append(",\"aggregates\":[");
                    for (int g = 0; g < d.Aggregates.Length; g++)
                    {
                        if (g > 0) b.Append(',');
                        var cells = d.Aggregates[g];
                        MatrixTraceArray(b, cells.Length, k => cells[k]);
                    }
                    b.Append(']');
                }
                b.Append('}');
            }
            b.Append("]}");
        }
    }
}
