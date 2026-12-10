using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

namespace AtmosphereOverhaul.Debugging
{
    // Regression-only file publication. The isolated run owns its directory;
    // neither a duplicate attempt nor a failed write may erase earlier proof.
    internal sealed class RegressionEvidencePublication
    {
        private readonly List<string> owned = new List<string>();

        private static void Publish(string path, Action<Stream> write, bool replace)
        {
            string temp = path + ".tmp." + Guid.NewGuid().ToString("N");
            bool ownsTemp = false;
            try
            {
                using (var stream = new FileStream(temp, FileMode.CreateNew, FileAccess.Write))
                {
                    ownsTemp = true;
                    write(stream);
                }
                if (replace && File.Exists(path)) File.Replace(temp, path, null);
                else File.Move(temp, path);
                ownsTemp = false;
            }
            catch (Exception original)
            {
                if (ownsTemp)
                {
                    try { File.Delete(temp); }
                    catch (Exception cleanup) { throw new AggregateException("Evidence publication cleanup failed", original, cleanup); }
                }
                throw;
            }
        }

        // The receipt is staged before the batch becomes visible to consumers.
        // Retire the attempt's non-throwing handoff marker on either outcome.
        internal static void PublishQueuedStep(Action writeReceipt, Action publish, Action retire)
        {
            try
            {
                writeReceipt();
                publish();
            }
            finally { retire(); }
        }

        internal void WriteNew(string path, Action<Stream> write)
        {
            Publish(path, write, false);
            owned.Add(path);
        }

        internal void Rollback(List<Exception> errors)
        {
            // Only files successfully published by this attempt are eligible.
            foreach (string path in owned)
            {
                try { File.Delete(path); }
                catch (Exception ex) { errors.Add(ex); }
            }
            owned.Clear();
        }

        internal static void ReplacePrefix(string path, Action<Stream> write)
        {
            Publish(path, write, true);
        }

        internal static void ReplaceLines(string path, IEnumerable<string> lines)
        {
            ReplacePrefix(path, stream =>
            {
                using (var writer = new StreamWriter(stream, Encoding.UTF8, 1024, true))
                    foreach (string line in lines) writer.WriteLine(line);
            });
        }
    }
}
