using OverPuzzle.Core;

namespace OverPuzzle.Web.Engine;

/// <summary>Камера, частицы и отрисовка мира. Копит команды и отдаёт их холсту одним списком.</summary>
public sealed class Scene
{
    static readonly string[] Names = [.. from c in "wb" from p in "pnbrqk" select $"{c}{p}", "bp_sleep", "wall", "gate", "gate_open", "portal", "chest", "shadow", "tile_gold", "tile_check", "tile_void", "p_spark", "p_dot", "p_shard",
        "tile_l0", "tile_l1", "tile_l2", "tile_l3", "tile_d0", "tile_d1", "tile_d2", "tile_d3"];
    static readonly Dictionary<string, int> Id = Names.Select((n, i) => (n, i)).ToDictionary(q => q.n, q => q.i);
    static readonly int TL = Id["tile_l0"], TD = Id["tile_d0"], Void = Id["tile_void"], Gold = Id["tile_gold"], Check = Id["tile_check"], Shadow = Id["shadow"], Wall = Id["wall"], Gate = Id["gate"], GateOpen = Id["gate_open"], Chest = Id["chest"], Sleep = Id["bp_sleep"], PortalT = Id["portal"];
    public const int CGold = 0xF2C14E, CTeal = 0x26D9C7, CRed = 0xE2434B, CTake = 0xFF783C, White = 0xFFFFFF, Dark = 0x3B3A3D, Ivory = 0xF5F3EA;

    sealed class Vis { public double X, Y, Hop; }
    sealed class Part { public double X, Y, Vx, Vy, R, W, S, L = 1, D; public int C, T; }
    sealed class Ring { public double X, Y, L; public int C; }

    double _w = 800, _h = 600, _dpr = 1, _cell = 80, _zoom = 1, _cz = 1, _cx = 4, _cy = 3, _t0, _shake, _flash, _hx = 4, _hy = 1, _hop, _dead;
    readonly Dictionary<int, Vis> _vis = [];
    readonly List<Part> _parts = [];
    readonly List<Ring> _rings = [];
    readonly Random _r = new();
    readonly Dictionary<Cell, Tile> _base = [];
    double[] _b = new double[16384]; int _n;
    public Cell? Portal { get; set; }
    public double AvgMs { get; private set; }

    public static void LoadTextures() => Bridge.Load(string.Join(',', Names));
    public void Resize(double w, double h, double dpr)
    {
        (_w, _h, _dpr) = (w, h, dpr); bool tall = w < h;
        _cell = Math.Round(Math.Max(44 * dpr, Math.Min(w / (tall ? 7.4 : 13), h / (tall ? 11.5 : 8.6))));
    }
    public void ZoomBy(double k) => _zoom = Math.Clamp(_zoom * k, 0.55, 1.5);
    public void Snap(Game g, double from = 1) { (_hx, _hy, _hop, _cx, _cy) = (g.P.X, g.P.Y, 0, g.P.X, g.P.Y + 2); _vis.Clear(); _cz = from; _dead = 0; }
    public void Hop() => _hop = 1;
    public void HopEnemy(int id) { if (_vis.TryGetValue(id, out var v)) v.Hop = 1; }
    public void Shake(double v) => _shake = Math.Max(_shake, v);
    public void Die() { _dead = 0.75; _flash = 0.55; _shake = 0.9; }
    public void AddRing(int x, int y, int c) => _rings.Add(new() { X = x + 0.5, Y = y + 0.5, C = c });
    public void Burst(double x, double y, int c, int n, bool shards = false, double v = 1)
    {
        for (int i = 0; i < n; i++)
        {
            double a = _r.NextDouble() * Math.Tau, s = (0.6 + _r.NextDouble() * 3) * v;
            _parts.Add(new() { X = x + 0.5, Y = y + 0.5, Vx = Math.Cos(a) * s, Vy = Math.Sin(a) * s + 1.2, R = _r.NextDouble() * 6, W = (_r.NextDouble() - 0.5) * 12, S = 0.1 + _r.NextDouble() * 0.2, D = 0.9 + _r.NextDouble() * 0.9, C = c, T = Id[shards ? "p_shard" : "p_spark"] });
        }
    }
    bool _board;
    /// <summary>Размер клетки. Первая доска 8×8 всегда видна целиком.</summary>
    double S => (_board ? Math.Min(_w / 8.4, _h / 10.2) : _cell * _zoom) * _cz;
    public Cell ToCell(double px, double py) => new((int)Math.Floor((px - _w / 2) / S + _cx + 0.5), (int)Math.Floor((_h / 2 - py) / S + _cy + 0.5));

