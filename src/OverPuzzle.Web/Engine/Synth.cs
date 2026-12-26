namespace OverPuzzle.Web.Engine;

/// <summary>Все звуки и музыка считаются в C#: ни одного чужого файла.</summary>
public static class Synth
{
    const int Rate = 22050;
    public static bool On { get; private set; } = Bridge.Get("op_snd") != "0";
    static bool _music;

    enum Wave { Sine, Triangle, Square, Saw }
    static void Tone(double[] b, double f, double at, double len, double vol, Wave w = Wave.Sine, double to = 0)
    {
        double ph = 0; int s = (int)(at * Rate), n = (int)(len * Rate);
        for (int i = 0; i < n && s + i < b.Length; i++)
        {
            double u = i / (double)n; ph += (to > 0 ? f * Math.Pow(to / f, u) : f) / Rate; double x = ph % 1;
            double v = w switch { Wave.Sine => Math.Sin(x * Math.Tau), Wave.Triangle => 4 * Math.Abs(x - 0.5) - 1, Wave.Square => x < 0.5 ? 0.6 : -0.6, _ => 1.2 * x - 0.6 };
            b[s + i] += v * vol * Math.Min(1, i / 240.0) * Math.Pow(1 - u, 2.2);
        }
    }
    static void Noise(double[] b, double len, double vol, double soft)
    {
        var r = new Random(5); double y = 0; int n = (int)(len * Rate);
        for (int i = 0; i < n && i < b.Length; i++) { y += (r.NextDouble() * 2 - 1 - y) * soft; b[i] += y * vol * Math.Pow(1 - i / (double)n, 2); }
    }
    static void Make(string name, double len, Action<double[]> f)
    {
        var b = new double[(int)(len * Rate)]; f(b); for (int i = 0; i < b.Length; i++) b[i] = Math.Tanh(b[i]) * 0.75; Bridge.Sound(name, Rate, b);
    }
    public static void Prepare()
    {
        Make("step", 0.14, b => { Noise(b, 0.05, 0.55, 0.35); Tone(b, 190, 0, 0.12, 0.35, Wave.Triangle, 110); });
        Make("black", 0.14, b => { Noise(b, 0.05, 0.3, 0.2); Tone(b, 120, 0, 0.12, 0.22, Wave.Triangle, 75); });
        Make("take", 0.3, b => { Noise(b, 0.25, 0.9, 0.55); Tone(b, 260, 0, 0.22, 0.3, Wave.Square, 70); });
        Make("tick", 0.06, b => Tone(b, 880, 0, 0.055, 0.12, Wave.Square));
        Make("bad", 0.3, b => Tone(b, 170, 0, 0.28, 0.26, Wave.Saw, 85));
        Make("ok", 0.9, b => { double[] f = [523, 659, 784, 1047]; for (int i = 0; i < 4; i++) Tone(b, f[i], i * 0.08, 0.55, 0.2); });
        Make("item", 0.55, b => { Tone(b, 659, 0, 0.4, 0.22, Wave.Triangle); Tone(b, 988, 0.09, 0.42, 0.22, Wave.Triangle); });
        Make("dead", 0.8, b => { Tone(b, 300, 0, 0.75, 0.35, Wave.Saw, 50); Noise(b, 0.45, 0.8, 0.2); });
        Make("portal", 1.4, b => { Tone(b, 120, 0, 1.35, 0.3, Wave.Sine, 1200); Noise(b, 1.2, 0.3, 0.6); });
        Make("win", 2.2, b => { double[] f = [523, 659, 784, 1047, 1319, 1568]; for (int i = 0; i < 6; i++) Tone(b, f[i], i * 0.14, 1.3, 0.2, Wave.Triangle); });
        Bridge.Volume(On ? 0.8 : 0);
    }
    /// <summary>Спокойная петля на 19 секунд, запускается при старте игры.</summary>
    public static void Music()
    {
        if (_music) return;
        Make("music", 19.2, b =>
        {
            double[][] ch = [[220, 261.6, 329.6], [174.6, 220, 261.6], [196, 246.9, 293.7], [164.8, 196, 246.9]]; double[] pent = [440, 523.3, 587.3, 659.3, 784, 880]; var r = new Random(64);
            for (int k = 0; k < 8; k++)
            {
                double t = k * 2.4; foreach (var f in ch[k % 4]) Tone(b, f / 2, t, 2.9, 0.07, Wave.Triangle); Tone(b, ch[k % 4][0] / 4, t, 2.4, 0.13);
                for (int i = 0; i < 4; i++) if (r.NextDouble() < 0.6) Tone(b, pent[r.Next(6)], t + i * 0.6, 1.2, 0.05);
            }
        });
        _music = Bridge.PlaySound("music", true);
    }
    public static void Play(string n) { if (On) Bridge.PlaySound(n, false); }
    public static void Toggle() { On = !On; Bridge.Set("op_snd", On ? "1" : "0"); Bridge.Volume(On ? 0.8 : 0); }
}
