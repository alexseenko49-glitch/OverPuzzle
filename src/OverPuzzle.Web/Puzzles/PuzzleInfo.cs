using OverPuzzle.Core;
using OverPuzzle.Web.Engine;
using Microsoft.AspNetCore.Components;

namespace OverPuzzle.Web.Puzzles;

public sealed record PuzzleInfo(string Title, Type View, string? From = null)
{
    const string Edit = "из эдита «Шахматы 64»", New = "новая";
    public static readonly PuzzleInfo[] Gates =
    [
        new("Мат в 2 хода", typeof(GateOpera), Edit), new("Цезарь говорит", typeof(GateCaesar), Edit), new("Нули и единицы", typeof(GateBinary), Edit),
        new("Книга фигур", typeof(GateCodex), Edit), new("P.S. и числа", typeof(GateNumbers), Edit), new("позиция.txt", typeof(GateImpostor), Edit),
        new("Разбитый знак", typeof(GateJigsaw), New), new("Восемь ферзей", typeof(GateQueens), New), new("Прогулка коня", typeof(GateKnight), New), new("Печать 64", typeof(GateSeal), Edit)
    ];
    public static readonly PuzzleInfo[] Chests =
    [
        new("Мат в 1 ход", typeof(ChestMate)), new("Конь спешит", typeof(ChestHurry)), new("Память доски", typeof(ChestMemory)),
        new("Погаси доску", typeof(ChestLights)), new("Сколько клеток?", typeof(ChestCount)), new("Найди пары", typeof(ChestPairs))
    ];
}

/// <summary>Общее для всех головоломок: ошибки, подсказки, вспышки клеток.</summary>
public abstract class PuzzleBase : ComponentBase
{
    [CascadingParameter] public PuzzleHost Host { get; set; } = null!;
    readonly Dictionary<string, string> _fx = [];
    protected bool Finished { get; private set; }

    protected string Fx(string key) => _fx.GetValueOrDefault(key, "");
    protected async void Flash(string key, string cls = "tip", int ms = 650)
    {
        if (_fx.Remove(key)) { StateHasChanged(); await Task.Delay(20); }
        _fx[key] = cls; StateHasChanged(); await Task.Delay(ms);
        if (_fx.GetValueOrDefault(key) == cls) { _fx.Remove(key); StateHasChanged(); }
    }
    protected void Oops(string key = "") { if (Finished) return; Synth.Play("bad"); Flash(key, "oops", 450); }
    protected async void Done(int ms = 250) { if (Finished) return; Finished = true; Synth.Play("ok"); StateHasChanged(); await Task.Delay(ms); Host.Solve(); }
    protected void Say(string s) => Host.Ui.Say(s, 5200);
    protected override void OnInitialized() => Host.SetHint(() => { Hint(); StateHasChanged(); });
    /// <summary>Что показать, когда игрок просит подсказку.</summary>
    protected abstract void Hint();
    protected static string Pic(char p) => $"assets/tex/{(char.IsUpper(p) ? 'w' : 'b')}{char.ToLowerInvariant(p)}.png";
    protected static T[] Shuffled<T>(IEnumerable<T> a) { var r = a.ToArray(); Random.Shared.Shuffle(r); return r; }
    protected static readonly Random Rnd = Random.Shared;
}
