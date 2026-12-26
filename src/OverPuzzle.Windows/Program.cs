using System.Diagnostics;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

namespace OverPuzzle.Shell;

static class Program
{
    [STAThread]
    static int Main(string[] args)
    {
        ApplicationConfiguration.Initialize();
        var w = new GameWindow(args.Length > 1 && args[0] == "--test" ? args[1] : null);
        Application.Run(w);
        return w.ExitCode;
    }
}

sealed class GameWindow : Form
{
    readonly WebView2 _web = new() { Dock = DockStyle.Fill, DefaultBackgroundColor = Color.FromArgb(11, 13, 28) };
    readonly string? _test;
    public int ExitCode { get; private set; }

    public GameWindow(string? test)
    {
        _test = test; Text = "OverPuzzle"; BackColor = Color.FromArgb(11, 13, 28); ClientSize = new Size(1280, 720); MinimumSize = new Size(420, 520);
        StartPosition = FormStartPosition.CenterScreen; Icon = Icon.ExtractAssociatedIcon(Environment.ProcessPath!);
        Controls.Add(_web); Load += async (_, _) => await Start();
    }
    async Task Start()
    {
        try
        {
            var data = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "OverPuzzle");
            var opt = new CoreWebView2EnvironmentOptions("--autoplay-policy=no-user-gesture-required");
            var env = await CoreWebView2Environment.CreateAsync(null, data, opt);
            await _web.EnsureCoreWebView2Async(env);
            var c = _web.CoreWebView2;
            c.Settings.AreDefaultContextMenusEnabled = c.Settings.IsStatusBarEnabled = c.Settings.IsZoomControlEnabled = c.Settings.AreBrowserAcceleratorKeysEnabled = false;
            c.AddWebResourceRequestedFilter(WebPack.Origin + "*", CoreWebView2WebResourceContext.All);
            c.WebResourceRequested += (_, e) => e.Response = WebPack.Find(e.Request.Uri, out var b, out var mime)
                ? env.CreateWebResourceResponse(new MemoryStream(b), 200, "OK", $"Content-Type: {mime}\r\nContent-Length: {b.Length}")
                : env.CreateWebResourceResponse(null, 404, "Not Found", "");
            c.ContainsFullScreenElementChanged += (_, _) => FullScreen(c.ContainsFullScreenElement);
            c.NewWindowRequested += (_, e) => e.Handled = true;
            c.Navigate(WebPack.Origin + (_test is null ? "" : "#dev"));
            if (_test is not null) await Test(c);
        }
        catch (WebView2RuntimeNotFoundException)
        {
            if (_test is null && MessageBox.Show("Для игры нужен компонент Microsoft Edge WebView2. Открыть страницу загрузки?", "OverPuzzle", MessageBoxButtons.YesNo) == DialogResult.Yes)
                Process.Start(new ProcessStartInfo("https://go.microsoft.com/fwlink/p/?LinkId=2124703") { UseShellExecute = true });
            ExitCode = 3; Close();
        }
    }
    void FullScreen(bool on)
    {
        WindowState = FormWindowState.Normal; FormBorderStyle = on ? FormBorderStyle.None : FormBorderStyle.Sizable;
        if (on) WindowState = FormWindowState.Maximized;
    }
    /// <summary>Запуск с --test снимок.png: сам нажимает «Играть», делает ход и сохраняет картинку.</summary>
    async Task Test(CoreWebView2 c)
    {
        var r = ""; for (int i = 0; i < 90 && !r.Contains("ok"); i++) { await Task.Delay(1000); r = await c.ExecuteScriptAsync(WebPack.TestClick); }
        await Task.Delay(2500); await c.ExecuteScriptAsync(WebPack.TestState); await Task.Delay(1200);
        r = await c.ExecuteScriptAsync("(function(){var s=OP.state();return s.phase+' '+s.y})()");
        await using (var f = File.Create(_test!)) await c.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png, f);
        File.WriteAllText(_test + ".txt", r); ExitCode = r.Contains("Board 2") ? 0 : 2; Close();
    }
}
