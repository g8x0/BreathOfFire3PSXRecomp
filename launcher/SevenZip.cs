using System.Text;

/// <summary>
/// Reads the files in a .7z made with LZMA, LZMA2 or no compression at all, which is how small downloads such as the
/// Definitive Edition come. Everything stays in memory; anything unusual (a password, a filter, a split archive) is refused
/// in words. Written from the public description of the format (7zFormat.txt and lzma-specification.txt, public domain).
/// </summary>
public static class SevenZip
{
    private const int Most = 64 << 20;   // unpacked, all files together

    public static bool Is(ReadOnlySpan<byte> file) => file.StartsWith(new byte[] { 0x37, 0x7A, 0xBC, 0xAF, 0x27, 0x1C });

    private sealed class Folder
    {
        public int Method = -1;                       // 0 copy, 1 LZMA, 2 LZMA2
        public byte[] Settings = Array.Empty<byte>();
        public long Size;
        public int Files = 1;
        public List<long> Sizes = new();
    }

    public static IReadOnlyList<(string Name, byte[] Data)> Read(byte[] file)
    {
        try
        {
            if (!Is(file)) throw Bad();
            var start = new Reader(file, 12);
            long offset = start.Fixed(8), size = start.Fixed(8);
            var header = file.AsSpan(checked((int)(32 + offset)), checked((int)size)).ToArray();
            for (var round = 0; round < 4; round++)
            {
                var reader = new Reader(header, 0);
                var kind = reader.Byte();
                if (kind == 0x01) return Files(reader, file);
                if (kind != 0x17) throw Bad();
                var (at, packed, folders) = Streams(reader);
                if (folders.Count != 1) throw Bad();
                header = Unpack(file, at, packed[0], folders[0]);
            }
            throw Bad();
        }
        catch (Exception error) when (error is IndexOutOfRangeException or ArgumentException or OverflowException) { throw new InvalidDataException("This .7z is damaged.", error); }
    }

    private static InvalidDataException Bad() => new("This .7z is packed in a way the launcher cannot read. Unpack it and add the patch file.");

    private static List<(string, byte[])> Files(Reader r, byte[] file)
    {
        long at = 0; List<long> packed = new(); List<Folder> folders = new();
        var id = r.Byte();
        if (id == 0x04) { (at, packed, folders) = Streams(r); id = r.Byte(); }
        if (id != 0x05) throw Bad();
        var count = r.Count();
        var names = new string[count];
        var empty = new bool[count];
        while ((id = r.Byte()) != 0)
        {
            var end = r.Number() + r.At;
            if (id == 0x11)
            {
                if (r.Byte() != 0) throw Bad();
                for (var i = 0; i < count; i++)
                {
                    var name = new StringBuilder();
                    for (int c; (c = (int)r.Fixed(2)) != 0;) name.Append((char)c);
                    names[i] = name.ToString();
                }
            }
            else if (id == 0x0E) empty = r.Bits(count);
            r.At = checked((int)end);
        }
        var found = new List<(string, byte[])>();
        var next = 0;
        long total = 0;
        for (var f = 0; f < folders.Count; f++)
        {
            if ((total += folders[f].Size) > Most) throw Bad();
            var data = Unpack(file, at, packed[f], folders[f]);
            at += packed[f];
            var from = 0;
            foreach (var size in folders[f].Sizes)
            {
                while (empty[next]) next++;
                found.Add((names[next++] ?? "", data.AsSpan(from, checked((int)size)).ToArray()));
                from += (int)size;
            }
        }
        return found;
    }

