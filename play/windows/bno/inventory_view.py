"""Tk resource browser, with bounded rendering and background file I/O."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

from .resources import Inventory, catalog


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
    line(card, title, primary, 12, True)
    line(card, info, colors['muted'], 9)

    buttons = tk.Frame(host, bg=colors['background'])
    buttons.pack(fill='x', pady=(0, 9))
    tools = []
    for name, action in [('Pasta', lambda: choose(True)), ('ZIP ou JSON', lambda: choose(False)),
                         ('Catálogo', lambda: load(None)), ('Exportar JSON', lambda: export())]:
        button = app._button(buttons, name, action, 'primary' if name == 'ZIP ou JSON' else 'quiet')
        button.pack(side='left', padx=(0, 7))
        tools.append(button)

    search = tk.Frame(host, bg=colors['background'])
    search.pack(fill='x', pady=(0, 9))
    tk.Label(search, text='Buscar', bg=colors['background'], fg=colors['muted']).pack(side='left', padx=(0,8))
    view = ttk.Combobox(search, width=14, state='readonly', textvariable=mode,
                        values=('Todos', 'Identificados', 'Falhas', 'Recuperados', 'Sem registro'))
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
                              ('expected','Declarado (B)',115), ('bytes','Observado (B)',122)]:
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
            messagebox.showinfo('Recurso', f'{key}\n\n{state}\nDeclarado {expected} B  •  Observado {seen} B',parent=host)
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
        status.set(f'{offset+1}–{min(len(rows), offset+page_size)} de {len(rows)}   ·   Clique duas vezes para detalhes' if rows else 'Nenhum item neste filtro.')

    def update(*_):
        nonlocal rows, offset
        if app.inventory and not busy:
            rows = list(app.inventory.matches(query.get(), mode.get()))
            offset = 0
            move(0)
    query.trace_add('write',update)
    mode.trace_add('write',update)

    def lock(value):
        nonlocal busy
        busy = value
        for tool in tools + [entry]:
            tool.configure(state='disabled' if busy else 'normal')
        view.configure(state='disabled' if busy else 'readonly')

    def display():
        stats = app.inventory.summary()
        title.set('Referência mobile   ·   57.806 itens   ·   8,34 GB declarados')
        if app.inventory.source == 'Catálogo mobile':
            info.set('Compare uma pasta ou captura. O catálogo só contém nomes e tamanhos.')
        else:
            label = 'recebidos' if app.inventory.source == 'Log do Android' else 'com dados'
            detail = (f"{stats['falhas']} falhas   ·   {stats['recuperados']} recuperados" if label=='recebidos'
                      else f"{stats['foraDoIndice']} fora do índice")
            megabytes = f"{stats['bytesObservados']/1e6:.2f}".replace('.', ',')
            info.set(f"{app.inventory.source}   ·   {stats['comBytes']} {label}   ·   {megabytes} MB   ·   {detail}")
        update()

    def load(path):
        if busy:
            return
        lock(True)
        status.set('Lendo os registros locais…')
        def scan():
            data = Inventory(catalog(index_path))
            return data.read(path) if path else data
        def done(result, error):
            if not host.winfo_exists():
                return
            if error:
                lock(False)
                status.set('Não foi possível ler essa fonte. Confira o formato e o acesso.')
                return
            app.inventory = result
            mode.set('Identificados' if path else 'Todos')
            query.set('')
            lock(False)
            display()
        app._background(scan,done)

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
        load(None)
