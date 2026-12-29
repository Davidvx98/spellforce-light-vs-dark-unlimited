"""Prepara tu propia copia de SpellForce para jugar «Light vs Dark - Unlimited». Doble clic en INSTALAR.bat.

    python instalar.py ["carpeta de SpellForce"] [--si]        (--si: no preguntar)

Lee la instalacion de Steam, pero no cambia nada en ella. Todo se escribe en esta carpeta, en juego_prueba/.
Se puede repetir cuando haga falta (por ejemplo, si mueves la carpeta): lo que ya esta copiado no se copia otra vez.
"""
import hashlib, pathlib, re, shutil, subprocess, sys

RAIZ = pathlib.Path(__file__).resolve().parent; COPIA = RAIZ / 'juego_prueba'; MOD = 'Luz_contra_Oscuridad'; NOMBRE = 'Spellforce Platinum Edition'
# La unica version que conoce el programa: {archivo: (SHA-256 del original, SHA-256 tras cambiarle el nombre)}
PROGRAMAS = {'SpellForce.exe': ('6e82cf2dabab572dcc77403ab5643371fb8afce648cf2e575acfc96ae6ddec44', '6b28444becc4f8e98333612f47ebf0b883e916f6309d01090433070991846b72'),
             'SpellForce_mod.exe': ('c9db228769e9d759feaff9476e1d2d9b66fc3f194ea8a66be396dadcf746396d', '242fa52d0ec04881730c757c57d3ca82fbcfce249097e043d8a03f9e1dc67612')}
DATOS = 'bc15242a00b8aba222defc3a34336049492d5852d47d7969cf29b1120c830ad2'      # data/GameData.cff
NOMBRE_PROPIO = 0x78E260                                 # donde pone «SpellForce» en el programa: con otro nombre, la copia guarda en Documents\SpellPrueb y no toca tus partidas
SIN_COPIAR = {'editor', 'manual', 'modding', 'videos', 'mod'}      # no hacen falta para jugar; los otros mods se quedan fuera
RED = '''
LANHost =
{
	Group = 0,
	PeerName = "Host",
	SessionName = "LightVsDark",
	MapName = "Luz_contra_Oscuridad_Liannon",
	MaxPlayers = 4,
	DifficultyLvl = 0,
	StartX = 91,
	StartY = 404,
	Alliance = 0,
}
'''

def di(es, en): print('\n' + es + '\n  [EN] ' + en, flush=True)
def fin(es, en): di(es, en); sys.exit(1)
def suma(f, tipo='sha256'): return hashlib.new(tipo, f.read_bytes()).hexdigest()

