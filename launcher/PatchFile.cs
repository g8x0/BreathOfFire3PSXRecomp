using System.Buffers.Binary;
using System.Text;
using Microsoft.Win32.SafeHandles;

/// <summary>Bytes of a disc track, from files or with a patch laid over them.</summary>
public interface IDiscBytes : IDisposable
{
    long Length { get; }
    void Read(long at, Span<byte> into);
}

/// <summary>One or more files as if they were one: some patches are made for a disc with all its tracks in a single .bin.</summary>
public sealed class DiscFiles : IDiscBytes
{
    private readonly List<(SafeFileHandle File, long Start, long Length)> parts = new();
    public long Length { get; }

    public DiscFiles(params string[] paths)
    {
        try
        {
            foreach (var path in paths)
            {
                var file = File.OpenHandle(path);
                var length = RandomAccess.GetLength(file);
                parts.Add((file, Length, length));
                Length += length;
            }
        }
        catch { Dispose(); throw; }
    }

    public void Read(long at, Span<byte> into)
    {
        foreach (var (file, start, length) in parts)
        {
            if (into.Length == 0) return;
            if (at < start || at >= start + length) continue;
            var part = into[..(int)Math.Min(into.Length, start + length - at)];
            for (var done = 0; done < part.Length;)
            {
                var n = RandomAccess.Read(file, part[done..], at - start + done);
                if (n == 0) throw new EndOfStreamException("Your disc file ended early.");
                done += n;
            }
            at += part.Length;
            into = into[part.Length..];
        }
        if (into.Length > 0) throw new InvalidDataException(PatchFile.OtherDisc);
    }

    public void Dispose() { foreach (var part in parts) part.File.Dispose(); }
}

/// <summary>
/// Reads the patches PlayStation hacks come in: xdelta (VCDIFF, RFC 3284, with the DJW and LZMA packing of xdelta3) and PPF 1 to 3.
/// Nothing is written over the player's disc. Written from the public descriptions of both formats.
/// </summary>
public static class PatchFile
{
    public const string OtherDisc = "This patch is for another version of the disc, or for a disc that was already changed.";
    public static readonly string[] Extensions = { ".xdelta", ".xdelta3", ".vcdiff", ".delta", ".ppf" };

    public static bool IsPatch(ReadOnlySpan<byte> file) => IsDelta(file) || IsPpf(file);
    private static bool IsDelta(ReadOnlySpan<byte> file) => file.Length > 5 && file[0] == 0xD6 && file[1] == 0xC3 && file[2] == 0xC4;
    private static bool IsPpf(ReadOnlySpan<byte> file) => file.Length > 56 && file[0] == 'P' && file[1] == 'P' && file[2] == 'F' && file[3] is (byte)'1' or (byte)'2' or (byte)'3';

    /// <summary>The disc with the patch on it. An xdelta patch is unpacked into <paramref name="temporary"/> first.</summary>
    /// <param name="disc">The disc; it is not closed here.</param>
    public static IDiscBytes Apply(byte[] patch, IDiscBytes disc, string temporary, IProgress<double>? progress, CancellationToken cancel)
    {
        try
        {
            if (IsPpf(patch)) return Ppf(patch, disc);
            if (!IsDelta(patch)) throw new InvalidDataException("This is not a patch the launcher knows. It reads .xdelta and .ppf files.");
            using (var output = new FileStream(temporary, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 20)) Delta(patch, disc, output, progress, cancel);
            return new DiscFiles(temporary);
        }
        catch (Exception error) when (error is IndexOutOfRangeException or ArgumentException or OverflowException) { throw new InvalidDataException("This patch file is damaged.", error); }
    }

    // ------------------------------------------------------------ PPF

    private sealed class Laid(IDiscBytes under, SortedDictionary<long, byte[]> blocks) : IDiscBytes
    {
        public const int Block = 2352;
        public long Length => under.Length;
        public void Read(long at, Span<byte> into)
        {
            under.Read(at, into);
            for (var number = at / Block; number * Block < at + into.Length; number++)
            {
                if (!blocks.TryGetValue(number, out var block)) continue;
                long from = Math.Max(at, number * Block), to = Math.Min(at + into.Length, (number + 1) * Block);
                block.AsSpan((int)(from - number * Block), (int)(to - from)).CopyTo(into[(int)(from - at)..]);
            }
        }
        public void Dispose() { }
    }

