"""Painel do laboratório local. Compartilha o Store e as regras da CLI."""
import argparse
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import sqlite3
import sys
import tkinter as tk
from tkinter import filedialog, messagebox

from lab import COINS, FLAGS, ITEMS, LIMIT, LOG, NINJAS, ROSTER, TRAINING, Store, change, integer
from visual import ACCENT, BG, CARD, DIM, EDGE, FG, GREEN, INPUT, MENU, icon, landscape, switch_images

BASE = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
PAGES = ("Combate", "Personagem", "Inventário", "Ninjas e teste", "Histórico")
FIELDS = {"damage": "Dano base", "max_hp": "Vida máxima", "health": "Saúde", "max_health": "Saúde máxima", "level": "Nível", "xp": "XP",
          "strength": "Força", "cupons": "Cupons", "lingotes": "Lingotes", "ryos": "Ryos",
          "sol": "Moedas do sol", "lua": "Moedas da lua", "pocao": "Poção",
          "pergaminho_selamento": "Pergaminho de selamento", "medalha_treino": "Medalha de treino"}
ERRORS = (ValueError, sqlite3.Error, OSError)
FONT = "Segoe UI"


def number(raw, name, low=0, high=LIMIT):
    text = str(raw).strip()
    if text.isascii() and text.isdigit() and len(text) <= 10:
        value = int(text)
        if low <= value <= high:
            return integer(value, low, high)
    raise ValueError(f"{name} deve ficar entre {low} e {high}.")


def flat(s):
    return {**s["flags"], **s["coins"], **s["inventory"],
            **{key: s[key] for key in FIELDS if key in s}}


def commit(store, snapshot, edits, action=None):
    """Compare while holding the write lock. Never replay a stale UI gesture."""
    def update(state):
        if state != snapshot:
            raise ValueError("O perfil mudou em outra janela. Recarregue antes de editar.")
        for key, value in edits.items():
            if key in FLAGS:
                change(state, "flag", key, value)
            else:
                low = 1 if key in ("max_hp", "max_health", "level") else 0
                high = 999 if key in ITEMS or key == "level" else LIMIT
                value = number(value, FIELDS[key], low, high)
                change(state, "item" if key in ITEMS else "set", key, value)
        if action:
            if action[0] == "restore":
                state.update(action[1])
            else:
                change(state, *action)
    label = action[0] if action else "painel"
    return store.mutate(label, update)


def frame(parent, bg=None, **kw):
    return tk.Frame(parent, bg=bg or parent["bg"], **kw)


def label(parent, text, size=14, color=FG, bold=False, **kw):
    return tk.Label(parent, text=text, fg=color, bg=parent["bg"], bd=0, padx=0, pady=0,
                    font=(FONT, -size, "bold" if bold else "normal"), **kw)


def button(parent, text, command, primary=False, **kw):
    bg, fg = (ACCENT, "#24140e") if primary else ("#303748", FG)
    hover = "#ffab85" if primary else "#424c61"
    b = tk.Button(parent, text=text, font=(FONT, -14, "bold"), command=command,
                  bg=bg, fg=fg, activebackground=hover, activeforeground=fg, disabledforeground=DIM,
                  relief="flat", bd=0, highlightthickness=0, cursor="hand2", padx=15, pady=8, **kw)
    b.bind("<Enter>", lambda _: b.configure(bg=hover) if b["state"] != "disabled" else None)
    b.bind("<Leave>", lambda _: b.configure(bg=bg if b["state"] != "disabled" else "#262d3b"))
    b.bind("<Return>", lambda _: b.invoke())
    return b


