#if AO_B10_BOUNDED && AO_B10_STRUCTURE
using System;
using System.Globalization;
using System.Numerics;
using AtmosphereOverhaul.Simulation;

internal static class InteriorMaximumChecks
{
    internal static void Run()
    {
        int lanes = Vector<int>.Count;
        int[] lengths = { 0, Math.Max(1, lanes - 1), lanes, lanes + 1, 2 * lanes - 1, 2 * lanes, 2 * lanes + 1 };
        int[] special =
        {
            0x00000000, unchecked((int)0x80000000), 0x00000001, unchecked((int)0x80000001),
            0x007fffff, unchecked((int)0x807fffff), 0x00800000, unchecked((int)0x80800000),
            0x3f800000, unchecked((int)0xbf800000), 0x7f7fffff, unchecked((int)0xff7fffff)
        };
        uint state = 0x62e2ac39;
        foreach (int length in lengths)
        {
            var values = new float[length];
            for (int i = 0; i < length; i++)
            {
                state = state * 1664525u + 1013904223u;
                int bits = (int)(state & 0x7f7fffffu);
                if ((i & 1) != 0) bits |= unchecked((int)0x80000000);
                values[i] = BitConverter.Int32BitsToSingle(bits);
            }
            for (int i = 0; i < Math.Min(values.Length, special.Length); i++)
                values[i] = BitConverter.Int32BitsToSingle(special[i]);
            if (values.Length > 0) values[0] = BitConverter.Int32BitsToSingle(unchecked((int)0xff7fffff));
            if (values.Length > 1) values[values.Length - 1] = float.MaxValue;

            Compare(values, 0.75d, double.MaxValue, "finite max " + length);
            Compare(values, 3.25d, double.MaxValue, "scaled max " + length);
            Compare(values, 1e80d, double.MaxValue, "large scale " + length);
            Compare(values, 2d, 1d, "pressure limit " + length);
            Compare(values, double.NaN, double.MaxValue, "NaN scale " + length);
            Compare(values, 0d, double.MaxValue, "zero scale " + length);
            Compare(values, double.PositiveInfinity, double.MaxValue, "infinite scale " + length);
            CheckObservedMaximum(values, 0.75d, "observed max " + length);
            CheckObservedMaximum(values, 1e80d, "observed large max " + length);
        }

        CheckFallbackError(0x7fc12345, 0, Math.Max(1, lanes * 2 + 1));
        CheckFallbackError(unchecked((int)0xffc54321), Math.Max(0, lanes / 2), Math.Max(1, lanes * 2 + 1));
        CheckFallbackError(0x7f800001, Math.Max(0, lanes - 1), Math.Max(1, lanes * 2 + 1));
        CheckFallbackError(unchecked((int)0xff800001), Math.Max(0, lanes * 2), Math.Max(lanes * 2 + 1, lanes * 2 + 2));
        CheckFallbackError(0x7f800000, lanes, Math.Max(lanes + 1, lanes * 2 + 1));
        CheckFallbackError(unchecked((int)0xff800000), Math.Max(0, lanes * 2), Math.Max(lanes * 2 + 1, lanes * 2 + 2));
        CheckFirstLimitError(Math.Max(1, lanes * 2 + 1));
        Console.WriteLine("Interior maximum checks passed");
    }

    private static void Compare(float[] values, double scale, double limit, string name)
    {
        const double initial = 3.125d;
        double expected = initial, actual = initial;
        bool scalar = GuardedPortBlock.TryObserveMaximumScalarForComparison(values, scale, limit, ref expected);
        bool bounded = GuardedPortBlock.TryObserveMaximumForComparison(values, scale, limit, ref actual);
        Need(scalar == bounded, name + " decision");
        Need(BitConverter.DoubleToInt64Bits(expected) == BitConverter.DoubleToInt64Bits(actual), name + " maximum");
        double scalarBits = initial;
        bool noVector = GuardedPortBlock.TryObserveMaximumScalarBitsForComparison(values, scale, limit, ref scalarBits);
        Need(scalar == noVector, name + " scalar fallback decision");
        Need(BitConverter.DoubleToInt64Bits(expected) == BitConverter.DoubleToInt64Bits(scalarBits), name + " scalar fallback maximum");
    }

    private static void CheckFallbackError(int bits, int index, int length)
    {
        var values = new float[length];
        Array.Fill(values, 0.25f);
        values[index] = BitConverter.Int32BitsToSingle(bits);
        double scale = 1d, limit = GuardedPortBlock.MaxPa;
        Compare(values, scale, limit, "nonfinite " + index);
        double observed = 5d;
        bool accelerated = GuardedPortBlock.TryObserveMaximumForComparison(values, scale, limit, ref observed);
        Need(!accelerated && observed == 5d, "nonfinite must choose scalar fallback");

        var input = EmptyInput(scale);
        double flow = 0d;
        string actual = Capture(() => GuardedPortBlock.ObserveForComparison(input, values, ref observed, ref flow));
        double pa = Math.Abs((double)values[index]) * scale;
        string expected = "System.InvalidOperationException|GuardedPortBlock: pressure envelope cell=" + index +
            " Pa=" + pa.ToString("R", CultureInfo.InvariantCulture);
        Need(actual == expected, "nonfinite error identity at " + index + ": " + actual);
    }

    private static void CheckFirstLimitError(int length)
    {
        var values = new float[length];
        Array.Fill(values, 0.25f);
        int index = length - 1;
        values[index] = 1500f;
        double observed = 11d;
        Need(!GuardedPortBlock.TryObserveMaximumForComparison(values, 2d, 2000d, ref observed) && observed == 11d,
            "over-limit maximum must choose scalar fallback");
        double flow = 0d;
        string actual = Capture(() => GuardedPortBlock.ObserveForComparison(EmptyInput(2d), values, ref observed, ref flow));
        string expected = "System.InvalidOperationException|GuardedPortBlock: pressure envelope cell=" + index + " Pa=3000";
        Need(actual == expected, "first over-limit error identity: " + actual);
    }

    private static void CheckObservedMaximum(float[] values, double scale, string name)
    {
        var input = EmptyInput(scale);
        input.PressureLimitPa = double.MaxValue;
        double expected = 3.125d, actual = 3.125d, maxQ = 0d;
        for (int i = 0; i < values.Length; i++)
            expected = Math.Max(expected, Math.Abs((double)values[i]) * scale);
        GuardedPortBlock.ObserveForComparison(input, values, ref actual, ref maxQ);
        Need(BitConverter.DoubleToInt64Bits(expected) == BitConverter.DoubleToInt64Bits(actual), name);
    }

    private static GuardedPortBlock.Input EmptyInput(double scale)
        => new GuardedPortBlock.Input
        {
            PaPerUnit = scale,
            FPerQ = 1d,
            Ports = Array.Empty<int>(),
            F0 = Array.Empty<double>(),
            InitialFlow = Array.Empty<double>(),
            Y = new double[0, 0]
        };

    private static string Capture(Action action)
    {
        try { action(); }
        catch (Exception ex) { return ex.GetType().FullName + "|" + ex.Message; }
        throw new InvalidOperationException("Interior maximum checks: expected observation failure");
    }

    private static void Need(bool condition, string message)
    {
        if (!condition) throw new InvalidOperationException("Interior maximum checks: " + message);
    }
}
#endif
