using System.Text.Json;
using System.Text.Json.Serialization;

namespace OverPuzzle.Core;

public enum Phase { Board, World }
public enum Item { Knight, Bishop, Rook, Queen, Shield, Hint, Key }
public enum Ev { Move, Take, Black, Caught, Respawn, Shield, Form, Chest, Gate, Exit, Nap, Win }

public readonly record struct Cell(int X, int Y);
public sealed record Move(int X, int Y, bool Capture = false, bool EnPassant = false, bool Double = false, bool Chest = false, int Gate = -1, bool Exit = false);
public sealed record GameEvent(Ev Kind, Cell At, Cell From = default, char Piece = 'p', int Id = 0, bool EnPassant = false);

public sealed class Enemy
{
    public int Id { get; set; }
    public char Piece { get; set; }
    public int X { get; set; }
    public int Y { get; set; }
    public Cell Home { get; set; }
    public bool Moved { get; set; }
    [JsonIgnore] public Cell Pos => new(X, Y);
}
public sealed class Player
{
    public int X { get; set; } = 4;
    public int Y { get; set; } = 1;
    public char Form { get; set; } = 'p';
    public int Left { get; set; }
    public int Shield { get; set; }
    [JsonIgnore] public Cell Pos => new(X, Y);
}
public sealed class Stats
{
    public int Steps { get; set; }
    public int Taken { get; set; }
    public int Puzzles { get; set; }
    public int Lost { get; set; }
    public double Seconds { get; set; }
}
public sealed class SaveData
{
    public int Version { get; set; } = 1;
    public Phase Phase { get; set; }
    public Player Player { get; set; } = new();
    public List<Enemy> Enemies { get; set; } = [];
    public List<Cell> Gone { get; set; } = [];
    public List<Cell> Naps { get; set; } = [];
    public List<int> Opened { get; set; } = [];
    public Item?[] Bag { get; set; } = new Item?[4];
    public Stats Stats { get; set; } = new();
    public bool Won { get; set; }
    public int NextId { get; set; } = 1;
}
[JsonSerializable(typeof(SaveData))]
public sealed partial class SaveJson : JsonSerializerContext;

/// <summary>Правила: белая пешка против чёрных фигур, строго по-шахматному, по одному ходу.</summary>
public sealed class Game
{
    static readonly (int, int)[] R = [(1, 0), (-1, 0), (0, 1), (0, -1)], B = [(1, 1), (1, -1), (-1, 1), (-1, -1)],
        N = [(1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1)], Q = [.. R, .. B];
    static (int, int)[] Dirs(char p) => p switch { 'r' => R, 'b' => B, 'n' => N, _ => Q };
    static int Reach(char p) => p is 'b' or 'r' or 'q' ? World.Sight : 1;

    public Random Rnd { get; set; } = new();
    public Phase Phase { get; private set; } = Phase.Board;
    public Player P { get; private set; } = new();
    public Dictionary<Cell, Enemy> Enemies { get; } = [];
    public HashSet<Cell> Gone { get; } = [];
    public HashSet<Cell> Naps { get; } = [];
    public HashSet<int> Opened { get; } = [];
    public Item?[] Bag { get; private set; } = new Item?[4];
    public Stats Stats { get; private set; } = new();
    public bool Won { get; private set; }
    /// <summary>Для тестов: подменить содержимое клетки.</summary>
    public Func<int, int, Tile?>? Override { get; set; }
    Cell? _ep, _epPlayer;
    int _idle, _nextId = 1;

    public Tile At(int x, int y)
    {
        if (Phase == Phase.Board) return x is < 0 or > 7 || y is < 0 or > 7 ? Tile.Void : Tile.Floor;
        if (Override?.Invoke(x, y) is { } o) return o;
        var c = new Cell(x, y);
        if (Enemies.ContainsKey(c)) return Tile.Enemy;
        if (Naps.Contains(c)) return Tile.Sleeper;
        var t = World.BaseCell(x, y);
        return t switch
        {
            Tile.Gate => Opened.Contains(World.StageOf(y)) ? Tile.OpenGate : t,
            Tile.Enemy => Tile.Floor,
            Tile.Floor or Tile.Void => t,
            _ => Gone.Contains(c) ? Tile.Floor : t
        };
    }
    static bool Free(Tile t) => t is Tile.Floor or Tile.OpenGate;
    static bool Prey(Tile t) => t is Tile.Enemy or Tile.Sleeper;

