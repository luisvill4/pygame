"""
La base de los paisajes: el registro, la Vista, el Lienzo y la Paleta.

COMO SE ANIMA UN PAISAJE: el "color cycling" de los juegos de 16 bits
---------------------------------------------------------------------
Las piezas grandes (un planeta, un sol, el disco de un agujero negro) no se dibujan de
nuevo en cada cuadro: costaria demasiado. Se pintan UNA vez en un Lienzo que, en vez de
colores, guarda NUMEROS (indices de 1 a 255; el 0 es transparente). En cada cuadro solo
cambia la Paleta, la tabla que dice que color es cada numero. Si los numeros 10 a 17
recorren una franja del planeta y la paleta "gira" sus colores (el 10 toma el color del
11, el 11 el del 12...), la franja parece moverse, sin dibujar un solo pixel. Asi se
animaban el agua, el fuego y las auroras en las consolas de 16 bits.

    Lienzo.pintar(funcion)   la funcion(x, y) dice el numero de cada pixel de arte (se arma una vez)
    Paleta.ciclo(...)        unos numeros cuyos colores giran (con mezcla: se mueve suave)
    Paleta.poner(...)        numeros con un color fijo (o que cambia despacio con la etapa)
    Paleta.aplicar(imagen)   le pone los colores de este cuadro (con la luz) a la imagen

Cuesta casi nada: cambiar la paleta y pegar la imagen son ~0.2 ms.

Lo que se mueve de verdad (lunas, naves, el leviatan) se dibuja en cada cuadro, en la
grilla de 2 px, con lo que diga la Vista.

LA VISTA: todo sale de ella
---------------------------
dibujar() no cambia nada (puede correr varias veces por paso o ninguna): todo lo que se ve
sale de la Vista: el tiempo 't', la luz, el corrimiento del paralaje, el AVANCE por el
sector (0 recien llegado, 1 a 4 los tramos, 5 el jefe, 6 el jefe vencido; con decimales
mientras pasa de uno a otro) y hacia donde mira el paisaje (la nave). Lo que parece azar
sale de un random.Random con una semilla fija: el mismo 't', el mismo dibujo.

ARMAR DE A POCO
---------------
Pintar un Lienzo tarda unas decimas de segundo. Para que no se trabe nada, cada paisaje
arma sus piezas con un generador (armar) que hace 'yield' cada tanto, y preparar(hasta)
avanza hasta esa hora: la Presentacion y el Inicio lo llaman en cada paso, como los giros
de la nave. Si alguien dibuja un paisaje que no termino, se termina en el momento.
"""
import math
import time

import pygame

from juego.config import ANCHO, ALTO, PIXEL_ARTE
from juego.dibujo import en_grilla

g = en_grilla                   # (se usa en cada linea: corto a proposito)
TECHO = 110                     # ningun color del fondo pasa de esto por canal
PAISAJES = {}                   # ambiente -> clase (el registro)

# Tramado ordenado (Bayer 4x4): para pasar de un tono a otro sin una linea dura, como en
# los dibujos de 16 bits. umbral(x, y) da un numero de 0 a 1 que cambia pixel a pixel
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def paisaje(ambiente):
    # Decorador: anota la clase en el registro con el nombre de su ambiente
    def registrar(clase):
        PAISAJES[ambiente] = clase
        return clase
    return registrar


def umbral(x, y):
    return (BAYER[y % 4][x % 4] + 0.5) / 16


# ---------- Colores ----------

def tono(color, luz):
    # El color a 'luz' de brillo (1 = como esta), sin pasar el techo del fondo
    return (min(TECHO, int(color[0] * luz)), min(TECHO, int(color[1] * luz)), min(TECHO, int(color[2] * luz)))


def mezclar(a, b, cuanto):
    # De 'a' (cuanto = 0) a 'b' (cuanto = 1)
    return (int(a[0] + (b[0] - a[0]) * cuanto), int(a[1] + (b[1] - a[1]) * cuanto),
            int(a[2] + (b[2] - a[2]) * cuanto))


def suave(x):
    # De 0 a 1 sin golpes (para que lo que llega frene al llegar)
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def segun_avance(avance, puntos):
    # Un valor que cambia con el avance por el sector. 'puntos' = [(avance, valor)...] en
    # orden: entre punto y punto se mezcla suave (asi nada cambia de golpe al pasar de tramo)
    if avance <= puntos[0][0]:
        return puntos[0][1]
    for (a, valor_a), (b, valor_b) in zip(puntos, puntos[1:]):
        if avance <= b:
            return valor_a + (valor_b - valor_a) * suave((avance - a) / (b - a))
    return puntos[-1][1]


