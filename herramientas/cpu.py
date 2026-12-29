"""Primeros pasos de un jugador llevado por la maquina, en la COPIA de SpellForce."""
import collections, functools, struct, sys
import avatares as A, ordenes as o
from campamentos import FACCIONES, Campamentos, GUARIDA, JEFES, fuerza_del_centro
from vision import VistaEquipo
from conquistas import Conquistas
from cofres import Cofres

def alta(j, ficha, id_global, nombre, casilla, bando, tipo):
    """Crea otro jugador a partir de la ficha (orden fb0) de uno que ya hay, con otro tipo de avatar. La reparte el anfitrion, asi que llega a todos los PC."""
    d = bytearray(ficha); c = struct.pack('<2H', *casilla)
    d[0:4] = struct.pack('<I', id_global); d[4:8] = c; d[8:12] = c
    d[15:167] = A.ficha(tipo, nombre, [0]*7); d[225] = bando      # 0 = luz, 1 = oscuridad
    o.difundir(j, 0xfb0, bytes(d))

def activar_piedra(j, id_global, casilla):
    """Solo cuando el jugador ya existe: si la orden llega antes, la piedra queda encendida sin dueño y el juego no deja tomarla nunca mas."""
    o.difundir(j, 0xff0, struct.pack('<IB4s2H', id_global, 1, bytes.fromhex('0a1a0000'), *casilla))

def con(j, jugador, unidades, *orden):
    """Elige a esas unidades y les da una orden, todo de una vez."""
    o.varias(j, [(0xfab, struct.pack('<2H', jugador, 0))] + [(0xfa9, struct.pack('<3H', jugador, 0, u)) for u in unidades] + [orden])
def andar(j, jugador, unidades, x, y): con(j, jugador, unidades, 0xfac, struct.pack('<4H', jugador, 0, x, y) + bytes((1, 1, 0, 0, 0)))

RANURA = {'humano': 0x01, 'elfo': 0x21, 'orco': 0x31, 'oscuro': 0x51}   # raza x 16 + 1, como lo manda el boton
CREO = {'humano': 151, 'elfo': 228, 'orco': 240, 'oscuro': 199}   # ficha de nivel 15 de cada raza

def ficha_creo(datos, creo):
    """39 bytes de la tabla 2005 (nivel, raza y atributos) y sus habilidades (tabla 2006), como los manda el juego."""
    t, h = datos[2005], datos[2006]
    f = next(t[i:i+39] for i in range(0, len(t), 47) if struct.unpack_from('<H', t, i)[0] == creo)
    hab = b''.join(h[i+2:i+5] for i in range(0, len(h), 5) if struct.unpack_from('<H', h, i)[0] == creo)[:30]
    return f + bytes(8) + hab.ljust(30, b'\xff')

def tomar_monumento(j, jugador, objeto, raza):
    o.mandar(j, 0xfc9, struct.pack('<2H', jugador, objeto)); o.mandar(j, 0xfbe, struct.pack('<2HB', jugador, objeto, RANURA[raza]))

def tomar_altar(j, jugador, objeto): o.mandar(j, 0xfc9, struct.pack('<2H', jugador, objeto))
def invocar(j, jugador, id_global, objeto, raza, k):
    """Llama al heroe k (0-4) en un monumento de heroe propio, como el boton de su runa."""
    d = bytearray(A.ficha_heroe(raza, k)); d[0:4] = struct.pack('<I', id_global); d[8:10] = struct.pack('<H', objeto)
    o.mandar(j, 0xfbe, struct.pack('<2HB', jugador, objeto, d[10])); o.difundir(j, 0xfb1, bytes(d))
def hechizo(j, quien, cual, blanco): o.difundir(j, 0xfce, struct.pack('<I3HB2H', 0x1a0a, quien, cual, blanco, 1, 0, 0))

def obrero(j, id_global, objeto, creo, raza):
    o.difundir(j, 0xfb2, struct.pack('<IHB', id_global, objeto, RANURA[raza]) + creo)

def tropa(j, id_global, objeto, creo, unidad, raza):
    """Pone una tropa en la cola del monumento; el juego cobra sus recursos."""
    o.difundir(j, 0xfa5, struct.pack('<IHB', id_global, objeto, RANURA[raza]) + creo + struct.pack('<H', unidad))

def atacar(j, jugador, tropa, clase, objetivo):
    """clase: 1 = unidad, 2 = edificio."""
    con(j, jugador, tropa, 0xfb8, struct.pack('<HB4H2B', 0, clase, objetivo, 0, 0, jugador, 0, 0))

def pasto(mapa): return [struct.unpack_from('<2h2xH', mapa[12], i) for i in range(0, len(mapa[12]), 14)]      # donde pastan los animales: [(x, y, animal)], de seis en seis
def cerca(mapa, tipos, x, y):
    """Objetos del mapa de esos tipos, del más cercano al más lejano: [(distancia, x, y)]"""
    c29 = mapa[29]; objs = (struct.unpack_from('<3h', c29, i) for i in range(0, len(c29), 16))
    return sorted((((a-x)**2 + (b-y)**2)**.5, a, b) for a, b, t in objs if t in tipos)

def construir(j, jugador, obreros, tipo, x, y, angulo=0):
    """Como una persona: elige a los obreros y coloca el edificio. Gasta los recursos del jugador."""
    con(j, jugador, obreros, 0xfb3, struct.pack('<4HBH', 0, x, y, angulo, tipo, jugador))

# Las tres preguntas que hace la interfaz antes de dejar colocar un edificio. Cada una espera un fotograma del juego: no hacer ninguna de mas.
def caja(j): return j.u32(j.u32(o.estado(j)['m']+0x804) + 0xC)
def sabe(j, jugador, tipo): return bool(o.llamar(j, 0x6d8010, caja(j), tipo, jugador))
def paga(j, jugador, tipo): return bool(o.llamar(j, 0x6d7f60, caja(j), jugador, tipo))
def sabe_tropa(j, jugador, creo, unidad):
    """¿Tiene los edificios que pide el juego para esa tropa, y ocupados? No mira los recursos."""
    m = o.estado(j)['m']; return bool(o.llamar(j, 0x702310, j.u32(j.u32(j.u32(m+0x804) + 0x30) + 0x28), jugador, struct.unpack_from('<H', creo)[0], unidad, 0, m + 0x1000 + o.ENTRADAS*o.TAM + 0x1800))
def cabe(j, tipo, x, y, angulo=0): return bool(o.llamar(j, 0x6d7d30, caja(j), x, y, angulo, tipo))

def a_la_obra(j, jugador, obreros, edificio):
    """A construirlo o, si ya esta hecho, a trabajar dentro."""
    con(j, jugador, obreros, 0xfb6, struct.pack('<3H', 0, edificio, jugador))

# --- La partida: una sola mirada para todas las CPU ------------------------------------------------------------
import math, pathlib, random, re, time
AQUI = pathlib.Path(__file__).resolve().parent; COPIA = AQUI.parent / 'juego_prueba'

def pregunta(lua, espera=15, copia=1):
    """Ejecuta Lua en una copia (1, 2 o 3) y devuelve lo que imprime. La consola (consola/conuserinit.lua) contesta en un archivo."""
    guion = AQUI.parent / ('juego_prueba' + ('', '2', '3')[copia-1]) / 'script'; ordenes = sorted(guion.glob('orden_*.lua'), key=lambda f: int(f.stem[6:])); n = int(ordenes[-1].stem[6:]) + 1 if ordenes else 1
    for f in ordenes[:-1]:                                   # la ultima se queda: lleva la cuenta
        try: f.unlink(missing_ok=True)
        except PermissionError: pass                         # el juego la esta leyendo: caera en la siguiente vuelta
    salida = guion/f'salida_{n}.txt'; salida.unlink(missing_ok=True); tmp = guion/'_orden.tmp'; tmp.write_text(lua); tmp.rename(guion/f'orden_{n}.lua'); fin = time.time() + espera
    while time.time() < fin:
        try: t = salida.read_text('latin1'); salida.unlink(); return t
        except (FileNotFoundError, PermissionError): time.sleep(.003)
    raise SystemExit('La consola de la copia no contesta')

ANIMALES = (343, 348, 352, 353, 354, 355)                   # conejo, jabali, bufalo, ciervos y alce: los cazan los pabellones (visto en el juego). No cuentan como gente
MIRADA = '''local F, B, s = GdMain:GetFigurePtr(), GdMain:GetBuildingPtr(), "" print("T " .. AppSession:GetCurrentStep())
for j = 1, 8 do if Player:GetUse(j) == 1 then local h = Player:GetMainCharFigure(j) s = "J " .. j .. " " .. h
  for g = 1, 19 do local t = Player:GetGoodAmountTotal(j, g) if t > 0 then s = s .. " " .. g .. "=" .. t end end print(s) end end
s = "" local a = "" for id = 1, 1500 do local d = F:GetOwner(id) if d >= 0 and d < 9 and F:GetLifeCurrent(id) > 0 then local t = F:GetUnitID(id) if %s then a = a .. t .. "," .. F:GetX(id) .. "," .. F:GetY(id) .. ";" else
  s = s .. id .. "," .. d .. "," .. F:GetUnitID(id) .. "," .. F:GetJob(id) .. "," .. F:GetX(id) .. "," .. F:GetY(id) .. "," .. F:GetLifeCurrent(id) .. "," .. F:GetLevel(id) .. "," .. (F:IsWarrior(id) or 0) .. "," .. F:GetBuilding(id) .. "," .. F:GetManaCurrent(id) .. "," .. F:GetStrBase(id) .. ";" end end end print("U " .. s) print("A " .. a)
s = "" for id = 1, 600 do if B:GetType(id) > 0 then s = s .. id .. "," .. B:GetOwner(id) .. "," .. B:GetType(id) .. "," .. B:GetBuildUp(id) .. "," .. B:GetX(id) .. "," .. B:GetY(id) .. "," .. B:GetLifeCurrent(id) .. ";" end end print("C " .. s)''' % ' or '.join(f't == {t}' for t in ANIMALES)

TORRES_DEL_CENTRO = {t for f in FACCIONES.values() for t in f['torres']}
TORRES = {13, 32, 38, 39, 71, 84, 102, 103}              # las que puede construir un jugador
class Unidad:
    def __init__(s, t): s.id, s.dueno, s.tipo, s.trabajo, s.x, s.y, s.vida, s.nivel, s.guerrero, s.empleo, s.mana, s.fuerza = (int(float(v)) for v in t.split(',')); s.sitio = (s.x, s.y)
    @property
    def cual(s): return A.CUAL.get(s.fuerza) if s.tipo == 0 and s.nivel == A.NIVEL_DE_HEROE else None      # que heroe de los cinco es, o None
    @property
    def poder(s): return s.vida * (s.nivel / 15) ** 2          # un heroe de nivel 30 vale como 22 reclutas
class Edificio:
    def __init__(s, t): s.id, s.dueno, s.tipo, s.obra, s.x, s.y, *vida = (int(float(v)) for v in t.split(',')); s.sitio, s.vida = (s.x, s.y), vida[0] if vida else 0

def donde_menu(): return int(re.search(r'PTR \S+ (\w+)', pregunta('print("PTR " .. tostring(AppMenu))'))[1], 16)

trozos, DATOS, MAPA = A.trozos, A.DATOS, COPIA/'map/lan/Luz_contra_Oscuridad.map'      # el mapa sin campamentos; en los demas todo lo que se lee de aqui es igual

def primer_puesto(mapa): return len(mapa[29])//16 + len(mapa.get(35, b''))//8 + 1      # el juego numera los objetos, luego el portal de salida y luego monumentos y piedras. Con un numero equivocado se cierra

@functools.lru_cache(None)
def muros(): return {(x, y) for t, x, y in struct.iter_unpack('<B2H', trozos(MAPA).get(60, b'')[4:]) if t & 1}      # lo que tapan la muralla y las casas del fuerte
def suelo_libre(x, y):
    """La casilla andable mas cercana."""
    m, N, muro = trozos(MAPA), 512, muros(); libre = lambda x, y: 0 < x < N and 0 < y < N and (x, y) not in muro and m[2][3+y*N+x] and not m[3][m[2][3+y*N+x]*14+12]
    return min(((a, b) for a in range(int(x)-24, int(x)+25, 2) for b in range(int(y)-24, int(y)+25, 2) if all(libre(a+i, b+k) for i in (-2, 0, 2) for k in (-2, 0, 2))), key=lambda p: math.dist(p, (x, y)), default=(int(x), int(y)))

def apuntar(j, jugadores):
    """Mete a los participantes [(id global, nombre, equipo)] en la lista con la que el juego decide «Tu equipo ha ganado» y
    «Un jugador ha sido derrotado». La llena la sala, y la CPU entra despues. Solo afecta a los avisos de esta copia."""
    menu = donde_menu(); b = o.estado(j)['m'] + 0x1000 + o.ENTRADAS*o.TAM + 0x1000
    o.escribir_codigo(j, 0x593e30, b'\xc3')                                         # la comprobacion espera mientras se llena la lista
    for id_global, nombre, equipo in jugadores:
        j.pon(b, bytes(32) + nombre.encode('latin1', 'replace') + b'\0'); o.llamar(j, 0x7837e0, b+8, b+32)
        j.pon(b+4, struct.pack('<I', id_global)); j.pon(b+0x18, struct.pack('<B', equipo)); o.llamar(j, 0x59dd50, menu+0x120, b)
    j.pon(menu+0x4f8, bytes(36)); o.escribir_codigo(j, 0x593e30, b'\x55')            # que cuente los equipos otra vez
    return menu

