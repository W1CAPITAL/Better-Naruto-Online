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
        using var window = new GameWindow(args is ["--check"]);
        Application.Run(window);
        return window.ExitCode;
    }
}

internal sealed class GameWindow : Form
{
    private static readonly Uri Server = new("https://luna-s1.corporacaow1capital.workers.dev/ecos/");
    private readonly WebView2 game = new() { Dock = DockStyle.Fill, Visible = false };
    private readonly Panel statusPanel = new() { Dock = DockStyle.Fill, BackColor = Color.FromArgb(21, 25, 31) };
    private readonly Label statusText = new() { AutoSize = true, MaximumSize = new(420, 0), ForeColor = Color.Wheat };
    private readonly Button retry = new() { Text = "Tentar de novo", AutoSize = true, Visible = false };
    private readonly bool check;
    private readonly string userDataFolder;
    private readonly CancellationTokenSource closing = new();
    private bool started;

    public int ExitCode { get; private set; }

    public GameWindow(bool check)
    {
        this.check = check;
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
        statusText.Text = "Abrindo o Vale da Vigília…";
        statusText.Font = new Font(Font.FontFamily, 13);
        retry.Click += async (_, _) => await StartGameAsync();
        options.Controls.Add(statusText);
        options.Controls.Add(retry);
        statusPanel.Controls.Add(options);
        Controls.Add(game);
        Controls.Add(statusPanel);
    }

    protected override async void OnShown(EventArgs e)
    {
        base.OnShown(e);
        await StartGameAsync();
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
        statusText.Text = "Conectando ao S1 Luna…";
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
                core.NavigationStarting += (_, args) =>
                    args.Cancel = !Uri.TryCreate(args.Uri, UriKind.Absolute, out var destination) ||
                                  destination.Scheme != Server.Scheme || destination.Host != Server.Host ||
                                  destination.Port != Server.Port || destination.AbsolutePath != Server.AbsolutePath;
                core.NewWindowRequested += (_, args) => args.Handled = true;
                core.NavigationCompleted += NavigationComplete;
            }
            game.CoreWebView2!.Navigate(Server.AbsoluteUri);
        }
        catch (Exception error)
        {
            if (!closing.IsCancellationRequested) Fail(error.Message);
        }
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