    private static (long At, List<long> Packed, List<Folder> Folders) Streams(Reader r)
    {
        long at = 32; var packed = new List<long>(); var folders = new List<Folder>();
        int id;
        while ((id = r.Byte()) != 0)
        {
            if (id == 0x06)
            {
                at = 32 + r.Number();
                var n = r.Count();
                while ((id = r.Byte()) != 0)
                    if (id == 0x09) for (var i = 0; i < n; i++) packed.Add(r.Number());
                    else if (id == 0x0A) Sums(r, n);
                    else throw Bad();
            }
            else if (id == 0x07)
            {
                if (r.Byte() != 0x0B) throw Bad();
                var n = r.Count();
                if (r.Byte() != 0) throw Bad();
                for (var i = 0; i < n; i++) folders.Add(OneFolder(r));
                if (r.Byte() != 0x0C) throw Bad();
                foreach (var folder in folders) folder.Size = r.Number();
                while ((id = r.Byte()) != 0) if (id == 0x0A) Sums(r, n); else throw Bad();
                foreach (var folder in folders) folder.Sizes = new() { folder.Size };
            }
            else if (id == 0x08) Parts(r, folders);
            else throw Bad();
        }
        if (packed.Count < folders.Count) throw Bad();
        return (at, packed, folders);
    }

    private static Folder OneFolder(Reader r)
    {
        if (r.Number() != 1) throw Bad();                     // one method, no filter in front of it
        var flags = r.Byte();
        var method = r.Bytes(flags & 15);
        if ((flags & 0xD0) != 0) throw Bad();
        var settings = (flags & 0x20) != 0 ? r.Bytes(r.Count()) : Array.Empty<byte>();
        return new Folder
        {
            Method = Convert.ToHexString(method) switch { "00" => 0, "030101" => 1, "21" => 2, _ => throw Bad() },
            Settings = settings,
        };
    }

    private static void Parts(Reader r, List<Folder> folders)
    {
        var id = r.Byte();
        if (id == 0x0D) { foreach (var folder in folders) folder.Files = r.Count(); id = r.Byte(); }
        foreach (var folder in folders)
        {
            folder.Sizes = new();
            var left = folder.Size;
            for (var i = 0; i < folder.Files - 1; i++)
            {
                if (id != 0x09) throw Bad();
                folder.Sizes.Add(r.Number());
                left -= folder.Sizes[^1];
            }
            if (left < 0) throw Bad();
            if (folder.Files > 0) folder.Sizes.Add(left);
        }
        if (id == 0x09) id = r.Byte();
        if (id == 0x0A) { Sums(r, folders.Sum(folder => folder.Files)); id = r.Byte(); }   // for some or all of them; a patch is checked by what it makes
        if (id != 0) throw Bad();
    }

    /// <summary>A list of checksums; a patch is recognised by the image it makes, so they are only stepped over.</summary>
    private static void Sums(Reader r, int n)
    {
        var known = r.Byte() != 0 ? n : r.Bits(n).Count(bit => bit);
        r.Bytes(4 * known);
    }

    private static byte[] Unpack(byte[] file, long at, long packed, Folder folder)
    {
        if (folder.Size is < 0 or > Most) throw Bad();
        var input = file.AsSpan(checked((int)at), checked((int)packed)).ToArray();
        var output = new byte[folder.Size];
        switch (folder.Method)
        {
            case 0: input.AsSpan(0, output.Length).CopyTo(output); break;
            case 1:
                if (folder.Settings.Length != 5) throw Bad();
                var lzma = new Lzma(output);
                lzma.Set(folder.Settings[0]);
                lzma.Start(input, 0);
                lzma.Run(output.Length);
                break;
            default: Lzma2(input, output); break;
        }
        return output;
    }

    /// <summary>LZMA2 pieces up to their end mark, or to the end of the input: xdelta leaves its streams open.</summary>
    internal static void Lzma2(byte[] input, byte[] output)
    {
        var lzma = new Lzma(output);
        for (var i = 0; i < input.Length;)
        {
            var control = input[i++];
            if (control == 0) return;
            if (control < 0x80)
            {
                if (control > 2) throw Bad();
                if (control == 1) lzma.Restart();
                var n = (input[i] << 8 | input[i + 1]) + 1;
                i += 2;
                lzma.Copy(input.AsSpan(i, n));
                i += n;
                continue;
            }
            var size = ((control & 0x1F) << 16 | input[i] << 8 | input[i + 1]) + 1;
            var packed = (input[i + 2] << 8 | input[i + 3]) + 1;
            i += 4;
            var reset = control >> 5 & 3;
            if (reset == 3) lzma.Restart();
            if (reset >= 2) lzma.Set(input[i++]);
            else if (reset == 1) lzma.Reset();
            lzma.Start(input, i);
            lzma.Run(size);
            i += packed;
        }
    }