class Puesto:
    """Monumento o piedra de regeneracion que un jugador tiene tomada. Sin ellos no hay tropa ni vuelve el avatar."""
    def __init__(s, id, tipo, x, y): s.id, s.piedra, s.altar, s.sitio = id, tipo == 0x301, tipo == 0x309, (x, y)

class Partida:
    solo, vacias, malas, razas, golpe, vida, golpe_casa, vida_casas = True, frozenset(), frozenset(), {}, {}, {}, {}, {}      # aqui y no en __init__, porque iguales.py mira la partida sin crearla
    def __init__(s, j):
        s.j, s.heroes, s.unidades, s.menu, s.aviso, s.avisar, s.ficha, s.fantasma = j, {}, {}, None, None, print, {}, {}
        s.tipos, s.razas, s.pueblos = {}, {}, {}      # {id global: tipo de avatar}, {jugador: de que raza es su base}, por el puesto donde sale, y {jugador: su raza} si no es la de la base, tras una conquista
        mapa = trozos(MAPA)
        n = primer_puesto(mapa)
        sitios = list(struct.iter_unpack('<3H3x', mapa[30]))
        s.altares = {n+i: (x, y) for i, (x, y, t) in enumerate(sitios) if t == 777}
        s.bases = {r: (next((x, y) for x, y, t in sitios if t == datos['monumento']), datos['salida'])
                   for r, datos in RAZAS.items()}
        s.faccion = None               # la del centro, en campamentos.py
        s.solo = True                  # un solo PC. En red no se toca la memoria de la partida: se descuadraria
    def saliendo(s): return bool(s.menu and s.j.u32(s.menu + 0x158))      # alguien ha dicho que si al portal de salida: el juego desmonta la partida, y mirarla o mandar algo lo cerraria
    remate, reparto, pausa = 0, -9, .4            # pausa: lo que descansa la CPU entre turno y turno, en segundos de verdad
    def pueblo(s, n): return s.pueblos.get(n) or s.razas[n]
    def id_global(s, n): return s.j.u32(s.jug + n*0x188 + 6)
    def clase(s, u):
        """El Tipo de un avatar o de un heroe; None si es otra cosa."""
        return s.tipo(u.dueno) if u.id == s.heroes.get(u.dueno) else A.HEROES_DE[s.pueblo(u.dueno)][u.cual][0] if u.cual is not None and u.dueno in s.razas else None
    def tipo(s, n): return s.tipos.get(s.id_global(n)) or A.TIPOS[A.DE_LA_CPU['humano']]
    def pasar_avisos(s):
        """El juego deja en pantalla para siempre avisos como «Un jugador ha sido derrotado» y tapan a los siguientes: se retiran a los 6 segundos. El final se queda."""
        hud = s.j.u32(s.menu + 0x50); a, b = struct.unpack('<2I', s.j.lee(hud + 0x8930, 8)); d = s.j.lee(a, 0x34) if b > a else b'\0'*0x34
        if d[0] != 2 or b - a == 0x34 and d[0x30:] == b'\xff'*4: s.aviso = None
        elif s.aviso is None: s.aviso = time.time()
        elif time.time() - s.aviso > 6: o.llamar(s.j, 0x9f01c0, hud); s.aviso = None
    def mirar_puestos(s):
        """De la memoria del juego: {jugador: [Puesto]}"""
        if not s.menu: s.menu = donde_menu(); s.jug = s.j.u32(s.j.u32(s.j.u32(s.menu+0x3c) + 0x80) + 0x58); s.obj = s.j.u32(s.j.u32(s.menu+0x78) + 0x34)
        out = {}
        for n in s.heroes:
            donde = s.jug + n*0x188 + 0x151; a, b = struct.unpack('<2I', s.j.lee(donde, 8)); ids = struct.unpack(f'<{(b-a)//2}H', s.j.lee(a, b-a)) if b > a else ()
            for i in set(ids) - s.ficha.keys(): s.ficha[i] = o.llamar(s.j, 0x71d7b0, s.obj, i)
            buenos = [i for i in ids if struct.unpack('<H', s.j.lee(s.ficha[i] + 2, 2))[0] == n]
            if len(buenos) < len(ids) and s.fantasma.get(n) == ids and s.solo:       # a veces el juego deja apuntado un puesto que ya no es suyo, y nunca lo daria por derrotado
                o.N.NtSuspendProcess(s.j.h)
                try: s.j.pon(a, struct.pack(f'<{len(buenos)}H', *buenos)); s.j.pon(donde + 4, struct.pack('<I', a + 2*len(buenos)))
                finally: o.N.NtResumeProcess(s.j.h)
            s.fantasma[n] = ids; ids = buenos
            out[n] = [Puesto(i, *struct.unpack('<3H', s.j.lee(s.obj + i*0x13, 6))) for i in ids]
        return out
    @staticmethod
    def lista(t, letra): return [x for x in re.search(rf'^{letra} (.*)', t, re.M)[1].split(';') if x.strip()]
    def mirar(s):
        t = pregunta(MIRADA); s.heroes, s.bienes = {}, {}; s.reloj = float(re.search(r'\bT ([\d.]+)', t)[1]) / 10       # segundos de partida: 10 pasos por segundo
        for n, h, r in re.findall(r'J (\d+) (\d+)(.*)', t): s.heroes[int(n)] = int(h); s.bienes[int(n)] = {int(a): int(float(b)) for a, b in re.findall(r'(\d+)=([\d.]+)', r)}
        s.edificios = [Edificio(x) for x in s.lista(t, 'C')]; s.animales = [tuple(int(float(v)) for v in x.split(',')) for x in s.lista(t, 'A')]
        torres = {c.id: c.dueno for c in s.edificios if c.dueno == 0 or c.tipo in TORRES and not c.obra}
        # Fuera los tiradores que cada torre lleva dentro: una persona no puede pincharlos, y mandarles algo o atacarlos deja el juego parado con un aviso al caer la torre
        # GetBuilding también señala el blanco de un atacante. No retirarlo de su ejército
        # justo mientras derriba la torre: parecería una baja y provocaría una retirada.
        todas = [Unidad(x) for x in s.lista(t, 'U')]
        s.unidades = {u.id: u for u in todas if u.empleo not in torres or
                      (u.guerrero and u.trabajo != 142 and u.dueno != torres[u.empleo])}
        s.tiradores = [u for u in todas if u.dueno == 0 and u.id not in s.unidades]     # los de las torres del centro
        s.golpe = {i: g for i, g in s.golpe.items() if i in s.unidades} | {i: s.reloj for i, u in s.unidades.items() if u.vida < s.vida.get(i, 0)}; s.vida = {i: u.vida for i, u in s.unidades.items()}      # cuando recibio cada uno el ultimo golpe
        s.golpe_casa = {i: g for i, g in s.golpe_casa.items() if i in {c.id for c in s.edificios}} | {c.id: s.reloj for c in s.edificios if not c.obra and c.vida < s.vida_casas.get(c.id, 0)}; s.vida_casas = {c.id: c.vida for c in s.edificios}      # y cada edificio
        for n, h in s.heroes.items():
            if n not in s.razas and h in s.unidades and s.unidades[h].x: s.razas[n] = min(RAZAS, key=lambda r: math.dist(RAZAS[r]['salida'], s.unidades[h].sitio))
        s.puestos = s.mirar_puestos()
        # Una torre que se termina con el avatar de su dueño muerto nace con un tirador de nivel y vida 0, y quien le pega cierra el juego (ordenes.sin_ceros protege este PC, no los demas).
        antes, s.vacias = s.vacias, {c.id for c in s.edificios if c.tipo in TORRES and not c.obra} - {
            u.empleo for u in todas if torres.get(u.empleo) == u.dueno}
        if not s.solo:
            for i in antes & s.vacias:
                o.mandar(s.j, 0xfad, struct.pack('<H', i))
                if i not in s.malas: s.avisar('Una torre se ha quedado sin tirador (su dueño ha muerto o ha salido de la partida): la derribo para que no cierre el juego')
            s.malas = antes & s.vacias

# --- Las razas ---------------------------------------------------------------------------------------------------
RECURSO = {1: (range(500, 600), 0xfa2), 2: ([264], 0xfa3), 7: ([1544], 0xfa4), 18: ([1283, 1285], 0), 19: ([1416], 0), 4: ([1672], 0), 5: ([132], 0), 'pesca': ([1795], 0)}      # recurso: (objetos del mapa, orden para que un obrero suelto lo recoja, 0 si no puede)
NOMBRE = {1: 'madera', 2: 'piedra', 7: 'hierro', 18: 'aria', 19: 'lenya', 4: 'plata lunar', 5: 'comida'}
# salida: piedra de vinculo; monumento: tipo de objeto; equipo: 0 luz, 1 oscuridad; reparto: cuantos obreros a cada recurso
# plan, en orden, saltando lo que el juego aun no deja: (edificio, nombre, junto a que va). «Junto» es un recurso, 'frente' si es una torre o 'comida'.
# El que sale dos veces se construye dos veces. La aria, la lenya y la plata no las recoge un obrero suelto: las saca su edificio.
# tropas: (unidad, nombre, coste, que parte del ejercito). Ejercito variado, decidido por el autor: delante los que mas aguantan y pegan (medido en el juego), detras tiradores y magos, que ademas gastan otros recursos.
# Con parte 0, las flojas: solo mientras no haya otra cosa. Lo que pide cada una lo dice el juego (sabe_tropa); la buena pide un edificio propio, que esta en el plan
# saca: que edificio da cada recurso. dobla: el que lo duplica con un solo obrero, pegado al otro. Medido en el juego, por minuto de partida: leñador humano 114 de madera y 179 con aserradero; mina 86 de hierro y 129 con fundicion; elfos, leñador 79, con aserradero 171, con maestro leñador 286; mina orca 62 y 138; oscura 92 y 131
# El guardabosques elfo planta arboles, para que no se acaben los de al lado. Un ('a', edificio) en el plan es «pegado a ese edificio»
# titan: (mejora del cuartel grande que lo saca, coste). cuarteles: pequeño, mediano y grande
RAZAS = {
    'humano': dict(salida=(91, 404), monumento=771, equipo=0, reparto={1: 4, 2: 3, 7: 4}, cuarteles=(2, 1, 3), titan=(1, {7: 500, 18: 300}),
                   plan=[(75, 'forja'), (4, 'leñador', 1), (2, 'cuartel pequeño'), (5, 'aserradero', ('a', 4)), (14, 'mina', 7), (9, 'pabellón de caza', 'caza'), (6, 'criadero de ganado', 'comida'), (7, 'cantera', 2), (15, 'fundición', ('a', 14)), (6, 'criadero de ganado', 'comida'), (13, 'torre de ballesta', 'frente'), (1, 'cuartel mediano'), (8, 'reserva de comida', 'comida'), (19, 'armería maestra'), (16, 'recolector de aria', 18), (136, 'alcance de fuego'), (18, 'academia'), (3, 'cuartel grande'), (14, 'mina', 7), (15, 'segunda fundición', ('a', 14)),
                         (13, 'torre de ballesta', 'frente'), (13, 'torre junto a la aria', 18), (10, 'cabaña del pescador', 'pesca'), (17, 'templo de la luz'), (16, 'segundo recolector de aria', 18), (13, 'torre de ballesta', 'frente')],
                   tropas=[(542, 'paladín', {7: 60, 18: 30}, 30), (537, 'soldado', {7: 70}, 20), (540, 'tirador', {1: 30, 7: 50}, 22), (541, 'mentalista', {18: 100}, 14), (539, 'encantador', {18: 65}, 6), (538, 'clérigo', {7: 40, 18: 20}, 8), (543, 'recluta', {7: 50}, 0), (544, 'explorador', {1: 40, 7: 15}, 0)], saca={1: 4, 2: 7, 7: 14, 18: 16, 5: 6}, dobla={1: 5, 7: 15, 5: 8}),
    'elfo': dict(salida=(91, 107), monumento=773, equipo=0, reparto={1: 8}, cuarteles=(20, 21, 22), titan=(7, {1: 700, 19: 300}),
                 plan=[(34, 'armería'), (28, 'leñador', 1), (20, 'cuartel pequeño'), (55, 'aserradero', ('a', 28)), (33, 'cabaña de recolección', 5), (29, 'pabellón de caza', 'caza'), (38, 'torre de arqueros', 'frente'), (27, 'recogedor de lenya', 19), (38, 'torre junto a la lenya', 19), (21, 'cuartel mediano'), (24, 'maestro leñador', ('a', 28)), (23, 'guardabosques', ('a', 28)), (36, 'remanso mágico'), (25, 'sala de los ancestros'), (40, 'sala de arquería'),
                       (26, 'reserva de comida', 'comida'), (22, 'cuartel grande'), (38, 'torre de arqueros', 'frente'), (27, 'segundo recogedor de lenya', 19), (38, 'torre de arqueros', 'frente')],
                 tropas=[(552, 'celador', {1: 60}, 38), (545, 'arquero de viento', {1: 25, 19: 30}, 26), (548, 'mago de hielo', {19: 70}, 20), (546, 'druida', {19: 100}, 8), (547, 'curandero', {19: 55}, 8), (550, 'arquero', {1: 50}, 0)], saca={1: 24, 19: 27, 5: 33}, dobla={1: 55, 5: 26}),
    'orco': dict(salida=(420, 404), monumento=775, equipo=1, reparto={1: 6, 7: 3}, cuarteles=(58, 59, 60), titan=(19, {7: 400, 19: 400}),
                 plan=[(137, 'tallador de mazas'), (61, 'leñador', 1), (58, 'cuartel pequeño'), (64, 'pabellón de caza', 'caza'), (66, 'criadero de jabalíes', 'comida'), (68, 'forja'), (67, 'mina', 7), (66, 'criadero de jabalíes', 'comida'), (62, 'fundición', ('a', 67)), (69, 'cabaña de cultivos', 19), (71, 'prendefuegos junto a la lenya', 19), (71, 'prendefuegos', 'frente'), (59, 'cuartel mediano'), (61, 'segundo leñador', 1), (138, 'forja oscura'),
                       (63, 'reserva de comida', 'comida'), (66, 'criadero de jabalíes', 'comida'), (66, 'criadero de jabalíes', 'comida'), (60, 'cuartel grande'), (67, 'mina', 7), (62, 'segunda fundición', ('a', 67)), (66, 'criadero de jabalíes', 'comida'), (70, 'cabaña del chamán'), (65, 'cabaña del pescador', 'pesca'), (72, 'templo de la sangre'), (71, 'prendefuegos', 'frente'), (57, 'sala de la gloria'), (66, 'criadero de jabalíes', 'comida'), (71, 'prendefuegos', 'frente')],
                 tropas=[(559, 'veterano', {7: 80}, 34), (555, 'maestro del fuego', {1: 20, 19: 50}, 24), (554, 'luchador', {1: 30, 7: 30}, 16), (556, 'lancero', {7: 50}, 14), (558, 'tótem', {1: 15, 19: 30}, 7), (553, 'tambor', {1: 40, 19: 15}, 5), (557, 'matón', {1: 40}, 0)], saca={1: 61, 7: 67, 19: 69, 5: 66}, dobla={7: 62, 5: 63}),
    'oscuro': dict(salida=(420, 107), monumento=774, equipo=1, reparto={2: 3, 7: 6}, cuarteles=(85, 86, 87), titan=(31, {18: 300, 4: 300}),
                   plan=[(96, 'forja'), (88, 'cantera', 2), (85, 'cuartel pequeño'), (95, 'mina', 7), (92, 'granja de hongos', 'comida'), (94, 'fundición', ('a', 95)), (93, 'criador', 'comida'), (91, 'reserva de comida', 'comida'), (90, 'picapedrero', ('a', 88)), (93, 'criador', 'comida'), (99, 'templo del ónice', 18), (102, 'torre junto a la aria', 18), (102, 'torre de brujería', 'frente'), (86, 'cuartel mediano'), (100, 'torre del ónice'), (95, 'mina', 7), (56, 'armería de plata de luna'), (89, 'mina de plata', 4), (133, 'forja de sombras'), (104, 'academia oscura'),
                         (87, 'cuartel grande'), (93, 'criador', 'comida'), (93, 'criador', 'comida'), (93, 'criador', 'comida'), (99, 'segundo templo del ónice', 18), (94, 'segunda fundición', ('a', 95)), (98, 'arcano'), (102, 'torre de brujería', 'frente'), (102, 'torre de brujería', 'frente')],
                   tropas=[(564, 'caballero de la muerte', {4: 80, 18: 40}, 28), (562, 'maestro de combate', {4: 50, 7: 80}, 22), (566, 'nigromante', {18: 110}, 18), (565, 'havoc', {4: 100, 18: 60}, 11), (561, 'asesino', {7: 100}, 10), (563, 'espada oscura', {7: 70, 18: 20}, 6), (567, 'hechicero', {18: 80}, 5)], saca={2: 88, 7: 95, 18: 99, 4: 89, 5: 93}, dobla={2: 90, 7: 94, 5: 91})}
