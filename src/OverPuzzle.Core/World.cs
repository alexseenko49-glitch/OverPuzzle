namespace OverPuzzle.Core;

public enum Tile : byte { Floor, Void, Wall, Gate, OpenGate, Chest, Sleeper, Enemy }

/// <summary>Особенность столбца: стена со спящей пешкой, сундук или чёрная фигура.</summary>
public readonly record struct Feature(Tile Kind, int Y, int Side = 0, char Piece = '\0');

/// <summary>Открытый мир 8000×8000. Он нигде не хранится: каждая клетка вычисляется по координатам.</summary>
public static class World
{
    public const int W = 8000, H = 8000, Stages = 10, StageLength = 800, Gate = 48, Camp = 24, Last = 7944, Segment = 9, Sight = 7;

    /// <summary>Повторяемое «случайное» число от 0 до 1 для клетки.</summary>
    public static double Hash(int a, int b, int c)
    {
        unchecked
        {
            int h = a * 374761393 + b * 668265263 + c * 1274126177;
            h = (h ^ (int)((uint)h >> 13)) * 1274126177;
            h ^= (int)((uint)h >> 16);
            h *= (int)2246822519u;
            h ^= (int)((uint)h >> 13);
            return (uint)h / 4294967296.0;
        }
    }

    public static int StageOf(int y) => Math.Min(Stages - 1, y / StageLength);
    public static int GateRow(int stage) => stage * StageLength + Gate;
    public static bool IsGateRow(int y) => y % StageLength == Gate;
    /// <summary>Привал каждые 24 ряда: сюда возвращаются, если пешку съели.</summary>
    public static int CheckpointRow(int y) => y - y % StageLength % Camp;
    /// <summary>Первые 3 ряда привала безопасны: чёрные туда не заходят и там не бьют.</summary>
    public static bool IsSafeRow(int y) => y >= 0 && y % StageLength % Camp < 3;

    /// <summary>Не больше одной особенности на столбец и 9 рядов, поэтому путь вперёд есть в любом столбце.</summary>
    public static Feature? FeatureAt(int x, int seg)
    {
        int y = seg * Segment + 2 + (int)(Hash(x, seg, 11) * 5), r = y % StageLength;
        if (x < 0 || x >= W || y < 0 || y >= H - 2) return null;
        if (r % Camp < 4 || Math.Abs(r - Gate) < 3) return null;
        double h = Hash(x, seg, 1), hard = Math.Min(1, y / 6000.0);
        if (h < 0.24)
        {
            int side = Hash(x, seg, 2) < 0.5 ? -1 : 1;
            if (x + side < 0 || x + side >= W) side = -side;
            return new Feature(Tile.Wall, y, side);
        }
        if (h < 0.31) return new Feature(Tile.Chest, y);
        double e = h - 0.31, rate = 0.045 + 0.05 * hard;
        char p = e < rate ? 'p' : e < rate * 1.7 ? 'n' : e < rate * 2.1 ? 'b'
            : y > 700 && e < rate * 2.4 ? 'r' : y > 3000 && e < rate * 2.5 ? 'q' : y > 5000 && e < rate * 2.65 ? 'k' : '\0';
        return p == '\0' ? null : new Feature(Tile.Enemy, y, 0, p);
    }

    /// <summary>Что стоит на клетке с самого начала, без учёта сделанных ходов.</summary>
    public static Tile BaseCell(int x, int y)
    {
        if (x < 0 || y < 0 || x >= W || y >= H) return Tile.Void;
        if (IsGateRow(y)) return Tile.Gate;
        int seg = y / Segment;
        if (FeatureAt(x - 1, seg) is { Kind: Tile.Wall, Side: 1 } a && a.Y == y) return Tile.Sleeper;
        if (FeatureAt(x + 1, seg) is { Kind: Tile.Wall, Side: -1 } b && b.Y == y) return Tile.Sleeper;
        return FeatureAt(x, seg) is { } f && f.Y == y ? f.Kind : Tile.Floor;
    }

    /// <summary>Имя клетки, как в шахматах: a, b … z, aa, ab …</summary>
    public static string Name(int x, int y)
    {
        var s = "";
        do { s = (char)('a' + x % 26) + s; x = x / 26 - 1; } while (x >= 0);
        return s + (y + 1);
    }
}
