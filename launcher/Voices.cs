using Companion.Launcher.Core;

/// <summary>
/// The voices installed in Windows: the old ones, and those added in the Windows settings under Time and language, Speech. The game
/// lists the same two places (src/bof3_voice.cpp). The value is a voice's name in the registry; a name in both places is listed once.
/// </summary>
public static class Voices
{
    private static readonly string[] Places = { @"SOFTWARE\Microsoft\Speech\Voices\Tokens", @"SOFTWARE\Microsoft\Speech_OneCore\Voices\Tokens" };

    public static IEnumerable<ChoiceItem> Choices()
    {
        var list = new List<ChoiceItem>();
#if WINDOWS
        foreach (var place in Places)
        {
            try
            {
                using var key = Microsoft.Win32.Registry.LocalMachine.OpenSubKey(place);
                foreach (var name in key?.GetSubKeyNames() ?? Array.Empty<string>())
                {
                    if (list.Any(item => item.Value == name)) continue;
                    using var voice = key!.OpenSubKey(name);
                    list.Add(new(name, Label(voice?.GetValue("") as string ?? name)));
                }
            }
            catch (Exception error) when (error is System.Security.SecurityException or UnauthorizedAccessException or IOException) { }
        }
#endif
        return list;
    }

    /// <summary>"Microsoft Maria - Portuguese (Brazil)" becomes "Maria, Portuguese (Brazil)".</summary>
    public static string Label(string description)
    {
        const string maker = "Microsoft ";
        if (description.StartsWith(maker, StringComparison.Ordinal)) description = description[maker.Length..];
        var dash = description.IndexOf(" - ", StringComparison.Ordinal);
        return dash < 0 ? description : description[..dash] + ", " + description[(dash + 3)..];
    }
}
