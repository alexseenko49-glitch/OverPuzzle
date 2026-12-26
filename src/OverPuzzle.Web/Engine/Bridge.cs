using System.Runtime.InteropServices.JavaScript;
using System.Runtime.Versioning;
using OverPuzzle.Core;

namespace OverPuzzle.Web.Engine;

/// <summary>Связь с браузером: рисование, звук, память, ввод.</summary>
[SupportedOSPlatform("browser")]
public static partial class Bridge
{
    [JSImport("load", "shim")] public static partial void Load(string names);
    [JSImport("draw", "shim")] public static partial void Draw([JSMarshalAs<JSType.MemoryView>] Span<double> commands);
    [JSImport("start", "shim")] public static partial Task Start();
    [JSImport("get", "shim")] public static partial string? Get(string key);
    [JSImport("set", "shim")] public static partial void Set(string key, string value);
    [JSImport("fade", "shim")] public static partial void Fade(double opacity);
    [JSImport("canFull", "shim")] public static partial bool CanFull();
    [JSImport("full", "shim")] public static partial void Full();
    [JSImport("volume", "shim")] public static partial void Volume(double v);
    [JSImport("sound", "shim")] public static partial void Sound(string name, int rate, [JSMarshalAs<JSType.MemoryView>] Span<double> samples);
    [JSImport("play", "shim")] public static partial bool PlaySound(string name, bool loop);

    public static GameUi? Ui;
    [JSExport] public static void Frame(double ms) => Ui?.Frame(ms);
    [JSExport] public static void Resize(double w, double h, double dpr) => Ui?.Scene.Resize(w, h, dpr);
    [JSExport] public static void Tap(double x, double y) => Ui?.Tap(x, y);
    [JSExport] public static void Zoom(double k) => Ui?.Scene.ZoomBy(k);
    [JSExport] public static bool Key(string code, bool repeat) => Ui?.Key(code, repeat) ?? false;
    [JSExport] public static void Hidden() => Ui?.Store();

    // проверки в браузере (адрес с #dev)
    [JSExport] public static string DevState() => Ui is not { } u ? "{}" : $$"""{"phase":"{{u.Game.Phase}}","x":{{u.Game.P.X}},"y":{{u.Game.P.Y}},"form":"{{u.Game.P.Form}}","won":{{(u.Game.Won ? "true" : "false")}},"gate":{{u.Moves.FirstOrDefault(m => m.Gate >= 0)?.Gate ?? -1}},"moves":{{u.Moves.Count}},"opened":[{{string.Join(',', u.Game.Opened)}}],"busy":{{(u.Busy ? "true" : "false")}},"puzzles":{{u.Game.Stats.Puzzles}},"ms":{{u.Scene.AvgMs.ToString("0.00")}}}""";
    [JSExport] public static void DevGo(int x, int y) { if (Ui is { } u) { u.Game.Teleport(x, y); u.Scene.Snap(u.Game); u.Refresh(); } }
    [JSExport] public static void DevBag(string s) { if (Ui is { } u) { var a = s.Split(','); for (int i = 0; i < 4; i++) u.Game.Bag[i] = i < a.Length && Enum.TryParse<Item>(a[i], out var t) ? t : null; u.Refresh(); } }
    [JSExport] public static void DevChest(int i) => Ui?.OpenChest(i);
    [JSExport] public static void DevCalm() { if (Ui is { } u) { u.Game.Enemies.Clear(); u.Refresh(); } }
    [JSExport] public static string DevQueens(string s) => string.Join(',', Riddles.SolveQueens(s.Split(','))!);
}
