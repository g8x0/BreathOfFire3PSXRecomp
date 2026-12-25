using System.Text.Json;
using Companion.Launcher.Core;

/// <summary>The Archipelago page's tools (ArchipelagoTools does the work; this adds the window's pickers). Each tool returns
/// its result, which the launcher shows on the tool's own card (green or red) and in the status line.
/// Each one reads the page's current values, so nothing has to be saved first.</summary>
public sealed partial class GameAdapter
{
    public const string ApSection = "Archipelago", PasswordId = "archipelago.password", PasswordStored = "(saved)";
    private const string ApInstallTitle = "Install Breath of Fire III into Archipelago", ApYamlTitle = "Save player YAML", ApTestTitle = "Test connection", ApNextTitle = "What to do next";

    /// <summary>The rows the launcher alone has: the password, and what only the player YAML needs.</summary>
    private static IEnumerable<OptionDefinition> ApRows()
    {
        yield return new(PasswordId, ApSection, "Password", OptionKind.Text, OptionValue.From(""), "Only when the room has one. It is stored "
            + (OperatingSystem.IsWindows() ? "encrypted for your Windows account" : HostPlatform.Mobile ? "in this app's private storage" : "in a file of your own") + " and never shown again. Clear the row to remove it.");
        yield return ArchipelagoTools.StoryItemsOption;
        yield return ArchipelagoTools.ProgressionOption;
    }

    private LauncherTool[] ApTools => new[]
    {
        new LauncherTool("ap-next", ApNextTitle,
            "Checks each step, from installing Archipelago to joining a room, and says which one comes next.", NextStepsAsync, RequiresCleanDraft: false, Section: ApSection) { After = "archipelago.enabled" },
        new LauncherTool("ap-install", ApInstallTitle,
            "Adds Breath of Fire III to your Archipelago install, so it can generate rooms with it. Only the computer that generates needs this.", InstallAsync, RequiresCleanDraft: false, Section: ApSection) { After = "archipelago.enabled" },
        new LauncherTool("ap-yaml", ApYamlTitle,
            "Writes your player file for generating a room: your Slot name, DeathLink, the story items and the progression choice from this page.", SaveYamlAsync, RequiresCleanDraft: false, Section: ApSection) { After = ArchipelagoTools.ProgressionId },
        new LauncherTool("ap-test", ApTestTitle,
            "Tries the Server, Slot name and Password on the room now, without starting the game.", TestConnectionAsync, RequiresCleanDraft: false, Section: ApSection) { After = PasswordId },
    };

    // ---------------------------------------------------------------- where Archipelago is

    private string RememberedApFile => Path.Combine(DataRoot, GameId, "archipelago-folder.txt");