    private static IDiscBytes Ppf(byte[] p, IDiscBytes disc)
    {
        var version = p[3] - '0';
        int at = 56, end = p.Length;
        var undo = false;
        long check = -1;
        if (version == 2)
        {
            if (BinaryPrimitives.ReadUInt32LittleEndian(p.AsSpan(56)) is var size && size != disc.Length) throw new InvalidDataException(OtherDisc);
            (check, at) = (0x9320, 60);
        }
        if (version == 3)
        {
            if (p[56] == 0 && p[57] != 0) check = 0x9320;          // 56: 0 for a .bin, 1 for another program's image
            undo = p[58] != 0;
            at = 60;
        }
        if (check >= 0)
        {
            var here = new byte[1024];
            disc.Read(check, here);
            if (!here.AsSpan().SequenceEqual(p.AsSpan(at, 1024))) throw new InvalidDataException(OtherDisc);
            at += 1024;
        }
        if (version > 1)                                               // a text file at the end
        {
            var tail = Encoding.Latin1.GetString(p, Math.Max(at, end - 66000), end - Math.Max(at, end - 66000));
            var mark = tail.LastIndexOf("@BEGIN_FILE_ID.DIZ", StringComparison.Ordinal);
            if (mark >= 0) end = end - tail.Length + mark;
        }
        var blocks = new SortedDictionary<long, byte[]>();
        while (at < end)
        {
            var place = version == 3 ? BinaryPrimitives.ReadInt64LittleEndian(p.AsSpan(at)) : BinaryPrimitives.ReadUInt32LittleEndian(p.AsSpan(at));
            at += version == 3 ? 8 : 4;
            int count = p[at++];
            if (place < 0 || place + count > disc.Length) throw new InvalidDataException(OtherDisc);
            for (var i = 0; i < count; i++)
            {
                var number = (place + i) / Laid.Block;
                if (!blocks.TryGetValue(number, out var block))
                {
                    blocks[number] = block = new byte[Laid.Block];
                    disc.Read(number * Laid.Block, block.AsSpan(0, (int)Math.Min(Laid.Block, disc.Length - number * Laid.Block)));
                }
                block[(place + i) % Laid.Block] = p[at + i];
            }
            at += undo ? 2 * count : count;
        }
        return new Laid(disc, blocks);
    }

    // ------------------------------------------------------------ xdelta

    private const int Most = 1 << 26;                                   // one window: xdelta3 makes 8 MB ones

    private sealed class Reader(byte[] data, int at = 0)
    {
        public int At = at;
        public byte Byte() => data[At++];
        public byte[] Bytes(int n) { var part = data.AsSpan(At, n).ToArray(); At += n; return part; }
        public ReadOnlySpan<byte> Span(int n) { var part = data.AsSpan(At, n); At += n; return part; }
        public bool More => At < data.Length;
        public long Number()
        {
            for (long value = 0; ;)
            {
                var b = Byte();
                value = checked(value << 7 | (long)(b & 127));
                if (b < 128) return value;
            }
        }
        public int Size() { var n = Number(); return n <= Most ? (int)n : throw new InvalidDataException("This patch file is damaged."); }
    }

    private sealed record Window(long Source, long From, int Length, uint? Sum, byte[][] Parts, int Packed);

    private static void Delta(byte[] patch, IDiscBytes disc, Stream output, IProgress<double>? progress, CancellationToken cancel)
    {
        var r = new Reader(patch, 4);
        int flags = r.Byte(), packing = (flags & 1) != 0 ? r.Byte() : 0;
        if ((flags & 2) != 0) throw new InvalidDataException("This patch uses a code table of its own, which the launcher cannot read.");
        if ((flags & 4) != 0) r.Bytes(r.Size());
        var windows = new List<Window>();
        long all = 0;
        while (r.More)
        {
            int kind = r.Byte();
            if ((kind & 2) != 0) throw new InvalidDataException("This patch is made in a way the launcher cannot read.");
            long length = 0, from = 0;
            if ((kind & 1) != 0) (length, from) = (r.Number(), r.Number());
            r.Number();
            var size = r.Size();
            int packed = r.Byte();
            int a = r.Size(), b = r.Size(), c = r.Size();
            uint? sum = (kind & 4) != 0 ? BinaryPrimitives.ReadUInt32BigEndian(r.Span(4)) : null;
            windows.Add(new(length, from, size, sum, new[] { r.Bytes(a), r.Bytes(b), r.Bytes(c) }, packed));
            all += size;
        }
        if (windows.Any(window => window.Packed != 0)) Unpack(windows, packing);
        long done = 0;
        var target = Array.Empty<byte>();
        foreach (var window in windows)
        {
            cancel.ThrowIfCancellationRequested();
            if (target.Length < window.Length) target = new byte[window.Length];
            Build(window, disc, target.AsSpan(0, window.Length));
            if (window.Sum is { } sum && sum != Adler(target.AsSpan(0, window.Length))) throw new InvalidDataException(OtherDisc);
            output.Write(target, 0, window.Length);
            progress?.Report((double)(done += window.Length) / all);
        }
    }