def buscar():
    """La carpeta de SpellForce en cualquiera de las bibliotecas de Steam, o None."""
    import winreg
    for raiz, clave, valor in ((winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam', 'SteamPath'), (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Valve\Steam', 'InstallPath'), (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Valve\Steam', 'InstallPath')):
        try:
            with winreg.OpenKey(raiz, clave) as k: steam = pathlib.Path(winreg.QueryValueEx(k, valor)[0])
        except OSError: continue
        for biblioteca in [steam] + bibliotecas(steam / 'steamapps/libraryfolders.vdf'):
            if (biblioteca / 'steamapps/common' / NOMBRE / 'SpellForce.exe').is_file(): return biblioteca / 'steamapps/common' / NOMBRE

def bibliotecas(vdf):
    """Las carpetas apuntadas en libraryfolders.vdf, en el formato nuevo ("path") y en el antiguo ("1", "2"...)."""
    if not vdf.is_file(): return []
    return [pathlib.Path(r.replace('\\\\', '\\')) for r in re.findall(r'"(?:path|\d+)"\s+"([^"]*[\\/][^"]*)"', vdf.read_text('utf-8', 'replace'))]

def elegir(juego):
    while True:
        if juego and (juego / 'SpellForce.exe').is_file(): return juego
        di('No encuentro SpellForce. Escribe su carpeta (en Steam: clic derecho en el juego > Administrar > Ver archivos locales), o nada para salir.',
           'SpellForce not found. Type its folder (in Steam: right-click the game > Manage > Browse local files), or nothing to quit.')
        r = input('> ').strip().strip('"')
        if not r: sys.exit(1)
        juego = pathlib.Path(r)

def revisar(juego):
    for n, bien in [(n, a) for n, (a, _) in PROGRAMAS.items()] + [('data/GameData.cff', DATOS)]:
        f = juego / n
        if not f.is_file() or suma(f) != bien:
            fin(f'{f} no es de la version que conoce el programa, y con otra no funcionaria. En Steam: clic derecho en el juego > Propiedades > Betas > elige «publictest». Cuando termine de descargar, comprueba tambien la integridad de los archivos, abre el juego una vez y repite.',
                f'{f} is not from the version this mod knows, and it would not work with another one. In Steam: right-click the game > Properties > Betas > choose "publictest". When the download ends, also verify the integrity of the files, open the game once and try again.')
    if not (juego / 'config.lua').is_file(): fin('Abre el juego una vez desde Steam, llega al menu, cierralo y repite: falta su archivo de ajustes.', 'Open the game once from Steam, get to the menu, close it and try again: its settings file is missing.')

def archivos(juego):
    """[(original, destino)] de lo que falta por copiar. Los dos programas y los ajustes van aparte."""
    todo = [(f, COPIA / f.relative_to(juego)) for d in juego.iterdir() if d.name.lower() not in SIN_COPIAR for f in (d.rglob('*') if d.is_dir() else [d]) if f.is_file() and f.name not in PROGRAMAS and f != juego / 'config.lua']
    igual = lambda a, b: b.is_file() and a.stat().st_size == b.stat().st_size and abs(a.stat().st_mtime - b.stat().st_mtime) <= 2      # 2: algunos discos solo apuntan segundos pares
    return [(a, b) for a, b in todo if not igual(a, b)]

def copiar(falta, total):
    hecho = 0
    for a, b in falta:
        b.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(a, b); hecho += a.stat().st_size
        print(f'\r{hecho * 100 // max(total, 1):3} %', end='', flush=True)

def programas(juego):
    """El mismo programa con otro nombre propio, de 10 letras como el suyo."""
    for n, (_, bien) in PROGRAMAS.items():
        b = (juego / n).read_bytes(); assert b[NOMBRE_PROPIO:NOMBRE_PROPIO+11] == b'SpellForce\0'
        b = b[:NOMBRE_PROPIO] + b'SpellPrueb' + b[NOMBRE_PROPIO+10:]; assert hashlib.sha256(b).hexdigest() == bien
        if not (COPIA / n).is_file() or (COPIA / n).read_bytes() != b: (COPIA / n).write_bytes(b)

def ajustes(juego):
    """Tus ajustes de imagen y sonido, y los datos de la partida, que luego cambia jugar_con_cpu.py. Si la copia ya los tiene, se respetan."""
    f = COPIA / 'config.lua'
    if f.is_file() and '\nLANHost =' in f.read_text('latin1'): return
    f.write_text(re.sub(r'\nLANHost\s*=\s*\{.*?\n\}', '', (juego / 'config.lua').read_text('latin1'), flags=re.S) + RED, 'latin1')

def lista(carpeta):
    """La lista de mods del juego con este activado, como la escribe su lanzador."""
    a, d = carpeta / 'assets.pak', carpeta / 'data.cff'
    return f'''[ModData]
{{
	[AvailableMods]
	{{
		NumOfMods = 1
		[M0]
		{{
			Name = "{carpeta.name.replace('_', ' ')}"
			Location = "{carpeta}"
			AssetsSize = {a.stat().st_size}
			AssetsMD5 = "{suma(a, 'md5')}"
			DataSize = {d.stat().st_size}
			DataMD5 = "{suma(d, 'md5')}"
		}}
	}}
	
	[InstalledMods]
	{{
		NumOfMods = 1
		[M0]
		{{
			ID = 0
		}}
	}}
	
}}
'''

def mod():
    """El mod, activado, y sus mapas sueltos, que el programa tambien los lee."""
    import sfpak
    d = COPIA / 'mod' / MOD; shutil.copytree(RAIZ / 'mod' / MOD, d, dirs_exist_ok=True); (d.parent / 'config.des').write_text(lista(d), 'mbcs', newline='\r\n')
    pak = (d / 'assets.pak').read_bytes(); mapas = COPIA / 'map/lan'; mapas.mkdir(parents=True, exist_ok=True)
    for nombre, sitio, tam in sfpak.entries(d / 'assets.pak'): (mapas / pathlib.PureWindowsPath(nombre).name).write_bytes(pak[sitio:sitio+tam])
    (COPIA / 'script').mkdir(exist_ok=True); shutil.copy(RAIZ / 'herramientas/consola/conuserinit.lua', COPIA / 'script')

def main():
    if sys.platform != 'win32' or sys.version_info < (3, 12): fin('Hace falta Windows y Python 3.12 o mas nuevo: https://www.python.org/downloads/', 'Windows and Python 3.12 or newer are needed: https://www.python.org/downloads/')
    try: import tkinter
    except ImportError: fin('A tu Python le falta tkinter (la ventana). Reinstalalo marcando «tcl/tk and IDLE».', 'Your Python has no tkinter (the window). Reinstall it with "tcl/tk and IDLE" ticked.')
    try: str(RAIZ).encode('mbcs', 'strict')
    except UnicodeEncodeError: fin(f'El juego no entiende algunas letras de {RAIZ}. Mueve esta carpeta a una ruta sencilla, como C:\\LightVsDark, y repite.', f'The game cannot read some letters of {RAIZ}. Move this folder to a simple path such as C:\\LightVsDark and try again.')
    sys.path.insert(0, str(RAIZ / 'herramientas')); pide = [x for x in sys.argv[1:] if x != '--si']
    juego = elegir(pathlib.Path(pide[0]) if pide else buscar()); di(f'SpellForce: {juego}', 'Checking the version...'); revisar(juego)
    falta = archivos(juego); total = sum(a.stat().st_size for a, _ in falta); libre = shutil.disk_usage(RAIZ).free
    di(f'Voy a copiar {total / 1e9:.1f} GB en {COPIA} (libres: {libre / 1e9:.1f} GB). Tu juego de Steam no se toca.', f'About to copy {total / 1e9:.1f} GB to {COPIA} (free: {libre / 1e9:.1f} GB). Your Steam game is not changed.')
    if libre < total + 1e9: fin('No hay sitio: tiene que sobrar 1 GB.', 'Not enough space: 1 GB must be left over.')
    if '--si' not in sys.argv and input('¿Sigo? / Continue? (s/y = si/yes) ').strip().lower()[:1] not in ('s', 'y'): sys.exit(1)
    COPIA.mkdir(exist_ok=True)
    try: copiar(falta, total); programas(juego); ajustes(juego); mod()
    except PermissionError as e: fin(f'Windows no deja escribir {e.filename}. Cierra la copia del juego si esta abierta, y no pongas esta carpeta dentro de «Archivos de programa».', f'Windows does not allow writing {e.filename}. Close the copy of the game if it is open, and do not keep this folder inside "Program Files".')
    di('Comprobando...', 'Checking the result...'); assert not archivos(juego)
    for orden in (['avatares.py', 'personajes'], ['test_cpu.py']):      # hace las fichas de personaje con los datos de tu juego y pasa las pruebas del programa
        r = subprocess.run([sys.executable, str(RAIZ / 'herramientas' / orden[0])] + orden[1:], capture_output=True, text=True, errors='replace')
        if r.returncode: print(r.stdout, r.stderr); fin(f'Algo ha salido mal en {orden[0]}. Copia el texto de arriba si pides ayuda.', f'Something went wrong in {orden[0]}. Copy the text above if you ask for help.')
    di('Listo. Para jugar, abre JUGAR.bat.', 'Done. To play, open JUGAR.bat.')

if __name__ == '__main__': main()
