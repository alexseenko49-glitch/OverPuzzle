namespace OverPuzzle.Core;

/// <summary>Данные и проверки для головоломок «Шахматы 64».</summary>
public static class Riddles
{
    public const string Opera = "4kb1r/p2n1ppp/4q3/4p1B1/4P3/1Q6/PPP2PPP/2KR4";
    public const string Smothered = "5r1k/6pp/7N/8/8/1Q6/8/6K1";
    public const string Caesar = "Te8+  Qae8  Ug8#";
    public const string Numbers = "5132641877532846", NumbersWord = "ПОБЕДИТЬ";
    /// <summary>Мат в один: позиция и все верные ходы.</summary>
    public static readonly (string Fen, string[] Moves)[] MateInOne =
    [
        ("6k1/5ppp/8/8/8/8/5PPP/3R2K1", ["d1d8"]), ("r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR", ["h5f7"]),
        ("7k/8/5NK1/8/8/8/8/R7", ["a1a8", "a1h1"]), ("6rk/6pp/8/6N1/8/8/8/6K1", ["g5f7"]),
        ("rnbqkbnr/ppppp2p/8/5pp1/4P3/2N5/PPPP1PPP/R1BQKBNR", ["d1h5"]), ("4k3/R7/8/8/8/8/8/1R4K1", ["b1b8"]),
        ("3k4/8/3K4/8/8/8/8/6R1", ["g1g8"]), ("kr6/pp6/8/3N4/8/8/8/6K1", ["d5c7"])
    ];

    public static string Sq(int file, int rank) => $"{(char)('a' + file)}{rank + 1}";
    public static (int F, int R) Xy(string s) => (s[0] - 'a', s[1] - '1');
    public static Dictionary<string, char> Fen(string fen)
    {
        var d = new Dictionary<string, char>(); int r = 7;
        foreach (var row in fen.Split('/'))
        {
            int f = 0;
            foreach (char c in row) if (char.IsDigit(c)) f += c - '0'; else d[Sq(f++, r)] = c;
            r--;
        }
        return d;
    }
    public static string Shift(string s, int back) => string.Concat(s.Select(c =>
        c is >= 'A' and <= 'Z' ? (char)('A' + (c - 'A' - back + 26) % 26) : c is >= 'a' and <= 'z' ? (char)('a' + (c - 'a' - back + 26) % 26) : c));
    public static bool KnightNear(string a, string b) { var (f, r) = Xy(a); var (g, q) = Xy(b); return Math.Abs(f - g) * Math.Abs(r - q) == 2; }
    public static bool QueenHits(string a, string b) { var (f, r) = Xy(a); var (g, q) = Xy(b); int x = Math.Abs(f - g), y = Math.Abs(r - q); return x == 0 || y == 0 || x == y; }

    public static List<string>? SolveQueens(IReadOnlyList<string> given)
    {
        var res = new List<string>(given);
        bool Go(int f)
        {
            if (f == 8) return true;
            if (given.Any(s => s[0] == 'a' + f)) return Go(f + 1);
            for (int r = 0; r < 8; r++)
            {
                var s = Sq(f, r);
                if (res.Any(q => QueenHits(q, s))) continue;
                res.Add(s); if (Go(f + 1)) return true; res.RemoveAt(res.Count - 1);
            }
            return false;
        }
        return Go(0) ? res : null;
    }
    /// <summary>За сколько ходов конь дойдёт до цели с каждой клетки доски n×n.</summary>
    public static Dictionary<string, int> KnightDistance(string goal, int n)
    {
        var all = (from f in Enumerable.Range(0, n) from r in Enumerable.Range(0, n) select Sq(f, r)).ToArray();
        var d = new Dictionary<string, int> { [goal] = 0 }; var q = new Queue<string>([goal]);
        while (q.TryDequeue(out var s)) foreach (var t in all) if (!d.ContainsKey(t) && KnightNear(s, t)) { d[t] = d[s] + 1; q.Enqueue(t); }
        return d;
    }
    /// <summary>Сколько клеток бьёт фигура на пустой доске.</summary>
    public static int CountHits(char p, int f, int r)
    {
        int n = 0;
        for (int x = 0; x < 8; x++) for (int y = 0; y < 8; y++)
        {
            int a = Math.Abs(x - f), b = Math.Abs(y - r); if (a + b == 0) continue;
            if (p switch { 'N' => a * b == 2, 'B' => a == b, 'R' => a == 0 || b == 0, _ => a < 2 && b < 2 }) n++;
        }
        return n;
    }
}
