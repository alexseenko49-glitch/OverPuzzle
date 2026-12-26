using OverPuzzle.Core;
using Xunit;

public class GameTests
{
    static Game World_(int x = 4000, int y = 0) { var g = new Game { Rnd = new Random(1) }; g.EnterWorld(); g.Teleport(x, y); g.Enemies.Clear(); return g; }

    [Fact] public void FromE2ToE8AndIntoTheWorld()
    {
        var g = new Game();
        Assert.Equal([2, 3], g.Moves().Select(m => m.Y));
        g.Play(g.Moves()[1]);
        Assert.Single(g.Moves());
        while (g.P.Y < 7) g.Play(g.Moves()[0]);
        Assert.True(g.Moves()[0].Exit); g.Play(g.Moves()[0]);
        Assert.Equal(Phase.World, g.Phase);
    }
    [Fact] public void PawnTakesOnlyDiagonally()
    {
        var g = World_(100, 830);
        g.Override = (x, y) => (x, y) switch { (100, 831) or (101, 831) => Tile.Enemy, _ => Tile.Floor };
        var m = Assert.Single(g.Moves()); Assert.Equal((101, 831, true), (m.X, m.Y, m.Capture));
    }
    [Fact] public void EnPassant()
    {
        var g = World_(200, 1633); bool done = false;
        for (int seed = 0; seed < 60 && !done; seed++)
        {
            g = World_(200, 1633); g.Rnd = new Random(seed);
            for (int x = 185; x < 216; x++) for (int y = 1620; y < 1660; y++) { g.Gone.Add(new(x, y)); }
            g.Enemies[new(201, 1635)] = new Enemy { Id = 1, Piece = 'p', X = 201, Y = 1635, Home = new(1, 1) };
            g.Wait();
            if (g.Moves().FirstOrDefault(q => q.EnPassant) is not { } m) continue;
            Assert.Equal((201, 1634), (m.X, m.Y)); g.Play(m); Assert.False(g.Enemies.ContainsKey(new(201, 1633))); done = true;
        }
        Assert.True(done);
    }
    [Theory, InlineData('n', 8), InlineData('b', 28), InlineData('r', 28), InlineData('q', 56), InlineData('k', 8)]
    public void PieceMoves(char p, int n) { var g = World_(500, 1500); g.Override = (_, _) => Tile.Floor; g.P.Form = p; Assert.Equal(n, g.Moves().Count); }

    [Fact] public void ShieldSavesOnceThenBackToCamp()
    {
        var g = World_(300, 1610);
        void Put() { g.Enemies.Clear(); g.Enemies[new(301, 1611)] = new Enemy { Id = 1, Piece = 'p', X = 301, Y = 1611, Moved = true, Home = new(1, 1) }; }
        Put(); g.P.Shield = 1; Assert.Contains(g.Wait(), e => e.Kind == Ev.Shield); Assert.Equal(1610, g.P.Y);
        Put(); Assert.Contains(g.Wait(), e => e.Kind == Ev.Respawn); Assert.Equal(1600, g.P.Y);
    }
    [Fact] public void WorldIs8000By8000()
    {
        Assert.Equal(64_000_000, World.W * World.H);
        Assert.Equal(Tile.Void, World.BaseCell(-1, 5)); Assert.Equal(Tile.Void, World.BaseCell(5, 8000));
        for (int k = 0; k < 10; k++) Assert.Equal(Tile.Gate, World.BaseCell(17, World.GateRow(k)));
        Assert.Equal(World.Last, World.CheckpointRow(World.Last));
    }
    [Fact] public void EveryColumnIsPassableWithoutItems()
    {
        var r = new Random(7);
        for (int run = 0; run < 1000; run++)
        {
            int k = run % 10; var g = World_(r.Next(World.W), k * 800); g.Rnd = new Random(run); g.Wake(); int n = 0;
            for (; n < 4000; n++)
            {
                var ms = g.Moves(); if (ms.Any(m => m.Gate == k)) break;
                var th = g.Threats(); var safe = ms.Where(m => !th.Contains(new(m.X, m.Y))).ToList();
                var go = safe.Find(q => q.Capture) ?? safe.FirstOrDefault() ?? (th.Contains(g.P.Pos) ? ms.FirstOrDefault() : null);
                if ((go is null ? g.Wait() : g.Play(go)).Any(e => e.Kind == Ev.Chest)) g.CloseChest(true);
            }
            Assert.True(n < 4000, $"тупик: столбец {g.P.X}, ряд {g.P.Y}");
        }
    }
    [Fact] public void PortalFinishAndSave()
    {
        var g = World_(); g.SolveGate(9); g.Portal(9); Assert.Equal(World.Last, g.P.Y); g.AddItem(Item.Key);
        Assert.Equal(g.Save(), Game.Load(g.Save())!.Save()); Assert.Null(Game.Load("мусор"));
        g.Teleport(4000, 7998); g.Override = (_, _) => Tile.Floor;
        Assert.Contains(g.Play(g.Moves()[0]), e => e.Kind == Ev.Win); Assert.True(g.Won);
    }
    [Fact] public void BagHasFourSlots()
    {
        var g = World_(); foreach (var i in (Item[])[Item.Knight, Item.Key, Item.Hint, Item.Queen]) Assert.True(g.AddItem(i));
        Assert.False(g.AddItem(Item.Rook)); Assert.False(g.UseItem(1)); Assert.True(g.UseItem(0)); Assert.Equal('n', g.P.Form); Assert.True(g.AddItem(Item.Rook));
    }
    [Fact] public void Ciphers()
    {
        Assert.Equal("Qb8+  Nxb8  Rd8#", Riddles.Shift(Riddles.Caesar, 3));
        Assert.Equal(8, Riddles.Numbers.Chunk(2).Select(c => new string(c)).Distinct().Count());
        foreach (var f in (string[][])[["a5", "b1"], ["d8", "g3"], ["c7", "h4"]])
        { var s = Riddles.SolveQueens(f)!; Assert.Equal(8, s.Count); Assert.DoesNotContain(s, a => s.Any(b => a != b && Riddles.QueenHits(a, b))); }
        Assert.Equal(14, Riddles.CountHits('R', 3, 3)); Assert.Equal(2, Riddles.CountHits('N', 0, 0));
    }
}
