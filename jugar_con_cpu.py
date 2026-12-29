"""Elige que puestos lleva una persona y cuales la CPU, y empieza la partida en la copia de SpellForce.

Doble clic (o python jugar_con_cpu.py): ventana con los cuatro puestos.
Para pruebas:  python jugar_con_cpu.py --cpu elfo orco oscuro [--personas 1] [--segundos 60] [--velocidad 10]
Con --personas 0 y las cuatro razas en --cpu juegan las maquinas solas: una lleva al personaje de quien crea la partida.
"""
import argparse, pathlib, queue, re, socket, struct, subprocess, sys, threading, time
AQUI = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(AQUI / 'herramientas'))
if not (AQUI / 'juego_prueba/SpellForce.exe').exists(): sys.exit('Falta instalar: abre INSTALAR.bat.  /  Not installed yet: open INSTALAR.bat.')
import avatares, campamentos, cpu, ordenes as o
PUESTOS = {'humano': 'Humanos (arriba a la izquierda)', 'elfo': 'Elfos (abajo a la izquierda)', 'orco': 'Orcos (arriba a la derecha)', 'oscuro': 'Elfos oscuros (abajo a la derecha)'}
COPIA = AQUI / 'juego_prueba'

def poner_salida(raza, faccion=None):
    """El puesto de quien crea la partida y el mapa se leen de config.lua al abrir el juego. Sin faccion, la de Liannon."""
    r, f = cpu.RAZAS[raza], COPIA / 'config.lua'; t = f.read_text('latin1'); i = t.index('LANHost')
    t2 = re.sub(r'\n\s*Alliance = \d+,', '', t[i:]); t2 = re.sub(r'StartX = \d+', f"StartX = {r['salida'][0]}", t2); t2 = re.sub(r'StartY = \d+', f"StartY = {r['salida'][1]},\n\tAlliance = {r['equipo']}", t2)
    t2 = re.sub(r'MapName = "\w+"', f'MapName = "Luz_contra_Oscuridad_{faccion or 'Liannon'}"', t2)
    f.write_text(t[:i] + t2, 'latin1')

def faccion_puesta(): return next((x for x in campamentos.FACCIONES if f'Luz_contra_Oscuridad_{x}"' in (COPIA / 'config.lua').read_text('latin1')), None)

def abrir(yo, faccion=None):
    for f in (COPIA / 'script').glob('orden_*.lua'): f.unlink()
    poner_salida(yo, faccion); subprocess.Popen([str(COPIA / 'SpellForce.exe'), '-window', '-nocursorclip'], cwd=COPIA)

SIN_RED = 'el PC no tiene conexión de red. El juego la necesita para crear la partida, aunque juegues solo, y sin ella se cierra. Conéctate y vuelve a abrir el juego'
def hay_red():
    """Si el PC tiene una direccion propia. No envia nada. Preguntar por la ruta no vale: con el wifi caido Windows seguia contestando que si."""
    try: return any(not ip.startswith(('127.', '169.254.', '0.')) for ip in socket.gethostbyname_ex(socket.gethostname())[2])
    except OSError: return False

