"""Direct R10 ordinary selected accounting; not a physical conservation gate."""
import math
from inspect_b07b_accounting import validate, index, rows, numbers, need, REGIONS


def port_floor_windows(sample):
    mask = sample.get('portFloorMask')
    need(type(mask) is int and 0 <= mask < 128, 'missing or invalid seven-window floor mask')
    return [i + 1 for i in range(7) if mask & (1 << i)]


def verify(tables, clocks, records, trajectory, trace, run):
    n=run["measurementCompleted"]
    need(n==40 and len(clocks)==n and len(trace["samples"])==n, "ordinary accounting clock coverage")
    launches=[int(row["launchTick"]) for row in clocks]
    syncs=[int(row["syncTick"]) for row in clocks]
    elapsed=[int(row["elapsedTicks"]) for row in clocks]
    need([int(row["cycle"]) for row in clocks]==list(range(1,n+1)), "clock ordinal")
    need(launches[0]==run["startTick"] and syncs[-1]==run["endTick"], "window clock")
    need(elapsed[0]>0 and all(launches[i]-launches[i-1]==elapsed[i]>0 for i in range(1,n)), "actual launch interval")
    need(all(a<=b and (i==n-1 or b<=launches[i+1]) for i,(a,b) in enumerate(zip(launches,syncs))), "sync clock")
    need(all(row["pendingDuctGasAfterSync"]=="0" and int(s["cycle"])==i+1 and int(s["gameTick"])==syncs[i]
             and s["path"]=="CoupledRhsSor" for i,(row,s) in enumerate(zip(clocks,trace["samples"]))), "synchronized direct trace")
    initial={row["region"]:row for row in trajectory if row["cycle"]=="0"}
    need(set(initial)==set(REGIONS), "initial trajectory regions")
    report=validate(tables,{"launchTicks":launches,"initialState":{"trajectory.csv":initial}},ordinary_elapsed=elapsed)
    rec=index(records,launches,("port",),[("0",),("1",)])
    queue=index(tables["queue"],launches,("stage","port"),[(s,str(g)) for s in ("enqueue","drainBegin","drained") for g in range(2)])
    use=index(tables["use"],launches,("stage",),[(s,) for s in ("ground","source","projection")])
    volumes=[0.,0.]
    for c in range(1,n+1):
        a=clocks[c-1]; projection=use[c,"projection"]
        for key in ("dt","ambientTempC","ambientHumidity","ambientWindX","ambientWindZ"):
            need(math.isclose(float(a[key]),float(projection[key]),rel_tol=1e-7,abs_tol=1e-7), "actual prepared setting mismatch")
        need({int(rec[c,str(g)]["cell"]) for g in range(2)}=={2578,2585}, "R10 port identity")
        for g in range(2):
            v=numbers(rec[c,str(g)],("recordedFlow","fPerQ","standardFlow")); q=v["standardFlow"]
            need(v["fPerQ"]>0 and q==v["recordedFlow"]/v["fPerQ"], "Record conversion")
            need(q==float(queue[c,"enqueue",str(g)]["standardFlow"]), "Record/queue flow mismatch")
            volumes[g]+=q*float(queue[c,"enqueue",str(g)]["dt"])
    gaps={}
    for row in report["thermalContent"]:
        gap=row["proposedContent"]-row["acceptedContent"]
        key=row["port"]+"/"+row["field"]
        g=gaps.setdefault(key,{"signedUnapplied":0.,"absoluteUnapplied":0.,"maxAbsUnapplied":0.})
        g["signedUnapplied"]+=gap;g["absoluteUnapplied"]+=abs(gap);g["maxAbsUnapplied"]=max(g["maxAbsUnapplied"],abs(gap))
    state=index(tables["state"],launches,("stage","region"),[(s,r) for s in ("beforeSources","afterSources","beforeWall","afterWall","beforeDuct","afterDuct") for r in REGIONS])
    sources=index(tables["sources"],launches,("stage","field"),[(s,f) for s in ("prepared","afterGround","afterForcing","appliedInput") for f in ("temperature","moisture","divergence")])
    report.update(disposition="ORDINARY_SELECTED_ACCOUNTING_COLLECTED_PHYSICAL_HOLD",recordPairs=len(rec),elapsedTicks=elapsed,
        signedQueuedStandardVolumes=volumes,thermalGaps=gaps,
        sourceFieldDeltas=[{"cycle":c,"region":r,"field":f,"input":float(sources[c,"appliedInput",f][r]),
            "storedDelta":float(state[c,"afterSources",r][k])-float(state[c,"beforeSources",r][k])}
            for c in range(1,n+1) for r in REGIONS for f,k in (("temperature","tempCSum"),("moisture","moistureSum"))])
    return report


def inspect(root, trace, run):
    result=root/"result"
    return verify({k:rows(result/("b07b-"+k+".csv")) for k in ("sources","state","use","queue","thermal","gas")},
        rows(result/"b10-accounting-cycles.csv"), rows(result/"b10-record-flow.csv"), rows(result/"trajectory.csv"), trace, run)
