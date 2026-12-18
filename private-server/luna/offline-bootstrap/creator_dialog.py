"""Local character editor. The child receives only catalog text and a main's build."""
from pathlib import Path
import json
import subprocess
import sys


def choose(game):
    import clan
    name,category,_=game.character()
    state=game.world()
    config=json.loads(Path(__file__).with_name('local_world.json').read_text('utf8'))
    skills=clan.options(game)
    saved=state.get('main_builds',{}).get(str(clan.MAIN_IDS[category-1]))
    data=dict(name=name,job=clan.JOBS[category-1],level=state['level'],current=saved,
              levels=[1,1,*config['local_talent_unlock_levels']['passive']],
              options={key:list(rows.values()) for key,rows in skills.items()})
    result=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve())],
        input=json.dumps(data).encode(),stdout=subprocess.PIPE,check=True,
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if not result.stdout.strip():
        return None
    return category,json.loads(result.stdout)


def setup(game,session):
    # The game thread continues answering ping and movement while the window is open.
    import queue,threading
    if session.get('creator_queue'):
        return
    pending=queue.SimpleQueue()
    session['creator_queue']=pending
    def open_editor():
        try:
            pending.put(choose(game))
        except (OSError,ValueError,subprocess.SubprocessError) as error:
            print('[creator]',type(error).__name__,flush=True)
            pending.put(None)
    threading.Thread(target=open_editor,daemon=True,name='luna-creator').start()


def collect(game,session):
    pending=session.get('creator_queue')
    if not pending or pending.empty():
        return
    result=pending.get()
    session.pop('creator_queue',None)
    if result:
        from clan import configure
        try:
            configure(game,*result)
        except ValueError as error:
            print('[creator]',error,flush=True)
        else:
            session.update(changed_player=True,changed_ninja=0)


