using System.Reflection;

namespace AtmosphereOverhaul
{
    // The build ID testers quote in reports: the git commit the 1.7 build was
    // made from (see AOBuildId in 1.7/Source/AtmosphereOverhaul.csproj).
    internal static class BuildInfo
    {
        private static string id;

        internal static string Id
        {
            get
            {
                if (id != null) return id;
                var attribute = typeof(BuildInfo).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>();
                id = string.IsNullOrEmpty(attribute?.InformationalVersion) ? "unknown" : attribute.InformationalVersion;
                return id;
            }
        }
    }
}
