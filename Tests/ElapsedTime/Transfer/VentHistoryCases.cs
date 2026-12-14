using System;
using AtmosphereOverhaul.Simulation;

partial class Mask
{
    internal void CheckVentHistory()
    {
        const string original = "R2|AQ==|AQ==|AQ==";
        var history = new RecoveryVentHistory();
        history.Open.Add((12, 7, true, 2.5f, .5f, 1f));
        history.Record(15, 12, 12, 7, true, 0f);
        history.Record(16, 12, 12, 7, true, 2.5f); // Same unsealed boundary: only latest value remains.
        history.Record(17, 15, 12, 7, true, .75f);
        history.Record(17, 16, 12, 7, true, 1.25f); // Same command tick, later observed boundary.
        if (history.Changes.Count != 3 || history.Changes[0].Tick != 16 ||
            history.Changes[0].Limit != 2.5f || history.Changes[1].After != 15 ||
            history.Changes[2].Tick != 17 || history.Changes[2].After != 16)
            throw new Exception("vent edit coalescing and boundary ordering");

        string wrapped = history.Wrap(original, 20, 20, 10, 17);
        string restoredInterval = wrapped;
        var restored = RecoveryVentHistory.Unwrap(ref restoredInterval, 20, 20);
        if (restoredInterval != original || restored.Open.Count != 1 || restored.Changes.Count != 3 ||
            restored.Open[0].Left != .5f || restored.Open[0].Right != 1f ||
            restored.Changes[0].Limit != 2.5f || restored.Changes[1].After != 15 ||
            restored.Changes[2].After != 16)
            throw new Exception("vent history roundtrip");

        void Refuse(int start, int end, params int[] ends)
        {
            try { restored.CheckTimeline(start, end, ends); }
            catch (System.IO.InvalidDataException) { return; }
            throw new Exception("unmatched vent timeline accepted");
        }
        Refuse(9, 17, 12, 15, 16, 17);
        Refuse(10, 18, 12, 15, 16, 17, 18);
        Refuse(10, 17, 11, 15, 16, 17);
        Refuse(10, 17, 12, 15, 16, 17); // issued too late for the recorded cut
        var empty = new RecoveryVentHistory();
        if (empty.Wrap(original, 20, 20, 10, 17) != original)
            throw new Exception("empty history must preserve R2 exactly");
        string passThrough = original;
        var noHistory = RecoveryVentHistory.Unwrap(ref passThrough, 20, 20);
        if (passThrough != original || noHistory.Open.Count != 0 || noHistory.Changes.Count != 0)
            throw new Exception("valid R2 pass-through");

        string bindingFailure = wrapped.Substring(0, wrapped.Length - 1) +
            (wrapped[wrapped.Length - 1] == '0' ? "1" : "0");
        string beforeFailure = bindingFailure;
        bool bindingRejected = false;
        try { RecoveryVentHistory.Unwrap(ref bindingFailure, 20, 20); }
        catch (System.IO.InvalidDataException) { bindingRejected = true; }
        if (!bindingRejected || bindingFailure != beforeFailure)
            throw new Exception("bad R2 binding must fail closed without stripping wrapper");

        string payloadFailure = wrapped.Substring(0, 5) +
            (wrapped[5] == 'A' ? "B" : "A") + wrapped.Substring(6);
        string beforePayloadFailure = payloadFailure;
        bool payloadRejected = false;
        try { RecoveryVentHistory.Unwrap(ref payloadFailure, 20, 20); }
        catch (System.IO.InvalidDataException) { payloadRejected = true; }
        if (!payloadRejected || payloadFailure != beforePayloadFailure)
            throw new Exception("bad payload digest must fail closed");

        var invalid = new RecoveryVentHistory();
        invalid.Open.Add((12, 20, true, 2.5f, .5f, 1f));
        bool rejected = false;
        try { invalid.Wrap(original, 20, 20, 10, 17); }
        catch (System.IO.InvalidDataException) { rejected = true; }
        if (!rejected) throw new Exception("out-of-range saved vent cell accepted");

        bool duplicateCellRejected = false;
        try { history.Record(18, 17, 13, 7, true, 1f); }
        catch (System.IO.InvalidDataException) { duplicateCellRejected = true; }
        if (!duplicateCellRejected) throw new Exception("multiple vent IDs claimed one cell");
    }
}
