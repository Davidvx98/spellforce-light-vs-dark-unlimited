"""Los cuatro campamentos neutrales del centro, amigos entre si, que guardan los monumentos de heroe y los mejores cofres.
Van al ritmo de los mapas cooperativos del juego (GdsRtsCoopSpawnGroups.lua): empiezan con muy pocos, no sacan nada hasta el minuto 10 y luego uno cada
varios minutos, mientras les quede en pie una cabaña. Los cuatro son de una misma faccion: la de serie es Liannon, que tambien pone la guarnicion fija; en la ventana se puede elegir otra.
Las cabañas y las torres vienen en el mapa (uno por faccion, los hace mapa/generar.py); la tropa la trae el programa del anfitrion."""
import math, random, struct, time
import ordenes as o
# No usar la torre negra (160 y 164: 10.000 de daño en 12 casillas) ni la de la luna o el sol (170, 169: disparan 10 veces por segundo): matan a un ejercito entero.
# Antes de cambiar una torre o una tropa, `python herramientas/campamentos.py` mira que no sean enemigas entre si ni amigas de una raza de jugador, y que toda la tropa este entre el nivel 15 y el 20 (decidido por el autor el 28-12-2026; antes, 17 a 25). Segun la faccion que toque, el centro es algo mas duro o mas facil. A los goblins les ayudan orcos y a los demonios, elfos oscuros: con tan poco nivel no tienen mas de los suyos.
# casas y torres: tipos de edificio de GameData. tropa: floja, media y dura (numeros de unidad)
# Las torres, algo mas fuertes que las de un jugador (decidido por el autor): entre 5 y 19 de daño por segundo medidos entre todas las de un campamento
# La tropa la propuso un colaborador y la ajuste con lo medido dentro del juego (el mismo avatar contra cada unidad): la faccion mas dura vale unas 1,3 veces la mas facil. Con la formula sola parecia que cumplia y no: salia 1,9
# Como mucho una torre grande (209, 210, 212 o 213) por campamento: quitan unos 15 por segundo, y las demas entre 0,3 y 4,5
LUCHADOR, BALLESTERO, CAPITAN, CABALLERO, ESCUDO = 479, 2064, 2065, 2841, 2842      # soldados de Liannon y de la Orden del Alba (numeros de unidad de GameData)
FACCIONES = {
    # Las oleadas, de los mismos que guardan el fuerte (decidido por el autor el 29-12-2026), como si fueran mercenarios
    'Liannon': dict(casas=[130, 128, 192], torres=[123, 123, 123], tropa=[[478, 479], [479, 2064], [479, 2064, 2058, 2842]]),
    'Crias_de_dragon': dict(casas=[152, 152, 152], torres=[212, 163], tropa=[[585, 586, 1854], [1854, 586, 1347], [1347, 1348, 1856]]),
    'Elfos_de_hielo': dict(casas=[162, 162, 162], torres=[163, 163, 163], tropa=[[2237], [2237], [2237]]),
    'Mercenarios': dict(casas=[130, 128, 192], torres=[123, 123, 123], tropa=[[1426, 1427, 2247], [1427, 2247], [2247]]),
    'Goblins': dict(casas=[116, 115, 115], torres=[212, 123], tropa=[[657, 650, 2776], [657, 2776, 2774], [2793, 2774, 2776]]),
    'Ogros': dict(casas=[193, 194, 195], torres=[120, 120], tropa=[[193, 875, 191], [192, 193], [194, 195]]),
    'No_muertos': dict(casas=[148, 153, 148], torres=[210, 149], tropa=[[1930, 2059, 2127], [2127, 2059, 2128], [2129, 2059, 2129]]),
    'Demonios': dict(casas=[150, 150, 150], torres=[213, 149], tropa=[[186], [185, 186, 2772], [185, 186, 2772, 2772]]),
    'Elfos_imperiales': dict(casas=[141, 173, 142], torres=[209, 178], tropa=[[1629, 1671, 2764], [2764, 1696, 2788], [2770, 2772, 2788]])}
