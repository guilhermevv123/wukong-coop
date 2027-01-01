# Painel do Wukong Co-op: janela (pywebview) + motor (nucleo.py)
import ctypes as C
import glob
import hashlib
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import winreg
import winsound

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import nucleo as N
import sala as S

u32 = C.windll.user32
PASTA_FOTOS = os.path.join(AQUI, "web", "fotos")
FOTOS = {}
for _arq in ("fotos_livres.json", "fotos.json"):   # a segunda ganha, se a foto existir neste PC
    FOTOS.update({int(k): v for k, v in json.load(open(os.path.join(AQUI, _arq))).items() if os.path.exists(os.path.join(PASTA_FOTOS, v))})
VERSAO = 7
REPO = "guilhermevv123/wukong-coop"
URL_VERSAO = f"https://raw.githubusercontent.com/{REPO}/main/versao.json"
URL_ARQUIVO = f"https://raw.githubusercontent.com/{REPO}/v{{versao}}/app/{{arq}}"
CTRL, ALT, SHIFT = 1, 2, 4
NUM = {str(i): 0x60 + i for i in range(10)} | {"*": 0x6A, "+": 0x6B, "-": 0x6D, ".": 0x6E, "/": 0x6F}


def o(nome, texto, tecla, dica="", val=None, un="", lo=0, hi=0, passo=0):
    return dict(id=nome, texto=texto, tecla=tecla, dica=dica, val=val, un=un, lo=lo, hi=hi, passo=passo)


GRUPOS = [
    dict(titulo="Sobrevivência", itens=[
        o("deus", "Modo deus", "Num 1", "Vida cheia e quase nenhum dano"),
        o("vida", "Vida infinita", "Num 2"), o("mana", "Mana infinita", "Num 3"), o("folego", "Fôlego infinito", "Num 4"),
        o("foco", "Foco infinito", "Num 5"), o("cabaca", "Cabaça infinita", "Num 6", "A cura nunca acaba"),
        o("transformacao", "Transformação sem fim", "Num 9"), o("espirito", "Espírito sempre pronto", "Num 0"),
        o("reliquia", "Relíquia sempre pronta", "Num ."), o("firmeza", "Não perde o equilíbrio", "Num -"),
        o("status", "Sem fogo, gelo, veneno e choque", "Num /")]),
    dict(titulo="Combate", itens=[
        o("um_golpe", "Dano absurdo", "Ctrl+Num 1", "Ataque multiplicado por 1000"), o("critico", "Crítico sempre", "Num +"),
        o("dano_x", "Multiplicar dano", "Ctrl+Num 2", val=2, un="x", lo=0, hi=1000, passo=.5),
        o("defesa_x", "Multiplicar defesa", "Ctrl+Num 3", val=2, un="x", lo=0, hi=100, passo=.5),
        o("gasto", "Gasto de fôlego", "Ctrl+Num 4", "0 não gasta nada, 1 é o normal", val=.5, un="x", lo=0, hi=5, passo=.1)]),
    dict(titulo="Movimento", itens=[
        o("velocidade", "Velocidade", "Ctrl+Num 7", "Andar, correr e pular. 1 é o normal", val=1.5, un="x", lo=.5, hi=5, passo=.25)]),
    dict(titulo="Ganhos", itens=[
        o("dinheiro_x", "Dinheiro ganho", "Ctrl+Num 5", "Fica salvo", val=5, un="x", lo=1, hi=100, passo=1),
        o("xp_x", "Experiência ganha", "Ctrl+Num 6", "Fica salvo", val=5, un="x", lo=1, hi=100, passo=1)]),
    dict(titulo="Atributos", itens=[
        o("vida_max", "Vida máxima", "Shift+F1", val=1000, lo=50, hi=500000), o("mana_max", "Mana máxima", "Shift+F2", val=1000, lo=10, hi=100000),
        o("folego_max", "Fôlego máximo", "Shift+F3", val=1000, lo=10, hi=50000), o("ataque", "Ataque", "Shift+F4", val=999, lo=1, hi=100000),
        o("defesa", "Defesa", "Shift+F5", val=999, lo=0, hi=1000000), o("recupera", "Recuperar fôlego", "Shift+F6", val=999, lo=1, hi=100000),
        o("crit_chance", "Chance de crítico", "Shift+F7", val=100, un="%", lo=0, hi=100), o("crit_dano", "Dano do crítico", "Shift+F8", val=200, un="%", lo=0, hi=10000),
        o("bonus", "Bônus de dano", "Shift+F9", val=100, un="%", lo=0, hi=10000), o("reducao", "Redução de dano", "Shift+F10", val=50, un="%", lo=0, hi=100)]),
    dict(titulo="Resistências", itens=[
        o("gelo", "Gelo", "Ctrl+F1", val=999, lo=0, hi=99999), o("fogo", "Queimadura", "Ctrl+F2", val=999, lo=0, hi=99999),
        o("veneno", "Veneno", "Ctrl+F3", val=999, lo=0, hi=99999), o("choque", "Choque", "Ctrl+F4", val=999, lo=0, hi=99999)])]
