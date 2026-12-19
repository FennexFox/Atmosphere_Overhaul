using System;
using System.Linq;
using AtmosphereOverhaul.Simulation;
using Response = AtmosphereOverhaul.Simulation.DuctPreparationIdentity.Response;
using Input = AtmosphereOverhaul.Simulation.GuardedPortBlock.Input;

internal static partial class Cases
{
#if RW17
    // A roof cowl at cell 46 shares its node with floor grille 46 in the first
    // network. The second network has no cowl and must stay in balance.
    private static void GeneralRoofCowlResponse()
    {
        const int w=20,h=10,size=w*h;
        const float ambient=101325f;
        var ports=new[]{43,46,49,83,86,89};
        var nodes=Enumerable.Range(43,7).Concat(Enumerable.Range(83,7)).ToArray();
        int[][] groups={new[]{43,63,83},new[]{46,66,86},new[]{49,69,89}};
        var active=groups.SelectMany(g=>g).OrderBy(c=>c).ToArray();
        // Name, duct air C, outdoor C, wind head Pa, cowl open, own grille
        // opening, fan cell (0 for none), expected outdoor flow sign (positive
        // enters the duct).
        foreach(var (name,inside,outside,head,open,grille,fan,sign) in new[]{
            ("warm duct exhausts",60f,0f,0f,true,.35f,0,-1),
            ("cold duct takes in air",0f,40f,0f,true,.35f,0,1),
            ("wind draws air out",20f,20f,30f,true,.35f,0,-1),
            ("own grille shut",60f,0f,0f,true,0f,0,-1),
            ("no roof",60f,0f,30f,false,.35f,0,0),
            ("fan blows toward the cowl",20f,20f,0f,true,.35f,44,-1),
            ("fan pulls from the cowl",20f,20f,0f,true,.35f,48,1),
            ("fan in the other network",60f,0f,0f,true,.35f,88,-1)})
        {
            var net=new DuctNetwork(w,h,nodes,ports.Select(c=>new DuctNetwork.GrilleSpec{Id=c,Port=c,Duct=c,Floor=true}).ToArray(),
                fan==0?new DuctNetwork.FanSpec[0]:new[]{new DuctNetwork.FanSpec{Id=101,Cell=fan,DirX=1}},null,new[]{new DuctNetwork.SkySpec{Id=46,Duct=46}});
            Check(net.SkyGrille[0]==1 && net.SkyKey[0]==net.GrilleKey[1],"cowl shares its own grille node");
            Array.Fill(net.GrilleOpening,1f); net.GrilleOpening[1]=grille;
            Array.Fill(net.NodeT,(double)inside);
            if(fan!=0) net.FanSpeed[0]=.75f;
            net.SkyOpen[0]=open?1f:0f; net.SkyWindHeadPa[0]=head;
            var stored=new float[size]; var zero=new float[size];
            var temp=Enumerable.Repeat(20f,size).ToArray();
            var mask=new float[size]; foreach(int c in active) mask[c]=1;
            for(int cut=0;cut<3;cut++)
            {
                net.PrepareStep(stored,ambient,temp,zero,zero,mask,.2,8,.2,outside);
                Check(net.SkyActive(0)==open,"prepared cowl state");
                // Only a general network may combine a fan and a cowl.
                Check(net.PreparedFanCommandsValid(fan!=0,true) && (fan==0 || !net.PreparedFanCommandsValid(true)),
                    "prepared fan set beside a cowl");
                Response Capture() => new Response {
                    AirStamp=1,PortIds=net.Grilles.Select(g=>g.Id).ToArray(),PortCells=ports,
                    Components=net.GrilleComponent,Open=Enumerable.Range(0,ports.Length).Select(net.GrilleIsOpen).ToArray(),
                    Order=net.ComponentGrilles,Counts=net.ComponentGrilleCount,Starts=net.ComponentGrilleStart,
                    Offsets=net.ComponentYOffset,Y=net.Ys,F0=net.F0s,PaPerUnit=net.PaPerUnit,FPerQ=net.FPerQ };
                var snapshot=Capture().Capture();
                int own=net.GrilleComponent[1],other=net.GrilleComponent[3];
                int[] sky=open?new[]{own}:null;
                if(open)
                {
                    Reject(()=>AffineDynamicSolve.RequirePassiveResponse(snapshot,size,null,true),"unbalanced component");
                    Reject(()=>AffineDynamicSolve.RequirePassiveResponse(snapshot,size,new[]{other},true),"unbalanced component");
                }
                AffineDynamicSolve.RequirePassiveResponse(snapshot,size,sky,true);
                var a=new Input{Width=w,Height=h,Sweeps=24,Pressure=new float[size],Mask=mask,
                    X=new float[size],Z=new float[size],Alpha=new float[size],Beta=new float[size],
                    Pn=new float[size],Rhs=new float[size],Omega=new float[size],CoarseGroups=groups,
                    PressureLimitPa=2000,FlowLimitQ=40};
                foreach(int c in active) { a.Alpha[c]=2; a.Omega[c]=1; a.Rhs[c]=(c%w-6)*.125f; }
                foreach(var group in groups) { a.Z[group[0]]=.25f; a.Z[group[1]]=.25f; }
                // Dense reference from the full native response.
                var f0=new double[ports.Length]; net.EvaluateFlows(zero,f0,null);
                var matrix=new double[active.Length,active.Length];
                var rhs=active.Select(c=>(double)a.Rhs[c]).ToArray();
                for(int i=0;i<active.Length;i++)
                {
                    int c=active[i]; matrix[i,i]=a.Alpha[c]+a.Z[c-w]+a.Z[c];
                    for(int j=0;j<active.Length;j++)
                    {
                        if(active[j]==c+w) matrix[i,j]-=a.Z[c];
                        if(active[j]==c-w) matrix[i,j]-=a.Z[c-w];
                    }
                }
                for(int g=0;g<ports.Length;g++) rhs[Array.IndexOf(active,ports[g])]-=f0[g];
                for(int j=0;j<active.Length;j++)
                {
                    var unit=new float[size]; unit[active[j]]=1;
                    var f=new double[ports.Length]; net.EvaluateFlows(unit,f,null);
                    for(int g=0;g<ports.Length;g++) matrix[Array.IndexOf(active,ports[g]),j]+=f[g]-f0[g];
                }
                var exact=Dense(matrix,rhs);
                var owner=new DuctPreparationIdentity();
                var lease=owner.Publish(owner.Begin(net),net,Capture());
                owner.AcquireSolve(lease,net,Capture());
                var result=AffineDynamicSolve.RunPassiveCandidate(a,lease.Generation,Capture,()=>owner.RequireSolve(lease,net,Capture()),f0,
                    _=>{},(pressure,flow)=>net.EvaluateFlows(pressure,flow,null),skyComponents:sky,interiorMic:true,allowDisconnected:true);
                var final=result.Solve.Final.Pressure;
                double error=active.Select((c,i)=>Math.Abs(exact[i]-final[c])).Max();
                Check(error<=.0002,"dense cowl reference pressure error: "+error);
                var full=new double[ports.Length]; net.EvaluateFlows(final,full,null);
                Check(full.SequenceEqual(result.FullFlow),"exact cowl terminal flow");
                net.Record(result.FullFlow,result.PortUnits);
                owner.ConsumeFinish(owner.MarkRecorded(lease,net,Capture()),net,Capture()); net.FinishStep(ambient);
                double Network(int c) => net.GrilleQ.Where((q,g)=>net.GrilleComponent[g]==c).Sum();
                Check(Math.Abs(Network(other))<1e-9,"network without a cowl lost its balance");
                Check(Math.Abs(Network(own)+net.SkyQ[0])<1e-9,"cowl flow differs from the net grille flow: "+(Network(own)+net.SkyQ[0]));
                Check(Math.Sign(net.SkyQ[0])==sign,name+": outdoor flow "+net.SkyQ[0]);
                // Without wind or a temperature difference the first cut has no
                // drive of its own; the fan rating covers that flow.
                bool driven=open && (head!=0f || inside!=outside || cut>0);
                Check(double.IsFinite(net.SkyRatedFlow) && (driven ? net.SkyRatedFlow>0 : net.SkyRatedFlow==0),"cowl rated flow");
                for(int i=0;i<size;i++) stored[i]=8*final[i];
                Console.WriteLine($"PASS roof cowl {name}, cut {cut}: outdoor Q {net.SkyQ[0]:R}, error {error:R}");
            }
        }
    }
#endif
}
