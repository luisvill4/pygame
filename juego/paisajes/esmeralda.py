"""
Campo Esmeralda: EL PANTANO ESTELAR ("algo se mueve entre las esporas").

Tres capas, de atras hacia adelante:
- La AURORA: dos cortinas de luz que ondulan (verde abajo, violeta arriba) con rayos que
  corren a lo largo. Se dibuja en cada cuadro, columna por columna.
- El LEVIATAN: algo enorme que nada detras de las esporas. Es una silueta mas oscura que el
  espacio (tapa las estrellas y la aurora) con manchas que brillan en el costado y un ojo.
  Al principio no esta; tramo a tramo pasa mas cerca; con el jefe (la Devoradora) da vueltas.
- El BOSQUE DE ESPORAS: hongos gigantes que crecen desde abajo (pintados una vez). Por sus
  venas sube luz (color cycling: los pulsos trepan por el tallo) y sus sombreros tienen
  manchas que respiran. Cada tanto uno suelta una nube de esporas que brillan.

Con el avance el bosque sube (entras al pantano) y la aurora se enciende mas.
"""
import math
import random

import pygame

from juego.config import ANCHO, ALTO
from juego.paisajes.base import Paisaje, Lienzo, Paleta, Boceto, paisaje, g, tono, mezclar, segun_avance


