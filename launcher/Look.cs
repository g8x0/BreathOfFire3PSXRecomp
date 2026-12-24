using Companion.Launcher.Core;

/// <summary>
/// The launcher's own look: the logo (docs/images/logo.png, built into the launcher) and colours taken from it. The water
/// of the III is the ground, its light marks what can be pressed, the gold edge of the letters is for the headings and
/// their red for the page that is open. Nothing here comes from the game's disc.
/// </summary>
public static class Look
{
    public static readonly LauncherTheme Colours = new("#081A24", "#0F2B3A", "#5FD3EA", "#F3F6F4", "#A5BFC9")
    {
        Kicker = "PlayStation · Recompiled",
        TitleColor = "#FFD27A",
        RuleColor = "#E8432A",
    };

    /// <summary>The same with the logo, the picture beside it (tools/make_art.py) and the display typeface, which the launcher library wants as files.</summary>
    public static LauncherTheme Theme(string dataRoot) => Colours with { Logo = Art(dataRoot, "logo.png"), HeroImage = Art(dataRoot, "scene.jpg"), DisplayFont = DisplayFont() };

    /// <summary>Palatino Bold, which comes with Windows; without it headings use the normal typeface.</summary>
    private static string? DisplayFont()
    {
        var path = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Fonts), "palab.ttf");
        return File.Exists(path) ? path : null;
    }

    /// <summary>Written again when the launcher brings a new one. Null when it cannot be written: the page does without.</summary>
    private static string? Art(string dataRoot, string name)
    {
        var path = Path.Combine(dataRoot, GameAdapter.GameId, "art", name);
        using var source = typeof(Look).Assembly.GetManifestResourceStream(name);
        if (source is null) return null;
        if (File.Exists(path) && new FileInfo(path).Length == source.Length) return path;
        var part = path + ".part";
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(path)!);
            using (var file = File.Create(part)) source.CopyTo(file);
            File.Move(part, path, overwrite: true);
            return path;
        }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException) { return File.Exists(path) ? path : null; }
    }
}