class Panel:
    def __init__(self, root, store):
        self.root, self.store = root, store
        self.saved = store.init()
        self.page = 0
        self.busy = False
        self.session = None
        self.tp = None
        self.loading = False
        self.vars = {}
        self.controls = {}
        self.temp = {k: tk.StringVar(root, v) for k, v in
                     (("enemy", "100"), ("attack", "15"), ("amount", "1"), ("sku", "pocao"))}
        for key in flat(self.saved):
            var = tk.BooleanVar(root) if key in FLAGS else tk.StringVar(root)
            var.trace_add("write", self.modified)
            self.vars[key] = var
        self.switches = switch_images(root)
        root.title("Shinobi Lab 2   •   Treino offline")
        app_icon = BASE / "shinobi.ico"
        if sys.platform == "win32" and app_icon.is_file():
            root.iconbitmap(default=str(app_icon))
        root.configure(bg=BG)
        width = min(1120, root.winfo_screenwidth() - 36)
        height = min(692, root.winfo_screenheight() - 100)
        root.geometry(f"{width}x{height}")
        root.minsize(936, 548)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<Control-s>", lambda e: self.apply())
        root.bind("<F5>", lambda e: self.reload())
        root.bind("<MouseWheel>", self.scroll)
        for index in range(len(PAGES)):
            root.bind(f"<Control-Key-{index+1}>", lambda e, n=index: self.open(n))
        self.rail = frame(root, MENU, width=203)
        self.rail.pack(side="left", fill="y")
        self.rail.pack_propagate(False)
        self.sidebar()
        main = frame(root)
        main.pack(side="left", fill="both", expand=True)
        self.hero = tk.Canvas(main, bg=BG, height=125, highlightthickness=0)
        self.hero.pack(fill="x")
        self.hero.bind("<Configure>", lambda e: self.banner())
        footer = frame(main, MENU, height=73)
        footer.pack(side="bottom", fill="x")
        footer.pack_propagate(False)
        frame(footer, EDGE, height=1).pack(fill="x")
        self.apply_btn = button(footer, "Aplicar seleção", self.apply, True)
        self.apply_btn.pack(side="right", padx=(10, 24), pady=16)
        button(footer, "Recarregar", self.reload).pack(side="right")
        self.status = label(footer, "", 14, DIM, anchor="w", justify="left", wraplength=435)
        self.status.pack(side="left", fill="x", expand=True, padx=(24, 8))
        self.status.bind("<Configure>", lambda e: self.status.configure(wraplength=max(100, e.width - 5)))
        self.view = tk.Canvas(main, bg=BG, highlightthickness=0)
        self.bar = tk.Scrollbar(main, command=self.view.yview, width=12)
        self.view.configure(yscrollcommand=self.bar.set)
        self.view.pack(fill="both", expand=True, side="left")
        self.body = frame(self.view)
        self.body_id = self.view.create_window(0, 0, window=self.body, anchor="nw")
        self.view.bind("<Configure>", self.fit)
        self.body.bind("<Configure>", self.fit)
        self.sync(self.saved)

    def sidebar(self):
        rail = self.rail
        brand = frame(rail)
        brand.pack(anchor="w", padx=18, pady=(18, 12))
        icon(brand, "brand", ACCENT, 37).pack(side="left")
        label(brand, "Shinobi", 21, FG, True).pack(side="left", padx=(8, 0))
        label(brand, " Lab", 21, ACCENT, True).pack(side="left")
        if sys.platform == "win32":
            button(rail, "Jogo ao vivo", self.live).pack(fill="x", padx=14, pady=(0, 4))
        button(rail, "Teleporte local", self.teleport).pack(fill="x", padx=14, pady=(0, 8))
        self.nav = []
        for n, title in enumerate(PAGES):
            if n in (0, 4):
                label(rail, "TREINO" if n == 0 else "PERFIL", 11, DIM, True).pack(
                    anchor="w", padx=24, pady=(19 if n else 0, 10))
            row = frame(rail, height=44)
            row.pack(fill="x", padx=11, pady=2)
            row.pack_propagate(False)
            stripe = frame(row, width=3)
            stripe.pack(side="left", fill="y")
            glyph = icon(row, n, DIM)
            glyph.pack(side="left", padx=(12, 10))
            title_btn = tk.Button(row, text=title, command=lambda i=n: self.open(i), anchor="w",
                                  relief="flat", font=(FONT, -15, "bold"), bd=0, padx=0,
                                  cursor="hand2", activebackground="#2b3040", activeforeground=FG)
            title_btn.pack(side="left", fill="both", expand=True)
            title_btn.bind("<Return>", lambda e, b=title_btn: b.invoke())
            for w in (row, glyph, stripe):
                w.config(cursor="hand2")
                w.bind("<Button-1>", lambda e, i=n: self.open(i))
            self.nav.append((row, stripe, glyph, title_btn))
        box = frame(rail)
        box.pack(side="bottom", fill="x", padx=22, pady=12)
        frame(box, EDGE, height=1).pack(fill="x", pady=(0, 16))
        label(box, "●   Treino offline", 14, GREEN, True).pack(anchor="w")
        label(box, "Edições só no treino", 12, DIM).pack(anchor="w")
        label(box, self.store.path.name, 13, DIM, wraplength=155, justify="left").pack(anchor="w", pady=(5, 0))

    def teleport(self):
        from teleporte import TeleportPanel
        if self.tp and self.tp.win.winfo_exists():
            self.tp.win.deiconify()
            self.tp.win.lift()
        else:
            self.tp = TeleportPanel(self.root)

    def live(self):
        if self.session:
            self.session.win.deiconify()
            self.session.win.lift()
            return
        from sessao import Session
        def closed():
            self.session = None
            if self.root.state() == "withdrawn":
                self.close()
        self.session = Session(self.root, self.root.deiconify, closed)

    def banner(self):
        c, s = self.hero, self.saved
        c.delete("all")
        landscape(c, c.winfo_width(), 125)
        c.create_text(26, 44, text=PAGES[self.page], fill=FG, anchor="w", font=(FONT, -30, "bold"))
        stats = (f"Nível  {s['level']}     /     XP  {s['xp']}     /     Vitórias  {s['wins']}")
        c.create_text(27, 85, text=stats, fill="#e0deed", anchor="w", font=(FONT, -15))

    def fit(self, event=None):
        h, w = self.view.winfo_height(), self.view.winfo_width()
        height = max(self.body.winfo_reqheight(), h)
        self.view.itemconfigure(self.body_id, width=w, height=height)
        self.view.configure(scrollregion=(0, 0, w, height))
        if height > h and not self.bar.winfo_manager():
            self.bar.pack(side="right", fill="y", before=self.view)
        elif height <= h and self.bar.winfo_manager():
            self.bar.pack_forget()

    def scroll(self, event):
        if event.widget.winfo_toplevel() == self.root and self.body.winfo_reqheight() > self.view.winfo_height():
            self.view.yview_scroll(-int(event.delta / 120), "units")

    def open(self, page):
        self.page = page
        for i, (row, stripe, glyph, btn) in enumerate(self.nav):
            color, fg = ("#35272a", ACCENT) if i == page else (MENU, DIM)
            row.configure(bg=color)
            stripe.configure(bg=fg if i == page else color)
            glyph.configure(bg=color)
            glyph.itemconfigure("line", fill=fg)
            glyph.itemconfigure("ring", outline=fg)
            btn.configure(bg=color, fg=fg)
        self.banner()
        self.controls.clear()
        for child in self.body.winfo_children():
            child.destroy()
        self.body.grid_rowconfigure(0, weight=1)
        self.body.grid_columnconfigure((0, 1), weight=1, uniform="cards")
        (self.combat, self.character, self.inventory, self.team, self.history)[page]()
        self.view.yview_moveto(0)
        self.root.after_idle(self.fit)

    def card(self, col, title):
        card = frame(self.body, CARD, highlightbackground=EDGE, highlightthickness=1)
        card.grid(row=0, column=col, sticky="nsew", padx=(24, 8) if col == 0 else (8, 24), pady=20)
        pad = frame(card)
        pad.pack(fill="both", expand=True, padx=20, pady=17)
        label(pad, title, 18, FG, True).pack(anchor="w", pady=(0, 12))
        return pad

    def toggle(self, parent, key, title, desc):
        row = frame(parent)
        row.pack(fill="x", pady=6)
        cb = tk.Checkbutton(row, variable=self.vars[key], indicatoron=False, image=self.switches[0],
                            selectimage=self.switches[1], bd=0, highlightthickness=0,
                            bg=CARD, activebackground=CARD, selectcolor=CARD, relief="flat",
                            offrelief="flat", overrelief="flat", cursor="hand2", takefocus=True)
        cb.pack(side="right", padx=(6, 0))
        cb.bind("<FocusIn>", lambda _: cb.configure(bg=EDGE, selectcolor=EDGE))
        cb.bind("<FocusOut>", lambda _: cb.configure(bg=CARD, selectcolor=CARD))
        for txt, size, color, bold in ((title, 15, FG, True), (desc, 13, DIM, False)):
            line = label(row, txt, size, color, bold, cursor="hand2")
            line.pack(anchor="w")
            line.bind("<Button-1>", lambda _: cb.invoke())
        self.controls[key] = cb

    def field(self, parent, key, title=None):
        row = frame(parent)
        row.pack(fill="x", pady=6)
        var = self.temp[key] if key in self.temp else self.vars[key]
        entry = tk.Entry(row, textvariable=var, width=12, bg=INPUT, fg=FG, relief="flat", bd=0,
                         insertbackground=FG, highlightthickness=1, highlightcolor=ACCENT,
                         highlightbackground="#384154", font=("Consolas", -15), justify="center")
        entry.pack(side="right", ipady=7)
        label(row, title or FIELDS[key], 14).pack(side="left")
        self.controls[key] = entry
        return entry

    def action(self, parent, text, *args):
        b = button(parent, text, lambda: self.run(*args))
        b.pack(fill="x", pady=(10, 0))
        self.controls[args[0]] = b
        return b

    def notice(self, text, color=DIM):
        self.status.configure(text=text, fg=color)

    def changes(self):
        original = flat(self.saved)
        return {k: v.get() for k, v in self.vars.items() if str(v.get()) != str(original[k])}

    def modified(self, *args):
        if self.loading:
            return
        count = len(self.changes())
        self.apply_btn.configure(state="normal" if count else "disabled", bg=ACCENT if count else "#262d3b")
        self.notice((f"{count} alteração pendente" if count == 1 else f"{count} alterações pendentes")
                    if count else "Seleção sincronizada com o perfil local.", ACCENT if count else DIM)

    def sync(self, state):
        self.saved = state
        self.loading = True
        for key, value in flat(state).items():
            self.vars[key].set(value)
        self.loading = False
        self.modified()
        self.open(self.page)

    def combat(self):
        left = self.card(0, "Modificadores")
        self.toggle(left, "god", "God mode", "Bloqueia o dano recebido.")
        self.toggle(left, "infinite_health", "Saúde infinita", "Mantém cheia a saúde gasta em missões.")
        self.toggle(left, "instakill", "Instakill", "Elimina o inimigo no próximo ataque.")
        self.toggle(left, "auto_win", "Vitória automática", "Vence ao iniciar ou avançar um turno.")
        frame(left, EDGE, height=1).pack(fill="x", pady=(12, 8))
        self.field(left, "damage")
        s = self.saved
        label(left, f"Dano por golpe   {s['damage'] + s['strength']}  (base + força)",
              13, DIM, wraplength=285, justify="left").pack(anchor="w")
        right = self.card(1, "Arena de treino")
        b = s["battle"]
        active = b and b["status"] == "active"
        status = {"active": "Em combate", "lost": "Derrota", "won": "Vitória"}
        sub = f"{status[b['status']]}    /    Turno {b['round']}" if b else "Aguardando combate"
        label(right, sub, 14, ACCENT, True).pack(anchor="w")
        row = frame(right)
        row.pack(fill="x", pady=(16, 5))
        label(row, "Sua vida", 14).pack(side="left")
        label(row, f"{s['hp']} / {s['max_hp']}", 14, GREEN, True).pack(side="right")
        bar = frame(right, EDGE, height=7)
        bar.pack(fill="x", pady=(0, 10))
        frame(bar, GREEN).place(x=0, y=0, relwidth=s["hp"] / s["max_hp"], relheight=1)
        if active:
            for text, key in (("Vida do inimigo", "enemy_hp"), ("Dano inimigo", "enemy_damage")):
                row = frame(right)
                row.pack(fill="x", pady=12)
                label(row, text).pack(side="left")
                label(row, str(b[key]), 15, FG, True).pack(side="right")
            self.action(right, "Próximo turno", "step")
        else:
            self.field(right, "enemy", "Vida do inimigo")
            self.field(right, "attack", "Dano inimigo")
            if "arena" in s["content"]:
                self.action(right, "Iniciar combate", "battle")
            else:
                self.action(right, "Liberar conteúdo", "unlock")
                label(right, "Libera arena, loja e Teste Shinobi.", 13, DIM).pack(anchor="w", pady=(8, 0))
        if b and b["status"] == "won":
            label(right, "Vida do inimigo  0   •   Vitória registrada", 13, GREEN).pack(anchor="w", pady=(10, 0))
        self.controls["complete"] = button(right, "Treino completo", self.complete, True)
        self.controls["complete"].pack(fill="x", pady=(12, 0))
        label(right, "Ativa tudo, recruta o elenco, conclui o teste, enche os itens e vence uma luta local.",
              13, DIM, wraplength=280, justify="left").pack(anchor="w", pady=(6, 0))

    def complete(self):
        if self.changes():
            self.notice("Aplique ou descarte as edições antes de iniciar o treino.", ACCENT)
            return
        if messagebox.askyesno("Treino completo", "Ativar os seis modificadores, liberar o conteúdo, "
                               "recrutar todo o elenco, concluir o teste com medalha, preencher os itens "
                               "até 999 e registrar uma vitória?\n\nAs moedas e os atributos serão mantidos. "
                               "A vitória dá até 10 XP. Somente o perfil local será alterado.", parent=self.root):
            self.run("complete")

    def character(self):
        left = self.card(0, "Atributos")
        for k in ("level", "xp", "strength", "max_hp", "health", "max_health"):
            self.field(left, k)
        label(left, "Nível de 1 a 999. Alterar a vida máxima cura o perfil.",
              13, DIM, wraplength=295, justify="left").pack(anchor="w", pady=(12, 0))
        right = self.card(1, "Moedas")
        for k in COINS:
            self.field(right, k)
        label(right, "Até 1 bilhão por moeda local.", 13, DIM).pack(anchor="w", pady=(12, 0))

    def inventory(self):
        left = self.card(0, "Itens")
        for key in ITEMS:
            self.field(left, key)
        label(left, "De 0 a 999 unidades por item.", 13, DIM).pack(anchor="w", pady=(6, 12))
        self.toggle(left, "infinite_scrolls", "Pergaminhos ilimitados", "Recrute sem gastar pergaminhos.")
        self.action(left, "Preencher itens até 999", "fill")
        right = self.card(1, "Loja local")
        self.toggle(right, "free_shop", "Compras gratuitas", "Zera o custo em ryos.")
        label(right, f"Saldo salvo    {self.saved['coins']['ryos']} ryos", 14, GREEN).pack(anchor="w", pady=(6, 4))
        for key, price in ITEMS.items():
            cost = 0 if self.saved["flags"]["free_shop"] else price
            tk.Radiobutton(right, text=f"{FIELDS[key]}  •  {cost} ryos", value=key,
                           variable=self.temp["sku"], bg=CARD, fg=FG, font=(FONT, -14), bd=0,
                           activebackground=CARD, activeforeground=ACCENT, selectcolor=INPUT,
                           cursor="hand2").pack(anchor="w", pady=3)
        self.field(right, "amount", "Quantidade")
        if "loja" in self.saved["content"]:
            self.action(right, "Comprar", "buy")
        else:
            self.action(right, "Liberar conteúdo", "unlock")

    def team(self):
        s = self.saved
        left = self.card(0, "Elenco de treino")
        owned = set(s["ninjas"])
        qty = "ilimitados" if s["flags"]["infinite_scrolls"] else s["inventory"]["pergaminho_selamento"]
        label(left, f"{len(owned)} / {len(NINJAS)} recrutados    •    Pergaminhos {qty}", 13, GREEN).pack(anchor="w")
        label(left, "Buscar por nome ou ID", 13, DIM).pack(anchor="w", pady=(10, 4))
        search = tk.Entry(left, bg=INPUT, fg=FG, insertbackground=FG, relief="flat", font=(FONT, -14))
        search.pack(fill="x", ipady=6)
        self.controls["search"] = search
        box = frame(left)
        box.pack(fill="x", pady=(6, 0))
        entries = tk.Listbox(box, height=6, bg=INPUT, fg=FG, bd=0, highlightthickness=0,
                             selectbackground="#443137", selectforeground=ACCENT, exportselection=False,
                             activestyle="none", font=(FONT, -14))
        scrollbar = tk.Scrollbar(box, width=12, command=entries.yview)
        entries.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        entries.pack(side="left", fill="x", expand=True)
        def scroll_list(event):
            entries.yview_scroll(-int(event.delta/120), "units")
            return "break"
        entries.bind("<MouseWheel>", scroll_list)
        self.controls["roster"] = entries
        rows = list(TRAINING.items())
        rows.extend((k, f"{k}   {name}") for k, name in sorted(ROSTER.items(), key=lambda p: (not p[1], p[1], p[0])))
        visible = []

        def current():
            selected = entries.curselection()
            return visible[selected[0]] if selected else None

        def select(event=None):
            key = current()
            title = "Recrutar sem custo" if qty == "ilimitados" else "Recrutar por 1 pergaminho"
            if key in owned:
                title = "Recrutado"
            recruit.configure(state="normal" if key and key not in owned else "disabled",
                              text=title if key else "Nenhum resultado")

        def refresh(*args):
            entries.delete(0, tk.END)
            visible.clear()
            query = query_var.get().strip().casefold()
            for key, title in rows:
                if query in title.casefold():
                    visible.append(key)
                    entries.insert(tk.END, ("✓  " if key in owned else "    ") + title)
            if visible:
                entries.selection_set(0)
            select()

        recruit = button(left, "", lambda: self.run("recruit", current()))
        recruit.pack(fill="x", pady=(8, 0))
        self.controls["single"] = recruit
        entries.bind("<<ListboxSelect>>", select)
        query_var = tk.StringVar(search)
        search.configure(textvariable=query_var)
        search.query = query_var
        trace = query_var.trace_add("write", refresh)
        search.bind("<Destroy>", lambda event: query_var.trace_remove("write", trace))
        refresh()
        if len(owned) < len(NINJAS):
            self.action(left, "Recrutar todos", "recruit", "all")
        label(left, f"{len(ROSTER)} IDs do BNO, incluindo variantes e NPCs, e 3 de treino. Recrutamento em lote gratuito.",
              13, DIM, wraplength=290, justify="left").pack(anchor="w", pady=12)
        right = self.card(1, "Teste Shinobi")
        label(right, f"{s['shinobi']} / 10", 29, ACCENT, True).pack(anchor="w")
        label(right, "Etapas de treino concluídas", 14, DIM).pack(anchor="w", pady=(0, 12))
        if "teste_shinobi" not in s["content"]:
            self.action(right, "Liberar conteúdo", "unlock")
        elif s["shinobi"] < 10:
            self.action(right, "Concluir as 10 etapas", "shinobi")
        elif "shinobi" not in s["rewards"]:
            if s["inventory"]["medalha_treino"] == 999:
                label(right, "Reduza as medalhas para 998 no inventário antes de receber a recompensa.",
                      14, ACCENT, wraplength=270, justify="left").pack(anchor="w")
            else:
                self.action(right, "Receber medalha", "reward")
        else:
            label(right, "Medalha recebida", 15, GREEN, True).pack(anchor="w")
        label(right, "A recompensa é concedida uma vez por perfil.", 13, DIM,
              wraplength=290, justify="left").pack(anchor="w", pady=12)

    def history(self):
        left = self.card(0, "Últimas alterações")
        try:
            db = self.store.connect()
            try:
                rows = db.execute("SELECT datetime(at,'localtime'),action FROM audit ORDER BY seq DESC LIMIT 9").fetchall()
            finally:
                db.close()
        except ERRORS as exc:
            label(left, str(exc), 13, ACCENT, wraplength=270).pack(anchor="w")
            rows = None
        names = dict(complete="Treino completo", fill="Itens preenchidos", recover="Recuperação",
                     painel="Seleção aplicada", restore="Restauração", unlock="Conteúdo liberado",
                     buy="Compra", step="Turno", battle="Combate", recruit="Recrutamento",
                     reward="Medalha", shinobi="Teste concluído", set="Atributos", flag="Opções", item="Itens")
        if rows == []:
            label(left, "Nenhuma alteração registrada.", 14, DIM).pack(anchor="w")
        for stamp, act in rows or []:
            line = frame(left)
            line.pack(fill="x", pady=6)
            label(line, stamp[5:], 13, DIM).pack(side="left")
            label(line, names.get(act, act), 14).pack(side="right")
        right = self.card(1, "Cópias de segurança")
        label(right, "O painel cria uma cópia antes de cada alteração.", 14, DIM,
              wraplength=295, justify="left").pack(anchor="w", pady=(0, 12))
        button(right, "Criar cópia agora", self.backup).pack(fill="x", pady=5)
        button(right, "Restaurar cópia…", self.restore).pack(fill="x", pady=5)
        label(right, "BANCO EM USO", 11, DIM, True).pack(anchor="w", pady=(22, 5))
        label(right, str(self.store.path), 13, FG, wraplength=290, justify="left").pack(anchor="w")

    def apply(self):
        if self.changes():
            return self.run()

    def run(self, *action):
        if self.busy:
            return False
        edits = self.changes()
        if action and edits:
            self.notice("Aplique a seleção ou recarregue o perfil antes desta ação.", ACCENT)
            return False
        self.busy = True
        try:
            active = self.saved["battle"] and self.saved["battle"]["status"] == "active"
            if action == ("battle",) or (action == ("complete",) and not active):
                action = (action[0], number(self.temp["enemy"].get(), "Vida do inimigo", 1),
                          number(self.temp["attack"].get(), "Dano inimigo"))
            elif action == ("buy",):
                action = ("buy", self.temp["sku"].get(), number(self.temp["amount"].get(), "Quantidade", 1, 999))
            result = commit(self.store, self.saved, edits, action)
        except ERRORS as exc:
            self.notice(str(exc), ACCENT)
            LOG.warning("Ação recusada no painel — %s", exc)
            return False
        finally:
            self.busy = False
        self.sync(result)
        if action and action[0] == "complete":
            self.notice(f"Vitória local  •  Teste 10/10  •  Elenco {len(NINJAS)}/{len(NINJAS)}  •  Itens 999", GREEN)
        else:
            self.notice("Ação salva no perfil local." if action else "Seleção aplicada ao perfil local.", GREEN)
        return True

    def discard(self):
        return not self.changes() or messagebox.askyesno(
            "Alterações pendentes", "Descartar as alterações ainda não aplicadas?", parent=self.root)

    def reload(self):
        if self.discard():
            try:
                self.sync(self.store.read())
                self.notice("Perfil recarregado.", GREEN)
            except ERRORS as exc:
                self.notice(str(exc), ACCENT)

    def close(self):
        if self.discard():
            self.root.destroy()

    def backup(self):
        try:
            path = self.store.backup()
            messagebox.showinfo("Cópia do perfil salvo", path, parent=self.root)
        except ERRORS as exc:
            self.notice(str(exc), ACCENT)

    def restore(self):
        if self.changes():
            self.notice("Aplique a seleção ou recarregue antes de restaurar.", ACCENT)
            return
        folder = self.store.path.parent / (self.store.path.name + ".backups")
        name = filedialog.askopenfilename(parent=self.root, title="Escolha uma cópia do laboratório",
                                          initialdir=folder if folder.exists() else self.store.path.parent,
                                          filetypes=[("Perfil local", "*.sqlite3")])
        if not name:
            return
        try:
            before = Store(name).read()
            msg = (f"Restaurar nível {before['level']}, {before['xp']} XP e {before['wins']} vitórias?\n\n"
                   "O perfil atual será preservado em outra cópia.")
            if messagebox.askyesno("Restaurar perfil", msg, parent=self.root):
                self.run("restore", before)
        except ERRORS as exc:
            self.notice(str(exc), ACCENT)


