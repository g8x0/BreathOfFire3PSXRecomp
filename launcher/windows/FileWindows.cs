/// <summary>The Windows file windows for the memory card tools.</summary>
internal static class FileWindows
{
    public static void Use()
    {
        FileQuestions.Open = (owner, title, kind, extensions) =>
        {
            using var window = new OpenFileDialog { Title = title, Filter = $"{kind}|{string.Join(";", extensions.Select(e => "*." + e))}|All files|*.*" };
            return Task.FromResult(window.ShowDialog(owner as IWin32Window) == DialogResult.OK ? window.FileName : null);
        };
        FileQuestions.Save = (owner, title, kind, extension, name) =>
        {
            using var window = new SaveFileDialog { Title = title, Filter = $"{kind}|*.{extension}", DefaultExt = extension, FileName = name };
            return Task.FromResult(window.ShowDialog(owner as IWin32Window) == DialogResult.OK ? window.FileName : null);
        };
        FileQuestions.Folder = (owner, title) =>
        {
            using var window = new FolderBrowserDialog { Description = title, UseDescriptionForTitle = true };
            return Task.FromResult(window.ShowDialog(owner as IWin32Window) == DialogResult.OK ? window.SelectedPath : null);
        };
    }
}
