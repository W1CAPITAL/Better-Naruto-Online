using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;
using CefSharp;
using CefSharp.Handler;
using CefSharp.WinForms;

sealed class LocalRequests : RequestHandler
{
    private readonly Uri origin;
    public LocalRequests(Uri origin) { this.origin = origin; }

    protected override IResourceRequestHandler GetResourceRequestHandler(
        IWebBrowser control, IBrowser browser, IFrame frame, IRequest request,
        bool navigation, bool download, string initiator, ref bool disableDefaultHandling)
    {
        Uri target;
        if (!Uri.TryCreate(request.Url, UriKind.Absolute, out target) ||
            target.Scheme != origin.Scheme || target.Host != origin.Host || target.Port != origin.Port)
            disableDefaultHandling = true;
        return null;
    }
}

sealed class LocalWindows : ILifeSpanHandler
{
    public bool DoClose(IWebBrowser control, IBrowser browser) { return false; }
    public void OnAfterCreated(IWebBrowser control, IBrowser browser) { }
    public void OnBeforeClose(IWebBrowser control, IBrowser browser) { }
    public bool OnBeforePopup(IWebBrowser control, IBrowser browser, IFrame frame,
        string url, string frameName, WindowOpenDisposition disposition, bool gesture,
        IPopupFeatures features, IWindowInfo window, IBrowserSettings settings,
        ref bool noJavascriptAccess, out IWebBrowser newBrowser)
    {
        newBrowser = null;
        return true;
    }
}

static class OfflineClient
{
    [STAThread]
    static int Main(string[] args)
    {
        Uri address;
        if (args.Length != 1 || !Uri.TryCreate(args[0], UriKind.Absolute, out address) ||
            address.Scheme != "http" || address.Host != "127.0.0.1")
            return 2;
        try
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            string root = Application.StartupPath;
            string logs = Path.GetFullPath(Path.Combine(root, "..", "offline-bootstrap"));
            var settings = new CefSettings();
            settings.CachePath = Path.Combine(logs, "profile", "cache");
            settings.UserDataPath = Path.Combine(logs, "profile", "data");
            settings.BrowserSubprocessPath = Path.Combine(root, "CefSharp.BrowserSubprocess.exe");
            settings.LogFile = Path.Combine(logs, "cef.log");
            string flash = Path.Combine(root, "Plugins", "pepflashplayer32.dll");
            settings.CefCommandLineArgs.Add("ppapi-flash-path", flash);
            settings.CefCommandLineArgs.Add("ppapi-flash-version", FileVersionInfo.GetVersionInfo(flash).FileVersion);
            settings.CefCommandLineArgs.Add("allow-outdated-plugins", "1");
            if (!Cef.Initialize(settings)) throw new InvalidOperationException("CEF initialization failed");
            try
            {
                using (var form = new Form())
                using (var browser = new ChromiumWebBrowser(address.AbsoluteUri))
                {
                    form.Text = "BNO - Inicializacao local do cliente";
                    var usable = Screen.PrimaryScreen.WorkingArea;
                    form.StartPosition = FormStartPosition.CenterScreen;
                    form.ClientSize = new System.Drawing.Size(Math.Min(1280, usable.Width - 20), Math.Min(792, usable.Height - 48));
                    browser.RequestHandler = new LocalRequests(address);
                    browser.LifeSpanHandler = new LocalWindows();
                    browser.BrowserSettings.Plugins = CefState.Enabled;
                    browser.Dock = DockStyle.Fill;
                    browser.ConsoleMessage += (sender, e) =>
                        File.AppendAllText(Path.Combine(logs, "console.log"), e.Level + " " + e.Message + Environment.NewLine);
                    form.Controls.Add(browser);
                    Application.Run(form);
                }
            }
            finally { Cef.Shutdown(); }
            return 0;
        }
        catch (Exception error)
        {
            MessageBox.Show(error.ToString(), "Falha de inicializacao local");
            return 1;
        }
    }
}
