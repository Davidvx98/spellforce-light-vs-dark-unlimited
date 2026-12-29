"""Tipos de avatar: que sabe hacer cada uno, que hechizos lleva y que equipo le sirve.
Las habilidades son (rama, especialidad, nivel), como en el juego:
1 ligero (1 punzante, 2 hoja, 3 contundente, 4 armadura) | 2 pesado (1 hoja, 2 contundente, 3 armadura, 4 escudo) | 3 distancia (1 arco, 2 ballesta)
4 blanca (1 vida, 2 naturaleza, 3 favores) | 5 elemental (1 fuego, 2 hielo, 3 tierra) | 6 mente (1 encanto, 2 ofensiva, 3 defensiva) | 7 negra (1 muerte, 2 necromancia, 3 maldicion)"""
import functools, pathlib, re, struct
import sfmap
COPIA = pathlib.Path(__file__).resolve().parent.parent / 'juego_prueba'
PLANTILLA = COPIA / 'figure_template/FT_UberCoop.des'      # la de ejemplo que trae el juego
HEROES_DEL_MENU = {752: '778\t// Guerrero Bael 15: luchador pesado', 759: '779\t// Luchador Alrius 17: luchador ligero', 768: '4123\t// Mago Jarvis 16: elemental', 774: '756\t// Brujo Antius 18: necromante', 764: '758\t// Arquero Shalir 16'}      # sus cinco runas, y las que van en su lugar

@functools.lru_cache
def trozos(ruta): return {c.id: c.data for c in sfmap.load(ruta)[1]}
DATOS = COPIA / 'data/GameData.cff'
PRECIOS = COPIA / 'mod/Luz_contra_Oscuridad/data.cff'      # las tablas que cambia el mod (hacer_mod.py)
def tabla(n, paso): d = trozos(PRECIOS).get(n) if PRECIOS.exists() else None; d = d or trozos(DATOS)[n]; return (d[i:i+paso] for i in range(0, len(d), paso))

# --- Los tipos ---------------------------------------------------------------------------------------------------
# atributos: fuerza, resistencia, destreza, carisma, agilidad, sabiduria, inteligencia. Todos suman lo mismo
# Avatares de nivel 25, para que el mapa sea de 20 a 25 (decidido por el autor el 28-12-2026; antes, 30). Los atributos bajan lo que baja su tope en el juego de un nivel a otro (tabla 2048: de 98 a 88), y el tope de las habilidades pasa de 12 a 11
NIVEL_DE_AVATAR, EXPERIENCIA = 25, 175001
CUERPO = {'pesado': (112, 99, 81, 50, 76, 40, 40), 'ligero': (90, 90, 99, 49, 103, 36, 31), 'tirador': (67, 81, 112, 50, 112, 40, 36), 'mago': (40, 67, 54, 59, 54, 112, 112)}
RESISTE = 60                                            # a los cuatro tipos de magia
RAMA = {4: 'blanco', 5: 'elemental', 6: 'mental', 7: 'oscuro'}
ESCUELA = {(4, 1): 'vida', (4, 2): 'naturaleza', (4, 3): 'favores', (5, 1): 'fuego', (5, 2): 'hielo', (5, 3): 'tierra',
           (6, 1): 'encantamiento', (6, 2): 'ofensivo', (6, 3): 'defensivo', (7, 1): 'muerte', (7, 2): 'necromancia', (7, 3): 'maldición'}
# lineas de hechizo de cada rama, de mas a menos util (tabla 2054)
LINEAS = {(1, 0): [152, 154, 155, 153], (2, 0): [148, 150, 151, 149], (3, 0): [156, 158, 157],
          (4, 1): [2, 45, 43, 52, 117], (4, 2): [47, 56, 106, 109, 7], (4, 3): [58, 118, 116, 48, 6],
          (5, 1): [13, 1, 73, 133, 12, 134], (5, 2): [14, 74, 9, 136, 15, 137], (5, 3): [139, 76, 25, 141, 140, 142],
          (6, 1): [120, 122, 63, 125, 86], (6, 2): [69, 21, 72, 126, 79, 128], (6, 3): [68, 67, 65, 132, 130],
          (7, 1): [3, 18, 28, 35, 23, 99], (7, 2): [19, 29, 92, 20, 32], (7, 3): [5, 4, 34, 101, 100, 36]}

