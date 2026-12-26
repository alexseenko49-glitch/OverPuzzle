using OverPuzzle.Core;
using OverPuzzle.Web.Puzzles;

namespace OverPuzzle.Web.Engine;

public enum Screen { None, Puzzle, Reward, BagFull, Portal, Victory, Help, Pause, ConfirmNew }
public sealed record PuzzleRun(PuzzleInfo Info, Action Done, Action? Leave, string LeaveText);

/// <summary>Ход игры: связывает правила, сцену и окна.</summary>
public sealed class GameUi
{
    const string SaveKey = "overpuzzle_save_2";
    public static readonly Dictionary<Item, (string Name, string Text)> Items = new()
    {
        [Item.Knight] = ("Подкова коня", "3 хода конём: можно перепрыгивать стены и уходить вбок."),
        [Item.Bishop] = ("Митра слона", "3 хода слоном по диагонали, до 7 клеток."),
        [Item.Rook] = ("Башня ладьи", "3 хода ладьёй по прямой, до 7 клеток."),
        [Item.Queen] = ("Корона ферзя", "2 хода ферзём в любую сторону."),
        [Item.Shield] = ("Щит короля", "Один раз спасёт, когда тебя съедят, а нападавший рассыплется."),
        [Item.Hint] = ("Лампа", "Подсказка в любой головоломке. Нажимается внутри неё."),
        [Item.Key] = ("Ключ 64", "Открывает любую головоломку без решения. Нажимается внутри неё.")
    };
    static readonly Dictionary<char, string> Form = new() { ['n'] = "конь", ['b'] = "слон", ['r'] = "ладья", ['q'] = "ферзь" };
    static readonly Item[] Pool = [Item.Knight, Item.Knight, Item.Bishop, Item.Rook, Item.Queen, Item.Shield, Item.Shield, Item.Hint, Item.Key];

    public Game Game { get; private set; } = new();
    public Scene Scene { get; } = new();
    public List<Move> Moves { get; private set; } = [];
    public bool Playing { get; private set; }
    public bool Busy => _busy > 0;
    public bool Eye { get; private set; } = Bridge.Get("op_eye") != "0";
    public bool HasSave { get; private set; }
    public int Selected { get; private set; } = -1;
    public Screen Open { get; private set; }
    public PuzzleRun? Puzzle { get; private set; }
    public Item[] Gifts { get; private set; } = [];
    public Item Found { get; private set; }
    public int Stage { get; private set; }
    public string Toast { get; private set; } = "";
    public bool ToastOn { get; private set; }
    public event Action? Changed;

    HashSet<Cell> _threats = [];
    int _busy, _toastId, _lastChest = -1; double _now, _lastKey; Action? _then;

    public GameUi() { HasSave = Game.Load(Bridge.Get(SaveKey)) is { Won: false, Stats.Steps: > 0 }; }
    public static string FormName(char c) => Form[c];
    void Notify() => Changed?.Invoke();
    async void Later(int ms, Action a) { await Task.Delay(ms); a(); Notify(); }
    async void Hold(int ms) { _busy++; await Task.Delay(ms); _busy--; }
    public async void Say(string s, int ms = 2600) { int id = ++_toastId; Toast = s; ToastOn = true; Notify(); await Task.Delay(ms); if (id == _toastId) { ToastOn = false; Notify(); } }
    public void Store() { if (Playing) Bridge.Set(SaveKey, Game.Save()); }

    public void Refresh() { Moves = Playing ? Game.Moves() : []; _threats = Eye ? Game.Threats() : []; Notify(); }
    public void Frame(double now)
    {
        if (!Playing) return;
        if (Open == Screen.None && _now > 0) Game.Stats.Seconds += Math.Min(0.1, (now - _now) / 1000);
        _now = now; Scene.Draw(Game, now, Moves, _threats, Busy);
    }

    // ---- ввод
    public void Tap(double x, double y)
    {
        if (!Playing || Open != Screen.None) return;
        if (Selected >= 0) { Selected = -1; Notify(); }
        var c = Scene.ToCell(x, y); if (Moves.Find(m => m.X == c.X && m.Y == c.Y) is { } mv) Act(mv);
    }
    public bool Key(string code, bool repeat)
    {
        if (code == "Escape") { if (Open != Screen.None) Dismiss(); else if (Playing) Show(Screen.Pause); return true; }
        if (!Playing || Open != Screen.None) return false;
        if (code == "Space") { if (!repeat) WaitTurn(); return true; }
        if (code.StartsWith("Digit") && code[5] is >= '1' and <= '4') { int i = code[5] - '1'; if (Selected == i && CanUse(i)) Use(i); else Pick(i); return true; }
        if (code == "KeyV") { ToggleEye(); return true; }
        if (code == "KeyM") { ToggleSound(); return true; }
        int dx = code switch { "ArrowUp" or "KeyW" => 0, "KeyQ" or "ArrowLeft" or "KeyA" => -1, "KeyE" or "ArrowRight" or "KeyD" => 1, _ => 9 };
        if (dx == 9) return false;
        if (repeat && _now - _lastKey < 150) return true;
        if (Moves.Find(m => m.X == Game.P.X + dx && m.Y == Game.P.Y + 1) is not { } mv) return true;
        if (repeat && _threats.Contains(new(mv.X, mv.Y))) return true;    // при удержании не бежать под удар
        _lastKey = _now; Act(mv); return true;
    }