    private sealed class Reader
    {
        private readonly byte[] data;
        public int At;
        public Reader(byte[] data, int at) { this.data = data; At = at; }
        public byte Byte() => data[At++];
        public byte[] Bytes(int n) { var part = data.AsSpan(At, n).ToArray(); At += n; return part; }
        public long Fixed(int n) { long v = 0; for (var i = 0; i < n; i++) v |= (long)data[At++] << 8 * i; return v; }

        /// <summary>The format's own number: the first byte's high bits say how many bytes follow.</summary>
        public long Number()
        {
            int first = data[At++], mask = 0x80;
            long value = 0;
            for (var i = 0; i < 8; i++, mask >>= 1)
            {
                if ((first & mask) == 0) return value | (long)(first & (mask - 1)) << 8 * i;
                value |= (long)data[At++] << 8 * i;
            }
            return value;
        }

        public int Count() { var n = Number(); return n is >= 0 and <= 4096 ? (int)n : throw Bad(); }
        public bool[] Bits(int n)
        {
            var bits = new bool[n];
            for (int i = 0, b = 0, mask = 0; i < n; i++, mask >>= 1)
            {
                if (mask == 0) { b = data[At++]; mask = 0x80; }
                bits[i] = (b & mask) != 0;
            }
            return bits;
        }
    }

    private sealed class Lzma
    {
        private readonly byte[] output;
        private int at, origin, state, lc, lp, pb, rep0, rep1, rep2, rep3;
        private byte[] input = Array.Empty<byte>();
        private int next;
        private uint range, code;
        private ushort[] literal = Array.Empty<ushort>();
        private readonly ushort[] match = new ushort[192], rep = new ushort[12], repG0 = new ushort[12], repG1 = new ushort[12], repG2 = new ushort[12],
            rep0Long = new ushort[192], slot = new ushort[4 * 64], special = new ushort[115], align = new ushort[16];
        private readonly ushort[] length = new ushort[2 + 256 + 256], repLength = new ushort[2 + 256 + 256];

        public Lzma(byte[] output) => this.output = output;

        public void Set(byte settings)
        {
            if (settings >= 225) throw Bad();
            lc = settings % 9; lp = settings / 9 % 5; pb = settings / 45;
            Reset();
        }

        /// <summary>A new dictionary: positions count from here.</summary>
        public void Restart() => origin = at;

        public void Reset()
        {
            literal = new ushort[0x300 << (lc + lp)];
            foreach (var table in new[] { literal, match, rep, repG0, repG1, repG2, rep0Long, slot, special, align, length, repLength }) Array.Fill(table, (ushort)1024);
            state = rep0 = rep1 = rep2 = rep3 = 0;
        }

        public void Start(byte[] from, int offset)
        {
            input = from; next = offset + 1; range = uint.MaxValue; code = 0;
            for (var i = 0; i < 4; i++) code = code << 8 | input[next++];
        }

        public void Copy(ReadOnlySpan<byte> plain) { plain.CopyTo(output.AsSpan(at)); at += plain.Length; }

        private int Bit(ref ushort chance)
        {
            var bound = (range >> 11) * chance;
            int bit;
            if (code < bound) { range = bound; chance += (ushort)(2048 - chance >> 5); bit = 0; }
            else { range -= bound; code -= bound; chance -= (ushort)(chance >> 5); bit = 1; }
            if (range < 1u << 24) { range <<= 8; code = code << 8 | input[next++]; }
            return bit;
        }