def render(data,smoke=False):
    import tkinter as tk
    from tkinter import ttk
    root=tk.Tk()
    root.withdraw()
    root.title('Luna   /   Criador de personagem')
    root.configure(bg='#101924')
    bg,panel,ink,muted,accent='#101924','#19273a','#f4f7fb','#adc1d5','#ffc46b'
    root.option_add('*Font','{Segoe UI} 10')
    root.option_add('*TCombobox*Listbox.background','#20344a')
    root.option_add('*TCombobox*Listbox.foreground',ink)
    style=ttk.Style(root)
    style.theme_use('clam')
    style.configure('TCombobox',fieldbackground='#24384f',foreground=ink,background='#314861',
                    bordercolor='#344d67',arrowcolor=accent,padding=6,selectbackground='#24384f',selectforeground=ink)
    style.map('TCombobox',fieldbackground=[('readonly','#24384f')],foreground=[('readonly',ink)])
    def text(parent,value,size=10,fg=ink,bold=False,**kw):
        return tk.Label(parent,text=value,bg=parent['bg'],fg=fg,anchor='w',
                        font=('Segoe UI',size,'bold' if bold else 'normal'),**kw)
    def button(parent,value,action,primary=False):
        return tk.Button(parent,text=value,command=action,bg=accent if primary else '#283b51',
                         fg=bg if primary else ink,relief='flat',bd=0,activebackground='#f8d99e',
                         cursor='hand2',font=('Segoe UI',10,'bold'),padx=16,pady=8)
    ok=[]
    frame=tk.Frame(root,bg=bg,padx=24,pady=18)
    frame.pack(fill='both',expand=True)
    bar=tk.Frame(frame,bg=bg)
    bar.pack(fill='x')
    text(bar,'S1   /   LUNA      •      PERSONAGEM',9,accent,True).pack(side='left')
    text(bar,data['name']+'    /    '+data['job']+'    /    Nível '+str(data['level']),10,muted,True).pack(side='right')
    text(frame,'Monte seu conjunto',19,ink,True).pack(fill='x',pady=(8,2))
    text(frame,'Cada técnica vem de um ninja com fragmentos em um baú do Luna.',10,muted).pack(fill='x',pady=(0,12))
    entry=tk.Frame(frame,bg=panel,padx=16,pady=12)
    entry.pack(fill='x')
    entry.columnconfigure(1,weight=1)
    names=['Clã','Esotérica','Ataque comum','Perseguição','Passiva I','Passiva II']
    kinds=['special','normal','chase','passive','passive']
    boxes=[]
    for i,label in enumerate(names):
        text(entry,label,10,accent if i==0 else ink,True).grid(row=i,column=0,sticky='w',padx=(0,14))
        box=ttk.Combobox(entry,state='readonly',width=57,height=10)
        box.grid(row=i,column=1,pady=5,sticky='ew')
        boxes.append(box)
        if i:
            lv=data['levels'][i-1]
            text(entry,'Nv. '+str(lv),9,muted if data['level']>=lv else accent,True).grid(row=i,column=2,padx=(10,0))
    help_text=text(frame,'',9,muted,wraplength=640,justify='left',height=3)
    help_text.pack(fill='x',pady=(6,8))
    footer=tk.Frame(frame,bg=bg)
    footer.pack(fill='x')
    choices=[]
    def chosen():
        return [row[box.current()] for row,box in zip(choices,boxes[1:])]
    def describe(event=None):
        selected=chosen()
        if selected[-1] and selected[-1]==selected[-2]:
            help_text.configure(text='Escolha duas passivas diferentes ou deixe a segunda vazia.',fg='#ffac9a')
            return False
        special=selected[0]
        caption='Esotérica de '+special['source']+'   •   '+str(special['cost'])+' chakra   •   Recarga de '+str(special['cd'])+' rodadas'
        help_text.configure(text=caption+'\nAs técnicas de níveis futuros ficam salvas. O Luna usa efeitos próprios no combate.',fg=muted)
        return True
    def rebuild(event=None):
        choices.clear()
        clan=boxes[0].get()
        saved=data.get('current') or {}
        for i,kind in enumerate(kinds):
            pool=[v for v in data['options'][clan] if v['kind']==kind]
            pool.sort(key=lambda v:(v['source'],v['title'],v['id']))
            if i>=2:
                pool=[None]+pool
            choices.append(pool)
            values=[(v['title']+'  ·  '+v['source']+'  #'+str(v['id'])) if v else 'Nenhuma' for v in pool]
            boxes[i+1]['values']=values
            pref=(saved['skills'][i] if clan==saved.get('clan') else -1)
            default=min(2 if i==4 else 1,len(pool)-1) if i>=2 else 0
            boxes[i+1].current(next((j for j,v in enumerate(pool) if (v['id'] if v else 0)==pref),default))
        describe()
    def apply():
        if describe():
            ok.append(dict(clan=boxes[0].get(),skills=[v['id'] if v else 0 for v in chosen()]))
            root.destroy()
    def restore():
        ok.append(None)
        root.destroy()
    boxes[0]['values']=list(data['options'])
    boxes[0].set((data.get('current') or {}).get('clan','Senju'))
    boxes[0].bind('<<ComboboxSelected>>',rebuild)
    for box in boxes[1:]:
        box.bind('<<ComboboxSelected>>',describe)
    rebuild()
    button(footer,'Usar classe padrão',restore).pack(side='left')
    button(footer,'Salvar conjunto',apply,True).pack(side='right')
    button(footer,'Cancelar',root.destroy).pack(side='right',padx=9)
    root.bind('<Escape>',lambda event:root.destroy())
    root.update_idletasks()
    width,height=root.winfo_reqwidth(),root.winfo_reqheight()
    root.geometry('+%d+%d'%(max(0,(root.winfo_screenwidth()-width)//2),max(0,(root.winfo_screenheight()-height)//2)))
    root.resizable(False,False)
    if smoke:
        for name in data['options']:
            boxes[0].set(name)
            rebuild()
            assert describe()
        apply()
    else:
        root.deiconify()
        root.lift()
        root.attributes('-topmost',True)
        root.after(600,lambda:root.attributes('-topmost',False))
        root.mainloop()
    if ok:
        print(json.dumps(ok[0]),flush=True)


if __name__=='__main__':
    render(json.load(sys.stdin.buffer),'--smoke' in sys.argv)