    public List<Move> Moves()
    {
        var res = new List<Move>();
        if (Won) return res;
        int x = P.X, y = P.Y;
        if (P.Form == 'p')
        {
            if (Phase == Phase.Board && y == 7) { if (x == 4) res.Add(new(x, 8, Exit: true)); return res; }
            var a = At(x, y + 1);
            if (a == Tile.Gate) res.Add(new(x, y + 1, Gate: World.StageOf(y + 1)));
            else if (Free(a) || a == Tile.Chest)
            {
                res.Add(new(x, y + 1, Chest: a == Tile.Chest));
                bool start = Phase == Phase.Board ? y == 1 : y == World.CheckpointRow(y);
                if (start && Free(a) && Free(At(x, y + 2))) res.Add(new(x, y + 2, Double: true));
            }
            foreach (int s in (int[])[-1, 1])
            {
                var d = At(x + s, y + 1);
                if (Prey(d)) res.Add(new(x + s, y + 1, true));
                else if (_ep == new Cell(x + s, y + 1) && Free(d)) res.Add(new(x + s, y + 1, true, true));
            }
            return res;
        }
        foreach (var (dx, dy) in Dirs(P.Form))
            for (int i = 1; i <= Reach(P.Form); i++)
            {
                int nx = x + dx * i, ny = y + dy * i;
                var t = At(nx, ny);
                if (t is Tile.Void or Tile.Wall) break;
                if (t == Tile.Gate) { res.Add(new(nx, ny, Gate: World.StageOf(ny))); break; }
                res.Add(new(nx, ny, Prey(t), Chest: t == Tile.Chest));
                if (!Free(t)) break;
            }
        return res;
    }

    /// <summary>Клетки, которые бьёт чёрная фигура.</summary>
    public List<Cell> Attacks(Enemy e)
    {
        var res = new List<Cell>();
        if (e.Piece == 'p')
        {
            if (!World.IsSafeRow(e.Y - 1)) { res.Add(new(e.X - 1, e.Y - 1)); res.Add(new(e.X + 1, e.Y - 1)); }
            return res;
        }
        foreach (var (dx, dy) in Dirs(e.Piece))
            for (int i = 1; i <= Reach(e.Piece); i++)
            {
                int x = e.X + dx * i, y = e.Y + dy * i;
                var t = At(x, y);
                if (t is Tile.Void or Tile.Wall or Tile.Gate || World.IsSafeRow(y)) break;
                res.Add(new(x, y));
                if (!Free(t) || P.Pos == new Cell(x, y)) break;
            }
        return res;
    }
    IEnumerable<Cell> EnemyMoves(Enemy e)
    {
        bool Ok(Cell c) => Free(At(c.X, c.Y)) && c != P.Pos && !World.IsSafeRow(c.Y);
        if (e.Piece != 'p') { foreach (var c in Attacks(e)) if (Ok(c)) yield return c; yield break; }
        var one = new Cell(e.X, e.Y - 1);
        if (!Ok(one)) yield break;
        yield return one;
        var two = new Cell(e.X, e.Y - 2);
        if (!e.Moved && Ok(two)) yield return two;
    }
    public HashSet<Cell> Threats()
    {
        var s = new HashSet<Cell>();
        foreach (var e in Enemies.Values) s.UnionWith(Attacks(e));
        return s;
    }

    /// <summary>Ход игрока, затем ход чёрных. Возвращает события для анимации.</summary>
    public List<GameEvent> Play(Move m)
    {
        var ev = new List<GameEvent>();
        var from = P.Pos; var to = new Cell(m.X, m.Y);
        if (m.Exit) { EnterWorld(); ev.Add(new(Ev.Exit, P.Pos)); return ev; }
        if (m.Gate >= 0) { ev.Add(new(Ev.Gate, to, Id: m.Gate)); return ev; }
        _idle = 0; _ep = _epPlayer = null;
        ev.Add(new(Ev.Move, to, from));
        if (m.EnPassant) { var v = new Cell(m.X, m.Y - 1); Enemies.Remove(v); Stats.Taken++; ev.Add(new(Ev.Take, v, EnPassant: true)); }
        else if (m.Capture)
        {
            char p = Enemies.Remove(to, out var e) ? e.Piece : 'p';
            if (e is null && !Naps.Remove(to)) Gone.Add(to);
            Stats.Taken++; ev.Add(new(Ev.Take, to, Piece: p));
        }
        P.X = m.X; P.Y = m.Y; Stats.Steps++;
        if (m.Double) _epPlayer = new(m.X, m.Y - 1);
        if (P.Form != 'p' && --P.Left <= 0) { P.Form = 'p'; ev.Add(new(Ev.Form, to)); }
        if (Phase == Phase.World && P.Y >= World.H - 1) { Won = true; ev.Add(new(Ev.Win, to)); return ev; }
        if (m.Chest) { ev.Add(new(Ev.Chest, to)); return ev; }
        Black(ev);
        return ev;
    }