    // ---- ход
    void Act(Move m) { if (!Busy && Playing && !Game.Won) { Selected = -1; Run(Game.Play(m)); } }
    public void WaitTurn() { if (!Busy && Playing && !Game.Won && Game.Phase == Phase.World) Run(Game.Wait()); }
    void Run(List<GameEvent> ev)
    {
        int hold = 0; bool saved = ev.Exists(e => e.Kind == Ev.Shield);
        foreach (var e in ev) switch (e.Kind)
        {
            case Ev.Gate: OpenGate(e.Id); return;
            case Ev.Exit: Enter(); return;
            case Ev.Move: Scene.Hop(); Synth.Play("step"); break;
            case Ev.Take: Synth.Play("take"); Scene.Burst(e.At.X, e.At.Y, Scene.Dark, 30, true); Scene.AddRing(e.At.X, e.At.Y, Scene.White); Scene.Shake(0.35); if (e.EnPassant) Say("Взятие на проходе!"); break;
            case Ev.Black: Scene.HopEnemy(e.Id); hold = 130; Later(110, () => Synth.Play("black")); break;
            case Ev.Nap: Say("Чёрная пешка уснула. Её можно съесть по диагонали"); break;
            case Ev.Shield: Scene.Burst(e.At.X, e.At.Y, Scene.CGold, 34); Scene.Shake(0.5); Synth.Play("take"); Say("Щит короля спас тебя!"); hold = 300; break;
            case Ev.Caught when !saved:
                Scene.Burst(e.At.X, e.At.Y, Scene.Ivory, 44, true, 1.3); Scene.AddRing(e.At.X, e.At.Y, Scene.CRed); Scene.Die(); Synth.Play("dead"); hold = 780;
                string who = e.Piece switch { 'p' => "съела пешка", 'r' => "съела ладья", 'n' => "съел конь", 'b' => "съел слон", 'q' => "съел ферзь", _ => "съел король" };
                Later(250, () => Say(e.EnPassant ? "Тебя взяли на проходе. Возвращаемся к привалу" : $"Тебя {who}. Возвращаемся к привалу")); break;
            case Ev.Form: Say("Ты снова пешка"); break;
            case Ev.Chest: Hold(300); Later(290, () => OpenChest(-1)); break;
            case Ev.Win: Hold(720); Later(700, Win); break;
        }
        if (hold > 0) Hold(hold);
        var p = Game.P;
        if (Game.Phase == Phase.Board && p.Y == 7) Say("Доска закончилась… но впереди что-то светится. Шагни дальше!", 4200);
        else if (Game.Phase == Phase.World && p.Y > 0 && p.Y == World.CheckpointRow(p.Y) && ev.Exists(e => e.Kind == Ev.Move) && !ev.Exists(e => e.Kind == Ev.Respawn)) { Scene.AddRing(p.X, p.Y, Scene.CGold); Say("Привал: теперь возвращаться сюда", 1700); }
        Refresh(); Store();
    }
    async void Flash(Action go)
    {
        _busy++; Bridge.Fade(1); Synth.Play("portal"); await Task.Delay(520);
        go(); Scene.Snap(Game, 0.5); Refresh(); Store(); Bridge.Fade(0); await Task.Delay(350); _busy--;
    }
    void Enter() { Flash(() => Refresh()); Later(900, () => Say("Открытый мир шахмат. Дойди до последней горизонтали!", 4000)); }

