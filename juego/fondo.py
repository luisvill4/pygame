"""
Fondo con paralaje: el color del espacio, las estrellas (pixeles), el PAISAJE del sector y
su AMBIENTE (particulas que le dan personalidad al bioma).

Todo cae despacio; lo lejano mas lento que lo cercano. Mientras se juega, ademas,
el fondo se corre al reves de la nave (lo maneja quien llama a mover()).
Paleta del fondo: ningun canal por encima de ~110, para que no se confunda con
enemigos, monedas o power-ups.

Ambientes (SECTORES en config.py):
    asteroides  rocas que pasan flotando y, cada tanto, una estrella fugaz
    brasas      chispas que suben como de un incendio y relampagos lejanos
    esporas     luciernagas que se encienden y apagan, y esporas que caen
    panal       polen que flota
    abismo      polvo que gira hacia el centro y ondas de gravedad

El PAISAJE del sector (paquete paisajes/) es la pieza grande y viva que le da personalidad
(el gigante anillado, el sol moribundo, el pantano estelar, la colmena, el ojo del abismo).
Cambia con el AVANCE por el sector: el Fondo sabe en que etapa estas (ir_a_etapa: 1 a 4 los
tramos, 5 el jefe, 6 el jefe vencido; al llegar a un sector nuevo, 0) y el avance la sigue
despacio, asi el paisaje se acerca tramo a tramo sin saltos. Y sabe adonde mirar (la nave).

mover() va en la logica (60 veces por segundo) y dibujar() en cada cuadro, interpolado.
"""
import math
import random

import pygame

from juego import accesibilidad, paisajes
from juego.dibujo import en_grilla
from juego.config import ANCHO, ALTO, ANCHO_MENU, TRANSICION_SECTOR, SECTORES, PIXEL_ARTE, BRILLO_FONDO_JUGANDO
from juego.interpolacion import Interpolador

MAXIMO_MOTAS = {"asteroides": 14, "brasas": 45, "esporas": 40, "panal": 24, "abismo": 70}
HIPERESPACIO_PASOS = 90     # cuanto dura el salto al hiperespacio (1.5 s)
HIPERESPACIO_VELOCIDAD = 14 # cuanto se aceleran las estrellas en lo mas rapido del salto
ACELERON_PASOS = 50         # el aceleron al pasar de tramo: un salto cortito (se siente que avanzas)
ACELERON_VELOCIDAD = 3
TITILAR_MS, TITILAR_CADA = 90, 61   # cada estrella titila un instante cada TITILAR_CADA * TITILAR_MS ms
DERIVA_PAISAJE = 0.5        # cuanto se corre el paisaje con el paralaje (muy lejos: poco)...
VUELVE_PAISAJE = 0.97       # ...y como vuelve a su lugar cuando la nave se queda quieta
ETAPA_MENU = 3              # la etapa del paisaje fuera de una partida (los menus, la galaxia)
ACERCARSE = 0.012           # cuanto del camino a la etapa nueva hace el avance en cada paso (~4 s)
MIRAR = 0.04                # que tan rapido los ojos del paisaje siguen a la nave
PREPARAR_MS = 1.5           # cuanto de cada paso se usa para ir armando los paisajes (ver paisajes/base.py)


class Estrella:
    __slots__ = ("x", "y", "velocidad")

    def __init__(self, x, y, velocidad):
        # Las rapidas (velocidad 1 a 3) son mas grandes, brillantes y cercanas
        self.x, self.y, self.velocidad = x, y, velocidad


class Mota:
    # Una particula del ambiente (una roca, una brasa, una luciernaga...)
    __slots__ = ("x", "y", "vx", "vy", "tipo", "tamano", "fase", "vida")

    def __init__(self, x, y, vx, vy, tipo, tamano, vida=100000):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.tipo = tipo
        self.tamano = tamano
        self.fase = random.uniform(0, 2 * math.pi)     # para que no titilen todas juntas
        self.vida = vida