    private static uint Adler(ReadOnlySpan<byte> data)
    {
        uint a = 1, b = 0;
        while (data.Length > 0)
        {
            var part = data[..Math.Min(5552, data.Length)];
            foreach (var x in part) { a += x; b += a; }
            a %= 65521; b %= 65521;
            data = data[part.Length..];
        }
        return b << 16 | a;
    }

    /// <summary>What each of the 256 instruction bytes means: two steps of kind (0 nothing, 1 add, 2 run, 3 copy), size and address mode.</summary>
    private static readonly (byte Kind, byte Size, byte Mode)[] Steps = MakeSteps();

    private static (byte, byte, byte)[] MakeSteps()
    {
        var steps = new List<(byte, byte, byte)>();
        void One(byte kind, int size, int mode) { steps.Add((kind, (byte)size, (byte)mode)); steps.Add(default); }
        One(2, 0, 0);
        for (var size = 0; size < 18; size++) One(1, size, 0);
        for (var mode = 0; mode < 9; mode++) { One(3, 0, mode); for (var size = 4; size < 19; size++) One(3, size, mode); }
        for (var mode = 0; mode < 9; mode++)
            for (var add = 1; add < 5; add++)
                for (var copy = 4; copy < (mode < 6 ? 7 : 5); copy++) { steps.Add((1, (byte)add, 0)); steps.Add((3, (byte)copy, (byte)mode)); }
        for (var mode = 0; mode < 9; mode++) { steps.Add((3, 4, (byte)mode)); steps.Add((1, 1, 0)); }
        return steps.ToArray();
    }

    private static void Build(Window window, IDiscBytes disc, Span<byte> target)
    {
        Reader data = new(window.Parts[0]), steps = new(window.Parts[1]), places = new(window.Parts[2]);
        Span<long> near = stackalloc long[4];
        var same = new long[768];
        int next = 0, at = 0;
        while (steps.More)
        {
            var code = steps.Byte() * 2;
            for (var half = 0; half < 2; half++)
            {
                var (kind, size, mode) = Steps[code + half];
                if (kind == 0) continue;
                var n = size == 0 ? steps.Size() : size;
                var part = target.Slice(at, n);
                if (kind == 1) data.Span(n).CopyTo(part);
                else if (kind == 2) part.Fill(data.Byte());
                else
                {
                    var here = window.Source + at;
                    var from = mode switch { 0 => places.Number(), 1 => here - places.Number(), < 6 => near[mode - 2] + places.Number(), _ => same[(mode - 6) * 256 + places.Byte()] };
                    near[next] = from;
                    next = (next + 1) & 3;
                    same[from % 768] = from;
                    if (from < 0 || from >= here) throw new InvalidDataException("This patch file is damaged.");
                    var old = (int)Math.Min(n, Math.Max(0, window.Source - from));
                    if (old > 0) disc.Read(window.From + from, part[..old]);
                    for (var i = old; i < n; i++) target[at + i] = target[(int)(from + i - window.Source)];
                }
                at += n;
            }
        }
        if (at != target.Length) throw new InvalidDataException("This patch file is damaged.");
    }

    // The three parts of a window can be packed: with xdelta3's own Huffman coder (1), or as three LZMA2 streams that run through all windows (2).

