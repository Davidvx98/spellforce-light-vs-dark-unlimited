"""Arbitraje de las conquistas. Los cerebros solo reciben objetivos observados."""
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Relevo:
    raza: str          # de quien es la base: el monumento no cambia
    pueblo: str        # la raza que va a vivir en ella
    anterior: int
    capitan: int
    equipo: int
    global_nuevo: int


class Conquistas:
    def __init__(self):
        self.titulares = {}
        self.origen = {}
        self.monumentos = set()
        self.piedras = set()
        self.retirados = set()
        self.pendiente = None
        self.capitanes = {}
        self.avisado = False

    def registrar(self, partida, equipo):
        for n in equipo:
            if n not in self.retirados and n in partida.razas:
                self.titulares.setdefault(partida.razas[n], n)
                self.origen.setdefault(partida.razas[n], equipo[n])
        for r, n in self.titulares.items():
            base, piedra = partida.bases[r]
            for q in partida.puestos.get(n, ()):
                if q.sitio == base: self.monumentos.add(n)
                if q.sitio == piedra: self.piedras.add(n)

    def caidos(self, partida):
        # Basta perder las dos estructuras. Un altar o el avatar fuera de casa no salvan la base.
        return {n for r, n in self.titulares.items() if n in self.monumentos and n in self.piedras
                and not any(q.sitio in partida.bases[r] for q in partida.puestos.get(n, ()))}

    def opciones(self, partida, equipo):
        """Sin relevo durante la salida ni cuando ya ha caído el último rival."""
        if self.pendiente:
            return {}
        caidos = self.caidos(partida)
        vivos = set(self.titulares.values()) - caidos
        if len({equipo[n] for n in vivos if n in equipo}) != 2:
            return {}
        return {n: partida.bases[r][0] for r, n in self.titulares.items() if n in caidos}

    def elegir(self, partida, equipo, opciones, globales):
        if not opciones or self.pendiente:
            return
        if len(globales) >= 8:
            if not self.avisado:
                partida.avisar('Sin plazas para nuevos aliados. La partida continúa por eliminación.')
                self.avisado = True
            return
        n = min(opciones)
        rivales = {j for j in self.titulares.values() if j not in opciones and equipo[j] != equipo[n]}
        if not rivales: return
        sitios = partida.bases[partida.razas[n]]
        def prioridad(j):
            aliados = [u for u in partida.unidades.values() if u.dueno == j and u.x and u.guerrero]
            dist = min((math.dist(u.sitio, pos) for u in aliados for pos in sitios), default=math.inf)
            return (dist, j)
        quien = capitan = min(rivales, key=prioridad)
        # Si la conquista la hace un destacamento, mantiene el mando su capitán.
        if self.capitanes.get(capitan) in rivales: capitan = self.capitanes[capitan]
        nuevo = next(i for i in range(230, 256) if i not in globales)
        # Decidido por el autor: sale gente de la raza que conquista; si la recuperan sus hermanos, vuelve la raza de la base.
        sede = partida.razas[n]; pueblo = sede if self.origen[sede] == equipo[capitan] else partida.pueblo(quien)
        self.pendiente = Relevo(sede, pueblo, n, capitan, equipo[capitan], nuevo)
        return self.pendiente

    def confirmar(self, nuevo):
        alta = self.pendiente
        self.titulares[alta.raza] = nuevo
        self.retirados.add(alta.anterior)
        self.capitanes.pop(alta.anterior, None)
        self.capitanes[nuevo] = alta.capitan
        self.pendiente = None