def main():
    parser = argparse.ArgumentParser(description="Painel da simulação local")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--treino", action="store_true", help="Abrir diretamente o treino offline")
    mode.add_argument("--teleporte", action="store_true", help="Abrir diretamente o TP do BNO Play local")
    parser.add_argument("--db", type=Path, default=BASE / "data" / "lab.sqlite3")
    args = parser.parse_args()
    root = tk.Tk()
    root.withdraw()
    try:
        logs = BASE / "logs"
        logs.mkdir(exist_ok=True)
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                            handlers=[RotatingFileHandler(logs / "painel.log", maxBytes=1_000_000,
                                                          backupCount=3, encoding="utf-8")])
        if args.teleporte or (getattr(sys, "frozen", False) and
                              Path(sys.executable).stem.lower() == "shinobitp" and len(sys.argv) == 1):
            from teleporte import TeleportPanel
            view = TeleportPanel(root)
            view.win.protocol("WM_DELETE_WINDOW", root.destroy)
            root.mainloop()
            return 0
        store = Store(args.db)
        try:
            store.init()
        except (ValueError, sqlite3.DatabaseError) as exc:
            if isinstance(exc, sqlite3.OperationalError) or not store.folder.is_dir():
                raise
            LOG.exception("Falha de leitura do perfil")
            if messagebox.askyesno("Recuperar perfil local", f"{exc}\n\nTentar até três cópias e abrir "
                                  "o estado recuperado em outro arquivo? O original será preservado.", parent=root):
                store = store.recover()
                messagebox.showinfo("Perfil recuperado", f"Novo arquivo\n{store.path}", parent=root)
            else:
                name = filedialog.askopenfilename(parent=root, title="Escolher perfil já recuperado",
                                                 initialdir=store.path.parent, filetypes=[("Perfil", "*.sqlite3")])
                if not name:
                    root.destroy()
                    return 1
                store = Store(name)
                if store.path.parent.name.endswith(".backups"):
                    raise ValueError("Escolha um perfil recuperado fora da pasta de cópias.")
                store.read()
        def callback_error(kind, error, trace):
            LOG.error("Falha na interface", exc_info=(kind, error, trace))
            messagebox.showerror("Falha na interface", "Consulte logs/painel.log e recarregue o perfil com F5.", parent=root)

        root.report_callback_exception = callback_error
        panel = Panel(root, store)
        if sys.platform == "win32" and not args.treino:
            panel.live()
        else:
            root.deiconify()
        root.mainloop()
    except ERRORS as exc:
        LOG.exception("Falha ao abrir o painel")
        messagebox.showerror("Falha ao abrir o perfil", f"{args.db}\n\n{exc}\n\nConsulte a recuperação no README.md.", parent=root)
        root.destroy()
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
