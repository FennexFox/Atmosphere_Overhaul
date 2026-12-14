using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;

// Standalone component check for the authenticated B06 transcript only.
// Each process owns one engine. The seventh update is a disposable probe.
internal static class ChokeOracle
{
    internal static int Run(string assembly, string game, bool effects = false, string immediateFixture = null,
        bool checkpoint = false)
    {
        AppDomain.CurrentDomain.AssemblyResolve += (_, request) => {
            var path = Path.Combine(game, new AssemblyName(request.Name).Name + ".dll");
            if (effects && new AssemblyName(request.Name).Name == "0Harmony")
                path = Environment.GetEnvironmentVariable("AO_TEST_HARMONY");
            return File.Exists(path) ? Assembly.LoadFrom(path) : null;
        };
        var type = Assembly.LoadFrom(assembly).GetType("AtmosphereOverhaul.Simulation.LocalAtmosphereEngine", true);
        const BindingFlags flags = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static;
        static object Get(object obj, string key) => obj.GetType().GetField(key, flags)?.GetValue(obj)
            ?? obj.GetType().GetProperty(key, flags).GetValue(obj);
        using var input = new BinaryReader(Console.OpenStandardInput());
        int width = input.ReadInt32(), height = input.ReadInt32();
        int n = checked(width * height);
        if (width < 3 || height < 3 || n > 131072) throw new InvalidDataException("Oracle dimensions");
        var engine = Activator.CreateInstance(type, width, height);
        void Set(string key, object value) => type.GetField(key, flags).SetValue(engine, value);
        object Call(string method, params object[] values) => (type.GetMethod(method, flags) ?? throw new MissingMethodException(method)).Invoke(engine, values);
        byte[] Read(int count) { var bytes = new byte[count]; input.BaseStream.ReadExactly(bytes); return bytes; }
        float[] Field() => MemoryMarshal.Cast<byte,float>(Read(4*n)).ToArray();
        Set("enclosureStamp", input.ReadInt32());
        Set("AmbientSurfacePressurePa", input.ReadSingle());
        if ((float)Get(engine, "OpeningDischargeCoefficient") != input.ReadSingle())
            throw new InvalidDataException("Discharge coefficient mismatch");
        float h = input.ReadSingle(), dt = input.ReadSingle(), pa = input.ReadSingle(), k = input.ReadSingle();
        foreach (string key in new[]{"ObstacleMask","RoofMask","FaceOpenX","FaceOpenZ"})
            Field().CopyTo((float[])Get(engine, key), 0);
        var beta = Field();
        var rhs = Field();
        foreach (string key in new[]{"VelocityX","VelocityZ","Temperature"})
            Field().CopyTo((float[])Get(Get(engine, key), "Read"), 0);
        Set("enclosureOf", MemoryMarshal.Cast<byte,int>(Read(4*n)).ToArray());
        Set("enclosureHole", Read(n).Select(v => v != 0).ToArray());
        Call("BeginChoke");
        Call("ApplySkyChoke", beta);
        if (effects)
        {
            // Detached continuation of one passive snapshot. No live dispatch, queue or commit.
            var ports = new[] {input.ReadInt32(), input.ReadInt32()};
            double scale = input.ReadDouble(), fq = input.ReadDouble();
            var y = Enumerable.Range(0,4).Select(_ => input.ReadDouble()).ToArray();
            var pn = Field();
            var p = Field();
            var enc = (int[])Get(engine,"enclosureOf");
            var holes = (bool[])Get(engine,"enclosureHole");
            Set("enclosureOf", null);
            Set("enclosureHole", null);
            Call("EnsureEnclosures");
            if (!enc.SequenceEqual((int[])Get(engine,"enclosureOf")) ||
                !holes.SequenceEqual((bool[])Get(engine,"enclosureHole")))
                throw new InvalidDataException("Enclosure rebuild");
            Call("EnsureChokeCandidates");
            foreach (string key in new[]{"FaceOpenX","FaceOpenZ","beta","chokeX","chokeZ","chokeSky"})
                Field().CopyTo(key=="beta" ? beta : (float[])Get(engine,key), 0);
            Set("chokeAny", new[]{"chokeX","chokeZ","chokeSky"}.Any(key=>((float[])Get(engine,key)).Any(v=>v<1)));
            var native=input.ReadBoolean() ? new[]{Field(),Field(),Field(),Field()} : null;
            if (input.BaseStream.ReadByte()!=-1 || ports[1]-ports[0]!=7 || ports[0]/width!=ports[1]/width ||
                scale!=12 || dt!=.2f || h!=1f) throw new InvalidDataException("B06 passive snapshot");
            float[] Values(string key) => (float[])Get(Get(engine,key),"Read");
            var stored = (float[])Call("EnsureStoredPressure");
            Set("compressibleActive", true);
            for (int i=0;i<n;i++) stored[i]=pn[i]*pa;
            var settingsType = type.Assembly.GetType("AtmosphereOverhaul.Simulation.LocalAtmosphereSettings",true);
            var settings = settingsType.GetMethod("Clone",flags).Invoke(settingsType.GetField("Default",flags).GetValue(null),null);
            settingsType.GetProperty("TimeStep").SetValue(settings,dt);
            settingsType.GetProperty("PressureAccelerationScale").SetValue(settings,2f);
            settingsType.GetProperty("MaxWindSpeed").SetValue(settings,120f);
            settingsType.GetProperty("CompressibleAdiabaticFactor").SetValue(settings,1f);
            var network = type.Assembly.GetType("AtmosphereOverhaul.Simulation.DuctNetwork",true);
            var grille = network.GetNestedType("GrilleSpec");
            var specs = Array.CreateInstance(grille,2);
            for(int g=0;g<2;g++)
            {
                var spec=Activator.CreateInstance(grille);
                grille.GetField("Floor").SetValue(spec,true);
                grille.GetField("Port").SetValue(spec,ports[g]);
                grille.GetField("Duct").SetValue(spec,ports[g]);
                specs.SetValue(spec,g);
            }
            var net=Activator.CreateInstance(network,width,height,Enumerable.Range(ports[0],8).ToArray(),
                specs,Array.CreateInstance(network.GetNestedType("FanSpec"),0),null,null);
            object Net(string method,params object[] args) => (network.GetMethod(method,flags) ?? throw new MissingMethodException(method)).Invoke(net,args);
            Array.Fill((double[])Get(net,"NodePressureAbs"), (double)(float)Get(engine,"AmbientSurfacePressurePa"));
            if (!(bool)Call("PrepareDuctsCore",net,settings) || (int)Get(net,"KeyCount")!=1 ||
                (int)Get(net,"ChainCount")!=0 || !y.SequenceEqual((double[])Get(net,"Ys")) ||
                ((double[])Get(net,"F0s")).Any(v=>v!=0) || (double)Get(net,"FPerQ")!=fq)
                throw new InvalidDataException("Prepared passive response "+string.Join(",",(double[])Get(net,"Ys")));
            var flows=new double[2];
            Net("EvaluateFlows",p,flows,null);
            Net("Record",flows,ports.Select(c=>(double)p[c]).ToArray());
            Call("RecordChokedJets",p,beta,h,dt,pa,k);
            p.CopyTo(Values("Pressure"),0);
            var mask=(float[])Get(engine,"ObstacleMask");
            var fx=(float[])Get(engine,"FaceOpenX");
            var fz=(float[])Get(engine,"FaceOpenZ");
            var vx=Values("VelocityX");
            var vz=Values("VelocityZ");
            // Scalar Project gradient, followed by the compiled wall correction.
            float Gradient(int i,int step,float[] face)
            {
                float r=face[i], l=face[i-step];
                return r+l>0 ? ((p[i+step]-p[i])*r+(p[i]-p[i-step])*l)/(r+l) : 0;
            }
            for(int z=1;z<height-1;z++)
            for(int x=1;x<width-1;x++)
            {
                int i=z*width+x;
                vx[i]=(vx[i]-2*Gradient(i,1,fx))*mask[i];
                vz[i]=(vz[i]-2*Gradient(i,width,fz))*mask[i];
            }
            Call("CancelWallNormalOneSidedGradient",2f);
            Call("StoreCompressiblePressure",2f,settings);
            Call("EndChoke");
            // MapObstacleMaskBuilder.ComputeDampingScale for bare floor.
            Array.Fill((float[])Get(engine,"DampingMask"),.001f);
            Call("DampVelocity",1-MathF.Pow(.5f,dt));
            Call("ClampVelocityMagnitude",120f);
            var beforeX=(float[])vx.Clone();
            var beforeZ=(float[])vz.Clone();
            Call("ImprintChokedJets",120f);
            var changed=Enumerable.Range(0,n).Where(i=>vx[i]!=beforeX[i] || vz[i]!=beforeZ[i]).ToArray();
            var temp=Values("Temperature");
            var beforeT=(float[])temp.Clone();
            var inletT=(double)beforeT[ports[0]];
            var nodeT=((double[])Get(net,"NodeT"))[0];
            int substeps=(int)Call("FinishDucts",net,settings,null);
            var q=(double[])Get(net,"GrilleQ");
            if(substeps<1 || !q.SequenceEqual(flows.Select(v=>v/fq))) throw new InvalidDataException("Finish flow");
            var cells=Enumerable.Range(0,n).Where(i=>temp[i]!=beforeT[i]).ToArray();
            var outlet=((double[][])Get(engine,"ductOut"))[0];
            var face=5842;
            if (enc[face]<=0 || enc[face]!=enc[face+1] || fx[face]!=1 ||
                ports.Any(c=>enc[c]==enc[face])) throw new InvalidDataException("Face topology");
            var room=Enumerable.Range(0,n).Where(i=>enc[i]==enc[face]).ToArray();
            float Speed(float[] x,float[] z,int i)=>MathF.Sqrt(x[i]*x[i]+z[i]*z[i]);
            var finalX=(float[])vx.Clone();
            var finalZ=(float[])vz.Clone();
            var finalT=(float[])temp.Clone();
            object control=null;
            if (native!=null)
            {
                if (room.Any(i=>stored[i]!=native[0][i] || finalX[i]!=native[1][i] || finalZ[i]!=native[2][i]))
                    throw new InvalidDataException("Native corridor pressure or axial jet mismatch");
                control=new {
                    pressureMaxError=room.Max(i=>Math.Abs(stored[i]-native[0][i])),
                    windMaxError=room.Max(i=>MathF.Max(Math.Abs(finalX[i]-native[1][i]),Math.Abs(finalZ[i]-native[2][i]))),
                    temperatureMaxError=room.Max(i=>Math.Abs(finalT[i]-native[3][i])),
                    observedFaceT=new[]{native[3][face],native[3][face+1]}
                };
            }
            // Matched local continuation. Hold the scalar input and pressure fixed
            // and isolate the effect of the imprint from pressure storage.
            var seedT=native==null ? finalT : native[3];
            (float[] T, float Peak, float Trace, float Advected) Next(float[] x,float[] z)
            {
                x.CopyTo(Values("VelocityX"),0);
                z.CopyTo(Values("VelocityZ"),0);
                seedT.CopyTo(Values("Temperature"),0);
                Call("DiffuseVelocity",1-MathF.Pow(.9f,dt));
                Call("AdvectVelocity",dt,0f,0f,0f);
                var u=Values("VelocityX");
                var v=Values("VelocityZ");
                float peak=room.Max(i=>Speed(u,v,i));
                Call("BeginScalarConservation");
                Call("LimitScalarTraceToWalls",dt);
                float trace=room.Max(i=>Speed(u,v,i))*dt;
                Call("AdvectScalar",Get(engine,"Temperature"),dt);
                Call("RestoreWindAfterScalarTransport");
                var advectedT=Values("Temperature");
                float advected=room.Max(i=>Math.Abs(advectedT[i]-seedT[i]));
                Call("EndScalarConservation",settings);
                return ((float[])Values("Temperature").Clone(),peak,trace,advected);
            }
            var next=Next(finalX,finalZ);
            var without=Next(beforeX,beforeZ);
            var imprintDelta=room.Select(i=>Math.Abs(next.T[i]-without.T[i])).ToArray();
            if (changed.Length==0 && imprintDelta.Any(d=>d!=0))
                throw new InvalidDataException("No-imprint control changed temperature");
            var result=new {
                q, substeps, control, inletT, nodeT, volume=q.Select(v=>v*dt), outlet, jetSpeed=Get(engine,"jetSpeed"),
                changedWind=changed.Length, roomSize=room.Length, beforeMax=room.Max(i=>Speed(beforeX,beforeZ,i)),
                finalMax=room.Max(i=>Speed(finalX,finalZ,i)), faceX=new[]{finalX[face],finalX[face+1]},
                faceTemperature=new[]{finalT[face],finalT[face+1]}, next.Peak, next.Trace, next.Advected,
                nextMaxDelta=room.Max(i=>Math.Abs(next.T[i]-seedT[i])),
                imprintMaxDelta=imprintDelta.Max(), imprintMeanAbs=imprintDelta.Average(),
                imprintCells=imprintDelta.Count(d=>d!=0), withoutPeak=without.Peak,
                changedTemperature=cells.Length, roomTemperatureWrites=cells.Intersect(room).Count(),
                maxDuctTemperatureDelta=cells.Select(i=>Math.Abs(finalT[i]-beforeT[i])).DefaultIfEmpty().Max(),
                acceptedTemperatureContent=cells.Sum(i=>(double)Call("DuctCellAmount",i)*(finalT[i]-beforeT[i]))
            };
            Console.WriteLine(System.Text.Json.JsonSerializer.Serialize(result));
            return 0;
        }
        void CheckUpdate(int i,float[] candidate)
        {
            var expected=Field();
            if(candidate!=null && !MemoryMarshal.AsBytes(candidate.AsSpan()).SequenceEqual(MemoryMarshal.AsBytes(expected.AsSpan())))
                throw new InvalidDataException($"Immediate pressure at {i}");
            float delta = (float)Call("UpdateChoke", candidate ?? expected, rhs, beta, h, dt, pa, k);
            if (delta != input.ReadSingle()) throw new InvalidDataException($"Change at {i}");
            foreach (string key in new[]{"FaceOpenX","FaceOpenZ","beta","rhs","chokeX","chokeZ","chokeSky"})
            {
                var actual = key == "beta" ? beta : key == "rhs" ? rhs : (float[])Get(engine, key);
                if (!MemoryMarshal.AsBytes(actual.AsSpan()).SequenceEqual(Read(n*4)))
                    throw new InvalidDataException($"{key} at {i}");
            }
        }
        if(immediateFixture==null)
        {
            if (checkpoint) CheckUpdate(-1,null);
            for(int i=0;i<7;i++) CheckUpdate(i,null);
        }
        else
        {
            bool resumed=input.ReadBoolean();
            if(resumed) CheckUpdate(-1,null);
            int calls=0;
            var result=CostReplay.RunImmediate(immediateFixture,u=>{
                var x=(float[])Get(engine,"FaceOpenX");
                var z=(float[])Get(engine,"FaceOpenZ");
                if(!x.SequenceEqual(u.X) || !z.SequenceEqual(u.Z) || !rhs.SequenceEqual(u.Rhs) ||
                    !beta.SequenceEqual(u.Beta) || u.CompletedSweeps!=1+calls || u.IsFinal!=(calls==5))
                    throw new InvalidDataException("Immediate engine boundary mismatch");
                CheckUpdate(calls++,u.CopyPressure());
                x.CopyTo(u.X,0);
                z.CopyTo(u.Z,0);
                rhs.CopyTo(u.Rhs,0);
                beta.CopyTo(u.Beta,0);
            });
            if(calls!=6 || (resumed ? result.FinalEpoch<=1 : result.FinalEpoch!=1) || result.Final.Sweeps!=7 || result.KrylovSteps!=36)
                throw new InvalidDataException("Immediate engine work mismatch");
            CheckUpdate(6,result.Final.Pressure);
        }
        if (input.BaseStream.ReadByte() != -1) throw new InvalidDataException("Trailing oracle data");
        return 0;
    }
}
