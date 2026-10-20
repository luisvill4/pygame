"""
Abismo Azul: EL OJO DEL ABISMO ("ni la luz escapa").

Un agujero negro como se ve de verdad (pintado una vez, en tres tamaños):
- la SOMBRA, negra, mas negra que el espacio;
- el ANILLO DE FOTONES, la luz que da vueltas justo en el borde;
- el DISCO que cae girando (casi de canto): pasa POR DELANTE de la sombra;
- y la parte de atras del disco, que no deberiamos ver: la gravedad DOBLA su luz por encima
  de la sombra (el arco de arriba) y un poco por debajo.
Con el color cycling el disco gira, y el lado que viene hacia nosotros brilla mas (como en
el de verdad).

Con el avance te acercas: el agujero crece (tres tamaños que se funden de uno a otro). Desde
el asedio se encienden los CHORROS de los polos; con el jefe (El Fin de la Luz) el disco se
pone blanco de calor. Y cada tanto una ESTRELLA se acerca demasiado: se estira en un hilo
("espaguetizacion"), da vueltas y cae al disco, que se aviva un momento.
"""
import math
import random

from juego.config import ANCHO, ALTO
from juego.paisajes.base import Paisaje, Lienzo, Paleta, paisaje, g, tono, mezclar, segun_avance, umbral

SOMBRAS = (26, 34, 44)          # el radio de la sombra en cada tamaño (pixeles de arte)
DISCO_DESDE, DISCO_HASTA = 1.6, 4.0     # el disco, en radios de la sombra (afuera se deshace)
ACHATADO = 0.17                 # lo vemos casi de canto
GIRO = -0.1                     # radianes: el disco un poco torcido