class Fondo:
    def __init__(self):
        # 90 estrellas cada 800 px de ancho
        escala = ANCHO / ANCHO_MENU
        self.estrellas = []
        for _ in range(round(90 * escala)):
            self.estrellas.append(Estrella(random.randint(0, ANCHO), random.randint(0, ALTO),
                                           random.choice([1, 1, 1, 2, 2, 3])))
        self.interpolador = Interpolador()
        # El sector actual y el anterior (para el cambio de colores en 4 etapas)
        self.sector = self.sector_anterior = SECTORES[0]
        self.transicion = 0             # pasos que le quedan al cambio de colores
        # Ambiente
        self.motas = []
        self.pasos = 0
        self.relampago = 0              # pasos que le quedan al destello de un relampago (brasas)
        self.ondas = []                 # radios de las ondas de gravedad (abismo)
        self.salto = 0                  # pasos que le quedan al salto al hiperespacio (o al aceleron)
        self.salto_pasos = HIPERESPACIO_PASOS   # cuanto dura el salto en curso...
        self.salto_velocidad = HIPERESPACIO_VELOCIDAD   # ...y que tan rapido va en lo mas rapido
        # El paisaje se corre un poco con el paralaje (y vuelve solo): ahora y en el paso anterior
        self.deriva = (0.0, 0.0)
        self.deriva_antes = (0.0, 0.0)
        # Cuanto avanzaste por el sector (el paisaje se acerca): la etapa a la que va y el
        # avance que la sigue despacio (ahora y en el paso anterior, para dibujar interpolado)
        self.etapa = ETAPA_MENU
        self.avance = self.avance_antes = float(ETAPA_MENU)
        self.avance_anterior = self.avance  # el del sector que se va (mientras cambia el color)
        # Adonde miran los ojos del paisaje: sigue a la nave despacio (None = no hay nave)
        self.mira = None
        self.mirada = self.mirada_antes = (ANCHO / 2, ALTO / 2)

    @property
    def color(self):
        return self.sector["fondo"]

    def ir_a_sector(self, sector, instantaneo=False):
        # Cambia los colores y el ambiente; los colores tardan TRANSICION_SECTOR pasos, en 4 etapas
        if sector is self.sector:
            return
        self.sector_anterior = self.sector
        self.sector = sector
        self.transicion = 0 if instantaneo else TRANSICION_SECTOR
        self.avance_anterior = self.avance
        if instantaneo:
            self.motas.clear()
            self.ondas.clear()
            self.avance = self.avance_antes = float(self.etapa)
        else:
            self.avance = self.avance_antes = 0.0       # el paisaje nuevo llega desde lejos

    def ir_a_etapa(self, etapa, instantaneo=False):
        # Que tan adentro del sector vas (ver arriba). El avance la alcanza de a poco
        self.etapa = etapa
        if instantaneo:
            self.avance = self.avance_antes = float(etapa)

    def mirar(self, x, y):
        # Lo que tienen que seguir los ojos del paisaje (la nave); None = nada
        self.mira = None if x is None else (x, y)

    def _etapa(self):
        # Avance del cambio de colores: 0, 0.25, 0.5 o 0.75 (1 = terminado), como en las
        # consolas viejas que cambiaban la paleta de a saltos en vez de fundir suave
        if self.transicion <= 0:
            return 1
        return int((1 - self.transicion / TRANSICION_SECTOR) * 4) / 4

    # ---------- Cada paso ----------

    def saltar_al_hiperespacio(self):
        # Las estrellas se estiran en rayas y pasan volando (al empezar y al salir de la
        # gasolinera). Dura HIPERESPACIO_PASOS: arranca, toma velocidad y frena
        self.salto, self.salto_pasos, self.salto_velocidad = HIPERESPACIO_PASOS, HIPERESPACIO_PASOS, HIPERESPACIO_VELOCIDAD

    def acelerar(self):
        # El aceleron al pasar de tramo: lo mismo, mas corto y mas suave (no pisa a un salto)
        if self.salto <= 0:
            self.salto, self.salto_pasos, self.salto_velocidad = ACELERON_PASOS, ACELERON_PASOS, ACELERON_VELOCIDAD

    def velocidad_salto(self):
        # Cuanto mas rapido van las estrellas por el salto (0 si no hay salto)
        if self.salto <= 0:
            return 0
        avance = 1 - self.salto / self.salto_pasos
        return math.sin(math.pi * avance) * self.salto_velocidad

    def mover(self, empuje_x=0, empuje_y=0):
        # Un paso de logica: las estrellas caen a 0.6 * su velocidad px, mas el empuje (paralaje).
        # Y los paisajes que falten se van armando de a poco (el de este sector, primero)
        paisajes.preparar(PREPARAR_MS, primero=self.sector["ambiente"])
        self.interpolador.guardar(self.estrellas + self.motas)
        self.pasos += 1
        salto = self.velocidad_salto()
        if self.salto > 0:
            self.salto -= 1
        if self.transicion > 0:
            self.transicion -= 1
        for estrella in self.estrellas:
            estrella.x += empuje_x * estrella.velocidad
            estrella.y += (0.6 + empuje_y + salto) * estrella.velocidad
            if estrella.x < 0:
                estrella.x += ANCHO
            elif estrella.x > ANCHO:
                estrella.x -= ANCHO
            if estrella.y > ALTO:
                estrella.x = random.randint(0, ANCHO)
                estrella.y = 0
            elif estrella.y < 0:
                estrella.x = random.randint(0, ANCHO)
                estrella.y = ALTO
        self._mover_ambiente(empuje_x, empuje_y)

    def _mover_ambiente(self, empuje_x, empuje_y):
        ambiente = self.sector["ambiente"]
        self._crear_motas(ambiente)
        centro_x, centro_y = ANCHO / 2, ALTO / 2
        for mota in self.motas[:]:
            if mota.tipo == "polvo":
                # Gira alrededor del centro y se va acercando (como el agua en un desague)
                lejos_x, lejos_y = mota.x - centro_x, mota.y - centro_y
                distancia = math.hypot(lejos_x, lejos_y) or 1
                mota.vx = -lejos_y / distancia * 1.2 - lejos_x / distancia * 0.5
                mota.vy = lejos_x / distancia * 1.2 - lejos_y / distancia * 0.5
                if distancia < 30:
                    mota.vida = 0
            elif mota.tipo in ("brasa", "luciernaga"):
                mota.vx = math.sin(self.pasos / 30 + mota.fase) * 0.4
            mota.x += mota.vx + empuje_x * 0.8
            mota.y += mota.vy + empuje_y * 0.8
            mota.vida -= 1
            fuera = mota.x < -40 or mota.x > ANCHO + 40 or mota.y < -40 or mota.y > ALTO + 40
            if mota.vida <= 0 or fuera or (mota.tipo != "polvo" and self._de_otro_ambiente(mota, ambiente)):
                self.motas.remove(mota)
        if self.relampago > 0:
            self.relampago -= 1
        self.ondas = [radio + 3 for radio in self.ondas if radio < ANCHO]
        self.deriva_antes = self.deriva
        self.deriva = (self.deriva[0] * VUELVE_PAISAJE + empuje_x * DERIVA_PAISAJE,
                       self.deriva[1] * VUELVE_PAISAJE + empuje_y * DERIVA_PAISAJE)
        self.avance_antes = self.avance
        self.avance += (self.etapa - self.avance) * ACERCARSE
        if abs(self.etapa - self.avance) < 0.001:
            self.avance = float(self.etapa)
        self.mirada_antes = self.mirada
        destino = self.mira or (ANCHO / 2, ALTO / 2)
        self.mirada = (self.mirada[0] + (destino[0] - self.mirada[0]) * MIRAR,
                       self.mirada[1] + (destino[1] - self.mirada[1]) * MIRAR)

    def _de_otro_ambiente(self, mota, ambiente):
        # Las motas del sector anterior se van apagando de a poco al cambiar
        propias = {"asteroides": ("roca", "fugaz"), "brasas": ("brasa",), "esporas": ("luciernaga", "espora"),
                   "panal": ("polen",), "abismo": ("polvo",)}[ambiente]
        return mota.tipo not in propias and random.random() < 0.02

    def _crear_motas(self, ambiente):
        cuantas = sum(1 for mota in self.motas if mota.tipo != "fugaz")
        hay_lugar = cuantas < MAXIMO_MOTAS[ambiente]
        ancho = ANCHO
        if ambiente == "asteroides":
            if hay_lugar and random.random() < 0.02:
                self.motas.append(Mota(random.randint(0, ancho), -20, random.uniform(-0.3, 0.3),
                                       random.uniform(0.4, 1), "roca", random.choice([6, 8, 10])))
            if random.random() < 0.003:
                self.motas.append(Mota(random.randint(-100, ancho // 2), random.randint(0, ALTO // 2),
                                       9, 3, "fugaz", 2, 40))
        elif ambiente == "brasas":
            if hay_lugar and random.random() < 0.15:
                self.motas.append(Mota(random.randint(0, ancho), ALTO + 10, 0, random.uniform(-1.4, -0.5),
                                       "brasa", random.choice([2, 2, 4])))
            if random.random() < 0.002:
                self.relampago = 8
        elif ambiente == "esporas":
            if hay_lugar and random.random() < 0.06:
                if random.random() < 0.6:
                    self.motas.append(Mota(random.randint(0, ancho), random.randint(0, ALTO), 0,
                                           random.uniform(-0.3, 0.3), "luciernaga", 4, random.randint(300, 700)))
                else:
                    self.motas.append(Mota(random.randint(0, ancho), -10, random.uniform(-0.2, 0.2),
                                           random.uniform(0.3, 0.6), "espora", 2))
        elif ambiente == "panal":
            if hay_lugar and random.random() < 0.06:
                self.motas.append(Mota(random.randint(0, ancho), -10, random.uniform(-0.3, 0.3),
                                       random.uniform(0.3, 0.8), "polen", random.choice([2, 4])))
        elif ambiente == "abismo":
            if hay_lugar and random.random() < 0.35:
                # Nace en cualquier lugar de la pantalla lejos del centro, y gira hacia el
                polvo_x, polvo_y = random.randint(0, ancho), random.randint(0, ALTO)
                if math.hypot(polvo_x - ancho / 2, polvo_y - ALTO / 2) > 200:
                    self.motas.append(Mota(polvo_x, polvo_y, 0, 0, "polvo", random.choice([2, 2, 4])))
            if self.pasos % 360 == 0:
                self.ondas.append(0)

    # ---------- Dibujo ----------

    def dibujar(self, pantalla, fraccion=1, apagado=False):
        # 'apagado': mientras se juega, el paisaje mas oscuro (BRILLO_FONDO_JUGANDO)
        etapa = self._etapa()
        color = [round(a + (b - a) * etapa) for a, b in zip(self.sector_anterior["fondo"], self.sector["fondo"])]
        # El relampago titila dos veces; con DESTELLOS REDUCIDOS es un solo resplandor quieto
        titila = self.relampago % 4 < 2 or accesibilidad.destellos_reducidos()
        if self.relampago > 0 and titila:
            color = [min(110, c + 14) if i == 0 else c + 4 for i, c in enumerate(color)]
        pantalla.fill(color)
        for radio in self.ondas:
            pygame.draw.circle(pantalla, (22, 30, 64), (ANCHO // 2, ALTO // 2), int(radio), 2)
        with self.interpolador.aplicar(self.estrellas + self.motas, fraccion):
            self._dibujar_estrellas(pantalla)
            # El paisaje va delante de las estrellas (las tapa: un planeta no deja ver lo que
            # tiene atras) y detras de las motas, que estan cerca
            self._dibujar_paisaje(pantalla, fraccion, etapa, apagado)
            for mota in self.motas:
                self._dibujar_mota(pantalla, mota)

    def _dibujar_paisaje(self, pantalla, fraccion, etapa, apagado):
        # El del sector (en la primera mitad del cambio de colores, todavia el del anterior,
        # quieto donde estaba). Todo interpolado con la fraccion: se ve suave a cualquier FPS
        def entre(antes, ahora):
            return antes + (ahora - antes) * fraccion
        if etapa >= 0.5:
            sector, avance = self.sector, entre(self.avance_antes, self.avance)
        else:
            sector, avance = self.sector_anterior, self.avance_anterior
        vista = paisajes.Vista(
            t=self.pasos - 1 + fraccion,
            luz=BRILLO_FONDO_JUGANDO if apagado else 1.0,
            dx=entre(self.deriva_antes[0], self.deriva[0]), dy=entre(self.deriva_antes[1], self.deriva[1]),
            avance=avance,
            mira=(entre(self.mirada_antes[0], self.mirada[0]), entre(self.mirada_antes[1], self.mirada[1])))
        paisajes.dibujar_paisaje(sector["ambiente"], pantalla, vista)

    def _dibujar_estrellas(self, pantalla):
        # Un pixel de arte cada una (mas oscuras las lejanas). Cada tanto una titila (una
        # crucecita blanca un momento). En el salto al hiperespacio son rayas que se estiran
        rojo, verde, azul = self.sector["estrellas"]
        salto = self.velocidad_salto()
        ticks = pygame.time.get_ticks()
        for i, estrella in enumerate(self.estrellas):
            brillo = 30 + estrella.velocidad * 55       # (las lejanas, mas oscuras)
            color = (brillo * rojo, brillo * verde, brillo * azul)
            x, y = en_grilla(estrella.x), en_grilla(estrella.y)
            if salto > 0:
                largo = en_grilla(salto * estrella.velocidad * 2.5) + PIXEL_ARTE
                pantalla.fill(color, (x, y - largo, PIXEL_ARTE, largo))
            elif (ticks // TITILAR_MS + i * 7) % TITILAR_CADA == 0:
                pantalla.fill((230, 230, 255), (x - PIXEL_ARTE, y, PIXEL_ARTE * 3, PIXEL_ARTE))
                pantalla.fill((230, 230, 255), (x, y - PIXEL_ARTE, PIXEL_ARTE, PIXEL_ARTE * 3))
            else:
                pantalla.fill(color, (x, y, PIXEL_ARTE, PIXEL_ARTE))

    def _dibujar_mota(self, pantalla, mota):
        x, y = int(mota.x) // 2 * 2, int(mota.y) // 2 * 2
        tamano = mota.tamano
        if mota.tipo == "roca":
            pantalla.fill((30, 32, 50), (x - 2, y + 2, tamano, tamano))
            pantalla.fill((54, 60, 84), (x, y, tamano, tamano))
            pantalla.fill((86, 92, 110), (x, y, tamano // 2, tamano // 2))
        elif mota.tipo == "fugaz":
            for i, color in enumerate(((100, 100, 110), (60, 60, 80), (34, 34, 50))):
                pantalla.fill(color, (x - i * 8, y - i * 3, 4 - i // 2 * 2 or 2, 2))
        elif mota.tipo == "brasa":
            parpadea = (self.pasos // 6 + int(mota.fase * 10)) % 3
            color = ((110, 40, 20), (110, 70, 20), (90, 20, 20))[parpadea]
            pantalla.fill(color, (x, y, tamano, tamano))
        elif mota.tipo == "luciernaga":
            # Se enciende y se apaga lento (y al final de su vida se apaga del todo)
            brillo = math.sin(self.pasos / 25 + mota.fase)
            if brillo > -0.2 and mota.vida > 30:
                pantalla.fill((24, 80, 44), (x - 4, y - 2, 12, 8))
                pantalla.fill((24, 80, 44), (x - 2, y - 4, 8, 12))
                pantalla.fill((90, 110, 70) if brillo > 0.5 else (50, 100, 60), (x, y, 4, 4))
        elif mota.tipo == "espora":
            pantalla.fill((40, 80, 50), (x, y, tamano, tamano))
        elif mota.tipo == "polen":
            pantalla.fill((100, 76, 20), (x, y, tamano, tamano))
        elif mota.tipo == "polvo":
            pantalla.fill((46, 66, 110), (x, y, tamano, tamano))
