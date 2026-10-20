"""
Nebulosa Carmesi: EL SOL MORIBUNDO ("el aire arde").

Una gigante roja enorme en la esquina, pintada una vez: la superficie es un "plasma" que,
con el color cycling, HIERVE (las manchas se arman y se deshacen como en una olla); la
corona echa rayos hacia afuera y por el borde suben ARCOS DE PLASMA que se encienden y se
apagan despacio, cada uno a su ritmo. Cada tanto el sol escupe una EYECCION: una onda que
sale del borde y se abre hacia el espacio.

Y delante del sol cruza la ARMADA IMPERIAL (la flota del Acorazado): siluetas a contraluz.
Mientras avanzas por el sector aparecen mas naves (una exploradora, despues una escuadra,
en el asedio la flota entera con su acorazado); con el jefe el sol se enoja (mas caliente y
mas eyecciones). Con el avance, ademas, el sol baja desde la esquina: te acercas.
"""
import math
import random

from juego.config import ANCHO
from juego.paisajes.base import (Paisaje, Lienzo, Paleta, paisaje, g, tono, mezclar, segun_avance, rampa,
                                 umbral)
import pygame


class Ruido:
    # Ruido "de valores": una grilla de numeros al azar que se mezclan suave entre si.
    # Da manchas sin bordes, como nubes (la base del plasma del sol)
    LADO = 32

    def __init__(self, semilla):
        azar = random.Random(semilla)
        self.valores = [[azar.random() for _ in range(self.LADO)] for _ in range(self.LADO)]

    def __call__(self, x, y):
        x0, y0 = math.floor(x), math.floor(y)
        fx, fy = x - x0, y - y0
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        lado, v = self.LADO, self.valores
        a, b = v[y0 % lado][x0 % lado], v[y0 % lado][(x0 + 1) % lado]
        c, d = v[(y0 + 1) % lado][x0 % lado], v[(y0 + 1) % lado][(x0 + 1) % lado]
        arriba, abajo = a + (b - a) * fx, c + (d - c) * fx
        return arriba + (abajo - arriba) * fy


# Las naves de la Armada, vistas de costado yendo hacia la derecha. Se arman con un "plano"
# (largo, alto, semilla): el casco con la proa en punta, torres y antenas arriba, la quilla
# abajo, ventanitas y los motores atras. Despues se pintan: '#' casco, '=' el borde que
# ilumina el sol (arriba), 'o' ventanitas, '*' motores y '-' la estela del motor
FRAGATA, CRUCERO, ACORAZADO = (40, 8, 3), (72, 13, 5), (124, 22, 8)
COLORES_NAVE = {"#": (22, 9, 14), "=": (78, 30, 22), "o": (84, 50, 28), "*": (104, 50, 22), "-": (56, 20, 14)}


