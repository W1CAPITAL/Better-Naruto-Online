using System.Diagnostics;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

namespace Luna.Ecos;

internal static class Program
{
    [STAThread]
    private static int Main(string[] args)
    {
        ApplicationConfiguration.Initialize();
        using var window = new GameWindow(args.Contains("--check"), args.Contains("--offline"), args.Contains("--village"));
        Application.Run(window);
        return window.ExitCode;
    }
}

internal sealed class GameWindow : Form
{
    private static readonly Uri Server = new("https://luna-s1.corporacaow1capital.workers.dev/ecos/");
    private const string Local = "https://solo.luna.invalid/play3d/ecos/index.html";
    private static readonly string Village = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
        "Luna", "Ecos da Brasa", "Aldeia");
    private readonly bool hasVillage = File.Exists(Path.Combine(Village, "aldeia.json"));
    private readonly WebView2 game = new() { Dock = DockStyle.Fill, Visible = false };
    private readonly Panel statusPanel = new() { Dock = DockStyle.Fill, BackColor = Color.FromArgb(21, 25, 31) };
    private readonly Label statusText = new() { AutoSize = true, MaximumSize = new(420, 0), ForeColor = Color.Wheat };
    private readonly Button retry = new() { Text = "Tentar de novo", AutoSize = true, Visible = false };
    private readonly Button online = new() { Text = "Jogar online no S1", AutoSize = true };
    private readonly Button solo = new() { Text = "Jogar offline · Vale da Vigília", AutoSize = true };
    private readonly Button village = new() { Text = "Jogar offline · Vila da Folha", AutoSize = true };
    private bool offline, useVillage;
    private readonly bool check;
    private readonly string userDataFolder;
    private readonly CancellationTokenSource closing = new();
    private bool started;

    public int ExitCode { get; private set; }

    public GameWindow(bool check, bool offline, bool useVillage)
    {
        this.check = check;
        this.offline = offline || useVillage;
        this.useVillage = useVillage;
        ExitCode = check ? 1 : 0;
        var state = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                                 "Luna", "Ecos da Brasa");
        userDataFolder = check ? Path.Combine(Path.GetTempPath(), "Luna-Ecos-" + Guid.NewGuid()) :
                                Path.Combine(state, "WebView");
        Text = "Luna · Ecos da Brasa";
        ClientSize = new(1180, 740);
        MinimumSize = new(800, 540);
        StartPosition = FormStartPosition.CenterScreen;
        WindowState = check ? FormWindowState.Normal : FormWindowState.Maximized;
        ShowInTaskbar = !check;
        Icon = Icon.ExtractAssociatedIcon(Environment.ProcessPath!);
        BackColor = statusPanel.BackColor;

        var options = new FlowLayoutPanel
        {
            AutoSize = true,
            FlowDirection = FlowDirection.TopDown,
            Padding = new Padding(24),
            WrapContents = false
        };
        statusText.Text = "Ecos da Brasa  ·  Escolha onde jogar";
        statusText.Font = new Font(Font.FontFamily, 13);
        retry.Click += async (_, _) => await StartGameAsync();
        options.Controls.Add(statusText);
        foreach (var button in new[] { village, solo, online })
        {
            button.FlatStyle = FlatStyle.Flat;
            button.ForeColor = Color.Wheat;
            button.BackColor = Color.FromArgb(34, 45, 55);
            button.Font = new Font(Font.FontFamily, 11, FontStyle.Bold);
            button.Padding = new Padding(12, 8, 12, 8);
            button.Margin = new Padding(2, 8, 2, 2);
            button.Click += async (_, _) =>
            {
                this.offline = button != online;
                this.useVillage = button == village;
                await StartGameAsync();
            };
            options.Controls.Add(button);
        }
        village.Visible = hasVillage;
        statusPanel.Resize += (_, _) => options.Location = new Point(
            Math.Max(0, (statusPanel.Width - options.Width) / 2),
            Math.Max(0, (statusPanel.Height - options.Height) / 2));
        options.Controls.Add(retry);
        statusPanel.Controls.Add(options);
        Controls.Add(game);
        Controls.Add(statusPanel);
    }

    protected override async void OnShown(EventArgs e)
    {
        base.OnShown(e);
        if (check || offline) await StartGameAsync();
    }

    protected override void OnFormClosed(FormClosedEventArgs e)
    {
        closing.Cancel();
        base.OnFormClosed(e);
    }

    private async Task StartGameAsync()
    {
        if (started) return;
        started = true;
        retry.Visible = false;
        online.Visible = solo.Visible = village.Visible = false;
        statusText.Text = offline ? "Preparando a campanha offline…" : "Conectando ao S1 Luna…";
        try
        {
            if (game.CoreWebView2 is null)
            {
                if (!HasWebView())
                {
                    if (check) throw new InvalidOperationException("Runtime WebView2 ausente.");
                    statusText.Text = "Preparando o WebView2 da Microsoft…";
                    await InstallWebViewAsync(closing.Token);
                }

                var environment = await CoreWebView2Environment.CreateAsync(userDataFolder: userDataFolder);
                if (closing.IsCancellationRequested) return;
                await game.EnsureCoreWebView2Async(environment);
                if (closing.IsCancellationRequested) return;
                var core = game.CoreWebView2 ?? throw new InvalidOperationException("O WebView2 não iniciou.");
                core.Settings.AreDevToolsEnabled = false;
                core.Settings.AreDefaultContextMenusEnabled = false;
                core.Settings.IsWebMessageEnabled = false;
                core.Settings.AreHostObjectsAllowed = false;
                core.AddWebResourceRequestedFilter("https://solo.luna.invalid/*", CoreWebView2WebResourceContext.All);
                core.WebResourceRequested += ServeLocal;
                core.NavigationStarting += (_, args) => args.Cancel = args.Uri != (offline ? Local + (useVillage ? "?village" : "") : Server.AbsoluteUri);
                core.NewWindowRequested += (_, args) => args.Handled = true;
                core.NavigationCompleted += NavigationComplete;
            }
            game.CoreWebView2!.Navigate(offline ? Local + (useVillage ? "?village" : "") : Server.AbsoluteUri);
        }
        catch (Exception error)
        {
            if (!closing.IsCancellationRequested) Fail(error.Message);
        }
    }

    private void ServeLocal(object? sender, CoreWebView2WebResourceRequestedEventArgs args)
    {
        var core = game.CoreWebView2!;
        string name = new Uri(args.Request.Uri).AbsolutePath.TrimStart('/');
        Stream? content = null;
        if (offline)
        {
            if (useVillage && System.Text.RegularExpressions.Regex.IsMatch(name, @"^village/(?:aldeia\.(?:gz|json)|[0-9]+\.webp|[0-9]{8}\.png|portraits\.json|atlas\.png)$"))
            {
                var file = Path.Combine(Village, Path.GetFileName(name));
                if (File.Exists(file)) content = File.OpenRead(file);
            }
            else if (name is "ecos-world.mjs" or "solo.js" or "village.js" or "streets.js" || name.StartsWith("play3d/ecos/", StringComparison.Ordinal))
            {
                var assembly = typeof(GameWindow).Assembly;
                var resource = assembly.GetManifestResourceNames().FirstOrDefault(id => id.Replace('\\','/') == name);
                if (resource != null) content = assembly.GetManifestResourceStream(resource);
            }
        }
        string mime = Path.GetExtension(name) switch {
            ".html" => "text/html; charset=utf-8", ".css" => "text/css",
            ".js" or ".mjs" => "text/javascript", ".json" => "application/json",
            ".webp" => "image/webp", ".png" => "image/png", ".glb" => "model/gltf-binary",
            _ => "application/octet-stream"
        };
        args.Response = core.Environment.CreateWebResourceResponse(content, content == null ? 404 : 200,
            content == null ? "Not Found" : "OK", "Content-Type: " + mime + "\r\nCache-Control: no-store\r\n" +
            "Content-Security-Policy: default-src 'self'; connect-src 'self' blob:; img-src 'self' data: blob:; object-src 'none'");
    }

    private async void NavigationComplete(object? sender, CoreWebView2NavigationCompletedEventArgs args)
    {
        if (closing.IsCancellationRequested) return;
        if (!args.IsSuccess)
        {
            Fail("O S1 Luna demorou a responder. Confira a conexão com a internet e tente de novo.");
            return;
        }
        try
        {
            if (check)
            {
                var result = await game.CoreWebView2!.ExecuteScriptAsync(
                    "Boolean(document.querySelector('#gate') && document.querySelector('#viewport') && " +
                    "document.querySelector('#viewport').getContext('webgl2'))");
                if (offline && result == "true")
                {
                    for (int i = 0; i < 180; i++)
                    {
                        result = await game.CoreWebView2!.ExecuteScriptAsync(
                            "Boolean(document.querySelector('#hud:not([hidden]) #hero')?.textContent && document.documentElement.dataset.solo === 'ready')");
                        if (result == "true") break;
                        await game.CoreWebView2!.ExecuteScriptAsync("if(document.documentElement.dataset.solo==='ready'&&!document.querySelector('#origin').hidden)document.querySelector('[data-path=ember]')?.click()");
                        await Task.Delay(250);
                    }
                }
                ExitCode = result == "true" ? 0 : 1;
                Close();
                return;
            }
            statusPanel.Visible = false;
            game.Visible = true;
            game.Focus();
        }
        catch (Exception error)
        {
            if (!closing.IsCancellationRequested) Fail(error.Message);
        }
    }

    private void Fail(string message)
    {
        if (check)
        {
            Close();
            return;
        }
        statusText.Text = message;
        game.Visible = false;
        statusPanel.Visible = true;
        retry.Visible = true;
        online.Visible = solo.Visible = true;
        village.Visible = hasVillage;
        started = false;
    }

    private static bool HasWebView()
    {
        try
        {
            return !string.IsNullOrWhiteSpace(CoreWebView2Environment.GetAvailableBrowserVersionString());
        }
        catch (WebView2RuntimeNotFoundException)
        {
            return false;
        }
    }

    private static async Task InstallWebViewAsync(CancellationToken token)
    {
        using var bootstrapper = typeof(GameWindow).Assembly.GetManifestResourceStream("MicrosoftEdgeWebview2Setup.exe")
            ?? throw new InvalidOperationException("O WebView2 está ausente. Abra a versão publicada do Luna para instalá-lo.");
        var folder = Directory.CreateTempSubdirectory("Luna-WebView2-");
        var installer = Path.Combine(folder.FullName, "MicrosoftEdgeWebview2Setup.exe");
        try
        {
            await using (var output = File.Create(installer))
                await bootstrapper.CopyToAsync(output, token);
            using var process = Process.Start(new ProcessStartInfo(installer, "/silent /install")
            {
                UseShellExecute = false,
                CreateNoWindow = true
            }) ?? throw new InvalidOperationException("O instalador da Microsoft não iniciou.");
            await process.WaitForExitAsync(token);
            if (!HasWebView())
                throw new InvalidOperationException($"A instalação do WebView2 não terminou (código {process.ExitCode}).");
        }
        finally
        {
            try { File.Delete(installer); folder.Delete(); }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
        }
    }
}