# El centro, lleno (decidido por el autor el 29-12-2026): 50 soldados de Liannon, los de Wulfgar, de nivel 18, luchadores y ballesteros, repartidos por todo el medio, y 10 de elite de la Orden del Alba. No salen nunca. Son enemigos de los cuatro jugadores: cuesta despejarlo, y los heroes hay que ganarselos. Las oleadas no cambian: salen de los cuatro campamentos, como siempre.
# El juego no trae ballesteros de Wulfgar de nivel 18 (solo 3 y 22): van los de la Orden de ese nivel, con la misma ballesta. Ni nadie de la Orden de nivel 22: la elite mezcla capitanes de 24 y caballeros de 20
# Puestos del oeste; los del este son el reflejo. Separados mas de lo que ven (12), para que se pueda ir por partes
GUARNICION = [((243, 255), (CAPITAN, CABALLERO, ESCUDO, LUCHADOR, LUCHADOR, BALLESTERO, BALLESTERO)),      # junto al monumento de heroe
              ((221, 255), (LUCHADOR, LUCHADOR, LUCHADOR, BALLESTERO, BALLESTERO)),                        # entrada
              ((236, 220), (CAPITAN, LUCHADOR, LUCHADOR, BALLESTERO, BALLESTERO)),                         # camino del norte
              ((236, 292), (ESCUDO, LUCHADOR, LUCHADOR, BALLESTERO, BALLESTERO)),                          # camino del sur
              ((223, 192), (LUCHADOR, LUCHADOR, BALLESTERO, BALLESTERO)),                                  # avanzada, camino de un lago
              ((223, 319), (LUCHADOR, LUCHADOR, BALLESTERO, BALLESTERO))]                                  # y la del otro
DENTRO = [((232, 255), (LUCHADOR, LUCHADOR, LUCHADOR, BALLESTERO, BALLESTERO)),                         # entre la puerta y el monumento, y en la plaza, junto al portal: 20 soldados mas dentro del fuerte (pedido por el autor el 29-12-2026): 80 en total. Aparte, porque el mapa de Steam los lleva en otro sitio
          ((251, 246), (LUCHADOR, LUCHADOR, LUCHADOR, BALLESTERO, BALLESTERO))]
SU_RAZA = 180                                            # los de Liannon nacen siendo amigos de humanos y elfos y enemigos de las demas facciones del centro. A todos los del centro, torres incluidas, se les pasa a esta, que es enemiga de los cuatro jugadores (la del modo cooperativo). Las cabañas y las torres ya vienen con ella en el mapa
def guarnicion(puestos=GUARNICION + DENTRO):
    """[(sitio, lado, tropa)] de los dieciseis puestos."""
    return [((x if lado == 0 else 511 - x, y), lado, tropa) for lado in (0, 1) for (x, y), tropa in puestos]
CENTROS = [((232, 273), 0), ((232, 238), 0), ((279, 273), 1), ((279, 238), 1)]      # sitio y equipo al que ataca: 0 oeste, 1 este. Los del este son el reflejo
# Un jefe escondido a cada lado del mapa, el mismo en los dos, que guarda un cofre y no sale de su guarida. Todos de fuerza parecida (nivel 39 a 43, unos 2.000 de vida):
# un avatar solo no puede con el; hacen falta unos diez soldados
JEFES = {2778: 'una bestia de un solo ojo', 2450: 'una mantis gigante', 2662: 'un demonio esqueleto de fuego', 2638: 'la reina de las mantis', 2484: 'el gran maestro del acero'}
GUARIDA = (44, 255)                                      # donde se esconde el jefe del oeste; el del este, en el reflejo. La abre mapa/generar.py
MIN = 60                                                 # todo en segundos de partida
EMPIEZAN, TOPE = 3, 18                                   # unidades de cada campamento al empezar, y las que junta como mucho
SALIDAS = [(5*MIN, 180), (15*MIN, 150), (25*MIN, 120)]     # desde cuando, y cada cuanto sale una. Adelantado por el autor el 29-12-2026 para partidas mas cortas (antes, los tiempos de la campaña: minutos 10, 20, 30 y 45)
MEDIA, DURA = 12*MIN, 25*MIN                             # cuando empieza a salir tropa media y dura
PRIMERO, CADA, SE_QUEDAN = 15*MIN, 6*MIN, 3              # primer ataque, entre ataques, y los que nunca dejan el campamento
GUARDIAS = [(0, 3300), (8*MIN, 5300), (13*MIN, 7700), (25*MIN, 4700), (42*MIN, 7300), (55*MIN, 3200)]      # fuerza media de los dos campamentos de un monumento de heroe segun la hora, calculada con todas las facciones
def fuerza_del_centro(reloj):
    """Lo que hay que vencer junto a un monumento de heroe si nadie lo ha tocado: su puesto fijo, sus dos campamentos y sus torres. Lo sabe cualquiera que haya jugado antes, asi que la CPU puede contar con ello sin verlo."""
    return 7100 + next(f for desde, f in reversed(GUARDIAS) if reloj >= desde) + 2000