def plano_de_nave(largo, alto, semilla):
    # La nave como un diccionario (x, y) -> letra, en pixeles de arte
    azar = random.Random(semilla)
    casco = set()
    medio = alto * 0.55                     # la linea de flotacion (abajo hay quilla, arriba cubierta)
    for x in range(largo):
        punta = min(1.0, (largo - x) / (largo * 0.32)) ** 0.7      # la proa se afina
        arriba = medio - alto * 0.32 * punta
        abajo = medio + alto * 0.3 * punta * (0.75 if x > largo * 0.6 else 1)
        for y in range(int(arriba), int(abajo) + 1):
            casco.add((x, y))
    # Torres: bloques escalonados sobre la cubierta; la del puente, la mas alta y atras
    torres = [(int(largo * 0.18), int(largo * 0.16), alto * 0.5)]
    for _ in range(semilla):
        torres.append((azar.randrange(int(largo * 0.3), int(largo * 0.7)), azar.randrange(3, 8), alto * azar.uniform(0.12, 0.3)))
    for x0, ancho, altura in torres:
        base = int(medio - alto * 0.32)
        for escalon in range(3):
            for x in range(x0 + escalon * 2, x0 + ancho - escalon):
                for y in range(int(base - altura * (escalon + 1) / 3), base):
                    casco.add((x, y))
    antena = int(largo * 0.18) + 3
    for y in range(int(medio - alto * 0.32 - alto * 0.5 - alto * 0.3), int(medio - alto * 0.32 - alto * 0.5)):
        casco.add((antena, y))
    # Torretas bajo la quilla
    for x0 in range(int(largo * 0.25), int(largo * 0.75), max(6, largo // 6)):
        for x in range(x0, x0 + 3):
            casco.add((x, int(medio + alto * 0.3) + 1))
    plano = {}
    for x, y in casco:
        letra = "=" if (x, y - 1) not in casco or (x + 1, y) not in casco and (x, y - 2) not in casco else "#"
        plano[(x, y)] = letra
    # Ventanitas en una fila, de a tramos
    fila = int(medio - 1)
    for x in range(int(largo * 0.25), int(largo * 0.8)):
        if (x, fila) in casco and x % 3 == 0 and (x // 9) % 3 != 2:
            plano[(x, fila)] = "o"
    # Los motores: la cola, y una estela corta atras
    for y in range(int(medio - alto * 0.22), int(medio + alto * 0.22) + 1):
        if (0, y) in casco:
            plano[(0, y)] = plano[(1, y)] = "*"
            for x in range(-1, -max(3, largo // 14), -1):
                if y % 2 == 0 or x > -3:
                    plano[(x, y)] = "-"
    return plano


def silueta(forma, luz):
    # La nave en pixeles de 2x2, a ese brillo
    plano = plano_de_nave(*forma)
    xs = [x for x, _ in plano]
    ys = [y for _, y in plano]
    x0, y0 = min(xs), min(ys)
    imagen = pygame.Surface(((max(xs) - x0 + 1) * 2, (max(ys) - y0 + 1) * 2), pygame.SRCALPHA)
    for (x, y), letra in plano.items():
        imagen.fill(tono(COLORES_NAVE[letra], luz), ((x - x0) * 2, (y - y0) * 2, 2, 2))
    return imagen


@paisaje("brasas")
class SolMoribundo(Paisaje):
    nombre = "EL SOL MORIBUNDO"
    RADIO = 118                     # en pixeles de arte (en pantalla, el doble)
    CORONA = 1.5                    # hasta donde llega la corona (en radios)
    # Que parte del sol se pinta (en radios desde el centro): lo que puede verse en pantalla
    DESDE, HASTA = (-1.5, -0.8), (0.8, 1.5)
    # Donde esta el centro en la pantalla segun el avance: baja desde la esquina
    LUGARES = [(0, (1300, -260)), (1, (1010, 10)), (3, (950, 56)), (5, (906, 92)), (6, (930, 70))]
    SUPERFICIE = ((100, 44, 22), (94, 38, 20), (86, 30, 18), (78, 25, 18), (86, 30, 18), (94, 38, 20),
                  (102, 48, 24), (108, 56, 28), (102, 48, 24), (94, 38, 20), (84, 28, 18), (92, 36, 20))
    TONOS = (0.0, 0.3, 0.55)        # del centro del disco al borde: cuanto se oscurece (el borde de un sol es mas oscuro)
    OSCURO = (40, 6, 12)
    CORONA_COLORES = ((62, 18, 16), (42, 11, 14), (28, 7, 12))
    VETAS = (1.0, 1.15, 1.28, 1.15, 1.0, 0.9, 0.84, 0.9)
    # Los arcos de plasma: (angulo en el borde, alto, abertura, periodo en pasos)
    ARCOS = ((102, 0.14, 0.36, 1500), (127, 0.22, 0.46, 2100), (152, 0.12, 0.3, 1700),
             (176, 0.25, 0.5, 2600), (204, 0.16, 0.38, 1900))
    EYECCION_CADA = 3000            # una eyeccion cada 50 s (con el jefe, cada 25 s)...
    EYECCION_DURA = 600             # ...que tarda 10 s en abrirse y apagarse
    FLOTA_VELOCIDAD = 0.45          # px por paso
    FLOTA_PASA = 3800               # cada cuanto vuelve a pasar (lo que tarda en cruzar, y un respiro)
    # La flota: (dibujo, adelanto sobre la primera, altura, desde que avance aparece)
    FLOTA = ((FRAGATA, 0, 168, 1.5), (CRUCERO, -170, 120, 2.5), (FRAGATA, -190, 226, 2.5),
             (ACORAZADO, -470, 160, 3.5), (CRUCERO, -660, 88, 3.5), (FRAGATA, -700, 262, 3.5),
             (FRAGATA, -760, 132, 4.5))

    def __init__(self):
        super().__init__()
        self.ruido = Ruido(7)
        self.ruido_fino = Ruido(11)
        self.paleta = Paleta()
        self.superficie = [self.paleta.reservar(len(self.SUPERFICIE)) for _ in self.TONOS]
        self.manchas = self.paleta.reservar(2)
        self.corona = [self.paleta.reservar(8) for _ in self.CORONA_COLORES]
        self.arcos = [(self.paleta.reservar(6), self.paleta.reservar(1)) for _ in self.ARCOS]
        self.ancho = int((self.HASTA[0] - self.DESDE[0]) * self.RADIO) // 2 * 2
        self.alto = int((self.HASTA[1] - self.DESDE[1]) * self.RADIO) // 2 * 2
        self.sol = None

    # ---------- El armado (una vez) ----------

    def armar(self):
        lienzo = Lienzo(self.ancho, self.alto)
        yield from lienzo.pintar(self._pixel)
        for numero in range(len(self.ARCOS)):
            self._pintar_arco(lienzo.superficie, numero)
            yield
        self.sol = lienzo.imagen()

    def _centro_en_lienzo(self):
        return -self.DESDE[0] * self.RADIO, -self.DESDE[1] * self.RADIO

    def _pixel(self, x, y):
        cx, cy = self._centro_en_lienzo()
        nx, ny = (x + 0.5 - cx) / self.RADIO, (y + 0.5 - cy) / self.RADIO
        d = math.hypot(nx, ny)
        if d < 1:
            return self._pixel_disco(x, y, nx, ny, d)
        if d < self.CORONA:
            return self._pixel_corona(x, y, nx, ny, d)
        return 0

    def _pixel_disco(self, x, y, nx, ny, d):
        nz = math.sqrt(1 - d * d)
        longitud, latitud = math.atan2(nx, nz), math.asin(ny)
        u, v = longitud * 3.2, latitud * 3.2
        if nz > 0.3:
            mancha = self.ruido(u * 2.4 + 20, v * 2.4 + 9)
            if mancha > 0.9:
                return self.manchas
            if mancha > 0.85:
                return self.manchas + 1
        plasma = self.ruido(u, v) * 0.6 + self.ruido_fino(u * 2.6 + 5, v * 2.6) * 0.4
        borde = 0 if nz > 0.62 else 1 if nz > 0.3 else 2
        if borde < 2 and umbral(x, y) > 0.5 and (nz - (0.3, 0.62)[1 - borde]) < 0.05:
            borde += 1                                      # (el tramado entre tono y tono)
        cantidad = len(self.SUPERFICIE)
        return self.superficie[borde] + int(plasma * cantidad * 1.6) % cantidad

    def _pixel_corona(self, x, y, nx, ny, d):
        angulo = math.atan2(ny, nx)
        caida = 1 - (d - 1) / (self.CORONA - 1)
        rayos = 0.5 + 0.5 * self.ruido(angulo * 6 + 40, 3.3)
        fuerza = caida ** 1.6 * rayos * 3 + umbral(x, y) * 0.9 - 0.45
        if fuerza < 0.5:
            return 0
        nivel = 0 if fuerza > 2.2 else 1 if fuerza > 1.3 else 2
        fase = int((d * 4 - self.ruido(angulo * 9, 7) * 1.2) * 8) % 8
        return self.corona[nivel] + fase

    def _pintar_arco(self, superficie, numero):
        # Un arco de plasma: discos sobre la curva (el halo y despues el centro). El numero de
        # color del centro cambia a lo largo del arco: con el ciclo, el plasma corre por adentro
        angulo, alto, abertura, _ = self.ARCOS[numero]
        centro, halo = self.arcos[numero]
        cx, cy = self._centro_en_lienzo()
        pie = math.radians(angulo)
        puntos = []
        for i in range(91):
            s = i / 90
            a = pie + (s - 0.5) * abertura
            r = self.RADIO * (1 + alto * math.sin(math.pi * s))
            puntos.append((cx + math.cos(a) * r, cy + math.sin(a) * r, s))
        for x, y, s in puntos:
            pygame.draw.circle(superficie, halo, (round(x), round(y)), 3)
        for x, y, s in puntos:
            pygame.draw.circle(superficie, centro + int(s * 24) % 6, (round(x), round(y)), 2 if 0.1 < s < 0.9 else 1)

    # ---------- Cada cuadro ----------

    def _colores(self, vista, enojo):
        paleta, t = self.paleta, vista.t
        respira = 1 + 0.07 * math.sin(t * 0.0075)          # el sol late despacio (~14 s)
        caliente = [mezclar(color, (110, 78, 34), enojo * 0.35) for color in self.SUPERFICIE]
        for oscuro, inicio in zip(self.TONOS, self.superficie):
            paleta.ciclo(inicio, [tono(mezclar(color, self.OSCURO, oscuro), respira) for color in caliente], t * 0.03)
        paleta.poner(self.manchas, [(34, 8, 12), (58, 16, 16)])
        for color, inicio in zip(self.CORONA_COLORES, self.corona):
            paleta.ciclo(inicio, rampa(tono(color, respira), self.VETAS), -t * 0.06)
        for (_, _, _, periodo), (centro, halo), numero in zip(self.ARCOS, self.arcos, range(len(self.ARCOS))):
            # Cada arco se enciende y se apaga a su ritmo (los de mas, con mas avance)
            vivo = max(0.0, math.sin(t / periodo * math.tau + numero * 1.7)) * min(1.0, 0.35 + enojo + vista.avance * 0.15)
            plasma = [(108, 58, 26), (100, 44, 22), (88, 32, 20), (76, 26, 20), (88, 32, 20), (100, 44, 22)]
            fondo = self.CORONA_COLORES[1]
            paleta.ciclo(centro, [mezclar(fondo, color, vivo) for color in plasma], t * 0.08)
            paleta.poner(halo, [mezclar(fondo, (64, 20, 16), vivo)])

    def dibujar(self, pantalla, vista):
        if not self.listo:
            self.terminar()
        avance, luz = vista.avance, vista.luz
        enojo = segun_avance(avance, [(0, 0.0), (4, 0.1), (5, 1.0), (6, 0.2)])
        cx = segun_avance(avance, [(a, lugar[0]) for a, lugar in self.LUGARES]) + vista.dx * 0.4
        cy = segun_avance(avance, [(a, lugar[1]) for a, lugar in self.LUGARES]) + vista.dy * 0.4
        self._colores(vista, enojo)
        self.paleta.aplicar(self.sol, luz)
        izquierda = g(cx) + int(self.DESDE[0] * self.RADIO) * 2
        arriba = g(cy) + int(self.DESDE[1] * self.RADIO) * 2
        pantalla.blit(self.sol, (izquierda, arriba))
        self._eyeccion(pantalla, vista, cx, cy, enojo)
        self._flota(pantalla, vista)

    def _eyeccion(self, pantalla, vista, cx, cy, enojo):
        # Una onda que sale del borde y se abre: un arco punteado que crece y se apaga
        cada = self.EYECCION_CADA // 2 if enojo > 0.5 else self.EYECCION_CADA
        vuelta, edad = divmod(vista.t, cada)
        if edad > self.EYECCION_DURA:
            return
        azar = random.Random(int(vuelta) * 5 + 2)
        angulo = math.radians(azar.uniform(110, 200))
        avance = edad / self.EYECCION_DURA
        radio = self.RADIO * 2 * (1.05 + avance * 1.6)
        abertura = 0.25 + avance * 0.35
        apagarse = 1 - avance
        for capa, color in ((0, (104, 54, 26)), (10, (72, 26, 18)), (22, (44, 12, 14))):
            if capa > radio - self.RADIO * 2:
                continue
            for i in range(48):
                if (i + capa // 10) % 2:            # (un punteado quieto)
                    continue
                a = angulo + (i / 47 - 0.5) * abertura
                curva = 1 - 0.18 * ((i / 47 - 0.5) * 2) ** 2      # el frente, un poco abombado
                r = (radio - capa) * curva
                pantalla.fill(tono(color, vista.luz * apagarse), (g(cx + math.cos(a) * r), g(cy + math.sin(a) * r), 4, 2))

    def _flota(self, pantalla, vista):
        # La Armada cruza de izquierda a derecha en formacion. Cada nave aparece desde cierto
        # avance (sale de la bruma: se va aclarando en cuatro pasos)
        vuelta, edad = divmod(vista.t, self.FLOTA_PASA)
        frente = -120 + edad * self.FLOTA_VELOCIDAD
        for numero, (forma, adelanto, altura, desde) in enumerate(self.FLOTA):
            presencia = min(1.0, max(0.0, vista.avance - desde + 0.5))
            if presencia <= 0:
                continue
            x = frente + adelanto + vista.dx * 0.6
            if x > ANCHO or x + forma[0] * 2 < 0:
                continue
            y = altura + math.sin(vista.t * 0.01 + numero) * 3 + vista.dy * 0.6
            imagen = self.imagen(forma, vista.luz, lambda luz, f=forma: silueta(f, luz))
            if presencia < 1:
                imagen = imagen.copy()
                imagen.set_alpha(int(presencia * 4) * 64)
            pantalla.blit(imagen, (g(x), g(y)))
