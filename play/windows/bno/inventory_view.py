"""Tk resource browser, with bounded rendering and background file I/O."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

from .resources import Inventory, catalog
from .cache_export import cache_locations, export_all, export_zip, profile_directories, scan_live


def render(app, colors, index_path):
    host = app.content
    primary, panel = colors['text'], colors['panel']
    mode = tk.StringVar(value='Identificados' if app.inventory and app.inventory.source != 'Catálogo mobile' else 'Todos')
    query = tk.StringVar()
    status = tk.StringVar(value='Preparando o catálogo…')
    title = tk.StringVar(value='Índice local de recursos')
    info = tk.StringVar(value='Preparando a referência mobile…')
    offset = 0
    page_size = 150
    rows = []
    busy = False

    def line(parent, var, fg, size, bold=False):
        tk.Label(parent, textvariable=var, bg=parent.cget('bg'), fg=fg,
                 font=('Segoe UI', size, 'bold' if bold else 'normal'), anchor='w').pack(fill='x')

    card = app._card(host, 14, 11)
    card.pack(fill='x', pady=(0, 9))
    complete_zip = app._button(card, 'Exportar tudo em ZIP', lambda: save_files(complete=True), 'primary')
    complete_zip.pack(side='right', padx=(12,0))
    summary = tk.Frame(card, bg=card.cget('bg'))
    summary.pack(side='left', fill='x', expand=True)
    line(summary, title, primary, 12, True)
    line(summary, info, colors['muted'], 9)

    buttons = tk.Frame(host, bg=colors['background'])
    buttons.pack(fill='x', pady=(0, 9))
    tools = [complete_zip]
    exports = []
    for name, action in [('Cache PC', lambda: load_cache()), ('Pasta', lambda: choose(True)),
                         ('ZIP ou JSON', lambda: choose(False)), ('Catálogo', lambda: load(None)),
                         ('ZIP do filtro', lambda: save_files(False)), ('Imagens', lambda: save_files(True)),
                         ('JSON', lambda: export())]:
        button = app._button(buttons, name, action, 'quiet')
        button.configure(padx=10,pady=9)
        button.pack(side='left', padx=(0, 5))
        if name in ('ZIP do filtro','Imagens'):
            exports.append(button)
        tools.append(button)

    search = tk.Frame(host, bg=colors['background'])
    search.pack(fill='x', pady=(0, 9))
    tk.Label(search, text='Buscar', bg=colors['background'], fg=colors['muted']).pack(side='left', padx=(0,8))
    view = ttk.Combobox(search, width=17, state='readonly', textvariable=mode,
                        values=('Todos', 'Identificados', 'Prioridade BR', 'Coletados BR', 'Falhas', 'Recuperados', 'Sem registro'))
    view.pack(side='right', padx=(10,0))
    entry = tk.Entry(search, textvariable=query, relief='flat', bg=colors['panel_soft'],
                     fg=primary, insertbackground=primary, font=('Segoe UI', 10))
    entry.pack(fill='x', expand=True, ipady=6)

    footer = tk.Frame(host, bg=colors['background'])
    footer.pack(fill='x', side='bottom', pady=(7,0))
    prev = app._button(footer,'‹',lambda: move(-1),'quiet')
    nxt = app._button(footer,'›',lambda: move(1),'quiet')
    nxt.pack(side='right')
    prev.pack(side='right', padx=5)
    tk.Label(footer, textvariable=status, bg=colors['background'], fg=colors['cyan'],
             font=('Segoe UI', 9), anchor='w').pack(side='left', fill='y')
    style = ttk.Style(host)
    style.configure('Bno.Treeview', background=panel, fieldbackground=panel, foreground=primary,
                    rowheight=26, borderwidth=0, font=('Segoe UI',9))
    style.map('Bno.Treeview', background=[('selected',colors['border'])], foreground=[('selected',primary)])
    table = ttk.Treeview(host, columns=('name','state','expected','bytes'),show='headings',style='Bno.Treeview')
    for col, label, width in [('name','Arquivo e versão',310), ('state','Estado',134),
                              ('expected','Catálogo (B)',115), ('bytes','Observado (B)',122)]:
        table.heading(col, text=label, anchor='w')
        table.column(col, width=width, minwidth=100, stretch=col=='name')
    table.tag_configure('Falha', foreground=colors['red'])
    table.tag_configure('Recuperado', foreground=colors['green'])
    table.tag_configure('Mesmo tamanho', foreground=colors['green'])
    table.tag_configure('Recebido', foreground=colors['cyan'])
    v = ttk.Scrollbar(host, orient='vertical', command=table.yview)
    v.pack(side='right',fill='y')
    table.configure(yscrollcommand=v.set)
    table.pack(fill='both', expand=True)
    def details(_):
        if table.selection():
            key, expected, state, seen = rows[int(table.selection()[0])]
            messagebox.showinfo('Recurso', f'{key}\n\n{state}\nCatálogo {expected} B  •  Cache {seen} B\nA diferença de tamanho, por si só, não indica erro nem atualização disponível.',parent=host)
    table.bind('<Double-1>',details)

    def move(step):
        nonlocal offset
        offset = max(0, offset + step * page_size)
        table.delete(*table.get_children())
        for number, (key, expected, state, size) in enumerate(rows[offset:offset+page_size], offset):
            build, resource = key.split('/', 1)
            table.insert('', 'end', iid=str(number), tags=(state,),
                         values=(resource+'  ·  '+build.removeprefix("PT_NarutoAlpha"), state, expected, size or '—'))
        table.yview_moveto(0)
        prev.configure(state='normal' if offset > 0 else 'disabled')
        nxt.configure(state='normal' if offset + page_size < len(rows) else 'disabled')
        if mode.get() in ('Prioridade BR','Coletados BR'):
            n=sum(app.inventory.has_file(k) for k,*_ in rows)
            status.set(f'{n} de {len(rows)} com arquivo local. ZIP do filtro salva os arquivos locais da lista.')
            return
        status.set(f'{offset+1}–{min(len(rows), offset+page_size)} de {len(rows)}   ·   Clique duas vezes para detalhes' if rows else 'Nenhum item neste filtro.')

    def update(*_):
        nonlocal rows, offset
        if app.inventory and not busy:
            rows = list(app.inventory.matches(query.get(), mode.get()))
            offset = 0
            move(0)
            for button in exports:
                button.configure(state='normal' if app.inventory.location and any(app.inventory.has_file(k) for k,*_ in rows) else 'disabled')
    query.trace_add('write',update)
    mode.trace_add('write',update)

    def lock(value):
        nonlocal busy
        busy = value
        for tool in tools + [entry]:
            tool.configure(state='disabled' if busy else 'normal')
        view.configure(state='disabled' if busy else 'readonly')
        if not busy and (not app.inventory or not app.inventory.location or not rows):
            for button in exports:
                button.configure(state='disabled')

    def display():
        stats = app.inventory.summary()
        title.set('Recursos carregados   ·   '+app.inventory.source)
        if app.inventory.source == 'Catálogo mobile':
            info.set('Exportar tudo usa o cache do PC. Também é possível carregar uma pasta ou captura.')
        elif app.inventory.source == 'Inventário do PC • só lista':
            info.set('O JSON registra o inventário. Use Exportar tudo em ZIP para salvar os arquivos legíveis do cache.')
        else:
            label = 'recebidos' if app.inventory.source == 'Log do Android' else 'com dados'
            detail = (f"{stats['falhas']} falhas   ·   {stats['recuperados']} recuperados" if label=='recebidos'
                      else f"{stats['foraDoIndice']} fora do índice")
            megabytes = f"{stats['bytesObservados']/1e6:.2f}".replace('.', ',')
            if app.inventory.location:
                info.set(f"{stats['comBytes']} arquivos   ·   {megabytes} MB   ·   Exportar tudo ignora os filtros.")
            else:
                info.set(f"{stats['comBytes']} {label}   ·   {detail}   ·   O JSON não contém arquivos.")
        update()

    def load(path,roots=()):
        if busy:
            return
        lock(True)
        status.set('Lendo os registros locais…')
        def scan():
            data = Inventory(catalog(index_path))
            if roots:
                return scan_live(data,roots)
            return data.read(path) if path else data
        def done(result, error):
            if not host.winfo_exists():
                return
            if error:
                lock(False)
                status.set('Não foi possível ler essa fonte. Confira o formato e o acesso.')
                return
            app.inventory = result
            mode.set('Identificados' if path or roots else 'Todos')
            query.set('')
            lock(False)
            display()
            if result.unavailable_reads:
                status.set(f"{result.summary()['comBytes']} arquivos legíveis · {len(result.unavailable_reads)} leituras indisponíveis.")
            elif roots and not result.found:
                status.set('O cache ainda não tem recursos reconhecidos. Volte a esta tela após carregar o jogo.')
        app._background(scan,done)

    def detected_caches():
        return cache_locations(app.install_path.get().strip(),app.settings.get("cache_path"))

    def select_cache():
        roots=detected_caches()
        if roots:
            return roots
        folder=filedialog.askdirectory(title="Selecione a pasta Cache do cliente", parent=host)
        roots=tuple(profile_directories(Path(folder))) if folder else ()
        if folder and not roots:
            status.set('Nenhum perfil de cache em blocos foi localizado nessa pasta.')
        return roots

    def load_cache():
        roots=select_cache()
        if roots:
            load(None,roots)

    def save_files(images=False, *, complete=False):
        if busy:
            return
        source = app.inventory
        roots = ()
        if complete and source and source.cache_roots:
            roots=tuple(dict.fromkeys((*source.cache_roots,*detected_caches())))
        elif complete and (not source or source.source in ('Catálogo mobile','Inventário do PC • só lista')):
            roots=select_cache()
            if not roots:
                return
        elif not source or (not source.location and not (complete and source.source == 'Log do Android')):
            return

        filename = 'BNO-Scraper-Completo.zip' if complete else 'BNO-Imagens.zip' if images else 'BNO-Recursos-PC.zip'
        target=filedialog.asksaveasfilename(defaultextension=".zip",parent=host,initialfile=filename,
                filetypes=[("Pacote de recursos","*.zip")])
        if not target:
            return
        text, option=query.get(), mode.get()
        lock(True)
        status.set("Exportando a captura inteira…" if complete else "Salvando os arquivos do filtro…")

        def operation():
            current = scan_live(Inventory(catalog(index_path)),roots) if roots else source
            result = export_all(current,Path(target)) if complete else export_zip(
                current,Path(target),text,option,images)
            return current,result

        def done(result,error):
            if not host.winfo_exists():
                return
            lock(False)
            if error:
                update()
                status.set("Falha na exportação.")
                msg=(str(error) if type(error)==ValueError and str(error).startswith(("Escolha outro","Nenhum arquivo","Fonte alterada","Cache em uso"))
                     else "Confira a pasta de destino e releia o cache. Se estiver em uso, tente com o jogo fechado.")
                messagebox.showwarning("Exportar ZIP",msg,parent=host)
                return
            current,(saved,missing)=result
            if roots:
                app.inventory=current
                mode.set('Identificados')
                query.set('')
                display()
            else:
                update()
            if saved:
                status.set(f"ZIP salvo · {saved} arquivos · {missing} mudaram · {len(current.unavailable_reads)} leituras indisponíveis")
            else:
                status.set("ZIP salvo   ·   registros do log, sem arquivos de mídia")
            messagebox.showinfo("ZIP salvo",str(Path(target)),parent=host)
        app._background(operation,done)

    def choose(folder):
        path = (filedialog.askdirectory(title='Pasta com recursos versionados',parent=host) if folder else
                filedialog.askopenfilename(title='Captura ZIP ou JSON do BNO',parent=host,
                    filetypes=[('Arquivos de captura','*.zip *.json')]))
        if path:
            load(Path(path))

    def export():
        if busy or not app.inventory:
            return
        target = filedialog.asksaveasfilename(defaultextension='.json',initialfile='BNO-PC-recursos.json',
                    filetypes=[('JSON','*.json')],parent=host)
        if target:
            source, text, option = app.inventory, query.get(), mode.get()
            lock(True)
            status.set('Salvando…')
            def done(_, error):
                if host.winfo_exists():
                    lock(False)
                    status.set('Falha ao salvar o JSON.' if error else 'Lista filtrada salva.')
            app._background(lambda: Path(target).write_text(source.export(text,option), encoding='utf-8'), done)

    if app.inventory:
        display()
    else:
        load(None,detected_caches())
