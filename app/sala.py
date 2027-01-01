# Jogadores da sala do co-op: ver, ir ate um amigo, chamar um amigo e reviver.
# Um painel avisa o outro pela posicao do personagem, que o proprio jogo ja transmite: parado, ele treme poucos
# centimetros num desenho combinado. Nada passa por servidor de fora. Quem recebe so obedece se tiver deixado.
import ctypes as C
import time
import zlib

import numpy as np

import nucleo as N

LISTAS = ("MappingComponent`1", "NicknameComponent", "HpComponent", "TransformComponent")
RAIZ, REL, MUNDO = 0x1A0, 0x148, 0x280   # ator: componente raiz; componente: posicao relativa e no mundo
VEM, REVIVE = 1, 2
TODOS = 0
INICIO = ((15, 15), (-15, -15), (15, -15))
CENTROS = ((0, 0), (40, 0), (-40, 0), (0, 40), (0, -40), (40, 40), (-40, -40), (40, -40), (-40, 40), (90, 0), (-90, 0), (0, 90), (0, -90))
u32 = C.windll.user32


# ---- o aceno: 3 posicoes de abertura + 4 com 4 bits cada ----
def numero(nome):
    return zlib.crc32(nome.encode("utf-8")) % 1023 + 1


def nivel(k, v):
    return (-10.5 if k % 2 == 0 else -7.5) + 6 * v   # grades alternadas: duas posicoes seguidas nunca sao iguais


def codificar(ordem, quem):
    n = ordem << 10 | quem
    d = [n >> 8 & 15, n >> 4 & 15, n & 15]
    d.append((d[0] + 2 * d[1] + 3 * d[2] + 5) & 15)
    return list(INICIO) + [(nivel(k, v & 3), nivel(k, v >> 2)) for k, v in enumerate(d)]


def decodificar(pts):
    """(ordem, quem) se as 7 ultimas posicoes forem um aceno inteiro."""
    if len(pts) < 7:
        return None
    p = np.array(pts[-7:], dtype=np.float64)
    meio = (p[0] + p[1]) / 2
    p -= meio
    if np.abs(p[:3] - np.array(INICIO)).max() > 1.4:
        return None
    d = []
    for k in range(4):
        v = [(p[3 + k][e] - nivel(k, 0)) / 6 for e in (0, 1)]
        r = [round(x) for x in v]
        if any(abs(x - y) * 6 > 1.4 or not 0 <= y <= 3 for x, y in zip(v, r)):
            return None
        d.append(r[0] | r[1] << 2)
    if d[3] != (d[0] + 2 * d[1] + 3 * d[2] + 5) & 15:
        return None
    n = d[0] << 8 | d[1] << 4 | d[2]
    return n >> 10, n & 1023


class Ouvido:
    """Junta as posicoes que chegam de um jogador e reconhece o aceno."""
    def __init__(self):
        self.pts = []

    def ouvir(self, t, x, y):
        if self.pts and abs(self.pts[-1][1] - x) < 1 and abs(self.pts[-1][2] - y) < 1:
            return None
        self.pts = [p for p in self.pts if t - p[0] < 6][-11:] + [(t, x, y)]
        r = decodificar([(a, b) for _, a, b in self.pts])
        if r:
            self.pts = []
        return r