class Motor:
    conquistar = True
    def __init__(s, avisar=lambda t: print(t, flush=True)): s.avisar, s.parar, s.cerebros, s.partida = avisar, False, [], None
    def preparar(s, nueva=True, tipo=None):
        """Con el juego en el menu: crea la partida. Desde aqui se puede unir otra gente."""
        if not hay_red(): raise SystemExit(SIN_RED)
        s.j = o.Juego(); o.instalar(s.j); o.ver(s.j); t = avatares.TIPOS[tipo or avatares.DE_LA_CPU['humano']]
        (COPIA / 'figure_template/FT_Avatar.des').write_bytes(avatares.plantilla(t, avatares.Equipo().ropa(t, avatares.NIVELES[0])))       # habilidades, hechizos y ropa basica de ese tipo
        if nueva: cpu.pregunta('AppMenu:LANConHostInit() AppMenu:LANConImportFigureTemplate("figure_template\\\\FT_Avatar.des")', espera=20)
        # La consola crea la red sin la marca de cooperativo (la sala del juego si la pone), y sin ella el «Si» del portal de salida no hace nada en este PC
        red = s.j.u32(s.j.u32(cpu.donde_menu() + 0x48) + 0x38)
        if red: s.j.pon(red + 0x34, struct.pack('<I', 1))
        s.avisar('Partida creada. Si falta gente, que se una ahora.')
    def empezar(s, cpus, personas=1, velocidad=1, tipos={}):
        """Empieza, mira que puestos han ocupado las personas y mete a la CPU en los que le tocan y siguen libres."""
        hilo = threading.Thread(target=lambda: cpu.pregunta('AppMenu:LANConHostStartGame()', espera=60)); hilo.start(); altas, fin, tope = [], time.time() + 60, None
        while time.time() < fin and len(altas) < max(1, personas) and (not tope or time.time() < tope):       # tras la primera persona, 8 segundos para las demas
            try: altas += [d for i, _, d in o.ver(s.j) if i == 0xfb0]
            except OSError: raise SystemExit('el juego se ha cerrado al crear la partida' + ('. Vuelve a abrirlo' if hay_red() else ': ' + SIN_RED))
            time.sleep(.1)
            if altas and not tope: tope = time.time() + 8
        if not altas: raise SystemExit('la partida no ha empezado')
        s.meter(altas, cpus, personas, tipos); hilo.join(); s.nombrar(); s.apuntar(altas)
        if velocidad != 1: s.partida.pausa = .02; cpu.pregunta(f'AppSession:SetTimeMultiplier({velocidad})')
        s.avisar(f'En marcha: {min(personas, len(altas))} persona(s) y {len(s.cerebros)} CPU.')
    def meter(s, altas, cpus, personas=1, tipos={}):
        """altas: las ordenes fb0 de las personas. La CPU entra en los puestos pedidos que sigan libres."""
        ocupados = [struct.unpack_from('<2H', d, 4) for d in altas]; s.partida = cpu.Partida(s.j); s.partida.avisar, s.partida.solo, s.partida.faccion = s.avisar, personas <= 1, faccion_puesta()
        s.partida.tipos = {struct.unpack_from('<I', d)[0]: avatares.de_habilidades(d[123:153]) for d in altas}      # el de cada persona sale de lo que sabe hacer su personaje
        s.partida.ficha_alta, s.partida.conquistar = altas[0], s.conquistar
        s.partida.anfitrion = struct.unpack_from('<I', altas[0])[0] if personas else None
        for n, raza in enumerate(cpus):
            tipo = avatares.TIPOS[tipos.get(raza) or avatares.DE_LA_CPU[raza]]
            if cpu.RAZAS[raza]['salida'] in ocupados and not personas: s.cerebros.append(cpu.Cerebro(s.partida, raza, struct.unpack_from('<I', altas[0])[0], altas[0], s.partida.tipos[struct.unpack_from('<I', altas[0])[0]])); continue
            if cpu.RAZAS[raza]['salida'] in ocupados: s.avisar(f'{PUESTOS[raza]}: ya hay una persona, no pongo CPU'); continue
            s.cerebros.append(cpu.Cerebro(s.partida, raza, 210 + n, altas[0], tipo))
    def apuntar(s, altas):
        gente = {struct.unpack_from('<I', d)[0]: (d[15:95].decode('utf-16le').split('\0')[0], d[225]) for d in altas} | {c.id_global: (f'CPU {c.raza}', c.equipo) for c in s.cerebros}
        if len({e for _, e in gente.values()}) < 2: return                              # sin rivales no hay nada que ganar
        fin = time.time() + 15
        while time.time() < fin and len(s.partida.heroes) < len(gente): s.partida.mirar(); time.sleep(.2)       # que hayan nacido todos
        s.menu = cpu.apuntar(s.j, [(g, *n) for g, n in gente.items()])
    def nombrar(s):
        for c in s.cerebros: c.dice = lambda t, c=c: s.avisar(f'[{c.raza}] {t}')
    def jugar(s, segundos=None):
        fin = time.time() + segundos if segundos else None
        cpu.jugar(s.partida, s.cerebros, lambda: not s.parar and (not fin or time.time() < fin))
        if s.partida.saliendo(): s.avisar('Has salido por el portal: la partida ha terminado.')
        for c in s.cerebros:
            if hasattr(c, 'bienes'): c.resumen()

