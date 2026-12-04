using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading.Tasks;

namespace AtmosphereOverhaul.Simulation.Burst
{
        public static class BurstBackend
    {
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate void ExecuteDelegate(int operation, IntPtr context, int start, int end);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate void InitializeDelegate(IntPtr resolver);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate IntPtr ResolveDelegate(IntPtr name);

        private static IntPtr library;
        private static ExecuteDelegate execute;
        private static readonly object initializationLock = new object();
        private static bool initialized;
        public static bool Available { get; private set; }
        public static volatile bool Enabled = true;
        public static string Status { get; private set; } = "Not initialized";

        public static int WorkerLimit { get; set; } = Math.Max(1, Math.Min(4, Environment.ProcessorCount - 1));
        public static int MinimumCellsPerWorker { get; set; } = 8192;

        public static unsafe bool Initialize(string modRoot)
        {
            lock (initializationLock)
            {
                if (initialized) return Available;
                initialized = true;
#if RW17

                Status = "RimWorld 1.7: managed solver";
                return false;
#endif
                if (Environment.GetEnvironmentVariable("ATMOSPHERE_BURST") == "0")
                { Status = "Disabled by ATMOSPHERE_BURST=0; using managed solver"; return false; }
                string rid = RuntimeId();
                if (rid == null)
                { Status = "No native library for this platform (" + RuntimeInformation.OSDescription + " / " + RuntimeInformation.ProcessArchitecture + "); using managed solver"; return false; }
                string path = Path.GetFullPath(Path.Combine(modRoot, "1.6", "Native", rid, LibraryName()));
                try
                {
                    if (!File.Exists(path)) throw new FileNotFoundException("Precompiled Burst library is missing", path);
                    library = NativeLoader.Open(path);
                    IntPtr entry = NativeLoader.Symbol(library, "AtmosphereExecuteV1");
                    if (entry == IntPtr.Zero) throw new EntryPointNotFoundException("AtmosphereExecuteV1");
                    IntPtr initializer = NativeLoader.Symbol(library, "burst.initialize");
                    if (initializer != IntPtr.Zero)
                    {

                        string unresolved = null;
                        ResolveDelegate resolver = name => { unresolved = Marshal.PtrToStringAnsi(name); return IntPtr.Zero; };
                        var initialize = (InitializeDelegate)Marshal.GetDelegateForFunctionPointer(initializer, typeof(InitializeDelegate));
                        initialize(Marshal.GetFunctionPointerForDelegate(resolver));
                        GC.KeepAlive(resolver);
                        if (unresolved != null) throw new InvalidOperationException("Unexpected Burst external: " + unresolved);
                    }
                    var candidate = (ExecuteDelegate)Marshal.GetDelegateForFunctionPointer(entry, typeof(ExecuteDelegate));
                    int* info = stackalloc int[4];
                    for (int i = 0; i < 4; i++) info[i] = 0;
                    candidate(-1, (IntPtr)info, 0, 0);
                    if (info[0] != 1 || info[1] != sizeof(BurstContext) || info[2] != sizeof(BurstSettings)
                        || info[3] != BurstAbi.Fingerprint)
                        throw new InvalidOperationException("Native/managed Burst ABI or source fingerprint mismatch; rebuild both artifacts");
                    execute = candidate;
                    Available = true;
                    Status = "Precompiled Burst active (" + rid + ", strict floating point)";
                }
                catch (Exception ex)
                {
                    Status = "Managed solver fallback: " + ex.Message;

                    if (library != IntPtr.Zero) { NativeLoader.Close(library); library = IntPtr.Zero; }
                }
                return Available;
            }
        }

        public static void Execute(int operation, IntPtr context, int start, int end, int cellsPerItem)
        {
            int count = end - start;
            if (count <= 0) return;
            int workers = Math.Min(Math.Max(1, WorkerLimit), Math.Max(1,
                (int)Math.Min(int.MaxValue, (long)count * cellsPerItem / Math.Max(1, MinimumCellsPerWorker))));
            workers = Math.Min(workers, count);
            ExecuteDelegate entry = execute;
            if (workers == 1) { entry(operation, context, start, end); return; }

            Parallel.For(0, workers, worker =>
            {
                int first = start + (int)((long)count * worker / workers);
                int last = start + (int)((long)count * (worker + 1) / workers);
                entry(operation, context, first, last);
            });
        }