SALVAR = [o("dinheiro", "Dinheiro", "Alt+Num 1", "Fica com este valor", val=999999, lo=0, hi=99999999),
          o("nivel", "Ir para o nível", "Alt+Num 2", "Depois mate um inimigo", val=100, lo=2, hi=500),
          o("exp", "Somar experiência", "Alt+Num 3", "Depois mate um inimigo", val=50000, lo=1, hi=200000),
          o("pontos", "Pontos de habilidade", "Alt+Num 4", "Fica com este valor", val=999, lo=0, hi=999)]
LIGA = {i["id"]: i for g in GRUPOS for i in g["itens"]}
APLICA = {i["id"]: i for i in SALVAR}


def tecla(t):
    mod = (CTRL if "Ctrl+" in t else 0) | (ALT if "Alt+" in t else 0) | (SHIFT if "Shift+" in t else 0)
    k = t[t.index("Num "):] if "Num " in t else t.split("+")[-1]
    return mod, NUM[k[4:]] if k.startswith("Num ") else 0x6F + int(k[1:])


TECLAS = [(tecla(i["tecla"]), i["id"]) for i in list(LIGA.values()) + SALVAR]


class Api:
    def __init__(self):
        self._jogo = None
        self._dados = False
        self._on = set()
        self._val = {i["id"]: i["val"] for i in list(LIGA.values()) + SALVAR if i["val"] is not None}
        self._val["aceitar"] = 0   # os amigos podem me chamar e me reviver?
        self._sala = None
        self._gente = []
        self._agindo = False
        self._fila = queue.Queue()
        self._trava = threading.RLock()
        self._sair = False
        self._aviso = dict(n=0, texto="", tipo="info")
        self._estado = "procurando"   # sem_jogo, procurando, esperando, pronto
        self._vals = {}
        self._bolsa = dict(equip=[], itens=[], magias=[])
        self._pedido = None
        self._prep = None      # item pedido enquanto a loja e preparada
        self._nova = None      # atualizacao disponivel
        self._baixando = False
        self._lote = None      # fila de desbloqueio: {itens, feitos, falhas, din, preco, isca, encher}
        self._ganho = None
        self._perdeu = 0.0     # desde quando a tela soltou o personagem (0 = esta tudo certo)
        self._buscas = 0
        self._bolsa_n = 0
        self._cfg = os.path.join(AQUI, "config.json")
        try:
            for k, v in json.load(open(self._cfg)).items():
                if k in self._val:
                    self._val[k] = v
        except (OSError, ValueError):
            pass

    # ---- chamadas da janela ----
    def inicio(self):
        self._enfeites_t.join(4)   # na primeira vez espera a capa ser copiada
        cat = []
        vistos = {}
        for i, c in sorted(N.CATALOGO.items()):
            if c["tipo"] not in N.TIPOS_LOJA or (c["tipo"] == 8 and i not in N.MAGIAS) or 19900 <= i < 20000:
                continue
            chave = (c["nome"], c["tipo"])
            vistos[chave] = vistos.get(chave, 0) + 1
            cat.append(dict(id=i, nome=c["nome"], tipo=c["tipo"], pos=c["pos"], qual=c["qual"], max=c["max"], foto=FOTOS.get(i), ver=vistos[chave], pago=c["nome"] in N.PAGOS))
        for c in cat:
            c["versoes"] = vistos[(c["nome"], c["tipo"])]
        return dict(versao=VERSAO, grupos=GRUPOS, salvar=SALVAR, valores=self._val, catalogo=cat, posicoes=N.POSICAO | {4: "Porongo"}, tipos=N.TIPOS_LOJA)

    def estado(self, tem=-1):
        lt = self._lote
        return dict(estado=self._estado, on=sorted(self._on), vals=self._vals, aviso=self._aviso, gente=self._gente, aceitar=bool(self._val["aceitar"]), agindo=self._agindo, volta=bool(self._sala and self._sala.volta), pedido=self._pedido and dict(item=self._pedido["item"], preco=self._pedido["preco"]), bolsa_n=self._bolsa_n, prep=self._prep,
                    nova=self._nova and dict(versao=self._nova["versao"], notas=str(self._nova.get("notas", ""))),
                    bolsa=self._bolsa if tem != self._bolsa_n else None,
                    lote=lt and dict(total=lt["total"], feitos=lt["feitos"], item=lt["itens"][0] if lt["itens"] else None, preco=lt["preco"]))

    def som(self, toca=True):
        winsound.PlaySound(os.path.join(AQUI, "abertura.wav") if toca else None, winsound.SND_FILENAME | winsound.SND_ASYNC if toca else 0)

    def ligar(self, nome, sim):
        if nome in LIGA:
            (self._on.add if sim else self._on.discard)(nome)
            threading.Thread(target=winsound.Beep, args=(1200 if sim else 500, 90), daemon=True).start()

    def valor(self, nome, v):
        i = LIGA.get(nome) or APLICA.get(nome)
        try:
            v = float(str(v).replace(",", "."))
        except ValueError:
            return self._val.get(nome)
        v = min(max(v, i["lo"]), i["hi"])
        self._val[nome] = v if v % 1 else int(v)
        json.dump(self._val, open(self._cfg, "w"))
        return self._val[nome]

    def aplicar(self, nome):
        v = int(self._val[nome])
        f = dict(dinheiro=lambda j: j.por_dinheiro(v) and f"Dinheiro: {v:,}".replace(",", "."), pontos=lambda j: f"Pontos de habilidade: {j.por_pontos(v)}",
                 exp=lambda j: j.somar_exp(v) and "Experiência somada. Mate um inimigo para subir.", nivel=lambda j: j.ir_para_nivel(v).capitalize())[nome]
        self._mudar(f)

    # ---- amigos da sala ----
    def _agir(self, f):
        """Uma acao por vez, fora das outras filas: algumas levam uns segundos."""
        def faz():
            try:
                if not (self._sala and self._sala.listas):
                    raise N.Erro("Ainda não achei os jogadores da sala. Espere uns segundos dentro da partida.")
                t = f(self._sala)
                if t:
                    self._dizer(t, "ok")
            except N.Erro as e:
                self._dizer(str(e), "erro")
            except Exception as e:
                self._dizer(f"Deu um erro: {type(e).__name__}: {e}"[:160], "erro")
            finally:
                self._agindo = False
        if not self._agindo:
            self._agindo = True
            threading.Thread(target=faz, daemon=True).start()

    def aceitar(self, sim):
        self._val["aceitar"] = int(bool(sim))
        json.dump(self._val, open(self._cfg, "w"))

    def ir_ate(self, nome):
        self._agir(lambda s: s.outro(nome) and (s.ir(lambda: s.outro(nome)["pos"]) or f"Você está com {nome}"))

    def voltar(self):
        self._agir(lambda s: s.voltar() or "Você voltou para onde estava")

    def chamar(self, nome):
        def f(s):
            self._dizer(f"Chamando {nome}. Não se mexa.")
            if s.chamar(nome):
                return f"{nome} chegou"
            raise N.Erro(f"{nome} não veio. Ele precisa estar com o painel na versão 6 e com \"Deixar os amigos me chamarem\" ligado.")
        self._agir(f)

    def chamar_todos(self):
        def f(s):
            self._dizer("Chamando todos. Não se mexa.")
            for _ in range(2):
                s.acenar(S.VEM, S.TODOS)
                time.sleep(0.6)
            return "Chamei todo mundo"
        self._agir(f)

    def reviver(self):
        self._agir(lambda s: s.reviver() or "Comando de reviver enviado")

    def reviver_todos(self):
        def f(s):
            mortos = [p["nome"] for p in s.gente() if p["morto"] and not p["eu"]]
            self._dizer("Avisando os painéis. Não se mexa.")
            for _ in range(2):
                s.acenar(S.REVIVE, S.TODOS)
                time.sleep(0.6)
            return "Avisei: " + ", ".join(mortos) if mortos else "Avisei todos, mas aqui ninguém aparece morto"
        self._agir(f)

    def _obedecer(self, ordem, quem):
        if ordem == S.VEM:
            self._agir(lambda s: s.ir(lambda: s.outro(quem)["pos"]) or f"{quem} chamou você")
        elif ordem == S.REVIVE and any(p["eu"] and p["morto"] for p in self._gente):
            self._agir(lambda s: s.reviver() or f"{quem} reviveu você")

    def quantidade(self, item, n):
        self._mudar(lambda j: f"{N.CATALOGO[item]['nome']}: {j.por_quantidade(item, n)}")

    def encher(self):
        self._mudar(lambda j: f"{j.encher_itens()} itens foram para o máximo")

    def trocar(self, uid, de, para):
        self._mudar(lambda j: j.transformar(uid, de, para) or f"Virou {N.CATALOGO[para]['nome']}. Confira no menu do jogo.")

    def pegar(self, item):
        self._prep = item
        def f(j):
            self._lote = None
            if not getattr(j, "loja", None):
                j.procurar_loja()
            self._pedido = dict(item=item, preco=j.encomendar(item), din=j.exigir()["dinheiro"])
            return "Loja pronta. Siga a barra de baixo."
        self._mudar(f)

    def massa(self, ids, encher=False):
        """Fila de desbloqueio: a cada compra na loja, o mesmo produto passa a entregar o proximo item."""
        self._prep = next(iter(ids), None)
        def f(j):
            nomes = {N.CATALOGO[i]["nome"] for _, i, _ in j.equipamentos()}
            tem = {i for _, i, n in j.itens() if n > 0} | j.magias()
            itens = [i for i in dict.fromkeys(ids) if i in N.CATALOGO and N.CATALOGO[i]["nome"] not in N.PAGOS and i not in tem
                     and not (N.CATALOGO[i]["tipo"] == 6 and N.CATALOGO[i]["nome"] in nomes)]
            if not itens:
                return "Você já tem tudo dessa lista."
            if not getattr(j, "loja", None):
                j.procurar_loja()
            preco = j.encomendar(itens[0])
            din = j.exigir()["dinheiro"]
            if din < preco * len(itens):
                j.devolver_loja()
                raise N.Erro(f"Precisa de pelo menos {preco * len(itens)} de dinheiro e você tem {din}. Aumente em Poderes e volte aqui.")
            self._pedido = None
            self._lote = dict(itens=itens, total=len(itens), feitos=0, falhas=[], seguidas=0, din=din, preco=preco, encher=encher)
            return "Fila pronta. Abra a loja do santuário e vá comprando."
        self._mudar(f)

    def pular(self):
        self._mudar(lambda j: self._andar(j, True) or "Pulei esse item")

    def parar(self):
        self._mudar(lambda j: self._fim_lote(j))

    def terminar(self):
        def f(j):
            j.devolver_loja()
            self._pedido = None
            return "A loja voltou ao normal"
        self._mudar(f)

    # ---- por dentro ----
    def _andar(self, j, pulou=False):
        lt = self._lote
        if not lt:
            return
        item = lt["itens"].pop(0)
        if not pulou:
            lt["feitos"] += 1
        else:
            lt["total"] -= 1
        if not lt["itens"]:
            return self._fim_lote(j)
        j.proximo(lt["itens"][0])
        return None

    def _fim_lote(self, j):
        lt, self._lote = self._lote, None
        if not lt:
            return "Nada na fila"
        j.devolver_loja()
        if lt["encher"] and not lt["itens"]:
            j.encher_itens()
        return f"Pronto: {lt['feitos']} itens novos. A loja voltou ao normal."

    def _passo_pedido(self, j):
        """Um item so: comprou, a loja ja volta ao normal sozinha."""
        p, d = self._pedido, j.conferir()
        if not p or not d or d["dinheiro"] >= p["din"]:
            if p and d:
                p["din"] = d["dinheiro"]
            return
        item = p["item"]
        if N.CATALOGO[item]["tipo"] in (6, 8) and not j.tem(item):
            p["espera"] = p.get("espera", 0) + 1
            if p["espera"] < 20:
                return
            fala = (f"Você comprou, mas {N.CATALOGO[item]['nome']} não chegou. A loja voltou ao normal.", "erro")
        else:
            fala = (f"Chegou: {N.CATALOGO[item]['nome']}. A loja voltou ao normal.", "ok")
        j.devolver_loja()
        self._pedido = self._ganho = None
        self._fila.put(self._ler_bolsa)
        self._dizer(*fala)

    def _passo_lote(self, j):
        """O dinheiro caiu = comprou. Confere se a peca chegou e troca pelo proximo."""
        lt, d = self._lote, j.conferir()
        if not lt or not d:
            return
        if d["dinheiro"] >= lt["din"]:
            lt["din"] = d["dinheiro"]
            return
        item = lt["itens"][0]
        if N.CATALOGO[item]["tipo"] in (6, 8) and not j.tem(item):
            lt["espera"] = lt.get("espera", 0) + 1
            if lt["espera"] < 20:   # ate 2 s para a peca aparecer
                return
            j.devolver_loja()
            self._lote = None
            self._dizer(f"Você comprou, mas {N.CATALOGO[item]['nome']} não chegou. Parei a fila para não gastar à toa.", "erro")
            return
        lt["espera"], lt["din"] = 0, d["dinheiro"]
        fim = self._andar(j)
        self._ganho = None
        self._fila.put(self._ler_bolsa)
        self._dizer(fim or f"Chegou: {N.CATALOGO[item]['nome']}", "ok")

    def _dizer(self, t, tipo="info"):
        self._aviso = dict(n=self._aviso["n"] + 1, texto=t, tipo=tipo)

    def _mudar(self, f):
        def faz():
            if not (self._jogo and self._dados):
                self._prep = None
                raise N.Erro("Entre na partida primeiro. Assim que eu achar seu personagem, aviso.")
            with self._trava:
                try:
                    t = f(self._jogo)
                finally:
                    self._prep = None
                self._ganho = None   # mudanca minha nao conta como ganho
                self._ler_bolsa()
            self._dizer(t, "ok")
        self._fila.put(faz)

    def _ler_bolsa(self):
        j = self._jogo
        em_uso = j.vestidos()
        nova = dict(equip=[dict(uid=u, id=i, uso=u in em_uso) for _, i, u in j.equipamentos()],
                           itens=[dict(id=i, num=n) for _, i, n in j.itens() if i in N.CATALOGO and N.CATALOGO[i]["tipo"] in (3, 4, 19)], magias=sorted(j.magias() & N.MAGIAS))
        if nova != self._bolsa:
            self._bolsa = nova
            self._bolsa_n += 1

    def _procurar(self):
        pid = N.achar_pid()
        if not pid:
            if self._jogo:
                self._jogo.fechar()
            self._jogo, self._dados, self._vals, self._pedido, self._lote, self._ganho = None, False, {}, None, None, None
            self._estado = "sem_jogo"
            return
        if not self._jogo or self._jogo.pid != pid or not self._jogo.vivo():
            self._jogo = N.Jogo(pid)
            self._dados = self._jogo.recordar()
            self._pedido = self._lote = self._ganho = None
            self._buscas = 0
        if self._estado != "esperando":
            self._estado = "procurando"
        # a busca rapida custa 1/10 da completa; a completa so entra na primeira vez e a cada 6 tentativas
        j = self._jogo
        rapido = bool(j.vt_bind) and self._buscas % 6 != 0
        self._buscas += 1
        b = j.achar_ficha(rapido)
        if b:
            with self._trava:
                j.assumir(b)
        ok = b is not None
        if ok and not (self._dados and self._jogo.conferir()):
            self._dados = self._jogo.procurar_dados()
        if ok and self._dados:
            self._jogo.lembrar()
            self._ler_bolsa()
            self._estado, self._perdeu, self._buscas = "pronto", 0.0, 0
            self._dizer("Personagem encontrado!", "ok")
        else:
            self._estado = "esperando"

    def _retomar(self, j):
        """O jogo troca o personagem ao renascer, transformar ou mudar de mapa: acha o novo sem desligar nada."""
        if not j.vivo():
            self._estado = "procurando"
            return
        b = j.achar_ficha(True)
        if b:
            with self._trava:
                j.assumir(b)
                self._perdeu = 0.0
            j.lembrar()

    def _ancorar(self, j):
        """Com a ancora, o painel acompanha qualquer troca de personagem na hora, sem busca."""
        r = j.achar_ancora()
        if r:
            with self._trava:
                j.ancora = r
            j.lembrar()

    def _operario(self):
        prox = prox_r = prox_a = prox_s = 0.0
        while not self._sair:
            try:
                f = self._fila.get(timeout=0.5)
            except queue.Empty:
                f = None
            try:
                if f:
                    f()
                elif self._estado != "pronto" and time.time() > prox:
                    t0 = time.time()
                    self._procurar()
                    t1 = time.time()   # descansa pelo menos o dobro do que a busca levou, para nao pesar no jogo
                    prox = t1 + (3 if self._estado == "sem_jogo" else max(4, 2 * (t1 - t0)))
                elif self._estado == "pronto" and self._perdeu and time.time() > prox_r:
                    self._retomar(self._jogo)
                    prox_r = time.time() + (1.5 if time.time() - self._perdeu < 20 else 10)
                elif self._estado == "pronto" and not self._perdeu and not self._jogo.ancora and time.time() > prox_a:
                    self._ancorar(self._jogo)
                    prox_a = time.time() + 10
                elif self._estado == "pronto" and self._jogo.ancora and time.time() > prox_s and not (self._sala and self._sala.j is self._jogo and self._sala.listas):
                    if not self._sala or self._sala.j is not self._jogo:
                        self._sala = S.Sala(self._jogo)
                    prox_s = time.time() + (5 if self._sala.achar() else 20)
                elif self._estado == "pronto" and int(time.time()) % 5 == 0 and self._jogo.conferir():
                    self._ler_bolsa()
            except N.Erro as e:
                self._dizer(str(e), "erro")
                prox = time.time() + 12
            except Exception as e:
                self._dizer(f"Deu um erro: {type(e).__name__}: {e}"[:160], "erro")
                prox = time.time() + 12

    def _vigia(self):
        antes, sumiu, t_val, t_loja, t_gente = set(), 0.0, 0.0, 0.0, 0.0
        while not self._sair:
            time.sleep(0.03)
            j = self._jogo
            if not j:
                continue
            p = C.c_ulong()
            u32.GetWindowThreadProcessId(u32.GetForegroundWindow(), C.byref(p))
            if p.value == j.pid:
                ap = lambda vk: bool(u32.GetAsyncKeyState(vk) & 0x8000)
                mod = (CTRL if ap(0x11) else 0) | (ALT if ap(0x12) else 0) | (SHIFT if ap(0x10) else 0)
                agora = {(m, vk) for (m, vk), _ in TECLAS if m == mod and ap(vk)}
                for t, nome in TECLAS:
                    if t in agora and t not in antes:
                        if nome in APLICA:
                            self.aplicar(nome)
                            winsound.Beep(900, 60)
                        else:
                            self.ligar(nome, nome not in self._on)
                antes = agora
            s = self._sala
            if s and s.listas and s.j is j:
                r = s.ouvir() if self._val["aceitar"] and not self._agindo else None
                if r:
                    self._obedecer(*r)
                if time.time() - t_gente > 0.5:
                    t_gente = time.time()
                    g = s.gente()
                    s.conferir(g)
                    eu = next((p["pos"] for p in g if p["eu"]), None)
                    for p in g:
                        p["dist"] = round(sum((a - b) ** 2 for a, b in zip(p["pos"], eu)) ** .5 / 100) if eu else None
                    self._gente = g
            else:
                self._gente = []
            if self._estado != "pronto" or not self._trava.acquire(blocking=False):
                continue
            try:
                f = j.aplicar(set(self._on), dict(self._val)) if j.eu else None
                if time.time() - t_loja > 0.1:
                    t_loja = time.time()
                    if self._lote:
                        self._passo_lote(j)
                    elif self._pedido:
                        self._passo_pedido(j)
                    elif {"dinheiro_x", "xp_x"} & self._on:
                        self._ganho = j.ganhos(self._ganho, *(self._val[k] if k in self._on else 1 for k in ("dinheiro_x", "xp_x")))
                    else:
                        self._ganho = None
            except N.Erro as e:
                f = None
                if self._lote:
                    self._lote = None
                    self._dizer(str(e), "erro")
            finally:
                self._trava.release()
            t = time.time()
            if f is None or j.fraco:
                self._perdeu = self._perdeu or t
            else:
                self._perdeu = 0.0
            if f is not None:
                sumiu = 0.0
                if t - t_val > 0.5:
                    t_val = t
                    d = j.conferir() or {}
                    self._vals = dict(vida=[int(f[N.HP]), int(f[N.HPMAX])], mana=[int(f[N.MP]), int(f[N.MPMAX])], folego=[int(f[N.ST]), int(f[N.STMAX])],
                                      ataque=int(f[N.ATK]), defesa=int(f[N.DEF]), nivel=d.get("nivel"), pontos=d.get("pontos"), dinheiro=d.get("dinheiro"))
            else:
                sumiu = sumiu or t
                if t - sumiu > 20:   # tela de carregamento longa, menu inicial ou jogo fechado
                    sumiu = 0.0
                    self._estado = "procurando"

    def _fechar(self):
        self._sair = True
        time.sleep(0.15)
        j = self._jogo
        if j:
            try:
                j.devolver_loja()
                if j.eu:
                    j.aplicar(set(), self._val)  # tudo volta ao normal
            except N.Erro:
                pass

    def _enfeites(self):
        """A arte da capa vem da Steam deste PC. Sem ela, o app abre do mesmo jeito."""
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
                steam = winreg.QueryValueEx(k, "SteamPath")[0]
            for nome in ("library_hero.jpg", "logo.png"):
                alvo = os.path.join(AQUI, "web", nome)
                achou = glob.glob(os.path.join(steam, "appcache", "librarycache", "2358720", "**", nome), recursive=True)
                if not os.path.exists(alvo) and achou:
                    shutil.copy(achou[0], alvo)
        except OSError:
            pass

    # ---- atualizacao: so baixa quando a pessoa clica, e confere cada arquivo ----
    @staticmethod
    def _baixar(url):
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "wukong-coop"}), timeout=15) as r:
            return r.read(40 << 20)

    def _ver_versao(self):
        while not self._sair:
            try:
                m = json.loads(self._baixar(URL_VERSAO))
                if int(m["versao"]) > VERSAO:
                    self._nova = m
            except (OSError, ValueError, KeyError, TypeError):
                pass   # sem internet ou sem novidade: segue normal
            for _ in range(1800):
                if self._sair:
                    return
                time.sleep(1)

    def atualizar(self):
        threading.Thread(target=self._atualizar, daemon=True).start()

    def _atualizar(self):
        m = self._nova
        if not m or self._baixando:
            return
        self._baixando = True
        novos = os.path.join(AQUI, "_novos")
        try:
            shutil.rmtree(novos, ignore_errors=True)
            lista = []
            for arq, soma in m["arquivos"].items():
                alvo = os.path.normpath(os.path.join(AQUI, arq))
                if not alvo.startswith(AQUI + os.sep) or not arq.isascii() or ":" in arq:
                    raise ValueError("caminho estranho na atualização")
                if not os.path.exists(alvo) or hashlib.sha256(open(alvo, "rb").read()).hexdigest() != soma:
                    lista.append((arq, alvo, soma))
            for n, (arq, alvo, soma) in enumerate(lista):
                if n % 10 == 0:
                    self._dizer(f"Baixando a atualização: {n} de {len(lista)}")
                b = self._baixar(URL_ARQUIVO.format(versao=int(m["versao"]), arq=arq))
                if hashlib.sha256(b).hexdigest() != soma:
                    raise ValueError(f"{arq} chegou diferente")
                p = os.path.join(novos, arq)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                open(p, "wb").write(b)
            for arq, alvo, _ in lista:   # so troca depois que tudo chegou certo
                os.makedirs(os.path.dirname(alvo), exist_ok=True)
                os.replace(os.path.join(novos, arq), alvo)
            shutil.rmtree(novos, ignore_errors=True)
            self._nova = None
            self._reabrir()
        except Exception as e:
            shutil.rmtree(novos, ignore_errors=True)
            self._dizer(f"Não consegui atualizar: {e}. Tente de novo daqui a pouco."[:200], "erro")
        finally:
            self._baixando = False

    def _reabrir(self):
        self._fechar()
        subprocess.Popen([sys.executable, os.path.join(AQUI, "painel.pyw")], close_fds=True)
        import webview
        for j in list(webview.windows):
            j.destroy()

    def _comecar(self):
        threading.Thread(target=self._operario, daemon=True).start()
        threading.Thread(target=self._vigia, daemon=True).start()
        threading.Thread(target=self._ver_versao, daemon=True).start()


def principal():
    import webview
    C.windll.shell32.SetCurrentProcessExplicitAppUserModelID("wukong.painel")
    api = Api()
    api._enfeites_t = threading.Thread(target=api._enfeites, daemon=True)
    api._enfeites_t.start()
    api._comecar()
    jan = webview.create_window("Wukong Co-op", os.path.join(AQUI, "web", "index.html"), js_api=api, width=1240, height=800,
                                min_size=(980, 640), background_color="#0c0b0b")
    jan.events.closed += api._fechar
    webview.start(icon=os.path.join(AQUI, "wukong.ico"))


if __name__ == "__main__":
    try:
        principal()
    except Exception as e:
        u32.MessageBoxW(0, "O painel não conseguiu abrir.\n\nSe você baixou um zip: clique com o botão direito nele, Propriedades, marque Desbloquear, "
                        f"OK, e extraia de novo.\n\nErro: {type(e).__name__}: {e}"[:900], "Wukong Co-op", 0x10)
