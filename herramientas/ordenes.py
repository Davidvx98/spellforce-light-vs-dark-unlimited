"""Ve y manda las ordenes de juego de la COPIA de SpellForce (juego_prueba), como si las diera un jugador.

    python ordenes.py instalar              pone el chivato y el buzon (antes de empezar la partida)
    python ordenes.py ver                   ensena las ordenes nuevas que han pasado
    python ordenes.py mandar fb8 0200...    envia una orden (id y datos en hexadecimal)

Solo toca la memoria del proceso de juego_prueba; al cerrarlo no queda nada.
"""
import ctypes as C, hashlib, json, os, pathlib, re, struct, subprocess, sys, tempfile, time
from ctypes import wintypes as W
from codigo import CODIGO
K, N = C.WinDLL('kernel32', use_last_error=True), C.WinDLL('ntdll')
K.OpenProcess.restype = W.HANDLE; K.VirtualAllocEx.restype = C.c_void_p
K.VirtualAllocEx.argtypes = [W.HANDLE, C.c_void_p, C.c_size_t, W.DWORD, W.DWORD]
K.WriteProcessMemory.argtypes = K.ReadProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.c_void_p]
K.VirtualProtectEx.argtypes = [W.HANDLE, C.c_void_p, C.c_size_t, W.DWORD, C.c_void_p]
K.CreateToolhelp32Snapshot.restype = W.HANDLE
N.NtSuspendProcess.argtypes = N.NtResumeProcess.argtypes = [W.HANDLE]
guardado = lambda j: pathlib.Path(tempfile.gettempdir()) / f'spellforce_ordenes_{j.pid}.json'
ENTRADAS, TAM = 512, 2048            # ponytail: anillo fijo; si pasan mas de 512 ordenes entre dos «ver», se pierden las viejas
HEROES = 0x2400                      # sitio para las fichas de los heroes de ocho jugadores

class ME(C.Structure):
    _fields_ = [('s', W.DWORD), ('id', W.DWORD), ('pid', W.DWORD), ('a', W.DWORD), ('b', W.DWORD), ('base', C.c_void_p),
                ('tam', W.DWORD), ('h', W.HMODULE), ('nombre', C.c_char*256), ('ruta', C.c_char*260)]

class Juego:
    def __init__(s, nombre='SpellPrueb'):
        """nombre: SpellPrueb es la primera copia; SpellPrue2 y SpellPrue3, las otras."""
        s.nombre = nombre
        t = subprocess.run(['tasklist', '/fi', 'imagename eq SpellForce.exe', '/fo', 'csv', '/nh'], capture_output=True, text=True).stdout
        for l in t.splitlines():
            if not l.startswith('"'): continue
            pid = int(l.split('","')[1]); snap = K.CreateToolhelp32Snapshot(0x18, pid); m = ME(); m.s = C.sizeof(ME)
            ok = K.Module32First(snap, C.byref(m)); K.CloseHandle(snap)
            if ok and b'juego_prueba' in m.ruta: 
                s.pid, s.base = pid, m.base; s.h = K.OpenProcess(0x1F0FFF, False, pid)
                if s.lee(s.va(0xB8FA60), 10) == nombre.encode(): return
        raise SystemExit('No hay ninguna copia de prueba abierta')
    def lee(s, a, n):
        b = C.create_string_buffer(n)
        if not K.ReadProcessMemory(s.h, a, b, n, None): raise OSError(f'no se puede leer {a:x}')
        return b.raw
    def pon(s, a, d):
        if not K.WriteProcessMemory(s.h, a, d, len(d), None): raise OSError(f'no se puede escribir {a:x}')
    def u32(s, a): return struct.unpack('<I', s.lee(a, 4))[0]
    def va(s, v): return s.base + v - 0x400000   # direccion del programa -> direccion en memoria

