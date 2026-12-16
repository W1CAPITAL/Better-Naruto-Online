"""The Last Lantern. Deterministic offline campaign, independent of any client."""
from __future__ import annotations

from contextlib import closing
from copy import deepcopy
from dataclasses import dataclass, asdict, field
import json
from pathlib import Path
import sqlite3

REGIONS = (("Vila das Marés","vila"), ("Mata dos Ecos","floresta"), ("Alto do Sino","campo"))
FOES = ("Máscara", "Corvo", "Oni")
HEROES = ("Aya", "Lio", "Taro")
SKILLS = ("Faísca", "Muralha", "Renovar", "Sol nascente")
GEAR = ("Pavio solar", "Manto de linho", "Jade azul")
ENDING = ("O sino volta a tocar. Uma a uma, as famílias põem as lanternas no rio. "
          "Entre as luzes, Aya distingue três pequenas sombras. Os antigos guardiões enfim voltaram para casa.")


@dataclass(frozen=True)
class Mission:
    title: str
    tale: str
    foes: tuple[int,...]
    health: tuple[int,...]
    strength: int
    par: int


QUESTS = (
    Mission("A última lanterna", "A festa vai começar, mas a chama da vila sumiu. Uma máscara foge pelo cais. Aya ainda guarda uma faísca.", (0,), (62,), 7, 3),
    Mission("Pegadas no telhado", "As pegadas se dividem em duas. Lio viu as máscaras esconderem um mapa sob as telhas.", (0,0), (63,66), 8, 5),
    Mission("A carta rasgada", "Um corvo roubou metade da carta. Derrube-o antes que consiga curar os espíritos.", (0,1), (85,74), 11, 6),
    Mission("O sentinela da ponte", "Taro conhece este guardião. Algo o enfureceu. Proteja a equipe quando ele preparar o golpe pesado.", (2,), (258,), 21, 8),
    Mission("O rastro azul", "A carta revela três sinos. O primeiro está preso entre os galhos. Os corvos vigiam a clareira.", (1,1), (122,120), 14, 7),
    Mission("Um nome na casca", "No tronco, Aya reconhece a assinatura do antigo sineiro. As máscaras cercam a árvore.", (0,1,0), (98,101,98), 11, 8),
    Mission("O poço sem fundo", "Lio ouve um pedido de socorro. O eco vem de uma lanterna presa no poço, sob a guarda de um oni.", (0,2), (100,235), 17, 9),
    Mission("Raízes de sombra", "A raiz negra prende o segundo sino. O corvo fortalece a criatura que bloqueia o caminho.", (2,1), (276,112), 19, 10),
    Mission("Subida ao templo", "O último sino está acima das nuvens. Taro abre caminho entre os mensageiros da montanha.", (1,0,1), (141,144,141), 16, 10),
    Mission("Os irmãos de pedra", "Dois guardiões dividem o portão. Concentre os ataques em um deles e guarde energia para o outro.", (2,2), (252,252), 21, 11),
    Mission("Céu sem estrelas", "O fogo das lanternas está preso no salão. Faça os três sinos voltarem a tocar.", (0,2,1), (138,285,132), 20, 12),
    Mission("O senhor da noite", "O sineiro tentou segurar o amanhecer para nunca perder a festa. Liberte-o da máscara e devolva a luz à vila.", (1,2,0), (132,460,135), 24, 14),
)
COUNT = len(QUESTS)


@dataclass
class Battle:
    stage: int
    hp: int
    foes: list[int]
    turn: int = 1
    focus: int = 1
    target: int = 0
    guard_lock: int = 0
    heal_lock: int = 0

    @property
    def alive(self):
        return [i for i, hp in enumerate(self.foes) if hp > 0]


@dataclass(frozen=True)
class Result:
    damage: tuple
    taken: int
    healed: int
    restored: int
    outcome: str = ""
    coins: int = 0
    xp: int = 0
    stars: int = 0
    coupons: int = 0