    /// <summary>The Archipelago install: the one the player chose before, else the usual places. Null when none is found.</summary>
    public string? FindArchipelago()
    {
        string? remembered = null;
        try { if (File.Exists(RememberedApFile)) remembered = File.ReadAllText(RememberedApFile).Trim(); }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException) { }
        return ArchipelagoTools.Find(ArchipelagoTools.Candidates(remembered));
    }

    private void RememberArchipelago(string folder)
    {
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(RememberedApFile)!);
            File.WriteAllText(RememberedApFile, folder);
        }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException) { }
    }

    /// <summary>Asks for the folder when Archipelago is not in the usual places (only with a window to own the picker).</summary>
    private async Task<(string? Folder, string? Problem)> ArchipelagoFolderAsync(LauncherToolContext context)
    {
        if (FindArchipelago() is { } found) return (found, null);
        if (context.Owner is null) return (null, null);
        var chosen = await FileQuestions.Folder(context.Owner, "Archipelago was not found in the usual places. Choose the folder it is installed in, or Cancel if it is not installed.");
        if (chosen is null) return (null, null);
        if (!ArchipelagoTools.IsArchipelagoFolder(chosen))
            return (null, chosen + " is not an Archipelago install: it has no ArchipelagoLauncher, ArchipelagoGenerate or custom_worlds folder. Press this again and choose the folder holding ArchipelagoLauncher.");
        RememberArchipelago(chosen);
        return (chosen, null);
    }

    private string ToolGameFolder(LauncherToolContext context) => Text(context.Values, FolderId) is { Length: > 0 } folder ? folder : CurrentFolder(context.Profile);

    private static string Chosen(IReadOnlyDictionary<string, JsonElement> values, string id) => Text(values, id) ?? "";

    private static bool On(IReadOnlyDictionary<string, JsonElement> values, string id) => values.TryGetValue(id, out var on) && GameOptions.TextOf(on) == "true";
    private static bool InRoom(IReadOnlyDictionary<string, JsonElement> values) => On(values, "archipelago.enabled");

    /// <summary>The launcher shows it on the tool's card: green for success, red for a failure.</summary>
    private static LauncherToolResult Result(ArchipelagoTools.Outcome outcome) =>
        outcome.Ok ? LauncherToolResult.Success(outcome.Message) : LauncherToolResult.Failure(outcome.Message);

    // ---------------------------------------------------------------- the tools

    private async Task<LauncherToolResult> InstallAsync(LauncherToolContext context)
    {
        var game = ToolGameFolder(context);
        var (ap, problem) = await ArchipelagoFolderAsync(context);
        var outcome = problem is not null ? new ArchipelagoTools.Outcome(false, problem)
            : ap is null
            ? new ArchipelagoTools.Outcome(false, "Archipelago was not found on this computer. " + ArchipelagoTools.DownloadHint + " Install it, then press this again. "
                + "Only the computer that generates the room needs it: if a friend generates, send them " + ArchipelagoTools.WorldSource(game) + ".")
            : await Task.Run(() => ArchipelagoTools.InstallWorld(game, ap), context.CancellationToken);
        return Result(outcome);
    }

    /// <summary>Where Save player YAML writes without asking: Archipelago's Players folder, unless a file there by that name is someone else's.</summary>
    public string? DefaultYamlPath(string slot)
    {
        if (FindArchipelago() is not { } ap) return null;
        var path = Path.Combine(ap, "Players", ArchipelagoTools.YamlFileName(slot));
        return ArchipelagoTools.IsOwnYaml(path) ? path : null;
    }

    public static string YamlFor(IReadOnlyDictionary<string, JsonElement> values) =>
        ArchipelagoTools.BuildYaml(Chosen(values, "archipelago.slot"), Chosen(values, ArchipelagoTools.StoryItemsId) != "vanilla",
            On(values, ArchipelagoTools.ProgressionId), On(values, "archipelago.deathlink"));

    private async Task<LauncherToolResult> SaveYamlAsync(LauncherToolContext context)
    {
        var slot = Chosen(context.Values, "archipelago.slot");
        if (ArchipelagoTools.SlotProblem(slot) is { } problem) return Result(new(false, problem));
        var path = DefaultYamlPath(slot);
        var intoPlayers = path is not null;
        if (path is null)
        {
            if (context.Owner is null) return Result(new(false, "Archipelago was not found, so there is no Players folder to save into. " + ArchipelagoTools.DownloadHint));
            path = await FileQuestions.Save(context.Owner, "Save your Archipelago player YAML", "Archipelago player files", "yaml", ArchipelagoTools.YamlFileName(slot));
            if (path is null) throw new OperationCanceledException();
            intoPlayers = FindArchipelago() is { } ap && SamePath(Path.GetDirectoryName(path), Path.Combine(ap, "Players"));
        }
        try { ArchipelagoTools.WriteYaml(path, YamlFor(context.Values)); }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException)
        {
            return Result(new(false, $"Could not save {path}: {error.Message}"));
        }
        return Result(new(true, intoPlayers
            ? $"Saved {path}. Next: in the Archipelago Launcher choose Generate. It makes one room from every YAML in its Players folder, so move out any you do not want in this game. Then host the result (Host in the Archipelago Launcher, or upload it on archipelago.gg) and fill in Server and Slot name here."
            : $"Saved {path}. Next: send it to whoever generates the room, or put it in Archipelago's Players folder and choose Generate in the Archipelago Launcher."));
    }

    /// <summary>The password the test sends: the row's new text, or the stored one when the row only says one is saved.</summary>
    public static string TestPassword(IReadOnlyDictionary<string, JsonElement> values, string gameFolder)
    {
        var typed = Chosen(values, PasswordId);
        return typed == PasswordStored ? NativeConfig.StoredPassword(gameFolder) : typed;
    }

    private async Task<LauncherToolResult> TestConnectionAsync(LauncherToolContext context)
    {
        string password;
        try { password = TestPassword(context.Values, ToolGameFolder(context)); }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException or InvalidOperationException or FormatException or InvalidDataException)
        {
            return Result(new(false, "Could not read the saved password (" + error.Message + "). Type the room's password in the Password row again."));
        }
        context.Progress?.Report(new OperationProgress("Connecting to " + Chosen(context.Values, "archipelago.server").Trim() + "..."));
        var outcome = await ArchipelagoTools.TestConnectionAsync(Chosen(context.Values, "archipelago.server"), Chosen(context.Values, "archipelago.slot"),
            password, ArchipelagoTools.ConnectTimeout, context.CancellationToken);
        if (outcome.Ok && !InRoom(context.Values))
            outcome = outcome with { Message = outcome.Message + " Archipelago is Off: turn it On on this page, then press Play." };
        return Result(outcome);
    }

    private Task<LauncherToolResult> NextStepsAsync(LauncherToolContext context) =>
        Task.FromResult(Result(new(true, NextSteps(context.Values, ToolGameFolder(context)))));

    /// <summary>Each step of an Archipelago game with where it stands, and the first one still to do.</summary>
    public string NextSteps(IReadOnlyDictionary<string, JsonElement> values, string gameFolder)
    {
        var ap = FindArchipelago();
        var source = ArchipelagoTools.WorldSource(gameFolder);
        var installed = ap is null ? null : Path.Combine(ap, "custom_worlds", ArchipelagoTools.WorldFile);
        var worldCurrent = installed is not null && File.Exists(installed) && File.Exists(source)
            && File.ReadAllBytes(installed).AsSpan().SequenceEqual(File.ReadAllBytes(source));
        var slot = Chosen(values, "archipelago.slot").Trim();
        var slotProblem = ArchipelagoTools.SlotProblem(slot);
        var yaml = ap is null || slotProblem is not null ? null : Path.Combine(ap, "Players", ArchipelagoTools.YamlFileName(slot));
        var yamlSaved = yaml is not null && File.Exists(yaml);
        var on = InRoom(values);

        var steps = new List<(bool Done, string Text)>
        {
            (slotProblem is null, "1. Slot name: " + (slotProblem is null ? slot + "." : slotProblem)),
            (ap is not null, "2. Archipelago: " + (ap is null ? "not found on this computer. " + ArchipelagoTools.DownloadHint : "found in " + ap + ".")),
            (worldCurrent, "3. Breath of Fire III in Archipelago: " + (installed is null ? "install Archipelago first."
                : worldCurrent ? "installed and up to date."
                : File.Exists(installed) ? "an older copy is installed. Press " + ApInstallTitle + "."
                : "not installed yet. Press " + ApInstallTitle + ".")),
            (yamlSaved, "4. Player YAML: " + (yamlSaved ? "saved in Archipelago's Players folder. Generate in the Archipelago Launcher and host the room (Host, or upload it on archipelago.gg)."
                : "press " + ApYamlTitle + ", then Generate in the Archipelago Launcher and host the room.")),
            (false, "5. Room: enter the Server the room page shows (now " + Chosen(values, "archipelago.server").Trim() + "), then press " + ApTestTitle + "."),
            (on, "6. Archipelago is " + (on ? "On: press Play to join the room." : "Off: turn it On on this page, then press Play.")),
        };
        var next = steps.FirstOrDefault(step => !step.Done).Text ?? steps[^1].Text;
        return "Next: " + next[3..] + "\n\n"
            + "Joining a room someone else generates? Send them your player YAML (" + ApYamlTitle + ") and this game's world, " + source + "; then only steps 1, 5 and 6 are yours.\n\n"
            + string.Join("\n", steps.Select(step => step.Text));
    }
}
