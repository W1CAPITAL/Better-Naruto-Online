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
    public static void OpenHall(LunaForm owner,bool store) {
        if(!owner.Enabled)return;
        if(owner.Panel!=null && owner.Panel(store))return;
        using(var hall=new Hall(Send,store)) {hall.Icon=owner.Icon;hall.ShowDialog(owner);}
    }
    public static void OpenGarden(LunaForm owner) {
        if(!owner.Enabled)return;
        if(owner.Retreat!=null && owner.Retreat())return;
        using(var garden=new Garden(Send)) {garden.Icon=owner.Icon;garden.ShowDialog(owner);}
    }
    public static MenuStrip Build(LunaForm owner,Uri origin) {
        url=new Uri(origin,"desktop");key=Environment.GetEnvironmentVariable("LUNA_MENU_KEY");
        Environment.SetEnvironmentVariable("LUNA_MENU_KEY",null);
        MenuStrip bar=new MenuStrip{BackColor=Ink,ForeColor=Gold,Renderer=new ToolStripProfessionalRenderer()};
        bar.Font=new System.Drawing.Font("Segoe UI",9,System.Drawing.FontStyle.Bold);
        var video = new ToolStripMenuItem("Imagem");
        video.DropDownItems.Add(new ToolStripMenuItem("Tela cheia nativa", null,
            delegate { owner.ToggleFullscreen(); }) { ShortcutKeyDisplayString = "F11" });
        video.DropDownItems.Add("Restaurar janela",null,delegate { owner.RestoreWindow(); });
        bar.Items.Add(video);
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
    private readonly System.Collections.Generic.List<int> registered = new System.Collections.Generic.List<int>();
    private long lastReload;
    private bool fullscreen;
    private System.Drawing.Rectangle savedBounds;
    private FormWindowState savedState;
    public Action ReloadClient;
    public Func<bool,bool> Panel;
    public Func<bool> Retreat;

    public void ToggleFullscreen() {
        if (fullscreen) { RestoreWindow(); return; }
        var screen=Screen.FromControl(this);
        savedState=WindowState;
        savedBounds=WindowState==FormWindowState.Normal ? Bounds : RestoreBounds;
        SuspendLayout();
        try {
            WindowState=FormWindowState.Normal;
            MainMenuStrip.Visible=false;
            FormBorderStyle=FormBorderStyle.None;
            Bounds=screen.Bounds;
            fullscreen=true;
        } finally { ResumeLayout(true); }
        if (ActiveForm == this) BindKey(Keys.Escape);
    }

    public void RestoreWindow() {
        if (!fullscreen) {
            WindowState=FormWindowState.Normal;
            return;
        }
        fullscreen=false;
        if (registered.Remove((int)Keys.Escape)) UnregisterHotKey(Handle,(int)Keys.Escape);
        SuspendLayout();
        try {
            FormBorderStyle=FormBorderStyle.Sizable;
            MainMenuStrip.Visible=true;
            Bounds=savedBounds;
            WindowState=savedState;
        } finally { ResumeLayout(true); }
    }

    protected override void OnShown(EventArgs e) {
        base.OnShown(e);
        if (!fullscreen) ToggleFullscreen();
    }

    protected override bool ProcessCmdKey(ref Message msg, Keys key) {
        if (key==Keys.F7) { LunaMenu.OpenGarden(this); return true; }
        if (key==Keys.F9 || key==Keys.F10) { LunaMenu.OpenHall(this,key==Keys.F10); return true; }
        if (key==Keys.F11) { ToggleFullscreen(); return true; }
        if (key==Keys.Escape && fullscreen) { RestoreWindow(); return true; }
        return base.ProcessCmdKey(ref msg,key);
    }

    private void BindKey(Keys key) {
        int id=(int)key;
        if (!registered.Contains(id) && RegisterHotKey(Handle,id,0x4000,(uint)key)) registered.Add(id);
    }
    private void ReleaseKeys() {
        foreach (int id in registered) UnregisterHotKey(Handle,id);
        registered.Clear();
    }
    protected override void OnActivated(EventArgs e) {
        base.OnActivated(e);
        BindKey(Keys.F7);
        BindKey(Keys.F8);
        BindKey(Keys.F9);
        BindKey(Keys.F10);
        BindKey(Keys.F11);
        if (fullscreen) BindKey(Keys.Escape);
    }
    protected override void OnDeactivate(EventArgs e) {
        ReleaseKeys();
        base.OnDeactivate(e);
    }
    protected override void OnHandleDestroyed(EventArgs e) {
        ReleaseKeys();
        base.OnHandleDestroyed(e);
    }
    protected override void WndProc(ref Message m) {
        if (m.Msg==0x0312 && m.WParam.ToInt32()==(int)Keys.F7) {
            LunaMenu.OpenGarden(this);
            return;
        }
        if (m.Msg==0x0312 && (m.WParam.ToInt32()==(int)Keys.F9 || m.WParam.ToInt32()==(int)Keys.F10)) {
            LunaMenu.OpenHall(this,m.WParam.ToInt32()==(int)Keys.F10);
            return;
        }
        if (m.Msg==0x0312 && m.WParam.ToInt32()==(int)Keys.F11) {
            ToggleFullscreen();
            return;
        }
        if (m.Msg==0x0312 && m.WParam.ToInt32()==(int)Keys.Escape && fullscreen) {
            RestoreWindow();
            return;
        }
        if (m.Msg==0x0312 && m.WParam.ToInt32()==(int)Keys.F8 && ReloadClient!=null) {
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
    [System.Runtime.InteropServices.DllImport("user32.dll")]
    static extern bool SetProcessDPIAware();

    [STAThread]
    static int Main(string[] args)
    {
        Uri address;
        if (args.Length != 1 || !Uri.TryCreate(args[0], UriKind.Absolute, out address) ||
            address.Scheme != "http" || address.Host != "127.0.0.1")
            return 2;
        try
        {
            SetProcessDPIAware();
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            string root = Application.StartupPath;
            string logs = Path.GetFullPath(Path.Combine(root, "..", "offline-bootstrap"));
            var settings = new CefSettings();
            settings.CachePath = Path.Combine(logs, "profile", "cache-luna142");
            settings.CefCommandLineArgs.Add("force-device-scale-factor", "1");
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
                    form.Text = "S1 Luna";
                    form.Retreat = delegate {
                        if(!browser.IsBrowserInitialized || !browser.CanExecuteJavascriptInMainFrame)return false;
                        browser.ExecuteScriptAsync("window.lunaGarden()");
                        return true;
                    };
                    form.Panel = delegate(bool store) {
                        if(!browser.IsBrowserInitialized || !browser.CanExecuteJavascriptInMainFrame)return false;
                        browser.ExecuteScriptAsync(store?"window.lunaMarket()":"window.lunaHall()");
                        return true;
                    };
                    form.Icon = System.Drawing.Icon.ExtractAssociatedIcon(Application.ExecutablePath);
                    form.ReloadClient = delegate { browser.Load(address.AbsoluteUri); };
                    var usable = Screen.PrimaryScreen.WorkingArea;
                    form.StartPosition = FormStartPosition.CenterScreen;
                    form.ClientSize = new System.Drawing.Size(Math.Min(1280, usable.Width - 20), Math.Min(792, usable.Height - 48));
                    browser.RequestHandler = new LocalRequests(address);
                    browser.LifeSpanHandler = new LocalWindows();
                    browser.BrowserSettings.Plugins = CefState.Enabled;
                    browser.Dock = DockStyle.Fill;
                    browser.JavascriptMessageReceived += (sender,e) => {
                        var message=e.Message as string;
                        if((message!="luna:hall" && message!="luna:garden") || !e.Frame.IsMain ||
                           e.Frame.Url!=address.AbsoluteUri || !form.IsHandleCreated || form.IsDisposed) return;
                        form.BeginInvoke((Action)delegate {
                            if(form.IsDisposed || !form.Enabled) return;
                            if(message=="luna:hall") LunaMenu.OpenHall(form,false);
                            else LunaMenu.OpenGarden(form);
                        });
                    };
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