BIENES = (1, 2, 7, 19, 18, 4, 5)                         # orden en que vienen los costes de la tabla de mejoras
MEJORAS = {m: (e, {g: n for g, n in zip(BIENES, struct.unpack_from('<7H', r, 8)) if n}) for r in A.tabla(2036, 90) for m, e in [struct.unpack_from('<2H', r)]}      # mejora: (edificio, coste)
MEJORA_DE = {2: (540,), 3: (541,), 4: (539,), 5: (542,), 6: (538,), 8: (545,), 9: (552,), 10: (546, 547, 548), 20: (553,), 21: (556,), 22: (555,), 23: (558,), 24: (559,), 32: (561,), 33: (562,), 34: (566,), 35: (564, 565)}      # a que tropas mejora cada una, visto en el juego
NOMBRES = {r[23:63].split(b'\0')[0]: struct.unpack_from('<H', r)[0] for r in A.tabla(2024, 64)}
DE_BASE = {u: NOMBRES[n[:-8]] for n, u in NOMBRES.items() if n.endswith(b' Upgrade') and n[:-8] in NOMBRES}      # la tropa mejorada tiene otro numero: {mejorada: la normal}
COSTE = {}                                                      # lo que cuesta cada edificio: {tipo: {recurso: cantidad}}
for t, g, n in (struct.unpack('<HBH', r) for r in A.tabla(2031, 5)): COSTE.setdefault(t, {})[g] = n
COMIDA = {6, 9, 12, 29, 33, 64, 66, 92, 93}                                # los edificios que la dan
PRECIO = {}                                                     # y cada soldado: {unidad: {recurso: cantidad}}
for t, g, n in (struct.unpack('<H2B', r) for r in A.tabla(2028, 4)): PRECIO.setdefault(t, {})[g] = n
for r in RAZAS.values(): r['tropas'] = [(u, n, PRECIO.get(u, c), parte) for u, n, c, parte in r['tropas']]      # el de verdad: hacer_mod.py lo rebaja
PESCA = {10, 65}
TOPES = [(10, 0), (15, 100), (20, 200), (25, 300), (30, 400), (40, 1000), (50, 1500), (60, 2000), (70, 2500), (80, 3000)]      # nivel de tropa del juego: (cuantos soldados, comida que cuesta subir a el)
OBREROS = {struct.unpack_from('<H', r)[0]: r[4] for r in A.tabla(2029, 23)}      # cuantos trabajan dentro de cada edificio
VALIOSOS = {18, 19, 4}
EXTRACTORES = {tipo for r in RAZAS.values() for g, tipo in r['saca'].items() if g in VALIOSOS}

