"""Regresiones sin abrir SpellForce. Ejecutar python herramientas/test_cpu.py."""
import math
import struct
import unittest
from types import SimpleNamespace as Datos
from unittest.mock import patch

import cpu
from campamentos import Campamentos, GUARIDA
from cofres import Cofre
from conquistas import Conquistas
from vision import VistaEquipo, Vision, RADIO


def unidad(i, n, sitio, tipo=1):
    x, y = sitio
    return cpu.Unidad(f'{i},{n},{tipo},1,{x},{y},216,15,1,0,0,0')


OESTE, ESTE = sorted(i + cpu.primer_puesto(cpu.trozos(cpu.MAPA)) for i, q in enumerate(struct.iter_unpack('<3H3x', cpu.trozos(cpu.MAPA)[30])) if q[2] == 777)      # los numeros de los dos monumentos de heroe dependen del mapa

class PruebaCPU(unittest.TestCase):
    def setUp(self):
        self.mapa = cpu.trozos(cpu.MAPA)
        p = self.p = cpu.Partida(None)
        p.reloj, p.jug, p.bienes = 1300, 0, {1: {1: 9000}, 3: {1: 25}}
        p.heroes = {1: 10, 3: 30, 4: 40}
        p.unidades = {10: unidad(10, 1, (80, 412)), 30: unidad(30, 3, (431, 412)),
                      40: unidad(40, 4, (431, 99)), 11: unidad(11, 1, (0, 0))}
        p.cofres = Datos(cerrados={7: Datos(sitio=(80, 412))})
        p.edificios = [cpu.Edificio('1,1,13,0,80,412')]
        p.puestos = {1: [cpu.Puesto(3270, 771, 80, 412)], 3: [], 4: []}
        self.v = VistaEquipo(self.mapa, p.cofres.cerrados)
        self.actualizar()

    def actualizar(self):
        self.v.actualizar(self.p, {3, 4}, {1: self.p.bases['humano']})

    def cerebro(self, raza):
        n = 3 if raza == 'orco' else 4
        c = cpu.Cerebro(self.p, raza, n, struct.pack('<I', n), None)
        c.p, c.jugador, c.heroe, c.dice = self.v, n, n*10, lambda _: None
        c.mirar_vacio()
        c.tropa = {i: unidad(i, n, c.base) for i in range(100, 100+cpu.OLA_MINIMA)}
        c.equipo_cpu, c.niveles = [c], set()
        return c

    def test_oculto_visible_oculto(self):
        v = self.v
        self.p.cofres.cerrados.clear()
        self.actualizar()
        self.assertIn(7, v.cofres)
        self.assertFalse(v.edificios or v.puestos[1])
        self.assertEqual(set(v.unidades), {30, 40})
        self.assertNotIn(1, v.bienes)
        self.assertNotIn(1, v.heroes)
        self.p.unidades[42] = unidad(42, 4, (81, 412))
        self.actualizar()
        self.assertTrue(v.edificios and v.puestos[1])
        self.assertIn(10, v.unidades)
        self.assertNotIn(11, v.unidades)
        self.assertNotIn(7, v.cofres)
        del self.p.unidades[42]
        self.actualizar()
        self.assertFalse(v.edificios or v.puestos[1])
        self.assertNotIn(10, v.unidades)

    def test_radio_y_obstaculos(self):
        v = Vision({2: b'abc' + bytes([1])*512**2, 3: bytes(28)})
        v.agregar((98, 100))
        self.assertTrue(v.ve((98+RADIO, 100)))
        self.assertFalse(v.ve((99+RADIO, 100)))
        v.obstaculos = bytearray(v.obstaculos)
        v.obstaculos[100*512+100] = 1
        self.assertFalse(v.ve((102, 100)))
        self.assertFalse(v.ve((0, 0)))

    def test_vision_de_edificios_y_puestos(self):
        self.p.edificios.append(cpu.Edificio('2,4,102,1,81,412'))
        self.actualizar()
        self.assertNotIn(10, self.v.unidades)
        self.p.edificios[-1].obra = 0
        self.actualizar()
        self.assertIn(10, self.v.unidades)
        self.p.edificios.pop()
        self.p.puestos[3].append(cpu.Puesto(ESTE, 777, 268, 255))
        self.p.unidades[10] = unidad(10, 1, (271, 255))
        self.actualizar()
        self.assertIn(10, self.v.unidades)
        self.p.puestos[3].clear()
        self.actualizar()
        self.assertNotIn(10, self.v.unidades)

    def test_ataque_a_torre_no_es_una_baja(self):
        texto = ('T 25\nJ 3 30\n'
                 'U 30,3,0,42,270,255,900,30,1,7,90,66;'
                 '31,3,555,42,271,255,180,15,1,7,0,35;'
                 '32,0,985,142,273,255,175,15,0,7,0,35;\n'
                 'A 354,140,140;\nC 7,0,123,0,273,255;\n')
        with patch.object(cpu, 'pregunta', return_value=texto), patch.object(self.p, 'mirar_puestos', return_value={}):
            self.p.mirar()
        self.assertEqual(set(self.p.unidades), {30, 31})

    def test_no_persigue_cofres_del_centro_solo(self):
        c = self.cerebro('oscuro')
        self.v.cofres = {7: Cofre(7, 2954, 267, 229), 8: Cofre(8, 2954, 244, 229)}
        c.enemigos = [0, 1]
        with patch.object(cpu, 'andar') as andar:
            self.assertFalse(c.a_por_cofres(self.v.unidades[c.heroe]))
            andar.assert_not_called()
            c.tropa[110] = unidad(110, 4, (268, 229))
            self.assertTrue(c.a_por_cofres(self.v.unidades[c.heroe]))
            self.assertEqual(andar.call_args.args[-2:], (269, 227))

    def test_guarida_no_revela_jefe(self):
        c = self.cerebro('orco')
        self.v.hay_campamentos = True
        self.p.unidades[50] = unidad(50, 0, (511-GUARIDA[0], GUARIDA[1]), 2778)
        self.actualizar()
        self.assertNotIn(50, self.v.unidades)
        c.mio = 15000
        self.assertTrue(c.a_por_el_jefe([c]))
        c.visto['juntos'] = 1
        with patch.object(c, 'lanzar') as lanzar, patch.object(c, 'ir') as ir:
            c.con_el_jefe(c.tropa, [], c.base)
            lanzar.assert_not_called()
            self.assertEqual(ir.call_args.args[1], c.guarida())
        self.assertFalse(self.v.jefe_vencido)

    def test_oleada_neutral_no_persigue_a_distancia(self):
        p = self.p
        p.razas = {1: 'humano'}
        p.unidades = {10: unidad(10, 1, (120, 412)), 51: unidad(51, 0, (81, 412), 657)}
        p.puestos[1] = [cpu.Puesto(ESTE, 777, 268, 255)]
        campos = Campamentos(p, 'Goblins')
        campos.empezado = campos.salieron = True
        campos.campos[0].vivos[51] = 1
        self.assertEqual(campos.victimas({1: 0}, 0), {1: (80, 412)})
        with patch.object(campos, 'atacar') as atacar, patch.object(campos, 'ir') as ir, patch.object(campos, 'enemistar'):
            campos.turno({1: 0})
            atacar.assert_not_called()
            ir.assert_not_called()

    def test_explorar_sin_ver_la_base(self):
        c = self.cerebro('oscuro')
        c.mio = 5000
        c.salir([c], [], lambda _: 0)
        self.assertEqual((c.fase, c.blanco), ('marcha', 1))

    def test_defensas_recordadas_sin_rastrear(self):
        v = self.v
        sitio = (268, 255)
        self.assertEqual(v.estimar(sitio, 0, 4000), 4000)
        self.assertEqual(v.estimar(sitio, 15000, 4000), 15000)
        self.assertEqual(v.estimar(sitio, 0, 4000), 15000)
        v.reloj += 121
        self.assertEqual(v.estimar(sitio, 0, 4000), 4000)

    def test_no_ataca_extractor_a_ciegas(self):
        c = self.cerebro('orco')
        c.enemigos = [0, 1]
        self.p.edificios.append(cpu.Edificio('17,1,16,0,192,365'))
        self.actualizar()
        self.v.recordar_explotaciones(cpu.EXTRACTORES)
        self.assertFalse(self.v.explotaciones)
        self.p.unidades[42] = unidad(42, 4, (193, 365))
        self.actualizar()
        self.v.recordar_explotaciones(cpu.EXTRACTORES)
        c.mio = 7000
        c.salir([c], [], lambda _: 0)
        self.assertEqual(c.escala, (192, 365))
        with patch.object(c, 'lanzar') as lanzar, patch.object(c, 'ir') as ir:
            c.atacar_recurso(c.tropa, c.base, [], lambda _: 0)
            self.assertEqual(lanzar.call_args.args[2].id, 17)
            del self.p.unidades[42]
            self.p.edificios.pop()
            self.actualizar()
            self.v.recordar_explotaciones(cpu.EXTRACTORES)
            c.atacar_recurso(c.tropa, c.base, [], lambda _: 0)
            ir.assert_called_once()
            self.assertEqual(lanzar.call_count, 1)
            self.p.reloj += 181
            self.actualizar()
            self.v.recordar_explotaciones(cpu.EXTRACTORES)
            self.assertFalse(c.atacar_recurso(c.tropa, c.base, [], lambda _: 0))

    def test_torres_y_escolta(self):
        c = self.cerebro('oscuro')
        c.jugador, c.activo, c.cuartel, c.reclutas = 4, True, 2, 30
        c.casas = [cpu.Edificio('14,4,99,0,318,131'), cpu.Edificio('15,4,89,0,307,194')]
        c.enemigos = [0, 1]
        c.tropa = {i: unidad(i, 4, c.base, 561) for i in range(100, 130)}
        with patch.object(cpu, 'andar'):
            c.vigilar()
        self.assertEqual(len(c.guardias), 5)
        self.assertTrue(set(c.enclaves()) <= set(c.guardias.values()))
        self.assertEqual(len(c.tropa), 25)
        with patch.object(cpu, 'sabe', return_value=True), patch.object(cpu, 'paga', return_value=True), \
                patch.object(cpu, 'cabe', return_value=True), patch.object(cpu, 'construir') as obra:
            for i in range(3):
                c.nueva.clear()
                c.visto.clear()
                self.assertTrue(c.fortificar(lambda *_: [8, 9, 10]))
                x, y = obra.call_args.args[-2:]
                self.assertLessEqual(min(math.dist((x, y), sitio) for sitio in c.enclaves()), 16)
                c.casas.append(cpu.Edificio(f'{20+i},4,102,0,{x},{y}'))
            c.nueva.clear()
            c.visto.clear()
            self.assertFalse(c.fortificar(lambda *_: [8, 9, 10]))
            self.assertEqual(obra.call_count, 3)

    def test_conquista_y_remontada(self):
        p, reg = self.p, Conquistas()
        equipo = {1: 0, 2: 0, 3: 1, 4: 1}
        p.razas = dict(enumerate(cpu.RAZAS, 1))
        def reponer(n):
            base, piedra = p.bases[p.razas[n]]
            p.puestos[n] = [cpu.Puesto(n, 771, *base), cpu.Puesto(n+100, 769, *piedra)]
            reg.registrar(p, equipo)
        for n in equipo: reponer(n)
        p.puestos[2].pop()
        self.assertFalse(reg.opciones(p, equipo))
        p.unidades[20] = unidad(20, 2, (80, 99))
        p.unidades[40] = unidad(40, 4, (82, 99))
        # Los elfos caen ante el oscuro (4), que se queda alli; luego la recuperan los suyos y vuelve a ser elfa.
        for n, nuevo, esperado, pueblo in ((2, 5, [1,3], 'oscuro'), (5, 6, [2,2], 'elfo'), (3, 7, [3,1], None)):
            p.puestos[n] = [cpu.Puesto(ESTE, 777, 268, 255)]
            alta = reg.elegir(p, equipo, reg.opciones(p, equipo), set(equipo))
            self.assertEqual(alta.equipo, 1-equipo[n])
            if pueblo: self.assertEqual((alta.raza, alta.pueblo), ('elfo', pueblo))
            else: self.assertIn(alta.pueblo, ('humano', 'elfo'))
            if n == 2: self.assertEqual(alta.capitan, 4)
            self.assertFalse(reg.opciones(p, equipo))
            p.razas[nuevo], p.pueblos[nuevo], equipo[nuevo] = alta.raza, alta.pueblo, alta.equipo
            reg.confirmar(nuevo)
            reponer(nuevo)
            lados = [equipo[j] for j in reg.titulares.values()]
            self.assertEqual([lados.count(i) for i in (0, 1)], esperado)
        p.puestos[4] = []
        self.assertFalse(reg.opciones(p, equipo))

    def test_eliminado_y_animales(self):
        p, dado = self.p, []
        p.conquistas = Conquistas(); p.conquistas.retirados = {1}; p.reloj = 900; p.puestos = {3: [1]}
        p.edificios = [cpu.Edificio('7,1,14,0,60,400,300'), cpu.Edificio('8,3,67,0,440,400,300')]
        p.unidades = {11: unidad(11, 1, (60, 400)), 30: unidad(30, 3, (62, 401))}
        with patch.object(cpu.o, 'difundir', lambda j, q, d: dado.append((q, d))), patch.object(cpu.o, 'mandar', lambda j, q, d: dado.append((q, d))):
            cpu.rematar(p, {1, 3}); cpu.rematar(p, {1, 3})
        self.assertEqual([(0xfad, struct.pack('<H', 7)), (0xff6, struct.pack('<2I2HI', 0x1a0a, 1, 11, 1, 0))], dado)
        sitios = cpu.pasto(cpu.trozos(cpu.MAPA)); dado.clear(); p.reloj = 1000
        p.animales = [(t, x, y) for x, y, t in sitios[1:]]
        with patch.object(cpu.o, 'difundir', lambda j, q, d: dado.append((q, d))): cpu.reponer_animales(p); cpu.reponer_animales(p)
        self.assertEqual([q for q, _ in dado], [0xfbd])

    def test_da_las_torres_de_casa(self):
        p, dado = self.p, []
        p.razas, p.reloj, p.unidades = {1: 'humano', 3: 'orco'}, 100, {11: unidad(11, 1, (0, 0), 542), 30: unidad(30, 3, (431, 412), 559)}
        p.edificios = [cpu.Edificio('1,0,13,0,85,410,700'), cpu.Edificio('2,0,38,0,85,100,700'), cpu.Edificio('3,3,67,1,440,400,300')]
        with patch.object(cpu.o, 'difundir', lambda j, q, d: dado.append((q, d))), patch.object(cpu.o, 'mandar', lambda j, q, d: dado.append((q, d))), patch.object(p, 'id_global', lambda n: 200 + n):
            cpu.torres_de_casa(p); self.assertEqual([(0xff2, struct.pack('<2IH', 0x1a0a, 1, 1)), (0xfad, struct.pack('<H', 2))], dado)      # la de los elfos, sin nadie en el puesto, se quita

    def test_vivir_en_la_base_de_otra_raza(self):
        with patch.object(cpu, 'alta'):
            c = cpu.Cerebro(self.p, 'elfo', 231, b'\0'*4, cpu.A.TIPOS[cpu.A.DE_LA_CPU['elfo']], bando=0, sede='oscuro')
        self.assertEqual((c.base, c.salida, c.raza, c.hueco), (*self.p.bases['oscuro'], 'elfo', 0))
        self.assertTrue(c.lejos(19) and c.lejos(5) and not c.lejos('caza'))
        self.assertTrue(c.tropas and all(19 not in t[2] for t in c.tropas))

    def test_pedido_mantiene_requisitos(self):
        c = self.cerebro('oscuro')
        c.reclutas, c.cuenta = 0, cpu.collections.Counter()
        c.pedido = 564
        c.lista_ya = {561: True}
        self.assertEqual([u for u, _, _ in c.que_toca()], [561])
        c.lista_ya[564] = True
        self.assertEqual(c.que_toca()[0][0], 564)

    def test_sin_duplicar_ni_reiniciar_vistas(self):
        p = self.p
        p.conquistar = True
        p.cofres.cerrados.clear()
        cpu.jugar(p, [], lambda: False)
        p.vistas[1].revisadas[1] = 90
        p.conquistas.retirados.add(3)
        cpu.jugar(p, [], lambda: False)
        self.assertEqual(p.vistas[1].revisadas[1], 90)
        self.assertIn(3, p.conquistas.retirados)

    def test_limite_de_altas(self):
        reg = Conquistas()
        self.p.avisar = avisos = unittest.mock.Mock()
        for _ in range(2):
            self.assertIsNone(reg.elegir(self.p, {1:0, 3:1}, {1:(80,412)}, set(range(8))))
        avisos.assert_called_once()

    def test_incursores_respetan_la_tregua(self):
        c = self.cerebro('orco')
        c.mio = 8000
        self.v.reloj = cpu.SIN_ATAQUES - 1
        c.salir([c], [], lambda _: 0)
        self.assertEqual(c.fase, 'casa')
        self.v.reloj += 1
        c.salir([c], [], lambda _: 0)
        self.assertTrue(c.explorando)
        self.assertIsNotNone(c.escala)
        self.assertEqual(c.fase, 'marcha')

    def test_altar_aliado_humano_y_altar_oculto(self):
        c = self.cerebro('oscuro')
        self.p.puestos[3] = [cpu.Puesto(ESTE, 777, 268, 255)]
        self.p.puestos[1].append(cpu.Puesto(OESTE, 777, 243, 255))
        self.actualizar()
        self.assertIsNone(c.dueno_altar(OESTE))
        self.assertTrue(c.al_medio([c], [], lambda _: 0))
        self.assertEqual(c.altar, OESTE)
        self.p.unidades[40] = unidad(40, 4, (245, 255))
        self.actualizar()
        with patch.object(c, 'lanzar') as lanzar, patch.object(cpu, 'tomar_altar') as tomar:
            c.visto['juntos'] = 1
            c.en_el_medio({40: self.v.unidades[40]}, [], (245, 255))
            self.assertEqual(lanzar.call_args.args[1], 3)
            tomar.assert_not_called()

    def test_dos_aliados_no_compiten_por_el_mismo_altar(self):
        a, b = self.cerebro('orco'), self.cerebro('oscuro')
        for c in (a, b):
            self.assertTrue(c.al_medio([a, b], [], lambda _: 0))
        self.assertNotEqual(a.altar, b.altar)

    def test_aproximacion_y_cinco_runas(self):
        for raza in ('oscuro', 'orco'):
            with self.subTest(raza=raza):
                c = self.cerebro(raza)
                self.p.puestos[3], self.p.puestos[4] = [], []
                self.actualizar()
                self.assertTrue(c.al_medio([c], [], lambda _: 0))
                c.visto['juntos'] = 1
                sitio = self.v.altares[c.altar]
                # Antes se detenía a menos de tres pasos de (271,251), pero a más de seis del altar.
                self.assertGreater(math.dist(sitio, (272, 250)), 6)
                with patch.object(cpu, 'andar') as andar, patch.object(cpu, 'tomar_altar') as tomar, patch.object(cpu, 'invocar') as invocar:
                    self.p.unidades[c.heroe] = unidad(c.heroe, c.jugador, (272, 250))
                    self.actualizar()
                    c.en_el_medio({c.heroe: self.v.unidades[c.heroe]}, [], (272, 250))
                    destino = andar.call_args.args[-2:]
                    self.assertLess(math.dist(destino, sitio), 6)
                    self.p.unidades[c.heroe] = unidad(c.heroe, c.jugador, destino)
                    self.actualizar()
                    c.en_el_medio({c.heroe: self.v.unidades[c.heroe]}, [], destino)
                    tomar.assert_called_once_with(None, c.jugador, c.altar)
                    c.heroes()
                    invocar.assert_not_called()
                    self.p.puestos[c.jugador] = [cpu.Puesto(c.altar, 777, *sitio)]
                    self.actualizar()
                    for _ in range(6): c.heroes()
                    self.assertEqual([ll.args[-1] for ll in invocar.call_args_list], list(range(5)))
                    c.niveles = {0, 1, 3, 4}
                    self.v.reloj += 121
                    c.heroes()
                    self.assertEqual(invocar.call_args.args[-1], 2)
                    self.p.puestos[c.jugador].clear()
                    self.p.reloj += 250
                    self.actualizar()
                    c.heroes()
                    self.assertEqual(invocar.call_count, 6)


if __name__ == '__main__':
    unittest.main()
