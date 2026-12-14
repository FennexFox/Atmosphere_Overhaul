#if AO_B10_RECOVERY
using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using RimWorld;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        private static bool HasRecoveryOwner()
        {
            if (Current.Game == null) return false;
            foreach (var map in Find.Maps)
            {
                var owner = map.GetComponent<AtmosphereMapComponent>();
                if (owner?.recovery != null || owner?.recoveryLoadPending == true) return true;
            }
            return false;
        }

        // One queued action, one SaveGame invocation, one publication. A
        // previous save on the same tick cannot satisfy this request.
        private sealed class RecoveryRequest
        {
            [ThreadStatic] internal static RecoveryRequest Active;
            private readonly Game game = Current.Game;
            private readonly int tick = CurrentGameTick;
            private readonly bool permanent = Find.GameInfo.permadeathMode;
            private readonly string name = Find.GameInfo.permadeathModeUniqueName;
            private readonly AtmosphereMapComponent[] owners = Find.Maps
                .Select(m => m.GetComponent<AtmosphereMapComponent>()).ToArray();
            private bool used, entered, published;
            private string destination;

            internal RecoveryRequest(string file = null) { destination = file; }

            private void Check()
            {
                if (Current.Game != game || CurrentGameTick != tick || Find.GameInfo.permadeathMode != permanent ||
                    Find.Maps.Count != owners.Length || !HasRecoveryOwner() ||
                    owners.Any(o => o == null || !Find.Maps.Contains(o.map) ||
                        o.map.GetComponent<AtmosphereMapComponent>() != o))
                    throw new InvalidOperationException("Changed recovery save request.");
            }

            internal void Enter(string file)
            {
                Check();
                if (entered || destination != null && destination != file || permanent && (file != Find.GameInfo.permadeathModeUniqueName ||
                    file != name && string.Equals(file, name, StringComparison.OrdinalIgnoreCase)))
                    throw new InvalidOperationException("Unexpected recovery save destination.");
                destination = file;
                entered = true;
            }

            internal void Confirm()
            {
                if (!entered || published) throw new InvalidOperationException("Unexpected recovery receipt.");
                published = true;
            }

            internal Action Guard(Action action, Action success = null)
            {
                return () =>
                {
                    if (used || Active != null) throw new InvalidOperationException("Repeated recovery request.");
                    used = true;
                    bool dispatched = false;
                    try
                    {
                        Check();
                        if (permanent && Find.GameInfo.permadeathModeUniqueName != name)
                            throw new InvalidOperationException("Changed permadeath owner.");
                        Active = this;
                        dispatched = true;
                        action();
                        if (!published) throw new InvalidOperationException("Missing recovery publication.");
                    }
                    catch (Exception failure)
                    {
                        if (!published && Current.Game == game)
                            ReportSaveFailure(destination ?? name, failure);
                        throw;
                    }
                    finally
                    {
                        Active = null;
                        // The faction naming action changes this name before
                        // DoAutosave and only deletes its old file on return.
                        if (dispatched && permanent && !published && Current.Game == game)
                            Find.GameInfo.permadeathModeUniqueName = name;
                    }
                    success?.Invoke();
                };
            }
        }

        private static void ReportSaveFailure(string file, Exception failure) =>
            Messages.Message("ProblemSavingFile".Translate(file ?? "", failure.Message),
                MessageTypeDefOf.RejectInput, historical: false);

        [HarmonyPatch(typeof(Dialog_SaveFileList_Save), "DoFileInteraction")]
        private static class RecoveryManualSave
        {
            private static bool Prefix(Dialog_SaveFileList_Save __instance, string __0)
            {
                if (!HasRecoveryOwner()) return true;
                string file = GenFile.SanitizedFileName(__0);
                var request = new RecoveryRequest(file);
                LongEventHandler.QueueLongEvent(request.Guard(() => GameDataSaveLoader.SaveGame(file),
                    () => Messages.Message("SavedAs".Translate(file), MessageTypeDefOf.SilentInput, historical: false)),
                    "SavingLongEvent", false, null);
                PlayerKnowledgeDatabase.Save();
                __instance.Close();
                return false;
            }
        }

        [HarmonyPatch(typeof(Autosaver), nameof(Autosaver.AutosaverTick))]
        private static class RecoveryAutoSave
        {
            private static readonly Func<Autosaver, int> Interval = AccessTools.MethodDelegate<Func<Autosaver, int>>(
                AccessTools.PropertyGetter(typeof(Autosaver), "AutosaveIntervalTicks"));
            private static readonly AccessTools.FieldRef<Autosaver, int> Counter =
                AccessTools.FieldRefAccess<Autosaver, int>("ticksSinceSave");

            private static Autosaver retryOwner;
            private static int attemptedAt;

            private static bool Prefix(Autosaver __instance, ref int ___ticksSinceSave)
            {
                if (!HasRecoveryOwner()) return true;
                int interval = Interval(__instance);
                int elapsed = ++___ticksSinceSave;
                if (elapsed >= interval && !GameDataSaveLoader.SavingIsTemporarilyDisabled)
                {
                    // Stay overdue on failure without queuing a blocking save
                    // on every tick. A new game owns its own counter.
                    if (retryOwner == __instance && elapsed >= attemptedAt &&
                        elapsed - attemptedAt < Math.Min(interval, GenDate.TicksPerHour)) return false;
                    retryOwner = __instance;
                    attemptedAt = elapsed;
                    var request = new RecoveryRequest();
                    LongEventHandler.QueueLongEvent(request.Guard(() =>
                    {
                        if (Find.Autosaver != __instance) throw new InvalidOperationException("Autosaver replaced.");
                        __instance.DoAutosave();
                    }, () =>
                    {
                        Counter(__instance) = 0;
                        retryOwner = null;
                    }), "Autosaving", false, null);
                }
                return false;
            }
        }

        // Keep the vanilla exit and naming actions intact. SaveGame must
        // throw before they can clear maps, request shutdown or delete a save.
        [HarmonyPatch]
        private static class RecoveryPermadeath
        {
            private static IEnumerable<MethodBase> TargetMethods()
            {
                foreach (var method in AccessTools.GetDeclaredMethods(typeof(LongEventHandler)))
                    if (method.Name == nameof(LongEventHandler.QueueLongEvent) &&
                        method.GetParameters()[0].ParameterType == typeof(Action)) yield return method;
            }

            private static void Prefix(ref Action __0, string textKey, bool doAsynchronously)
            {
                if (doAsynchronously || __0 == null) return;
                var caller = __0.Method.DeclaringType?.DeclaringType;
                if (!(caller == typeof(MainMenuDrawer) && textKey == "SavingLongEvent" ||
                    caller == typeof(NamePlayerFactionDialogUtility) && textKey == "Autosaving")) return;
                if (HasRecoveryOwner() && Find.GameInfo.permadeathMode)
                    __0 = new RecoveryRequest(caller == typeof(MainMenuDrawer)
                        ? Find.GameInfo.permadeathModeUniqueName : null).Guard(__0);
            }
        }
    }
}
#endif