class Tipo:
    def __init__(s, nombre, cuerpo, habilidades, arma, escudo):
        """arma: (tipo de objeto, rama, especialidad); escudo: rama y especialidad que pide, o None si ocupa las dos manos."""
        s.nombre, s.cuerpo, s.habilidades, s.arma, s.escudo = nombre, cuerpo, habilidades, arma, escudo
        s.nivel = {(a, b): n for a, b, n in habilidades}; s.mago = cuerpo == 'mago'

UNA, DOS, TIRO = (1, 7), (1, 8), (1, 12)
ALTO, MEDIO, BAJO = 11, 8, 5                             # con 20 un solo hechizo de Muerte quita 1160 y mata de golpe a cualquier avatar; con 12, 300
def _pesado(que, menor, arma, escudo): return Tipo(f'Luchador pesado, {que}', 'pesado', [(2, 0, ALTO), (2, menor, ALTO), (2, 3, ALTO)] + ([(2, 4, ALTO)] if escudo else []) + [(1, 0, BAJO)], (arma, 2, menor), escudo)
def _ligero(que, menor, arma): return Tipo(f'Luchador ligero, {que}', 'ligero', [(1, 0, ALTO), (1, menor, ALTO), (1, 4, ALTO), (2, 0, MEDIO), (2, 4, MEDIO)], (arma, 1, menor), (2, 4) if arma == UNA else None)
def _tirador(que, menor): return Tipo(que, 'tirador', [(3, 0, ALTO), (3, menor, ALTO), (1, 0, MEDIO), (1, 4, MEDIO)], (TIRO, 3, menor), None)
def _mago(rama, menor): return Tipo(f'Mago {RAMA[rama]}, {ESCUELA[rama, menor]}', 'mago', [(rama, 0, ALTO), (rama, menor, ALTO)] + [(rama, k, MEDIO) for k in (1, 2, 3) if k != menor] + [(1, 0, BAJO), (1, 4, BAJO)], (UNA, rama, 0), (rama, 0))
TIPOS = {t.nombre: t for t in [
    _pesado('espada y escudo', 1, UNA, (2, 4)), _pesado('espadón a dos manos', 1, DOS, None), _pesado('maza y escudo', 2, UNA, (2, 4)), _pesado('martillo a dos manos', 2, DOS, None),
    _ligero('lanza', 1, DOS), _ligero('espada ligera', 2, UNA), _ligero('garrote', 3, UNA), _tirador('Arquero', 1), _tirador('Ballestero', 2)] + [_mago(r, m) for r in RAMA for m in (1, 2, 3)]}
DE_LA_CPU = {'humano': 'Luchador pesado, espada y escudo', 'elfo': 'Mago elemental, fuego', 'orco': 'Luchador pesado, martillo a dos manos', 'oscuro': 'Mago oscuro, muerte'}

# --- El equipo ---------------------------------------------------------------------------------------------------
NIVELES = (2, 6, 9, 12)                                 # ropa de salida, cofres de la base, cofres del camino y cofres del centro
PESO = {'pesado': (2, 2, 1, 0, 1, 0, 0, 0, 0, 1, .2, .2, .2, .2, .5, 3, 0), 'ligero': (2, 2, 2, 2, 1, 0, 0, 0, 0, 1, .2, .2, .2, .2, .5, 3, 0),
        'tirador': (1, 1.5, 2, 3, 1, 0, 0, 0, 0, 1, .2, .2, .2, .2, 1, 3, 0), 'mago': (0, 2, 0, 0, 1, .5, 3, 3, 1, .8, .3, .3, .3, .3, .5, 0, 3)}      # fue res agi des vid car int sab man arm fue hie neg men correr luchar conjurar
CASILLA = {(1, 1): 0, (1, 2): 2, (1, 10): 2, (1, 3): 5, (1, 6): 4}

