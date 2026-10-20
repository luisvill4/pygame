"""
Mar de Ambar: LA COLMENA ("la colmena te observa").

- El MAR DE AMBAR, abajo: un mar de miel y polvo dorado en perspectiva (pintado una vez).
  Con el color cycling las olas ruedan hacia nosotros. Brilla mas lejos, en el horizonte.
- LA COLMENA, en el horizonte: torres de panal (prismas de seis lados, algunas en aguja)
  iluminadas desde abajo por el mar, con las caras llenas de celdas. La colmena LATE: cada
  celda tiene el numero de su distancia al corazon y la paleta hace correr anillos de luz
  hacia afuera a golpes dobles (lub-dub). Por algunas caras chorrea miel.
- LOS OJOS: en las torres hay cuencas, y en las cuencas, ojos que SIGUEN A TU NAVE (la
  pupila, una ranura como la de un cazador, se corre hacia donde estas) y pestañean cada
  tanto. En la torre del medio, el OJO GRANDE. Tramo a tramo se abren mas; con el jefe (la
  Madre del Enjambre) se abren todos y se ponen rojos. Al vencerla se cierran.
- Un ENJAMBRE lejano que vuela en bandada por el cielo y cambia de forma (como los estorninos).

Con el avance la colmena se levanta en el horizonte (te acercas).
"""
import math
import random

from juego.config import ANCHO, ALTO
from juego.paisajes.base import (Paisaje, Lienzo, Paleta, paisaje, g, tono, mezclar, segun_avance, umbral,
                                 disco)

MAR_ALTO = 64                   # el mar, en pixeles de arte
MAR_MARGEN = 24                 # de mas a cada lado (el paralaje lo corre)
COLMENA_ANCHO, COLMENA_ALTO = 380, 176
CELDA_ANCHO, CELDA_ALTO = 8, 7  # las celdas del panal de las torres


