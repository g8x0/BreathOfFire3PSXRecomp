using Avalonia;
using Avalonia.Controls;
using Avalonia.Platform.Storage;
using Companion.Launcher.Avalonia;
using Companion.Launcher.Core;

/// <summary>The Companion on Linux: the same adapter as Windows, on the kit's Avalonia window.</summary>
internal static class Program
{
    [STAThread]
    private static void Main(string[] args)
    {
        string? game = null;
        var rest = new List<string>();
        for (var i = 0; i < args.Length; i++)
            if (args[i] == "--game" && i + 1 < args.Length) game = args[++i];
            else rest.Add(args[i]);
        args = rest.ToArray();
        if (DirectPlay.IsRequested(args) && DirectPlay.Run(new LauncherController(new GameAdapter(gameFolder: game)), Console.Error) is { } exitCode) { Environment.ExitCode = exitCode; return; }
        FileQuestions.Open = OpenAsync;
        FileQuestions.Save = SaveAsync;
        CompanionApp.AdapterFactory = () => new GameAdapter(gameFolder: game);
        AppBuilder.Configure<CompanionApp>().UsePlatformDetect().WithInterFont().StartWithClassicDesktopLifetime(args);
    }

    private static async Task<string?> OpenAsync(object? owner, string title, string kind, IReadOnlyList<string> extensions)
    {
        if (TopLevel.GetTopLevel(owner as Visual) is not { } window) return null;
        // Linux names are case-sensitive, so both spellings.
        var patterns = extensions.SelectMany(extension => new[] { "*." + extension, "*." + extension.ToUpperInvariant() }).ToArray();
        var files = await window.StorageProvider.OpenFilePickerAsync(new FilePickerOpenOptions
            { Title = title, FileTypeFilter = new[] { new FilePickerFileType(kind) { Patterns = patterns }, FilePickerFileTypes.All } });
        return files.Count > 0 ? files[0].TryGetLocalPath() : null;
    }

    private static async Task<string?> SaveAsync(object? owner, string title, string kind, string extension, string name)
    {
        if (TopLevel.GetTopLevel(owner as Visual) is not { } window) return null;
        var file = await window.StorageProvider.SaveFilePickerAsync(new FilePickerSaveOptions
            { Title = title, SuggestedFileName = name, DefaultExtension = extension, FileTypeChoices = new[] { new FilePickerFileType(kind) { Patterns = new[] { "*." + extension } } } });
        return file?.TryGetLocalPath();
    }
}
