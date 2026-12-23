// Stand-ins for the game types and the Burst entry points that the linked engine
// sources name. Every Burst call reports "not handled", so the managed loops run.
using System;
namespace UnityEngine {
 public struct Vector2 { public float x,y; public Vector2(float a,float b){x=a;y=b;} public float magnitude=>MathF.Sqrt(x*x+y*y); public float sqrMagnitude=>x*x+y*y; public static Vector2 zero=>new Vector2(0,0); public Vector2 normalized{get{float m=magnitude;return m>1e-5f?new Vector2(x/m,y/m):zero;}}
  public static Vector2 operator+(Vector2 a,Vector2 b)=>new Vector2(a.x+b.x,a.y+b.y); public static Vector2 operator-(Vector2 a,Vector2 b)=>new Vector2(a.x-b.x,a.y-b.y); public static Vector2 operator*(Vector2 a,float f)=>new Vector2(a.x*f,a.y*f); public static Vector2 operator*(float f,Vector2 a)=>a*f; public static Vector2 operator/(Vector2 a,float f)=>new Vector2(a.x/f,a.y/f); public static bool operator==(Vector2 a,Vector2 b)=>(a-b).sqrMagnitude<9.99999944E-11f; public static bool operator!=(Vector2 a,Vector2 b)=>!(a==b); public override bool Equals(object o)=>o is Vector2 v&&v==this; public override int GetHashCode()=>0; public static float Dot(Vector2 a,Vector2 b)=>a.x*b.x+a.y*b.y; }
 public static class Mathf { public const float PI=MathF.PI, Deg2Rad=PI/180f, Epsilon=1.401298E-45f;
  public static float Max(float a,float b)=>a>b?a:b; public static int Max(int a,int b)=>a>b?a:b; public static float Min(float a,float b)=>a<b?a:b; public static int Min(int a,int b)=>a<b?a:b;
  public static float Max(params float[] v){float m=v[0];foreach(var x in v)m=Max(m,x);return m;} public static float Min(params float[] v){float m=v[0];foreach(var x in v)m=Min(m,x);return m;}
  public static float Clamp(float v,float a,float b)=>v<a?a:v>b?b:v; public static int Clamp(int v,int a,int b)=>v<a?a:v>b?b:v; public static float Clamp01(float v)=>Clamp(v,0,1);
  public static float Abs(float v)=>MathF.Abs(v); public static int Abs(int v)=>Math.Abs(v); public static float Sqrt(float v)=>MathF.Sqrt(v); public static float Pow(float a,float b)=>MathF.Pow(a,b); public static float Exp(float v)=>MathF.Exp(v); public static float Log(float v)=>MathF.Log(v); public static float Cos(float v)=>MathF.Cos(v); public static float Sin(float v)=>MathF.Sin(v); public static float Atan2(float a,float b)=>MathF.Atan2(a,b); public static float Tanh(float v)=>MathF.Tanh(v);
  public static float Sign(float v)=>v>=0?1:-1; public static float Lerp(float a,float b,float t)=>a+(b-a)*Clamp01(t); public static float InverseLerp(float a,float b,float v)=>a==b?0:Clamp01((v-a)/(b-a)); public static float SmoothStep(float a,float b,float t){t=Clamp01(t);t=t*t*(3-2*t);return a+(b-a)*t;}
  public static int RoundToInt(float v)=>(int)MathF.Round(v); public static int FloorToInt(float v)=>(int)MathF.Floor(v); public static int CeilToInt(float v)=>(int)MathF.Ceiling(v); public static float Floor(float v)=>MathF.Floor(v); public static float Round(float v)=>MathF.Round(v); public static float Repeat(float t,float l)=>Clamp(t-MathF.Floor(t/l)*l,0,l); }
}
namespace Verse { public static class Log { public static void Warning(string s)=>Console.WriteLine("W "+s); public static void Error(string s)=>Console.WriteLine("E "+s); public static void Message(string s){} } }
namespace AtmosphereOverhaul.Debugging { class X{} }
namespace AtmosphereOverhaul.RimWorld { public static class AtmosphereColorUtility { public const float StandardPressurePascals=100000f, SolverPressureToPascals=1000f, StandardUpperAirPressurePascals=50000f, UpperAirSolverPressureToPascals=400f; public static float CurrentSolverPressureToPascals()=>1000f; public static float PressurePascalsFromSolver(float s)=>System.Math.Max(0f,100000f+s*1000f); } }
namespace AtmosphereOverhaul.Simulation { public static class GroundMaterialTable { public const float DefaultGroundAlbedo=0.20f, DefaultGroundThermalRate=0.45f, NoLowerBound=-1e9f, NoUpperBound=1e9f; } }
namespace Verse { public class ModContentPack { public string RootDir; } }
namespace AtmosphereOverhaul { public static class AtmosphereOverhaulSettings { public static int ClampToAllowed(int v)=>v; } }
namespace AtmosphereOverhaul.Simulation.Global { class X{} } namespace AtmosphereOverhaul.Settings{class X{}}
namespace AtmosphereOverhaul.Simulation { public sealed partial class LocalAtmosphereEngine { public bool BurstEnabled{get;set;}=false;
private unsafe bool TryBurstGroundEnergy(float[] obstacle, float[] roofMask, float[] groundT, float[] groundA, float[] groundK, float[] groundMin, float[] groundMax, float[] roofA, float[] roofK, float[] canopy, float[] airT, float[] transp, float[] tempDeltas, float[] moistureDeltas, float sunPowerEffective, bool doEvap, LocalAtmosphereSettings s, int start, int end) => false;
private unsafe bool TryBurstPassiveAdvection(float[] velocityX, float[] velocityZ, float[] source, float[] target, float dt, int start, int end) => false;
private unsafe bool TryBurstPassiveDiffusion(float[] readBuffer, float[] writeBuffer, float clampedDiffusion, int start, int end) => false;
private unsafe bool TryBurstVelocityAdvection(float[] sourceX, float[] sourceZ, float[] targetX, float[] targetZ, float dt, float ambientWindEast, float ambientWindNorth, float ambientNudgeFraction, int start, int end) => false;
private unsafe bool TryBurstScalarAdvection(float[] velocityX, float[] velocityZ, float[] source, float[] target, float dt, int start, int end) => false;
private unsafe bool TryBurstOxygenAdvection(float[] velocityX, float[] velocityZ, byte[] source, byte[] target, byte ambient, float relaxation, float dt, int start, int end) => false;
private unsafe bool TryBurstOxygenDiffusion(byte[] source, byte[] target, float[] res, float[] resOut, float rate, int start, int end) => false;
private unsafe bool TryBurstDivergence(int start, int end) => false;
private unsafe bool TryBurstJacobi(int start, int end) => false;
private unsafe bool TryBurstPressureGradient(float acceleration, int start, int end) => false;
private unsafe bool TryBurstVelocityDiffusion(float[] sourceX, float[] sourceZ, float[] targetX, float[] targetZ, float clampedDiffusion, int start, int end) => false;
private unsafe bool TryBurstScalarDiffusion(float clampedDiffusion, AtmosphereField field, int start, int end) => false;
private unsafe bool TryBurstThermodynamics(LocalAtmosphereSettings settings, int start, int end) => false;
private unsafe bool TryBurstCoriolis(float[] vx, float[] vz, float[] mask, float cosA, float sinA, int start, int end) => false;
private unsafe bool TryBurstDamping(float damping, int start, int end) => false;
private unsafe bool TryBurstWindClamp(float maxWindSpeed, float maxWindSpeedSquared, int start, int end) => false;
private unsafe bool TryBurstResidueDiffusion(float[] read, float[] write, float rate, int start, int end) => false;
private unsafe bool TryBurstCompressibleSetup(float[] vx, float[] vz, float[] alpha, float[] beta, float[] pn, float[] rhs, float[] stored, float alphaBase, float sky, float toSolver, float h, int start, int end) => false;
private unsafe bool TryBurstCompressibleSweep(float[] read, float[] write, float[] alpha, float[] beta, float[] pn, float[] rhs, int start, int end) => false;
private unsafe bool TryBurstCompressibleSor(float[] p, float[] alpha, float[] beta, float[] pn, float[] rhs, float[] omegaMap, float[] rowDelta, int color, int start, int end) => false;
private unsafe bool TryBurstCompressiblePackedSor(float[] p, float[] rec, int color, int start, int end) => false;
} }
namespace AtmosphereOverhaul.Simulation.Burst { static class BurstBackend { public static bool Enabled=false, Available=false; } }