def ensambla(texto, org):
    """El ensamblador ya viene hecho en codigo.py; aqui solo se ponen las direcciones de este proceso en sus huecos."""
    clave, direcciones = huecos(texto); codigo, sitios = CODIGO[clave]; b = bytearray.fromhex(codigo)
    for i, d in zip(sitios, direcciones, strict=True): struct.pack_into('<I', b, i, d)
    return bytes(b)
def huecos(texto):
    """(clave del texto sin sus direcciones, direcciones). Una direccion es un numero decimal grande: las constantes grandes van en hexadecimal."""
    d = []; sin = re.sub(r'(?<!\w)\d+(?!\w)', lambda m: m[0] if int(m[0]) < 0x40000 else d.append(int(m[0])) or '@', texto)
    return hashlib.sha256(' '.join(sin.split()).encode()).hexdigest()[:16], d

def instalar(j, propio=True):
    """propio=False: solo para mirar y mandar, sin tocar las reglas de victoria ni proteger de cierres. Es como lo juega quien no usa el programa: los mapas de Steam se prueban asi."""
    try:
        m = estado(j)['m']; puesto = True          # ya instalado: solo se renuevan los trozos
        if j.lee(j.va(0x758570), 1) != b'\xe9': raise OSError('otro juego con el mismo numero de proceso')      # Windows los repite: sin mirarlo, escribia donde ya no hay nada
    except (SystemExit, OSError): m = K.VirtualAllocEx(j.h, None, 0x1000 + ENTRADAS*TAM + 0x4000 + HEROES, 0x3000, 0x40); puesto = False
    cont, ctrl, bandera, bid, blen, buz, log = m+0x800, m+0x804, m+0x808, m+0x80C, m+0x810, m+0x1000 + ENTRADAS*TAM, m+0x1000
    recibe, frame = j.va(0x758570), j.va(0x6A0F90)
    if not puesto and (j.lee(recibe, 6) != bytes.fromhex('558bec568bf1') or j.lee(frame, 9) != bytes.fromhex('558bec81ec3c040000')): raise SystemExit('El programa es otra version')
    # 1) apunta lo que pasa por tres sitios: lo que recibe la simulacion, lo que se pide al servidor (+0x10000) y lo que el anfitrion reparte (+0x20000)
    apunta = lambda marca: f'''pushad
      pushfd
      mov eax, dword ptr [{cont}]
      and eax, {ENTRADAS-1}
      imul eax, eax, {TAM}
      lea edi, [eax+{log}]
      movzx eax, word ptr [esp+40]
      or eax, {marca}
      mov [edi], eax
      mov ecx, [esp+48]
      mov [edi+4], ecx
      mov esi, [esp+44]
      add edi, 8
      cmp ecx, {TAM-8}
      jbe 1f
      mov ecx, {TAM-8}
   1: cld
      rep movsb
      inc dword ptr [{cont}]
      popfd
      popad
      '''
    salto = lambda c, d: b'\xe9' + struct.pack('<i', d - (c + 5))
    a = ensambla(apunta(0) + 'push ebp\nmov ebp, esp\npush esi\nmov esi, ecx', m); a += salto(m + len(a), recibe + 6)
    pide, reparte, m3, m4 = j.va(0x6A0E40), j.va(0x661440), m + 0x400, m + 0x500
    c3 = ensambla(apunta(0x10000) + 'push ebp\nmov ebp, esp\nmov ecx, [ecx+0x884]', m3); c3 += salto(m3 + len(c3), pide + 9)
    # al repartir la orden fb1 (sale un heroe), cambia la ficha de la runa por la del heroe de su raza: asi vale tambien para las personas, y llega igual a todos los PC. La lista la pone heroes()
    cambia = f'''cmp word ptr [esp+4], 0xfb1
      jne 9f
      pushad
      pushfd
      mov ebx, [esp+44]
      mov eax, [ebx]
      mov edi, {tabla_heroes(m)}
      mov ecx, [edi]
      add edi, 4
   1: dec ecx
      js 8f
      cmp [edi], eax
      je 2f
      add edi, {4 + 5*224}
      jmp 1b
   2: movzx eax, word ptr [ebx+6]
      cmp eax, 4
      ja 8f
      imul eax, eax, 224
      lea esi, [edi+eax+15]
      lea edi, [ebx+11]
      mov ecx, 213
      cld
      rep movsb
   8: popfd
      popad
   9:
   '''
    c4 = ensambla(f'mov dword ptr [{m+0x814}], ecx\n' + cambia + apunta(0x20000), m4); c4 += salto(m4 + len(c4), j.va(0x7A2230))
    # 2) en cada fotograma mira el buzon y envia por el mismo camino que un clic
    m2 = m + 0x200
    b = ensambla(f'''pushad
      pushfd
      mov dword ptr [{ctrl}], ecx
      cmp dword ptr [{bandera}], 0
      je 1f
      mov edi, ecx
      cmp dword ptr [{bandera}], 3
      je 3f
      push dword ptr [{blen}]
      mov eax, {buz}
      push eax
      push dword ptr [{bid}]
      mov ecx, edi
      mov edx, [edi]
      mov eax, [edx+4]
      cmp dword ptr [{bandera}], 2
      jne 2f
      mov eax, {recibe}
   2: call eax
      jmp 6f
   3: mov esi, {buz}
      mov ecx, [esi+8]
      lea edx, [esi+12]
   4: dec ecx
      js 5f
      push dword ptr [edx+ecx*4]
      jmp 4b
   5: mov ecx, [esi+4]
      call dword ptr [esi]
      mov [esi+256], eax
   6:
      mov dword ptr [{bandera}], 0
   1: popfd
      popad
      push ebp
      mov ebp, esp
      sub esp, 0x43c''', m2)
    b += b'\xe9' + struct.pack('<i', frame + 9 - (m2 + len(b) + 5))
    # 3) varias ordenes de jugador en un solo fotograma: lista de (id, largo, 40 bytes de datos), con la cuenta delante. Se llama con llamar()
    m5 = m + 0x600
    lote = ensambla('''push ebp
      mov ebp, esp
      push ebx
      push esi
      push edi
      mov edi, ecx
      mov esi, [ebp+8]
      mov ebx, [esi]
      add esi, 4
   1: dec ebx
      js 2f
      push dword ptr [esi+4]
      lea eax, [esi+8]
      push eax
      push dword ptr [esi]
      mov ecx, edi
      mov edx, [edi]
      call dword ptr [edx+4]
      add esi, 48
      jmp 1b
   2: pop edi
      pop esi
      pop ebx
      pop ebp
      ret 4''', m5)
    assert len(c4) <= 0x100, len(c4); viejo = W.DWORD(); N.NtSuspendProcess(j.h)
    try:
        j.pon(m, a); j.pon(m2, b); j.pon(m3, c3); j.pon(m4, c4); j.pon(m5, lote)
        for d, c, n in ((recibe, m, 6), (frame, m2, 9), (pide, m3, 9), (reparte, m4, 5)):
            K.VirtualProtectEx(j.h, d, n, 0x40, C.byref(viejo)); j.pon(d, b'\xe9' + struct.pack('<i', c - (d+5)) + b'\x90'*(n-5))
    finally: N.NtResumeProcess(j.h)
    # La consola empieza las partidas como «juego libre» (cooperativo): gana quien no tiene enemigos neutrales, y aqui no hay.
    # Por eso salia «Has ganado» nada mas empezar. La marca se deja, porque sin ella el avatar pierde su equipo; se quita esa regla...
    if propio: escribir_codigo(j, 0x5862b0, b'\xc3')
    for a in (0x594636, 0x594722) if propio else (): escribir_codigo(j, a, b'\x31\xc0\x90\x90\x90')      # ...y la de equipos deja de preguntar si es cooperativo
    if not puesto and propio: sin_ceros(j, m + 0x700)
    if not puesto: guardado(j).write_text(json.dumps({'pid': j.pid, 'm': m, 'visto': 0}))
    print('instalado en', j.pid)