    private static void Unpack(List<Window> windows, int packing)
    {
        if (packing is not (1 or 2)) throw new InvalidDataException("This patch is packed in a way the launcher cannot read.");
        for (var part = 0; part < 3; part++)
        {
            var packed = windows.Where(window => (window.Packed >> part & 1) != 0).Select(window => (window.Parts, new Reader(window.Parts[part]))).Select(item => (item.Parts, Reader: item.Item2, Size: item.Item2.Size())).ToList();
            if (packing == 1)
                foreach (var (parts, reader, size) in packed) parts[part] = Huffman(parts[part], reader.At, size);
            else if (packed.Count > 0)
            {
                var joined = new MemoryStream();
                foreach (var (parts, reader, _) in packed) joined.Write(parts[part], reader.At, parts[part].Length - reader.At);
                var input = joined.ToArray();
                if (input[0] != 0xFD || input[1] != '7') throw new InvalidDataException("This patch is packed in a way the launcher cannot read.");
                var output = new byte[packed.Sum(item => (long)item.Size)];
                SevenZip.Lzma2(input[(12 + (input[12] + 1) * 4)..], output);       // behind the .xz file's header and its block's
                var at = 0;
                foreach (var (parts, _, size) in packed) { parts[part] = output.AsSpan(at, size).ToArray(); at += size; }
            }
        }
    }

    private sealed class Bits(byte[] data, int at)
    {
        private int mask = 256, now;
        public int Bit()
        {
            if (mask == 256) { now = data[at++]; mask = 1; }
            var bit = (now & mask) != 0 ? 1 : 0;
            mask <<= 1;
            return bit;
        }
        public int Take(int n) { var value = 0; while (n-- > 0) value = value << 1 | Bit(); return value; }
    }

    private sealed class Codes
    {
        private readonly int[] first = new int[26], start = new int[26], count = new int[26];
        private readonly List<int> symbols = new();
        public Codes(IReadOnlyList<int> lengths)
        {
            var code = 0;
            for (var length = 1; length < 25; length++)
            {
                (first[length], start[length]) = (code, symbols.Count);
                for (var i = 0; i < lengths.Count; i++) if (lengths[i] == length) symbols.Add(i);
                count[length] = symbols.Count - start[length];
                code = code + count[length] << 1;
            }
        }
        public int Read(Bits bits)
        {
            var code = 0;
            for (var length = 1; length < 25; length++)
            {
                code = code << 1 | bits.Bit();
                if (code - first[length] is var n && n >= 0 && n < count[length]) return symbols[start[length] + n];
            }
            throw new InvalidDataException("This patch file is damaged.");
        }
    }

    /// <summary>Move-to-front values with runs of the first one, as xdelta3 packs its code lengths and group choices.</summary>
    private static List<int> Moved(Bits bits, Codes codes, List<int> order, int count, int skip)
    {
        var values = new List<int>(count);
        int repeat = 0, shift = 0, pending = 0;
        while (values.Count < count)
        {
            if (skip > 0 && values.Count >= skip && values[^skip] == 0) { values.Add(0); continue; }
            if (repeat > 0) { values.Add(order[0]); repeat--; continue; }
            if (pending > 0)
            {
                var value = order[pending];
                order.RemoveAt(pending);
                order.Insert(0, value);
                values.Add(value);
                pending = 0;
                continue;
            }
            var code = codes.Read(bits);
            if (code <= 1) repeat = checked(code + 1 << shift++);
            else (pending, shift) = (code - 1, 0);
        }
        return values;
    }

    private static byte[] Huffman(byte[] data, int at, int size)
    {
        var bits = new Bits(data, at);
        var groups = bits.Take(3) + 1;
        var sector = groups > 1 ? (bits.Take(5) + 1) * 5 : size;
        var lengths = new int[bits.Take(4) + 7];
        for (var i = 0; i < lengths.Length; i++) lengths[i] = bits.Take(4);
        var all = Moved(bits, new(lengths), new() { 0, 4, 5, 6, 7, 8, 9, 10, 3, 11, 2, 12, 13, 1, 14, 15, 16, 17, 18, 19, 20 }, 256 * groups, 256);
        var codes = Enumerable.Range(0, groups).Select(group => new Codes(all.GetRange(256 * group, 256))).ToArray();
        var choice = new List<int> { 0 };
        if (groups > 1)
        {
            var group = new int[groups + 1];
            for (var i = 0; i < group.Length; i++) group[i] = bits.Take(3);
            choice = Moved(bits, new(group), Enumerable.Range(0, groups).ToList(), 1 + (size - 1) / sector, 0);
        }
        var output = new byte[size];
        var done = 0;
        foreach (var group in choice)
            for (var end = Math.Min(size, done + sector); done < end; done++) output[done] = (byte)codes[group].Read(bits);
        return output;
    }
}
