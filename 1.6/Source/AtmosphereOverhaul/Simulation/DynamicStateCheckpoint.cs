using System;
using System.Collections.Generic;

namespace AtmosphereOverhaul.Simulation
{
    // Snapshot the named mutation set, including array identity and exact
    // represented floating point bits. No automatic commit, no full-tick claim.
    internal sealed class DynamicStateCheckpoint
    {
        private readonly List<Action> restore = new List<Action>();
        private readonly List<Func<bool>> same = new List<Func<bool>>();
        internal static bool Equal<T>(T[] a,T[] b)
        {
            if(a==null||b==null)return a==b;
            if(a.Length!=b.Length)return false;
            for(int i=0;i<a.Length;i++)
            {
                if(typeof(T)==typeof(float))
                { if(BitConverter.SingleToInt32Bits((float)(object)a[i])!=BitConverter.SingleToInt32Bits((float)(object)b[i]))return false; }
                else if(typeof(T)==typeof(double))
                { if(BitConverter.DoubleToInt64Bits((double)(object)a[i])!=BitConverter.DoubleToInt64Bits((double)(object)b[i]))return false; }
                else if(!EqualityComparer<T>.Default.Equals(a[i],b[i]))return false;
            }
            return true;
        }
        internal void ArraySlot<T>(Func<T[]> get,Action<T[]> set=null)
        {
            var original=get();var copy=original==null?null:(T[])original.Clone();
            restore.Add(()=>{
                if(set!=null)set(original);
                if(!ReferenceEquals(get(),original))throw new InvalidOperationException("Dynamic checkpoint: array identity changed");
                if(original!=null)Array.Copy(copy,original,copy.Length);
            });
            same.Add(()=>ReferenceEquals(get(),original)&&Equal(get(),copy));
        }
        internal void Scalar<T>(Func<T> get,Action<T> set)
        {
            T old=get();restore.Add(()=>set(old));same.Add(()=>EqualityComparer<T>.Default.Equals(get(),old));
        }
        internal bool Matches()
        { foreach(var check in same)if(!check())return false;return true; }
        internal void Restore()
        {
            var errors=new List<Exception>();
            for(int i=restore.Count-1;i>=0;i--)try{restore[i]();}catch(Exception e){errors.Add(e);}
            if(!Matches())errors.Add(new InvalidOperationException("Dynamic checkpoint: restoration mismatch"));
            if(errors.Count!=0)throw new AggregateException("Dynamic checkpoint: rollback failed",errors);
        }
    }
}