def tabla_heroes(m): return m + 0x1000 + ENTRADAS*TAM + 0x4000
def heroes(j, fichas):
    """{id global: las cinco fichas de sus heroes, de 224 bytes}. Desde ese momento salen esos cuando los llame, sea persona o CPU."""
    d = b''.join(struct.pack('<I', g) + b''.join(l) for g, l in fichas.items()); assert len(d) == len(fichas) * (4 + 5*224) <= HEROES - 4
    a = tabla_heroes(estado(j)['m']); j.pon(a, struct.pack('<I', 0)); j.pon(a + 4, d); j.pon(a, struct.pack('<I', len(fichas)))

def sin_ceros(j, m):
    """El juego se cerraba en las batallas grandes por dividir entre cero. La causa: el tirador de una torre sale con el nivel del avatar de su dueño, y si la torre se
    termina con ese avatar muerto, sale con nivel y vida 0. Ahora un golpe contra alguien de nivel 0 falla, y cualquier otra division entre cero del juego da 0 (cuantas van: m+0xf0)."""
    no, sigue = j.va(0x6e1cc8), j.va(0x6e0fae)
    golpe = ensambla('cmp byte ptr [ecx+0x1b], 0\nje 1f\ntest byte ptr [ecx+0x16], 0xa\njne 1f\n.byte 0xe9\n.long 0\n1:', m)
    k = len(golpe) - 5; golpe = golpe[:k] + b'\xe9' + struct.pack('<i', sigue - (m + k + 5)) + b'\xe9' + struct.pack('<i', no - (m + k + 10))
    # ponytail: solo «div registro» de 32 y 16 bits, que es lo que genera este programa; con el divisor en memoria se cerraria como antes
    red = ensambla(f'''mov eax, [esp+4]
      mov ecx, [eax]
      cmp dword ptr [ecx], 0xC0000094
      jne 1f
      mov edx, [eax+4]
      mov ecx, [edx+0xB8]
      cmp byte ptr [ecx], 0x66
      jne 2f
      inc ecx
   2: cmp byte ptr [ecx], 0xF7
      jne 1f
      cmp byte ptr [ecx+1], 0xF0
      jb 1f
      add ecx, 2
      mov [edx+0xB8], ecx
      mov dword ptr [edx+0xB0], 0
      mov dword ptr [edx+0xA8], 0
      inc dword ptr [{m+0xf0}]
      or eax, -1
      ret 4
   1: xor eax, eax
      ret 4''', m + 0x20)
    arranque = ensambla(f'''push {m+0xc0}
      call dword ptr [{j.va(0xb88100)}]
      push {m+0xd0}
      push eax
      call dword ptr [{j.va(0xb88060)}]
      push {m+0x20}
      push 1
      call eax
      ret 4''', m + 0x80)
    assert len(golpe) <= 0x20 and len(red) <= 0x60 and len(arranque) <= 0x40, (len(golpe), len(red), len(arranque))
    j.pon(m, golpe); j.pon(m+0x20, red); j.pon(m+0x80, arranque); j.pon(m+0xc0, b'kernel32.dll\0'); j.pon(m+0xd0, b'AddVectoredExceptionHandler\0')
    K.CreateRemoteThread.argtypes = [W.HANDLE, C.c_void_p, C.c_size_t, C.c_void_p, C.c_void_p, W.DWORD, C.c_void_p]; K.CreateRemoteThread.restype = W.HANDLE
    if not (h := K.CreateRemoteThread(j.h, None, 0, m + 0x80, None, 0, None)): raise SystemExit('No se ha podido poner la proteccion')
    K.WaitForSingleObject(h, 5000); K.CloseHandle(h); escribir_codigo(j, 0x6e0fa4, b'\xe9' + struct.pack('<i', m - (j.va(0x6e0fa4) + 5)) + b'\x90'*5)