    public List<GameEvent> Wait()
    {
        var ev = new List<GameEvent>();
        _ep = _epPlayer = null; _idle++;
        Black(ev);
        if (_idle >= 5) Bore(ev);
        return ev;
    }
    /// <summary>Если долго ждать, сторож впереди засыпает: вечной осады не бывает.</summary>
    void Bore(List<GameEvent> ev)
    {
        _idle = 0;
        var goals = Moves().Select(m => new Cell(m.X, m.Y)).ToHashSet();
        foreach (var e in Enemies.Values.ToArray())
            if (Attacks(e).Any(goals.Contains) || e.Pos == new Cell(P.X, P.Y + 1)) { Enemies.Remove(e.Pos); Naps.Add(e.Pos); ev.Add(new(Ev.Nap, e.Pos)); }
        Unstick(ev);
    }

    void Black(List<GameEvent> ev)
    {
        if (Phase != Phase.World || Won) return;
        var near = Enemies.Values.Where(e => Math.Abs(e.X - P.X) < 11 && Math.Abs(e.Y - P.Y) < 13).ToArray();
        foreach (var e in near)
        {
            bool ep = _epPlayer is not null && P.Form == 'p' && e.Piece == 'p' && e.Y == P.Y && Math.Abs(e.X - P.X) == 1;
            if (!ep && !Attacks(e).Contains(P.Pos)) continue;
            ev.Add(new(Ev.Caught, P.Pos, e.Pos, e.Piece, e.Id, ep));
            if (P.Shield > 0) { P.Shield--; Enemies.Remove(e.Pos); ev.Add(new(Ev.Shield, e.Pos, Piece: e.Piece)); return; }
            Stats.Lost++; Respawn(); ev.Add(new(Ev.Respawn, P.Pos)); return;
        }
        var opts = new List<(Enemy E, Cell C, double W)>();
        foreach (var e in near)
            foreach (var c in EnemyMoves(e))
            {
                double d0 = Math.Sqrt(Sq(e.X - P.X) + Sq(e.Y - P.Y - 2)), d1 = Math.Sqrt(Sq(c.X - P.X) + Sq(c.Y - P.Y - 2));
                opts.Add((e, c, (d1 < d0 ? 2 : 0.6) * (e.Pos == new Cell(P.X, P.Y + 1) ? 12 : 1) / (1 + d0 * 0.15)));
            }
        if (opts.Count > 0)
        {
            double r = Rnd.NextDouble() * opts.Sum(o => o.W);
            var pick = opts[0];
            foreach (var o in opts) if ((r -= o.W) <= 0) { pick = o; break; }
            var (e, c, _) = pick; var from = e.Pos;
            Enemies.Remove(from);
            if (e.Piece == 'p' && from.Y - c.Y == 2) _ep = new(c.X, c.Y + 1);
            e.X = c.X; e.Y = c.Y; e.Moved = true; Enemies[c] = e;
            ev.Add(new(Ev.Black, c, from, e.Piece, e.Id));
        }
        Wake();                    // новые фигуры появляются после хода и сразу съесть не могут
        Unstick(ev);
    }
    static double Sq(double v) => v * v;

    /// <summary>У пешки нет хода? Рядом засыпает чёрная пешка, которую можно съесть.</summary>
    public void Unstick(List<GameEvent>? ev = null)
    {
        if (P.Form != 'p' || Phase != Phase.World || Moves().Count > 0) return;
        int s0 = Rnd.Next(2) * 2 - 1;
        foreach (int s in (int[])[s0, -s0])
            if (At(P.X + s, P.Y + 1) == Tile.Floor) { Cell c = new(P.X + s, P.Y + 1); Naps.Add(c); ev?.Add(new(Ev.Nap, c)); return; }
        foreach (int s in (int[])[s0, -s0])
            if (At(P.X + s, P.Y + 1) == Tile.Wall) { Cell c = new(P.X + s, P.Y + 1); Gone.Add(c); Naps.Add(c); return; }
    }