@dataclass
class Journey:
    stars: list[int] = field(default_factory=lambda:[0]*COUNT)
    coins: int = 0
    xp: int = 0
    gear: list[int] = field(default_factory=lambda:[0,0,0])
    speed: int = 1
    sound: bool = True
    custom_level: int = 0
    battle: Battle | None = None
    challenge: int = 0
    lanterns: int = 0
    coupons: int = 0
    chests: int = 0

    def chest(self,stage):
        if (self.battle or type(stage) is not int or not 0<=stage<self.cleared
                or self.chests & (1<<stage)):
            raise ValueError("Baú local indisponível")
        self.chests |= 1<<stage
        self.coupons += 1000

    def buy_with_coupons(self,part):
        if (self.battle or type(part) is not int or part not in range(3)
                or self.gear[part]>=5 or self.coupons<1000*self.cost(part)):
            raise ValueError("Cupons insuficientes ou melhoria indisponível")
        self.coupons -= 1000*self.cost(part)
        self.gear[part] += 1

    def collect(self, index):
        if self.battle or not 0<=index<9 or index//3>self.cleared//4 or self.lanterns & (1<<index):
            raise ValueError("Lanterna indisponível")
        self.lanterns |= 1<<index
        self.coins += 20
        self.xp += 10

    @property
    def cleared(self):
        return next((i for i,s in enumerate(self.stars) if not s), COUNT)

    @property
    def level(self):
        return self.custom_level or min(999,1 + self.xp//100)

    @property
    def hp(self):
        return 124 + 10*self.level + 22*self.gear[1]

    @property
    def power(self):
        return 23 + 2*self.level + 4*self.gear[0]

    @property
    def healing(self):
        return self.hp//3 + self.gear[2]*5

    def cost(self, part):
        return 60 + 30*self.gear[part]

    def buy(self, part):
        if self.battle or part not in range(3) or self.gear[part] >= 5 or self.coins < self.cost(part):
            raise ValueError("Melhoria indisponível")
        self.coins -= self.cost(part)
        self.gear[part] += 1

    def xp_pill(self):
        if self.battle or self.custom_level or self.level >= 999:
            raise ValueError("Use a pílula fora de batalha, com nível por experiência abaixo de 999.")
        self.xp += 100

    def set_speed(self, value):
        if type(value) is not int or not 1 <= value <= 10:
            raise ValueError("Velocidade de 1× a 10×.")
        self.speed = value

    def set_level(self, value):
        if self.battle or not isinstance(value,int) or not 0 <= value <= 999:
            raise ValueError("Escolha um nível entre 1 e 999 ou 0 para usar a experiência.")
        self.custom_level = value

    def mission(self, stage):
        if 0 <= stage < COUNT:
            return QUESTS[stage]
        if stage != COUNT or self.cleared < COUNT:
            raise ValueError("Missão bloqueada")
        n = self.challenge
        foes = (n%3,2,(n+1)%3)
        base = (170,158,330)
        return Mission(f"Torre • andar {n+1}", "Uma nova vigília começa a cada vitória. As criaturas ficam mais fortes a cada andar.",
                       foes,tuple(base[k]+n*18 for k in foes),24+n*2,15)

    def begin(self, stage):
        if self.battle or not 0 <= stage <= self.cleared:
            raise ValueError("Missão bloqueada ou em andamento")
        m = self.mission(stage)
        self.battle = Battle(stage,self.hp,list(m.health),focus=min(4,1+self.gear[2]))

    def intent(self, i):
        b = self.battle
        m = self.mission(b.stage)
        k = m.foes[i]
        n = b.turn + i
        d = m.strength
        if k == 1 and n % 3 == 0:
            return ("cura", d+5)
        if k == 2:
            if n % 3 == 0:
                return ("impacto", d*3)
            if n % 3 == 2:
                return ("preparo", 0)
            return ("golpe", d)
        if k == 0 and n % 4 == 0:
            return ("duplo", d*2)
        return ("golpe", d)

    def available(self, move):
        b = self.battle
        if not b:
            return False
        return {0:True, 1:not b.guard_lock, 2:not b.heal_lock and b.focus>=2 and b.hp<self.hp,
                3:b.focus>=4}.get(move,False)

    def act(self, move, target=None):
        b = self.battle
        if not self.available(move):
            raise ValueError("Técnica indisponível")
        if target is not None:
            if target not in b.alive:
                raise ValueError("Alvo indisponível")
            b.target = target
        m = self.mission(b.stage)
        attack = (self.power, self.power*2//3, self.power//3, self.power*2)[move]
        damage = tuple(min(hp,attack) if i == b.target or move==3 else 0 for i,hp in enumerate(b.foes))
        b.foes = [hp-d for hp,d in zip(b.foes,damage)]
        b.focus = min(5,b.focus+(2,1,-2,-4)[move])
        healed = min(self.hp-b.hp,self.healing) if move==2 else 0
        b.hp += healed
        b.guard_lock = 1 if move==1 else 0
        b.heal_lock = 2 if move==2 else max(0,b.heal_lock-1)
        if not b.alive:
            stars = 1 + int(b.hp*2>=self.hp) + int(b.turn<=m.par)
            tower = b.stage == COUNT
            first = tower or not self.stars[b.stage]
            earned = 55 + b.stage*6 if first else 20
            xp = 100 if first else 25
            if tower:
                self.challenge += 1
            else:
                self.stars[b.stage] = max(stars,self.stars[b.stage])
            bonus=100000 if first and not tower else 0
            self.coupons += bonus
            self.xp += xp
            self.coins += earned
            self.battle = None
            return Result(damage,0,healed,0,"win",earned,xp,stars,bonus)
        total = restored = 0
        for i in b.alive:
            kind, amount = self.intent(i)
            if kind == "cura":
                j = max(b.alive,key=lambda j:m.health[j]-b.foes[j])
                gain = min(m.health[j]-b.foes[j],amount)
                b.foes[j] += gain
                restored += gain
            else:
                total += amount
        taken = min(b.hp,(total+3)//4 if move==1 else total)
        b.hp -= taken
        if b.hp == 0:
            self.battle = None
            return Result(damage,taken,healed,restored,"loss")
        b.turn += 1
        if b.target not in b.alive:
            b.target = b.alive[0]
        return Result(damage,taken,healed,restored)

    @classmethod
    def read(cls,data):
        values = json.loads(data)
        if values["battle"] is not None:
            values["battle"] = Battle(**values["battle"])
        j = cls(**values)
        def natural(n):
            return type(n) is int and n>=0
        if (not all(natural(n) for n in [j.coins,j.xp,j.challenge,j.custom_level,j.lanterns,j.coupons,j.chests])
                or j.lanterns>=512 or j.custom_level>999 or len(j.stars)!=COUNT or len(j.gear)!=3 or type(j.speed) is not int or not 1 <= j.speed <= 10
                or any(not natural(x) or x>3 for x in j.stars) or any(j.stars[j.cleared:])
                or j.chests>>j.cleared or any(not natural(x) or x>5 for x in j.gear)):
            raise ValueError("Perfil inválido")
        b = j.battle
        if b:
            m = j.mission(b.stage)
            if (b.stage>j.cleared or len(b.foes)!=len(m.foes) or b.target not in b.alive
                    or not 0<b.hp<=j.hp or not 0<=b.focus<=5 or b.turn<1
                    or any(not natural(x) or x>cap for x,cap in zip(b.foes,m.health))):
                raise ValueError("Batalha inválida")
        return j


class Slots:
    """Three local slots. Refuse to overwrite a newer save from another instance."""
    def __init__(self, folder: Path):
        folder.mkdir(parents=True,exist_ok=True)
        self.path = folder / "lanternas.sqlite3"
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS games (slot INTEGER PRIMARY KEY, rev INTEGER NOT NULL, state TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS prefs (id INTEGER PRIMARY KEY, active INTEGER NOT NULL)")
            db.execute("INSERT OR IGNORE INTO prefs VALUES (1,1)")
            active = db.execute("SELECT active FROM prefs WHERE id=1").fetchone()[0]
        self.select(active)

    def select(self, slot):
        if slot not in (1,2,3):
            raise ValueError("Perfil inválido")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT OR IGNORE INTO games VALUES (?,0,?)",(slot,json.dumps(asdict(Journey()))))
            rev,raw = db.execute("SELECT rev,state FROM games WHERE slot=?",(slot,)).fetchone()
            game = Journey.read(raw)
            db.execute("UPDATE prefs SET active=? WHERE id=1",(slot,))
        self.slot,self.rev,self.game = slot,rev,game

    def commit(self, action, *args):
        # Do not show rewards until the entire turn is durable.
        next_game = deepcopy(self.game)
        result = action(next_game,*args)
        with closing(sqlite3.connect(self.path,timeout=1)) as db, db:
            updated = db.execute("UPDATE games SET rev=rev+1,state=? WHERE slot=? AND rev=?",
                                 (json.dumps(asdict(next_game)),self.slot,self.rev))
            if updated.rowcount!=1:
                raise ValueError("O perfil mudou em outra janela. Reabra a campanha.")
        self.game = next_game
        self.rev += 1
        return result
