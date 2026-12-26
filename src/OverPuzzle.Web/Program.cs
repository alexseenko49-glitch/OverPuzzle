using System.Runtime.InteropServices.JavaScript;
using Microsoft.AspNetCore.Components.WebAssembly.Hosting;
using OverPuzzle.Web;

await JSHost.ImportAsync("shim", "../js/shim.js");
var b = WebAssemblyHostBuilder.CreateDefault(args);
b.RootComponents.Add<App>("#app");
await b.Build().RunAsync();
