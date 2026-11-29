// eac3tool: merge E-AC-3 streams into one channel-based E-AC-3 (a 5.1 core plus dependent substreams), or check one.
//   eac3tool merge OUT.ec3 LAYOUT CORE.ec3 EXTRA1.ec3 [EXTRA2.ec3 ...]
//     LAYOUT is the channel order of all inputs together, e.g. FL,FR,FC,LFE,SL,SR,FL,FR,TFL,TFR
//   eac3tool check FILE.ec3      decodes it and prints each channel's level
using Cavern.Channels;
using Cavern.Format;
using Cavern.Format.Transcoders;

static class Program {
    static readonly Dictionary<string, ReferenceChannel> names = new() {
        ["FL"] = ReferenceChannel.FrontLeft, ["FR"] = ReferenceChannel.FrontRight, ["FC"] = ReferenceChannel.FrontCenter,
        ["LFE"] = ReferenceChannel.ScreenLFE, ["SL"] = ReferenceChannel.SideLeft, ["SR"] = ReferenceChannel.SideRight,
        ["BL"] = ReferenceChannel.RearLeft, ["BR"] = ReferenceChannel.RearRight,
        ["TFL"] = ReferenceChannel.TopFrontLeft, ["TFR"] = ReferenceChannel.TopFrontRight,
        ["TSL"] = ReferenceChannel.TopSideLeft, ["TSR"] = ReferenceChannel.TopSideRight,
    };

    static int Main(string[] a) {
        if (a.Length >= 4 && a[0] == "merge") return Merge(a[1], a[2], a[3..]);
        if (a.Length == 2 && a[0] == "check") return Check(a[1]);
        Console.Error.WriteLine("usage: eac3tool merge OUT.ec3 LAYOUT CORE.ec3 EXTRA.ec3... | eac3tool check FILE.ec3");
        return 2;
    }

    static int Merge(string output, string layoutText, string[] inputs) {
        ReferenceChannel[] layout = layoutText.Split(',').Select(n => names[n.Trim()]).ToArray();
        // E-AC-3 codes the core in L, C, R, Ls, Rs, LFE order: move the core's channels the way Cavern's own merger does
        if (layout.Length >= 6) {
            var core = new[] { layout[0], layout[2], layout[1], layout[4], layout[5], layout[3] };
            Array.Copy(core, layout, 6);
        }
        Console.WriteLine($"merge: {inputs.Length} streams, {layout.Length} channels -> {output}");
        Stream[] streams = inputs.Select(p => (Stream)File.OpenRead(p)).ToArray();
        var merger = new EnhancedAC3Merger(streams, layout, output);
        long frames = 0;
        var clock = System.Diagnostics.Stopwatch.StartNew();
        while (!merger.ProcessFrame()) {
            if (++frames % 500 == 0) Console.WriteLine($"  {frames} frames ({frames * 1536 / 48000.0:F1} s of audio), {clock.Elapsed.TotalSeconds:F1} s");
        }
        foreach (var s in streams) s.Close();
        Console.WriteLine($"  done: {frames + 1} frames, {new FileInfo(output).Length / 1024} KiB");
        return 0;
    }

    static int Check(string path) {
        Console.WriteLine($"check: decoding {path} with Cavern");
        AudioReader reader = AudioReader.Open(path);
        reader.ReadHeader();
        ReferenceChannel[] channels = reader.GetRenderer().GetChannels();
        float[][] data = reader.ReadMultichannelAfterHeader();
        Console.WriteLine($"  {reader.ChannelCount} channels, {reader.SampleRate} Hz, {reader.Length / (double)reader.SampleRate:F2} s");
        for (int c = 0; c < data.Length; c++) {
            double sum = 0, peak = 0;
            foreach (float x in data[c]) { sum += x * x; peak = Math.Max(peak, Math.Abs(x)); }
            double rms = Math.Sqrt(sum / Math.Max(1, data[c].Length));
            string name = c < channels.Length ? channels[c].ToString() : "?";
            Console.WriteLine($"  {name,-16} rms {20 * Math.Log10(rms + 1e-12),7:F1} dBFS   peak {20 * Math.Log10(peak + 1e-12),6:F1} dBFS");
        }
        return 0;
    }
}
