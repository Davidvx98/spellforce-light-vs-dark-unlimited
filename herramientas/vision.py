"""Lo que puede usar un equipo al decidir. El árbitro conserva la partida completa."""
from collections import defaultdict
from functools import lru_cache
from math import dist
from struct import iter_unpack

RADIO = 14
RADIO_FIJO = 10
N = 512


class Vision:
    """Visión local aproximada. Una casilla ya explorada no sigue dando información."""
    def __init__(self, mapa):
        suelo, texturas = mapa[2], mapa[3]
        bloquea = bytes(int(not i or texturas[i*14+12] != 0) for i in range(len(texturas)//14))
        self.obstaculos = bytearray(suelo[3:3+N*N].translate(bloquea.ljust(256, b'\1')))
        for t, x, y in iter_unpack('<B2H', mapa.get(60, b'')[4:]):              # las murallas y las casas del fuerte: 2, no dejan ver
            if t & 2: self.obstaculos[y*N+x] = 1
        self.zonas = defaultdict(list)

    def agregar(self, sitio, radio=RADIO):
        x, y = sitio
        if 0 < x < N and 0 < y < N:
            self.zonas[x//RADIO, y//RADIO].append((x, y, radio*radio))

    def ve(self, sitio):
        x, y = sitio
        if not (0 < x < N and 0 < y < N):
            return False
        for i in range(x//RADIO-1, x//RADIO+2):
            for j in range(y//RADIO-1, y//RADIO+2):
                for a, b, limite in self.zonas.get((i, j), ()):
                    dx, dy = x-a, y-b
                    if dx*dx + dy*dy <= limite and all(not self.obstaculos[b*N+a+k] for k in _rayo(dx, dy)):
                        return True
        return False


@lru_cache(maxsize=1024)
def _rayo(dx, dy):
    n = max(abs(dx), abs(dy))
    return tuple(round(i*dy/n)*N + round(i*dx/n) for i in range(1, n))


class VistaEquipo:
    def __init__(self, mapa, cofres):
        self.vision = Vision(mapa)
        self.cofres = dict(cofres)  # emplazamientos iniciales, antes de abrir el primero
        self.revisadas = {}
        self.jefe_vencido = False
        self.hay_campamentos = False
        self.defensas = {}
        self.explotaciones = {}

    def estimar(self, sitio, fuerza, inicial, dura=120):
        """Solo guarda fuerza agregada, nunca identificadores para atacar bajo la niebla."""
        dato, entero = self.defensas.get(sitio), self.vision.ve(sitio)
        if dato and self.reloj - dato[0] > dura:
            dato = None
        if entero or fuerza > 0 and (not dato or fuerza >= dato[1]):
            self.defensas[sitio] = self.reloj, fuerza, entero or bool(dato and dato[2])
        if entero: return fuerza
        # Haber visto a uno no es haberlos visto a todos: hasta tener el sitio a la vista, cuenta tambien lo que suele haber.
        return max(fuerza, dato[1] if dato else 0, 0 if dato and dato[2] else inicial)

    def recordar_explotaciones(self, tipos):
        for sitio, (n, fecha) in list(self.explotaciones.items()):
            if self.reloj - fecha > 180 or n not in self.bases or self.vision.ve(sitio):
                del self.explotaciones[sitio]
        for e in self.edificios:
            if e.dueno in self.bases and e.tipo in tipos:
                self.explotaciones[e.sitio] = e.dueno, self.reloj

    def observar_defensas(self, torres):
        enemigos = [u for u in self.unidades.values() if u.dueno not in self.aliados and u.guerrero]
        for sitio in self.altares.values():
            fuerza = sum(u.poder for u in enemigos if dist(u.sitio, sitio) < 26)
            numero = sum(e.dueno == 0 and e.tipo in torres and dist(e.sitio, sitio) < 24 for e in self.edificios)
            self.estimar(sitio, fuerza + 500 * numero, 0, 900)      # los guardianes fijos no vuelven a salir: lo despejado se recuerda un buen rato
        for n, (base, _) in self.bases.items():
            self.estimar(base, sum(u.poder for u in enemigos if u.dueno == n and dist(u.sitio, base) < 65), 0)

    def actualizar(self, partida, propios, bases):
        self.reloj, self.jug, self.golpe, self.golpe_casa = partida.reloj, partida.jug, partida.golpe, partida.golpe_casa
        self.aliados, self.bases, self.altares = propios, bases, partida.altares
        self.heroes = {n: h for n, h in partida.heroes.items() if n in propios}
        self.bienes = {n: b for n, b in partida.bienes.items() if n in propios}
        self.clase = partida.clase
        self.vision.zonas.clear()
        for u in partida.unidades.values():
            if u.dueno in propios and u.vida > 0:
                self.vision.agregar(u.sitio)
        for e in partida.edificios:
            if e.dueno in propios and not e.obra:
                self.vision.agregar(e.sitio, RADIO_FIJO)
        for n in propios:
            for q in partida.puestos.get(n, ()):
                self.vision.agregar(q.sitio, RADIO_FIJO)
        ve = self.vision.ve
        self.unidades = {i: u for i, u in partida.unidades.items() if u.dueno in propios or ve(u.sitio)}
        self.edificios = [e for e in partida.edificios if e.dueno in propios or ve(e.sitio)]
        self.puestos = {n: [q for q in puestos if n in propios or ve(q.sitio)]
                        for n, puestos in partida.puestos.items()}
        for i, c in list(self.cofres.items()):
            if ve(c.sitio) and i not in partida.cofres.cerrados:
                del self.cofres[i]
        for n, (base, piedra) in bases.items():
            if any(not q.altar for q in self.puestos.get(n, ())):
                self.revisadas.pop(n, None)
            elif ve(base) and ve(piedra):
                self.revisadas[n] = self.reloj
