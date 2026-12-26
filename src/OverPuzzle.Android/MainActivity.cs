using Android.App;
using Android.Content.PM;
using Android.OS;
using Android.Runtime;
using Android.Util;
using Android.Views;
using Android.Webkit;

namespace OverPuzzle.Shell;

[Activity(Label = "OverPuzzle", MainLauncher = true, Exported = true, Theme = "@android:style/Theme.Material.NoActionBar.Fullscreen", LaunchMode = LaunchMode.SingleTask,
    ConfigurationChanges = ConfigChanges.Orientation | ConfigChanges.ScreenSize | ConfigChanges.ScreenLayout | ConfigChanges.SmallestScreenSize | ConfigChanges.UiMode | ConfigChanges.Keyboard | ConfigChanges.KeyboardHidden | ConfigChanges.Density)]
public sealed class MainActivity : Activity
{
    WebView _web = null!;

    protected override void OnCreate(Bundle? state)
    {
        base.OnCreate(state);
        Window!.AddFlags(WindowManagerFlags.KeepScreenOn);
        _web = new WebView(this); _web.SetBackgroundColor(Android.Graphics.Color.Rgb(11, 13, 28)); _web.OverScrollMode = OverScrollMode.Never;
        var s = _web.Settings; s.JavaScriptEnabled = s.DomStorageEnabled = true; s.MediaPlaybackRequiresUserGesture = false; s.TextZoom = 100;
        _web.SetWebViewClient(new Client()); _web.SetWebChromeClient(new Chrome());
        SetContentView(_web); Immersive();
        bool test = Intent?.GetBooleanExtra("test", false) ?? false;
        _web.LoadUrl(WebPack.Origin + (test ? "#dev" : ""));
        if (test) _ = Test();
    }
    public override void OnWindowFocusChanged(bool hasFocus) { base.OnWindowFocusChanged(hasFocus); if (hasFocus) Immersive(); }
    void Immersive()
    {
#pragma warning disable CA1422, CS0618
        Window!.DecorView.SystemUiFlags = SystemUiFlags.ImmersiveSticky | SystemUiFlags.Fullscreen | SystemUiFlags.HideNavigation | SystemUiFlags.LayoutStable | SystemUiFlags.LayoutFullscreen | SystemUiFlags.LayoutHideNavigation;
#pragma warning restore CA1422, CS0618
    }
    protected override void OnPause() { base.OnPause(); _web.OnPause(); }
    protected override void OnResume() { base.OnResume(); _web.OnResume(); }

    /// <summary>Кнопка «Назад» открывает паузу или закрывает окно. В главном меню выходит из игры.</summary>
#pragma warning disable CA1422, CS0672, CS0618
    public override void OnBackPressed() => _web.EvaluateJavascript("(function(){if(!document.getElementById('hud')&&!document.getElementById('veil'))return 'exit';dispatchEvent(new KeyboardEvent('keydown',{code:'Escape'}));return ''})()", new Result(r => { if (r.Contains("exit")) MoveTaskToBack(true); }));
#pragma warning restore CA1422, CS0672, CS0618

    Task<string> Js(string code) { var t = new TaskCompletionSource<string>(); _web.EvaluateJavascript(code, new Result(r => t.TrySetResult(r))); return t.Task; }
    /// <summary>Самопроверка для сборки: сама нажимает «Играть» и делает ход.</summary>
    async Task Test()
    {
        var r = ""; for (int i = 0; i < 150 && !r.Contains("ok"); i++) { await Task.Delay(1000); r = await Js(WebPack.TestClick); }
        await Task.Delay(4000); await Js(WebPack.TestState); await Task.Delay(2500);
        Log.Info("OverPuzzleTest", "RESULT " + await Js("(function(){var s=OP.state();return s.phase+' '+s.y})()"));
    }

    sealed class Result(Action<string> done) : Java.Lang.Object, IValueCallback { public void OnReceiveValue(Java.Lang.Object? v) => done(v?.ToString() ?? ""); }
    sealed class Chrome : WebChromeClient { public override bool OnConsoleMessage(ConsoleMessage? m) { Log.Info("OverPuzzleTest", $"{m?.LineNumber()}: {m?.Message()}"); return true; } }
    sealed class Client : WebViewClient
    {
        public override WebResourceResponse? ShouldInterceptRequest(WebView? view, IWebResourceRequest? request)
        {
            var url = request?.Url?.ToString();
            if (url is null || !url.StartsWith(WebPack.Origin)) return null;
            return WebPack.Find(url, out var b, out var mime)
                ? new WebResourceResponse(mime, mime.StartsWith("text/") || mime == "application/json" ? "utf-8" : null, new MemoryStream(b))
                : new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", new Dictionary<string, string>(), new MemoryStream([]));
        }
        public override bool ShouldOverrideUrlLoading(WebView? view, IWebResourceRequest? request) => request?.Url?.ToString()?.StartsWith(WebPack.Origin) != true;
    }
}
