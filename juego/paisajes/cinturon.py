"""
Cinturon Exterior: EL GIGANTE ANILLADO ("donde empieza todo").

Un gigante de gas con anillos, de verdad en 3D (pintado una vez): las franjas siguen la
latitud, los anillos le hacen sombra al planeta y el planeta a los anillos. Con el color
cycling las franjas corren como corrientes de viento (cada una a su velocidad y algunas
al reves, como en Jupiter) y los anillos giran (los de adentro mas rapido, como en un
sistema de verdad). Dos lunas lo rodean y pasan por delante y por detras.

En el hemisferio sur hay una TORMENTA, un remolino palido. Es un ojo dormido: mientras
avanzas por el sector se va tiñendo y, cuando llega el jefe (El Ojo), se abre y te sigue
con la pupila. Al vencerlo, se vuelve a dormir.

Con el avance: el planeta sube desde abajo (te vas acercando) tramo a tramo. Y cada tanto
cruza un COMETA, con la cola del lado contrario al sol (el puntito de arriba a la izquierda).
"""
import math
import random

from juego.config import ANCHO, ALTO
from juego.paisajes.base import (Paisaje, Lienzo, Paleta, paisaje, g, tono, mezclar, segun_avance, rampa,
                                 umbral, esfera, disco)

NOCHE = (4, 6, 14)              # el lado de noche: mas oscuro que el espacio (tapa las estrellas)


def unitario(x, y, z):
    largo = math.sqrt(x * x + y * y + z * z)
    return x / largo, y / largo, z / largo


def punto(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def rotar_z(v, angulo):
    # Gira un vector en el plano de la pantalla (la inclinacion del planeta)
    c, s = math.cos(angulo), math.sin(angulo)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2])