@paisaje("esporas")
class PantanoEstelar(Paisaje):
    nombre = "EL PANTANO ESTELAR"
    # ---- La aurora ----
    CORTINAS = ((150, 0.0), (236, 2.1))     # (altura del borde de abajo, desfase)
    BORDE, CUERPO, ALTO_AURORA = (64, 110, 78), (26, 82, 58), (30, 26, 58)
    # ---- El bosque (en pixeles de arte) ----
    MARGEN = 24                     # de mas a cada lado (el paralaje lo corre)
    ALTO_BOSQUE = 150
    CERCA, LEJOS = (7, 22, 18), (11, 32, 27)    # la silueta de los hongos de adelante y de atras
    VENAS = ((30, 96, 74), (48, 110, 92), (70, 110, 100), (48, 110, 92), (30, 96, 74),
             (16, 60, 46), (10, 40, 32), (16, 60, 46))
    SUBE = [(0, 300), (1, 176), (2, 148), (3, 126), (4, 104), (5, 84), (6, 104)]  # cuanto queda abajo de la pantalla
    # ---- El leviatan ----
    PASA_CADA, PASA_DURA = 2700, 1500       # cada 45 s, y tarda 25 s en cruzar
    SEGMENTOS = 56
    TAMANO = [(0, 0.0), (1.4, 0.0), (2, 0.45), (3, 0.7), (4, 1.0), (5, 1.3), (6, 0.0)]
    SILUETA, LOMO = (1, 5, 4), (12, 34, 30)     # el cuerpo y el borde que ilumina la aurora
    PUFF_CADA, PUFF_DURA = 2100, 500        # la nube de esporas: cada 35 s, dura 8 s

    def __init__(self):
        super().__init__()
        self.paleta = Paleta()
        self.cerca = self.paleta.reservar(1)
        self.lejos = self.paleta.reservar(1)
        self.borde_cerca = self.paleta.reservar(1)      # el borde que ilumina la aurora
        self.borde_lejos = self.paleta.reservar(1)
        self.venas = [self.paleta.reservar(len(self.VENAS)) for _ in range(2)]
        self.manchas = [self.paleta.reservar(1) for _ in range(3)]
        self.ancho = (ANCHO // 2 + self.MARGEN * 2) // 2 * 2
        self.sombreros = []         # (x, y) de cada sombrero en el lienzo: de ahi salen las nubes
        self.boceto = Boceto()      # donde se dibuja el leviatan
        self.bosque = None

    # ---------- El armado (una vez) ----------

    def armar(self):
        lienzo = Lienzo(self.ancho, self.ALTO_BOSQUE)
        azar = random.Random(9)
        superficie = lienzo.superficie
        # Primero los de atras (mas chicos y mas claros: los tapa la bruma), despues los de adelante
        for capa, cuantos, alto, grosor in ((1, 11, (60, 120), (4, 8)), (0, 7, (70, 140), (6, 12))):
            for numero in range(cuantos):
                x = (numero + azar.uniform(0.15, 0.85)) * self.ancho / cuantos
                self._hongo(superficie, azar, capa, x, azar.uniform(*alto), azar.uniform(*grosor))
                yield
        yield from self._bordes(superficie)
        self.bosque = lienzo.imagen()

    def _hongo(self, superficie, azar, capa, x, alto, grosor):
        # Un tallo que se curva, un sombrero y venas que suben. Todo con numeros de color
        cuerpo = self.lejos if capa else self.cerca
        venas = self.venas[capa]
        base = self.ALTO_BOSQUE + 4
        curva = azar.uniform(-0.35, 0.35) * alto
        fase = azar.uniform(0, math.tau)

        def centro(k):              # k = 0 en la base, 1 arriba
            return x + curva * k * k + math.sin(k * 4 + fase) * grosor * 0.6, base - alto * k

        pasos = int(alto)
        for i in range(pasos + 1):
            k = i / pasos
            cx, cy = centro(k)
            radio = grosor * (1 - k * 0.55) + (grosor * 0.8 if k < 0.08 else 0) * (1 - k / 0.08)
            pygame.draw.circle(superficie, cuerpo, (round(cx), round(cy)), max(1, round(radio)))
        # El sombrero: un domo achatado con el borde de abajo ondulado
        tx, ty = centro(1)
        ancho = grosor * azar.uniform(2.6, 3.8)
        alto_sombrero = ancho * azar.uniform(0.35, 0.55)
        pygame.draw.ellipse(superficie, cuerpo, (round(tx - ancho), round(ty - alto_sombrero), round(ancho * 2),
                                                 round(alto_sombrero * 1.4)))
        # Las venas: dos lineas que suben por el tallo; el numero de color cambia con la altura
        for lado in (-0.35, 0.3):
            for i in range(pasos):
                k = i / pasos
                cx, cy = centro(k)
                radio = grosor * (1 - k * 0.55)
                superficie.set_at((round(cx + lado * radio), round(cy)), venas + (pasos - i) // 3 % len(self.VENAS))
        # Manchas que brillan en el sombrero
        for _ in range(int(ancho // 3)):
            mx = tx + azar.uniform(-0.75, 0.75) * ancho
            my = ty - azar.uniform(0.1, 0.7) * alto_sombrero
            superficie.set_at((round(mx), round(my)), self.manchas[azar.randrange(3)])
        if capa == 0:
            self.sombreros.append((tx, ty - alto_sombrero))

    def _bordes(self, superficie):
        # El borde de arriba de cada silueta lo ilumina la aurora: un pixel mas claro
        pixeles = pygame.PixelArray(superficie)
        cuerpos = {self.cerca: self.borde_cerca, self.lejos: self.borde_lejos}
        for x in range(self.ancho):
            for y in range(1, self.ALTO_BOSQUE):
                aqui = pixeles[x, y]
                if aqui in cuerpos and pixeles[x, y - 1] not in cuerpos and pixeles[x, y - 1] not in cuerpos.values():
                    pixeles[x, y] = cuerpos[aqui]
            if x % 40 == 0:
                yield
        pixeles.close()

    # ---------- Cada cuadro ----------

    def dibujar(self, pantalla, vista):
        if not self.listo:
            self.terminar()
        # Que tan encendida esta la aurora (al llegar al sector se enciende de a poco)
        fuerza = segun_avance(vista.avance, [(0, 0.0), (1, 0.45), (3, 0.75), (5, 1.0), (6, 0.7)])
        self._aurora(pantalla, vista, fuerza)
        self._leviatan(pantalla, vista)
        self._bosque(pantalla, vista, fuerza)

    def _aurora(self, pantalla, vista, fuerza):
        # Cada cortina, columna por columna (de 4 px): abajo el borde brillante, el cuerpo verde
        # y arriba el violeta que se deshace en rayos (columnas salteadas: se ve como un tramado)
        t, luz, dx, dy = vista.t, vista.luz, vista.dx * 0.5, vista.dy * 0.5
        alto_color = tono(self.ALTO_AURORA, luz * fuerza)
        # Los colores de los rayos, en cuatro brillos (se arman una vez por cuadro, no por columna)
        brillos = []
        for rayo in (0.46, 0.64, 0.82, 1.0):
            cuerpo = tono(self.CUERPO, luz * fuerza * rayo)
            borde = tono(self.BORDE, luz * fuerza * rayo)
            brillos.append((rayo, cuerpo, mezclar(cuerpo, borde, 0.5), borde))
        for altura, desfase in self.CORTINAS:
            for x in range(0, ANCHO, 4):
                # Una luz que corre a lo largo de la cortina: donde no llega, la cortina se corta
                corre = 0.5 + 0.5 * math.sin(x / 140 - t * 0.012 + desfase)
                if corre < 0.22:
                    continue
                # Los rayos: columnas mas largas y mas claras que se corren despacio
                rayo, cuerpo, medio, borde = brillos[int(2 + 1.99 * math.sin(x * 0.11 + math.sin(x * 0.023 + t * 0.007) * 3))]
                # (int(...) // 2 * 2 lleva a la grilla como g(), pero sin llamar a una funcion:
                # aqui se hace miles de veces por cuadro)
                fila = int(altura + dy + math.sin(x / 170 + t * 0.006 + desfase) * 28
                           + math.sin(x / 61 - t * 0.011 + desfase) * 10) // 2 * 2
                largo = int((40 + 36 * math.sin(x / 97 + t * 0.009 + desfase * 2)) * corre * (0.5 + rayo * 0.5)) // 2 * 2
                columna = int(x + dx) // 2 * 2
                bajo = int(largo * 0.4) // 2 * 2
                pantalla.fill(medio, (columna, fila - bajo, 4, bajo))
                pantalla.fill(cuerpo, (columna, fila - largo, 4, largo - bajo))
                # Arriba, el violeta: media columna (de cada 4 px se pintan 2)
                arriba = int(largo * 0.6) // 2 * 2
                pantalla.fill(alto_color, (columna + (x // 4) % 2 * 2, fila - largo - arriba, 2, arriba))
                if corre > 0.5:
                    pantalla.fill(borde, (columna, fila, 4, 2))

    def _leviatan(self, pantalla, vista):
        # Cruza de un lado al otro. La cabeza va adelante y el cuerpo la sigue con una onda que
        # corre hasta la cola (asi nada). Encima de todo, una franja de luz en el lomo, las
        # manchas que brillan, las aletas y el ojo
        tamano = segun_avance(vista.avance, self.TAMANO)
        if tamano <= 0.05:
            return
        cada = self.PASA_CADA if vista.avance < 4.5 else self.PASA_DURA + 300   # con el jefe, sin parar
        vuelta, edad = divmod(vista.t, cada)
        if edad > self.PASA_DURA:
            return
        azar = random.Random(int(vuelta) * 7 + 3)
        hacia = 1 if azar.random() < 0.5 else -1        # hacia donde nada
        altura = azar.uniform(ALTO * 0.28, ALTO * 0.5) + vista.dy * 0.4
        luz = vista.luz
        largo = 760 * tamano
        cabeza_x = -largo * 0.2 + edad / self.PASA_DURA * (ANCHO + largo * 1.4)
        if hacia < 0:
            cabeza_x = ANCHO - cabeza_x
        cabeza_x += vista.dx * 0.4
        paso = largo / self.SEGMENTOS
        cuerpo = []
        for i in range(self.SEGMENTOS):
            k = i / self.SEGMENTOS
            x = cabeza_x - hacia * i * paso
            ola = math.sin(i * 0.32 - vista.t * 0.045) * 26 * tamano * (0.25 + k)
            y = altura + math.sin(x / 300 + vuelta) * 30 * tamano + ola
            cuerpo.append((x, y, self._radio(k, tamano)))
        silueta, lomo = self.SILUETA, tono(self.LOMO, luz)
        # El cuerpo se dibuja en el boceto (a la mitad, con pygame.draw: rapido) y se pega al doble
        boceto = self.boceto
        boceto.empezar()
        # Las aletas de adelante (grandes, como alas) y la de la cola, detras del cuerpo
        x, y, radio = cuerpo[5]
        aleta = math.sin(vista.t * 0.03) * 0.3
        boceto.ovalo(x - hacia * radio * 0.6, y + radio * (0.9 + aleta), radio * 1.3, radio * 0.35, silueta)
        x, y, radio = cuerpo[-1]
        boceto.ovalo(x - hacia * 6, y, radio * 2, radio * 5, silueta)
        # Entre segmento y segmento, uno mas (si no, la cola fina quedaba como un collar de cuentas)
        cuerpo = [punto for a, b in zip(cuerpo, cuerpo[1:])
                  for punto in (a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2))] + cuerpo[-1:]
        for x, y, radio in reversed(cuerpo):
            boceto.ovalo(x, y - 2, radio, radio * 0.78, lomo)
        for numero, (x, y, radio) in enumerate(reversed(cuerpo)):
            boceto.ovalo(x, y + 2, radio, radio * 0.78, silueta)
            if numero % 6 == 0 and radio > 10:          # la cresta del lomo
                boceto.ovalo(x, y - radio * 0.7, radio * 0.25, radio * 0.4, silueta)
        boceto.pegar(pantalla)
        brillo = tono((40, 104, 92), luz)
        for i in range(6, len(cuerpo) - 12, 4):         # las manchas que brillan, en el costado
            x, y, radio = cuerpo[i]
            pantalla.fill(brillo, (g(x), g(y + radio * 0.35), 4 if radio > 18 else 2, 2))
        x, y, radio = cuerpo[0]
        pantalla.fill(tono((92, 110, 102), luz), (g(x + hacia * radio * 0.45), g(y - radio * 0.15), 4, 2))

    def _radio(self, k, tamano):
        # El grosor a lo largo del cuerpo (k = 0 la cabeza, 1 la punta de la cola): una cabeza
        # roma, lo mas grueso un poco atras y una cola larga y fina
        if k < 0.12:
            grosor = 0.72 + k / 0.12 * 0.28
        else:
            grosor = (1 - (k - 0.12) / 0.88) ** 1.4
        return max(2.0, 36 * tamano * grosor)

    def _bosque(self, pantalla, vista, fuerza):
        t, luz = vista.t, vista.luz
        paleta = self.paleta
        paleta.poner(self.cerca, [self.CERCA])
        paleta.poner(self.lejos, [self.LEJOS])
        aurora = 0.75 + 0.25 * math.sin(t * 0.012)          # el borde sigue a la luz de la aurora
        paleta.poner(self.borde_cerca, [mezclar(self.CERCA, (40, 96, 70), aurora * fuerza * 0.7)])
        paleta.poner(self.borde_lejos, [mezclar(self.LEJOS, (40, 96, 70), aurora * fuerza * 0.45)])
        rapido = 0.05 + fuerza * 0.06                       # con el jefe la luz sube mas rapido
        paleta.ciclo(self.venas[0], self.VENAS, t * rapido)
        paleta.ciclo(self.venas[1], [mezclar(self.LEJOS, color, 0.5) for color in self.VENAS], t * rapido * 0.8)
        for numero, inicio in enumerate(self.manchas):
            respira = 0.5 + 0.5 * math.sin(t * 0.02 + numero * 2.1)
            paleta.poner(inicio, [mezclar((14, 40, 34), (60, 110, 96), respira)])
        paleta.aplicar(self.bosque, luz)
        abajo = segun_avance(vista.avance, self.SUBE)
        x = g(-self.MARGEN * 2 + vista.dx * 0.8)
        y = g(ALTO - self.ALTO_BOSQUE * 2 + abajo + vista.dy * 0.8)
        pantalla.blit(self.bosque, (x, y))
        self._nube(pantalla, vista, x, y)

    def _nube(self, pantalla, vista, x0, y0):
        # Cada tanto un sombrero suelta una nube de esporas que suben brillando y se apagan
        vuelta, edad = divmod(vista.t, self.PUFF_CADA)
        if edad > self.PUFF_DURA or not self.sombreros:
            return
        azar = random.Random(int(vuelta) * 11 + 5)
        sx, sy = self.sombreros[azar.randrange(len(self.sombreros))]
        avance = edad / self.PUFF_DURA
        for _ in range(26):
            angulo = azar.uniform(-2.4, -0.7)
            rapidez = azar.uniform(0.3, 1)
            distancia = avance * 120 * rapidez
            px = x0 + sx * 2 + math.cos(angulo) * distancia + math.sin(avance * 6 + rapidez * 9) * 6
            py = y0 + sy * 2 + math.sin(angulo) * distancia - avance * 40
            pantalla.fill(tono((60, 110, 90), vista.luz * (1 - avance)), (g(px), g(py), 2, 2))
