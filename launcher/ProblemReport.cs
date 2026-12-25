using System.Text;
using Companion.Launcher.Core;

/// <summary>What went wrong last, for a player to send along (Android's Tools page). Nothing is sent by the app itself.</summary>
public static class ProblemReport
{
    private const string FileName = "companion-error.txt";
    private const int LogTail = 6000;

    /// <summary>Keeps the last unexpected error of the launcher in the game's logs folder. Never throws.</summary>
    public static void Write(string gameFolder, Exception? error)
    {
        try
        {
            var logs = Path.Combine(gameFolder, "logs");
            Directory.CreateDirectory(logs);
            File.WriteAllText(Path.Combine(logs, FileName), $"{DateTimeOffset.Now:u}\n{error}\n");
        }
        catch (Exception problem) when (problem is IOException or UnauthorizedAccessException) { }
    }

    public static string Text(string gameFolder, string version, string? device)
    {
        var text = new StringBuilder($"Breath of Fire III Recomp {version}\n{device}\n");
        Add("Launcher error", Path.Combine(gameFolder, "logs", FileName));
        var newest = new[] { gameFolder, Path.Combine(gameFolder, "logs") }.Where(Directory.Exists)
            .SelectMany(folder => new DirectoryInfo(folder).EnumerateFiles("*.log")).OrderByDescending(file => file.LastWriteTimeUtc).FirstOrDefault();
        if (newest is not null) Add("Game log, its end", newest.FullName);
        return text.ToString();

        void Add(string title, string file)
        {
            if (!File.Exists(file)) return;
            try
            {
                var all = File.ReadAllText(file);
                text.Append($"\n--- {title} ---\n{(all.Length > LogTail ? all[^LogTail..] : all)}\n");
            }
            catch (Exception problem) when (problem is IOException or UnauthorizedAccessException) { }
        }
    }
}

public sealed partial class GameAdapter
{
    private IEnumerable<LauncherTool> ReportTools => HostPlatform.ShareReport is not { } share ? Array.Empty<LauncherTool>() : new[]
    {
        new LauncherTool("report", "Problem report", "After a crash: opens your phone's share menu with the last error, the end of the game's log, the version and the device model. You choose where it goes; nothing is sent by itself.",
            context => Task.FromResult(share(ProblemReport.Text(CurrentFolder(context.Profile), DisplayVersion, HostPlatform.DescribeDevice?.Invoke()))
                ? LauncherToolResult.Success("Send it to yourself, or paste it in a report on the project's GitHub page.") : LauncherToolResult.Failure("Nothing on this device can share text.")),
            RequiresCleanDraft: false),
    };
}