# ---------- La Vista ----------

class Vista:
    # Lo que un paisaje necesita saber para dibujarse en este cuadro (lo arma el Fondo)
    def __init__(self, t, luz=1.0, dx=0.0, dy=0.0, avance=3.0, mira=None):
        self.t = t                      # pasos del fondo (con la fraccion: suave a cualquier FPS)
        self.luz = luz                  # 1 en los menus, BRILLO_FONDO_JUGANDO jugando
        self.dx, self.dy = dx, dy       # cuanto se corre por el paralaje
        self.avance = avance            # 0 recien llegado, 1-4 los tramos, 5 el jefe, 6 vencido
        self.mira = mira                # (x, y) adonde miran los ojos del paisaje (la nave), o None


# ---------- El Lienzo ----------

class Lienzo:
    # Un mapa de numeros de color, en pixeles de arte (cada uno se ve de 2x2)
    def __init__(self, ancho, alto):
        self.ancho, self.alto = ancho, alto
        self.superficie = pygame.Surface((ancho, alto), depth=8)
        self.superficie.fill(0)

    def pintar(self, funcion, renglones_por_tanda=1):
        # Generador: funcion(x, y) da el numero de cada pixel (0 = transparente). Hace
        # 'yield' cada unos renglones: asi se arma de a poco sin trabar el juego
        pixeles = pygame.PixelArray(self.superficie)
        for y in range(self.alto):
            for x in range(self.ancho):
                indice = funcion(x, y)
                if indice:
                    pixeles[x, y] = indice
            if y % renglones_por_tanda == 0:
                yield
        pixeles.close()

    def imagen(self):
        # La imagen para pegar: al doble (cada pixel de arte, 2x2) y el 0 transparente
        imagen = pygame.transform.scale(self.superficie, (self.ancho * PIXEL_ARTE, self.alto * PIXEL_ARTE))
        imagen.set_colorkey(0)
        return imagen


# ---------- La Paleta ----------

class Paleta:
    # Los 256 colores de un Lienzo. Cada parte del dibujo RESERVA sus numeros al armarse,
    # y en cada cuadro el paisaje les pone sus colores (fijos o girando)
    def __init__(self):
        self.colores = [(0, 0, 0)] * 256
        self.libre = 1                  # (el 0 es el transparente)

    def reservar(self, cantidad):
        # Aparta 'cantidad' numeros seguidos y devuelve el primero
        inicio = self.libre
        self.libre += cantidad
        if self.libre > 256:
            raise ValueError("la paleta se lleno: un Lienzo tiene 255 colores")
        return inicio

    def poner(self, inicio, colores):
        # Colores fijos desde el numero 'inicio'
        for i, color in enumerate(colores):
            self.colores[inicio + i] = color

    def ciclo(self, inicio, colores, corrimiento):
        # Los numeros desde 'inicio' toman los 'colores' corridos 'corrimiento' lugares. Con
        # decimales mezcla los dos vecinos: el giro se ve suave y no a saltos
        cantidad = len(colores)
        entero = math.floor(corrimiento)
        resto = corrimiento - entero
        for i in range(cantidad):
            a = colores[(i + entero) % cantidad]
            b = colores[(i + entero + 1) % cantidad]
            self.colores[inicio + i] = mezclar(a, b, resto)

    def aplicar(self, imagen, luz):
        # (solo los numeros reservados: los demas no se usan)
        imagen.set_palette([tono(color, luz) for color in self.colores[:self.libre]])


def rampa(color, factores):
    # Una tira de colores para un ciclo: el color por cada factor (vetas claras y oscuras)
    return [tono(color, factor) for factor in factores]


# ---------- Dibujos chicos (en cada cuadro) ----------

