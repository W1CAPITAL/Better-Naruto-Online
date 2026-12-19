using System;
using System.IO;
using System.Text;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Threading;

static class LunaLogin {
    static Window window;
    static T Find<T>(string name) where T : FrameworkElement {
        return (T)window.FindName(name);
    }

    static string Enc(string value) {
        return Convert.ToBase64String(Encoding.UTF8.GetBytes(value));
    }

    [STAThread]
    static int Main(string[] args) {
        if (args.Length < 4 || !Console.IsOutputRedirected || !Console.IsInputRedirected) return 2;
        using (var file=File.OpenRead(args[0])) window=(Window)XamlReader.Load(file);
        var logo = new BitmapImage(new Uri(Path.Combine(Path.GetDirectoryName(Path.GetFullPath(args[0])), "Luna.png")));
        window.Icon = logo;
        Find<Image>("LunaMark").Source = logo;
        var bounds=SystemParameters.WorkArea;
        double scale=Math.Min(1.65,Math.Min((bounds.Width-48)/1096.0,(bounds.Height-44)/642.0));
        window.Width=1096*scale;
        window.Height=642*scale;
        Find<TextBlock>("Realm").Text=args[3];
        if (File.Exists(args[1])) Find<Image>("Scene").Source=new BitmapImage(new Uri(args[1]));
        if (File.Exists(args[2])) Find<Image>("Hero").Source=new BitmapImage(new Uri(args[2]));
        var user=Find<TextBox>("User");
        var secret=Find<PasswordBox>("Secret");
        var again=Find<PasswordBox>("Again");
        var nick=Find<TextBox>("Nick");
        var job=Find<ComboBox>("Job");
        var hint=Find<TextBlock>("Hint");
        var go=Find<Button>("Submit");
        var enter=Find<Button>("Enter");
        var create=Find<Button>("Create");
        var more=Find<StackPanel>("More");
        var editor=Find<CheckBox>("EditMain");
        bool signup=false;
        Action<bool> select=delegate(bool register) {
            signup=register;
            editor.Visibility=register?Visibility.Collapsed:Visibility.Visible;
            more.Visibility=register?Visibility.Visible:Visibility.Collapsed;
            go.Content=register?"Criar conta e escolher clã":"Entrar no S1";
            enter.BorderBrush=register?Brushes.Transparent:Brushes.Goldenrod;
            create.BorderBrush=register?Brushes.Goldenrod:Brushes.Transparent;
            hint.Text=register?"Após o cadastro, escolha o clã e as habilidades do main.":"Seu personagem e seu progresso serão carregados do S1.";
            user.Focus();
        };
        enter.Click+=delegate{ select(false); };
        create.Click+=delegate{ select(true); };
        select(false);
        window.Loaded+=delegate { user.Focus(); };
        window.MouseLeftButtonDown+=delegate(object sender,MouseButtonEventArgs e) {
            if (e.LeftButton==MouseButtonState.Pressed && !e.Handled) window.DragMove();
        };
        Find<Button>("Exit").Click+=delegate{ window.Close(); };
        Find<Button>("Min").Click+=delegate{ window.WindowState=WindowState.Minimized; };
        go.Click+=delegate {
            if(!go.IsEnabled) return;
            if(signup && secret.Password!=again.Password){ hint.Text="As senhas não coincidem.";again.Focus();return; }
            if(user.Text.Trim().Length<3){hint.Text="Informe seu usuário de 3 a 24 caracteres.";user.Focus();return;}
            if(secret.Password.Length<12){hint.Text="A senha deve ter pelo menos 12 caracteres.";secret.Focus();return;}
            go.IsEnabled=enter.IsEnabled=create.IsEnabled=Find<StackPanel>("Form").IsEnabled=false;
            hint.Text="Conectando ao S1…";
            // Only the parent process has these two anonymous pipes.
            Console.WriteLine(String.Join("|",signup?"1":(editor.IsChecked==true?"2":"0"),Enc(user.Text),Enc(secret.Password),Enc(nick.Text),(job.SelectedIndex+1).ToString()));
            Console.Out.Flush();
            secret.Clear();
            again.Clear();
            ThreadPool.QueueUserWorkItem(delegate {
                string reply=Console.ReadLine();
                window.Dispatcher.BeginInvoke(new Action(delegate {
                    if (reply==null || reply=="OK") { window.Close(); return; }
                    hint.Text=Encoding.UTF8.GetString(Convert.FromBase64String(reply));
                    go.IsEnabled=enter.IsEnabled=create.IsEnabled=Find<StackPanel>("Form").IsEnabled=true;
                    secret.Focus();
                }));
            });
        };
        if(args.Length==5) {
            if(args[4].Contains("register")) select(true);
            var root=Find<Grid>("Art");
            root.Measure(new Size(1096,642));
            root.Arrange(new Rect(0,0,1096,642));
            root.UpdateLayout();
            var target=new RenderTargetBitmap(1096,642,96,96,PixelFormats.Pbgra32);
            target.Render(root);
            var encoder=new PngBitmapEncoder();
            encoder.Frames.Add(BitmapFrame.Create(target));
            using(var file=File.Create(args[4])) encoder.Save(file);
            return 0;
        }
        window.ShowDialog();
        return 0;
    }
}