class Equipo:
    """Todo lo que se puede poner un avatar, sacado de GameData."""
    def __init__(s):
        s.tipo, nombre, s.nombre = {}, {}, {}
        for r in tabla(2003, 22): a, t, u, n = struct.unpack_from('<HBBH', r); s.tipo[a] = (t, u); nombre[a] = n
        s.pide = {}
        for r in tabla(2017, 6): a, _, g, m, l = struct.unpack('<H4B', r); s.pide.setdefault(a, []).append((g, m, l))
        s.da = {struct.unpack_from('<H', r)[0]: struct.unpack_from('<17h', r, 2) for r in tabla(2004, 36)}
        s.golpe = {v[0]: (v[1] + v[2]) / 2 * v[5] / 100 for v in (struct.unpack('<8H', r) for r in tabla(2015, 16))}
        texto = {struct.unpack_from('<H', r)[0]: r[54:].split(b'\0')[0].decode('cp1252', 'replace') for r in tabla(2016, 566) if r[2] == 3}
        malos = ('', '<No String ID>')
        s.nombre = {a: texto[n] for a, n in nombre.items() if texto.get(n, '') not in malos and (s.tipo[a] in CASILLA or s.tipo[a] in (UNA, DOS, TIRO, (1, 9)))}
    def valor(s, x, t):
        """Lo que vale un objeto para ese tipo de avatar."""
        return sum(p * v for p, v in zip(PESO[t.cuerpo], s.da.get(x, ()))) + s.golpe.get(x, 0) * (1 if t.mago else 4)
    def sirve(s, x, t, tope):
        """¿Puede usarlo? El nivel de personaje es obligatorio; de las habilidades basta una."""
        p = s.pide.get(x, ()); hab = [q for q in p if q[0]]
        return bool(hab) and all(l <= tope * 1.5 for g, _, l in p if not g) and any(l <= min(tope, t.nivel.get((g, m), 0)) for g, m, l in hab)
    @functools.lru_cache(4096)
    def mejor(s, nombre, casilla, tope):
        """El mejor objeto para esa casilla (0 yelmo, 1 arma, 2 cuerpo, 3 escudo, 4 y 6 anillos, 5 piernas) sin pasar del nivel tope. 0 si no hay."""
        t = TIPOS[nombre] if isinstance(nombre, str) else nombre; k, rama, menor = t.arma
        if casilla == 1: hay = [x for x in s.nombre if s.tipo[x] == k and x in s.golpe and any(g == rama and m == menor for g, m, _ in s.pide.get(x, ()))]
        elif casilla == 3: hay = [x for x in s.nombre if s.tipo[x] == (1, 9) and t.escudo in [q[:2] for q in s.pide.get(x, ())]] if t.escudo else []
        else: hay = [x for x in s.nombre if CASILLA.get(s.tipo[x]) == (4 if casilla == 6 else casilla)]
        return max((x for x in hay if s.sirve(x, t, tope)), key=lambda x: (s.valor(x, t), x), default=0)
    def suma(s, objetos): return [sum(s.da[x][k] for x in objetos if x in s.da) for k in range(17)]
    def ropa(s, t, tope): return [s.mejor(t, h, tope) for h in range(7)]

# --- Los hechizos ------------------------------------------------------------------------------------------------
class Hechizo:
    def __init__(s, r):
        s.id, s.linea = struct.unpack_from('<HH', r); s.pide = [tuple(r[4+3*k:7+3*k]) for k in range(4) if r[4+3*k]]
        s.mana, s.tarda, s.espera, s.cerca, s.lejos, s.a_quien, s.blanco = struct.unpack_from('<HIIHHBB', r, 16); s.datos = struct.unpack_from('<10I', r, 32)
@functools.lru_cache
def hechizos_de(habilidades, con_pagina=False):
    """El mas alto que sabe de cada linea: {linea: Hechizo}. En los hechizos hay que cumplir todas las habilidades."""
    n, out = {(a, b): c for a, b, c in habilidades}, {}
    for h in map(Hechizo, tabla(2002, 76)):
        if h.pide and (not con_pagina or h.id in paginas()) and all(n.get(q[:2], 0) >= q[2] for q in h.pide) and (h.linea not in out or max(q[2] for q in h.pide) >= max(q[2] for q in out[h.linea].pide)): out[h.linea] = h
    return out
@functools.lru_cache
def paginas():
    """{hechizo: numero de su objeto}. La ficha .des no quiere el numero del hechizo, sino el de la pagina del libro que lo contiene."""
    clase = {struct.unpack_from('<H', r)[0]: r[2] for r in tabla(2003, 22)}; return {h: x for x, h in (struct.unpack('<2H', r) for r in tabla(2018, 4)) if clase.get(x) == 5}
