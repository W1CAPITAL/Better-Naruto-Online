using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Threading;
using System.Windows.Forms;
using System.Reflection;

[assembly: AssemblyTitle("S1 Luna")]
[assembly: AssemblyProduct("Luna")]
[assembly: AssemblyDescription("Jogar no servidor S1 Luna")]
[assembly: AssemblyVersion("1.5.2.0")]
[assembly: AssemblyFileVersion("1.5.2.0")]

internal static class LunaLauncher {
    const string Python = @"__PYTHON__";
    const string Name = "S1 Luna";
    [STAThread]
    static int Main(string[] args) {
        string root=AppDomain.CurrentDomain.BaseDirectory;
        if(!File.Exists(Path.Combine(root,"offline-bootstrap","run.py"))) root=@"__INSTALL__";
        string folder=Path.Combine(root,"offline-bootstrap");
        if(args.Length==1 && args[0]=="--check") {
            if(!File.Exists(Python)||!File.Exists(Path.Combine(folder,"run.py"))) return 2;
            var check=new ProcessStartInfo(Python,"-B run.py --check"){
                WorkingDirectory=folder,CreateNoWindow=true,UseShellExecute=false};
            using(var proc=Process.Start(check)){proc.WaitForExit();return proc.ExitCode;}
        }
        Application.EnableVisualStyles();
        bool first;
        using(var guard=new Mutex(true,@"Local\Luna_S1_WindowsLauncher",out first)) {
            if(!first) {
                MessageBox.Show("O Luna já está aberto. Use Alt+Tab para voltar ao login ou ao jogo.",Name);
                return 0;
            }
            string log=Path.Combine(folder,"data","inicializacao.log");
            try {
                if(!File.Exists(Python)) throw new FileNotFoundException("Execute python offline-bootstrap/build_launcher.py na pasta do Luna para atualizar o caminho do Python.");
                if(!File.Exists(Path.Combine(folder,"run.py")))
                    throw new FileNotFoundException("Mantenha o executável na pasta do jogo, ao lado de offline-bootstrap. Use o atalho para abri-lo de outro lugar.");
                Directory.CreateDirectory(Path.GetDirectoryName(log));
                if(File.Exists(Path.Combine(folder,"data","claim-s1.key"))) {
                    Process.Start(new ProcessStartInfo(Path.Combine(root,"JOGAR-LUNA-ONLINE.cmd")){WorkingDirectory=root});
                    return 0;
                }
                var start=new ProcessStartInfo(Python,"-u -B run.py --monitor --luna-url https://luna-s1.corporacaow1capital.workers.dev") {
                    WorkingDirectory=folder,CreateNoWindow=true,UseShellExecute=false,
                    RedirectStandardError=true,RedirectStandardOutput=true,StandardErrorEncoding=Encoding.UTF8
                };
                start.EnvironmentVariables["PYTHONIOENCODING"]="utf-8";
                using(var p=new Process{StartInfo=start}) {
                    p.OutputDataReceived+=delegate {};
                    p.Start();
                    p.BeginOutputReadLine();
                    string error=p.StandardError.ReadToEnd();
                    p.WaitForExit();
                    if(p.ExitCode==0) return 0;
                    if(error.Length>8192) error=error.Substring(error.Length-8192);
                    File.WriteAllText(log,DateTime.Now.ToString("s")+Environment.NewLine+error);
                    MessageBox.Show("Não foi possível iniciar o Luna. Confira se outra janela do jogo já está aberta.\n\nDiagnóstico em "+log,Name,MessageBoxButtons.OK,MessageBoxIcon.Warning);
                    return 1;
                }
            } catch(Exception error) {
                MessageBox.Show(error.Message,Name,MessageBoxButtons.OK,MessageBoxIcon.Warning);
                return 1;
            }
        }
    }
}
