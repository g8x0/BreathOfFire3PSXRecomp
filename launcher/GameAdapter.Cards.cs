using Companion.Launcher.Core;

/// <summary>Memory cards on the Tools page: what is on them, taking one from another emulator, and saving a copy.</summary>
public sealed partial class GameAdapter
{
    private const string CardFiles = "Memory cards";

    public IReadOnlyList<LauncherTool> Tools => new[] { 1, 2 }.SelectMany(card => new[]
    {
        new LauncherTool($"card.{card}.import", $"Memory card {card}: use a card file", $"{Contents(card)} Puts a card from another emulator or a card reader in its place (.mcr, .mcd, .mc, .srm, .gme or .vmp). Your saves are backed up first.",
            context => ImportCard(card, context)),
        new LauncherTool($"card.{card}.export", $"Memory card {card}: save a copy", "Saves this card as a .mcr file that other emulators can open.", context => ExportCard(card, context)),
    }).Concat(ApTools).Concat(PackTools()).Concat(HackTools()).Concat(ReportTools).Where(HostPlatform.Offers).ToArray();

    private string Contents(int card)
    {
        var folder = CurrentFolder(Original);
        if (!Usable(folder)) return "";
        var path = NativeConfig.CardPath(folder, card);
        if (!File.Exists(path)) return "There is no card yet: the game makes one when it starts.";
        try { return List(PlayStationMemoryCard.ReadFile(path)); }
        catch (Exception error) when (error is IOException or InvalidDataException or UnauthorizedAccessException) { return "This card cannot be read. " + error.Message; }
    }

    private static string List(PlayStationMemoryCard card)
    {
        if (card.Saves.Count == 0) return "The card is empty.";
        var saves = card.Saves.Select(save => $"{(save.Title.Length > 0 ? save.Title : save.FileName)} ({Blocks(save.Blocks)})");
        return $"On the card: {string.Join(", ", saves)}. {Blocks(card.UsedBlocks)} of {PlayStationMemoryCard.SaveBlocks} used.";
    }
    private static string Blocks(int count) => count == 1 ? "1 block" : count + " blocks";

    private async Task<LauncherToolResult> ImportCard(int card, LauncherToolContext context)
    {
        var folder = CurrentFolder(context.Profile);
        RequireWritable(folder, "changing a memory card");
        if (await FileQuestions.Open(context.Owner, $"Choose a file for memory card {card}", CardFiles, PlayStationMemoryCard.ReadExtensions.Where(extension => extension != "bin").ToArray()) is not { } picked)
            return LauncherToolResult.Success("Nothing was changed.");
        PlayStationMemoryCard chosen;
        try { chosen = PlayStationMemoryCard.ReadFile(picked); }
        catch (Exception error) when (error is IOException or InvalidDataException or UnauthorizedAccessException) { return LauncherToolResult.Failure("Nothing was changed. " + error.Message); }
        RequireWritable(folder, "changing a memory card");   // the question can stay open for long
        var path = NativeConfig.CardPath(folder, card);
        if (SamePath(picked, path)) return LauncherToolResult.Success("This is already the card the game uses.");
        var backup = SaveBackups.Create(SaveSources(context.Profile), BackupDirectory(context.Profile), automatic: false);
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        var store = new NativeFileStore(path);
        store.Write(chosen.ToBytes(), store.Read().Revision);
        return LauncherToolResult.Success($"Memory card {card} is in place. {List(chosen)}{(backup is null ? "" : " Your earlier saves are on the Saves page.")}");
    }

    private async Task<LauncherToolResult> ExportCard(int card, LauncherToolContext context)
    {
        var path = NativeConfig.CardPath(CurrentFolder(context.Profile), card);
        if (!File.Exists(path)) return LauncherToolResult.Failure("There is no card yet: the game makes one when it starts.");
        PlayStationMemoryCard content;
        try { content = PlayStationMemoryCard.ReadFile(path); }
        catch (Exception error) when (error is IOException or InvalidDataException or UnauthorizedAccessException) { return LauncherToolResult.Failure("This card cannot be read. " + error.Message); }
        if (await FileQuestions.Save(context.Owner, $"Save a copy of memory card {card}", CardFiles, "mcr", $"Breath of Fire III card {card}.mcr") is not { } target)
            return LauncherToolResult.Success("Nothing was saved.");
        if (SamePath(target, path)) return LauncherToolResult.Failure("That is the card the game uses. Choose another name.");
        await File.WriteAllBytesAsync(target, content.ToBytes(), context.CancellationToken);
        await FileQuestions.Saved(target);
        return LauncherToolResult.Success("Saved: " + (HostPlatform.Mobile ? Path.GetFileName(target) : target));
    }
}