ANDA, PARADO, VA_A_POR = 38, 42, 125                        # lo que esta haciendo un guerrero (trabajo), visto en el juego; peleando es 40
CENTRO_ANTES = 30*60                                        # con el centro lleno lo daban por imposible y se iban a las bases en el minuto 25: los orcos cayeron en el 40 sin que nadie tocara el centro, y el autor quiere que la partida dependa de el
OLA_MINIMA, SIN_ATAQUES = 12, 20*60                         # decidido por el autor: nada de enviar tropa al principio. Ni al centro ni a las bases con menos soldados, ni a las bases antes de ese segundo
class Cerebro:
    """Lleva a un jugador. Mira la partida y decide su economia, sus tropas, su defensa y su ataque.
    ponytail: listas fijas por raza; si hace falta mas ingenio, puntuar opciones en vez de seguir la lista."""
    pico = 0, 0                                                                     # cuando fue mas fuerte en los ultimos cinco minutos, y cuanto
    firme = 0                                                                       # su fuerza para ir a buscar pelea
    supo = frozenset()                                                              # las tropas que alguna vez ha podido sacar
    falta = 0                                                                       # cuantos hacen falta para otra excursion, si la ultima salio mal
    def __init__(s, partida, raza, id_global, ficha, tipo, grupo=6, bando=None, sede=None):
        s.tipo, s.listo, s.maximo, s.altar, s.lista_ya, s.sacadas, s.quitadas, s.veces, s.de_mas = tipo, {}, {}, None, {}, collections.Counter(), collections.Counter(), collections.Counter(), 0; partida.tipos[id_global] = tipo
        s.p, s.j, s.raza, s.id_global, s.grupo = partida, partida.j, raza, id_global, grupo; s.__dict__.update(RAZAS[raza]); s.sede = sede or raza
        if sede: s.salida, s.monumento = RAZAS[sede]['salida'], RAZAS[sede]['monumento']      # vive en la base de otra raza, que ha conquistado
        s.hueco = s.equipo  # la economía depende de la raza, la diplomacia del bando
        if bando is not None: s.equipo = bando
        s.capitan, s.refuerzos, s.pedido = None, False, None
        s.torres = {p[0] for p in s.plan if p[2:] == ('frente',)}; s.tope, s.cuadrillas, s.nueva = 10, {}, set()
        s.guardias, s.escala, s.explorando = {}, None, False
        s.destino, s.intentos, s.turno, s.visto, s.pasmados, s.objetivo, s.fase, s.desde, s.blanco, s.herido, s.vida_max, s.mio, s.ola = {}, {}, 0, {}, set(), None, 'casa', 0, None, False, 1, 0, set()
        s.punto = (s.salida[0] + (30 if s.salida[0] < 256 else -30), s.salida[1])          # de reunion, camino del frente
        s.creo = ficha_creo(trozos(DATOS), CREO[raza]); mapa = trozos(MAPA)
        c30 = mapa[30]; s.base = next(struct.unpack_from('<2h', c30, i) for i in range(0, len(c30), 9) if struct.unpack_from('<h', c30, i+4)[0] == s.monumento)
        ajeno = lambda v: (v[1] < 256) != (s.base[0] < 256) or (v[2] < 256) != (s.base[1] < 256)      # primero lo de su cuarto del mapa, aunque algo de un vecino quede mas cerca (idea de un colaborador)
        s.vetas = {g: sorted(cerca(mapa, t, *s.base), key=lambda v: (ajeno(v), v[0])) for g, (t, _) in RECURSO.items()}; s.corre = dict.fromkeys(RECURSO, 0)
        s.vetas['caza'] = sorted(((math.dist((x, y), s.base), x, y) for x, y, _ in pasto(mapa)), key=lambda v: (ajeno(v), v[0]))
        s.tropas = [t for t in s.tropas if not any(map(s.lejos, t[2]))] or s.tropas      # en la base de otra raza puede faltar lo que gasta la suya
        s.invitado = struct.pack('<I', id_global) != ficha[:4]
        if s.invitado: alta(s.j, ficha, id_global, f'CPU {raza}', s.salida, s.equipo, tipo)      # si no, lleva al que ya hay
        s.jugador = None
    def dice(s, t): print(f'[{s.raza}] {t}', flush=True)
    def cada(s, que, segundos):
        """True como mucho una vez cada tantos segundos."""
        if s.p.reloj - s.visto.get(que, -1e9) < segundos: return False      # segundos de partida: con el reloj de verdad, cuanto mas deprisa iba la partida menos cosas hacian las CPU
        s.visto[que] = s.p.reloj; return True

    def instalar(s):
        """Encuentra que jugador le ha tocado, va al monumento y lo toma. True cuando ya es suyo."""
        if s.jugador is None:
            s.jugador = next((n for n, h in s.p.heroes.items() if h in s.p.unidades and math.dist(s.p.unidades[h].sitio, s.salida) < 4), None)
            if s.jugador:
                s.dice(f'soy el jugador {s.jugador}')
                if s.invitado: activar_piedra(s.j, s.id_global, s.salida)
            return False
        if s.jugador not in s.p.heroes: return False
        s.heroe = s.p.heroes[s.jugador]; u = s.p.unidades.get(s.heroe); junto = (s.salida[0] + (-5 if s.salida[0] < 256 else 4), s.salida[1] + (1 if s.salida[1] > 256 else -1))
        if s.visto.get('monumento'): return True
        if hasattr(s, 'objeto') and any(q.id == s.objeto for q in s.p.puestos.get(s.jugador, ())):
            s.visto['monumento'] = 1
            s.dice('he tomado mi monumento')
            return True
        if u and math.dist(u.sitio, junto) < 3:
            n = primer_puesto(trozos(MAPA)); c30 = trozos(MAPA)[30]; puestos = {struct.unpack_from('<3h', c30, i): n + i//9 for i in range(0, len(c30), 9)}
            s.objeto, s.piedra = puestos[*s.base, s.monumento], puestos[*s.salida, 769]
            if s.cada('activar base', 2): tomar_monumento(s.j, s.jugador, s.objeto, s.raza)
        elif u and s.cada('andar', 4): andar(s.j, s.jugador, [s.heroe], *junto)
        return False

    def mirar_vacio(s): s.tropa, s.gente, s.casas, s.enemigos = {}, {}, [], []
    def mirar(s):
        s.bienes = s.p.bienes.get(s.jugador, {}); mias = [u for u in s.p.unidades.values() if u.dueno == s.jugador and u.id != s.heroe]
        s.cola = sum(u.x == 0 and u.tipo != 0 for u in mias); s.cuenta = collections.Counter(DE_BASE.get(u.tipo, u.tipo) for u in mias); s.reclutas = sum(s.cuenta[q[0]] for q in s.tropas); s.niveles = {u.cual for u in mias} - {None}; s.tropa = {u.id: u for u in mias if u.x and u.guerrero}; s.gente = {u.id: u for u in mias if u.x and not u.guerrero}
        propios = [c for c in s.p.edificios if c.dueno == s.jugador]
        ids = {c.id for c in propios}
        s.intentos = {i: n for i, n in s.intentos.items() if i in ids}
        s.activo = any(q.id == s.objeto for q in s.p.puestos.get(s.jugador, ()))          # sin monumento no salen obreros ni tropa
        s.casas = [c for c in propios if s.intentos.get(c.id, 0) < 3]; s.hechos = [c.tipo for c in s.casas if not c.obra]
        s.cuartel = max((k + 1 for k, t in enumerate(s.cuarteles) if t in s.hechos), default=0)      # 0 ninguno, 3 el grande
        s.nivel = s.j.lee(s.p.jug + s.jugador*0x188 + 0x14f + s.hueco, 1)[0]; s.tope = TOPES[min(s.nivel, 9)][0]; s.grupo = 6 + int((s.tope - 10) * .4)      # cuanto mayor el ejercito, mayor la ola

    # --- economia
    def recoger(s, u):
        """Al recurso que va mas flojo de gente para lo que pide el reparto."""
        s.destino = {k: g for k, g in s.destino.items() if k in s.gente}
        falta = [r for r in s.reparto if s.bienes.get(r, 0) < 1200] or s.reparto; g = min(falta, key=lambda r: list(s.destino.values()).count(r) / s.reparto[r])      # lo que ya sobra no se recoge
        if s.destino.get(u) == g: s.corre[g] += 1                                   # vuelve a estar parado: lo de cerca se va gastando, asi que cada vez mas lejos
        s.destino[u] = g; _, x, y = s.vetas[g][(s.corre[g]//3 + s.turno % 12) % len(s.vetas[g])]; s.turno += 1; o.mandar(s.j, RECURSO[g][1], struct.pack('<3H', u, x, y))
    def lejos(s, g): return g in s.vetas and (not s.vetas[g] or s.vetas[g][0][0] > 200)      # ese recurso no lo hay por aqui
    def solares(s, junto=None, veces=0):
        """Sitios donde construir, por cercania a la base o, si el edificio vive de un recurso, a ese recurso."""
        paso = 2 if isinstance(junto, tuple) else 3                                 # pegado a otro hay poco sitio: se mira mas fino
        if junto == 'frente':                                                       # las torres, entre el monumento y el camino por donde vienen, cada una a un lado
            n, lado = len([c for c in s.casas if c.tipo in s.torres and math.dist(c.sitio, s.base) < 60]), 1 if s.base[0] < 256 else -1; cx, cy, r = s.base[0] + lado * 24, s.base[1] + (0, 14, -14)[n % 3], 15
        elif junto == 'comida': cx, cy = next((c.sitio for c in s.casas if c.tipo in COMIDA), s.base); r = 24      # la reserva dobla lo que da la granja de al lado
        elif isinstance(junto, tuple):                                              # pegado a uno de ese tipo; si hay varios, al que este mas lejos de otro que ya duplique
            otros = [c.sitio for c in s.casas if c.tipo in s.dobla.values()]; suyos = [c.sitio for c in s.casas if c.tipo == junto[1]]
            (cx, cy), r = max(suyos, key=lambda p: min((math.dist(p, q) for q in otros), default=999), default=s.base), 17      # con 14, a los elfos oscuros no les cabia la segunda fundicion: su segunda mina queda al pie de la ladera
        elif junto: cx, cy = s.vetas[junto][min(len(s.vetas[junto]) - 1, veces * {1: 30, 19: 19, 18: len(s.vetas[junto]) // 3}.get(junto, 10))][1:]; r = 24      # el segundo, en otro bosque u otro yacimiento
        else: (cx, cy), r = s.base, 42
        return sorted(((x, y) for x in range(cx-r, cx+r+1, paso) for y in range(cy-r, cy+r+1, paso)), key=lambda p: math.dist(p, (cx, cy)))
    def enclaves(s):
        """Agrupar extractores próximos para compartir torres y guarnición."""
        sitios = []
        for e in sorted(s.casas, key=lambda e: e.id):
            if e.tipo in EXTRACTORES and not e.obra and all(math.dist(e.sitio, p) > 18 for p in sitios):
                sitios.append(e.sitio)
        return sitios

    def fortificar(s, cercanos):
        sitios = s.enclaves()
        if not sitios or s.nueva or not s.activo or not s.cada('fortificar', 4): return False
        torres = [e for e in s.casas if e.tipo in s.torres and math.dist(e.sitio, s.base) >= 60]
        # Hasta tres torres exteriores, repartidas. La segunda espera al cuartel mediano.
        if len(torres) >= (3 if s.cuartel >= 2 else 1): return False
        def proteccion(p): return sum(math.dist(e.sitio, p) <= 16 for e in torres)
        objetivo = min(sitios, key=proteccion)
        if proteccion(objetivo) >= 2: return False
        tipo = min(s.torres)
        if torres and (s.reclutas < OLA_MINIMA or getattr(s, 'ahorra', False)): return False
        if not sabe(s.j, s.jugador, tipo) or not paga(s.j, s.jugador, tipo): return False
        x, y = objetivo
        lado = 1 if x < 256 else -1
        for dx, dy in ((8, 6), (8, -6), (0, 10), (0, -10), (-8, 6), (-8, -6), (12, 0), (-12, 0)):
            a, b = x + lado*dx, y + dy
            if any(math.dist((a,b), e.sitio) < 8 for e in torres): continue
            if not cabe(s.j, tipo, a, b): continue
            s.nueva = set(cercanos((a,b), 3))
            construir(s.j, s.jugador, list(s.nueva), tipo, a, b)
            s.visto['nueva'] = s.p.reloj
            s.dice(f'protejo la extracción de recursos en {objetivo} con una torre')
            return True
        return False
    def economia(s):
        if s.activo and len(s.gente) < min(12 + 3*len(s.hechos), 20 + 10*s.cuartel) and s.cola < 4 and s.cada('obrero', 1.5): obrero(s.j, s.id_global, s.objeto, s.creo, s.raza)      # el juego deja 20, y 10 mas por cada cuartel
        construyen = {i for i, u in s.gente.items() if u.trabajo in (17, 18)}; dentro = [u.empleo for u in s.gente.values()]
        libres = sorted((i for i, u in s.gente.items() if not u.empleo and i not in construyen), key=lambda i: s.gente[i].trabajo not in (1, 24, 26))
        def cercanos(sitio, n):
            """Los n obreros libres mas cercanos, que dejan de estar libres."""
            l = sorted(libres, key=lambda i: math.dist(s.gente[i].sitio, sitio))[:n]; [libres.remove(i) for i in l]; return l
        antes, s.pasmados = s.pasmados, {u.id for u in s.gente.values() if u.trabajo == 23}; obras = [c for c in s.casas if c.obra]; s.cuadrillas = {i: q for i, q in s.cuadrillas.items() if i in {c.id for c in obras}}
        vivo = s.heroe in s.p.unidades and s.p.unidades[s.heroe].x > 0
        for c in obras:                                                             # cada obra, con su cuadrilla
            if c.id not in s.cuadrillas: s.cuadrillas[c.id], s.nueva = s.nueva, set()
            if c.tipo in TORRES and not vivo:                                       # las torres esperan a que vuelva el avatar: si no, salen defectuosas
                for u in s.gente.values():
                    if u.empleo == c.id or u.id in construyen and (u.id in s.cuadrillas[c.id] or math.dist(u.sitio, c.sitio) < 8): s.recoger(u.id)
                continue
            if s.cuadrillas[c.id] & (construyen | {i for i, u in s.gente.items() if u.empleo == c.id}) or not libres or not s.cada(('obra', c.id), 3): continue
            s.cuadrillas[c.id] = set(q := cercanos(c.sitio, 4)); a_la_obra(s.j, s.jugador, q, c.id); s.intentos[c.id] = s.intentos.get(c.id, 0) + 1
            if s.intentos[c.id] == 3: o.mandar(s.j, 0xfad, struct.pack('<H', c.id)); s.dice('no llego a esa obra: la derribo')
        for c in sorted(s.casas, key=lambda c: OBREROS[c.tipo]):                    # los edificios sin su gente no trabajan: primero los que piden uno, como la forja
            falta = 0 if c.obra else OBREROS[c.tipo] - dentro.count(c.id)
            if falta > 0 and len(libres) >= (1 if falta == 1 else falta + 2) and s.cada(('puesto', c.id), 12): a_la_obra(s.j, s.jugador, cercanos(c.sitio, falta), c.id); break
        for u in s.gente.values():
            if u.trabajo == 1 or u.id in antes & s.pasmados: s.recoger(u.id)       # parado, o buscando arboles donde no los hay
        s.poblacion(); s.pedir_titan()
        if len(obras) + bool(s.nueva) > 1 or len(s.gente) < 3 or len(libres) < 3: return       # dos obras a la vez como mucho
        if vivo and s.fortificar(cercanos): return
        tengo = [c.tipo for c in s.casas]
        for k, (tipo, nombre, *junto) in enumerate(s.plan):                        # en orden: ahorra para lo primero que ya sabe hacer
            if tipo in s.torres:
                # Las defensas del yacimiento nunca sustituyen a las de casa ni al revés.
                if junto != ['frente']: continue
                hay = sum(c.tipo == tipo and math.dist(c.sitio, s.base) < 60 for c in s.casas)
                if hay + s.quitadas[tipo] > sum(p[0] == tipo and p[2:] == ('frente',) for p in s.plan[:k]): continue
            elif tengo.count(tipo) + s.quitadas[tipo] > [p[0] for p in s.plan[:k]].count(tipo): continue
            if tipo in TORRES and not vivo or junto and s.lejos(junto[0]) or s.p.reloj < s.visto.get(('otra', k), 0): continue
            if OBREROS[tipo] and sum(OBREROS[t] for t in tengo) + OBREROS[tipo] > 18 + 10*s.cuartel or not sabe(s.j, s.jugador, tipo): continue      # siempre un par de obreros fuera; con todo lo del plan hecho no hacen falta mas
            llega = paga(s.j, s.jugador, tipo)
            if not llega and (s.p.reloj - s.visto.setdefault(('espero', k), s.p.reloj)) % 360 > (330 if tipo in s.cuarteles else 240): continue      # si lleva 4 minutos sin juntar para eso, dos minutos a lo siguiente (por un cuartel espera casi siempre) y otra vez a ahorrar: sin volver, los elfos se quedaban sin cuartel mediano toda la partida
            solar = llega and next((p for p in s.solares(junto[0] if junto else None, tengo.count(tipo)) if cabe(s.j, tipo, *p)), None)
            if solar: s.veces[k] += 1; s.visto['otra', k] = s.p.reloj + 60*s.veces[k]; s.nueva = set(q := cercanos(solar, 4)); construir(s.j, s.jugador, q, tipo, *solar); s.dice(f'construyo {nombre}'); s.visto.pop(('espero', k), None); s.visto['nueva'] = s.p.reloj      # cada vez espera mas para volver a pedirlo: junto al centro mataban a los obreros una cuadrilla tras otra
            elif llega: s.quitadas[tipo] += 1; s.dice(f'no hay sitio para: {nombre}')      # sin esto se quedaria esperandolo toda la partida
            s.ahorra = {} if llega else COSTE.get(tipo, {}); return
        s.ahorra = {}
        if s.p.reloj - s.visto.get('reajuste', 0) > 45 and (q := s.reajustar(tengo)):
            tipo, junto = q; solar = paga(s.j, s.jugador, tipo) and next((p for p in s.solares(junto, tengo.count(tipo)) if cabe(s.j, tipo, *p)), None)
            if solar: s.visto['reajuste'] = s.visto['nueva'] = s.p.reloj; s.de_mas += 1; s.nueva = set(q := cercanos(solar, 4)); construir(s.j, s.jugador, q, tipo, *solar); s.dice(f"{next((p[1] for p in s.plan if p[0] == tipo), 'edificio')} de más: es lo que me frena")
            elif solar is None: s.visto['reajuste'] = s.p.reloj      # no cabe en ningun sitio: sin esto se buscaba entero cada turno, unas 250 preguntas al juego
    def reajustar(s, tengo):
        """Con el plan hecho, lo que frena al ejercito: comida si esta al tope, o el recurso que no llega. Devuelve (edificio, junto a que) para sacar mas. Si no quedan obreros, derriba antes algo que saque lo que sobra: salen vivos."""
        pide = collections.Counter()
        for _, _, coste, parte in s.tropas: pide.update({g: n * parte / 5 for g, n in coste.items()})      # lo que cuestan veinte soldados de los suyos
        if s.reclutas >= .85 * s.tope and s.nivel < (0, 4, 6, 9)[s.cuartel]: escaso = 5 if s.bienes.get(5, 0) < .7 * TOPES[s.nivel + 1][1] else None
        else: escaso = max((g for g in pide if g in s.saca and not s.lejos(g) and s.bienes.get(g, 0) < .4 * pide[g]), key=lambda g: pide[g] - s.bienes.get(g, 0), default=None)
        if not escaso or s.de_mas >= 6 or escaso == 5 and s.raza == 'elfo' and s.lejos(5): return
        tipo = s.saca[escaso]; doble = s.dobla.get(escaso)
        if doble and tipo in tengo and any(c.tipo == tipo and not any(q.tipo == doble and math.dist(q.sitio, c.sitio) < 18 for q in s.casas) for c in s.casas): return doble, ('a', tipo)      # duplicar cuesta un obrero; otro como el, cinco
        if sum(OBREROS[t] for t in tengo) + OBREROS[tipo] <= 18 + 10*s.cuartel: return tipo, escaso if escaso != 5 or s.raza == 'elfo' else None
        sobra = [g for g in s.saca if g not in (escaso, 5) and s.bienes.get(g, 0) > max(1500, 2 * pide[g]) and s.saca[g] in tengo]; g = max(sobra, key=lambda g: s.bienes[g], default=5)
        # la comida solo sirve para subir el tope: con el de 80, a los de la caza, la pesca y los cultivos se les da otra cosa
        casa = next((c for c in s.casas if (c.tipo == s.saca[g] if sobra else s.nivel >= 9 and c.tipo in COMIDA | PESCA and OBREROS[c.tipo] > 1)), None)
        if casa: s.quitadas[casa.tipo] += 1; s.visto['reajuste'] = s.p.reloj - 40; o.mandar(s.j, 0xfad, struct.pack('<H', casa.id)); s.dice(f'me sobra {NOMBRE[g]}: quito un edificio y pongo a esos obreros en {NOMBRE[escaso]}')
    def poblacion(s):
        """Sube el limite de tropa pagando comida, hasta donde deja el cuartel: con el pequeño 30 soldados, con el mediano 50 y con el grande 80 (lo mismo que deja el boton a una persona)."""
        if s.nueva and s.p.reloj - s.visto.get('nueva', 0) > 45: s.nueva = set()    # la obra no llego a empezar
        if s.nivel < (0, 4, 6, 9)[s.cuartel] and s.bienes.get(5, 0) >= TOPES[s.nivel + 1][1] and s.cada('poblacion', 3): o.mandar(s.j, 0xff3, struct.pack('<HBB', s.jugador, s.hueco, s.nivel + 1)); s.dice(f'ya puedo tener {TOPES[s.nivel + 1][0]} soldados')
    def pedir_titan(s):
        """Uno por partida, y solo al final: cuando ya puede tener 50 soldados y pasados 35 minutos (adelantado por el autor el 29-12-2026). Lo saca el cuartel grande y tarda un par de minutos."""
        mejora, coste = s.titan; casa = next((c for c in s.casas if c.tipo == s.cuarteles[2] and not c.obra), None)
        if casa and s.nivel >= 6 and s.p.reloj > 35*60 and 'titan' not in s.visto and all(s.bienes.get(g, 0) >= n for g, n in coste.items()): s.visto['titan'] = 1; o.mandar(s.j, 0xfa6, struct.pack('<3H', s.jugador, casa.id, mejora)); s.dice('despierto a mi titán')

    # --- guerra
    def mejorar(s):
        """Solo las mejoras de la tropa que usa (decidido por el autor): cuando lo gastado en esa tropa, o lo que va a gastar para el reparto con el tope de ahora, llega a lo que cuesta la mejora. Primero la que mas compensa.
        Solo salen mejorados los que se piden despues. Devuelve lo que falta para las que tocan, para ir guardandolo."""
        ahorro, valor = set(), {}
        for m, tropas in MEJORA_DE.items() if s.cuartel > 1 else ():
            edificio, coste = MEJORAS[m]; casa = next((c for c in s.casas if c.tipo == edificio and not c.obra), None)
            if casa and ('mejora', m) not in s.visto: valor[m] = sum(max(s.sacadas[u], parte * s.tope / 100) * sum(c.values()) for u, _, c, parte in s.tropas if u in tropas and s.lista_ya.get(u)) / sum(coste.values()), casa.id, coste
        for m, (vale, casa, coste) in sorted(valor.items(), key=lambda q: -q[1][0]):
            if vale < 1 or ahorro & coste.keys(): continue
            falta = {g for g, n in coste.items() if s.bienes.get(g, 0) < n}
            if falta: ahorro |= falta if s.reclutas >= min(20, .5 * s.tope) else set(); continue      # con 20 soldados ya se puede defender. Mientras se junta para esta, otra que se pague con otros recursos
            s.visto['mejora', m] = 1; o.mandar(s.j, 0xfa6, struct.pack('<3H', s.jugador, casa, m)); s.dice('mejoro a mis ' + ' y '.join(n for u, n, *_ in s.tropas if u in MEJORA_DE[m])); return ahorro | set(coste)      # hasta la siguiente mirada, ese dinero ya no esta
        return ahorro
    def que_toca(s):
        """Las tropas que ya puede sacar, primero la que mas falta para el reparto de su raza."""
        ya = [t for t in s.tropas if s.lista_ya.get(t[0])]; flojas = [t for t in ya if not t[3]]; s.supo |= {t[0] for t in ya}
        resto = max(0, 50 - sum(t[3] for t in s.tropas if t[0] in (s.supo if s.reclutas >= OLA_MINIMA else {q[0] for q in ya}))) / max(1, len(flojas))      # si la forja se queda un rato sin herrero, se espera en vez de llenar el ejercito de flojos
        peso = {t[0]: t[3] or resto for t in ya if t[3] or resto}; cabe = lambda t: t[0] in peso and (not 0 < t[3] < 10 or s.cuenta[t[0]] < 1 + 1.5 * s.tope * peso[t[0]] / sum(peso.values()))      # los de apoyo (menos de 10), con un maximo: si falta un recurso se saca lo que se pueda, pero sin llenar el ejercito de curanderos
        orden = sorted(filter(cabe, ya), key=lambda t: (s.cuenta[t[0]] + .5) / peso[t[0]])
        if s.pedido is not None:
            orden = [t for t in ya if t[0] == s.pedido] + [t for t in orden if t[0] != s.pedido]
        return [t[:3] for t in orden]
    def vigilar(s):
        """Reservar soldados normales. Nunca descontar dos veces un guardia ni partir una ola en marcha."""
        sitios = s.enclaves()
        enemigos = [m for m in s.p.unidades.values() if m.dueno in s.enemigos and m.x]
        if not sitios or any(math.dist(m.sitio, s.base) < 40 for m in enemigos):
            s.guardias.clear()
            return
        sitios.sort(key=lambda p: not any(math.dist(m.sitio, p) <= 22 for m in enemigos))
        total = len(s.tropa)
        cupo = min(6, total//6, max(0, total-max(OLA_MINIMA, s.grupo, math.ceil(s.falta))))
        if 6 <= total < OLA_MINIMA and s.fase == 'casa': cupo = 1
        if not cupo:
            s.guardias.clear()
            return
        regulares = {t[0] for t in s.tropas}
        candidatos = {i: u for i,u in s.tropa.items() if u.tipo and DE_BASE.get(u.tipo, u.tipo) in regulares
                      and (s.fase == 'casa' or i not in s.ola)}
        puestos = sitios[:]
        if cupo >= 3:
            if 'vigia' not in s.visto:
                s.visto['vigia'] = suelo_libre(s.base[0] + (80 if s.base[0]<256 else -80), s.base[1])
            puestos.insert(1, s.visto['vigia'])
        while len(puestos) < cupo: puestos.extend(sitios)
        antes, s.guardias = s.guardias, {}
        for sitio in puestos[:cupo]:
            if not candidatos: break
            i = min(candidatos, key=lambda k: (antes.get(k) != sitio, math.dist(candidatos[k].sitio, sitio)))
            u = candidatos.pop(i)
            s.guardias[i] = sitio
            del s.tropa[i]
            if antes.get(i) == sitio and not s.cada(('guardia recurso', i), 3): continue
            intruso = min((m for m in enemigos if math.dist(m.sitio, sitio) <= 18),
                          key=lambda m: math.dist(m.sitio, sitio), default=None)
            if intruso: atacar(s.j, s.jugador, [i], 1, intruso.id)
            elif math.dist(u.sitio, sitio) > 8: andar(s.j, s.jugador, [i], *sitio)

    def guerra(s):
        ahorro = s.mejorar()                                                        # lo que se esta juntando para algo mejor no se malgasta en otra cosa
        if s.cuartel == 3 and s.nivel >= 6 and 'titan' not in s.visto and s.reclutas >= s.grupo: ahorro |= {g for g, n in s.titan[1].items() if s.bienes.get(g, 0) < n + 100}      # llegado el momento, primero el titan
        for t in s.tropas:
            if s.activo and s.cada(('sabe', t[0]), 10): s.lista_ya[t[0]] = sabe_tropa(s.j, s.jugador, s.creo, t[0])
        guardar = getattr(s, 'ahorra', {}) if s.reclutas >= max(4 + s.p.reloj // 150, (.5 if s.cuartel < 2 else .6) * s.tope * (s.p.reloj > 900)) else {}       # lo que cuesta el edificio que toca: con 400 fijos, los orcos no juntaban nunca los 450 de madera del cuartel grande. Primero crecer, pero sin quedarse sin ejercito: los elfos lo pagan todo con madera, y guardandola caian siempre los primeros
        for unidad, nombre, coste in s.que_toca() if s.activo and s.reclutas < s.tope and s.cola < 4 else ():
            if ahorro & coste.keys(): continue
            falta = {g for g, n in coste.items() if s.bienes.get(g, 0) < n + guardar.get(g, 0)}      # los edificios solo gastan madera y piedra: lo demas no se guarda para ellos
            if falta: ahorro |= falta if s.reclutas >= .6 * s.tope else set(); continue      # con un ejercito decente se espera a juntar para la que toca; con menos, la que se pueda pagar
            if s.cada('tropa', 1):
                tropa(s.j, s.id_global, s.objeto, s.creo, unidad, s.raza)
                s.sacadas[unidad] += 1
                if unidad == s.pedido: s.pedido = None
                s.dice(f'saco un {nombre}')
            break
        # Como los clanes de la campaña: punto de reunion, ola de ataque cuando hay grupo, y vuelta a casa si va mal. Aqui los dos aliados salen juntos.
        heroe = s.p.unidades.get(s.heroe); ejercito = dict(s.tropa); poder = lambda l: sum(u.poder for u in l if u.guerrero)
        if heroe and heroe.x:
            s.vida_max = max(s.vida_max, heroe.vida); s.herido = heroe.vida < s.vida_max * (.7 if s.herido else .3)
            if s.herido:
                if s.cada('curar', 4): andar(s.j, s.jugador, [s.heroe], *s.salida)      # malherido: a casa, que alli se cura
            elif not (s.recuperar(heroe) or s.fase == 'casa' and not s.listo_centro() and s.a_por_cofres(heroe)): ejercito[s.heroe] = heroe
        malas = [u for u in s.p.unidades.values() if u.x and u.dueno in s.enemigos]
        s.magia(malas)
        s.heroes()
        if s.fase in ('marcha', 'asalto') and s.blanco not in s.p.bases:
            s.fase, s.objetivo = 'casa', None
        guia = s.p.unidades.get(s.p.heroes.get(s.capitan))
        if s.refuerzos and guia and guia.x and s.tropa and not any(math.dist(m.sitio, s.base) < 40 for m in malas):
            s.fase = 'escolta'
            s.mio = s.firme = poder(ejercito.values())
            cerca = [m for m in malas if math.dist(m.sitio, guia.sitio) <= 14]
            if cerca: s.lanzar(ejercito, 1, min(cerca, key=lambda m: math.dist(guia.sitio, m.sitio)), 'apoyo a mi aliado contra')
            elif s.cada('escoltar', 2): andar(s.j, s.jugador, list(ejercito), *guia.sitio)
            return
        if s.fase == 'escolta': s.fase, s.objetivo = 'casa', None
        s.mio = poder(ejercito.values())
        s.firme = s.mio - (heroe.poder / 2 if s.heroe in ejercito else 0)
        if s.fase != 'casa':                                                        # la ola va por un lado; los nuevos guardan la base hasta ser otro grupo
            nuevos = {k: u for k, u in s.tropa.items() if k not in s.ola}
            if len(nuevos) >= s.grupo: s.ola |= set(nuevos)
            elif nuevos:
                intrusos = [m for m in malas if math.dist(m.sitio, s.base) < 45]
                if s.cada('guardia', 4):
                    sitio, dueno, _ = s.alarma(); atacan = [m for m in malas if sitio and dueno == s.jugador and m.guerrero and math.dist(m.sitio, sitio) < 22]
                    if intrusos: atacar(s.j, s.jugador, list(nuevos), 1, min(intrusos, key=lambda m: math.dist(m.sitio, s.base)).id)
                    elif atacan and poder(atacan) < 1.35 * poder(nuevos.values()): atacar(s.j, s.jugador, list(nuevos), 1, min(atacan, key=lambda m: math.dist(m.sitio, sitio)).id)
                    else: andar(s.j, s.jugador, list(nuevos), *map(round, s.punto))
            ejercito = {k: u for k, u in ejercito.items() if k in s.ola or k == s.heroe}; s.mio = poder(ejercito.values())
        if not ejercito: s.fase = 'casa'; return
        centro = tuple(sum(u.sitio[k] for u in ejercito.values()) / len(ejercito) for k in (0, 1)); cerca_de = lambda p, r: [m for m in malas if math.dist(m.sitio, p) < r]
        aliados = [c for c in s.equipo_cpu if c.jugador and (c.tropa or c.p.puestos.get(c.jugador))]
        invasion = lambda c: poder(m for m in malas if m.dueno and math.dist(m.sitio, c.base) < 130)      # solo si lo han visto nuestros exploradores
        peligro = next((c for c in sorted(aliados, key=lambda c: c is not s) if invasion(c) > .4 * s.mio), None)      # nadie sale mientras un ejercito rival venga a por mi base o a por la de mi aliado
        if peligro and s.fase in ('altar', 'jefe'): s.fase = 'casa'; s.objetivo = None; s.dice('dejo la excursión: ' + ('vienen a por mí' if peligro is s else 'atacan a mi aliado'))
        if peligro and s.fase in ('marcha', 'asalto') and (s.fase == 'marcha' and (peligro is s or invasion(peligro) > peligro.mio) or peligro is s and not any(q.piedra for q in s.p.puestos.get(s.blanco, ()))):
            s.fase = 'casa'; s.objetivo = None; s.dice('dejo el ataque: ' + ('vienen a por mi base' if peligro is s else 'atacan a mi aliado'))      # si cae la base se pierde todo el ejercito, este donde este. Solo se sigue si al rival le queda un golpe
        if s.fase != 'casa' and s.defender(ejercito, malas, poder, centro): return
        if s.fase == 'casa':
            for c in sorted(aliados, key=lambda c: c is not s):                     # defender lo primero: mi base y, si no, la del aliado
                intrusos = cerca_de(c.base, 45)
                if intrusos: s.lanzar(ejercito, 1, min(intrusos, key=lambda m: math.dist(m.sitio, c.base)), 'defiendo de' if c is s else 'ayudo a mi aliado contra'); return
            if s.defender(ejercito, malas, poder, centro): return
            for sitio in s.enclaves():
                ataque = [m for m in cerca_de(sitio, 20) if m.dueno and m.guerrero]
                if ataque and .8 * poder(ataque) < s.mio and len(s.tropa) >= 3:
                    s.lanzar(ejercito, 1, min(ataque, key=lambda m: math.dist(m.sitio, sitio)), 'defiendo el yacimiento de')
                    return
            mio = next((p for i, p in s.p.altares.items() if s.dueno_altar(i) == s.jugador), None); intrusos = [m for m in malas if m.dueno and mio and math.dist(m.sitio, mio) < 20]
            if intrusos and s.mio > .8 * poder(intrusos): s.lanzar(ejercito, 1, min(intrusos, key=lambda m: math.dist(m.sitio, mio)), 'defiendo mi monumento de héroe de'); return
            s.ir(ejercito.values(), (peligro or s).punto, 12)
            if not peligro and len(s.tropa) >= s.grupo and s.p.reloj > s.visto.get('tregua', 0):
                if s.heroe in ejercito and s.al_medio(aliados, malas, poder): return
                if not s.a_por_el_jefe(aliados): s.salir(aliados, malas, poder)
            return
        local = [m for m in cerca_de(centro, 24) if m.guerrero]; juntos = sum(c.mio for c in aliados if c.fase == s.fase and c.blanco == s.blanco)
        excursion = s.fase in ('altar', 'jefe')
        if len(ejercito) < 3 or poder(local) > 1.35 * juntos or excursion and len(ejercito) < .5 * len(s.ola) and poder(local) > .8 * juntos:
            if excursion: s.falta = min(.9 * s.tope, 1.5 * len(s.ola))                # ha salido mal: la proxima, con la mitad mas de gente
            s.fase = 'casa'; s.objetivo = None; s.visto['tregua'] = s.p.reloj + 150; s.dice('me retiro a casa'); s.ir(ejercito.values(), s.punto); return
        if s.fase == 'altar': s.en_el_medio(ejercito, malas, centro); return
        if s.fase == 'jefe': s.con_el_jefe(ejercito, malas, centro); return
        if s.escala and s.atacar_recurso(ejercito, centro, local, poder): return
        # La base inicial es pública. Perder de vista al rival no significa haberlo derrotado.
        base, piedra = s.p.bases[s.blanco]
        puestos = sorted(s.p.puestos.get(s.blanco, ()), key=lambda q: (q.altar, q.piedra))
        suyos = [m for m in malas if m.dueno == s.blanco and math.dist(m.sitio, base) < 60]
        meta = base if not s.p.vision.ve(base) else piedra
        if not puestos and not suyos and s.p.vision.ve(base) and s.p.vision.ve(piedra):
            s.fase, s.objetivo = 'casa', None
            s.dice('no encuentro más objetivos en esta base')
            return
        if s.fase == 'marcha':
            if 'espera' not in s.visto:
                distancia = max(1, math.dist(centro, base))
                s.visto['espera'] = suelo_libre(*(base[k] + (centro[k]-base[k])*min(1, 58/distancia) for k in (0, 1)))
            espera = s.visto['espera']
            if poder(local) > .15 * s.mio: s.lanzar(ejercito, 1, min(local, key=lambda m: math.dist(m.sitio, centro)), 'me cruzo con'); return
            llegados = sum(math.dist(u.sitio, meta) < 78 for u in ejercito.values()); lejos = math.dist(centro, meta)
            delante = [u for u in ejercito.values() if math.dist(u.sitio, meta) < lejos - 12]; sueltos = [u for u in ejercito.values() if math.dist(u.sitio, centro) > 30]
            if sueltos and delante and lejos > 85:                                  # van estirados: los de delante esperan a los demas
                if s.cada('esperar', 3): andar(s.j, s.jugador, [u.id for u in delante], *suelo_libre(*centro))
                s.ir([u for u in ejercito.values() if u not in delante], espera, 14)
            else: s.ir(ejercito.values(), espera, 14)
            if llegados >= .7 * len(ejercito): s.visto.setdefault('llegue', s.p.reloj)
            otros = [c for c in aliados if c.fase == 'marcha' and c.blanco == s.blanco and c is not s and 'llegue' not in c.visto]
            if 'llegue' in s.visto and (not otros or s.p.reloj - s.visto['llegue'] > 60) or s.p.reloj - s.desde > 600: s.fase = 'asalto'; s.dice(f'asalto la base del jugador {s.blanco} con {len(ejercito)}')
            return
        if poder(local) > .35 * s.mio: s.lanzar(ejercito, 1, min(local, key=lambda m: math.dist(m.sitio, centro)), 'lucho contra')
        elif puestos: s.lanzar(ejercito, 3, puestos[0], 'ataco la piedra' if puestos[0].piedra else 'ataco el monumento de héroe' if puestos[0].altar else 'ataco el monumento')      # sin monumento no hay tropa; sin piedra no vuelve el avatar
        elif suyos: s.lanzar(ejercito, 1, min(suyos, key=lambda m: math.dist(m.sitio, centro)), 'remato')
        else: s.ir(ejercito.values(), meta, 4)
    def atacar_recurso(s, ejercito, centro, local, poder):
        sitio = s.escala
        if s.explorando:
            vistos = [p for p, (n, _) in s.p.explotaciones.items() if n == s.blanco and math.dist(p, sitio) <= 24]
            if vistos:
                s.explorando = False
                s.escala = sitio = min(vistos, key=lambda p: math.dist(centro, p))
        blanco = next((e for e in s.p.edificios if e.sitio == sitio and e.tipo in EXTRACTORES and e.dueno == s.blanco), None)
        descartar = s.p.vision.ve(sitio) if s.explorando else sitio not in s.p.explotaciones
        if s.p.reloj - s.desde > 180 or (not blanco and descartar):
            s.escala, s.objetivo = None, None
            s.visto['incursion', sitio] = s.p.reloj
            return False
        if poder(local) > .25 * s.mio:
            s.lanzar(ejercito, 1, min(local, key=lambda m: math.dist(m.sitio, centro)), 'rechazo a')
        elif blanco:
            s.lanzar(ejercito, 2, blanco, 'interrumpo el suministro de')
        else:
            s.ir(ejercito.values(), sitio, 5)
        return True

    def reconocer_veta(s, base):
        """Punto de paso del mapa público. No supone que el enemigo haya construido allí."""
        cercanas = [v[1:] for g in VALIOSOS for v in s.vetas[g] if math.dist(v[1:], base) < 155]
        if not cercanas: return None
        sitio = min(cercanas, key=lambda p: math.dist(p, base))
        if s.p.vision.ve(sitio) or s.p.reloj - s.visto.get(('incursion', sitio), -300) <= 240: return None
        if math.dist(s.base, sitio) + math.dist(sitio, base) <= math.dist(s.base, base) + 70: return sitio

    def salir(s, aliados, malas, poder):
        """Elige entre salidas conocidas según las defensas observadas. Si falta visión, explora."""
        if len(s.tropa) < OLA_MINIMA or s.p.reloj < SIN_ATAQUES: return
        if s.p.hay_campamentos and s.p.reloj < CENTRO_ANTES and not any(s.dueno_altar(i) in s.p.aliados for i in s.p.altares): return      # primero el centro: se junta ejercito para el
        s.visto.setdefault('listo', s.p.reloj)
        listos = [c for c in aliados if c.fase == 'casa' and not c.refuerzos and len(c.tropa) >= max(OLA_MINIMA, c.grupo)
                  and s.p.reloj >= c.visto.get('tregua', 0) and (c is s or not c.listo_centro())]
        fuera = [c for c in aliados if c.fase in ('marcha', 'asalto')]

        if len(listos) + len(fuera) < sum(not c.refuerzos for c in aliados) and s.p.reloj - s.visto['listo'] < 90: return
        vivos = [n for n in s.p.bases if n not in s.p.revisadas or s.p.puestos.get(n)
                 or any(m.dueno == n for m in malas) or s.p.reloj - s.p.revisadas[n] >= 180]
        if not vivos: return
        fuerzas = {n: s.p.estimar(s.p.bases[n][0], poder(m for m in malas if m.dueno == n and math.dist(m.sitio, s.p.bases[n][0]) < 65), 12 * 216) for n in vivos}
        defensa = lambda n: fuerzas[n] + .4 * sum(fuerzas[k] for k in vivos if k != n)
        n = fuera[0].blanco if fuera and fuera[0].blanco in vivos else min(
            vivos, key=lambda n: (s.p.revisadas.get(n, -1), defensa(n), math.dist(s.base, s.p.bases[n][0])))
        suma = sum(c.mio for c in listos + fuera)
        llenos = sum(len(c.tropa) for c in listos) >= sum(c.tope for c in listos)      # con la tropa al tope se arriesga algo mas, pero no una locura
        if suma < (.7 if llenos else 1.2) * defensa(n):
            if s.cada('dudar', 30): s.dice(f'aun no: somos {suma:.0f} y el jugador {n} tiene {defensa(n):.0f}')
            return
        for c in listos:
            base = s.p.bases[n][0]
            opciones = [p for p, (dueno, _) in s.p.explotaciones.items() if dueno == n
                        and s.p.reloj - c.visto.get(('incursion', p), -300) > 240
                        and math.dist(c.base, p) + math.dist(p, base) < math.dist(c.base, base) + 70]
            c.explorando = not opciones
            c.escala = min(opciones, key=lambda p: math.dist(c.base, p)) if opciones else c.reconocer_veta(base)
            c.fase, c.blanco, c.desde, c.objetivo, c.ola = 'marcha', n, s.p.reloj, None, set(c.tropa); [c.visto.pop(k, None) for k in ('espera', 'llegue', 'listo')]; c.dice(f'salgo a por el jugador {n} con {len(c.tropa)}')
    def guarida(s):
        return (511 - GUARIDA[0] if s.base[0] > 256 else GUARIDA[0], GUARIDA[1])
    def a_por_el_jefe(s, aliados):
        # El mapa permite recordar la guarida, nunca la vida del jefe oculto.
        if not s.p.hay_campamentos or s.p.jefe_vencido or any(c.fase == 'jefe' for c in aliados): return False
        h = s.p.unidades.get(s.heroe)
        if not h or not h.x or s.herido or len(s.tropa) < s.falta or s.mio < .75 * 2000 * (41/15)**2: return False
        s.visto.pop('juntos', None)
        s.fase, s.blanco, s.desde, s.objetivo, s.ola = 'jefe', s.guarida(), s.p.reloj, None, set(s.tropa)
        s.dice(f'salgo a explorar la guarida con {len(s.tropa)}')
        return True
    def con_el_jefe(s, ejercito, malas, centro):
        puerta = (120 if s.base[0] < 256 else 391, 255)
        u = next((m for m in malas if not m.dueno and m.tipo in JEFES and math.dist(m.sitio, s.guarida()) < 36), None)
        if not u and s.p.vision.ve(s.guarida()) and math.dist(centro, s.guarida()) < 10:
            s.p.jefe_vencido = True
        if s.p.jefe_vencido or s.p.reloj - s.desde > 500:
            s.fase, s.objetivo = 'casa', None
            return
        cruzan = [m for m in malas if m is not u and math.dist(m.sitio, centro) < 16]
        if cruzan: s.lanzar(ejercito, 1, min(cruzan, key=lambda m: math.dist(m.sitio, centro)), 'me cruzo con'); return
        if 'juntos' not in s.visto:                                                 # se juntan a la entrada del desfiladero, que dentro no caben todos a la vez
            if s.p.reloj - s.desde > 150 or sum(math.dist(q.sitio, puerta) < 14 for q in ejercito.values()) >= .7 * len(ejercito): s.visto['juntos'] = 1
            else: s.ir(ejercito.values(), puerta, 8); return
        if u: s.lanzar(ejercito, 1, u, 'voy a por')
        else: s.ir(ejercito.values(), s.guarida(), 4)
    # --- monumentos de heroe, heroes y hechizos
    def dueno_altar(s, id): return next((n for n, l in s.p.puestos.items() if any(q.id == id for q in l)), None)
    def listo_centro(s):
        return (len(s.tropa) >= max(OLA_MINIMA, s.grupo, s.falta)
                and s.p.reloj > s.visto.get('tregua', 0)
                and not any(s.dueno_altar(i) == s.jugador for i in s.p.altares)
                and any(s.dueno_altar(i) not in s.p.aliados for i in s.p.altares))
    def al_medio(s, aliados, malas, poder):
        """Antes que atacar, un monumento de heroe para mi: da cinco heroes, asi que el centro es lo mas importante. Vale uno libre o uno de un rival, si podemos con quien lo guarda. True si salimos."""
        if not s.listo_centro(): return False
        amigos = [c for c in aliados if c is not s]
        ocupados = {c.altar for c in amigos if c.fase == 'altar'}
        libres = [(i in ocupados, s.dueno_altar(i) is not None, math.dist(p, s.base), i, p)
                  for i, p in s.p.altares.items() if s.dueno_altar(i) not in s.p.aliados]
        for _, _, _, i, p in sorted(libres):
            guardia = poder(m for m in malas if math.dist(m.sitio, p) < 26); torres = sum(e.dueno == 0 and e.tipo in TORRES_DEL_CENTRO and math.dist(e.sitio, p) < 24 for e in s.p.edificios)
            apoyo = [c for c in amigos if c.fase == 'altar' and c.altar == i]
            # Sin verlo, lo que suele haber a esa hora: el centro esta lleno (campamentos.GUARNICION) y no se puede ir con cuatro gatos.
            hace_falta = s.p.estimar(p, guardia + 500 * torres, fuerza_del_centro(s.p.reloj) if s.p.hay_campamentos else 0, 900)
            con = []
            if s.firme + sum(c.firme for c in apoyo) < hace_falta or len(s.tropa) < 3 * torres:
                con = [c for c in amigos if c.fase == 'casa' and len(c.tropa) >= max(OLA_MINIMA, c.grupo, c.falta)
                       and c.heroe in s.p.unidades and not c.herido and s.p.reloj > c.visto.get('tregua', 0)]
            if len(s.tropa) + sum(len(c.tropa) for c in apoyo + con) < 3 * torres: continue
            lleno = all(len(c.tropa) >= .85 * c.tope for c in [s] + con)                # con el ejercito al tope no gana nada esperando: dificil, no imposible (el autor)
            if s.firme + sum(c.firme for c in apoyo + con) < hace_falta * (.8 if lleno else 1): continue
            for c in [s] + con: c.visto.pop('juntos', None); c.fase, c.altar, c.blanco, c.desde, c.objetivo, c.ola = 'altar', i, i, s.p.reloj, None, set(c.tropa); c.dice(f'salgo a por un monumento de héroe con {len(c.tropa)}' + (' y mi aliado' if con else '') + f' ({s.firme:.0f} contra {hace_falta:.0f})')
            return True
        if s.cada('dudar altar', 40) and libres: s.dice('los guardianes del centro aún son más fuertes que yo')
        return False
    def alarma(s):
        """Donde estan pegando a los nuestros: (sitio, de que jugador, si es en su base), o None. Avisa el edificio que pierde vida o el obrero al que atacan, aunque no se vea quien es. Primero mi base, luego lo mio de fuera, luego la base del aliado y lo suyo."""
        en_base = lambda n, p: any(not q.altar and math.dist(q.sitio, p) < 45 for q in s.p.puestos.get(n, ()))
        heridos = [c for c in s.p.edificios if s.p.reloj - s.p.golpe_casa.get(c.id, -99) < 12] + [u for u in s.p.unidades.values() if not u.guerrero and u.x and s.p.reloj - s.p.golpe.get(u.id, -99) < 6]
        return min(((c.dueno != s.jugador, not (b := en_base(c.dueno, c.sitio)), c.id, c.sitio, c.dueno, b) for c in heridos if c.dueno in s.p.aliados), default=(None,)*6)[3:]
    def defender(s, ejercito, malas, poder, centro):
        """Si atacan nuestra base o cualquiera de nuestras estructuras, se va a defenderla (decidido por el autor, para las cuatro razas). True si ya hay algo que hacer. Lo que esta fuera de la base solo si se puede ganar; la base, siempre."""
        if s.mio >= s.pico[1] or s.p.reloj - s.pico[0] > 300: s.pico = s.p.reloj, s.mio
        sitio, dueno, en_base = s.alarma()
        if not sitio: return False
        atacan = [m for m in malas if math.dist(m.sitio, sitio) < 22 and m.guerrero]; fuerza = poder(atacan); mia = dueno == s.jugador; suyo = next((c for c in s.equipo_cpu if c.jugador == dueno), None)
        if (fuerza > .9 * s.mio or s.mio < .75 * s.pico[1]) and not en_base or not mia and not en_base and suyo and fuerza < .7 * suyo.mio: return False      # no podemos, ya hemos perdido a la cuarta parte defendiendo (a rehacerse en casa: los elfos oscuros bajaban de 20 a 0 yendo de pocos en pocos), o el aliado se basta
        if s.fase != 'casa':
            en_casa = poder(u for u in s.p.unidades.values() if u.dueno == s.jugador and u.guerrero and u.id not in ejercito and math.dist(u.sitio, s.base) < 60)
            if mia and en_base and fuerza > en_casa and not (s.fase == 'asalto' and len(s.p.puestos.get(s.blanco, ())) == 1): s.fase = 'casa'; s.dice('vuelvo: están atacando mi base')
            elif math.dist(centro, sitio) > 70: return False                       # la ola sigue: van los que se quedaron en casa y los vigias
        if atacan: s.lanzar(ejercito, 1, min(atacan, key=lambda m: math.dist(m.sitio, sitio)), 'defiendo mi edificio de' if mia else 'defiendo a mi aliado de')
        else: s.ir(ejercito.values(), sitio, 6)
        return True
    def responder(s):
        """Al que le pegan yendo de camino se para y pelea, y los que van con el le ayudan (decidido por el autor): si sigue andando, llega muerto o casi. Solo siguen los que tienen delante mucho mas de lo que pueden entre todos, y el avatar malherido, que va a curarse."""
        mios = [u for u in s.p.unidades.values() if u.dueno == s.jugador and u.guerrero and u.x and not (u.id == s.heroe and s.herido)]
        malas = [m for m in s.p.unidades.values() if m.dueno in s.enemigos and m.x and m.guerrero]; ya = set()
        for u in mios:
            if u.trabajo not in (ANDA, VA_A_POR) or u.id in ya or s.p.reloj - s.p.golpe.get(u.id, -99) > 4: continue
            cerca = [m for m in malas if math.dist(m.sitio, u.sitio) <= 15]; grupo = [q for q in mios if math.dist(q.sitio, u.sitio) <= 10]
            if not cerca or sum(m.poder for m in cerca) > 1.35 * sum(q.poder for q in grupo): continue
            quien = min(cerca, key=lambda m: math.dist(m.sitio, u.sitio))
            if u.trabajo == VA_A_POR and s.objetivo == (1, quien.id): continue        # ya iba a por ese
            van = [q.id for q in grupo if q.trabajo in (1, ANDA, PARADO) and q.id not in ya] if u.trabajo == ANDA else [u.id]      # si estan atacando otra cosa, solo se vuelve al que le pegan
            ya |= set(van)
            if s.cada(('responder', u.id), 1):
                atacar(s.j, s.jugador, van, 1, quien.id)
                if s.cada('digo que respondo', 15): s.dice(f'me atacan de camino: me paro a pelear con {len(van)}')
    def en_el_medio(s, ejercito, malas, centro):
        sitio, heroe = s.p.altares[s.altar], ejercito.get(s.heroe); otro = s.dueno_altar(s.altar)
        nuestro = otro in s.p.aliados
        if nuestro or not heroe or s.p.reloj - s.desde > 900: s.fase = 'casa'; s.objetivo = None; s.dice('vuelvo a casa' + (': el monumento de héroe ya es nuestro' if nuestro else '')); return
        local = [m for m in malas if math.dist(m.sitio, centro) < 24 or math.dist(m.sitio, sitio) < 20 and math.dist(centro, sitio) < 40]
        if 'juntos' not in s.visto:                                                 # primero se juntan fuera del alcance de las torres: el avatar corre mas y llegaria solo
            if ('reunion', s.altar) not in s.visto:
                s.visto['reunion', s.altar] = suelo_libre(*(sitio[k] + (s.base[k] - sitio[k]) * 42 / math.dist(s.base, sitio) for k in (0, 1)))
            espera = s.visto['reunion', s.altar]
            if s.p.reloj - s.desde > 150 or sum(math.dist(u.sitio, espera) < 16 for u in ejercito.values()) >= .7 * len(ejercito): s.visto['juntos'] = 1
            cerca = [m for m in malas if math.dist(m.sitio, centro) < 16]
            if cerca: s.lanzar(ejercito, 1, min(cerca, key=lambda m: math.dist(m.sitio, centro)), 'me cruzo con')
            else: s.ir(ejercito.values(), espera, 10)
            return
        if local: s.lanzar(ejercito, 1, min(local, key=lambda m: math.dist(m.sitio, centro)), 'limpio el centro de')
        elif torres := [e for e in s.p.edificios if e.dueno == 0 and math.dist(e.sitio, sitio) < 22]:                                           # primero lo que dispara y lo que saca tropa; el avatar, detras de los suyos
            s.lanzar({k: u for k, u in ejercito.items() if k != s.heroe}, 2, min(torres, key=lambda e: math.dist(e.sitio, centro)), 'derribo')
            if math.dist(heroe.sitio, centro) > 6 and s.cada('detras', 2): andar(s.j, s.jugador, [s.heroe], *suelo_libre(*centro))
        elif otro: s.lanzar(ejercito, 3, next(q for q in s.p.puestos[otro] if q.id == s.altar), 'quito el monumento de héroe')      # es de un rival: primero se derriba
        elif math.dist(heroe.sitio, sitio) <= 6 and s.p.vision.ve(sitio):
            if s.cada('altar', 2): tomar_altar(s.j, s.jugador, s.altar); s.dice('intento tomar el monumento de héroe')
        else:
            # La escolta puede parar a distancia. El avatar debe llegar a la zona de captura por sí mismo.
            x, y = sitio
            lado = 1 if s.base[0] > x else -1
            s.ir((u for u in ejercito.values() if u.id != s.heroe), (x + 5*lado, y), 5)
            if s.cada('acercar altar', 2):
                andar(s.j, s.jugador, [s.heroe], x + 3*lado, y + (2 if s.base[1] > y else -2))
    def heroes(s):
        """Con un monumento de heroe propio, llama a los que falten; el que cae tarda en volver."""
        mio = next((i for i in s.p.altares if s.dueno_altar(i) == s.jugador), None)
        if mio is None: return
        for k, (h, _, _) in enumerate(A.HEROES_DE[s.raza]):
            if k not in s.niveles and s.p.reloj > s.listo.get(('heroe', k), 0): s.listo['heroe', k] = s.p.reloj + 120; invocar(s.j, s.jugador, s.id_global, mio, s.raza, k); s.dice(f'llamo a {h.nombre}'); return
    def magia(s, malas):
        """El avatar y los heroes lanzan el primer hechizo util que tengan listo: curar, invocar, atacar o debilitar."""
        r = s.p.reloj; mios = [u for u in s.p.unidades.values() if u.dueno == s.jugador and u.x and u.guerrero]
        for u in mios: s.maximo[u.id] = max(s.maximo.get(u.id, 0), u.vida)
        for u in mios:
            if u.tipo or s.listo.get(u.id, 0) > r: continue
            t = s.p.clase(u); cerca = sorted((m for m in malas if math.dist(m.sitio, u.sitio) < 14), key=lambda m: math.dist(m.sitio, u.sitio))
            for h in A.hechizos(t) if t else ():
                if h.mana > u.mana or s.listo.get((u.id, h.id), 0) > r: continue
                espera = h.espera / 1000; blanco = None
                if h.linea in A.CURA: blanco = min((m for m in mios if m.vida < .6 * s.maximo[m.id] and math.dist(m.sitio, u.sitio) < 14), key=lambda m: m.vida / s.maximo[m.id], default=None)
                elif not cerca: continue
                elif h.linea in A.INVOCA: blanco, espera = u, 60
                elif h.linea in A.ATAQUE: blanco = cerca[0]
                elif h.linea in A.DEBILITA: blanco, espera = cerca[0], 20
                elif h.linea in A.ARTES and math.dist(cerca[0].sitio, u.sitio) < 6: blanco = u
                if not blanco: continue
                hechizo(s.j, u.id, h.id, blanco.id); s.listo[u.id, h.id] = r + espera; s.listo[u.id] = r + h.tarda / 1000 + 1; s.lanzados = getattr(s, 'lanzados', 0) + 1; break
    def ir(s, unidades, sitio, radio=6):
        """Manda andar a los que esten lejos y parados (o a todos, si el sitio es nuevo)."""
        cambio = s.objetivo or s.visto.get('destino') != sitio
        u = [u.id for u in unidades if math.dist(u.sitio, sitio) > radio and (cambio or u.trabajo in (1, 42, 119, 120))]
        s.objetivo, s.visto['destino'] = None, sitio
        if u and (cambio or s.cada(('ir', len(u)), 3)): andar(s.j, s.jugador, u, *map(round, sitio))
    def recuperar(s, heroe):
        """Si me falta el monumento o la piedra y no hay enemigos cerca, el avatar va a activarlos otra vez."""
        tengo = {q.id for q in s.p.puestos.get(s.jugador, ())}
        for id, sitio in ((s.objeto, s.base), (s.piedra, s.salida)):
            if id in tengo or math.dist(heroe.sitio, sitio) > 120 or any(m.x and m.dueno in s.enemigos and math.dist(m.sitio, sitio) < 25 for m in s.p.unidades.values()): continue
            if math.dist(heroe.sitio, sitio) > 7:
                if s.cada('recuperar', 3): andar(s.j, s.jugador, [heroe.id], sitio[0] + (4 if sitio[0] < 256 else -4), sitio[1] + (4 if sitio[1] > 256 else -4))
            elif s.cada('tomar', 3): tomar_monumento(s.j, s.jugador, id, s.raza) if id == s.objeto else activar_piedra(s.j, s.id_global, s.salida); s.dice('activo mi ' + ('monumento' if id == s.objeto else 'piedra'))
            return True
        return False
    def a_por_cofres(s, heroe):
        """Mientras no hay ola, el avatar va solo a los cofres de su lado y del centro donde no haya enemigos."""
        enemigos = [m for m in s.p.unidades.values() if m.dueno in s.enemigos and m.x]
        if any(math.dist(m.sitio, s.base) < 45 for m in enemigos): return False
        mios = []
        for c in s.p.cofres.values():
            if (c.x < 256) != (s.base[0] < 256): continue
            if c.nivel == 4 and not s.p.jefe_vencido: continue
            if c.nivel in (2, 3) and not any(math.dist(u.sitio, c.sitio) < 14 for u in s.tropa.values()): continue
            if s.p.reloj - s.visto.get(('voy', c.id), s.p.reloj) >= 400: continue
            if any(m.guerrero and math.dist(m.sitio, c.sitio) < 30 for m in enemigos): continue
            if any(e.dueno == 0 and math.dist(e.sitio, c.sitio) < 18 for e in s.p.edificios): continue
            if any(math.dist(a.sitio, c.sitio) < math.dist(heroe.sitio, c.sitio) for q in s.equipo_cpu
                   if q is not s and (a := s.p.unidades.get(s.p.heroes.get(q.jugador)))): continue
            mios.append(c)
        if not mios: return False
        c = min(mios, key=lambda c: math.dist(c.sitio, heroe.sitio)); s.visto.setdefault(('voy', c.id), s.p.reloj); lado = -2 if c.x < 256 else 2
        if s.cada('cofre', 4): andar(s.j, s.jugador, [heroe.id], c.x + lado, c.y - 2)
        return True
    def lanzar(s, ejercito, clase, blanco, verbo):
        magos = [u for u in ejercito.values() if clase == 1 and u.mana > 40 and (q := s.p.clase(u)) and q.mago]      # estos lanzan desde lejos
        ejercito = {k: u for k, u in ejercito.items() if u not in magos}
        for u in magos:
            d = math.dist(u.sitio, blanco.sitio)
            if d > 13 and s.cada(('mago', u.id), 2): andar(s.j, s.jugador, [u.id], *(round(blanco.sitio[k] + (u.sitio[k] - blanco.sitio[k]) * 10 / d) for k in (0, 1)))
        nuevo = (clase, blanco.id) != s.objetivo; ociosos = [u.id for u in ejercito.values() if u.trabajo in (1, 42)]
        quienes = list(ejercito) if nuevo else ociosos
        if not quienes or not (nuevo or s.cada('repetir', 4)): return
        s.objetivo = (clase, blanco.id); atacar(s.j, s.jugador, quienes, clase, blanco.id)
        if nuevo and s.cada('contar', 6):
            if clase == 3: nombre = f'del jugador {s.dueno_altar(blanco.id) or s.blanco}'
            elif clase == 2: nombre = f'un extractor del jugador {blanco.dueno}' if blanco.dueno else 'un edificio del centro'
            else: nombre = f'una unidad del jugador {blanco.dueno}' if blanco.dueno else 'un guardián neutral'
            s.dice(f'{verbo} {nombre} con {len(ejercito)}')
    def resumen(s): s.dice(f"{ {NOMBRE.get(g, g): n for g, n in s.bienes.items()} } | obreros {len(s.gente)} | tropa {s.reclutas}/{s.tope} { {n: s.cuenta[u] for u, n, *_ in s.tropas if s.cuenta[u]} } | héroes {len(s.niveles)}/5 | hechizos {getattr(s, 'lanzados', 0)} | {[next((p[1] for p in s.plan if p[0] == c.tipo), c.tipo) + (' (obra)' if c.obra else '') for c in s.casas]}")

def rematar(p, jugadores):
    """El juego no da por caido a quien le quede una torre, por el tirador de dentro. Sin monumento, ni piedra, ni gente, se le derriban las torres.
    A quien le conquistan la base se le destruye todo y queda eliminado (decidido por el autor): asi no quedan estorbos de la raza anterior."""
    reg = getattr(p, 'conquistas', None)
    for n in (reg.retirados | ({reg.pendiente.anterior} if reg.pendiente else set())) if reg and p.reloj - p.remate > 4 else ():
        for c in p.edificios:
            if c.dueno == n: o.mandar(p.j, 0xfad, struct.pack('<H', c.id)); p.remate = p.reloj
        for u in p.unidades.values():
            if u.dueno == n and u.x: o.difundir(p.j, 0xff6, struct.pack('<2I2HI', 0x1a0a, n, u.id, 1, 0)); p.remate = p.reloj      # con un punto de vida, cae al primer golpe. Hacer desaparecer al avatar (fcf) cierra el juego un minuto despues, cuando lo busca para revivirlo
    for n in jugadores:
        if not p.puestos.get(n) and not any(u.dueno == n for u in p.unidades.values()):
            for c in p.edificios:
                if c.dueno == n and c.tipo in TORRES: o.mandar(p.j, 0xfad, struct.pack('<H', c.id))

def torres_de_casa(p):
    """Cada base empieza con cuatro torres (pedido por el autor). Vienen en el mapa sin dueño: se le dan a quien ocupa el puesto, y si no hay nadie se quitan."""
    sueltas = [c for c in p.edificios if c.dueno == 0 and c.tipo in TORRES]
    if not sueltas or p.reloj - p.reparto < 3: return
    p.reparto = p.reloj
    for c in sueltas:
        n = next((n for n, r in p.razas.items() if math.dist(p.bases[r][0], c.sitio) < 30), None)
        if n: o.difundir(p.j, 0xff2, struct.pack('<2IH', 0x1a0a, n, c.id))
        elif p.reloj > 90: o.mandar(p.j, 0xfad, struct.pack('<H', c.id))

def reponer_animales(p):
    """Cada manada vuelve a crecer hasta seis: uno cada quince segundos, que es lo que cazan cinco obreros."""
    if p.reloj - getattr(p, 'repuesto', 0) < 15: return
    p.repuesto = p.reloj; sitios = pasto(trozos(MAPA))
    hay = collections.Counter(min(range(0, len(sitios), 6), key=lambda k: math.dist(a[1:], sitios[k][:2])) for a in p.animales)      # se alejan pastando: cada uno es de la manada mas cercana
    for k in range(0, len(sitios), 6):
        if hay[k] < 6: x, y, t = random.choice(sitios[k:k+6]); o.difundir(p.j, 0xfbd, struct.pack('<I3HIBI2HI', 0x1a0a, x, y, t, 0, 1, 0, 0, 0, 0))

def resolver_conquistas(p, cerebros, equipo, vistas):
    """Solo el anfitrión arbitra la derrota y el alta. Esperar al avatar antes de activar la piedra."""
    reg = p.conquistas
    globales = {p.id_global(n): n for n in p.heroes}
    p.jugador_local = globales.get(getattr(p, 'anfitrion', None))
    alta = reg.pendiente
    if alta:
        n = globales.get(alta.global_nuevo)
        if n and p.heroes[n] in p.unidades and p.unidades[p.heroes[n]].x:
            c = p.nuevo_aliado
            c.jugador, c.heroe, c.capitan = n, p.heroes[n], alta.capitan
            c.refuerzos = False
            c.dice = lambda t: p.avisar(f'[{c.raza} aliado] {t}')
            c.p = vistas[c.equipo]
            c.mirar_vacio()
            p.razas[n], p.pueblos[n] = alta.raza, alta.pueblo
            equipo[n] = alta.equipo
            reg.confirmar(n)
            cerebros[:] = [q for q in cerebros if q.jugador != alta.anterior] + [c]
            activar_piedra(p.j, c.id_global, c.salida)
            apuntar(p.j, [(c.id_global, f'CPU {c.raza}', c.equipo)])
            p.avisar(f'El jugador {alta.capitan} conquista la base {alta.raza}. Su nuevo aliado es el jugador {n}, de raza {c.raza}.')
        elif p.reloj - p.inicio_alta > 60 and not reg.avisado:
            reg.avisado = True
            p.avisar('El juego no ha confirmado al nuevo aliado. Se suspenden las conquistas para evitar duplicados.')
    reg.registrar(p, equipo)
    opciones = reg.opciones(p, equipo)
    alta = reg.elegir(p, equipo, opciones, globales)
    if alta:
        tipo = A.TIPOS[A.DE_LA_CPU[alta.pueblo]]
        p.inicio_alta = p.reloj
        p.nuevo_aliado = Cerebro(p, alta.pueblo, alta.global_nuevo, p.ficha_alta, tipo, bando=alta.equipo, sede=alta.raza)
        p.avisar(f'Caen piedra y monumento de {alta.raza}: se destruye lo que queda de esa base. Entra una CPU {alta.pueblo} del bando contrario.')
    for c in cerebros:
        if c.capitan in reg.retirados and c.jugador not in reg.retirados:
            c.capitan = next((n for n in sorted(equipo) if equipo[n] == c.equipo and n not in reg.retirados
                              and n != c.jugador and n not in reg.capitanes), None)
            c.refuerzos = False
            reg.capitanes[c.jugador] = c.capitan

def jugar(partida, cerebros, seguir):
    """Un turno tras otro mientras seguir() diga que si."""
    if not hasattr(partida, 'cofres'): partida.cofres, partida.campos = Cofres(partida, trozos(MAPA)), partida.faccion and Campamentos(partida, partida.faccion)
    con_heroes = 0
    if not hasattr(partida, 'vistas'):
        partida.vistas = {e: VistaEquipo(trozos(MAPA), partida.cofres.cerrados) for e in (0, 1)}
        if getattr(partida, 'conquistar', False): partida.conquistas = Conquistas()
        partida.bandos = {}
        for c in cerebros:
            c.mirar_vacio()
            c.p = partida.vistas[c.equipo]
    vistas = partida.vistas
    while seguir() and not partida.saliendo():
        partida.mirar()
        equipo = partida.bandos
        equipo.update({c.jugador: c.equipo for c in cerebros if c.jugador})
        equipo.update({n: RAZAS[r]['equipo'] for n, r in partida.razas.items() if n not in equipo})
        if hasattr(partida, 'conquistas'): resolver_conquistas(partida, cerebros, equipo, vistas)
        retirados = partida.conquistas.retirados if hasattr(partida, 'conquistas') else set()
        vivos = {u.dueno for u in partida.unidades.values()}
        partida.eliminados = retirados | {n for n in equipo if n not in vivos and not partida.puestos.get(n)}
        if len(partida.razas) > con_heroes: con_heroes = len(partida.razas); o.heroes(partida.j, {partida.id_global(n): [A.ficha_heroe(partida.pueblo(n), k) for k in range(5)] for n in partida.razas})
        for c in cerebros:
            c.equipo_cpu = [q for q in cerebros if q.equipo == c.equipo]
        quien = {c.jugador: c for c in cerebros if c.jugador}
        partida.cofres.turno(equipo, lambda n, t: quien[n].dice(t) if n in quien else partida.avisar(f'[jugador {n}] {t}')); partida.campos and partida.campos.turno(equipo, partida.avisar); partida.pasar_avisos()
        torres_de_casa(partida)
        if partida.reloj > 60: rematar(partida, equipo); reponer_animales(partida)
        for e, vista in vistas.items():
            propios = {n for n, lado in equipo.items() if lado == e}
            bases = {n: partida.bases[r] for n, r in partida.razas.items() if n in equipo and n not in propios and n not in retirados}
            vista.hay_campamentos = bool(partida.faccion)
            vista.actualizar(partida, propios, bases)
            vista.observar_defensas(TORRES_DEL_CENTRO)
            vista.recordar_explotaciones(EXTRACTORES)
        activos = []
        for c in cerebros:
            if hasattr(partida, 'conquistas') and partida.conquistas.pendiente and c.jugador == partida.conquistas.pendiente.anterior: continue
            if not c.instalar(): continue
            c.enemigos = [0] + [n for n, e in equipo.items() if e != c.equipo]; c.mirar()      # el 0 son los neutrales del centro
            if not partida.puestos.get(c.jugador) and not c.gente and not c.tropa and c.heroe not in partida.unidades:      # sin nada: ha perdido
                if not c.visto.get('fuera'): c.visto['fuera'] = 1; c.dice('estoy derrotado')
                continue
            c.vigilar()
            activos.append(c)
        # Coordinar las salidas con las tropas de este turno, también las del segundo aliado.
        for c in activos:
            c.economia(); c.guerra(); c.responder()
        time.sleep(partida.pausa)
