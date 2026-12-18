using System;
using System.Collections.Generic;
using System.Linq;
using System.IO;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Markup;
using System.Web.Script.Serialization;

class Choice {
    public string clan;
    public int[] skills;
}
class Skill {
    public int id, cost, cd, entry, @base;
    public bool variant;
    public string family, version;
    public string kind, title, source, icon, face, desc, effect;
}
class Appearance {
    public int id;
    public string title, gender, icon, portrait;
}
class Outfit {
    public int id;
    public string title;
    public string[] icons;
}
class Model {
    public string name, job, scene;
    public int level, body, look;
    public Choice current;
    public int[] levels;
    public Dictionary<string,Skill[]> options;
    public Appearance[] faces;
    public Outfit[] clothes;
}

static class LunaCreator {
    static Window win;
    static Model model;
    static readonly JavaScriptSerializer json=new JavaScriptSerializer();
    static readonly string[] kinds={"special","normal","chase","passive","passive"};
    static readonly string[] titles={"Esotérica","Ataque comum","Perseguição","Passiva I","Passiva II"};
    static readonly Skill[] chosen=new Skill[5];
    static int slot,body,look;
    static string clan;
    static T Find<T>(string name) where T:class { return (T)win.FindName(name); }
    static Brush Color(string s) { return (Brush)new BrushConverter().ConvertFromString(s); }
    static BitmapImage Read(string file,int size) {
        if(String.IsNullOrEmpty(file) || !File.Exists(file)) return null;
        try {
            var image=new BitmapImage();
            image.BeginInit();
            image.CacheOption=BitmapCacheOption.OnLoad;
            image.UriSource=new Uri(file,UriKind.Absolute);
            image.DecodePixelWidth=size;
            image.EndInit(); image.Freeze();
            return image;
        } catch(IOException) { return null; } catch(NotSupportedException) { return null; }
    }
    static Image Img(string file,int size) {
        return new Image {Source=Read(file,size*2),Width=size,Height=size,Stretch=Stretch.Uniform};
    }
    static TextBlock Text(string value,double size,string shade,double width) {
        return new TextBlock {Text=value,Width=width,FontSize=size,Foreground=Color(shade),
            TextTrimming=TextTrimming.CharacterEllipsis,TextAlignment=TextAlignment.Left};
    }
    static void Highlight(Button b,bool active) {
        b.BorderBrush=Color(active?"#FFCA78":"#2A4359");
        b.Background=Color(active?"#384034":"#172B40");
        b.BorderThickness=new Thickness(active?2:1);
        b.Foreground=Color(active?"#FFDC9C":"#D4E3F2");
    }
    static Button Tile(object content,bool active,double width,double height,Action choose) {
        var button=new Button{Content=content,Width=width,Height=height,Margin=new Thickness(0,0,8,8)};
        Highlight(button,active);
        button.Click+=delegate{choose();};
        return button;
    }
    static void Portrait() {
        var panel=Find<StackPanel>("Faces");
        panel.Children.Clear();
        foreach(var face in model.faces) {
            var current=face;
            var btn=Tile(Img(face.icon,44),face.id==body,53,49,delegate {body=current.id;Portrait();if(Find<Grid>("DressPanel").IsVisible) Dress();});
            btn.ToolTip=face.title+" · "+face.gender;
            panel.Children.Add(btn);
        }
        var hero=model.faces.First(f=>f.id==body);
        Find<TextBlock>("Gender").Text=hero.gender+"   /   Visual no mapa";
        Find<TextBlock>("LookName").Text=hero.title;
        Find<Image>("Hero").Source=Read(hero.portrait,400);
        var style=model.clothes.FirstOrDefault(c=>c.id==look);
        Find<TextBlock>("Worn").Text=style==null?"Veste padrão":style.title;
        Find<Border>("OutfitBox").Visibility=style==null?Visibility.Collapsed:Visibility.Visible;
        Find<Image>("Outfit").Source=style==null?null:Read(style.icons[body-1],110);
    }
    static void Dress() {
        var list=Find<WrapPanel>("Clothes");
        list.Children.Clear();
        Find<TextBlock>("DressTitle").Text=model.clothes.Length==0?"Esta conta tem somente a veste padrão.":model.clothes.Length+" vestes disponíveis   /   Escolha uma peça para equipar";
        list.Children.Add(Tile("Padrão",look==0,136,110,delegate {look=0;Dress();Portrait();}));
        foreach(var item in model.clothes) {
            var stack=new StackPanel();
            stack.Children.Add(Img(item.icons[body-1],68));
            var caption=Text(item.title,12,"#E9F2FA",116);
            caption.TextAlignment=TextAlignment.Center;
            stack.Children.Add(caption);
            var current=item;
            var tile=Tile(stack,look==item.id,136,110,delegate {look=current.id;Dress();Portrait();});
            tile.ToolTip=item.title;
            list.Children.Add(tile);
        }
    }
    static void Detail(Skill s) {
        Find<Image>("Donor").Source=s==null?null:Read(s.face,116);
        Find<TextBlock>("Detail").Text=s==null?"Espaço livre":s.title+"   /   "+s.source;
        var desc=Find<TextBlock>("Description");
        desc.Text=s==null?"Selecione uma habilidade na lista.":s.desc;
        desc.ToolTip=new TextBlock{Text=desc.Text,TextWrapping=TextWrapping.Wrap,MaxWidth=450};
        Find<TextBlock>("Effect").Text=s==null?"":s.effect;
    }
    static void Slots() {
        var panel=Find<Panel>("Slots");
        panel.Children.Clear();
        for(int i=0;i<5;i++) {
            int n=i;
            var stack=new StackPanel();
            if(chosen[i]==null) stack.Children.Add(new TextBlock{Text="+",Height=46,FontSize=28,HorizontalAlignment=HorizontalAlignment.Center});
            else stack.Children.Add(Img(chosen[i].icon,46));
            var label=Text(titles[i]+(model.level<model.levels[i]?" · "+model.levels[i]:""),13,i==slot?"#FFD28D":"#F1F5FB",135);
            label.TextAlignment=TextAlignment.Center;
            label.Margin=new Thickness(0,5,0,0);
            stack.Children.Add(label);
            var tile=Tile(stack,i==slot,Double.NaN,98,delegate {slot=n;Slots();Cards(true);});
            tile.ToolTip=chosen[i]==null?titles[i]:chosen[i].title;
            panel.Children.Add(tile);
        }
    }
    static bool SamePassive(Skill a,Skill b) {
        return a!=null && b!=null && (a.@base==b.@base || a.family==b.family);
    }
    static void Cards(bool top) {
        var cards=Find<WrapPanel>("Cards");
        cards.Children.Clear();
        var query=Find<TextBox>("Search").Text.Trim();
        var list=model.options[clan].Where(s=>s.kind==kinds[slot] &&
            (s.source+" "+s.title+" "+s.desc).IndexOf(query,StringComparison.CurrentCultureIgnoreCase)>=0)
            .OrderBy(s=>s.source).ThenBy(s=>s.title).ThenBy(s=>s.variant).ThenBy(s=>s.id).ToArray();
        Find<TextBlock>("SlotName").Text=titles[slot]+"   ·   "+list.Length+" opções do clã "+clan;
        if(top) Find<ScrollViewer>("TechScroll").ScrollToTop();
        foreach(var item in list) {
            var stack=new StackPanel{Orientation=Orientation.Horizontal,VerticalAlignment=VerticalAlignment.Center};
            int other=slot==3?4:3;
            bool used=slot>=3 && SamePassive(chosen[other],item);
            stack.Children.Add(Img(item.icon,43));
            var labels=new StackPanel{VerticalAlignment=VerticalAlignment.Center,Margin=new Thickness(11,0,0,0)};
            labels.Children.Add(Text(item.version+item.title,14,"#F1F5FB",269));
            labels.Children.Add(Text(used?"Já equipada em "+titles[other]:item.source+(slot==0?"  ·  "+item.cost+" chakra":""),12,"#A9C2D5",269));
            stack.Children.Add(labels);
            var current=item;
            var b=Tile(stack,item==chosen[slot],352,68,delegate {
                if(used) return;
                chosen[slot]=current;Slots();Cards(false);
            });
            if(used) {
                b.IsEnabled=false;
                b.Opacity=.52;
                ToolTipService.SetShowOnDisabled(b,true);
            }
            b.MouseEnter+=delegate{Detail(current);};
            b.MouseLeave+=delegate{Detail(chosen[slot]);};
            b.ToolTip=used?"Remova essa passiva do outro espaço primeiro.":item.title+"  ·  "+item.source;
            cards.Children.Add(b);
        }
        if(slot>=2) cards.Children.Add(Tile("Deixar vazio",chosen[slot]==null,352,68,delegate {chosen[slot]=null;Slots();Cards(false);}));
        Detail(chosen[slot]);
    }
    static void SelectClan(string name) {
        clan=name;
        for(int i=0;i<5;i++) {
            int n=i;
            var options=model.options[name].Where(s=>s.kind==kinds[n]);
            chosen[i]=model.current!=null && model.current.clan==name?
                options.FirstOrDefault(s=>s.id==model.current.skills[n]):options.FirstOrDefault(s=>n!=4 || !SamePassive(s,chosen[3]));
        }
        slot=0;Find<TextBox>("Search").Clear();Slots();Cards(true);
    }
    static void Show(bool dress) {
        Highlight(Find<Button>("Tech"),!dress);
        Highlight(Find<Button>("Wardrobe"),dress);
        Find<Grid>("TechPanel").Visibility=Find<StackPanel>("ClanBar").Visibility=dress?Visibility.Collapsed:Visibility.Visible;
        Find<Grid>("DressPanel").Visibility=dress?Visibility.Visible:Visibility.Collapsed;
        if(dress) Dress();
        Find<TextBlock>("Hint").Text=dress?"A peça selecionada aparece no quadro da prévia. O visual completo é aplicado no jogo.":"Escolha um retrato e uma técnica para cada espaço. O combate usa os movimentos da classe. A linha Luna indica o efeito aplicado.";
    }
    static void Save(bool reset) {
        if(!reset && SamePassive(chosen[3],chosen[4])) return;
        var pick=reset?null:new Choice{clan=clan,skills=chosen.Select(s=>s==null?0:s.id).ToArray()};
        Console.WriteLine(json.Serialize(new {build=pick,body=reset?model.body:body,look=reset?0:look,reset=reset}));
        Console.Out.Flush();
        win.Close();
    }
    [STAThread] static int Main(string[] args) {
        if(args.Length<1 || !Console.IsInputRedirected || !Console.IsOutputRedirected) return 2;
        Console.OutputEncoding=new System.Text.UTF8Encoding(false);
        model=json.Deserialize<Model>(Console.In.ReadToEnd());
        using(var f=File.OpenRead(args[0])) win=(Window)XamlReader.Load(f);
        var scale=Math.Min(1.0,Math.Min(SystemParameters.WorkArea.Width/1196,SystemParameters.WorkArea.Height/812));
        win.Width=1160*scale+16;win.Height=752*scale+42;
        body=model.body;look=model.look;
        Find<Image>("Scene").Source=Read(model.scene,900);
        Find<TextBlock>("Account").Text=model.name+"     /     "+model.job+"     /     Nv. "+model.level;
        Find<TextBox>("Search").TextChanged+=delegate { if(clan!=null) Cards(true); };
        var select=Find<ComboBox>("Clan");
        select.ItemsSource=model.options.Keys;
        select.SelectionChanged+=delegate{SelectClan((string)select.SelectedItem);};
        select.SelectedItem=model.current==null?"Senju":model.current.clan;
        if(select.SelectedIndex<0) select.SelectedIndex=0;
        Portrait();Show(false);
        Find<Button>("Tech").Click+=delegate{Show(false);};
        Find<Button>("Wardrobe").Click+=delegate{Show(true);};
        Find<Button>("Cancel").Click+=delegate{win.Close();};
        Find<Button>("Reset").Click+=delegate{Save(true);};
        Find<Button>("Apply").Click+=delegate{Save(false);};
        if(args.Length>1) {
            var root=Find<Grid>("Art");
            foreach(string item in model.options.Keys) {
                SelectClan(item);
                if(SamePassive(chosen[3],chosen[4])) return 3;
                for(slot=1;slot<5;slot++) Cards(true);
                slot=0;
            }
            SelectClan("Senju");
            if(args[1].Contains("wardrobe")) Show(true);
            if(args[1].Contains("passive")) {
                select.SelectedItem="Uchiha";slot=4;Slots();Cards(true);
            }
            root.Measure(new Size(1160,752));root.Arrange(new Rect(0,0,1160,752));root.UpdateLayout();
            var target=new RenderTargetBitmap(1160,752,96,96,PixelFormats.Pbgra32);
            target.Render(root);
            var encoder=new PngBitmapEncoder();
            encoder.Frames.Add(BitmapFrame.Create(target));
            using(var file=File.Create(args[1])) encoder.Save(file);
            Save(false);return 0;
        }
        win.Loaded+=delegate{win.Activate();};
        win.ShowDialog();
        return 0;
    }
}
