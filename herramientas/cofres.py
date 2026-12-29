"""Cofres y ropa de los avatares y sus heroes, iguales para personas y CPU.
En una partida LAN el juego no dibuja la ventana del botin: al llegar a un cofre, el avatar se pone solo lo que le mejora, segun lo que sepa usar."""
import math, struct
import avatares as A, ordenes as o
NIVEL = {2945: 1, 2760: 1, 3041: 1, 2954: 2, 2761: 2, 2958: 2, 3042: 2, 2774: 3, 2775: 3, 3043: 3, 2762: 4}      # tipo de cofre -> 1 base, 2 camino, 3 centro, 4 el del jefe escondido
PIEZAS = 3                                               # las que da cada cofre: primero la que mas le mejora. El del jefe da el equipo entero, del nivel del centro

class Cofre:
    def __init__(s, id, tipo, x, y): s.id, s.nivel, s.x, s.y, s.sitio = id, NIVEL.get(tipo), x, y, (x, y)

class Cofres:
    def __init__(s, partida, mapa):
        s.p, s.lleva, s.presentes, s.vestidos, s.equipo = partida, {}, set(), set(), A.Equipo()
        todo = (Cofre(i//16 + 1, *struct.unpack_from('<H', mapa[29], i+4), *struct.unpack_from('<2h', mapa[29], i)) for i in range(0, len(mapa[29]), 16)); s.cerrados = {c.id: c for c in todo if c.nivel}
    def poner(s, jugador, ropa, casillas, quien=0):
        """Una orden por casilla; cada una lleva la suma de lo que da todo el equipo. quien: 0 = avatar, 1-5 = heroe."""
        suma = s.equipo.suma(ropa)
        for h in casillas: o.difundir(s.p.j, 0xfbb, struct.pack('<IB2H17h', s.p.id_global(jugador), quien, ropa[h], h, *suma))
    def mejoras(s, t, ropa, nivel):
        """[(casilla, objeto)] que saca un avatar de ese tipo de un cofre de ese nivel."""
        e, v = s.equipo, lambda x: s.equipo.valor(x, t); hay = [(h, e.mejor(t, h, A.NIVELES[min(nivel, 3)])) for h in range(7)]
        return sorted(((h, x) for h, x in hay if x and v(x) > v(ropa[h])), key=lambda q: v(ropa[q[0]]) - v(q[1]))[:7 if nivel == 4 else PIEZAS]
    def turno(s, equipo, avisar):
        ahora = {n for n, h in s.p.heroes.items() if h in s.p.unidades and s.p.unidades[h].x}
        for n in ahora - s.presentes:                                              # al nacer, y al volver de la piedra
            ropa = s.lleva.setdefault(n, s.equipo.ropa(s.p.tipo(n), A.NIVELES[0])); s.poner(n, ropa, range(7))
        s.presentes = ahora; heroes = {u.id: u for u in s.p.unidades.values() if u.tipo == 0 and u.x and u.dueno and u.id not in s.p.heroes.values()}; s.vestidos &= heroes.keys()
        for u in heroes.values():                                                  # los heroes de las runas salen sin nada puesto
            if u.id in s.vestidos or u.cual is None or u.dueno not in s.p.razas: continue
            h = s.p.clase(u); s.vestidos.add(u.id); s.poner(u.dueno, r := s.equipo.ropa(h, max(h.nivel.values())), [q for q in range(7) if r[q]], u.cual + 1)
        for n in ahora & equipo.keys():
            yo = s.p.unidades[s.p.heroes[n]]; t = s.p.tipo(n)
            for c in [c for c in s.cerrados.values() if math.dist(c.sitio, yo.sitio) <= 5]:
                if any(equipo.get(u.dueno, -1) != equipo[n] and math.dist(u.sitio, c.sitio) < 12 for u in s.p.unidades.values()): continue      # como en el juego: con enemigos cerca no se abre
                del s.cerrados[c.id]; o.difundir(s.p.j, 0xfc5, struct.pack('<IB3H', s.p.id_global(n), 3, c.id, 0, 0)); puesto = s.mejoras(t, s.lleva[n], c.nivel) or next((m for k in range(c.nivel + 1, 4) if (m := s.mejoras(t, s.lleva[n], k)[:1])), [])      # si ya lleva todo lo de ese nivel, una pieza de los siguientes
                for h, x in puesto: s.lleva[n][h] = x
                if puesto: s.poner(n, s.lleva[n], [h for h, _ in puesto])
                avisar(n, 'abre un cofre y se pone: ' + ', '.join(s.equipo.nombre[x] for _, x in puesto) if puesto else 'abre un cofre, pero ya lleva cosas mejores')

if __name__ == '__main__':
    mapa = A.trozos(A.COPIA / 'map/lan/Luz_contra_Oscuridad.map'); c = Cofres(None, mapa); print(len(c.cerrados), 'cofres', [sum(q.nivel == n for q in c.cerrados.values()) for n in (1, 2, 3, 4)])
    for t in A.TIPOS.values():                               # abriendo los que tocan a cada avatar, todo lo que se pone le sirve y acaba mejor que empezo
        ropa = c.equipo.ropa(t, A.NIVELES[0]); antes = sum(c.equipo.valor(x, t) for x in ropa)
        for nivel in (1, 1, 1, 2, 2, 3, 4):
            for h, x in c.mejoras(t, ropa, nivel): assert c.equipo.sirve(x, t, A.ALTO), (t.nombre, x); ropa[h] = x
        assert sum(c.equipo.valor(x, t) for x in ropa) > 1.5 * antes, t.nombre
    print('bien')