        private int Direct(int bits)
        {
            var value = 0;
            while (bits-- > 0)
            {
                range >>= 1;
                var bit = code >= range ? 1 : 0;
                if (bit != 0) code -= range;
                if (range < 1u << 24) { range <<= 8; code = code << 8 | input[next++]; }
                value = value << 1 | bit;
            }
            return value;
        }

        private int Tree(ushort[] table, int from, int bits)
        {
            var m = 1;
            for (var i = 0; i < bits; i++) m = m << 1 | Bit(ref table[from + m]);
            return m - (1 << bits);
        }

        private int Backwards(ushort[] table, int from, int bits)
        {
            int m = 1, value = 0;
            for (var i = 0; i < bits; i++) { var bit = Bit(ref table[from + m]); m = m << 1 | bit; value |= bit << i; }
            return value;
        }

        private int Length(ushort[] table, int place)
        {
            if (Bit(ref table[0]) == 0) return 2 + Tree(table, 2 + place * 8, 3);
            if (Bit(ref table[1]) == 0) return 10 + Tree(table, 2 + 128 + place * 8, 3);
            return 18 + Tree(table, 2 + 256, 8);
        }

        /// <summary>Unpacks <paramref name="count"/> more bytes.</summary>
        public void Run(int count)
        {
            var end = checked(at + count);
            if (end > output.Length) throw Bad();
            while (at < end)
            {
                var place = at - origin & (1 << pb) - 1;
                if (Bit(ref match[state * 16 + place]) == 0)
                {
                    var before = at > origin ? output[at - 1] : 0;
                    var from = 0x300 * (((at - origin & (1 << lp) - 1) << lc) + (before >> 8 - lc));
                    var symbol = 1;
                    if (state >= 7)
                    {
                        int other = output[at - rep0 - 1];
                        do
                        {
                            var want = other >> 7 & 1;
                            other <<= 1;
                            var bit = Bit(ref literal[from + (1 + want << 8) + symbol]);
                            symbol = symbol << 1 | bit;
                            if (bit != want) break;
                        } while (symbol < 0x100);
                    }
                    while (symbol < 0x100) symbol = symbol << 1 | Bit(ref literal[from + symbol]);
                    output[at++] = (byte)symbol;
                    state = state < 4 ? 0 : state < 10 ? state - 3 : state - 6;
                    continue;
                }
                int n;
                if (Bit(ref rep[state]) == 0)
                {
                    rep3 = rep2; rep2 = rep1; rep1 = rep0;
                    n = Length(length, place);
                    state = state < 7 ? 7 : 10;
                    var s = Tree(slot, 64 * Math.Min(n - 2, 3), 6);
                    rep0 = s;
                    if (s >= 4)
                    {
                        var bits = (s >> 1) - 1;
                        rep0 = (2 | s & 1) << bits;
                        if (s < 14) rep0 += Backwards(special, rep0 - s, bits);
                        else rep0 += (Direct(bits - 4) << 4) + Backwards(align, 0, 4);
                    }
                    if (rep0 == -1) return;   // the end marker
                }
                else if (Bit(ref repG0[state]) == 0)
                {
                    if (Bit(ref rep0Long[state * 16 + place]) == 0)
                    {
                        state = state < 7 ? 9 : 11;
                        output[at] = output[at - rep0 - 1];
                        at++;
                        continue;
                    }
                    n = Length(repLength, place);
                    state = state < 7 ? 8 : 11;
                }
                else
                {
                    if (Bit(ref repG1[state]) == 0) (rep0, rep1) = (rep1, rep0);
                    else if (Bit(ref repG2[state]) == 0) (rep0, rep1, rep2) = (rep2, rep0, rep1);
                    else (rep0, rep1, rep2, rep3) = (rep3, rep0, rep1, rep2);
                    n = Length(repLength, place);
                    state = state < 7 ? 8 : 11;
                }
                if (at + n > end) throw Bad();
                for (; n > 0; n--, at++) output[at] = output[at - rep0 - 1];
            }
        }
    }
}
