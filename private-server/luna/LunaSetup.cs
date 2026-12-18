using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Win32;

internal static class LunaSetup
{
    private const string Payload = "Luna-S1.zip";
    private const string ExpectedSha256 = "__LUNA_SHA256__";
    private const string PythonPayload = "python-3.14.11-amd64.exe";
    private const string PythonSha256 = "6151191bc5710e215e92edd214056313415330105e563c8028b78054539dabae";

    private static string RuntimePath()
    {
        return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                            "S1Luna", "Runtime", "Python314");
    }

    private sealed class Python
    {
        public string Executable;
        public string Prefix;
    }

    private static string QuotePath(string path)
    {
        if (path.IndexOf('"') >= 0)
            throw new ArgumentException("Caminho inválido.");
        int trim = path.TrimEnd('\\').Length;
        return "\"" + path + new string('\\', path.Length - trim) + "\"";
    }

    private static int Run(string exe, string args, string cwd, out string details, int timeout)
    {
        var start = new ProcessStartInfo(exe, args)
        {
            WorkingDirectory = cwd,
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardError = true,
            RedirectStandardOutput = true
        };
        start.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
        start.StandardErrorEncoding = System.Text.Encoding.UTF8;
        start.StandardOutputEncoding = System.Text.Encoding.UTF8;
        using (var process = Process.Start(start))
        {
            var output = process.StandardOutput.ReadToEndAsync();
            var errors = process.StandardError.ReadToEndAsync();
            if (!process.WaitForExit(timeout))
            {
                process.Kill();
                throw new InvalidOperationException("A verificação demorou demais. Tente novamente.");
            }
            details = (output.Result + "\n" + errors.Result).Trim();
            return process.ExitCode;
        }
    }

    private static IEnumerable<Python> PythonCandidates()
    {
        string paths = Environment.GetEnvironmentVariable("PATH") ?? "";
        foreach (var folder in paths.Split(Path.PathSeparator))
        {
            var directory = folder.Trim().Trim('"');
            if (String.IsNullOrEmpty(directory) || !Path.IsPathRooted(directory)) continue;
            foreach (var name in new[] {"py.exe", "python.exe", "python3.exe"})
            {
                var exe = Path.Combine(directory, name);
                // WindowsApps entries may open the Microsoft Store instead of running Python.
                if (File.Exists(exe) && exe.IndexOf(@"\Microsoft\WindowsApps\", StringComparison.OrdinalIgnoreCase) < 0)
                    yield return new Python { Executable=exe, Prefix = name == "py.exe" ? "-3 " : "" };
            }
        }
    }

    private static bool CanRunPython(Python python)
    {
        if (python == null || !File.Exists(python.Executable)) return false;
        string ignored;
        try
        {
            return Run(python.Executable, python.Prefix +
                "-I -c \"import sys, _tkinter, tkinter; sys.exit(sys.version_info < (3, 11))\"",
                Path.GetTempPath(), out ignored, 10000) == 0;
        }
        catch (System.ComponentModel.Win32Exception) { return false; }
    }

    private static IEnumerable<Python> RegisteredPython()
    {
        foreach (var hive in new[] { RegistryHive.CurrentUser, RegistryHive.LocalMachine })
        {
            foreach (var view in new[] { RegistryView.Registry64, RegistryView.Registry32 })
            {
                using (var root=RegistryKey.OpenBaseKey(hive,view))
                using (var versions=root.OpenSubKey(@"Software\Python\PythonCore"))
                {
                    if (versions==null) continue;
                    foreach (var tag in versions.GetSubKeyNames())
                    {
                        using (var location=versions.OpenSubKey(tag+@"\InstallPath"))
                        {
                            if (location==null) continue;
                            var exe=location.GetValue("ExecutablePath") as string;
                            var folder=location.GetValue(null) as string;
                            if (String.IsNullOrEmpty(exe) && !String.IsNullOrEmpty(folder))
                                exe=Path.Combine(folder,"python.exe");
                            if (!String.IsNullOrEmpty(exe) && Path.IsPathRooted(exe))
                                yield return new Python{Executable=exe,Prefix=""};
                        }
                    }
                }
            }
        }
    }

    private static Python FindPython()
    {
        var managed=new Python{Executable=Path.Combine(RuntimePath(),"python.exe"),Prefix=""};
        if (CanRunPython(managed)) return managed;
        foreach (var python in RegisteredPython())
            if (CanRunPython(python)) return python;
        foreach (var python in PythonCandidates())
            if (CanRunPython(python)) return python;
        return null;
    }

    private static Stream OpenVerified(string name, string expected)
    {
        var resource = Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
        if (resource == null)
            throw new InvalidDataException("Um componente do instalador está ausente.");
        using (var sha = SHA256.Create())
        {
            var actual = BitConverter.ToString(sha.ComputeHash(resource)).Replace("-", "").ToLowerInvariant();
            if (actual != expected)
            {
                resource.Dispose();
                throw new InvalidDataException("Um componente do instalador falhou na verificação de integridade.");
            }
        }
        resource.Position = 0;
        return resource;
    }

    private static Python InstallPython(string stage)
    {
        if (!Environment.Is64BitOperatingSystem)
            throw new InvalidOperationException("O Python incluído requer Windows de 64 bits.");
        var directory=RuntimePath();
        var installed=new Python{Executable=Path.Combine(directory,"python.exe"),Prefix=""};
        if (CanRunPython(installed)) return installed;

        string exe=Path.Combine(stage,PythonPayload);
        using (var payload=OpenVerified(PythonPayload,PythonSha256))
        using (var file=File.Create(exe)) payload.CopyTo(file);
        string log=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                                "S1Luna","instalacao-python.log");
        Directory.CreateDirectory(Path.GetDirectoryName(log));
        string details;
        string options="/quiet InstallAllUsers=0 Include_launcher=0 AssociateFiles=0 " +
                       "PrependPath=0 AppendPath=0 Shortcuts=0 Include_tcltk=1 Include_test=0 " +
                       "Include_doc=0 Include_pip=0 Include_tools=0 TargetDir="+QuotePath(directory) +
                       " /log " + QuotePath(log);
        int result=Run(exe,options,stage,out details,240000);
        if ((result==0 || result==3010) && CanRunPython(installed)) return installed;
        throw new InvalidOperationException("O instalador do Python retornou "+result+
                                            ". Consulte o registro em "+log+".");
    }

    private static string Install(string destination, bool desktop)
    {
        var folder = Path.GetFullPath(destination);
        if (!File.Exists(Path.Combine(folder,"resource.cfg")) ||
            !Directory.Exists(Path.Combine(folder,"cdn_full")) ||
            !Directory.Exists(Path.Combine(folder,"NarutoOnline_Game")))
            throw new InvalidOperationException("Selecione a pasta da base compatível com resource.cfg, cdn_full e NarutoOnline_Game.");

        var stage = Path.Combine(Path.GetTempPath(), "LunaSetup-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(stage);
        try
        {
            var python=FindPython() ?? InstallPython(stage);
            using (var resource = OpenVerified(Payload,ExpectedSha256))
            using (var zip = new ZipArchive(resource, ZipArchiveMode.Read))
            {
                var fence = Path.GetFullPath(stage) + Path.DirectorySeparatorChar;
                foreach (var entry in zip.Entries)
                {
                    var target = Path.GetFullPath(Path.Combine(stage, entry.FullName));
                    if (!target.StartsWith(fence,StringComparison.OrdinalIgnoreCase))
                        throw new InvalidDataException("Entrada inválida no pacote.");
                    if (entry.Name.Length == 0) continue;
                    Directory.CreateDirectory(Path.GetDirectoryName(target));
                    entry.ExtractToFile(target, false);
                }
            }
            var source = Path.Combine(stage, "luna");
            string details;
            if (Run(python.Executable, python.Prefix + "-X utf8 -E -B install.py " + QuotePath(folder), source,
                    out details, 150000) != 0)
                throw new InvalidOperationException(details.Length > 0 ? details : "A instalação falhou.");
            var launcher = Path.Combine(folder, "Jogar Luna.exe");
            if (!File.Exists(launcher))
                throw new InvalidOperationException("Arquivos instalados. A compilação de Jogar Luna.exe falhou. " + details);
            if (Run(launcher, "--check", folder, out details, 45000) != 0)
                throw new InvalidOperationException("A checagem de Jogar Luna.exe falhou. " + details);
            if (desktop && Run(python.Executable, python.Prefix+"-B offline-bootstrap/build_launcher.py --desktop",
                              folder,out details,30000)!=0)
                throw new InvalidOperationException("Jogar Luna.exe está na pasta do jogo. A cópia para a Área de Trabalho falhou.");
            return launcher;
        }
        finally
        {
            // The only recursive cleanup is our GUID directory created above.
            if (Directory.Exists(stage)) Directory.Delete(stage, true);
        }
    }

    [STAThread]
    private static int Main(string[] args)
    {
        if (args.Length != 0)
        {
            try
            {
                if (args.Length==1 && args[0]=="--check")
                {
                    using (OpenVerified(Payload,ExpectedSha256))
                    using (OpenVerified(PythonPayload,PythonSha256)) { }
                    return 0;
                }
                if (args.Length==1 && args[0]=="--install-python")
                {
                    string stage=Path.Combine(Path.GetTempPath(),"LunaPython-"+Guid.NewGuid().ToString("N"));
                    Directory.CreateDirectory(stage);
                    try { InstallPython(stage); }
                    finally { Directory.Delete(stage,true); }
                    return 0;
                }
                if (args.Length==2 && args[0]=="--install")
                {
                    Install(args[1],false);
                    return 0;
                }
                return 2;
            }
            catch (Exception error)
            {
                Console.Error.WriteLine(error.Message);
                return 1;
            }
        }

        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        using (var form = new Form())
        {
            form.Text = "Instalar S1 Luna";
            form.ClientSize = new Size(570,287);
            form.FormBorderStyle = FormBorderStyle.FixedDialog;
            form.StartPosition = FormStartPosition.CenterScreen;
            form.MaximizeBox = false;
            form.Font = new Font("Segoe UI",10);
            form.BackColor = Color.FromArgb(23,29,44);
            form.ForeColor = Color.FromArgb(237,241,247);
            var title = new Label {Text="S1 Luna",Font=new Font(form.Font.FontFamily,22,FontStyle.Bold),
                Left=24,Top=20,Width=515,Height=45};
            var hint = new Label {Text="Selecione a pasta que contém resource.cfg, cdn_full e NarutoOnline_Game.",
                Left=25,Top=76,Width=522,Height=42};
            var path = new TextBox {Left=25,Top=124,Width=406};
            var browse = new Button {Text="Procurar…",Left=444,Top=121,Width=103,Height=31,ForeColor=Color.Black};
            var shortcut = new CheckBox {Text="Criar S1 Luna.exe na Área de Trabalho",Left=25,Top=161,
                Width=500,Height=31,Checked=true};
            var info = new Label {Text="O assistente instala o Python quando necessário.",Left=25,Top=197,Width=520,Height=35};
            var install = new Button {Text="Instalar",Left=432,Top=240,Width=115,Height=33,ForeColor=Color.Black};
            string launch = null;
            bool busy=false;
            form.FormClosing += delegate(object sender,FormClosingEventArgs e) {if(busy)e.Cancel=true;};
            browse.Click += delegate
            {
                using (var pick = new FolderBrowserDialog { ShowNewFolderButton = false })
                    if (pick.ShowDialog(form)==DialogResult.OK) path.Text=pick.SelectedPath;
            };
            install.Click += async delegate
            {
                if (launch!=null)
                {
                    Process.Start(new ProcessStartInfo(launch)
                    {
                        WorkingDirectory=Path.GetDirectoryName(launch),
                        UseShellExecute=true
                    });
                    form.Close();
                    return;
                }
                if (String.IsNullOrWhiteSpace(path.Text)) {browse.PerformClick();return;}
                string target=path.Text.Trim();
                bool copy=shortcut.Checked;
                install.Enabled=browse.Enabled=path.Enabled=shortcut.Enabled=false;
                busy=true;
                info.Text="Verificando o Python e instalando o Luna…";
                try
                {
                    launch=await Task.Run(()=>Install(target,copy));
                    info.Text="Instalação concluída. Jogar Luna.exe está na pasta do jogo.";
                    install.Text="Jogar Luna";
                }
                catch (Exception error)
                {
                    info.Text="Não foi possível concluir a instalação.";
                    MessageBox.Show(form,error.Message,"S1 Luna",MessageBoxButtons.OK,MessageBoxIcon.Warning);
                    browse.Enabled=path.Enabled=shortcut.Enabled=true;
                }
                finally {busy=false;install.Enabled=true;}
            };
            form.Controls.AddRange(new Control[]{title,hint,path,browse,shortcut,info,install});
            form.AcceptButton=install;
            Application.Run(form);
            return 0;
        }
    }
}
