using Avalonia;
using Avalonia.Controls;
using Avalonia.Platform.Storage;
using Companion.Launcher.Avalonia;
using Companion.Launcher.Core;

/// <summary>The Companion on Linux: the same adapter as on Windows, in the library's Avalonia window.</summary>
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
        FileQuestions.Open = async (owner, title, kind, extensions) =>
        {
            if (TopLevel.GetTopLevel(owner as Visual) is not { } window) return null;
            var files = await window.StorageProvider.OpenFilePickerAsync(new FilePickerOpenOptions { Title = title, FileTypeFilter = new[] { Kind(kind, extensions), FilePickerFileTypes.All } });
            return files.Count > 0 ? files[0].TryGetLocalPath() : null;
        };
        FileQuestions.Save = async (owner, title, kind, extension, name) =>
        {
            if (TopLevel.GetTopLevel(owner as Visual) is not { } window) return null;
            var file = await window.StorageProvider.SaveFilePickerAsync(new FilePickerSaveOptions { Title = title, SuggestedFileName = name, DefaultExtension = extension, FileTypeChoices = new[] { Kind(kind, new[] { extension }) } });
            return file?.TryGetLocalPath();
        };
        FileQuestions.Folder = async (owner, title) =>
        {
            if (TopLevel.GetTopLevel(owner as Visual) is not { } window) return null;
            var folders = await window.StorageProvider.OpenFolderPickerAsync(new FolderPickerOpenOptions { Title = title });
            return folders.Count > 0 ? folders[0].TryGetLocalPath() : null;
        };
        CompanionApp.AdapterFactory = () => new GameAdapter(gameFolder: game);
        AppBuilder.Configure<CompanionApp>().UsePlatformDetect().WithInterFont().StartWithClassicDesktopLifetime(args);
    }

    /// <summary>Linux file names tell big letters from small ones.</summary>
    private static FilePickerFileType Kind(string name, IEnumerable<string> extensions) =>
        new(name) { Patterns = extensions.SelectMany(e => new[] { "*." + e, "*." + e.ToUpperInvariant() }).ToArray() };
}
