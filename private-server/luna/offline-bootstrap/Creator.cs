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
    public int id, cost, cd, entry, @base, weight, unlock;
    public bool variant;
    public string family, version;
    public string kind, title, source, icon, face, desc, effect;
}
class Appearance {
    public int id;
    public string title, gender, icon, portrait;
}
class Outfit {
    public int id,column;
    public string title;
    public string[] icons;
}
class PartyRow {
    public string name,icon;
    public int seq;
    public int[] ids;
}
class Monster {
    public int id;
    public string title;
    public bool special;
}
class Profile {
    public int body,look;
    public int[] style,equipped;
    public Choice build;
}
class Model {
    public int category;
    public string zero,size,active,resort;
    public int column=-1;
    public string swimsuit;
    public Dictionary<string,Profile> profiles;
    public int donors;
    public PartyRow[] members;
    public Monster[] pets;
    public int[] equipped;
    public Dictionary<string,int> grades;
    public Dictionary<string,int[]> stones;
    public string name, job, scene;
    public int level, body, look;
    public Choice current;
    public int[] levels, style;
    public Dictionary<string,Skill[]> options;
    public Appearance[] faces;
    public Outfit[] clothes,zeroClothes;
}

static class LunaCreator {
    static Window win;
    static Model model;
    static readonly JavaScriptSerializer json=new JavaScriptSerializer();
    static readonly string[] kinds={"special","normal","chase","passive","passive"};
    static readonly string[] titles={"Esotérica","Ataque comum","Perseguição","Passiva I","Passiva II"};
    static readonly Skill[] chosen=new Skill[5];
    static int slot,body,look;
    static void ExtraChase(bool on) {
        kinds[4]=on?"chase":"passive";
        titles[4]=on?"Perseguição II":"Passiva II";
    }
    static int[] portraitStyle;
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
    const string Base="Original",Zero="Zero Four";
    static string active,draft;
    static bool Custom {get{return active!=Zero && active!=Base;}}
    static TextBox profileName;
    static Choice Kit() {
        return new Choice{clan=clan,skills=chosen.Select(s=>s==null?0:s.id).ToArray()};
    }
    static void Switch(string key) {
        if(String.IsNullOrEmpty(key))return;
        active=key;
        var saved=model.profiles[key];
        body=saved.body;look=saved.look;
        portraitStyle=Custom?saved.style:null;
        model.equipped=(int[])saved.equipped.Clone();
        model.current=saved.build;
        var select=Find<ComboBox>("Clan");
        string desired=model.current==null?"Senju":model.current.clan;
        if(!model.options.ContainsKey(desired)) desired=model.options.Keys.First();
        if((string)select.SelectedItem!=desired) select.SelectedItem=desired;
        else SelectClan(desired);
        Find<Button>("StyleTab").IsEnabled=Custom;
        Find<Button>("StyleTab").Opacity=Custom?1:.45;
        Find<Button>("StyleTab").Content=Custom?"Aparência":"Use + para criar";
        Find<Button>("StyleTab").FontSize=Custom?15:12;
        Portrait();
        if(squad)Team();
        else if(Find<Grid>("DressPanel").Visibility==Visibility.Visible) Show(true);
        else if(Custom && Find<Grid>("Salon").Visibility==Visibility.Visible)EditStyle();
        else Show(false);
    }
    static void Plus() {
        var menu=Find<ComboBox>("Variants");
        if(draft==null){
            if(model.profiles.Count>=14){Find<TextBlock>("Hint").Text="Esta classe já tem 12 personagens personalizados.";return;}
            int i=1;
            do{draft="Personagem "+(i++);}while(model.profiles.ContainsKey(draft));
            model.profiles[draft]=new Profile{body=body,look=active==Zero?0:look,style=portraitStyle,build=Kit(),equipped=(int[])model.equipped.Clone()};
            menu.Items.Add(draft);
            profileName=new TextBox{Text=draft,MaxLength=24,Width=295,Height=34,FontSize=16,
                VerticalContentAlignment=VerticalAlignment.Center,Padding=new Thickness(8,0,8,0)};
        }
        menu.SelectedItem=draft;
        EditStyle();profileName.Focus();profileName.SelectAll();
    }
    static void Portrait() {
        var panel=Find<StackPanel>("Faces");
        panel.Children.Clear();
        foreach(var face in model.faces) {
            var current=face;
            var btn=Tile(Img(face.icon,37),active!=Zero && face.id==body,43,45,delegate {
                if(active==Zero)Find<ComboBox>("Variants").SelectedItem=Base;
                body=current.id;Portrait();if(Find<Grid>("DressPanel").IsVisible) Dress(); if(Find<Grid>("Salon").IsVisible && !squad){if(Custom) EditStyle();else Show(false);}});
            btn.ToolTip=face.title+" · "+face.gender;
            panel.Children.Add(btn);
        }
        var z=new Image{Source=HeroArt.Zero(model.zero,"head_60_60"),Width=37,Height=37};
        var four=Tile(z,active==Zero,43,45,delegate{Find<ComboBox>("Variants").SelectedItem=Zero;});
        four.ToolTip=Zero;panel.Children.Add(four);
        var hero=model.faces.First(f=>f.id==body);
        Find<TextBlock>("Gender").Text=active==Zero?"Feminino   /   Movimento de "+hero.title:hero.gender+"   /   Visual no mapa";
        Find<TextBlock>("LookName").Text=active==Base?hero.title:active;
        var style=(active==Zero?model.zeroClothes:model.clothes).FirstOrDefault(c=>c.id==look);
        Find<Image>("Hero").Source=active==Zero?(style==null?HeroArt.Zero(model.zero,null):style.column<0?HeroArt.Zero(model.swimsuit,null):HeroArt.Zero(model.resort,null,style.column)):portraitStyle==null?(ImageSource)Read(hero.portrait,400):Draw(portraitStyle,false);
        Find<TextBlock>("Worn").Text=style==null?(active==Zero?"Zero Four   /   Preto, turquesa e ouro":"Veste padrão"):"No mapa · "+style.title;
        Find<Border>("OutfitBox").Visibility=style==null || active==Zero?Visibility.Collapsed:Visibility.Visible;
        Find<Image>("Outfit").Source=style==null || active==Zero?null:Read(style.icons[body-1],110);
    }
    static void Dress() {
        var list=Find<WrapPanel>("Clothes");
        list.Children.Clear();
        Find<TextBlock>("DressTitle").Text=active==Zero?"Zero Four   /   Vestes exclusivas":model.clothes.Length==0?"Esta conta tem somente a veste padrão.":model.clothes.Length+" vestes disponíveis   /   Escolha uma peça para equipar";
        list.Children.Add(Tile("Padrão",look==0,136,110,delegate {look=0;Dress();Portrait();}));
        foreach(var item in active==Zero?model.zeroClothes:model.clothes) {
            var stack=new StackPanel();
            stack.Children.Add(active==Zero?new Image{Source=item.column<0?HeroArt.Zero(model.swimsuit,null):HeroArt.Zero(model.resort,null,item.column),Height=75}:Img(item.icons[body-1],68));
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
        if(slot==4) {
            bool chase=kinds[4]=="chase";
            cards.Children.Add(Tile(chase?"Trocar por Passiva II":"Trocar por Perseguição II",true,352,68,delegate{
                ExtraChase(!chase);chosen[4]=null;Slots();Cards(true);
            }));
        }
        var list=model.options[clan].Where(s=>s.kind==kinds[slot] &&
            (s.source+" "+s.title+" "+s.desc).IndexOf(query,StringComparison.CurrentCultureIgnoreCase)>=0)
            .OrderBy(s=>s.unlock).ThenBy(s=>s.weight).ThenBy(s=>s.source).ThenBy(s=>s.title).ThenBy(s=>s.variant).ThenBy(s=>s.id).ToArray();
        Find<TextBlock>("SlotName").Text=titles[slot]+"   ·   "+list.Length+" opções do clã "+clan;
        if(top) Find<ScrollViewer>("TechScroll").ScrollToTop();
        foreach(var item in list) {
            var stack=new StackPanel{Orientation=Orientation.Horizontal,VerticalAlignment=VerticalAlignment.Center};
            int other=slot==4?(kinds[4]=="chase"?2:3):4;
            bool used=slot>=2 && kinds[slot]==kinds[other] && SamePassive(chosen[other],item);
            stack.Children.Add(Img(item.icon,43));
            var labels=new StackPanel{VerticalAlignment=VerticalAlignment.Center,Margin=new Thickness(11,0,0,0)};
            labels.Children.Add(Text("Nv. "+Math.Max(item.unlock,model.levels[slot])+"  ·  "+item.version+item.title,14,"#F1F5FB",269));
            labels.Children.Add(Text(used?"Já equipada em "+titles[other]:item.source+(slot==0?"  ·  "+item.cost+" chakra":""),12,"#A9C2D5",269));
            stack.Children.Add(labels);
            var current=item;
            var b=Tile(stack,item==chosen[slot],352,68,delegate {
                if(used) return;
                chosen[slot]=current;Slots();Cards(false);
            });
            if(used || model.level<Math.Max(item.unlock,model.levels[slot])) {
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
        ExtraChase(model.current!=null && model.current.clan==name &&
             model.options[name].Any(s=>s.id==model.current.skills[4] && s.kind=="chase"));
        for(int i=0;i<5;i++) {
            int n=i;
            var options=model.options[name].Where(s=>s.kind==kinds[n]);
            chosen[i]=model.current!=null && model.current.clan==name?
                options.FirstOrDefault(s=>s.id==model.current.skills[n]):options.FirstOrDefault(s=>n!=4 || !SamePassive(s,chosen[3]));
        }
        slot=0;Find<TextBox>("Search").Clear();Slots();Cards(true);
    }
    static readonly List<int[]> changes=new List<int[]>();
    static bool squad;
    static BitmapSource Draw(int[] style,bool head) {
        return HeroArt.Render(style,body,head,model.faces[body-1].portrait);
    }
    static void SelectSummon(StackPanel form,int which) {
        var choices=model.pets.Where(p=>which!=0 || p.special).ToArray();
        var bar=new StackPanel{Orientation=Orientation.Horizontal,Margin=new Thickness(0,7,0,0)};
        var list=new ComboBox{Width=285,Height=34,ItemsSource=choices.Select(x=>x.title).ToArray()};
        list.SelectedIndex=Math.Max(0,Array.FindIndex(choices,x=>x.id==model.equipped[which]));
        list.SelectionChanged+=delegate{
            if(list.SelectedIndex>=0) model.equipped[which]=choices[list.SelectedIndex].id;
        };
        bar.Children.Add(Text(which==0?"Invocação esotérica":"Invocação de perseguição",15,"#F0CC93",234));
        bar.Children.Add(list);
        form.Children.Add(bar);
    }
    static void Team() {
        squad=true;
        Find<Grid>("TechPanel").Visibility=Find<StackPanel>("ClanBar").Visibility=Find<Grid>("DressPanel").Visibility=Visibility.Collapsed;
        Find<Grid>("Salon").Visibility=Visibility.Visible;
        foreach(string tab in new[]{"Tech","Wardrobe","StyleTab","Squad"}) Highlight(Find<Button>(tab),tab=="Squad");
        Find<TextBlock>("Hint").Text="Arraste uma peça para o mesmo tipo em outra linha. A troca mantém o nível e as magatamas. Use Salvar personagem para confirmar.";
        var form=Find<StackPanel>("Edits");
        form.Children.Clear();
        form.Children.Add(Text("Ordem de ação   /   Equipamentos",19,"#F8CD91",685));
        var titles=new[]{"Bandana","Arma","Armadura","Livro","Acessório"};
        var header=new StackPanel{Orientation=Orientation.Horizontal,Margin=new Thickness(168,13,0,6)};
        foreach(var title in titles) header.Children.Add(Text(title,14,"#CBE5FB",107));
        form.Children.Add(header);
        foreach(var member in model.members) {
            var row=new StackPanel{Orientation=Orientation.Horizontal};
            var entry=member;
            row.Children.Add(Img(member.icon,47));
            var label=Text(member.name,14,"#FFF0CA",110);
            label.VerticalAlignment=VerticalAlignment.Center;
            label.Margin=new Thickness(7,0,0,7);
            row.Children.Add(label);
            for(int n=0;n<5;n++) {
                int slot=n;
                int uid=member.ids[n];
                int rank;
                int[] gems;
                if(!model.grades.TryGetValue(uid.ToString(),out rank))rank=1;
                int count=model.stones.TryGetValue(uid.ToString(),out gems)?gems.Length:0;
                var tile=Tile(uid==0?"Livre":"Nv. "+rank+"    #"+uid+"\n"+count+" / 5 gemas",false,99,56,delegate{});
                tile.AllowDrop=true;
                tile.PreviewMouseMove+=delegate(object sender,System.Windows.Input.MouseEventArgs e){
                    if(uid>0 && e.LeftButton==System.Windows.Input.MouseButtonState.Pressed)
                        DragDrop.DoDragDrop(tile,new DataObject("LunaEquip",uid),DragDropEffects.Move);
                };
                tile.Drop+=delegate(object sender,DragEventArgs e){
                    if(!e.Data.GetDataPresent("LunaEquip") || changes.Count>=100)return;
                    int moved=(int)e.Data.GetData("LunaEquip");
                    var source=model.members.FirstOrDefault(m=>m.ids[slot]==moved);
                    if(source==null || source==entry || moved<1)return;
                    source.ids[slot]=entry.ids[slot];entry.ids[slot]=moved;
                    changes.Add(new[]{entry.seq,moved});Team();
                };
                row.Children.Add(tile);
            }
            form.Children.Add(row);
        }
        var reset=Tile("Redistribuir ao salvar",false,225,35,delegate{
            changes.Clear();changes.Add(new[]{-1,0});
            Find<TextBlock>("Hint").Text="Ao salvar, as melhores peças serão distribuídas pela ordem de ação. Para desfazer, cancele.";
        });
        reset.HorizontalAlignment=HorizontalAlignment.Left;
        form.Children.Add(reset);
        SelectSummon(form,0);SelectSummon(form,1);
    }
    static void EditStyle() {
        squad=false;
        Highlight(Find<Button>("Squad"),false);
        Highlight(Find<Button>("Tech"),false);
        Highlight(Find<Button>("Wardrobe"),false);
        Highlight(Find<Button>("StyleTab"),true);
        Find<Grid>("TechPanel").Visibility=Find<StackPanel>("ClanBar").Visibility=Find<Grid>("DressPanel").Visibility=Visibility.Collapsed;
        Find<Grid>("Salon").Visibility=Visibility.Visible;
        Find<TextBlock>("Hint").Text="Cabelo, rosto e porte aparecem no retrato. Para mudar o modelo no mapa, use os cinco ícones da esquerda e as vestes.";
        var form=Find<StackPanel>("Edits");
        form.Children.Clear();
        var labels=new[]{"Volume do cabelo","Rosto","Porte","Cor do cabelo","Pele","Olhos","Roupa"};
        if(active==draft) {
            var names=new StackPanel{Orientation=Orientation.Horizontal,Margin=new Thickness(0,0,0,10)};
            names.Children.Add(Text("Nome",15,"#C8D9E8",136));
            var parent=profileName.Parent as Panel;
            if(parent!=null)parent.Children.Remove(profileName);
            names.Children.Add(profileName);form.Children.Add(names);
        }
        var limits=new[]{4,4,3,7,5,6,6};
        var values=portraitStyle??new[]{0,0,0,0,1,0,0};
        for(int group=0;group<7;group++) {
            var bar=new StackPanel{Orientation=Orientation.Horizontal};
            var label=Text(labels[group],15,"#C8D9E8",136);
            label.VerticalAlignment=VerticalAlignment.Center;
            label.Margin=new Thickness(0,0,0,8);
            bar.Children.Add(label);
            for(int n=0;n<limits[group];n++) {
                int[] pick=(int[])values.Clone();
                pick[group]=n;
                bool shape=group<3;
                object sample=shape?(object)new Image{Source=Draw(pick,group<2),Height=77,Width=97}:
                    new Border{Background=Color(HeroArt.Palettes[group-3][n]),Width=50,Height=22,CornerRadius=new CornerRadius(3)};
                var tile=Tile(sample,portraitStyle!=null && values[group]==n,shape?122:66,shape?85:35,
                    delegate{portraitStyle=pick;Portrait();EditStyle();});
                tile.ToolTip=labels[group]+" · "+(n+1);
                bar.Children.Add(tile);
            }
            form.Children.Add(bar);
        }
        var clear=Tile("Usar retrato original",portraitStyle==null,209,38,delegate{portraitStyle=null;Portrait();EditStyle();});
        clear.HorizontalAlignment=HorizontalAlignment.Left;
        clear.Margin=new Thickness(136,7,0,0);
        form.Children.Add(clear);
    }
    static void Originals() {
        Find<Grid>("TechPanel").Visibility=Find<StackPanel>("ClanBar").Visibility=Visibility.Collapsed;
        Find<Grid>("Salon").Visibility=Visibility.Visible;
        var panel=Find<StackPanel>("Edits");
        panel.Children.Clear();
        var header=Text("Escolha o visual do mapa",20,"#FFDB98",645);
        header.Margin=new Thickness(0,0,0,12);panel.Children.Add(header);
        var choices=new WrapPanel{Width=713};
        for(int i=0;i<=model.faces.Length;i++){
            int index=i;
            var actor=i<model.faces.Length?model.faces[i]:null;
            var col=new StackPanel();
            var shot=new Image{Height=164,Width=178,Stretch=Stretch.Uniform};
            RenderOptions.SetBitmapScalingMode(shot,BitmapScalingMode.HighQuality);
            shot.Source=actor==null?HeroArt.Zero(model.zero,null):Read(actor.portrait,380);
            col.Children.Add(shot);
            var label=Text(actor==null?Zero:actor.title,15,"#F4DCB0",193);
            label.Margin=new Thickness(0,8,0,0);label.TextAlignment=TextAlignment.Center;col.Children.Add(label);
            choices.Children.Add(Tile(col,actor!=null && actor.id==body,226,225,delegate{
                if(index==model.faces.Length)Find<ComboBox>("Variants").SelectedItem=Zero;
                else{body=model.faces[index].id; Portrait();Originals();}
            }));
        }
        panel.Children.Add(choices);
    }
    static void Show(bool dress) {
        squad=false;Highlight(Find<Button>("Squad"),false);
        Highlight(Find<Button>("StyleTab"),false);
        Find<Grid>("Salon").Visibility=Visibility.Collapsed;
        Find<Button>("Tech").Content=active==Base?"Personagens":"Habilidades";
        Highlight(Find<Button>("Tech"),!dress);
        Highlight(Find<Button>("Wardrobe"),dress);
        Find<Grid>("TechPanel").Visibility=Find<StackPanel>("ClanBar").Visibility=dress?Visibility.Collapsed:Visibility.Visible;
        Find<Grid>("DressPanel").Visibility=dress?Visibility.Visible:Visibility.Collapsed;
        if(dress) Dress();
        if(!dress && active==Base) Originals();
        Find<Grid>("TechPanel").IsEnabled=active!=Base;
        Find<ComboBox>("Clan").IsEnabled=active!=Base;
        Find<TextBlock>("Hint").Text=dress?"A peça selecionada aparece no quadro da prévia. O visual completo é aplicado no jogo.":active==Base?"Os originais mantêm as técnicas da classe. Clique em + para criar um conjunto ou escolha Zero Four.":"Escolha uma técnica por espaço. O mapa e a batalha usam os movimentos da classe.";
        if(dress && active==Zero) Find<TextBlock>("Hint").Text="O traje de banho e o yukata aparecem no mapa. Em luta, essas duas vestes usam a animação de combate padrão.";
    }
    static void Save(bool reset) {
        if(!reset && SamePassive(chosen[kinds[4]=="chase"?2:3],chosen[4])) return;
        string name=reset?Base:active;
        if(!reset && active==draft) {
            name=profileName.Text.Trim();
            if(!System.Text.RegularExpressions.Regex.IsMatch(name,@"^[A-Za-z0-9À-ÖØ-öø-ÿ _-]{1,24}$") ||
               model.profiles.Keys.Any(k=>k!=draft && String.Equals(k,name,StringComparison.OrdinalIgnoreCase))) {
                EditStyle();
                Find<TextBlock>("Hint").Text="Escolha outro nome de até 24 caracteres. Use letras, números, espaços, hífen ou sublinhado.";
                profileName.Focus();return;
            }
        }
        var pick=reset || active==Base?null:Kit();
        Console.WriteLine(json.Serialize(new {avatar=name,build=pick,body=reset?model.category:body,look=reset?0:look,reset=reset,style=reset?null:portraitStyle,donors=0,gear=changes,pets=model.equipped}));
        Console.Out.Flush();
        win.Close();
    }
    [STAThread] static int Main(string[] args) {
        if(args.Length<1 || !Console.IsInputRedirected || !Console.IsOutputRedirected) return 2;
        Console.OutputEncoding=new System.Text.UTF8Encoding(false);
        if(args[0]=="--arena"){
            // BattlePlugin places the bitmap at its own pixel size. Fill its
            // viewport, keeping the ground centered and proportions intact.
            using(var buffer=new MemoryStream()){
                Console.OpenStandardInput().CopyTo(buffer);
                buffer.Position=0;
                var frame=BitmapFrame.Create(buffer,BitmapCreateOptions.IgnoreColorProfile,BitmapCacheOption.OnLoad);
                const int w=1330,h=845;
                double arenaScale=Math.Max((double)w/frame.PixelWidth,(double)h/frame.PixelHeight);
                var visual=new DrawingVisual();
                using(var dc=visual.RenderOpen()){
                    double width=frame.PixelWidth*arenaScale,height=frame.PixelHeight*arenaScale;
                    dc.DrawImage(frame,new Rect((w-width)/2,(h-height)/2,width,height));
                }
                var image=new RenderTargetBitmap(w,h,96,96,PixelFormats.Pbgra32);
                image.Render(visual);
                var output=new JpegBitmapEncoder{QualityLevel=95};
                output.Frames.Add(BitmapFrame.Create(image));
                buffer.SetLength(0);
                output.Save(buffer);
                buffer.Position=0;
                buffer.CopyTo(Console.OpenStandardOutput());
            }
            return 0;
        }
        model=json.Deserialize<Model>(Console.In.ReadToEnd());
        if(args[0]=="--event"){
            var png=new PngBitmapEncoder();
            png.Frames.Add(BitmapFrame.Create(HeroArt.EventTitle(model.scene,model.zero)));
            using(var stream=new System.IO.MemoryStream()){
                png.Save(stream);
                stream.Position=0;
                stream.CopyTo(Console.OpenStandardOutput());
            }
            return 0;
        }
        if(args[0]=="--sprites"){
            HeroArt.Sprites(model.scene,model.size=="world");
            return 0;
        }
        portraitStyle=model.style;
        if(args[0]=="--head" || args[0]=="--body") {
            var png=new PngBitmapEncoder();
            png.Frames.Add(BitmapFrame.Create(model.body==0?HeroArt.Zero(model.zero,model.size,model.column):HeroArt.Render(portraitStyle,model.body,args[0]=="--head",model.scene)));
            using(var memory=new MemoryStream()) {
                png.Save(memory);
                using(var output=Console.OpenStandardOutput()) output.Write(memory.ToArray(),0,(int)memory.Length);
            }
            return 0;
        }
        using(var f=File.OpenRead(args[0])) win=(Window)XamlReader.Load(f);
        var logo = new BitmapImage(new Uri(Path.Combine(Path.GetDirectoryName(Path.GetFullPath(args[0])), "Luna.png")));
        win.Icon = logo;
        Find<Image>("LunaMark").Source = logo;
        var scale=Math.Min(1.0,Math.Min(SystemParameters.WorkArea.Width/1196,SystemParameters.WorkArea.Height/812));
        win.Width=1160*scale+16;win.Height=752*scale+42;
        body=model.body;look=model.look;
        Find<Image>("Scene").Source=Read(model.scene,900);
        Find<TextBlock>("Account").Text=model.name+"     /     "+model.job+"     /     Nv. "+model.level;
        Find<TextBox>("Search").TextChanged+=delegate { if(clan!=null) Cards(true); };
        var select=Find<ComboBox>("Clan");
        select.ItemsSource=model.options.Keys;
        select.SelectionChanged+=delegate{SelectClan((string)select.SelectedItem);};
        var menu=Find<ComboBox>("Variants");
        foreach(string name in model.profiles.Keys)menu.Items.Add(name);
        menu.SelectionChanged+=delegate{ Switch((string)menu.SelectedItem); };
        Find<Button>("Plus").Click+=delegate{ Plus(); };
        menu.SelectedItem=model.active;
        Find<Button>("Tech").Click+=delegate{Show(false);};
        Find<Button>("Squad").Click+=delegate{Team();};
        Find<Button>("StyleTab").Click+=delegate{EditStyle();};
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
            SelectClan((string)select.SelectedItem);
            if(args[1].Contains("squad")) Team();
            if(args[1].Contains("zero")) menu.SelectedItem=Zero;
            if(args[1].Contains("original")) menu.SelectedItem=Base;
            if(args[1].Contains("salon")) {Plus();portraitStyle=new[]{2,1,1,0,1,1,2};Portrait();EditStyle();}
            if(args[1].Contains("wardrobe")) Show(true);
            if(args[1].Contains("senju")) {
                select.SelectedItem="Senju";slot=2;Slots();Cards(true);
            }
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
