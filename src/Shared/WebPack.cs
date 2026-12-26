using System.IO.Compression;
using System.Reflection;

namespace OverPuzzle.Shell;

/// <summary>Игра целиком лежит внутри программы в web.zip. Интернет не нужен.</summary>
public static class WebPack
{
    public const string Origin = "https://overpuzzle.example/";
    static readonly Dictionary<string, byte[]> Files = Load();

    static Dictionary<string, byte[]> Load()
    {
        using var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("web.zip") ?? throw new InvalidOperationException("Внутри программы нет web.zip");
        using var z = new ZipArchive(s, ZipArchiveMode.Read);
        var d = new Dictionary<string, byte[]>();
        foreach (var e in z.Entries)
        {
            if (e.Length == 0) continue;
            using var i = e.Open(); using var m = new MemoryStream((int)e.Length); i.CopyTo(m); d[e.FullName.Replace('\\', '/')] = m.ToArray();
        }
        return d;
    }
    public static bool Find(string url, out byte[] data, out string mime)
    {
        var path = Uri.UnescapeDataString(new Uri(url).AbsolutePath).TrimStart('/'); if (path == "") path = "index.html";
        mime = Path.GetExtension(path) switch
        {
            ".html" => "text/html", ".js" => "text/javascript", ".css" => "text/css", ".png" => "image/png", ".wasm" => "application/wasm",
            ".json" or ".webmanifest" => "application/json", ".ttf" => "font/ttf", _ => "application/octet-stream"
        };
        return Files.TryGetValue(path, out data!);
    }
    /// <summary>Самопроверка: нажать «Играть» и сделать ход. Возвращает «Board 2», если всё работает.</summary>
    public const string TestClick = "(function(){var b=document.getElementById('mGo');if(!b||!window.OP)return 'wait';b.click();return 'ok'})()";
    public const string TestState = "(function(){dispatchEvent(new KeyboardEvent('keydown',{code:'ArrowUp'}));var s=OP.state();return s.phase+' '+s.y})()";
}
