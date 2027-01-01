# Nucleo do painel do Wukong: acha os dados do personagem na memoria e muda com conferencia.
# Nao mexe em arquivos do jogo nem no mod co-op. Regra: conferir tudo de novo antes de cada escrita.
import ctypes as C
import json
import os
import subprocess
import time
from ctypes import wintypes as W

import numpy as np

np.seterr(all="ignore")
AQUI = os.path.dirname(os.path.abspath(__file__))
EXE = "b1-Win64-Shipping.exe"
BLOCO = 32 << 20
LO, HI = 0x10000, 0x7FFFFFFFFFFF
k32 = C.WinDLL("kernel32", use_last_error=True)


class MBI(C.Structure):
    _fields_ = [("Base", C.c_uint64), ("AllocBase", C.c_uint64), ("AllocProt", W.DWORD),
                ("Part", W.WORD), ("Size", C.c_uint64), ("State", W.DWORD),
                ("Protect", W.DWORD), ("Type", W.DWORD)]


k32.OpenProcess.restype = W.HANDLE
k32.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
k32.CloseHandle.argtypes = [W.HANDLE]
k32.GetExitCodeProcess.argtypes = [W.HANDLE, C.POINTER(W.DWORD)]
k32.VirtualQueryEx.restype = C.c_size_t
k32.VirtualQueryEx.argtypes = [W.HANDLE, C.c_uint64, C.POINTER(MBI), C.c_size_t]
for _f in (k32.ReadProcessMemory, k32.WriteProcessMemory):
    _f.restype = W.BOOL
    _f.argtypes = [W.HANDLE, C.c_uint64, C.c_void_p, C.c_size_t, C.POINTER(C.c_size_t)]

CATALOGO = {int(k): v for k, v in json.load(open(os.path.join(AQUI, "catalogo.json"), encoding="utf-8")).items()}
POSICAO = {0: "Cabeça", 1: "Corpo", 2: "Braços", 3: "Pernas", 5: "Bastão", 6: "Relíquia", 7: "Amuleto"}

# indices da ficha de atributos (EBGUAttrFloat)
HPMAX, MPMAX, STMAX, TRMAX, FAMAX, VIMAX = 1, 2, 8, 11, 16, 17
HP, MP, ATK, DEF, ST, DMGDEF, TR, FA, VI = 151, 152, 153, 154, 158, 170, 188, 201, 202
ENCHER = {"deus": [(HP, HPMAX)], "vida": [(HP, HPMAX)], "mana": [(MP, MPMAX)], "folego": [(ST, STMAX)], "foco": [(191, 39)],
          "cabaca": [(186, 36)], "transformacao": [(TR, TRMAX)], "espirito": [(VI, VIMAX)], "reliquia": [(FA, FAMAX)], "firmeza": [(160, 10)]}
ACUMULO = (173, 174, 175, 176, 192, 193)  # gelo, fogo, veneno, choque, yin, yang
GRUPO = {ATK: (53, 103), DEF: (54, 104), DMGDEF: (0, 120), 159: (59, 109), 161: (0, 111), 162: (0, 112), 164: (0, 114),
         169: (0, 119), 200: (79, 146), 182: (0, 132), 183: (0, 133), 184: (0, 134), 185: (0, 135)}
# valores que o jogador pode fixar: final, mul, base, atual, minimo, maximo
FIXAR = {"vida": (HPMAX, 51, 101, HP, 50, 500_000), "mana": (MPMAX, 52, 102, MP, 10, 100_000),
         "folego": (STMAX, 58, 108, ST, 10, 50_000), "ataque": (ATK, 53, 103, None, 1, 100_000),
         "defesa": (DEF, 54, 104, None, 0, 1_000_000)}
# tipos de item que a loja pode entregar sem mexer em missao, mapa ou historia
TIPOS_LOJA = {6: "Equipamento", 3: "Material", 4: "Remédio e consumível", 7: "Pílula (aumento permanente)",
              8: "Magia", 9: "Melhoria de bebida", 10: "Melhoria de porongo", 11: "Receita", 18: "Espírito", 19: "Semente"}
# itens vendidos a parte (edicao Deluxe e pre-venda): o painel nao entrega
PAGOS = {"Bastão da Nuvem de Bronze", "Máscara de Ópera Nuo", "Armadura de Esmolas de Ópera Nuo", "Braçadeiras de Couro de Ópera Nuo",
         "Botas de Ópera Nuo", "Sino de Vento", "Porongo Escarlate do Pioneiro"}


# magias que podem ser aprendidas pela loja: transformacoes e feiticos (as outras do tipo 8 sao internas do jogo)
MAGIAS = {5001, 5004, 5006, 5008, 5014, 5016, 5017, 5018, 5019, 5024, 5101, 5102, 5103, 5201, 5202, 5301, 5302}
# linha de evolucao de cada bastao e porongo: o jogo so deixa comprar um de cada linha (lido das tabelas do jogo)
SERIE_BASTAO = {15005: 1, 15003: 1, 15004: 1, 15009: 1, 15010: 1, 15014: 1, 15015: 1, 15019: 1, 15022: 1, 15006: 2, 15007: 2, 15013: 2, 15018: 2,
                15021: 2, 15008: 3, 15011: 3, 15016: 3, 15012: 4, 15020: 4, 15001: 0, 15002: 0, 15017: 0, 15101: 0, 15102: 0}