    // ---- инвентарь
    public bool CanUse(int i) => i >= 0 && Game.Phase == Phase.World && Game.Bag[i] is { } t && t is not (Item.Hint or Item.Key);
    public void Pick(int i) { Selected = Selected == i || Game.Bag[i] is null ? -1 : i; Synth.Play("tick"); Notify(); }
    public void Drop(int i) { Game.Bag[i] = null; Selected = -1; Store(); Notify(); }
    public void Use(int i)
    {
        if (Busy || Game.Bag[i] is not { } it || !Game.UseItem(i)) return;
        Selected = -1; Synth.Play("item"); Scene.Burst(Game.P.X, Game.P.Y, it == Item.Shield ? Scene.CGold : Scene.CTeal, 26); Scene.AddRing(Game.P.X, Game.P.Y, Scene.CTeal);
        Say(it == Item.Shield ? "Щит короля защищает тебя" : $"Теперь ты {Form[Game.P.Form]} на {Game.P.Left} хода"); Refresh(); Store();
    }
    Item[] Loot(int n) { var r = new HashSet<Item>(); while (r.Count < n) r.Add(Pool[Random.Shared.Next(Pool.Length)]); return [.. r]; }
    void Give(Item it, Action? then)
    {
        if (Game.AddItem(it)) { Synth.Play("item"); Say("Получено: " + Items[it].Name); Refresh(); Store(); then?.Invoke(); return; }
        Found = it; _then = then; Show(Screen.BagFull);
    }
    public void Replace(int i) { if (i >= 0) { Game.Bag[i] = Found; Synth.Play("item"); } Close(); Refresh(); Store(); var t = _then; _then = null; t?.Invoke(); }

    // ---- окна
    public void Show(Screen s) { Open = s; Notify(); }
    public void Close() { Open = Screen.None; Puzzle = null; Notify(); }
    /// <summary>Esc или крестик. Награду и портал случайно закрыть нельзя.</summary>
    public void Dismiss()
    {
        if (Open == Screen.Puzzle) { var l = Puzzle?.Leave; Close(); l?.Invoke(); }
        else if (Open is Screen.Help or Screen.Pause or Screen.ConfirmNew) Close();
    }
    public void OpenChest(int i)
    {
        if (i < 0) do i = Random.Shared.Next(PuzzleInfo.Chests.Length); while (i == _lastChest); _lastChest = i;
        void End(bool ok) { Game.CloseChest(ok); Scene.Burst(Game.P.X, Game.P.Y, Scene.CGold, ok ? 40 : 8); Refresh(); Store(); if (ok) Give(Loot(1)[0], null); }
        Puzzle = new(PuzzleInfo.Chests[i], () => End(true), () => End(false), "Уйти без награды"); Show(Screen.Puzzle);
    }
    void OpenGate(int k)
    {
        Synth.Play("tick"); Stage = k;
        Puzzle = new(PuzzleInfo.Gates[k], () =>
        {
            Game.SolveGate(k); int x = Game.P.X, y = World.GateRow(k); Scene.Burst(x, y, Scene.CTeal, 60, false, 1.4); Scene.AddRing(x, y, Scene.CTeal); Scene.Shake(0.5); Scene.Portal = new(x, y);
            Refresh(); Store(); Hold(700); Later(650, () => { Gifts = Loot(2); Show(Screen.Reward); });
        }, null, "Отойти"); Show(Screen.Puzzle);
    }
    public void TakeGift(Item it) { Close(); Give(it, () => Show(Screen.Portal)); }
    public void Way(bool portal) { Close(); Scene.Portal = null; if (portal) Flash(() => Game.Portal(Stage)); else Refresh(); }
    void Win()
    {
        Synth.Play("win"); int[] c = [Scene.CGold, Scene.CTeal, Scene.White];
        for (int i = 0; i < 6; i++) { int n = i; Later(n * 260 + 1, () => Scene.Burst(Game.P.X + Random.Shared.Next(-3, 4), Game.P.Y - Random.Shared.Next(3), c[n % 3], 40, false, 1.6)); }
        HasSave = false; Show(Screen.Victory);
    }

    // ---- меню
    public void Begin(bool fresh)
    {
        Close(); Synth.Music(); Synth.Play("ok");
        var g = fresh ? null : Game.Load(Bridge.Get(SaveKey)); Game = g is { Won: false } ? g : new Game(); Game.Unstick();
        Playing = true; Scene.Portal = null; Scene.Snap(Game, 0.6); Refresh(); Store();
        if (Game is { Phase: Phase.Board, P.Y: 1 }) Say("Ты пешка на e2. Нажми на светящуюся клетку и дойди до e8", 4500);
    }
    public void ToMenu() { Store(); Close(); HasSave = !Game.Won && Game.Stats.Steps > 0; Playing = false; Notify(); }
    public void ToggleEye() { Eye = !Eye; Bridge.Set("op_eye", Eye ? "1" : "0"); Refresh(); Say(Eye ? "Клетки под ударом видны" : "Клетки под ударом скрыты", 1400); }
    public void ToggleSound() { Synth.Toggle(); Notify(); }
}