def hechizos(t, con_pagina=False):
    """Los del tipo, por orden de utilidad: primero su especialidad."""
    sabe = hechizos_de(tuple(t.habilidades), con_pagina); ramas = sorted((q for q in t.habilidades if q[:2] in LINEAS), key=lambda q: -q[2])
    return [sabe[l] for q in ramas for l in LINEAS[q[:2]] if l in sabe]

ATAQUE, DEBILITA, CURA, INVOCA = {3, 18, 28, 19, 13, 1, 14, 139, 69, 58, 68}, {35, 23, 99, 5, 4, 34, 101, 100, 72, 128, 79, 25, 9, 21}, {2, 45}, {29, 92, 20, 133, 136, 141, 106, 109}
ARTES = {148, 150, 151, 152, 154, 155, 156, 158}

# --- La ficha ----------------------------------------------------------------------------------------------------
def ficha(t, nombre, equipo):
    """Los bytes 15 a 167 de la orden de nacimiento: nombre, atributos, resistencias, velocidades, habilidades y equipo."""
    hab = b''.join(bytes(h) for h in t.habilidades)[:30].ljust(30, b'\xff')
    return nombre.encode('utf-16le')[:78].ljust(80, b'\0') + struct.pack('<14H', *CUERPO[t.cuerpo], *[RESISTE]*4, *[150]*3) + hab + struct.pack('<7H', *equipo)
def plantilla(t, equipo):
    """La ficha de personaje (.des) que lee el juego de cada persona: atributos, habilidades, equipo y los hechizos de sus botones y de los de sus heroes."""
    b = PLANTILLA.read_bytes().decode('cp1252').replace('\r', '')
    for suya, nuestra in HEROES_DEL_MENU.items(): b, n = re.subn(rf'Creo = {suya}\t.*', f'Creo = {nuestra}', b); assert n == 1, suya
    def bloque(b, titulo, desde, lineas):                 # cambia lo que hay entre las llaves de ese titulo
        i = b.index('{', b.index(titulo, b.index(desde))) + 1; return b[:i] + '\n' + lineas + b[b.index('}', i):]
    datos = lambda l: ''.join(f'\t\t\tData{k} = {x}\n' for k, x in enumerate(l))
    b = bloque(b, '[Hero0]', '[Equipment]', datos(f'{h}, {x}' for h, x in enumerate(equipo) if x))
    pag = paginas(); libro = lambda t: [pag[h.id] for h in hechizos(t, True)]
    b = bloque(b, '[Spellbook]', '[Spells]', datos(libro(t))); b = bloque(b, '[Hero0]', '[Memorized]', datos(libro(t)[:10])); i = b.index('}', b.index('[Hero0]', b.index('[Memorized]'))) + 1
    b = b[:i] + ''.join(f'\n\t\t[Hero{k+1}]\n\t\t{{\n{datos(libro(q)[:10])}\t\t}}' for k, (q, _, _) in enumerate(HEROES_DE['humano'])) + b[i:]
    for q, v in zip(('Str', 'Sta', 'Dex', 'Cha', 'Agi', 'Wis', 'Int'), CUERPO[t.cuerpo]): b = re.sub(rf'\b{q} = \d+', f'{q} = {v}', b)
    b = re.sub(r'(Res\w+) = \d+', rf'\1 = {RESISTE}', b); b = re.sub(r'(\tLevel\t= )30\n(\tXP\t\t= )350001', rf'\g<1>{NIVEL_DE_AVATAR}\n\g<2>{EXPERIENCIA}', b); assert f'XP\t\t= {EXPERIENCIA}' in b; b = b.replace('Kubis Coop Cheater', t.nombre.split(',')[0]); b = b[:b.index('\t[Ability')]
    for r in sorted({a for a, _, _ in t.habilidades}):
        b += f'\t[Ability{r}]\n\t{{\n\t\tLevel = {t.nivel[r, 0]}\n' + datos(f'{m}, {n}' for a, m, n in t.habilidades if a == r and m) + '\t}\n'
    return (b + '}\n').replace('\n', '\r\n').encode('cp1252')

def de_habilidades(hab, nombre=None):
    """El tipo de un avatar o heroe cualquiera, sacado de sus habilidades (30 bytes, como van en la orden de nacimiento)."""
    hab = [tuple(hab[k:k+3]) for k in range(0, 30, 3) if hab[k] != 255]; alto = max(n for *_, n in hab); suyo = {(a, b): n * ALTO / alto for a, b, n in hab}
    t = min(TIPOS.values(), key=lambda t: sum(abs(suyo.get(q, 0) - t.nivel.get(q, 0)) for q in suyo.keys() | t.nivel.keys()))
    return Tipo(nombre or t.nombre, t.cuerpo, hab, t.arma, t.escudo)