def ventana():
    import tkinter as tk; from tkinter import ttk, scrolledtext
    v = tk.Tk(); v.title('SpellForce: quién lleva cada puesto (recomendado para héroes de nivel 20 a 25)'); v.geometry('840x600'); quien, clase, motor = {}, {}, Motor()
    for i, (raza, texto) in enumerate(PUESTOS.items()):
        ttk.Label(v, text=texto).grid(row=i, column=0, padx=12, pady=6, sticky='w'); q = quien[raza] = tk.StringVar(value='Yo' if i == 0 else 'CPU')
        ttk.Combobox(v, textvariable=q, values=['Yo', 'Otra persona', 'CPU', 'Nadie'], state='readonly', width=13).grid(row=i, column=1, padx=6); clase[raza] = tk.StringVar(value=avatares.DE_LA_CPU[raza])
        ttk.Combobox(v, textvariable=clase[raza], values=list(avatares.TIPOS), state='readonly', width=38).grid(row=i, column=2, padx=6)
    ttk.Label(v, text='El tipo de avatar decide sus habilidades, sus hechizos y lo que le dan los cofres. El de «Otra persona» sale de su propio personaje.').grid(row=4, column=0, columnspan=3, padx=12, sticky='w')
    caja = scrolledtext.ScrolledText(v, height=14, width=94, state='disabled'); caja.grid(row=9, column=0, columnspan=3, padx=12, pady=8)
    cola = queue.SimpleQueue(); motor.avisar = avisar = cola.put          # los hilos solo dejan el mensaje; lo escribe la ventana
    def escribir():
        while not cola.empty(): caja.config(state='normal'); caja.insert('end', cola.get() + '\n'); caja.see('end'); caja.config(state='disabled')
        v.after(200, escribir)
    escribir()
    def en_hilo(f):
        def g():
            try: f()
            except (Exception, SystemExit) as e: avisar(f'No ha podido ser: {e}')
        threading.Thread(target=g, daemon=True).start()
    def anfitrion():
        yo = [r for r, q in quien.items() if q.get() == 'Yo']; puestos = [q.get() for q in quien.values()]
        return yo if yo or 'Otra persona' in puestos else [r for r, q in quien.items() if q.get() == 'CPU'][:1]      # solo maquinas: partida de prueba
    def paso1():
        yo = anfitrion()
        if len(yo) != 1: avisar('Marca «Yo» en un puesto, y solo en uno. Para ver jugar a las máquinas solas, pon CPU en todos.'); return
        abrir(yo[0], centro.get().replace(' ', '_')); avisar('Abriendo el juego. Espera al menú principal y pulsa «2. Crear partida».')
    def paso2(): yo = anfitrion(); en_hilo(lambda t=clase[yo[0]].get() if yo else None: motor.preparar(tipo=t))
    def paso3():
        motor.conquistar = conquista.get()
        tipos = {r: q.get() for r, q in clase.items()}; puestos = {r: q.get() for r, q in quien.items()}; cpus = [r for r, q in puestos.items() if q == 'CPU']; personas = sum(q in ('Yo', 'Otra persona') for q in puestos.values())
        en_hilo(lambda: (motor.empezar(cpus, personas, 1 if personas else 10, tipos), motor.jugar()))      # solo maquinas: a velocidad x10
    centro = tk.StringVar(value='Liannon'); ttk.Label(v, text='Oleadas del centro').grid(row=5, column=0, padx=12, pady=6, sticky='w')
    ttk.Combobox(v, textvariable=centro, values=[x.replace('_', ' ') for x in campamentos.FACCIONES], state='readonly', width=22).grid(row=5, column=1, columnspan=2, padx=6, sticky='w')
    fila = ttk.Frame(v); fila.grid(row=6, column=0, columnspan=3, pady=8)
    ttk.Button(fila, text='1. Abrir el juego', command=paso1).pack(side='left', padx=6)
    ttk.Button(fila, text='2. Crear partida', command=paso2).pack(side='left', padx=6)
    ttk.Button(fila, text='3. Empezar', command=paso3).pack(side='left', padx=6)
    conquista = tk.BooleanVar(value=True)
    ttk.Checkbutton(fila, text='Conquistar bases derrotadas', variable=conquista).pack(side='left', padx=6)
    ordenes = ttk.Frame(v)
    ordenes.grid(row=7, column=0, columnspan=3)
    raza = tk.StringVar(value='elfo')
    unidad = tk.StringVar()
    selector = ttk.Combobox(ordenes, textvariable=raza, values=list(PUESTOS), state='readonly', width=10)
    selector.pack(side='left')
    tropas = ttk.Combobox(ordenes, textvariable=unidad, state='readonly', width=24)
    tropas.pack(side='left')
    def aliado(): return next((q for q in reversed(motor.cerebros) if q.sede == raza.get() and q.capitan is not None), None)      # se elige la base: quien vive en ella puede ser de otra raza
    def actualizar_tropas(*_):
        c = aliado(); hay = [t[1] for t in (c.tropas if c else cpu.RAZAS[raza.get()]['tropas'])]; tropas.config(values=hay)
        if unidad.get() not in hay: tropas.current(0)
    tropas.config(postcommand=actualizar_tropas); selector.bind('<<ComboboxSelected>>', actualizar_tropas)
    actualizar_tropas()
    def ordenar(modo):
        p = motor.partida
        c = aliado()
        if not c or not p or c.capitan != getattr(p, 'jugador_local', None):
            avisar('Solo puedes dirigir las bases que ha conquistado tu avatar.')
            return
        actualizar_tropas(); quien = f'La base {raza.get()}' + (f' (ahora {c.raza})' if c.raza != c.sede else '')
        if modo == 'pedir':
            c.pedido = next(t[0] for t in c.tropas if t[1] == unidad.get())
            avisar(f'{quien} dará prioridad a {unidad.get()} cuando tenga los edificios, recursos y población.')
        else:
            c.refuerzos = modo == 'seguir'
            avisar(f'{quien} ' + ('seguirá a tu avatar.' if c.refuerzos else 'actuará por su cuenta.'))
    for texto, modo in [('Pedir unidad', 'pedir'), ('Seguirme', 'seguir'), ('Autónomo', 'libre')]:
        ttk.Button(ordenes, text=texto, command=lambda m=modo: ordenar(m)).pack(side='left', padx=4)
    ttk.Label(v, text='Al caer la piedra y el monumento, la base se destruye y revive con tu raza (o con la suya, si la recuperan sus hermanos). Dirige aquí a tus aliados conquistados.').grid(row=8, column=0, columnspan=3)
    v.protocol('WM_DELETE_WINDOW', lambda: (setattr(motor, 'parar', True), v.destroy())); v.mainloop()

if __name__ == '__main__':
    if len(sys.argv) == 1: ventana(); sys.exit()
    a = argparse.ArgumentParser(); a.add_argument('--tipo', choices=avatares.TIPOS); a.add_argument('--cpu', nargs='*', choices=PUESTOS, default=[]); a.add_argument('--segundos', type=float); a.add_argument('--velocidad', type=int, default=1)
    a.add_argument('--yo', choices=PUESTOS); a.add_argument('--centro', choices=campamentos.FACCIONES); a.add_argument('--solo-salida', action='store_true'); a.add_argument('--esperar', type=float, default=0); a.add_argument('--personas', type=int, default=1); a = a.parse_args()
    if a.solo_salida: poner_salida(a.yo, a.centro); print('salida puesta:', a.yo); sys.exit()
    m = Motor(); m.preparar(tipo=a.tipo); time.sleep(a.esperar); m.empezar(a.cpu, a.personas, a.velocidad); m.jugar(a.segundos)