    /// <summary>Чёрные фигуры появляются рядом с игроком и забываются далеко позади.</summary>
    public void Wake()
    {
        if (Phase != Phase.World) return;
        foreach (var e in Enemies.Values.ToArray())
            if (Math.Abs(e.X - P.X) > 22 || e.Y < P.Y - 12 || e.Y > P.Y + 26) { Enemies.Remove(e.Pos); Gone.Remove(e.Home); }
        for (int x = Math.Max(0, P.X - 10); x <= Math.Min(World.W - 1, P.X + 10); x++)
            for (int s = Math.Max(0, P.Y - 5) / World.Segment; s <= (P.Y + 15) / World.Segment; s++)
            {
                if (World.FeatureAt(x, s) is not { Kind: Tile.Enemy } f) continue;
                Cell c = new(x, f.Y);
                if (Gone.Contains(c) || Enemies.ContainsKey(c) || Naps.Contains(c) || World.BaseCell(x, f.Y) != Tile.Enemy) continue;
                if (Math.Abs(x - P.X) < 3 && Math.Abs(f.Y - P.Y) < 4) continue;
                Gone.Add(c);
                Enemies[c] = new Enemy { Id = _nextId++, Piece = f.Piece, X = x, Y = f.Y, Home = c };
            }
    }

    public void EnterWorld() { Phase = Phase.World; P.X = 4000; P.Y = 0; P.Form = 'p'; P.Left = 0; Wake(); }
    public void SolveGate(int stage) { Opened.Add(stage); Stats.Puzzles++; }
    public void Portal(int stage) { P.Y = stage >= World.Stages - 1 ? World.Last : (stage + 1) * World.StageLength; P.Form = 'p'; P.Left = 0; Clear(); Wake(); }
    public void CloseChest(bool solved) { Gone.Add(P.Pos); if (solved) Stats.Puzzles++; }
    /// <summary>Перенести игрока (нужно тестам и проверкам).</summary>
    public void Teleport(int x, int y) { Phase = Phase.World; P.X = x; P.Y = y; P.Form = 'p'; P.Left = 0; Clear(); Wake(); }
    public void Clear() { Enemies.Clear(); Gone.Clear(); Naps.Clear(); _ep = _epPlayer = null; }
    void Respawn()
    {
        P.Y = World.CheckpointRow(P.Y); P.Form = 'p'; P.Left = 0;
        var chests = Gone.Where(c => World.BaseCell(c.X, c.Y) == Tile.Chest).ToArray();
        Clear(); Gone.UnionWith(chests); Wake();
    }

    public bool AddItem(Item it) { int i = Array.IndexOf(Bag, null); if (i < 0) return false; Bag[i] = it; return true; }
    public bool Spend(Item it) { int i = Array.IndexOf(Bag, it); if (i < 0) return false; Bag[i] = null; return true; }
    public bool UseItem(int i)
    {
        if (Bag[i] is not { } it || Won || Phase == Phase.Board) return false;
        switch (it)
        {
            case Item.Knight: P.Form = 'n'; P.Left = 3; break;
            case Item.Bishop: P.Form = 'b'; P.Left = 3; break;
            case Item.Rook: P.Form = 'r'; P.Left = 3; break;
            case Item.Queen: P.Form = 'q'; P.Left = 2; break;
            case Item.Shield: P.Shield++; break;
            default: return false;     // лампа и ключ работают внутри головоломок
        }
        Bag[i] = null; return true;
    }

    public string Save() => JsonSerializer.Serialize(new SaveData
    {
        Phase = Phase, Player = P, Enemies = [.. Enemies.Values], Gone = [.. Gone], Naps = [.. Naps], Opened = [.. Opened],
        Bag = Bag, Stats = Stats, Won = Won, NextId = _nextId
    }, SaveJson.Default.SaveData);
    public static Game? Load(string? json)
    {
        if (string.IsNullOrEmpty(json)) return null;
        try
        {
            var d = JsonSerializer.Deserialize(json, SaveJson.Default.SaveData);
            if (d is not { Version: 1, Bag.Length: 4 }) return null;
            var g = new Game { Phase = d.Phase, P = d.Player, Bag = d.Bag, Stats = d.Stats, Won = d.Won, _nextId = d.NextId };
            foreach (var e in d.Enemies) g.Enemies[e.Pos] = e;
            g.Gone.UnionWith(d.Gone); g.Naps.UnionWith(d.Naps); g.Opened.UnionWith(d.Opened);
            return g;
        }
        catch (JsonException) { return null; }
    }
}
