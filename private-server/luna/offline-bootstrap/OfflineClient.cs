using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;
using CefSharp;
using CefSharp.Handler;
using CefSharp.WinForms;

static class LunaMenu
{
    static readonly System.Drawing.Color Ink=System.Drawing.Color.FromArgb(14,31,48);
    static readonly System.Drawing.Color Gold=System.Drawing.Color.FromArgb(255,207,119);
    static string key;
    static Uri url;

    static string Send(string command) {
        using(var client=new System.Net.WebClient()) {
            client.Proxy=null;
            client.Headers.Add("X-Luna-Desktop",key);
            client.Encoding=System.Text.Encoding.UTF8;
            return client.UploadString(url,command);
        }
    }
    static void Queue(string command) {
        try { Send(command); }
        catch(Exception) { MessageBox.Show("Verifique a conexão com o Luna antes de tentar outra vez.","S1 Luna"); }
    }
    public static MenuStrip Build(Form owner,Uri origin) {
        url=new Uri(origin,"desktop");key=Environment.GetEnvironmentVariable("LUNA_MENU_KEY");
        Environment.SetEnvironmentVariable("LUNA_MENU_KEY",null);
        MenuStrip bar=new MenuStrip{BackColor=Ink,ForeColor=Gold,Renderer=new ToolStripProfessionalRenderer()};
        bar.Font=new System.Drawing.Font("Segoe UI",9,System.Drawing.FontStyle.Bold);
        bar.Items.Add("Limpar chat",null,delegate {
            if(MessageBox.Show("Apagar o histórico desta conta neste computador?","S1 Luna",MessageBoxButtons.YesNo)==DialogResult.Yes)Queue("/limpar");
        });
        if (!String.IsNullOrEmpty(key)) {
            bool redeemed=Environment.GetEnvironmentVariable("LUNA_WELCOME_REDEEMED")=="1";
            var welcome=new ToolStripMenuItem(redeemed?"Prêmio resgatado":"Prêmio inicial");
            welcome.Enabled=!redeemed;
            welcome.Click+=delegate {
                welcome.Enabled=false;
                var request=new System.ComponentModel.BackgroundWorker();
                request.DoWork+=delegate(object sender,System.ComponentModel.DoWorkEventArgs e) {
                    e.Result=Send("/presente");
                };
                request.RunWorkerCompleted+=delegate(object sender,System.ComponentModel.RunWorkerCompletedEventArgs e) {
                    request.Dispose();
                    if (owner.IsDisposed) return;
                    string result=e.Error==null?(string)e.Result:null;
                    string message;
                    if (result=="CLAIMED" || result=="GEAR" || result=="REDEEMED") {
                        welcome.Text="Prêmio resgatado";
                        message=result=="CLAIMED"
                            ?"Itachi [Oriental] está na reserva. A mochila recebeu quatro conjuntos e 200 Pacotes de Força."
                            :result=="GEAR"?"A mochila recebeu quatro conjuntos para sua equipe."
                            :"O prêmio inicial já foi resgatado nesta conta.";
                    } else {
                        welcome.Enabled=true;
                        message=result??"Não foi possível confirmar o resgate. Tente novamente.";
                    }
                    MessageBox.Show(owner,message,"Prêmio inicial do Luna");
                };
                request.RunWorkerAsync();
            };
            bar.Items.Add(welcome);
        }
        return bar;
    }
}

sealed class LunaForm : Form
{
    [System.Runtime.InteropServices.DllImport("user32.dll")]
    private static extern bool RegisterHotKey(IntPtr window, int id, uint modifiers, uint key);
    [System.Runtime.InteropServices.DllImport("user32.dll")]
    private static extern bool UnregisterHotKey(IntPtr window, int id);
    private bool registered;
    private long lastReload;
    public Action ReloadClient;
    protected override void OnActivated(EventArgs e) {
        base.OnActivated(e);
        if (!registered) registered=RegisterHotKey(Handle, 8, 0x4000, (uint)Keys.F8);
    }
    protected override void OnDeactivate(EventArgs e) {
        if (registered) UnregisterHotKey(Handle,8);
        registered=false;
        base.OnDeactivate(e);
    }
    protected override void WndProc(ref Message m) {
        if (m.Msg==0x0312 && m.WParam.ToInt32()==8 && ReloadClient!=null) {
            long now=Stopwatch.GetTimestamp();
            if(now-lastReload>=5*Stopwatch.Frequency) {
                lastReload=now;
                ReloadClient();
            }
            return;
        }
        base.WndProc(ref m);
    }
}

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
                using (var form = new LunaForm())
                using (var browser = new ChromiumWebBrowser(address.AbsoluteUri))
                {
                    form.Text = "Luna   |   F8 para recarregar a interface";
                    form.ReloadClient = delegate { browser.Load(address.AbsoluteUri); };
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
                    form.MainMenuStrip = LunaMenu.Build(form,address);
                    form.Controls.Add(form.MainMenuStrip);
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
