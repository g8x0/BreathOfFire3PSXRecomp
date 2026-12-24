using System.Buffers.Binary;
using System.Security.Cryptography;
using System.Text;

/// <summary>Tiny made-up discs: an ISO 9660 track in raw MODE2/2352 sectors that holds only a SYSTEM.CNF, and a cue sheet.</summary>
static class MadeUpDisc
{
    public const int Bytes = 22 * 2352;

    public static byte[] Track(string bootFile, string system = "PLAYSTATION")
    {
        var data = new byte[22][];
        for (var i = 0; i < data.Length; i++) data[i] = new byte[2048];
        var boot = Encoding.ASCII.GetBytes(system == "PLAYSTATION" ? $"BOOT = cdrom:\\{bootFile};1\r\n" : "nothing");
        boot.CopyTo(data[19], 0);
        data[16][0] = 1;
        "CD001"u8.CopyTo(data[16].AsSpan(1));
        Encoding.ASCII.GetBytes(system.PadRight(32)).CopyTo(data[16], 8);
        var root = Record("\0", 18, 2048, 2);
        root.CopyTo(data[16], 156);
        root.CopyTo(data[18], 0);
        Record("SYSTEM.CNF;1", 19, boot.Length, 0).CopyTo(data[18], root.Length);
        var raw = new byte[Bytes];
        for (var i = 0; i < data.Length; i++)
        {
            raw.AsSpan(i * 2352 + 1, 10).Fill(0xff);
            raw[i * 2352 + 15] = 2;
            data[i].CopyTo(raw, i * 2352 + 24);
        }
        return raw;
    }

    private static byte[] Record(string name, int sector, int size, byte flags)
    {
        var record = new byte[(33 + name.Length + 1) & ~1];
        record[0] = (byte)record.Length;
        BinaryPrimitives.WriteInt32LittleEndian(record.AsSpan(2), sector);
        BinaryPrimitives.WriteInt32LittleEndian(record.AsSpan(10), size);
        record[25] = flags;
        record[32] = (byte)name.Length;
        Encoding.Latin1.GetBytes(name).CopyTo(record, 33);
        return record;
    }

    /// <summary>Two tracks and their cue sheet. Returns the cue sheet.</summary>
    public static string Write(string folder, byte[] track)
    {
        Directory.CreateDirectory(folder);
        File.WriteAllBytes(Path.Combine(folder, "one.bin"), track);
        File.WriteAllBytes(Path.Combine(folder, "two.bin"), new byte[4 * 2352]);
        var cue = Path.Combine(folder, "disc.cue");
        File.WriteAllText(cue, "FILE \"one.bin\" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\nFILE \"two.bin\" BINARY\n  TRACK 02 AUDIO\n    INDEX 01 00:00:00\n");
        return cue;
    }

    /// <summary>A game.toml that wants this track.</summary>
    public static string GameToml(byte[] track) =>
        $"[game]\nid = \"SLUS-00422\"\n[prepare_disc]\nknown_sizes = [{track.Length}]\nknown_sha1 = [\"{Convert.ToHexString(SHA1.HashData(track)).ToLowerInvariant()}\"]\n";

    /// <summary>A CHD's header and track list, with no data.</summary>
    public static byte[] Chd(int sectors)
    {
        var text = Encoding.ASCII.GetBytes($"TRACK:1 TYPE:MODE2_RAW SUBTYPE:NONE FRAMES:{sectors} PREGAP:0 PGTYPE:MODE1 PGSUB:NONE POSTGAP:0\0");
        var file = new byte[124 + 16 + text.Length];
        "MComprHD"u8.CopyTo(file);
        BinaryPrimitives.WriteUInt32BigEndian(file.AsSpan(8), 124);
        BinaryPrimitives.WriteUInt32BigEndian(file.AsSpan(12), 5);
        BinaryPrimitives.WriteUInt64BigEndian(file.AsSpan(48), 124);
        "CHT2"u8.CopyTo(file.AsSpan(124));
        BinaryPrimitives.WriteUInt32BigEndian(file.AsSpan(128), 0x01000000u | (uint)text.Length);
        text.CopyTo(file, 140);
        return file;
    }
}