class Sala:
    def __init__(self, jogo):
        self.j = jogo
        self.listas = {}     # {classe: objeto que segura a lista}
        self.nome = None     # meu nome na sala
        self.ouvidos = {}
        self.console = 0
        self.volta = None    # onde eu estava antes do ultimo teleporte
        self.obedeci = 0.0
        self.velha = 0.0

    # ---- achar a lista do mod (uma vez por sala) ----
    def elem(self, vt):
        """Nome da classe que um vetor guarda."""
        q = self.j.q
        k = q(vt)[0] if N.LO < vt < N.HI else 0
        e = q(k)[0] if N.LO < k < N.HI else 0
        p = q(e + 72)[0] if N.LO < e < N.HI else 0
        b = self.j.ler(p & ~7, 72).tobytes()[p & 7:].split(b"\0")[0] if N.LO < p < N.HI else b""
        return b.decode("ascii", "ignore")

    def vetor_de(self, loc, nome, teto):
        for k in range(teto):
            b = loc - 32 - 8 * k
            w = self.j.q(b, 4)
            if w[1] == 0 == w[2] and k < w[3] <= 4096 and self.elem(w[0]) == nome:
                return b
        return 0

    def quem_cita(self, alvos):
        v = np.array(sorted(alvos), dtype=np.uint64)
        out = []
        for a, d in self.j.blocos(rapido=True):
            u = d.view(np.uint64)
            k = np.minimum(np.searchsorted(v, u), len(v) - 1)
            out += [(a + 8 * int(x), int(u[x])) for x in np.flatnonzero(v[k] == u)]
        return out

    def achar(self):
        j = self.j
        a = j.pai()
        eu = j.q(a + 40)[0] if a else 0
        if not eu:
            return False
        mapas = {self.vetor_de(l, "MappingComponent`1", 16) for l, _ in self.quem_cita([eu])} - {0}
        if not mapas:
            return False
        segura = {l - 24 for l, _ in self.quem_cita(mapas) if j.classe(j.q(l - 24)[0]) == "StructHeap`1"}
        if not segura:
            return False
        opcoes = []
        for l, _ in self.quem_cita(segura):
            v = self.vetor_de(l, "StructHeap", 64)
            if not v:
                continue
            achou = {}
            for h in j.vetor(v):
                n = self.elem(j.q(j.q(h + 24)[0])[0]) if h else ""
                if n in LISTAS:
                    achou[n] = h
            if len(achou) == len(LISTAS):
                opcoes.append(achou)
        # ao reconectar, a lista da sala antiga continua na memoria: vale a que acompanha minha posicao de verdade
        notas = []
        for o in opcoes:
            self.listas = o
            g = self.gente()
            d = self.atraso(g)
            if d is not None:
                notas.append((d < 300, len(g), -d, len(notas), o))
        self.listas = max(notas)[4] if notas else {}
        self.velha = 0.0
        return bool(notas)

    def atraso(self, g):
        """Distancia, em cm, entre onde a lista diz que estou e onde estou."""
        eu = next((p["pos"] for p in g if p["eu"]), None)
        p = self.onde() if eu else None
        return float(np.linalg.norm(np.array(eu) - p)) if p is not None else None

    def conferir(self, g):
        """Se a lista parou de me acompanhar, e de uma sala antiga: larga para procurar a nova."""
        d = self.atraso(g)
        if d is None or d < 1500:
            self.velha = 0.0
        elif not self.velha:
            self.velha = time.time()
        elif time.time() - self.velha > 3:
            self.listas = {}

    def dados(self, nome, n):
        """Bytes da lista, ou nada se ela saiu do lugar."""
        h = self.listas.get(nome)
        a = self.j.q(h + 24)[0] if h else 0
        w = self.j.q(a, 4) if a else [0] * 4
        if not (w[1] == 0 == w[2] and 0 < w[3] <= 4096 and self.elem(w[0]) == nome):
            self.listas = {}
            return b""
        return self.j.ler(a + 32, (n + 7) & ~7).tobytes()

    def gente(self, total=16):
        m = self.dados(LISTAS[0], 8 * total)
        nk = self.dados(LISTAS[1], 258 * total) if m else b""
        hp = self.dados(LISTAS[2], 16 * total) if nk else b""
        tr = self.dados(LISTAS[3], 28 * total) if hp else b""
        if not tr:
            return []
        a = self.j.pai()
        eu = self.j.q(a + 40)[0] if a else 0
        out = []
        for i in range(total):
            ator = int.from_bytes(m[8 * i:8 * i + 8], "little")
            t = int.from_bytes(nk[258 * i:258 * i + 2], "little")
            if not ator or not 0 < t <= 254:
                continue
            nome = nk[258 * i + 2:258 * i + 2 + t].decode("utf-8", "replace")
            vida, base = np.frombuffer(hp[16 * i:16 * i + 8], dtype=np.float32)
            pos = np.frombuffer(tr[28 * i:28 * i + 12], dtype=np.float32).astype(float)
            if ator == eu:
                self.nome = nome
            out.append(dict(nome=nome, vida=float(vida), vida_max=float(base), morto=bool(vida <= 0 or hp[16 * i + 12] == 1), pos=pos.tolist(), eu=ator == eu))
        if not any(p["eu"] for p in out):   # transformado, a lista ainda guarda o corpo antigo
            for p in out:
                p["eu"] = p["nome"] == self.nome
        return out

    # ---- posicao do meu personagem ----
    def raiz(self):
        j = self.j
        a = j.pai()
        o = j.q(a + 40)[0] if a else 0
        r = j.q(o + 24)[0] if o else 0
        w = j.q(r, 5)
        if not (j.eh(r, "UObjectRef") and w[2] == o and w[4]):
            return 0
        return j.q(w[4] + RAIZ)[0]

    def onde(self, c=None):
        c = c or self.raiz()
        if not c:
            return None
        r, m = (self.j.ler(c + d, 24).view(np.float64) for d in (REL, MUNDO))
        ok = len(r) == 3 == len(m) and np.isfinite(m).all() and np.abs(m).max() < 5e6 and np.abs(r - m).max() < 5
        return m.copy() if ok else None

    def por(self, p):
        c = self.raiz()
        if not c or self.onde(c) is None:
            raise N.Erro("Não consegui ler sua posição agora. Solte o personagem e tente de novo.")
        for d in (REL, MUNDO):
            self.j.escrever(c + d, (C.c_double * 3)(*[float(x) for x in p]))

    def outro(self, nome):
        g = self.gente()
        p = next((p for p in g if p["nome"] == nome and not p["eu"]), None)
        if not p:
            raise N.Erro(f"{nome} não está na mesma área que você.")
        return p

    def ir(self, destino, volta=True):
        """Vai para o lado de destino() e segura por uns segundos, ate o chao de la carregar."""
        antes = self.onde()
        if antes is None:
            raise N.Erro("Não consegui ler sua posição agora. Solte o personagem e tente de novo.")
        p = np.array(destino())
        longe = np.linalg.norm(p - antes) > 5000
        alvo = p + np.array([90.0, 0.0, 60.0])
        self.por(alvo)
        if volta:
            self.volta = antes.tolist()
        fim = time.time() + (6 if longe else 1.5)
        while time.time() < fim:
            time.sleep(0.05)
            q = self.onde()
            if q is not None and q[2] < alvo[2] - 400:   # o chao ainda nao carregou: caiu
                self.por(np.array(destino()) + np.array([90.0, 0.0, 60.0]))

    def voltar(self):
        if not self.volta:
            raise N.Erro("Você ainda não teleportou.")
        v = self.volta
        self.ir(lambda: [v[0] - 90, v[1], v[2] - 30], volta=False)
        self.volta = None

    # ---- avisar o painel do amigo ----
    def acenar(self, ordem, quem):
        a = self.onde()
        time.sleep(0.35)
        b = self.onde()
        if a is None or b is None or np.abs(a - b).max() > 1:
            raise N.Erro("Fique parado no chão para chamar. É assim que o seu painel avisa o do amigo.")
        try:
            for mx, my in CENTROS:   # encostado numa parede o jogo empurra o personagem: tenta um pouco para o lado
                if self._tremer(ordem, quem, b[0] + mx, b[1] + my, b[2]):
                    return
        finally:
            self.por(b)
        raise N.Erro("Você está apertado entre paredes ou gente. Vá para um lugar mais aberto e chame de novo.")

    def _tremer(self, ordem, quem, x, y, z):
        for dx, dy in codificar(ordem, quem):
            self.por([x + dx, y + dy, z])
            fim = time.time() + 0.25
            while time.time() < fim:
                time.sleep(0.06)
                q = self.onde()
                if q is None or abs(q[0] - x - dx) > 0.8 or abs(q[1] - y - dy) > 0.8:
                    return False
        return True

    def chamar(self, nome):
        self.outro(nome)
        for _ in range(3):
            self.acenar(VEM, numero(nome))
            fim = time.time() + 2.5
            while time.time() < fim:
                time.sleep(0.2)
                eu = self.onde()
                if eu is not None and np.linalg.norm(np.array(self.outro(nome)["pos"]) - eu) < 600:
                    return True
        return False

    def ouvir(self):
        """Algum amigo esta me chamando? Devolve (ordem, nome de quem chamou)."""
        g = self.gente()
        eu = next((p for p in g if p["eu"]), None)
        t = time.time()
        for p in g:
            if p["eu"]:
                continue
            r = self.ouvidos.setdefault(p["nome"], Ouvido()).ouvir(t, *p["pos"][:2])
            if r and eu and r[0] in (VEM, REVIVE) and r[1] in (TODOS, numero(eu["nome"])) and t - self.obedeci > 2:
                self.obedeci = t
                return r[0], p["nome"]
        return None

    # ---- reviver: digita o comando do proprio mod ----
    def na_frente(self):
        p = C.c_ulong()
        u32.GetWindowThreadProcessId(u32.GetForegroundWindow(), C.byref(p))
        return p.value == self.j.pid

    def achar_console(self):
        j = self.j
        if self.console and j.eh(self.console, "CommandConsoleWidget"):
            return self.console
        self.console = 0
        txt = "/Game/Mods/CoreMod/WBP_CommandConsole.WBP_CommandConsole_C".encode("utf-16-le")
        frases = []
        for a, d in j.blocos(rapido=True):
            b = d.tobytes()
            k = b.find(txt)
            while k >= 0:
                if (a + k - 20) % 8 == 0 and j.eh(a + k - 20, "String"):
                    frases.append(a + k - 20)
                k = b.find(txt, k + 2)
        for l, _ in self.quem_cita(frases) if frases else ():
            if j.eh(l - 16, "CommandConsoleWidget") and j.q(l - 8)[0] == 0:
                self.console = l - 16
        return self.console

    def digitar(self, comando):
        c = self.achar_console()
        if not c:
            raise N.Erro("Não achei o console do mod. No jogo: F1, digite rebirth e Enter.")
        if not self.na_frente():
            raise N.Erro("Deixe o jogo na frente para eu digitar o comando de reviver.")
        escondido = lambda: self.j.ler(c + 40, 8)[0]
        tecla(0x70)
        time.sleep(0.25)
        if escondido():      # ja estava aberto e o F1 fechou: abre de novo
            tecla(0x70)
            time.sleep(0.25)
        if not self.na_frente():
            raise N.Erro("O jogo saiu da frente. Tente de novo.")
        for letra in comando:
            tecla(letra=letra)
            time.sleep(0.02)
        time.sleep(0.1)
        tecla(0x0D)
        time.sleep(0.25)
        if not escondido():
            tecla(0x70)

    def reviver(self):
        eu = next((p for p in self.gente() if p["eu"]), None)
        if eu and not eu["morto"]:
            raise N.Erro("Você está vivo.")
        self.digitar("rebirth")


class _Tecla(C.Structure):
    _fields_ = [("vk", C.c_ushort), ("scan", C.c_ushort), ("flags", C.c_ulong), ("time", C.c_ulong), ("extra", C.c_void_p)]


class _Uniao(C.Union):
    _fields_ = [("ki", _Tecla), ("enche", C.c_ubyte * 32)]


class _Entrada(C.Structure):
    _fields_ = [("tipo", C.c_ulong), ("u", _Uniao)]


def tecla(vk=0, letra=""):
    for solta in (0, 2):
        k = _Tecla(vk, ord(letra) if letra else u32.MapVirtualKeyW(vk, 0), solta | (4 if letra else 0), 0, None)
        e = _Entrada(1, _Uniao(ki=k))
        u32.SendInput(1, C.byref(e), C.sizeof(_Entrada))
        if not letra:
            time.sleep(0.05)