@paisaje("asteroides")
class GiganteAnillado(Paisaje):
    nombre = "EL GIGANTE ANILLADO"
    RADIO = 74                      # en pixeles de arte (en pantalla, el doble)
    ELEVACION = 0.2                 # radianes: lo vemos un poco desde arriba de los anillos
    INCLINACION = -0.3              # radianes: el eje torcido en la pantalla
    LUZ = unitario(-0.75, -0.42, 0.5)   # el sol: arriba a la izquierda y un poco de nuestro lado
    # Los anillos, en radios del planeta: (desde, hasta, color, velocidad del giro)
    ANILLOS = ((1.25, 1.52, (40, 46, 64), 0.06),       # el C: tenue y transparente
               (1.58, 1.98, (86, 90, 98), 0.045),      # el B: el brillante
               (2.08, 2.38, (64, 70, 84), 0.035))      # el A (entre el B y el A, el hueco)
    # Las franjas: el color de cada tipo y como corre (corrimiento por paso; negativo = al reves)
    FRANJAS = (((88, 98, 104), 0.02), ((60, 80, 100), -0.016), ((78, 76, 92), 0.03), ((40, 56, 84), -0.024))
    ORDEN_FRANJAS = (0, 1, 2, 0, 3, 1, 0, 2, 1, 0, 3, 2, 1)
    SOMBRAS = (1.0, 0.7, 0.45, 0.24)    # los cuatro tonos de luz (del lado del sol a la noche)
    VETAS = (1.0, 1.05, 1.1, 1.06, 0.98, 0.92, 0.88, 0.94)   # la tira que gira en cada franja
    VETAS_ANILLO = (1.0, 1.08, 1.12, 1.05, 0.95, 0.85, 0.8, 0.9)
    # La tormenta (el ojo dormido): donde esta (longitud, latitud) y que tan grande
    TORMENTA = (-0.42, 0.36)
    TORMENTA_RADIOS = (0.34, 0.15)
    # Donde esta el centro del planeta en la pantalla segun el avance: sube desde abajo
    ALTURAS = [(0, ALTO + 200), (1, 520), (2, 474), (3, 436), (4, 404), (5, 384), (6, 404)]
    LADO = [(0, 790), (3, 730), (5, 700), (6, 712)]
    OJO = [(0, 0.0), (3, 0.0), (4, 0.3), (5, 1.0), (6, 0.12)]   # cuanto esta abierto el ojo
    COMETA_CADA, COMETA_DURA = 2400, 900    # un cometa cada 40 s, que tarda 15 s en cruzar
    SOL = (112, 84)                         # el sol lejano (en pantalla)

    def __init__(self):
        super().__init__()
        e, i = self.ELEVACION, self.INCLINACION
        self.polo = rotar_z((0, -math.cos(e), math.sin(e)), i)          # el eje (y la normal de los anillos)
        self.este = rotar_z((1, 0, 0), i)                               # dos ejes del ecuador
        self.frente = rotar_z((0, math.sin(e), math.cos(e)), i)
        self.ancho = 2 * int(self.ANILLOS[-1][1] * self.RADIO + 6)
        self.alto = 2 * self.RADIO + 6
        # Los numeros de la paleta de cada parte
        self.paleta = Paleta()
        self.franjas = [[self.paleta.reservar(8) for _ in self.SOMBRAS] for _ in self.FRANJAS]
        self.remolino = [self.paleta.reservar(12) for _ in range(2)]    # la tormenta, con luz y sin
        self.iris = self.paleta.reservar(2)                             # el centro y su borde
        self.anillos = [[self.paleta.reservar(8) for _ in range(2)] for _ in self.ANILLOS]
        self.anillos_en_sombra = self.paleta.reservar(len(self.ANILLOS))
        self.noche = self.paleta.reservar(1)
        self.atmosfera = self.paleta.reservar(1)
        self.centro_tormenta = self._en_pantalla(*self.TORMENTA)
        self.planeta = None

    # ---------- El armado (una vez) ----------

    def armar(self):
        lienzo = Lienzo(self.ancho, self.alto)
        yield from lienzo.pintar(self._pixel)
        self.planeta = lienzo.imagen()

    def _en_pantalla(self, longitud, latitud):
        # Donde cae un punto de la superficie (longitud, latitud), relativo al centro, en pixeles de arte
        c = math.cos(latitud)
        x, y = (c * (math.sin(longitud) * self.este[k] + math.cos(longitud) * self.frente[k])
                + math.sin(latitud) * self.polo[k] for k in range(2))
        return x * self.RADIO, y * self.RADIO

    def _anillo(self, distancia):
        # Que anillo hay a esa distancia del centro (en radios), o None
        for numero, (desde, hasta, _, _) in enumerate(self.ANILLOS):
            if desde <= distancia < hasta:
                return numero
        return None

    def _pixel(self, x, y):
        # El numero de color del pixel (x, y): un rayo que sale de la pantalla y choca con
        # los anillos y/o el planeta (el que este mas cerca de nosotros gana)
        px = (x + 0.5 - self.ancho / 2) / self.RADIO
        py = (y + 0.5 - self.alto / 2) / self.RADIO
        polo = self.polo
        # El anillo: donde el rayo cruza el plano del ecuador
        pz = -(px * polo[0] + py * polo[1]) / polo[2]
        en_plano = (px, py, pz)
        u, v = punto(en_plano, self.este), punto(en_plano, self.frente)
        distancia = math.hypot(u, v)
        numero = self._anillo(distancia)
        sobre_planeta = px * px + py * py < 1
        superficie_z = math.sqrt(1 - px * px - py * py) if sobre_planeta else 0
        if numero is not None and (not sobre_planeta or pz > superficie_z):
            transparente = numero == 0 and umbral(x, y) > 0.6     # el anillo C deja ver lo de atras
            if not transparente:
                return self._pixel_anillo(x, y, en_plano, distancia, math.atan2(v, u), numero)
        if sobre_planeta:
            return self._pixel_planeta(x, y, (px, py, superficie_z))
        return 0

    def _pixel_anillo(self, x, y, lugar, distancia, angulo, numero):
        # Si el planeta le tapa el sol: en sombra
        luz = self.LUZ
        t = -punto(lugar, luz)
        if t > 0:
            cerca = [lugar[k] + t * luz[k] for k in range(3)]
            if punto(cerca, cerca) < 1:
                return self.anillos_en_sombra + numero
        # Anillitos mas densos y mas ralos, y la veta que gira
        densidad = 0 if math.sin(distancia * 90 + math.sin(distancia * 37) * 2) > -0.2 else 1
        fase = int((angulo / math.tau * 6 + distancia * 3) * 8) % 8
        return self.anillos[numero][densidad] + fase

    def _pixel_planeta(self, x, y, s):
        polo, luz = self.polo, self.LUZ
        brillo = punto(s, luz)
        if brillo < 0.04:
            return self.noche
        # La sombra de los anillos sobre el planeta
        en_sombra = 0
        hacia_polo = punto(luz, polo)
        if abs(hacia_polo) > 1e-6:
            t = -punto(s, polo) / hacia_polo
            if t > 0:
                cruce = [s[k] + t * luz[k] for k in range(3)]
                distancia = math.hypot(punto(cruce, self.este), punto(cruce, self.frente))
                numero = self._anillo(distancia)
                if numero is not None:
                    en_sombra = 1 if numero == 0 else 2     # (el anillo C es ralo: su sombra, suave)
        nivel = brillo * 3.3                # 0 = noche ... 3 = pleno sol
        entero = int(nivel)
        if nivel - entero > 0.72 and (x + y) % 2:      # el tramado, solo en el borde entre tonos
            entero += 1
        nivel = min(3, entero)
        nivel = max(0, nivel - en_sombra)
        sombra = 3 - nivel
        # El borde iluminado: la atmosfera
        if s[2] < 0.22 and brillo > 0.25:
            return self.atmosfera
        latitud = math.asin(max(-1.0, min(1.0, punto(s, polo))))
        longitud = math.atan2(punto(s, self.este), punto(s, self.frente))
        # La tormenta
        lon0, lat0 = self.TORMENTA
        ru, rv = (longitud - lon0) / self.TORMENTA_RADIOS[0], (latitud - lat0) / self.TORMENTA_RADIOS[1]
        q = math.hypot(ru, rv)
        if q < 1 and not (q > 0.82 and umbral(x, y) < (q - 0.82) / 0.18):
            if q < 0.4:
                return self.iris
            if q < 0.5:
                return self.iris + 1
            fase = int((math.atan2(rv, ru) / math.tau + q * 1.6) * 12) % 12
            return self.remolino[0 if sombra < 2 else 1] + fase
        # Las franjas y sus vetas
        b = latitud * 8 + 0.6 * math.sin(latitud * 19 + 1) + 0.35 * math.sin(longitud * 3 + latitud * 13)
        tipo = self.ORDEN_FRANJAS[math.floor(b) % len(self.ORDEN_FRANJAS)]
        veta = (longitud / math.tau * 5 + 0.25 * math.sin(latitud * 47)
                + 0.15 * math.sin(longitud * 11 + latitud * 29))
        return self.franjas[tipo][sombra] + int(veta * 8) % 8

    # ---------- Cada cuadro ----------

    def _colores(self, vista, ojo):
        paleta, t = self.paleta, vista.t
        for (color, velocidad), numeros in zip(self.FRANJAS, self.franjas):
            for factor, inicio in zip(self.SOMBRAS, numeros):
                base = mezclar(NOCHE, color, factor)
                paleta.ciclo(inicio, rampa(base, self.VETAS), t * velocidad)
        for (_, _, color, velocidad), numeros, numero in zip(self.ANILLOS, self.anillos, range(3)):
            paleta.ciclo(numeros[0], rampa(color, self.VETAS_ANILLO), t * velocidad)
            paleta.ciclo(numeros[1], rampa(color, [f * 0.72 for f in self.VETAS_ANILLO]), t * velocidad)
            paleta.poner(self.anillos_en_sombra + numero, [tono(color, 0.28)])
        # La tormenta: de un remolino palido a un iris rojizo, segun cuanto se abrio el ojo
        calma = [(92, 94, 100), (80, 86, 98), (68, 76, 94), (60, 70, 92), (68, 76, 94), (80, 86, 98)] * 2
        furia = [(104, 62, 46), (90, 50, 44), (74, 38, 42), (60, 28, 40), (74, 38, 42), (90, 50, 44)] * 2
        remolino = [mezclar(a, b, ojo) for a, b in zip(calma, furia)]
        paleta.ciclo(self.remolino[0], remolino, -t * 0.05)
        paleta.ciclo(self.remolino[1], [tono(color, 0.6) for color in remolino], -t * 0.05)
        paleta.poner(self.iris, [mezclar((86, 90, 100), (108, 80, 40), ojo), mezclar((76, 84, 98), (110, 98, 64), ojo)])
        paleta.poner(self.noche, [NOCHE])
        paleta.poner(self.atmosfera, [(70, 92, 110)])

    def dibujar(self, pantalla, vista):
        if not self.listo:
            self.terminar()
        avance, luz = vista.avance, vista.luz
        self._sol(pantalla, vista)
        ojo = segun_avance(avance, self.OJO)
        cx = segun_avance(avance, self.LADO) + vista.dx * 0.5
        cy = segun_avance(avance, self.ALTURAS) + vista.dy * 0.5
        self._cometa(pantalla, vista)                   # (lejos: el planeta lo tapa)
        if cy - self.RADIO * 2 > ALTO + 60:
            return                                      # (todavia no asoma)
        lunas = self._lunas(vista.t)
        for detras, x, y, imagen in lunas:              # las de atras, antes que el planeta
            if detras:
                pantalla.blit(self.imagen(imagen, luz, self._fabrica_luna(imagen)), (g(cx + x) - imagen, g(cy + y) - imagen))
        self._colores(vista, ojo)
        self.paleta.aplicar(self.planeta, luz)
        pantalla.blit(self.planeta, (g(cx) - self.ancho, g(cy) - self.alto))
        if ojo > 0.05:
            self._pupila(pantalla, cx, cy, ojo, vista)
        for detras, x, y, imagen in lunas:
            if not detras:
                pantalla.blit(self.imagen(imagen, luz, self._fabrica_luna(imagen)), (g(cx + x) - imagen, g(cy + y) - imagen))

    def _pupila(self, pantalla, cx, cy, ojo, vista):
        # El ojo abierto: una pupila que se agranda y mira hacia la nave (sin salirse del iris)
        tx, ty = self.centro_tormenta
        ox, oy = cx + tx * 2, cy + ty * 2
        mx, my = 0.0, 0.0
        if vista.mira is not None:
            dx, dy = vista.mira[0] - ox, vista.mira[1] - oy
            largo = math.hypot(dx, dy) or 1
            mx, my = dx / largo * 7 * ojo, dy / largo * 3 * ojo
        disco(pantalla, ox + mx, oy + my, 9 * ojo, tono((8, 4, 10), vista.luz), 5 * ojo)

    def _lunas(self, t):
        # Las dos lunas: (detras, x, y, radio) relativas al centro del planeta, en pixeles
        lunas = []
        for radio, orbita, vuelta, desfase, tilt in ((18, 2.9, 3600, 0.0, 0.08), (8, 3.5, 5400, 2.4, -0.05)):
            a = t / vuelta * math.tau + desfase
            lugar = [orbita * (math.cos(a) * self.este[k] + math.sin(a) * self.frente[k] + tilt * self.polo[k])
                     for k in range(3)]
            lunas.append((lugar[2] < 0, lugar[0] * self.RADIO * 2, lugar[1] * self.RADIO * 2, radio))
        return lunas

    @staticmethod
    def _fabrica_luna(radio):
        if radio > 10:
            return lambda luz: esfera(radio, tono((84, 88, 100), luz), tono((26, 28, 40), luz))
        return lambda luz: esfera(radio, tono((96, 84, 72), luz), tono((34, 26, 26), luz))

    def _sol(self, pantalla, vista):
        # El sol de este sistema, lejos: un punto con un halo quieto (es el que ilumina al planeta)
        x, y = g(self.SOL[0] + vista.dx * 0.2), g(self.SOL[1] + vista.dy * 0.2)
        luz = vista.luz
        for radio, color in ((26, (12, 13, 28)), (18, (20, 22, 40)), (11, (36, 38, 56)), (6, (70, 70, 80))):
            disco(pantalla, x, y, radio, tono(color, luz))
        disco(pantalla, x, y, 3, tono((110, 106, 96), luz))

    def _cometa(self, pantalla, vista):
        # Cruza de derecha a izquierda; la cola, del lado contrario al sol (larga y un poco curva)
        vuelta, edad = divmod(vista.t, self.COMETA_CADA)
        if edad > self.COMETA_DURA:
            return
        azar = random.Random(int(vuelta) * 3 + 1)
        avance = edad / self.COMETA_DURA
        x = ANCHO + 60 - avance * (ANCHO + 260)
        y = azar.uniform(250, 380) - avance * azar.uniform(60, 140)
        hacia_x, hacia_y = x - self.SOL[0], y - self.SOL[1]
        largo = math.hypot(hacia_x, hacia_y) or 1
        hacia_x, hacia_y = hacia_x / largo, hacia_y / largo
        luz = vista.luz
        # Dos colas: la de iones (azul, recta) y la de polvo (palida, curva y mas ancha). Cada
        # una, discos que se achican y se apagan; la punta, salteada (se deshace)
        for color, curva, ancho, largo_cola in (((70, 62, 50), 60.0, 7, 150), ((40, 62, 96), 0.0, 4, 220)):
            for i in range(44):
                k = i / 44
                if k > 0.6 and i % 2:
                    continue
                distancia = 4 + k * largo_cola
                desvio = curva * k * k
                px = x + hacia_x * distancia - hacia_y * desvio
                py = y + hacia_y * distancia + hacia_x * desvio
                disco(pantalla, px, py, max(2, ancho * (1 - k * 0.7)), tono(color, luz * (1 - k * 0.8)), 2 + ancho * 0.3 * (1 - k))
        disco(pantalla, x, y, 7, tono((46, 62, 86), luz))
        disco(pantalla, x, y, 4, tono((84, 96, 106), luz))
        pantalla.fill(tono((110, 110, 110), luz), (g(x) - 2, g(y) - 2, 4, 2))
