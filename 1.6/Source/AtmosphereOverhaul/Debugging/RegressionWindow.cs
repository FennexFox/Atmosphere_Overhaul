using System;

namespace AtmosphereOverhaul.Debugging
{
    // Pure, main-thread state machine. A cycle counts only after a successful
    // synchronization of a task launched after the run was armed.
    internal sealed class RegressionWindow
    {
        internal enum Transition { None, StartMeasurement, Complete, Failed }
        internal readonly int WarmupTarget, MeasureTarget;
        internal int WarmupCompleted { get; private set; }
        internal int MeasuredCompleted { get; private set; }
        internal bool Started { get; private set; }
        internal bool Measuring { get; private set; }
        internal bool Finished { get; private set; }
        private bool inFlight;

        internal RegressionWindow(int warmup, int measure)
        {
            if (warmup < 0 || measure <= 0) throw new ArgumentOutOfRangeException();
            WarmupTarget = warmup;
            MeasureTarget = measure;
        }

        internal Transition BeforeLaunch()
        {
            if (Finished || inFlight) throw new InvalidOperationException("Unexpected regression launch.");
            inFlight = true;
            if (Started) return Transition.None;
            Started = true;
            if (WarmupTarget != 0) return Transition.None;
            Measuring = true;
            return Transition.StartMeasurement;
        }

        internal Transition AfterCompletion(bool success)
        {
            if (Finished) throw new InvalidOperationException("Regression window already finished.");
            if (!success) { Finished = true; inFlight = false; return Transition.Failed; }
            if (!inFlight)
            {
                // A pre-arm task may be synchronized after arming. Never count it.
                if (!Started) return Transition.None;
                throw new InvalidOperationException("Completion without a tracked launch.");
            }
            inFlight = false;
            if (!Measuring)
            {
                if (++WarmupCompleted == WarmupTarget)
                {
                    Measuring = true;
                    return Transition.StartMeasurement;
                }
            }
            else if (++MeasuredCompleted == MeasureTarget)
            {
                Finished = true;
                return Transition.Complete;
            }
            return Transition.None;
        }
    }
}