class Boceto:
    # Una hoja en pixeles de arte (la mitad de la pantalla) para dibujar lo que se mueve con
    # pygame.draw, que es rapido, sin salirse de la grilla: se dibuja aqui y se pega al doble.
    # Las medidas se dan en pixeles de pantalla
    TRANSPARENTE = (255, 0, 255)        # (ningun color del fondo llega a 255)

    def __init__(self):
        self.hoja = pygame.Surface((ANCHO // PIXEL_ARTE, ALTO // PIXEL_ARTE))
        self.caja = None                # lo que se uso de la hoja (para pegar solo eso)

    def empezar(self):
        self.hoja.fill(self.TRANSPARENTE)
        self.caja = None

    def ovalo(self, x, y, rx, ry, color):
        # Un ovalo lleno con centro (x, y) y radios rx, ry
        ancho, alto = max(1, round(rx * 2 / PIXEL_ARTE)), max(1, round(ry * 2 / PIXEL_ARTE))
        rect = pygame.Rect(round(x / PIXEL_ARTE - ancho / 2), round(y / PIXEL_ARTE - alto / 2), ancho, alto)
        pygame.draw.ellipse(self.hoja, color, rect)
        self.caja = rect if self.caja is None else self.caja.union(rect)

    def pegar(self, pantalla):
        if self.caja is None:
            return
        caja = self.caja.clip(self.hoja.get_rect())
        if caja.width and caja.height:
            grande = pygame.transform.scale(self.hoja.subsurface(caja), (caja.width * PIXEL_ARTE, caja.height * PIXEL_ARTE))
            grande.set_colorkey(self.TRANSPARENTE)
            pantalla.blit(grande, (caja.x * PIXEL_ARTE, caja.y * PIXEL_ARTE))


def disco(pantalla, cx, cy, rx, color, ry=None):
    # Un ovalo lleno en la grilla: renglones de 2 px de alto y anchos pares
    ry = rx if ry is None else ry
    if rx < 1 or ry < 1:
        return
    cx, cy = g(cx), g(cy)
    for y in range(-g(ry), g(ry), 2):
        mitad = g(rx * math.sqrt(max(0.0, 1 - ((y + 1) / ry) ** 2)))
        if mitad > 0:
            pantalla.fill(color, (cx - mitad, cy + y, mitad * 2, 2))


def esfera(radio, claro, oscuro, luz_desde=(-0.6, -0.5), bandas=0, semilla=0):
    # Un planeta chico en pixel art (ya en pixeles de pantalla): cuatro tonos con luz y
    # sombra, y un tramado entre tono y tono. 'bandas' > 0: franjas como las de un gaseoso
    radio = g(radio)
    lado = radio * 2
    imagen = pygame.Surface((lado, lado), pygame.SRCALPHA)
    tonos = [mezclar(oscuro, (0, 0, 0), 0.5), oscuro, mezclar(claro, oscuro, 0.5), claro]
    largo = math.hypot(*luz_desde)
    lx, ly = luz_desde[0] / largo, luz_desde[1] / largo
    for y in range(0, lado, 2):
        for x in range(0, lado, 2):
            nx, ny = (x + 1 - radio) / radio, (y + 1 - radio) / radio
            d = nx * nx + ny * ny
            if d > 1:
                continue
            nz = math.sqrt(1 - d)
            luz_aqui = max(0.0, nx * lx + ny * ly + nz * 0.55)
            if bandas:
                luz_aqui *= 0.84 + 0.16 * math.sin(ny * bandas + semilla)
            nivel = luz_aqui * 3.2
            indice = int(nivel)
            if nivel - indice > 0.75 and (x // 2 + y // 2) % 2 == 0:     # el tramado entre tonos
                indice += 1
            imagen.fill(tonos[min(3, indice)], (x, y, 2, 2))
    return imagen


# ---------- La clase base ----------

class Paisaje:
    # Template Method: cada paisaje escribe armar() (las piezas grandes, de a poco) y
    # dibujar(pantalla, vista). La base guarda las imagenes chicas por brillo y lleva el armado
    nombre = ""

    def __init__(self):
        self._imagenes = {}
        self._armado = self.armar()
        self.listo = False

    def armar(self):
        # Generador: arma las piezas grandes (Lienzos) y hace 'yield' cada tanto
        return
        yield

    def preparar(self, hasta):
        # Sigue armando hasta la hora 'hasta' (time.perf_counter) o hasta terminar
        while not self.listo and time.perf_counter() < hasta:
            try:
                next(self._armado)
            except StopIteration:
                self.listo = True

    def terminar(self):
        self.preparar(math.inf)

    def imagen(self, clave, luz, fabrica):
        # Una imagen chica a ese brillo; 'fabrica(luz)' la arma la primera vez
        if (clave, luz) not in self._imagenes:
            self._imagenes[(clave, luz)] = fabrica(luz)
        return self._imagenes[(clave, luz)]

    def dibujar(self, pantalla, vista):
        pass