    void Cmd(params ReadOnlySpan<double> v) { if (_n + v.Length > _b.Length) Array.Resize(ref _b, _b.Length * 2); v.CopyTo(_b.AsSpan(_n)); _n += v.Length; }
    void Img(int id, double x, double y, double w, double a = 1, double h = 0) => Cmd(0, id, x, y, w, h, a);
    void Fill(int c, double a, double x, double y, double w, double h) => Cmd(1, c, a, x, y, w, h);

    Tile At(Game g, int x, int y)
    {
        Cell c = new(x, y);
        if (!_base.TryGetValue(c, out var t)) { if (_base.Count > 6000) _base.Clear(); _base[c] = t = World.BaseCell(x, y); }
        if (g.Naps.Contains(c)) return Tile.Sleeper;
        return t switch { Tile.Floor or Tile.Enemy => Tile.Floor, Tile.Gate => g.Opened.Contains(World.StageOf(y)) ? Tile.OpenGate : t, _ => g.Gone.Contains(c) ? Tile.Floor : t };
    }

    public void Draw(Game g, double now, List<Move> moves, HashSet<Cell>? threats, bool busy)
    {
        long tick = System.Diagnostics.Stopwatch.GetTimestamp();
        double dt = Math.Clamp((now - _t0) / 1000, 0.001, 0.05); _t0 = now; _n = 0;
        bool board = _board = g.Phase == Phase.Board; var p = g.P; double k = 1 - Math.Pow(0.0001, dt);
        if (_dead > 0) { _dead -= dt; if (_dead <= 0) (_hx, _hy) = (p.X, p.Y); } else { _hx += (p.X - _hx) * k; _hy += (p.Y - _hy) * k; }
        _hop = Math.Max(0, _hop - dt * 4.2);
        double lead = _h > _w ? 2.4 : 1.7, ck = 1 - Math.Pow(0.004, dt);
        if (_dead <= 0) { _cx += ((board ? 3.5 : _hx) - _cx) * ck; _cy += ((board ? 3.9 : _hy + lead) - _cy) * ck; }
        _cz += (1 - _cz) * (1 - Math.Pow(0.03, dt)); _shake = Math.Max(0, _shake - dt * 1.6); _flash = Math.Max(0, _flash - dt * 1.5);
        double s = S, ox = _w / 2 - (_cx + 0.5) * s + Math.Sin(now / 17) * _shake * s * 0.12, oy = _h / 2 + (_cy + 0.5) * s + Math.Cos(now / 13) * _shake * s * 0.12, sc = Math.Ceiling(s) + 1, pulse = 0.5 + 0.5 * Math.Sin(now / 240);
        double X(double x) => Math.Round(ox + x * s); double Y(double y) => Math.Round(oy - (y + 1) * s);
        Fill(0x090B18, 1, 0, 0, _w, _h);
        int x0 = (int)Math.Floor(-ox / s), x1 = (int)Math.Ceiling((_w - ox) / s), y0 = (int)Math.Floor((oy - _h) / s), y1 = (int)Math.Ceiling(oy / s), bw = board ? 8 : World.W, bh = board ? 8 : World.H;
        for (int y = y1; y >= y0; y--) for (int x = x0; x <= x1; x++)
        {
            double px = X(x), py = Y(y);
            if (x < 0 || y < 0 || x >= bw || y >= bh) { Img(Void, px, py, sc); if (board && x == 4 && y == 8) Fill(CTeal, 0.28 + 0.18 * Math.Sin(now / 260), px, py, sc, sc); continue; }
            Img(((x + y) % 2 == 0 ? TD : TL) + (int)(World.Hash(x, y, 5) * 4), px, py, sc);
            if (board) continue;
            if (y == World.H - 1) Img(Gold, px, py, sc); else if (y == World.CheckpointRow(y) && !World.IsGateRow(y)) Img(Check, px, py, sc, 0.55);
        }
        if (threats is not null) foreach (var c in threats) if (c.X >= x0 && c.X <= x1 && c.Y >= y0 && c.Y <= y1) Fill(CRed, 0.30, X(c.X), Y(c.Y), sc, sc);
        if (!busy) foreach (var m in moves)
        {
            int c = m.Gate >= 0 || m.Exit ? CGold : m.Capture ? CTake : CTeal; double px = X(m.X), py = Y(m.Y), lw = Math.Max(2, s * 0.045);
            Fill(c, 0.22 + 0.16 * pulse, px, py, sc, sc); Cmd(2, c, 0.65 + 0.35 * pulse, px + lw, py + lw, sc - 2 * lw, sc - 2 * lw, lw);
            if (!m.Capture && m.Gate < 0) Cmd(3, c, 0.85, px + s / 2, py + s / 2, s * (0.10 + 0.02 * pulse));
        }
        // фигуры и предметы: дальние ряды раньше ближних
        var alive = new HashSet<int>(); var byRow = new List<(double Y, Action Do)>();
        foreach (var e in g.Enemies.Values)
        {
            alive.Add(e.Id); if (!_vis.TryGetValue(e.Id, out var v)) _vis[e.Id] = v = new() { X = e.X, Y = e.Y };
            v.X += (e.X - v.X) * k; v.Y += (e.Y - v.Y) * k; v.Hop = Math.Max(0, v.Hop - dt * 4);
            if (v.X > x0 - 1 && v.X < x1 + 1 && v.Y > y0 - 1 && v.Y < y1 + 1) byRow.Add((v.Y, () => Piece(Id["b" + e.Piece], v.X, v.Y, v.Hop, 0.012 * Math.Sin(now / 420 + e.Id))));
        }
        foreach (var id in _vis.Keys.ToArray()) if (!alive.Contains(id)) _vis.Remove(id);
        if (!board) for (int y = Math.Max(0, y0); y <= y1 && y < bh; y++) for (int x = Math.Max(0, x0); x <= x1 && x < bw; x++)
        {
            var t = At(g, x, y); if (t == Tile.Floor) continue; double px = X(x), py = Y(y); int cx = x, cy = y;
            if (t is Tile.Wall or Tile.Gate or Tile.OpenGate) byRow.Add((y, () => Img(t == Tile.Wall ? Wall : t == Tile.Gate ? Gate : GateOpen, px, py, sc)));
            else if (t == Tile.Chest) byRow.Add((y, () => { Fill(CGold, 0.10 + 0.10 * pulse, px, py, sc, sc); Img(Chest, px, py, sc); }));
            else if (t == Tile.Sleeper) byRow.Add((y, () => { Img(Shadow, px, py, sc, 0.7); Img(Sleep, px, py, sc); double q = (now / 1400 + World.Hash(cx, cy, 9)) % 1; Cmd(7, px + s * (0.68 + 0.1 * Math.Sin(q * 6)), py + s * (0.34 - 0.3 * q), s * 0.2, 1 - q); }));
        }
        if (Portal is { } po) byRow.Add((po.Y, () => Cmd(6, PortalT, ox + (po.X + 0.5) * s, oy - (po.Y + 0.5) * s, s * 1.5, now / 700, 1, -1)));
        if (_dead <= 0) byRow.Add((_hy - 0.01, () =>
        {
            double cx = ox + (_hx + 0.5) * s, cy = oy - (_hy + 0.5) * s;
            Cmd(5, p.Form == 'p' ? CGold : CTeal, 0.65, cx, cy, s * (0.62 + 0.05 * pulse));
            Piece(Id["w" + (g.Won ? 'q' : p.Form)], _hx, _hy, _hop, 0.014 * Math.Sin(now / 380));
            if (p.Shield > 0) Cmd(4, CGold, 0.6 + 0.3 * pulse, cx, cy, s * 0.55, s * 0.05);
        }));
        foreach (var (_, act) in byRow.OrderByDescending(q => q.Y)) act();
        void Piece(int id, double x, double y, double hop, double breath)
        {
            double h = hop > 0 ? Math.Sin(Math.PI * hop) : 0, z = s * (1 + 0.12 * h), cx = ox + (x + 0.5) * s, by = oy - (y + 0.5) * s, sy = 1 + breath;
            Img(Shadow, cx - s * 0.5, by - s * 0.5, s, 0.8 - 0.35 * h); Img(id, cx - z / 2, by + s * 0.42 - z * 0.92 * sy - h * s * 0.32, z, 1, z * sy);
        }
        for (int i = _rings.Count; i-- > 0;) { var r = _rings[i]; r.L += dt * 2; if (r.L > 1) { _rings.RemoveAt(i); continue; } Cmd(4, r.C, 1 - r.L, ox + r.X * s, oy - r.Y * s, s * (0.3 + 1.7 * (1 - Math.Pow(1 - r.L, 3))), s * 0.08 * (1 - r.L) + 0.5); }
        for (int i = _parts.Count; i-- > 0;) { var q = _parts[i]; q.L -= dt / q.D; if (q.L <= 0) { _parts.RemoveAt(i); continue; } q.Vy -= 5 * dt; q.X += q.Vx * dt; q.Y += q.Vy * dt; q.R += q.W * dt; Cmd(6, q.T, ox + q.X * s, oy - q.Y * s, q.S * s * 1.3, q.R, Math.Min(1, q.L * 2), q.C); }
        Cmd(8); if (_flash > 0) Fill(CRed, _flash, 0, 0, _w, _h);
        Bridge.Draw(_b.AsSpan(0, _n));
        AvgMs = AvgMs * 0.95 + System.Diagnostics.Stopwatch.GetElapsedTime(tick).TotalMilliseconds * 0.05;
    }
}