def escribir_codigo(j, v, d):
    viejo = W.DWORD(); K.VirtualProtectEx(j.h, j.va(v), len(d), 0x40, C.byref(viejo)); j.pon(j.va(v), d)

def estado(j):
    e = json.loads(guardado(j).read_text())
    if e['pid'] != j.pid: raise SystemExit('Falta instalar en esta copia')
    return e

def ver(j, callar=(0xfd7,)):
    e = estado(j); n = j.u32(e['m']+0x800); out = []
    for i in range(max(e['visto'], n-ENTRADAS), n):
        a = e['m'] + 0x1000 + (i % ENTRADAS)*TAM; id, l = struct.unpack('<2I', j.lee(a, 8))
        if id not in callar: out.append((id, l, j.lee(a+8, min(l, TAM-8))))
    e['visto'] = n; guardado(j).write_text(json.dumps(e)); return out

def mandar(j, id, datos, directo=False):
    """Por defecto va como un clic (orden de jugador); directo=True se la da ya a la simulacion."""
    m = estado(j)['m']
    j.pon(m + 0x1000 + ENTRADAS*TAM, datos); j.pon(m+0x80C, struct.pack('<2I', id, len(datos))); j.pon(m+0x808, struct.pack('<I', 2 if directo else 1))
    fin = time.time() + 10                               # con mucha batalla y a x10, un fotograma puede tardar mas de uno
    while time.time() < fin:
        time.sleep(.0005)
        if not j.u32(m+0x808): return
    raise SystemExit('La copia no ha recogido la orden')