SERIE_PORONGO = {18001: 1000, 18002: 1000, 18003: 1000, 18004: 1000, 18005: 1000, 18006: 1000, 18010: 1000, 18008: 2000, 18016: 2000,
                 18007: 0, 18009: 0, 18011: 0, 18012: 0, 18013: 0, 18014: 0, 18015: 0, 18017: 0}


class Erro(Exception):
    pass


def achar_pid():
    s = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {EXE}", "/FO", "CSV", "/NH"], capture_output=True,
                       text=True, errors="ignore", creationflags=0x08000000).stdout
    for linha in s.splitlines():
        p = linha.strip('"').split('","')
        if p[0].lower() == EXE.lower():
            return int(p[1])
    return None


class Jogo:
    def __init__(self, pid):
        self.pid = pid
        self.h = k32.OpenProcess(0x0400 | 0x0010 | 0x0028, False, pid)
        if not self.h:
            raise Erro(f"Sem acesso ao jogo (erro {C.get_last_error()}).")
        self.eu = None       # objeto que guarda os atributos do seu personagem
        self.vt_bind = 0
        self.mexidos = {}
        self.fixos = {}      # {nome: valor pedido}
        self.origem = {}     # {nome: (base original do jogo, base que eu escrevi)}
        self.dados = None  # enderecos de progresso, nivel, dinheiro e bolsa
        self.fraco = False   # a tela soltou este personagem: ou o menu cobriu a tela, ou o jogo criou outro
        self.hist = {}       # {personagem: (mexidos, origem)}: a transformacao troca de personagem e depois volta
        self.vt_vel = 0
        self.t_vel = 0.0
        self.ancora = None   # (componente da tela de batalha, deslocamento, classe)
        self.tabelas = []    # tabelas do jogo com personagens de jogador
        self.nomes = {}      # nome de cada classe do jogo ja consultada
        self.vel = None      # (objeto, valores) da velocidade do seu personagem
        self.vel_orig = {}   # {objeto: {indice: (valor do jogo, valor que eu escrevi)}}

    # lembra os enderecos enquanto o jogo for o mesmo, para abrir rapido da proxima vez
    def lembrar(self):
        json.dump(dict(chave=self.chave(), vt=self.vt_bind, ancora=self.ancora, tabelas=self.tabelas, dados=self.dados), open(os.path.join(AQUI, "memoria.json"), "w"))

    def recordar(self):
        try:
            m = json.load(open(os.path.join(AQUI, "memoria.json")))
        except (OSError, ValueError):
            return False
        if m.get("chave") != self.chave():
            return False
        self.vt_bind, self.ancora, self.tabelas = m["vt"], m.get("ancora"), m.get("tabelas") or []
        if m["dados"] and self.conferir(m["dados"]):
            self.dados = m["dados"]
        return self.dados is not None

    def chave(self):
        t = [C.c_uint64() for _ in range(4)]
        k32.GetProcessTimes(W.HANDLE(self.h), *(C.byref(x) for x in t))
        return f"{self.pid}-{t[0].value}"

    def vivo(self):
        c = W.DWORD()
        return bool(k32.GetExitCodeProcess(self.h, C.byref(c))) and c.value == 259

    def fechar(self):
        k32.CloseHandle(self.h)

    # ---- leitura e escrita ----
    def ler(self, a, n):
        b = np.empty(n, dtype=np.uint8)
        lido = C.c_size_t()
        k32.ReadProcessMemory(self.h, int(a), b.ctypes.data, n, C.byref(lido))
        return b[: lido.value & ~7]

    def q(self, a, n=1):
        d = self.ler(a, n * 8) if LO < a < HI else b""
        return d.view(np.uint64).tolist() if len(d) == n * 8 else [0] * n

    def i4(self, a, n=2):
        d = self.ler(a, (n * 4 + 7) & ~7) if LO < a < HI else b""
        return d.view(np.int32)[:n].tolist() if len(d) >= n * 4 else [None] * n

    def escrever(self, a, valor):
        n = C.c_size_t()
        if not k32.WriteProcessMemory(self.h, int(a), C.byref(valor), C.sizeof(valor), C.byref(n)) or n.value != C.sizeof(valor):
            raise Erro("O jogo recusou a mudança.")

    def blocos(self, extra=0, rapido=False):
        """Memoria do jogo em pedacos. Rapido: so os blocos do tamanho que o jogo usa para objetos pequenos (1/10 do total)."""
        a, m = 0, MBI()
        regs, tams = [], {}
        while a < HI and k32.VirtualQueryEx(self.h, a, C.byref(m), C.sizeof(m)):
            if m.State == 0x1000 and m.Type == 0x20000 and m.Protect == 0x04:
                regs.append((m.Base, m.Size, m.AllocBase))
                tams[m.AllocBase] = tams.get(m.AllocBase, 0) + m.Size
            a = m.Base + m.Size
        for base, tam, dono in regs:
            if rapido and not 1 << 19 <= tams[dono] < 1 << 20:
                continue
            for off in range(0, tam, BLOCO):
                d = self.ler(base + off, min(BLOCO + extra, tam - off))
                if len(d) >= 64:
                    yield base + off, d

    # ---- ficha de atributos (vida, mana...) ----
    @staticmethod
    def ficha_ok(f):
        if len(f) != 256 or not np.isfinite(f[:255]).all() or np.abs(f[:255]).max() >= 1e8:
            return False
        if not (50 <= f[HPMAX] < 1e6 and 10 <= f[STMAX] < 1e5 and f[MPMAX] > 0 and f[204:254].max() == 0 == f[204:254].min()):
            return False
        for mx, mu, bs in ((1, 51, 101), (2, 52, 102), (8, 58, 108)):
            if abs(f[mx] - f[bs] * (1 + f[mu] / 1e4)) > 1 + 0.01 * f[mx]:
                return False
        return 0 <= f[HP] <= f[HPMAX] + 1

    def procurar_ficha(self, rapido=False):
        b = self.achar_ficha(rapido)
        if b:
            self.assumir(b)
        return b is not None

    def assumir(self, b):
        """Passa a cuidar deste personagem. Se ele ja foi cuidado antes, lembra o que era original."""
        if b == self.eu:
            return
        if self.eu:
            self.hist[self.eu] = (self.mexidos, self.origem)
        self.mexidos, self.origem = self.hist.pop(b, ({}, {}))
        while len(self.hist) > 20:
            self.hist.pop(next(iter(self.hist)))
        self.eu, self.vel, self.fraco = b, None, False
        self.vt_bind = self.q(b)[0]

    def achar_ficha(self, rapido=False):
        """Acha a ficha do SEU personagem: a unica ligada a barra de vida da tela (muitos ouvintes)."""
        e = self.atual()
        if e:
            return e
        if self.vt_bind:
            binds = []
            for a, d in self.blocos(rapido=rapido):
                u = d.view(np.uint64)
                binds += [a + 8 * int(x) for x in np.flatnonzero(u == np.uint64(self.vt_bind))]
        else:
            arrs = {}
            for a, d in self.blocos(1100):
                u = d.view(np.uint64)
                f = d.view(np.float32)
                n = len(u) - 129
                if n <= 0:
                    continue
                for x in np.flatnonzero(u[:n] == 256):
                    x = int(x)
                    if x >= 3 and u[x - 1] == 0 and u[x - 2] == 0 and LO < u[x - 3] < HI and self.ficha_ok(f[2 * x + 2: 2 * x + 258]):
                        arrs[a + 8 * x - 24] = 16
            listas = self.apontam(arrs)
            binds = list(self.apontam({o: 48 for o in listas}))
        bons = [(self.ouvintes(b), b) for b in binds if self.ler_ficha(b) is not None]
        bons.sort(reverse=True)
        if bons and bons[0][0] >= 20 and (len(bons) == 1 or bons[0][0] >= 2 * bons[1][0]):
            return bons[0][1]
        return None

    def ouvintes(self, b):
        w = self.q(self.q(b, 3)[2], 16)
        return self.q(w[15], 4)[3] if LO < w[15] < HI else 0

    def ler_ficha(self, b):
        """(endereco dos valores, valores) seguindo os ponteiros vivos, ou None."""
        w = self.q(b, 7)
        if w[1] or not LO < w[6] < HI:
            return None
        arr = self.q(w[6], 4)[2]
        d = self.ler(arr, 1056) if LO < arr < HI else b""
        if len(d) != 1056 or int(d[:32].view(np.uint64)[3]) != 256:
            return None
        f = d[32:].view(np.float32)
        return (arr + 32, f) if self.ficha_ok(f) else None

    def ficha(self):
        if self.pai():
            e = self.atual()
            if e and e != self.eu:   # renasceu, transformou ou mudou de mapa: segue o novo na hora
                self.assumir(e)
            self.fraco = False
            return self.ler_ficha(e) if e else None
        if not self.eu or self.q(self.eu)[0] != self.vt_bind:
            return None
        n = self.ouvintes(self.eu)
        self.fraco = n < 20
        return self.ler_ficha(self.eu) if 1 <= n < 100000 else None

    def aplicar(self, on, val):
        """Uma passada com as opcoes ligadas. Devolve os valores atuais, ou None se a ficha sumiu."""
        self.aplicar_vel(val["velocidade"] if "velocidade" in on else None)
        r = self.ficha()
        if r is None:
            return None
        a, f = r
        if f[HP] <= 0:  # morto: nao mexer, deixa o jogo renascer
            return f
        self.fixos = {n: float(val[o]) for n, o in (("vida", "vida_max"), ("mana", "mana_max"), ("folego", "folego_max")) if o in on}
        if self.fixos or self.origem:
            f = self.aplicar_fixos(a, f)
        for nome in on:
            for cur, mx in ENCHER.get(nome, ()):
                if f[mx] > 0 and f[cur] < f[mx]:
                    self.escrever(a + 4 * cur, C.c_float(f[mx]))
        if "status" in on:
            for idx in ACUMULO:
                if f[idx] > 0:
                    self.escrever(a + 4 * idx, C.c_float(0))
        deus = "deus" in on
        atk = val["ataque"] if "ataque" in on else self.natural(f, ATK)
        atk *= (val["dano_x"] if "dano_x" in on else 1) * (1000 if "um_golpe" in on else 1)
        atk = min(atk, 5e7)
        dfs = val["defesa"] if "defesa" in on else self.natural(f, DEF)
        dfs = 1e6 if deus else dfs * (val["defesa_x"] if "defesa_x" in on else 1)
        alvos = {ATK: ({"ataque", "dano_x", "um_golpe"} & on, atk), DEF: (deus or {"defesa", "defesa_x"} & on, dfs),
                 DMGDEF: (deus or "reducao" in on, 1e4 if deus else val["reducao"] * 100),
                 161: ({"critico", "crit_chance"} & on, 1e4 if "critico" in on else val["crit_chance"] * 100),
                 162: ("crit_dano" in on, val["crit_dano"] * 100), 169: ("bonus" in on, val["bonus"] * 100),
                 159: ("recupera" in on, val["recupera"]), 200: ("gasto" in on, val["gasto"]), 164: ("firmeza" in on, 1e4),
                 182: ("gelo" in on, val["gelo"]), 183: ("fogo" in on, val["fogo"]),
                 184: ("veneno" in on, val["veneno"]), 185: ("choque" in on, val["choque"])}
        for idx, (quer, v) in alvos.items():
            if quer or self.mexidos.get(idx):  # desligou: volta ao valor que o jogo calcularia
                v = float(v) if quer else self.natural(f, idx)
                if abs(f[idx] - v) > max(0.005, abs(v) * 1e-5):
                    self.escrever(a + 4 * idx, C.c_float(v))
                self.mexidos[idx] = bool(quer)
        return f

    @staticmethod
    def natural(f, idx):
        """Valor que o proprio jogo calcula: base * (1 + mul)."""
        mul, bas = GRUPO[idx]
        return float(f[bas] * (1 + (f[mul] if mul else 0) / 1e4))

    def aplicar_fixos(self, a, f):
        f = f.copy()
        def por(i, v):
            if abs(f[i] - v) > max(0.05, abs(v) * 1e-5):
                self.escrever(a + 4 * i, C.c_float(v))
                f[i] = v
        for nome, (fim, mul, bas, atual, _, _) in FIXAR.items():
            quer, tem = self.fixos.get(nome), self.origem.get(nome)
            if quer is None and tem is None:
                continue
            fator = max(0.01, 1 + float(f[mul]) / 1e4)
            novo = tem is None or abs(float(f[bas]) - tem[1]) > max(0.05, tem[1] * 1e-4)
            orig = float(f[bas]) if novo else tem[0]   # o jogo recalculou: esse passa a ser o original
            alvo = orig if quer is None else quer / fator
            por(bas, alvo)
            por(fim, alvo * fator)
            if atual is not None and (f[atual] > f[fim] or (quer is not None and tem is None)):
                por(atual, float(f[fim]))
            if quer is None:
                del self.origem[nome]
            else:
                self.origem[nome] = (orig, alvo)
        return f

    # ---- velocidade ----
    def classe(self, vt):
        """Nome da classe do objeto, lido do proprio jogo."""
        if vt not in self.nomes:
            k = self.q(vt)[0]
            p = self.q(k + 72)[0] if LO < k < HI and self.q(k)[0] == k else 0
            b = self.ler(p & ~7, 72).tobytes()[p & 7:].split(b"\0")[0] if LO < p < HI else b""
            if len(self.nomes) > 50000:
                self.nomes.clear()
            self.nomes[vt] = b.decode("ascii", "ignore") or None
        return self.nomes[vt]

    def dono(self, loc):
        """Comeco do objeto em que este endereco esta."""
        w = self.ler(loc - 4096, 4104).view(np.uint64).tolist()
        for i in range(len(w) - 3, -1, -1):
            if w[i + 1] == 0 and LO < w[i] < HI and w[i] % 8 == 0 and self.classe(w[i]):
                return loc - 4096 + 8 * i
        return None

    def ler_vel(self, t):
        d = self.ler(t & ~7, 56)
        f = np.frombuffer(d.tobytes(), dtype=np.float32)[(t & 7) // 4:][:11]
        ok = len(f) == 11 and np.isfinite(f).all() and f[:6].min() > 0 and f[6:8].min() >= 0 and f[:8].max() < 20000 and 0 < f[8] <= 2 and 0 <= f[9:].min() and f[9:].max() < 100
        return f if ok else None

    def eh(self, x, nome):
        return LO < x < HI and x % 8 == 0 and self.classe(self.q(x)[0]) == nome

    def vetor(self, x, teto=4096):
        """Conteudo de um vetor do jogo."""
        w = self.q(x, 4)
        return self.q(x + 32, w[3]) if w[1] == 0 == w[2] and 0 < w[3] <= teto else []

    def valores(self, dic):
        """Valores de um dicionario do jogo: cada entrada ocupa 3 palavras (controle, chave, valor)."""
        x = self.q(dic + 24)[0]
        w = self.q(x, 4)
        return self.q(x + 32, 3 * w[3])[2::3] if w[1] == 0 == w[2] and 0 < w[3] <= 4096 else []

    def pai(self):
        """Atributos do personagem que voce controla agora, pelo componente da tela de batalha (nao muda de lugar)."""
        if not self.ancora:
            return 0
        b, desl, vt = self.ancora
        if self.q(b)[0] != vt or self.classe(vt) != "BPS_BattleMainInfoComp":
            self.ancora = None
            return 0
        a = self.q(b + desl)[0]
        return a if self.eh(a, "BUC_AttrContainer") else 0

    def atual(self):
        """Ficha do personagem controlado agora, direto, sem busca."""
        a = self.pai()
        e = self.q(a + 32)[0] if a else 0
        return e if e and (not self.vt_bind or self.q(e)[0] == self.vt_bind) and self.ler_ficha(e) else 0

    def achar_ancora(self, rapido=True):
        """Uma vez por jogo aberto: acha o componente da tela de batalha que sempre aponta para o seu personagem."""
        eu = self.eu
        if not eu:
            return None
        pais = []
        for a, d in self.blocos(rapido=rapido):
            pais += [a + 8 * int(x) - 32 for x in np.flatnonzero(d.view(np.uint64) == np.uint64(eu))]
        pais = [p for p in pais if self.eh(p, "BUC_AttrContainer")]
        if not pais:
            return None
        vt, achou = np.uint64(self.q(pais[0])[0]), None
        for a, d in self.blocos(rapido=rapido):
            u = d.view(np.uint64)
            for x in np.flatnonzero(u == np.uint64(pais[0])):
                loc = a + 8 * int(x)
                b = self.dono(loc)
                if b and self.eh(b, "BPS_BattleMainInfoComp"):
                    achou = [b, loc - b, self.q(b)[0]]
            for x in np.flatnonzero(u == vt):   # as tabelas dos personagens, para achar a velocidade
                t = self.tabela(a + 8 * int(x))
                if t and t not in self.tabelas:
                    self.tabelas.append(t)
        return achou

    def tabela(self, a):
        """Tabela do jogo onde mora o dono destes atributos (so personagem de jogador)."""
        o = self.q(a + 40)[0]
        return next((x for x in self.q(o, 140)[2:] if self.eh(x, "Chunk")), 0) if self.eh(o, "BGUPlayerCharacterCS") else 0

    def achar_vel(self):
        """(objeto, valores) da velocidade do SEU personagem: mesma vaga dos atributos nas tabelas do jogo."""
        a = self.pai()
        if not a:
            return None
        t = self.tabela(a)
        if t and t not in self.tabelas:
            self.tabelas.append(t)
        for tab in [t] * bool(t) + [x for x in self.tabelas if x != t and self.eh(x, "Chunk")]:
            vaga = next((v.index(a) for v in (self.vetor(y) for y in self.valores(self.q(tab + 40)[0])) if a in v), None)
            if vaga is None:
                continue
            for lista in self.valores(self.q(tab + 24)[0]):
                v = self.vetor(self.q(lista + 16)[0]) if self.eh(lista, "List`1") else []
                if len(v) > vaga and self.eh(v[vaga], "BUC_SpeedCtrlData"):
                    t = self.q(v[vaga] + 48)[0]
                    if self.ler_vel(t) is not None:
                        self.vt_vel = self.q(v[vaga])[0]
                        return v[vaga], t
        return None

    def aplicar_vel(self, x):
        """Multiplica andar, correr e pular. x None: devolve o valor do jogo em todos que foram mudados."""
        if x is None:
            for s in list(self.vel_orig):
                t = self.q(s + 48)[0]
                f = self.ler_vel(t) if self.q(s)[0] == self.vt_vel else None
                for i, (orig, escrito) in self.vel_orig.pop(s).items():
                    if f is not None and abs(float(f[i]) - escrito) < 0.05:
                        self.escrever(t + 4 * i, C.c_float(orig))
            return
        s, t = self.vel or (0, 0)
        f = self.ler_vel(t) if s and self.q(s)[0] == self.vt_vel and self.q(s + 48)[0] == t else None
        if f is None:
            self.vel = None
            if time.time() - self.t_vel > 0.5:
                self.t_vel = time.time()
                self.vel = self.achar_vel()
            return
        guarda = self.vel_orig.setdefault(s, {})
        for i in (0, 1, 2, 6, 7):
            v = float(f[i])
            tem = guarda.get(i)
            orig = tem[0] if tem and abs(v - tem[1]) < 0.05 else v   # o jogo recalculou: esse passa a ser o original
            alvo = min(orig * x, 15000)
            if abs(alvo - v) > 0.05:
                self.escrever(t + 4 * i, C.c_float(alvo))
            guarda[i] = (orig, alvo)
        while len(self.vel_orig) > 20:
            self.vel_orig.pop(next(iter(self.vel_orig)))

    # ---- experiencia, nivel, dinheiro e bolsa ----
    def procurar_dados(self):
        cand = []
        for a, d in self.blocos(128):
            u = d.view(np.uint64)
            i = d.view(np.int32)
            n = len(u) - 11
            if n <= 0:
                continue
            m = (u[1:n + 1] == 0) & (u[:n] > LO) & (u[:n] < HI)
            for j in (3, 4, 5, 6, 7, 8):
                m &= (u[j:n + j] > LO) & (u[j:n + j] < HI)
            x = np.flatnonzero(m)
            xp, tp, tot, z = (i[2 * x + 18 + j] for j in range(4))
            for y in x[(xp >= 0) & (tp >= 0) & (tp <= 5000) & (tot >= xp) & (tot >= 500) & (tot < 10 ** 8) & (z == 0)]:
                y = int(y)
                t = [self.q(int(u[y + j]))[0] for j in (3, 6, 8, 4)]
                if t[0] and t[0] == t[1] == t[2] != t[3] and self.q(int(u[y]))[0]:
                    cand.append(a + 8 * y)
        atores = self.apontam({c: 32 for c in cand})
        for role, actor in self.apontam({x: 40 for x in atores}).items():
            r = dict(role=role, actor=actor, prog=atores[actor])
            if self.conferir(r):
                self.dados = r
                return True
        self.dados = None
        return False

    def apontam(self, alvos):
        """{endereco do objeto dono: alvo} para quem aponta para um dos alvos no deslocamento dado."""
        out = {}
        if not alvos:
            return out
        v = np.array(sorted(alvos), dtype=np.uint64)
        for a, d in self.blocos():
            u = d.view(np.uint64)
            perto = np.flatnonzero((u >= v[0]) & (u <= v[-1]))
            uu = u[perto]
            for x in perto[v[np.minimum(np.searchsorted(v, uu), len(v) - 1)] == uu]:
                alvo = int(u[x])
                dono = a + 8 * int(x) - alvos[alvo]
                c = self.q(dono, 2)
                if LO < c[0] < HI and c[1] == 0:
                    out[dono] = alvo
        return out

    def conferir(self, r=None):
        """Refaz todo o caminho de ponteiros; so devolve se tudo bater."""
        r = r or self.dados
        if not r:
            return None
        ro = self.q(r["role"], 6)
        if not (LO < ro[0] < HI and ro[1] == 0 and ro[5] == r["actor"] and self.q(r["actor"], 5)[4] == r["prog"]):
            return None
        nivel = self.i4(ro[3] + 40)[0]
        xp, pontos, total = self.i4(r["prog"] + 72, 3)
        din = None
        for m in self.lista(self.q(ro[4], 4)[3]):
            tipo, _, valor, alto = self.i4(m + 24, 4)
            if tipo == 1 and alto == 0:
                din = (m + 32, valor)
        if nivel is None or not 1 <= nivel <= 500 or xp is None or not 0 <= xp <= total or not 0 <= pontos <= 5000 or not din:
            return None
        return dict(nivel=nivel, xp=xp, pontos=pontos, total=total, dinheiro=din[1], a_din=din[0], prog=r["prog"], bolsa=ro[4])

    def lista(self, rf):
        w = self.q(rf, 4)
        n = w[3] & 0xFFFFFFFF
        cap = self.q(w[2], 4)[3]
        return self.q(w[2] + 32, n) if 0 < n <= cap <= 4096 else []

    def exigir(self):
        d = self.conferir()
        if not d:
            raise Erro("Os dados mudaram de lugar. Clique em Procurar de novo.")
        return d

    def por_dinheiro(self, v):
        d = self.exigir()
        if not 0 <= v <= 99_999_999:
            raise Erro("Valor fora do limite.")
        self.escrever(d["a_din"], C.c_int32(v))
        return self.exigir()["dinheiro"]

    def por_pontos(self, v):
        d = self.exigir()
        if not 0 <= v <= 999:
            raise Erro("Valor fora do limite.")
        self.escrever(d["prog"] + 76, C.c_int32(v))
        return self.exigir()["pontos"]

    def somar_exp(self, n):
        d = self.exigir()
        if not 0 < n <= 200_000 or d["total"] + n > 50_000_000:
            raise Erro("Valor fora do limite.")
        self.escrever(d["prog"] + 80, C.c_int32(d["total"] + n))
        self.escrever(d["prog"] + 72, C.c_int32(d["xp"] + n))
        return self.exigir()["total"]

    # ---- nivel escolhido ----
    def niveis(self):
        """{nivel: experiencia para o proximo}, lido do proprio jogo e guardado em arquivo."""
        arq = os.path.join(AQUI, "niveis.json")
        if os.path.exists(arq):
            return {int(k): v for k, v in json.load(open(arq)).items()}
        grupos = {}
        for a, d in self.blocos(64):
            u = d.view(np.uint64)
            i = d.view(np.int32)
            n = len(u) - 6
            if n <= 0:
                continue
            x = np.flatnonzero((u[1:n + 1] == 0) & (u[2:n + 2] == 0) & (u[:n] > LO) & (u[:n] < HI))
            nv, xp, tl = i[2 * x + 6], i[2 * x + 7], i[2 * x + 8]
            m = (nv >= 1) & (nv <= 500) & (xp > 0) & (xp < 10 ** 8) & (tl >= 0) & (tl <= 5)
            for y, l, e in zip(x[m], nv[m], xp[m]):
                grupos.setdefault(int(u[y]), {}).setdefault(int(l), set()).add(int(e))
        for g in grupos.values():
            ls = sorted(g)
            if len(ls) >= 100 and ls == list(range(1, len(ls) + 1)) and all(len(v) == 1 for v in g.values()):
                t = {l: next(iter(g[l])) for l in ls}
                if all(t[l] <= t[l + 1] for l in ls[:-2]):
                    json.dump(t, open(arq, "w"))
                    return t
        raise Erro("Não achei a tabela de níveis.")

    def ir_para_nivel(self, alvo):
        t, d = self.niveis(), self.exigir()
        if not d["nivel"] < alvo <= max(t):
            raise Erro(f"Escolha um nível entre {d['nivel'] + 1} e {max(t)}.")
        falta = sum(t[l] for l in range(d["nivel"], alvo)) - d["xp"]
        if falta <= 0:
            return "já pode subir: mate um inimigo"
        if d["total"] + falta >= 90_000_000:
            raise Erro("Nível alto demais de uma vez.")
        self.escrever(d["prog"] + 80, C.c_int32(d["total"] + falta))
        self.escrever(d["prog"] + 72, C.c_int32(d["xp"] + falta))
        self.exigir()
        return f"mate um inimigo para virar nível {alvo}"

    # ---- loja: o jogo entrega o item escolhido no lugar do produto ----
    def produtos(self):
        """[(codigo do produto, item, estoque)] das lojas que voce ja abriu."""
        self.exigir()
        shop = self.q(self.dados["role"], 7)[6]
        out = []
        for s in self.lista(self.q(shop, 4)[3]):
            for e in self.lista(self.q(s, 4)[3]):
                cod, iid, est = self.i4(e + 24, 3)
                if cod and iid in CATALOGO:
                    out.append((cod, iid, est))
        return out

    def procurar_loja(self):
        """Acha a linha de cada produto na tabela da loja: {codigo: endereco}."""
        par = {c: i for c, i, _ in self.produtos()}
        if not par:
            raise Erro("Abra a loja de um santuário uma vez e tente de novo.")
        cods = np.array(sorted(par), dtype=np.int32)
        achou, series = {}, ({}, {})
        ids = [np.array(sorted(s), dtype=np.int32) for s in (SERIE_BASTAO, SERIE_PORONGO)]
        for a, d in self.blocos(128):
            u = d.view(np.uint64)
            i = d.view(np.int32)
            n = len(u) - 10
            if n <= 0:
                continue
            dono = np.flatnonzero((u[1:n + 1] == 0) & (u[2:n + 2] == 0) & (u[:n] > LO) & (u[:n] < HI) & (u[3:n + 3] > LO) & (u[3:n + 3] < HI))
            for k, (tab, col) in enumerate(((SERIE_BASTAO, 14), (SERIE_PORONGO, 13))):
                for y in dono[np.isin(i[2 * dono + 12], ids[k])].tolist():
                    peca = int(i[2 * y + 12])
                    if int(i[2 * y + col]) == tab[peca]:
                        series[k].setdefault(int(u[y]), {})[peca] = a + 8 * y + 4 * col
            x = np.flatnonzero((u[1:n + 1] == 0) & (u[2:n + 2] == 0) & (u[:n] > LO) & (u[:n] < HI) & (u[3:n + 3] > LO) & (u[3:n + 3] < HI))
            x = x[np.isin(i[2 * x + 8], cods)]
            for y in x:
                y = int(y)
                c, iid, _, lim, lote, tp, preco, rst, ap, _ = i[2 * y + 8:2 * y + 18].tolist()
                if par[c] == iid and all(0 <= k <= 5 for k in (lim, lote, tp, rst, ap)) and preco > 0:
                    achou.setdefault(int(u[y]), {}).setdefault(c, []).append(a + 8 * y)
        if not achou:
            raise Erro("Não achei a tabela da loja.")
        vt = max(achou, key=lambda k: len(achou[k]))
        self.loja = {c: e[0] for c, e in achou[vt].items() if len(e) == 1}
        self.vt_loja = vt
        self.series = []   # [(endereco do objeto, da peca, da serie, tabela, peca, serie)] so se a tabela veio inteira
        for k, (tab, col) in enumerate(((SERIE_BASTAO, 14), (SERIE_PORONGO, 13))):
            for v, linhas in series[k].items():
                if len(linhas) == len(tab):
                    self.series += [(e - 4 * col, v, e, peca, tab[peca]) for peca, e in linhas.items() if tab[peca]]
                    break
        return len(self.loja)

    def trava_familia(self, liga):
        """Desligada, o jogo aceita comprar varios da mesma linha. Sempre religa em devolver_loja."""
        for obj, vt, e, peca, serie in getattr(self, "series", ()):
            de, para = (0, serie) if liga else (serie, 0)
            if self.q(obj)[0] == vt and self.i4(obj + 48)[0] == peca and self.i4(e)[0] == de:
                self.escrever(e, C.c_int32(para))

    def iscas(self):
        """Tudo que e remedio ou material a venda por moeda comum: {codigo: (endereco, item original, preco)}."""
        out = {}
        for c, iid, _ in self.produtos():
            e = self.loja.get(c)
            if not e or c in out or CATALOGO[iid]["tipo"] not in (3, 4):
                continue
            v = self.i4(e + 32, 7)
            if self.q(e)[0] == self.vt_loja and v[:2] == [c, iid] and v[5] is not None and v[5] <= 1 and 0 < v[6] <= 1200 \
                    and self.q(self.q(e, 4)[3], 4)[3] & 0xFFFFFFFF == 0:
                out[c] = (e, iid, v[6])
        if not out:
            raise Erro("Não achei nada à venda para usar na troca.")
        return out

    def encomendar(self, item):
        """Qualquer remedio ou material da loja, em qualquer santuario, passa a entregar o item. Devolve o menor preco."""
        if item not in CATALOGO or CATALOGO[item]["tipo"] not in TIPOS_LOJA:
            raise Erro("Esse item não pode ser encomendado.")
        if CATALOGO[item]["nome"] in PAGOS:
            raise Erro("Esse item vem com a edição Deluxe ou a pré-venda do jogo.")
        if CATALOGO[item]["tipo"] == 8 and item not in MAGIAS:
            raise Erro("Essa magia não pode ser encomendada.")
        if self.tem(item):
            raise Erro("Você já tem esse item.")
        self.devolver_loja()
        op = self.iscas()
        self.troca = dict(item=item, linhas={c: (e, iid) for c, (e, iid, _) in op.items()})
        self._por_item(item)
        self.trava_familia(False)
        return min(p for _, _, p in op.values())

    def _por_item(self, item):
        t = self.troca
        for c, (e, iid) in t["linhas"].items():
            if self.q(e)[0] != self.vt_loja or self.i4(e + 32, 2) not in ([c, t["item"]], [c, iid]):
                self.devolver_loja()
                raise Erro("A loja mudou de lugar. Comece de novo.")
        for c, (e, _) in t["linhas"].items():
            self.escrever(e + 36, C.c_int32(item))
        t["item"] = item
        if any(self.i4(e + 32, 2) != [c, item] for c, (e, _) in t["linhas"].items()):
            raise Erro("Não consegui confirmar a troca na loja.")

    def proximo(self, item):
        """Fila: a loja passa a entregar o proximo item."""
        if not getattr(self, "troca", None):
            raise Erro("A loja mudou de lugar. Comece de novo.")
        self._por_item(item)

    def ganhos(self, antes, dinheiro_x=1, xp_x=1):
        """Multiplica o que entrou desde a ultima leitura. Devolve a leitura nova."""
        d = self.conferir()
        if not d:
            return None
        din, tot = d["dinheiro"], d["total"]
        if antes:
            g, x = din - antes[0], tot - antes[1]
            if g > 0 and dinheiro_x > 1:
                din = min(99_999_999, din + int(g * (dinheiro_x - 1)))
                self.escrever(d["a_din"], C.c_int32(din))
            if x > 0 and xp_x > 1:
                mais = min(int(x * (xp_x - 1)), 200_000, max(0, 50_000_000 - tot))
                self.escrever(d["prog"] + 80, C.c_int32(tot + mais))
                self.escrever(d["prog"] + 72, C.c_int32(d["xp"] + mais))
                tot += mais
        return din, tot

    def devolver_loja(self):
        """Volta todos os produtos da loja aos itens de verdade."""
        t = getattr(self, "troca", None)
        self.troca = None
        self.trava_familia(True)
        n = 0
        for c, (e, iid) in (t["linhas"].items() if t else ()):
            if self.q(e)[0] == self.vt_loja and self.i4(e + 32, 2) == [c, t["item"]]:
                self.escrever(e + 36, C.c_int32(iid))
                n += 1
        return n

    def magias(self):
        """Magias e transformacoes ja aprendidas (ActorProgress -> lista de codigos)."""
        w = self.q(self.q(self.exigir()["prog"] + 24)[0], 4)
        n = w[3] & 0xFFFFFFFF
        return set(self.i4(w[2] + 32, n)) if 0 < n <= self.q(w[2], 4)[3] <= 4096 else set()

    def tem(self, item):
        """So para o que e unico: peca e magia."""
        tp = CATALOGO[item]["tipo"]
        return item in ([i for _, i, _ in self.equipamentos()] if tp == 6 else self.magias() if tp == 8 else ())

    def itens(self):
        b = self.q(self.exigir()["bolsa"], 6)
        return [(e, *self.i4(e + 24, 2)) for e in self.lista(b[4])]

    def por_quantidade(self, item, n):
        c = CATALOGO.get(item)
        if not c or c["tipo"] not in (3, 4, 19) or c["max"] < 1:
            raise Erro("Esse item não muda de quantidade.")
        a = [e for e, i, _ in self.itens() if i == item]
        if len(a) != 1:
            raise Erro("Você ainda não tem esse item.")
        n = max(0, min(int(n), c["max"]))
        self.escrever(a[0] + 28, C.c_int32(n))
        return n

    def vestidos(self):
        """uids das pecas em uso (ActorWear -> lista de posicao e uid)."""
        self.exigir()
        wear = self.q(self.dados["actor"], 4)[3]
        return {self.i4(e + 32)[0] for e in self.lista(self.q(wear, 4)[3])} - {None, 0}

    def encher_itens(self, tipos=(3, 4)):
        """Materiais e consumiveis que voce ja tem vao para o maximo que o jogo permite."""
        n = 0
        for e, iid, num in self.itens():
            c = CATALOGO.get(iid)
            if c and c["tipo"] in tipos and c["max"] > 1 and 0 <= num < c["max"]:
                self.escrever(e + 28, C.c_int32(c["max"]))
                n += 1
        return n

    def equipamentos(self):
        """[(endereco do objeto, id, uid)] dos equipamentos na bolsa."""
        b = self.q(self.exigir()["bolsa"], 6)
        out = []
        for e in self.lista(b[5]):
            iid, _, uid, _ = self.i4(e + 32, 4)
            if iid in CATALOGO and CATALOGO[iid]["tipo"] == 6 and uid and uid > 0:
                out.append((e, iid, uid))
        return out

    def transformar(self, uid, de, para):
        tem = self.equipamentos()
        a = [e for e, i, u in tem if u == uid and i == de]
        if len(a) != 1:
            raise Erro("Essa peça mudou. Atualize a lista.")
        if para in [i for _, i, _ in tem]:
            raise Erro("Você já tem essa peça.")
        if CATALOGO[para]["pos"] != CATALOGO[de]["pos"] or CATALOGO[de]["pos"] not in POSICAO:
            raise Erro("A peça nova precisa ser do mesmo tipo.")
        self.escrever(a[0] + 32, C.c_int32(para))
        if para not in [i for _, i, u in self.equipamentos() if u == uid]:
            raise Erro("Não consegui confirmar a troca.")