# Todas las horas de las oleadas cuentan desde que alguien activa el primer monumento de su raza (pedido por el autor el 29-12-2026): mientras tanto, ni sale tropa ni hay ataques
def entre(reloj): return next((cada for desde, cada in reversed(SALIDAS) if reloj >= desde), None)
def tamano(ola): return 2 + ola                          # cuantos van en cada ataque, si los hay

class Campo:
    def __init__(s, n, sitio, lado, jefe=False, fija=()): s.n, s.sitio, s.lado, s.jefe, s.fija, s.vivos, s.salio, s.caido, s.sacados, s.pedido = n, sitio, lado, jefe, fija, {}, 0, jefe or bool(fija), 0, 0      # una guarida es un campamento sin cabañas: no saca a nadie mas. vivos: {id: None si guarda, o el jugador al que ataca}

class Campamentos:
    def __init__(s, partida, nombre):
        s.p, s.nombre, s.f = partida, nombre.replace('_', ' '), FACCIONES[nombre]; s.campos = [Campo(i, *c) for i, c in enumerate(CENTROS)]; s.tipos = {u for t in s.f['tropa'] for u in t}
        s.pasados = set(); s.ola, s.pendientes, s.dicho, s.empezado, s.salieron, s.inicio, s.azar, s.semilla = 0, [], {}, False, False, -999, random.Random(), random.random()
        s.activado, s.nacio = None, (-999, 0); s.jefe = s.azar.choice(list(JEFES)); s.tipos.add(s.jefe); s.campos += [Campo(4, GUARIDA, 0, True), Campo(5, (511 - GUARIDA[0], GUARIDA[1]), 1, True)]
        s.campos += [Campo(6 + i, sitio, lado, fija=t) for i, (sitio, lado, t) in enumerate(guarnicion())]; s.tipos |= {u for c in s.campos for u in c.fija}
    def nace(s, c, unidades):
        c.pedido = time.time()
        for k, u in enumerate(unidades):
            if c.fija: a, r = 2.4*(k + 3*c.sacados), 3 + (k + 2*c.sacados) % 5; dx, dy = round(r*math.cos(a)), round(r*math.sin(a)); x, y = c.sitio[0] + (dx if c.lado == 0 else -dx), c.sitio[1] + dy      # repartidos alrededor, y el reflejo en el otro lado
            else: h = (k + c.sacados) % 6; x, y = c.sitio[0] + 2*(h % 3)*(1 - 2*c.lado), c.sitio[1] + 2*(h // 3)      # hacia el lado contrario de las cabañas, y en el otro lado el reflejo: a uno le tapaba una su casilla y no crecia nunca
            o.difundir(s.p.j, 0xfbd, struct.pack('<I3HIBI2HI', 0x1a0a, x, y, u, 0, 1, 0, 0, 0, 0)); s.pendientes.append((c, u, x, y, s.p.reloj))
    def ir(s, u, x, y): o.difundir(s.p.j, 0xfba, struct.pack('<I4H2I', 0x1a0a, u.id, round(x), round(y), 2, 1, 0))
    def enemistar(s, u): o.difundir(s.p.j, 0xfdd, struct.pack('<IHB', 0x1a0a, u.id, SU_RAZA))
    def atacar(s, u, blanco): o.difundir(s.p.j, 0xfe4, struct.pack('<I2HBI', 0x1a0a, u.id, blanco.id, 1, 0))
    def casas(s, c): return [e for e in s.p.edificios if e.dueno == 0 and e.tipo in s.f['casas'] and math.dist(e.sitio, c.sitio) < 17]
    def siguiente(s, c, reloj):
        """Que sale ahora: floja al principio; luego mezcla con media, y al final con dura."""
        # el sorteo depende del campamento y de cuantos lleva, asi que su reflejo del otro lado saca lo mismo (idea de un colaborador): la suerte no favorece a un equipo
        c.sacados += 1; fase = (reloj >= MEDIA) + (reloj >= DURA); r = random.Random(f'{s.semilla} {c.n % 2} {c.sacados} {fase}'); t = s.f['tropa']; return r.choice(r.choice((t[:1], t[:2], t[1:])[fase]))
    def victimas(s, equipo, lado):
        """Las oleadas van al punto de partida, sin rastrear dónde conserva puestos cada rival."""
        return {n: s.p.bases[s.p.razas[n]][0] for n in sorted(equipo)
                if equipo[n] == lado and n in s.p.razas and n not in getattr(s.p, 'eliminados', ())}
    def ataque(s, equipo, avisar):
        """Cada base recibe un ataque del mismo tamaño, y el campamento que la ataca va cambiando. Si a un equipo le queda un jugador, no le caen los dos."""
        atacados = set()
        for c in s.campos:
            v = list(s.victimas(equipo, c.lado))
            if c.caido or not v or (quien := v[(c.n + s.ola) % len(v)]) in atacados: continue
            casa = [i for i, a in c.vivos.items() if a is None]; van = casa[SE_QUEDAN:][:tamano(s.ola)]
            if van: atacados.add(quien); c.vivos.update(dict.fromkeys(van, quien)); avisar(f'{s.nombre}: un campamento manda {len(van)} a por el jugador {quien}')
        s.ola += 1
    def turno(s, equipo, avisar=lambda t: None):
        p = s.p; neutrales = {u.id: u for u in p.unidades.values() if u.dueno == 0 and u.x and u.tipo in s.tipos}
        if not s.empezado:
            s.empezado, s.inicio = True, p.reloj; avisar(f'En el centro: {s.nombre}, soldados de Liannon y la Orden del Alba'); avisar(f'Escondido a cada lado, junto a un cofre: {JEFES[s.jefe]}')
            for u in getattr(p, 'tiradores', ()):
                if math.dist(u.sitio, (255.5, 255.5)) < 60: s.enemistar(u)          # los de las torres de las bases, no. Primero estos: los que nacen ahora los encuentran ya de su bando
            for c in s.campos:
                if c.jefe or c.fija: s.nace(c, [s.jefe] if c.jefe else c.fija); c.salio = p.reloj if c.fija else c.salio
            return
        if not s.salieron and p.reloj - s.inicio > 15:                             # los campamentos, cuando los fijos ya han cambiado de bando: si no, se pelean nada mas nacer
            s.salieron = True; [s.nace(c, [s.f['tropa'][0][k % len(s.f['tropa'][0])] for k in range(EMPIEZAN)]) for c in s.campos if not (c.jefe or c.fija)]
        if s.activado is None and any(not (q.piedra or q.altar) for l in p.puestos.values() for q in l): s.activado = p.reloj; avisar('Un monumento activado: empieza la cuenta de las oleadas')
        hora = p.reloj - s.activado if s.activado is not None else -1               # la de las oleadas
        de_alguien = {i for c in s.campos for i in c.vivos}
        for u in neutrales.values():                                               # los recien llegados: cada uno a su campamento
            if u.id in de_alguien or not (q := min((q for q in s.pendientes if q[1] == u.tipo and math.dist(q[2:4], u.sitio) < 12), key=lambda q: math.dist(q[2:4], u.sitio), default=None)): continue
            s.pendientes.remove(q); q[0].vivos[u.id] = None; s.nacio = p.reloj, time.time()
        s.pasados &= neutrales.keys()                                              # a toda la gente del centro se le cambia de bando una vez
        for u in neutrales.values():
            if u.tipo != s.jefe and u.id not in s.pasados: s.pasados.add(u.id); s.enemistar(u)
        s.pendientes = [q for q in s.pendientes if p.reloj - q[4] < 60]; gente = [u for u in p.unidades.values() if u.dueno and u.x]; cada = entre(hora)
        for c in s.campos:
            c.vivos = {i: v for i, v in c.vivos.items() if i in neutrales}
            # Solo al principio: los que no han cabido se piden otra vez en otro sitio, cuando hace seis segundos que no nace nadie (y dos de verdad, por si la partida va acelerada), o a los treinta si no ha nacido ninguno.
            # Tardan unos siete en nacer, todos a la vez: contando desde la peticion se pedian dos veces y salian 140 en vez de 80
            if c.fija and p.reloj - s.inicio < 240 and c.sacados < 12 and (s.nacio[0] > c.salio or p.reloj - c.salio > 30) and p.reloj - s.nacio[0] > 6 and time.time() - max(c.pedido, s.nacio[1]) > 2:
                hay = [neutrales[i].tipo for i in c.vivos]; faltan = [u for u in c.fija if u not in hay or hay.remove(u)]; c.salio = p.reloj; c.sacados += 1 if faltan else 99
                s.pendientes = [q for q in s.pendientes if q[0] is not c]; s.nace(c, faltan)
            if c.jefe and c.vivos: c.salio = 1
            elif c.jefe and c.salio == 1: c.salio = 2; avisar(f"Cae el jefe escondido del {'oeste' if c.lado == 0 else 'este'}: su cofre queda libre")
            if c.caido: continue
            if not s.casas(c): c.caido = True; avisar(f'{s.nombre}: cae un campamento y ya no saca tropa'); continue
            if cada and p.reloj - c.salio >= cada and sum(v is None for v in c.vivos.values()) < TOPE: c.salio = p.reloj; s.nace(c, [s.siguiente(c, hora)])
        if hora > PRIMERO + s.ola * CADA: s.ataque(equipo, avisar)
        for c in s.campos:
            for i, victima in c.vivos.items():
                u = neutrales[i]
                if u.trabajo not in (1, 42, 119, 120) and not (u.trabajo == 38 and p.reloj - p.golpe.get(i, -9) < 4) or p.reloj - s.dicho.get(i, -9) < 5: continue      # ocupado, salvo que le esten pegando de camino (38 es andar)
                s.dicho[i] = p.reloj; cerca = min((g for g in gente if math.dist(g.sitio, u.sitio) < (16 if victima else 12)), key=lambda g: math.dist(g.sitio, u.sitio), default=None)
                if cerca and not (c.caido and math.dist(u.sitio, c.sitio) > 20): s.atacar(u, cerca); continue      # al jefe no se le saca de su guarida
                if victima is None:
                    if math.dist(u.sitio, c.sitio) > 9: s.ir(u, *c.sitio)
                    continue
                bases = s.victimas(equipo, c.lado); base = bases.get(victima) or next(iter(bases.values()), None)
                if not base: c.vivos[i] = None; continue                           # ya no queda nadie a quien atacar: a guardar
                # Sin contacto local, terminar de explorar la base. No perseguir a 70 casillas.
                if math.dist(u.sitio, base) > 5: s.ir(u, *base)
                else: c.vivos[i] = None

def revisar():
    """Niveles, amistades y que la tropa vaya a mas. La tabla 2023 dice que clanes se llevan mal (156) y la 2022 el clan de cada raza."""
    import avatares as A
    T = A.trozos(A.DATOS); mal = {(a, b) for a, b, c in (T[2023][i:i+3] for i in range(0, len(T[2023]), 3)) if c == 156}; clan = {T[2022][i]: T[2022][i+10] for i in range(0, len(T[2022]), 27)}
    creo = {struct.unpack_from('<H', r)[0]: r for r in A.tabla(2005, 47)}; de = {u: creo.get(x) for u, _, x in (struct.unpack_from('<3H', r) for r in A.tabla(2024, 64))}
    nivel = lambda u: struct.unpack_from('<H', de[u], 2)[0]; todos = clan[SU_RAZA]
    assert (todos, todos) not in mal and all((todos, clan[r]) in mal and (clan[r], todos) in mal for r in (1, 3, 5, 6)), 'los del centro no se pelean con las cuatro razas, o se pelean entre ellos'
    for n, f in FACCIONES.items():
        tropa = [u for t in f['tropa'] for u in t]; media = [sum(map(nivel, t)) / len(t) for t in f['tropa']]
        assert min(map(nivel, tropa)) >= 15 and max(map(nivel, tropa)) <= 20 and media[0] <= media[1] <= media[2], (n, media)
        print(f'{n:17} nivel medio', [round(m, 1) for m in media])
    fija = [u for _, _, l in guarnicion() for u in l]; elite = [u for u in fija if u in (CAPITAN, CABALLERO, ESCUDO)]
    assert len(fija) == 80 and len(elite) == 10 and all(nivel(u) == 18 for u in fija if u not in elite) and 21 < sum(map(nivel, elite)) / 10 < 23
    print('Fijos:', len(fija), 'de los que', len(elite), 'son de elite, de nivel', sorted(map(nivel, elite)))

if __name__ == '__main__':                               # una hora de partida sin el juego: cuantos hay en cada momento y a quien atacan
    from types import SimpleNamespace as Q
    revisar()
    for vivos in ([1, 2, 3, 4], [1, 2, 4]):
        p = Q(reloj=0, unidades={}, razas={n: n for n in vivos}, bases={n: ((80, 99), (91, 107)) for n in vivos}, puestos={},
              edificios=[Q(dueno=0, tipo=116, sitio=s) for s, _ in CENTROS])
        c = Campamentos(p, 'Goblins'); assert [c.siguiente(c.campos[0], 60*k) for k in range(60)] == [c.siguiente(c.campos[2], 60*k) for k in range(60)]; num = [0]; olas = []
        def nace(q, us):
            for u in us: num[0] += 1; p.unidades[num[0]] = Q(id=num[0], dueno=0, x=1, tipo=u, sitio=q.sitio, trabajo=9); c.pendientes.append((q, u, *q.sitio, p.reloj))
        c.nace, c.enemistar = nace, lambda u: None
        for t in range(-1800, 3601, 5):                            # media hora antes sin nadie: no puede salir ni uno
            if t == 0: assert not olas and [len(q.vivos) for q in c.campos[:4]] == [EMPIEZAN]*4; p.puestos = {1: [Q(piedra=False, altar=False)]}
            p.reloj = t + 1800; antes = c.ola; c.turno({1: 0, 3: 0, 2: 1, 4: 1})
            if c.ola > antes:
                van = [sorted(v for v in q.vivos.values() if v) for q in c.campos]; olas.append((t // 60, sorted(x for v in van for x in set(v)), max(map(len, van))))
                assert olas[-1][1] == vivos or len(vivos) < 4 and olas[-1][1] == vivos, olas[-1]
                for q in c.campos:                               # los que salen mueren, para contar solo los de casa
                    for i in [i for i, v in q.vivos.items() if v]: del q.vivos[i], p.unidades[i]
            if t in (0, 540, 1200, 1500, 2100, 2700, 3600): print(f'min {t//60:2}: {[len(q.vivos) for q in c.campos]}', end='  ')
        print('\nataques (minuto, a quien, cuantos):', olas); assert olas[0][0] >= 15