# --- Los heroes de cada raza (decidido por el autor): dos luchadores, dos magos y un arquero, todos de nivel 17 (la tropa y los obreros son de 15)
NIVEL_DE_HEROE = 17
def _guerrero(nombre, arma, menor): u = arma == UNA; return Tipo(nombre, 'pesado', [(2, 0, 10), (2, menor, 10), (2, 3, 9)] + ([(2, 4, 9)] if u else []) + [(1, 0, 5)], (arma, 2, menor), (2, 4) if u else None)
def _agil(nombre, arma, menor): u = arma == UNA; return Tipo(nombre, 'ligero', [(1, 0, 10), (1, menor, 10), (1, 4, 9), (2, 0, 5)] + ([(2, 4, 5)] if u else []), (arma, 1, menor), (2, 4) if u else None)
def _elemental(nombre): return Tipo(nombre, 'mago', [(5, 0, 10), (5, 1, 10), (5, 2, 8), (5, 3, 6), (1, 0, 4), (1, 4, 4)], (UNA, 5, 0), (5, 0))
def _necromante(nombre): return Tipo(nombre, 'mago', [(7, 0, 10), (7, 2, 10), (7, 1, 8), (7, 3, 6), (1, 0, 4), (1, 4, 4)], (UNA, 7, 0), (7, 0))
def _arquero(nombre): return Tipo(nombre, 'tirador', [(3, 0, 10), (3, 1, 10), (1, 0, 6), (1, 4, 6)], (TIRO, 3, 1), None)
# Las runas que ve una persona en el menu son HEROES_DEL_MENU, en el mismo orden: solo prestan la etiqueta y la cara del boton; la ficha la cambia ordenes.heroes al salir.
# Siempre en este orden, y con las mismas habilidades y atributos en las cuatro razas: solo cambian el nombre, la cara y el arma de los luchadores. Asi ninguna sale ganando,
# y los botones de hechizos de una persona, que van en su ficha .des, valen para la raza que le toque. (tipo, es mujer, cara)
HEROES_DE = {
    'humano': [(_guerrero('Sir Aldric el Firme', UNA, 1), 0, 3), (_agil('Lina Hojaveloz', UNA, 2), 1, 8), (_elemental('Maestro Theron'), 0, 6), (_necromante('Morwen la Pálida'), 1, 2), (_arquero('Gareth Ojo de Halcón'), 0, 2)],
    'elfo': [(_guerrero('Faelar Rocaplata', DOS, 1), 0, 5), (_agil('Syliane Danzaluna', DOS, 1), 1, 19), (_elemental('Ithriel Llama Blanca'), 1, 16), (_necromante('Vaelis Sombraverde'), 0, 7), (_arquero('Elenwe Flecha de Plata'), 1, 4)],
    'orco': [(_guerrero('Gorrak Rompemontes', DOS, 2), 0, 12), (_agil('Zuga el Rápido', UNA, 3), 0, 8), (_elemental('Urzul Lengua de Fuego'), 0, 9), (_necromante('Mokhar Guardahuesos'), 0, 4), (_arquero('Razha Ojo de Cuervo'), 1, 7)],
    'oscuro': [(_guerrero('Drazeth Puño Negro', UNA, 2), 0, 10), (_agil('Nyssara Filo Nocturno', UNA, 2), 1, 21), (_elemental('Velkyn Brasa'), 0, 11), (_necromante('Xalara Reina de los Huesos'), 1, 23), (_arquero('Threnn Dardo Umbrío'), 0, 1)]}
CUERPO_HEROE = [(66, 66, 45, 20, 40, 24, 24), (52, 52, 55, 20, 58, 24, 24), (24, 42, 30, 24, 30, 65, 70), (22, 46, 30, 24, 28, 65, 70), (42, 45, 64, 20, 64, 25, 25)]      # todos suman 285, como los del juego a ese nivel
CUAL = {c[0]: k for k, c in enumerate(CUERPO_HEROE)}          # todos son del mismo nivel: en la partida se les distingue por la fuerza
def _fichas():
    """El molde de las cinco ordenes de invocacion (224 bytes cada una): su runa, su hueco en el menu y lo que no cambia. Lo demas lo rellena ficha_heroe."""
    return [bytes(4) + struct.pack('<2H', runa, k) + bytes(2) + bytes([0x61 + k]) + bytes(177) + b'\x64' + bytes(35) for k, runa in enumerate((171, 216, 169, 168, 153))]