        private static string RuntimeId()
        {
            Architecture arch = RuntimeInformation.ProcessArchitecture;
            if (RuntimeInformation.IsOSPlatform(OSPlatform.Windows)) return arch == Architecture.X64 ? "win-x64" : null;
            if (RuntimeInformation.IsOSPlatform(OSPlatform.OSX))
                return arch == Architecture.X64 ? "osx-x64" : arch == Architecture.Arm64 ? "osx-arm64" : null;
            if (RuntimeInformation.IsOSPlatform(OSPlatform.Linux)) return arch == Architecture.X64 ? "linux-x64" : null;
            return null;
        }

        private static string LibraryName()
            => RuntimeInformation.IsOSPlatform(OSPlatform.Windows) ? "AtmosphereOverhaul.Burst.dll"
                : RuntimeInformation.IsOSPlatform(OSPlatform.OSX) ? "AtmosphereOverhaul.Burst.bundle" : "AtmosphereOverhaul.Burst.so";

        private static class NativeLoader
        {
            [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
            private static extern IntPtr LoadLibraryExW(string path, IntPtr file, uint flags);
            [DllImport("kernel32.dll", CharSet = CharSet.Ansi, ExactSpelling = true)]
            private static extern IntPtr GetProcAddress(IntPtr module, string name);
            [DllImport("kernel32.dll")]
            private static extern bool FreeLibrary(IntPtr module);
            [DllImport("/usr/lib/libSystem.B.dylib", EntryPoint = "dlopen")] private static extern IntPtr MacOpen(string path, int flags);
            [DllImport("/usr/lib/libSystem.B.dylib", EntryPoint = "dlsym")] private static extern IntPtr MacSymbol(IntPtr module, string name);
            [DllImport("/usr/lib/libSystem.B.dylib", EntryPoint = "dlclose")] private static extern int MacClose(IntPtr module);
            [DllImport("/usr/lib/libSystem.B.dylib", EntryPoint = "dlerror")] private static extern IntPtr MacError();
            [DllImport("libdl.so.2", EntryPoint = "dlopen")] private static extern IntPtr LinuxOpen(string path, int flags);
            [DllImport("libdl.so.2", EntryPoint = "dlsym")] private static extern IntPtr LinuxSymbol(IntPtr module, string name);
            [DllImport("libdl.so.2", EntryPoint = "dlclose")] private static extern int LinuxClose(IntPtr module);
            [DllImport("libdl.so.2", EntryPoint = "dlerror")] private static extern IntPtr LinuxError();
            private const int RtldNow = 2;

            internal static IntPtr Open(string path)
            {
                if (RuntimeInformation.IsOSPlatform(OSPlatform.Windows))
                {

                    IntPtr module = LoadLibraryExW(path, IntPtr.Zero, 0x00000100 | 0x00000800);
                    if (module == IntPtr.Zero) throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
                    return module;
                }
                bool mac = RuntimeInformation.IsOSPlatform(OSPlatform.OSX);
                IntPtr handle = mac ? MacOpen(path, RtldNow) : LinuxOpen(path, RtldNow);
                if (handle == IntPtr.Zero)
                    throw new InvalidOperationException("dlopen failed: " + Marshal.PtrToStringAnsi(mac ? MacError() : LinuxError()));
                return handle;
            }

            internal static IntPtr Symbol(IntPtr module, string name)
                => RuntimeInformation.IsOSPlatform(OSPlatform.Windows) ? GetProcAddress(module, name)
                    : RuntimeInformation.IsOSPlatform(OSPlatform.OSX) ? MacSymbol(module, name) : LinuxSymbol(module, name);

            internal static void Close(IntPtr module)
            {
                if (RuntimeInformation.IsOSPlatform(OSPlatform.Windows)) FreeLibrary(module);
                else if (RuntimeInformation.IsOSPlatform(OSPlatform.OSX)) MacClose(module);
                else LinuxClose(module);
            }
        }
    }
}