def varias(j, ordenes):
    """Como mandar(), pero todas [(id, datos)] en el mismo fotograma: elegir a 60 unidades una a una tardaria mas de un segundo."""
    m = estado(j)['m']; lista = m + 0x1000 + ENTRADAS*TAM + 0x2000
    for k in range(0, len(ordenes), 160):                    # caben 170 de 48 bytes
        L = ordenes[k:k+160]; j.pon(lista, struct.pack('<I', len(L)) + b''.join(struct.pack('<2I', i, len(d)) + d.ljust(40, b'\0') for i, d in L)); llamar(j, m + 0x600 - j.base + 0x400000, j.u32(m+0x804), lista)

def difundir(j, id, datos):
    """La reparte el anfitrion a todos los PC de la partida, y a el mismo: asi nadie se descuadra."""
    m = estado(j)['m']; anf = j.u32(m+0x814)
    if not anf: raise SystemExit('Esta copia no es la anfitriona, o aun no ha empezado')
    buf = m + 0x1000 + ENTRADAS*TAM + 0x400; j.pon(buf, datos); llamar(j, 0x661440, anf, id, buf, len(datos))

def llamar(j, funcion, objeto, *args):
    """Llama a una funcion del juego desde su propio hilo (convencion thiscall) y devuelve lo que responde."""
    m = estado(j)['m']; buz = m + 0x1000 + ENTRADAS*TAM
    j.pon(buz, struct.pack('<3I', j.va(funcion), objeto, len(args)) + b''.join(struct.pack('<I', a & 0xFFFFFFFF) for a in args)); j.pon(m+0x808, struct.pack('<I', 3))
    fin = time.time() + 10
    while time.time() < fin:
        time.sleep(.0005)                                # cada llamada espera un fotograma y un turno hace unas veinte
        if not j.u32(m+0x808): return j.u32(buz+256)
    raise SystemExit('La copia no ha contestado')

if __name__ == '__main__':
    if sys.argv[1] in '23': j = Juego('SpellPrue' + sys.argv[1]); del sys.argv[1]      # «ordenes.py 2 ver» mira la segunda copia
    else: j = Juego()
    q = sys.argv[1]
    if q == 'instalar': instalar(j)
    elif q == 'ver':
        for id, l, d in ver(j): print(f'{"  recibe" if id < 0x10000 else "pide    " if id < 0x20000 else " reparte"} {id & 0xFFFF:x} {l:4} {d[:60].hex(" ")}')
    elif q == 'mandar': mandar(j, int(sys.argv[2], 16), bytes.fromhex(sys.argv[3])); print('enviada')