@paisaje("panal")
class LaColmena(Paisaje):
    nombre = "LA COLMENA"
    HORIZONTE = ALTO - MAR_ALTO * 2             # donde empieza el mar (en pantalla)
    HUNDIDA = [(0, 380), (1, 250), (2, 180), (3, 124), (4, 76), (5, 44), (6, 64)]  # cuanto queda bajo el horizonte
    OLAS = ((70, 52, 14), (80, 60, 18), (92, 70, 22), (80, 60, 18), (70, 52, 14), (60, 44, 12),
            (52, 38, 10), (60, 44, 12))
    PROFUNDIDADES = (0.95, 0.72, 0.52, 0.38)    # del horizonte hacia nosotros: el mar brilla a lo lejos
    # Las caras de las torres: (con luz, de sombra), cada una en tres tonos (de la base hacia arriba)
    CARAS = (((58, 40, 11), (42, 29, 8), (28, 19, 6)), ((34, 23, 7), (24, 16, 5), (16, 11, 4)))
    ARISTA, TAPA, HONDO = (12, 8, 3), (26, 18, 5), (10, 7, 2)
    RESPLANDOR = ((44, 30, 9), (34, 23, 7), (26, 17, 5), (20, 13, 4))  # el cielo encendido detras de la colmena
    ALTO_RESPLANDOR = 70            # (en pixeles de arte, desde el horizonte hacia arriba)
    LATIDO = ((24, 16, 5), (24, 16, 5), (32, 22, 6), (54, 38, 10), (88, 64, 16), (106, 82, 26),
              (88, 64, 16), (54, 38, 10), (32, 22, 6), (24, 16, 5), (24, 16, 5), (24, 16, 5))
    MIEL = ((100, 72, 18), (86, 58, 14), (70, 46, 12), (54, 34, 10), (40, 26, 8), (54, 34, 10),
            (70, 46, 12), (86, 58, 14))
    PULSO = 330                 # pasos entre latido y latido (5.5 s; con el jefe, el doble de rapido)
    OJOS_ABIERTOS = [(0, 0), (1, 1), (2, 2), (3, 4), (4, 6), (5, 7), (6, 0)]    # cuantos ojos abiertos
    ENJAMBRE = [(0, 40), (2, 70), (4, 120), (5, 160), (6, 60)]                   # cuantas abejas

    def __init__(self):
        super().__init__()
        self.paleta_mar = Paleta()
        self.olas = [self.paleta_mar.reservar(len(self.OLAS)) for _ in self.PROFUNDIDADES]
        self.bruma = self.paleta_mar.reservar(3)
        self.paleta_cielo = Paleta()
        self.resplandor = self.paleta_cielo.reservar(len(self.RESPLANDOR))
        self.paleta = Paleta()
        self.caras = [self.paleta.reservar(3) for _ in self.CARAS]
        self.arista = self.paleta.reservar(1)
        self.tapa = self.paleta.reservar(1)
        self.hondo = self.paleta.reservar(1)        # el fondo de cada celda (le da profundidad)
        self.celdas = [self.paleta.reservar(len(self.LATIDO)) for _ in range(2)]   # en la cara con luz y en la de sombra
        self.miel = self.paleta.reservar(len(self.MIEL))
        self.cuenca = self.paleta.reservar(1)
        self.ancho_mar = (ANCHO // 2 + MAR_MARGEN * 2) // 2 * 2
        self.ojos = []              # (x, y, radio) de cada cuenca en el lienzo; el primero, el grande
        self.torres = []
        self.mar = self.colmena = self.cielo = None

    # ---------- El armado (una vez) ----------

    def armar(self):
        lienzo = Lienzo(self.ancho_mar, MAR_ALTO)
        yield from lienzo.pintar(self._pixel_mar)
        self.mar = lienzo.imagen()
        lienzo = Lienzo(self.ancho_mar, self.ALTO_RESPLANDOR)
        yield from lienzo.pintar(self._pixel_cielo)
        self.cielo = lienzo.imagen()
        self._planear_torres()
        lienzo = Lienzo(COLMENA_ANCHO, COLMENA_ALTO)
        yield from lienzo.pintar(self._pixel_colmena)
        self.colmena = lienzo.imagen()

    def _pixel_mar(self, x, y):
        # Arriba (y chico) es el horizonte: lejos, las olas se juntan. La fase de cada pixel es
        # la de su ola: al girar la paleta, las olas avanzan hacia abajo (hacia nosotros)
        if y < 3:
            return self.bruma + y
        cerca = y / MAR_ALTO                            # 0 en el horizonte, 1 abajo
        profundidad = min(3, max(0, int(cerca * 4 + umbral(x, y) * 0.7 - 0.35)))
        distancia = 1 / (cerca + 0.08)                  # la perspectiva: lejos, todo mas junto
        ola = distancia * 2.2 + math.sin(x / (14 + 30 * cerca) + distancia) * 0.9
        return self.olas[profundidad] + int(ola * 2) % len(self.OLAS)

    def _pixel_cielo(self, x, y):
        # Franjas que se apagan hacia arriba, con un tramado entre franja y franja
        altura = (self.ALTO_RESPLANDOR - y) / self.ALTO_RESPLANDOR      # 0 en el horizonte, 1 arriba
        nivel = int(altura ** 0.8 * 5 + umbral(x, y) - 0.5)
        return self.resplandor + nivel if nivel < len(self.RESPLANDOR) else 0

    def _planear_torres(self):
        # (centro, ancho, alto, aguja) de cada torre: las del medio, las mas altas. Se pintan
        # de atras para adelante (las altas atras)
        azar = random.Random(4)
        for numero in range(13):
            lado = (numero / 12 - 0.5) * 2              # -1 a la izquierda ... 1 a la derecha
            centro = COLMENA_ANCHO / 2 + lado * COLMENA_ANCHO * 0.42 + azar.uniform(-8, 8)
            alto = (COLMENA_ALTO - 14) * (1 - abs(lado) ** 1.5 * 0.72) * azar.uniform(0.84, 1)
            aguja = azar.choice((0.0, 0.0, 0.45, 0.7))  # cuanto se afina arriba
            self.torres.append((centro, azar.uniform(28, 40), alto, aguja))
        self.torres.sort(key=lambda torre: -torre[2])
        # El ojo grande, en la torre mas alta; los chicos, en las que siguen
        centro, ancho, alto, _ = self.torres[0]
        self.ojos.append((centro, COLMENA_ALTO - alto * 0.58, 20))
        for centro, ancho, alto, _ in self.torres[1:]:
            if len(self.ojos) < 7 and alto > 60:
                self.ojos.append((centro + azar.uniform(-0.1, 0.1) * ancho, COLMENA_ALTO - alto * azar.uniform(0.35, 0.6), 6))

    def _pixel_colmena(self, x, y):
        # La torre de mas adelante que pasa por aqui (se busca de adelante hacia atras)
        for centro, ancho, alto, aguja in reversed(self.torres):
            arriba = COLMENA_ALTO - alto
            if y < arriba - ancho * 0.25:
                continue
            altura = (COLMENA_ALTO - y) / alto          # 0 en la base, 1 arriba
            mitad = ancho / 2 * (1 - aguja * max(0.0, altura - 0.55) / 0.45)
            dx = (x + 0.5 - centro) / mitad
            if abs(dx) > 1:
                continue
            # La tapa de arriba: un hexagono achatado (plano en el medio, en punta a los costados)
            tapa = mitad * 0.42 * (1 - max(0.0, abs(dx) - 0.5) * 2)
            if y < arriba - tapa:
                continue
            if y < arriba + tapa:
                return self.tapa if y < arriba + tapa - 1 else self.arista
            return self._pixel_cara(x, y, centro, dx, altura)
        return 0

    def _pixel_cara(self, x, y, centro, dx, altura):
        # Las dos caras que se ven (la de la izquierda tiene luz) con sus celdas. Abajo, mas
        # claras: las ilumina el mar
        cara = 0 if dx < 0 else 1
        if abs(dx) > 0.9 or abs(dx) < 0.05:
            return self.arista
        for ox, oy, radio in self.ojos:
            if ((x + 0.5 - ox) / (radio * 1.25)) ** 2 + ((y + 0.5 - oy) / (radio * 0.72)) ** 2 < 1:
                return self.cuenca
        fila = int(y // CELDA_ALTO)
        corrida = x + (CELDA_ANCHO / 2 if fila % 2 else 0)
        columna = int(corrida // CELDA_ANCHO)
        lx, ly = corrida % CELDA_ANCHO, y % CELDA_ALTO
        esquina = abs(lx - CELDA_ANCHO / 2) > CELDA_ANCHO / 2 - 1.5 and abs(ly - CELDA_ALTO / 2) > 1.5
        if lx < 1 or ly < 1 or esquina:
            tono_cara = min(2, int(altura * 3 + umbral(x, y) * 0.8 - 0.4))
            return self.caras[cara] + max(0, tono_cara)
        if ly < 2 or lx < 2:
            return self.hondo                       # el borde de adentro de la celda: hondo
        # La miel que chorrea por algunas columnas de celdas
        if (columna * 7 + int(centro)) % 11 == 0 and 2 < lx < 6:
            return self.miel + int(y) // 2 % len(self.MIEL)
        celda_x = (columna + 0.5) * CELDA_ANCHO - (CELDA_ANCHO / 2 if fila % 2 else 0)
        celda_y = (fila + 0.5) * CELDA_ALTO
        anillo = int(math.hypot(celda_x - COLMENA_ANCHO / 2, (celda_y - COLMENA_ALTO) * 1.4) / 9)
        return self.celdas[cara] + anillo % len(self.LATIDO)

    # ---------- Cada cuadro ----------

    def _latido(self, t, rapido):
        # Cuanto giro la paleta del latido: avanza a golpes dobles (lub-dub) y descansa
        pulso = self.PULSO / rapido
        vuelta, edad = divmod(t, pulso)
        golpe = min(1.0, edad / 18) * 0.6 + min(1.0, max(0.0, edad - 26) / 22) * 0.4
        return (vuelta + golpe) * 4

    def dibujar(self, pantalla, vista):
        if not self.listo:
            self.terminar()
        t, luz, avance = vista.t, vista.luz, vista.avance
        furia = segun_avance(avance, [(0, 0.0), (4, 0.15), (5, 1.0), (6, 0.0)])
        self._enjambre(pantalla, vista)
        # El cielo encendido detras (se aviva con la furia de la colmena)
        self.paleta_cielo.poner(self.resplandor, [mezclar(color, (color[0] + 12, color[1], color[2]), furia)
                                                  for color in self.RESPLANDOR])
        llegada = luz * min(1.0, avance)            # (al llegar al sector, el mar y el cielo se encienden)
        self.paleta_cielo.aplicar(self.cielo, llegada)
        pantalla.blit(self.cielo, (g(-MAR_MARGEN * 2 + vista.dx * 0.8),
                                   g(self.HORIZONTE - self.ALTO_RESPLANDOR * 2 + vista.dy * 0.3)))
        # La colmena
        hundida = segun_avance(avance, self.HUNDIDA)
        cx = g(ANCHO / 2 - COLMENA_ANCHO + vista.dx * 0.5)
        cy = g(self.HORIZONTE + 6 - COLMENA_ALTO * 2 + hundida + vista.dy * 0.3)
        if cy < self.HORIZONTE:
            paleta = self.paleta
            for colores, inicio in zip(self.CARAS, self.caras):
                paleta.poner(inicio, list(colores))
            paleta.poner(self.arista, [self.ARISTA])
            paleta.poner(self.tapa, [self.TAPA])
            paleta.poner(self.hondo, [self.HONDO])
            latido = [mezclar(color, (color[0], color[1] // 2, color[2] // 2), furia * 0.5) for color in self.LATIDO]
            giro = -self._latido(t, 1 + furia)
            paleta.ciclo(self.celdas[0], latido, giro)
            paleta.ciclo(self.celdas[1], [tono(color, 0.62) for color in latido], giro)
            paleta.ciclo(self.miel, self.MIEL, -t * 0.05)
            paleta.poner(self.cuenca, [(6, 4, 2)])
            paleta.aplicar(self.colmena, luz)
            pantalla.blit(self.colmena, (cx, cy))
            self._ojos(pantalla, vista, cx, cy, furia)
        # El mar, delante de la base de la colmena
        paleta = self.paleta_mar
        for factor, inicio in zip(self.PROFUNDIDADES, self.olas):
            paleta.ciclo(inicio, [tono(color, factor) for color in self.OLAS], -t * 0.04)
        paleta.poner(self.bruma, [(78, 58, 18), (66, 48, 14), (58, 42, 12)])
        paleta.aplicar(self.mar, llegada)
        pantalla.blit(self.mar, (g(-MAR_MARGEN * 2 + vista.dx * 0.8), g(self.HORIZONTE + vista.dy * 0.3)))

    def _ojos(self, pantalla, vista, cx, cy, furia):
        # Se abren segun el avance (el grande primero) y cada uno pestañea a su ritmo
        abiertos = segun_avance(vista.avance, self.OJOS_ABIERTOS)
        mira = vista.mira if vista.mira is not None else (ANCHO / 2, ALTO / 2)
        for numero, (ox, oy, radio) in enumerate(self.ojos):
            abierto = min(1.0, max(0.0, abiertos - numero))
            ciclo = 420 + numero * 61
            edad = (vista.t + numero * 97) % ciclo
            if edad < 14:                               # el pestañeo: un cuarto de segundo
                abierto *= abs(edad - 7) / 7
            if abierto > 0.08:
                self._ojo(pantalla, cx + ox * 2, cy + oy * 2, radio * 2, abierto, furia, mira, vista.luz)

    @staticmethod
    def _ojo(pantalla, x, y, radio, abierto, furia, mira, luz):
        # Un ojo en su cuenca: el blanco (almendra), el iris que mira, la pupila en ranura, un
        # brillito y la sombra del parpado de arriba
        ancho, alto = radio * 1.2, radio * 0.68 * abierto
        blanco = tono(mezclar((56, 42, 12), (66, 30, 12), furia), luz)
        iris = tono(mezclar((102, 78, 22), (110, 48, 26), furia), luz)
        adentro = tono(mezclar((76, 54, 14), (82, 26, 16), furia), luz)
        disco(pantalla, x, y, ancho, blanco, alto)
        hacia_x, hacia_y = mira[0] - x, mira[1] - y
        largo = math.hypot(hacia_x, hacia_y) or 1
        r_iris = radio * 0.55
        px = x + hacia_x / largo * max(0.0, ancho - r_iris) * 0.8
        py = y + hacia_y / largo * max(0.0, alto - r_iris) * 0.6
        recorte = pantalla.get_clip()
        pantalla.set_clip((g(x - ancho), g(y - alto), g(ancho * 2), g(alto * 2) + 2))
        disco(pantalla, px, py, r_iris, iris)
        disco(pantalla, px, py, r_iris * 0.7, adentro)
        ranura = g(r_iris * 1.5)
        pantalla.fill((6, 3, 2), (g(px) - (2 if radio > 16 else 0), g(py) - ranura // 2 // 2 * 2,
                                  4 if radio > 16 else 2, ranura))
        pantalla.fill(tono((110, 100, 70), luz), (g(px - r_iris * 0.45), g(py - r_iris * 0.5), 4 if radio > 16 else 2, 2))
        pantalla.set_clip(recorte)
        # El parpado de arriba: una sombra sobre el borde de la almendra
        sombra = tono((20, 12, 4), luz)
        for paso in range(-int(ancho) // 2 * 2, int(ancho), 2):
            borde = alto * math.sqrt(max(0.0, 1 - (paso / ancho) ** 2))
            pantalla.fill(sombra, (g(x) + paso, g(y - borde), 2, 4 if radio > 16 else 2))

    def _enjambre(self, pantalla, vista):
        # Una bandada lejana: cada abeja da vueltas alrededor de un centro que viaja, y la forma
        # de la bandada se estira y se dobla con el tiempo (como los estorninos)
        cuantas = int(segun_avance(vista.avance, self.ENJAMBRE))
        t = vista.t
        centro_x = (t * 0.25) % (ANCHO + 600) - 300 + vista.dx * 0.3
        if centro_x < -200 or centro_x > ANCHO + 200:
            return
        centro_y = 150 + math.sin(t * 0.002) * 60 + vista.dy * 0.3
        color = tono((56, 40, 12), vista.luz)
        azar = random.Random(12)
        estira = 1.6 + math.sin(t * 0.004) * 0.9
        dobla = math.sin(t * 0.003) * 0.8
        for _ in range(cuantas):
            radio = azar.random() ** 0.6 * 70
            angulo = azar.uniform(0, math.tau) + t * azar.uniform(0.004, 0.012)
            x = math.cos(angulo) * radio * estira
            y = math.sin(angulo) * radio * 0.5 + x * x * dobla / 200
            pantalla.fill(color, (g(centro_x + x), g(centro_y + y), 2, 2))
