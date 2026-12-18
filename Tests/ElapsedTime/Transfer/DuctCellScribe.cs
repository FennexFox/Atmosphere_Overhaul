using System;
using System.Collections.Generic;
using System.IO;
using Verse;

partial class BoundaryTransfer
{
    // Real Scribe through LoadingVars. No game cross-references are needed.
    static List<DuctCellSave> PersistCells(List<DuctCellSave> rows)
    {
        string path=Path.GetFullPath(Guid.NewGuid().ToString("N")+".xml");
        try
        {
            Scribe.saver.InitSaving(path,"map");
            Scribe_Collections.Look(ref rows,"ductCells",LookMode.Deep);
            Scribe.saver.FinalizeSaving();
            Need(File.ReadAllText(path).Contains("<layer>") == (rows[0].layer >= 0),
                "only tagged rows write layer identity");
            Scribe.loader.InitLoading(path);
            List<DuctCellSave> loaded=null;
            Scribe_Collections.Look(ref loaded,"ductCells",LookMode.Deep);
            Need(loaded.Count==rows.Count,"duct row count");
            for(int i=0;i<rows.Count;i++)
                Need(loaded[i].cell==rows[i].cell && loaded[i].layer==rows[i].layer && loaded[i].deviceId==rows[i].deviceId &&
                    loaded[i].qx==rows[i].qx && loaded[i].qz==rows[i].qz,"duct cell Scribe identity");
            return loaded;
        }
        finally { Scribe.ForceStop(); File.Delete(path); }
    }
}
