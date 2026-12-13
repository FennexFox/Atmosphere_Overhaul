using System;
using System.Linq;

// Exercise the Legacy mask reconciliation with one door between two air cells.
partial class Mask
{
    const int Width=5, Height=3, Size=Width*Height;
    sealed class Grid<T>
    {
        internal readonly T[] Read=new T[Size], Write=new T[Size], Snapshot=new T[Size];
    }
    readonly Grid<float> Temperature=new Grid<float>(), Moisture=new Grid<float>(), Mist=new Grid<float>(),
        VelocityX=new Grid<float>(), VelocityZ=new Grid<float>();
    readonly Grid<byte> Oxygen=new Grid<byte>();
    readonly float[] ObstacleMask=new float[Size], StoredPressurePa=new float[Size],
        oxygenResidual=new float[Size], localRainfall=new float[Size];
    static float ClampTemperature(float t) => t;
    static class LocalAtmosphereSettings { internal const int DefaultOxygenPercent=21; }
    static class Mathf
    {
        public static int Clamp(int v,int lo,int hi) => Math.Clamp(v,lo,hi);
        public static int RoundToInt(float v) => (int)Math.Round(v);
    }

    internal void Run()
    {
        ObstacleMask[6]=ObstacleMask[7]=ObstacleMask[8]=1;
        Mist.Read[6]=1;
        Mist.Read[7]=4;
        Mist.Read[8]=3;
        float initial=Mist.Read.Sum();
        ObstacleMask[7]=0;
        SetBlockedCellsToAmbient(20);
        float closed=Mist.Read.Sum();
        var old=(float[])ObstacleMask.Clone();
        ObstacleMask[7]=1;
        ReconcileOpenedCells(old);
        if(initial!=8 || closed!=4 || Mist.Read[7]!=2 || Mist.Read.Sum()!=6 ||
            Mist.Write[7]!=2 || Mist.Snapshot[7]!=2 || Mist.Read[6]!=1 || Mist.Read[8]!=3)
            throw new Exception("mask storage witness");
        Console.WriteLine($"equal-cell mist sum {initial} closed {closed} reopened {Mist.Read.Sum()}");
    }
}