@functools.lru_cache(None)
def ficha_heroe(raza, k):
    """La orden de invocacion del heroe k (0-4) de esa raza. El id global y el monumento los pone quien la manda."""
    t, mujer, cara = HEROES_DE[raza][k]; d = bytearray(_fichas()[k]); d[11] = NIVEL_DE_HEROE; d[12:14] = struct.pack('<H', cara)
    d[14:94] = t.nombre.encode('utf-16le')[:78].ljust(80, b'\0'); d[94:122] = struct.pack('<14H', *CUERPO_HEROE[k], *[35]*4, *[100]*3)
    d[122:152] = b''.join(map(bytes, t.habilidades))[:30].ljust(30, b'\xff'); d[184] = mujer; return bytes(d)

if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['personajes']:                        # una ficha por tipo, para la gente que se une desde su PC
        d = COPIA.parent / 'personajes'; d.mkdir(exist_ok=True); e = Equipo()
        for t in TIPOS.values(): (d / ('FT_' + re.sub(r'\W+', '_', t.nombre.replace('ó', 'o')) + '.des')).write_bytes(plantilla(t, e.ropa(t, NIVELES[0])))
        print(len(TIPOS), 'fichas en', d); sys.exit()
    e = Equipo(); print(len(TIPOS), 'tipos')
    for n, t in TIPOS.items():
        assert sum(CUERPO[t.cuerpo]) == 498, n; assert len(t.habilidades) <= 10
        hab = b''.join(bytes(h) for h in t.habilidades).ljust(30, b'\xff'); assert de_habilidades(hab).nombre == n, n
        antes = 0
        for tope in NIVELES:
            r = e.ropa(t, tope); assert r[0] and r[1] and r[2] and r[5] and r[4] and bool(r[3]) == bool(t.escudo), (n, tope, r)
            assert all(e.sirve(x, t, tope) for x in r if x); v = sum(e.valor(x, t) for x in r if x); assert v > antes, (n, tope); antes = v
        p = plantilla(t, r).decode('cp1252'); assert hechizos(t) and p.count('{') == p.count('}') and p.count('[Ability') == len({h[0] for h in t.habilidades}), n
        print(f'{n:44}', [e.nombre[x] for x in r if x][:4], '| hechizos', [h.id for h in hechizos(t)[:10]])
    nombre = {struct.unpack_from('<H', r)[0]: struct.unpack_from('<H', r, 4)[0] for r in tabla(2003, 22)}; texto = {struct.unpack_from('<H', r)[0]: r[54:].split(b'\0')[0].decode('cp1252', 'replace') for r in tabla(2016, 566) if r[2] == 3}
    assert texto[nombre[paginas()[300]]] == 'Bola de fuego nivel 12'
    for t in list(TIPOS.values()) + [h[0] for l in HEROES_DE.values() for h in l]: print(t.nombre, '|', ', '.join(re.sub(' nivel (\\d+)', r' \1', texto[nombre[paginas()[h.id]]]) for h in hechizos(t, True)[:10]))
    assert {sum(c) for c in CUERPO_HEROE} == {285} and len(CUAL) == 5 and all(sum(CUERPO_HEROE[k]) == 285 for k in range(5))
    for raza, l in HEROES_DE.items():
        for k, (q, _, _) in enumerate(l):
            r = e.ropa(q, max(q.nivel.values())); assert len(ficha_heroe(raza, k)) == 224 and all(e.sirve(x, q, 10) for x in r if x) and r[0] and r[1] and r[2] and bool(r[3]) == bool(q.escudo), (q.nombre, r)
            if k in (2, 3, 4): assert q.habilidades == HEROES_DE['humano'][k][0].habilidades, q.nombre
            print(f'{raza:7}{q.nombre:28}', [e.nombre.get(x, '-') for x in r], round(sum(e.valor(x, q) for x in r)), [h.id for h in hechizos(q)][:10])