@paisaje("abismo")
class OjoDelAbismo(Paisaje):
    nombre = "EL OJO DEL ABISMO"
    # El color del disco segun que tan adentro (lo de adentro, mas caliente)
    CALOR = ((84, 100, 110), (48, 74, 110), (22, 34, 86))
    VETAS = (1.0, 1.08, 1.14, 1.08, 1.0, 0.9, 0.82, 0.76, 0.72, 0.76, 0.82, 0.9, 1.0, 1.04, 0.96, 0.9)
    LADOS = (1.0, 0.78, 0.56)       # el lado que viene hacia nosotros brilla mas que el que se va
    TAMANO = [(0, 0), (2.4, 0), (2.6, 1), (4.4, 1), (4.6, 2)]   # que tamaño se ve segun el avance
    CHORROS = [(0, 0.0), (3.4, 0.0), (4, 0.6), (5, 1.0), (6, 0.35)]
    ESTRELLA_CADA, ESTRELLA_DURA = 3300, 840    # cada 55 s una estrella cae, en 14 s

    def __init__(self):
        super().__init__()
        self.paleta = Paleta()
        self.disco = [[self.paleta.reservar(len(self.VETAS)) for _ in self.LADOS] for _ in self.CALOR]
        self.sombra = self.paleta.reservar(1)
        self.fotones = self.paleta.reservar(1)
        self.imagenes = []          # una por tamaño

    # ---------- El armado (una vez) ----------

    def armar(self):
        for radio in SOMBRAS:
            ancho = int(DISCO_HASTA * radio + 4) * 2
            alto = int(2.1 * radio) * 2
            lienzo = Lienzo(ancho, alto)
            yield from lienzo.pintar(lambda x, y, r=radio, a=ancho, h=alto: self._pixel(x, y, r, a, h))
            self.imagenes.append(lienzo.imagen())

    def _pixel(self, x, y, radio, ancho, alto):
        px = (x + 0.5 - ancho / 2) / radio
        py = (y + 0.5 - alto / 2) / radio
        c, s = math.cos(GIRO), math.sin(GIRO)
        px, py = px * c + py * s, -px * s + py * c         # (el disco torcido)
        r = math.hypot(px, py)
        # 1. El disco por delante (la mitad de abajo de la elipse): tapa todo
        rho = math.hypot(px, py / ACHATADO)
        if py > 0 and DISCO_DESDE <= rho < DISCO_HASTA and not self._se_deshace(x, y, rho):
            return self._pixel_disco(x, y, rho, math.atan2(py / ACHATADO, px), px)
        # 2. La sombra y el anillo de fotones
        if r < 1:
            return self.sombra
        if r < 1.09:
            return self.fotones
        # 3. La luz doblada: el arco de arriba (grueso en el medio, fino a los costados) y el de abajo
        angulo = math.atan2(py, px)
        if py < 0:
            grueso = 0.48 * (0.2 + 0.8 * abs(math.sin(angulo)) ** 1.5)
            if r < 1.12 + grueso:
                rho_doblado = DISCO_DESDE + (r - 1.12) / grueso * (DISCO_HASTA - DISCO_DESDE) * 0.6
                return self._pixel_disco(x, y, rho_doblado, math.pi - angulo, px)
        elif r < 1.09 + 0.14 * abs(math.sin(angulo)):
            return self._pixel_disco(x, y, DISCO_DESDE, angulo, px)
        # 4. El disco por detras (la mitad de arriba), donde no lo tapa nada
        if DISCO_DESDE <= rho < DISCO_HASTA and not self._se_deshace(x, y, rho):
            return self._pixel_disco(x, y, rho, math.atan2(py / ACHATADO, px), px)
        return 0

    @staticmethod
    def _se_deshace(x, y, rho):
        # El borde de afuera del disco se deshace en un tramado (no termina en una linea dura)
        return rho > DISCO_HASTA - 0.9 and umbral(x, y) < (rho - (DISCO_HASTA - 0.9)) / 0.9

    def _pixel_disco(self, x, y, rho, angulo, px):
        # El calor depende de que tan adentro (con tramado entre uno y otro) y el brillo, del
        # lado: la izquierda viene hacia nosotros
        adentro = (rho - DISCO_DESDE) / (DISCO_HASTA - DISCO_DESDE) * 3
        calor = min(2, int(adentro + umbral(x, y) * 0.8 - 0.4))
        lado = min(2, max(0, int((px / DISCO_HASTA + 1) / 2 * 3 + umbral(x, y) - 0.5)))
        vetas = len(self.VETAS)
        fase = int((angulo / math.tau * 2 + rho * 0.9) * vetas) % vetas
        return self.disco[max(0, calor)][lado] + fase

    # ---------- Cada cuadro ----------

    def dibujar(self, pantalla, vista):
        if not self.listo:
            self.terminar()
        t, luz, avance = vista.t, vista.luz, vista.avance
        cx, cy = ANCHO / 2 + vista.dx * 0.3, ALTO / 2 - 10 + vista.dy * 0.3
        calor = segun_avance(avance, [(0, 0.0), (4, 0.15), (5, 1.0), (6, 0.25)])
        aviva = self._aviva(t)
        self._colores(t, calor + aviva)
        chorros = segun_avance(avance, self.CHORROS)
        tamano = segun_avance(avance, self.TAMANO)
        llegada = min(1.0, avance)
        if chorros > 0.05:
            self._chorros(pantalla, vista, cx, cy, SOMBRAS[min(2, round(tamano))] * 2, chorros * llegada)
        self._estrella(pantalla, vista, cx, cy, SOMBRAS[min(2, round(tamano))] * 2)
        # El tamaño: si esta entre dos, se funden (en cuatro pasos, como el cambio de colores)
        abajo = int(tamano)
        mezcla = int((tamano - abajo) * 4) / 4
        for numero, cuanto in ((abajo, 1 - mezcla), (abajo + 1, mezcla)):
            if numero < len(self.imagenes) and cuanto > 0:
                self._pegar(pantalla, self.imagenes[numero], cx, cy, luz, cuanto * llegada)

    def _pegar(self, pantalla, imagen, cx, cy, luz, cuanto):
        self.paleta.aplicar(imagen, luz)
        imagen.set_alpha(None if cuanto >= 1 else int(cuanto * 4) * 64)
        pantalla.blit(imagen, (g(cx) - imagen.get_width() // 2 // 2 * 2, g(cy) - imagen.get_height() // 2 // 2 * 2))

    def _colores(self, t, calor):
        paleta = self.paleta
        for color, numeros in zip(self.CALOR, self.disco):
            caliente = mezclar(color, (96, 108, 110), min(1.0, calor) * 0.3)
            for brillo, inicio in zip(self.LADOS, numeros):
                paleta.ciclo(inicio, [tono(caliente, brillo * veta) for veta in self.VETAS], t * 0.09)
        paleta.poner(self.sombra, [(0, 0, 3)])
        paleta.poner(self.fotones, [(96, 104, 110)])

    def _aviva(self, t):
        # Cuando la estrella cae, el disco se aviva: sube en 2 s y baja en 5 (nada destella)
        edad = t % self.ESTRELLA_CADA - self.ESTRELLA_DURA
        if edad < 0 or edad > 420:
            return 0.0
        return min(1.0, edad / 120) * (1 - max(0.0, edad - 120) / 300) * 0.6

    def _chorros(self, pantalla, vista, cx, cy, sombra, fuerza):
        # Dos chorros desde los polos: columnas que se afinan, con nudos de luz que salen
        largo = sombra * 5 * fuerza
        for direccion in (-1, 1):
            for paso in range(0, int(largo), 4):
                k = paso / max(1, largo)
                nudo = 0.6 + 0.4 * math.sin(paso * 0.05 - vista.t * 0.12)
                brillo = vista.luz * min(1.0, fuerza * 1.4) * (1 - k * 0.8)
                y = g(cy + direccion * (sombra * 0.9 + paso))
                # El halo ancho y oscuro, y adentro el chorro fino y claro
                for ancho, color in ((g(18 * (1 - k * 0.6)) + 2, (24, 38, 84)), (g(6 * (1 - k * 0.5)) + 2, (70, 92, 110))):
                    pantalla.fill(tono(color, brillo * nudo), (g(cx) - ancho // 2 // 2 * 2, y, ancho, 4))

    def _estrella(self, pantalla, vista, cx, cy, sombra):
        # Una estrella que se acerca en espiral y se estira en un hilo antes de caer al disco
        vuelta, edad = divmod(vista.t, self.ESTRELLA_CADA)
        if edad > self.ESTRELLA_DURA:
            return
        azar = random.Random(int(vuelta) * 13 + 7)
        sentido = 1 if azar.random() < 0.5 else -1
        inicio = azar.uniform(0, math.tau)

        def lugar(e):
            # Donde estaba la estrella a la edad 'e': cada vez mas cerca y mas rapido
            k = max(0.0, e) / self.ESTRELLA_DURA
            distancia = sombra * (1.8 + 9 * (1 - k) ** 1.6)
            angulo = inicio + sentido * (k * 3.2 + k ** 3 * 4)
            return cx + math.cos(angulo) * distancia, cy + math.sin(angulo) * distancia * 0.36

        k = edad / self.ESTRELLA_DURA
        hilo = int(4 + 46 * k * k)                  # lo que se estira: cada vez mas largo
        for i in range(hilo, -1, -1):
            x, y = lugar(edad - i * 6 * k)
            brillo = vista.luz * (1 - i / (hilo + 1)) * (1 - max(0.0, k - 0.9) * 10)
            pantalla.fill(tono((96, 104, 110), brillo), (g(x), g(y), 2, 2))
        if k < 0.75:
            x, y = lugar(edad)
            pantalla.fill(tono((110, 110, 110), vista.luz), (g(x) - 2, g(y) - 2, 4, 4))
