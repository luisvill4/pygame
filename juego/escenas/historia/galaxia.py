"""
GALAXIA: el centro del modo historia. Una CARTA DE NAVEGACION: la galaxia entera en pantalla,
en cinco columnas, una por bioma (de la Umbral, a la izquierda, al Abismo).

    - Las MISIONES de la historia (en orden: se puede jugar la primera, las cumplidas y la que
      sigue a una cumplida), los SISTEMAS LIBRES (cuanto mas lejos de la Umbral, mas peligro y
      mas piezas) y la ESTACION UMBRAL, la casa (historia/galaxia.py).
    - VIAJAR CUESTA AÑOS (historia/tiempo.py): la Alondra vuela hasta el sistema mientras corre
      el reloj, y al llegar, si paso un año, Ines manda su mensaje. Un VIAJE LARGO
      (VIAJE_LARGO_ANIOS) o uno que cruza un año en que la historia cambia (tiempo.HITOS)
      pregunta antes de salir.
    - LA MAREA SUBE: llega desde la izquierda y en cada columna sube desde abajo, porque cada
      columna esta ordenada de abajo (lo mas cerca de la Umbral, lo primero que se traga) a
      arriba (lo mas lejos). Asi el agua roja tapa justo lo que ya no se puede visitar.
    - TODO SISTEMA LIBRE ESTA BLOQUEADO al principio: tiene un PELIGRO AMBIENTAL (calor,
      esporas, panal, gravedad) y para entrar hace falta su modulo (historia/modulos.py). Lo
      bloqueado lleva un CANDADO (una forma, no solo un color).
    - El panel de abajo dice todo del sistema elegido: peligro, cuanto cuesta el viaje, en que
      año llegas, si tiene dilatacion y que encontraste ahi.

COMO SE ELIGE (pedido del usuario: el mapa libre "era poco intuitivo y desordenado": las
flechas saltaban a lugares inesperados y habia sistemas fuera de la pantalla). Es una grilla,
como un menu: siempre se sabe a donde lleva cada boton.
    IZQUIERDA / DERECHA     el bioma de al lado (tambien LB / RB, o Q / E), a la misma altura
    ARRIBA / ABAJO          el sistema de arriba o de abajo en el mismo bioma
La columna elegida se abre (con los nombres y lo que cuesta ir) y las otras quedan angostas,
con los iconos; el ancho se desliza (interfaz.Cursor). Detras, el fondo pasa al paisaje del
bioma que miras. Un test comprueba que desde cualquier sistema se llega a todos.
ACEPTAR viaja; OPCIONES abre el Archivo; PAUSA, el Hangar; VOLVER, el inicio; F1, el panel del
desarrollador (escenas/historia/desarrollador.py). Lo que pasa al terminar: pasajes.py.
"""
import math

import pygame

from juego import dibujo, interfaz, nave, accesibilidad, recursos
from juego.fondo import ETAPA_MENU
from juego.dibujo import texto, CHICA, MEDIA, MINI
from juego.config import (ANCHO, FONDO, SECTORES, CIAN, ROJO, TEXTO, TEXTO_SUAVE, TEXTO_APAGADO, LINEA_APAGADA, VERDE, AMARILLO,
                          VIOLETA, COMPAS_UNIDAD, MAREA_ANIOS, BLANCO, CONTORNO, VIAJE_LARGO_ANIOS, CENTRO_X,
                          MODO_DESARROLLADOR, FILA_ELEGIDA, PANEL_FONDO)
from juego.entrada import (ACEPTAR, VOLVER, IZQUIERDA, DERECHA, ARRIBA, ABAJO, OPCIONES, PAUSA, PESTANA_ANTERIOR,
                           PESTANA_SIGUIENTE, DESARROLLADOR)
from juego.escenas.base import Escena
from juego.escenas.historia.dialogo import Dialogo
from juego.escenas.historia.archivo import Archivo
from juego.escenas.historia.hangar import Hangar
from juego.escenas.historia.desarrollador import DesarrolladorGalaxia
from juego.historia.mision import filtrar
from juego.historia.modo import ModoHistoria
from juego.historia.exploracion import ModoExploracion
from juego.historia import galaxia, tiempo, modulos
from juego.historia.glifos import sonando, escribir
from juego.sonido import SILENCIO

# La carta: cinco columnas que llenan el ancho. La elegida, abierta; las otras, cerradas
VISTA = pygame.Rect(20, 72, ANCHO - 40, 316)
COLUMNAS = len(SECTORES)
SEPARACION = 6              # entre columna y columna
ANCHO_CERRADA = 116         # una columna cerrada: solo los iconos
ANCHO_ABIERTA = VISTA.width - (COLUMNAS - 1) * (ANCHO_CERRADA + SEPARACION)
CABECERA = 48               # el nombre del bioma, arriba de cada columna
FILAS = 5                   # lugares por columna (un test comprueba que ningun bioma tenga mas)
ALTO_FILA = 52
NAVE_X, ICONO_X, NOMBRE_X = 18, 50, 76      # dentro de cada columna, desde su borde izquierdo
RAYAS_MAREA = (40, 6, 22)   # el agua de la Marea: una raya si y una no (se ve lo que tapo)

INFORME = pygame.Rect(48, 400, ANCHO - 96, 144)
AVISO = pygame.Rect(0, 0, 680, 268)          # la pregunta antes de un viaje largo (el alto, segun el texto)
VIAJE_PASOS = 75            # lo que dura el vuelo en la pantalla (pasos)
RADIO_MISION = 14
LATE = "M5"                 # el sistema que late con el compas (de ahi sale)
VERDAD = "F11"
TILDE = [".......", "......X", ".....XX", "X...XX.", "XX.XX..", ".XXX...", "..X...."]
ESTRELLA = ["..X..", ".XXX.", "XXXXX", ".XXX.", "..X.."]
ESTACION = ["...X...", "..XXX..", "X.XXX.X", "XXXXXXX", "X.XXX.X", "..XXX..", "...X..."]
CANDADO = [".XXX.", "X...X", "XXXXX", "XX.XX", "XXXXX"]     # no se puede ir (una forma, no solo un color)


class Galaxia(Escena):
    musica = "menu"
    ambiente = SILENCIO
    etapa_paisaje = ETAPA_MENU

    def __init__(self, app, elegida=None):
        super().__init__(app)
        self.progreso = app.progreso
        visibles = [uno.id for uno in self.sistemas()]
        self.elegida = elegida if elegida in visibles else self.ubicacion().id
        if self.elegida == galaxia.UMBRAL:
            self.elegida = self.mision_que_sigue().id      # (en casa no hay nada que hacer: lo que sigue)
        self.viaje = None           # el vuelo en curso: {"desde", "hasta", "paso", "costo", "anios"}
        self.aviso = None           # la pregunta de un viaje largo: {"hasta", "lineas", "viajar"}
        columna, fila = self.lugar_en_la_carta(self.sistema(self.elegida))
        self.anchos = [interfaz.Cursor(ANCHO_ABIERTA if i == columna else ANCHO_CERRADA, 0.25)
                       for i in range(COLUMNAS)]
        self.fila = interfaz.Cursor(fila)                  # la franja de lo elegido se desliza
        self._rayas = _rayas_de_la_marea()
        nave.cambiar_equipo(modulos.equipo(self.progreso))     # la Alondra con lo que se le compro
        app.fondo.ir_a_sector(self.sistema(self.elegida).bioma)

    def refrescar(self):
        # Despues del panel del desarrollador: la nave con sus modulos y, si el elegido ya no se
        # ve (la mision oculta, al olvidar un secreto), la ubicacion
        nave.cambiar_equipo(modulos.equipo(self.progreso))
        if self.elegida not in [uno.id for uno in self.sistemas()]:
            self.elegida = self.ubicacion().id

    # ---------- Consultas ----------

    def sistemas(self):
        # Los que se ven: todos menos las misiones ocultas que todavia no aparecieron
        return [uno for uno in galaxia.todos_los_sistemas()
                if uno.mision is None or uno.mision.visible(self.progreso)]

    def sistema(self, id_):
        return next(uno for uno in self.sistemas() if uno.id == id_)

    def ubicacion(self):
        ids = [uno.id for uno in self.sistemas()]
        return self.sistema(self.progreso.ubicacion if self.progreso.ubicacion in ids else galaxia.UMBRAL)

    def mision_que_sigue(self):
        # La primera mision de la historia que esta abierta y sin cumplir (si no hay, la Umbral).
        # Aunque le falte un modulo: asi el panel ya dice que hay que fabricar para ir
        for uno in self.sistemas():
            if uno.mision is not None and not uno.mision.oculta and uno.mision.numero not in self.progreso.misiones \
                    and uno.mision.disponible(self.progreso) and not tiempo.tragado(uno, self.progreso.anios):
                return uno
        return self.sistema(galaxia.UMBRAL)

    def por_que_no(self, uno):
        # Si no se puede ir: por que (None = se puede)
        if uno.tipo == "umbral":
            return "LA CASA. NO HAY NADA QUE HACER AQUI."
        if tiempo.tragado(uno, self.progreso.anios):
            return "LA MAREA SE LO TRAGO."
        if tiempo.tragado(uno, self.progreso.anios + self.costo(uno)):
            return "LA MAREA LLEGA ANTES QUE TU."      # (el frente sigue avanzando mientras viajas)
        if uno.mision is not None and not uno.mision.disponible(self.progreso):
            return "CUMPLE LA MISION %d PRIMERO." % (uno.mision.numero - 1)
        falta = modulos.falta(self.progreso, uno.ambiente)
        if falta is not None:
            modulo, nivel = falta
            return "NECESITA %s %d." % (modulo.nombre, nivel)      # (se fabrica en el hangar)
        return None

    def costo(self, uno):
        return galaxia.costo_viaje(self.ubicacion(), uno, self.progreso)

    def anios_que_se_ven(self):
        # Durante el vuelo, el reloj corre
        if self.viaje is None:
            return self.progreso.anios
        avance = min(1, self.viaje["paso"] / VIAJE_PASOS)
        return self.viaje["anios"] + self.viaje["costo"] * avance

    def aviso_del_viaje(self, uno):
        # Lo que hay que saber antes de un viaje largo (o que cambia la historia). None = sin aviso
        costo = self.costo(uno)
        hitos = tiempo.hitos_que_cruza(self.progreso, costo)
        if tiempo.historia_terminada(self.progreso) or (costo < VIAJE_LARGO_ANIOS and not hitos):
            return None
        llegada = self.progreso.anios + costo
        return (["VAN A PASAR %.1f AÑOS EN LA UMBRAL." % costo,
                 "LLEGAS EN EL AÑO %.1f. LA MAREA, EN EL %d." % (llegada, MAREA_ANIOS)] + hitos)

    # ---------- La carta: columnas y filas ----------

    def filas(self, columna):
        # Los sistemas de un bioma, de arriba a abajo: arriba lo mas lejos de la Umbral, abajo
        # lo mas cerca (lo primero que se traga la Marea, que sube desde abajo)
        return sorted((uno for uno in self.sistemas() if uno.sector - 1 == columna),
                      key=lambda uno: (-uno.lugar[0], uno.lugar[1]))

    def lugar_en_la_carta(self, uno):
        # (columna, fila): las filas se llenan desde abajo, asi una columna con menos sistemas
        # deja libre el lugar de arriba y las filas de todas las columnas quedan a la par
        columna = uno.sector - 1
        filas = self.filas(columna)
        return columna, FILAS - len(filas) + filas.index(uno)

    def vecino(self, dx, dy, desde=None):
        # El sistema hacia ese lado (None = no hay). Arriba y abajo: en la misma columna. A los
        # costados: en el bioma de al lado, a la misma altura (o la mas cercana que haya)
        actual = desde or self.sistema(self.elegida)
        columna, fila = self.lugar_en_la_carta(actual)
        if dy:
            filas = self.filas(columna)
            lugar = filas.index(actual) + dy
            return filas[lugar] if 0 <= lugar < len(filas) else None
        columna += dx
        while 0 <= columna < COLUMNAS:
            filas = self.filas(columna)
            if filas:
                lugar = min(max(fila - (FILAS - len(filas)), 0), len(filas) - 1)
                return filas[lugar]
            columna += dx           # (un bioma sin sistemas se saltea)
        return None

    def rect_columna(self, columna):
        # Donde esta la columna en la pantalla, con los anchos de ahora (se deslizan)
        izquierda = VISTA.left + sum(self.anchos[i].valor + SEPARACION for i in range(columna))
        derecha = izquierda + self.anchos[columna].valor
        izquierda, derecha = dibujo.en_grilla(izquierda), dibujo.en_grilla(derecha)
        return pygame.Rect(izquierda, VISTA.top, derecha - izquierda, VISTA.height)

    def centro_fila(self, fila):
        return dibujo.en_grilla(VISTA.top + CABECERA + fila * ALTO_FILA + ALTO_FILA // 2)

    def en_pantalla(self, uno, x_en_la_columna=ICONO_X):
        # Donde se dibuja un sistema (su icono, o la nave si se pide NAVE_X)
        columna, fila = self.lugar_en_la_carta(uno)
        return self.rect_columna(columna).left + x_en_la_columna, self.centro_fila(fila)

    # ---------- Cada paso ----------

    def actualizar(self, entrada):
        self.mover_fondo()
        nave.preparar_giros(2)          # (los giros de la nave equipada, para el despegue: ver nave.girada)
        self._acomodar_carta()
        if self.viaje is not None:
            self._volar()
            return
        if self.aviso is not None:
            self._actualizar_aviso(entrada)
            return
        movidas = {IZQUIERDA: (-1, 0), DERECHA: (1, 0), ARRIBA: (0, -1), ABAJO: (0, 1),
                   PESTANA_ANTERIOR: (-1, 0), PESTANA_SIGUIENTE: (1, 0)}
        accion = next((accion for accion in movidas if entrada.pulso(accion)), None)
        if accion is not None:
            otro = self.vecino(*movidas[accion])
            if otro is not None:
                self.elegida = otro.id
                self.app.sonidos.reproducir("ui_mover")
                self.app.fondo.ir_a_sector(otro.bioma)          # detras, el paisaje de ese bioma
        elif entrada.pulso(ACEPTAR):
            self._viajar(self.sistema(self.elegida))
        elif entrada.pulso(OPCIONES):
            self.app.sonidos.reproducir("ui_aceptar")
            self.app.cambiar_escena(Archivo(self.app, volver_a=self))
        elif entrada.pulso(PAUSA):
            self.app.sonidos.reproducir("ui_aceptar")
            self.app.cambiar_escena(Hangar(self.app, volver_a=self))
        elif MODO_DESARROLLADOR and entrada.pulso(DESARROLLADOR):
            self.app.cambiar_escena(DesarrolladorGalaxia(self.app, self, self.app.pantalla.copy()), transicion=False)
        elif entrada.pulso(VOLVER):
            from juego.escenas.inicio import Inicio        # (Inicio abre la Galaxia: se importa aqui)
            self.app.sonidos.reproducir("ui_volver")
            self.app.cambiar_escena(Inicio(self.app))

    def _acomodar_carta(self):
        # La columna del elegido se abre, las otras se cierran, y la franja va a su fila
        columna, fila = self.lugar_en_la_carta(self.sistema(self.elegida))
        for i, ancho in enumerate(self.anchos):
            ancho.ir_a(ANCHO_ABIERTA if i == columna else ANCHO_CERRADA)
            ancho.avanzar()
        self.fila.ir_a(fila)
        self.fila.avanzar()

    def _actualizar_aviso(self, entrada):
        # La pregunta del viaje largo: dos botones (por defecto QUEDARME), como la de la Pausa
        for accion in (IZQUIERDA, DERECHA, ARRIBA, ABAJO):
            if entrada.pulso(accion):
                self.aviso["viajar"] = not self.aviso["viajar"]
                self.app.sonidos.reproducir("ui_mover")
                return
        if entrada.pulso(ACEPTAR) and self.aviso["viajar"]:
            hasta = self.aviso["hasta"]
            self.aviso = None
            self._partir(hasta)
        elif entrada.pulso(ACEPTAR) or entrada.pulso(VOLVER):
            self.aviso = None
            self.app.sonidos.reproducir("ui_volver")

    # ---------- El viaje ----------

    def _viajar(self, uno):
        if self.por_que_no(uno) is not None:
            self.app.sonidos.reproducir("dash_vacio")      # "todavia no"
            return
        lineas = self.aviso_del_viaje(uno)
        if lineas:
            self.app.sonidos.reproducir("ui_aceptar")
            self.aviso = {"hasta": uno, "lineas": lineas, "viajar": False}
            return
        self._partir(uno)

    def _partir(self, uno):
        self.app.sonidos.reproducir("ui_aceptar")
        desde = self.ubicacion()
        self.viaje = {"desde": desde, "hasta": uno, "paso": 0 if desde is not uno else VIAJE_PASOS,
                      "costo": self.costo(uno), "anios": self.progreso.anios}
        if desde is not uno:
            self.app.sonidos.reproducir("nave_dash_1")

    def _volar(self):
        viaje = self.viaje
        viaje["paso"] += 1
        if viaje["paso"] < VIAJE_PASOS:
            return
        # Llego: el reloj de la Umbral avanza y la Alondra queda ahi
        self.viaje = None
        hasta = viaje["hasta"]
        tiempo.pasar(self.progreso, viaje["costo"])
        self.progreso.ubicacion = hasta.id
        self.progreso.guardar()
        self._llegar(hasta)

    def _llegar(self, hasta):
        # Si paso un año, primero el mensaje de Ines desde la Umbral
        pendientes = tiempo.mensajes_pendientes(self.progreso)
        renglones = [renglon for _, lista in pendientes for renglon in lista]
        for anio, _ in pendientes:
            self.progreso.mensajes.add(anio)
        self.progreso.guardar()
        if renglones:
            anio = int(self.progreso.anios)
            self.app.cambiar_escena(Dialogo(self.app, renglones, lambda: self.despegar(hasta), "ESTACION UMBRAL",
                                            "AÑO %d" % anio, AMARILLO, cuadro="umbral_anio"))
        else:
            self.despegar(hasta)

    def despegar(self, hasta):
        # Al bioma del sistema; una mision tiene su dialogo de antes, un sistema libre despega ya
        app = self.app
        app.fondo.ir_a_sector(hasta.bioma, instantaneo=True)
        if hasta.mision is None:
            app.nueva_partida(modo=ModoExploracion(hasta.id))
            return
        clase = hasta.mision
        renglones = filtrar(clase.antes, self.progreso.fragmentos, self.progreso.anios, self.progreso.misiones)
        app.cambiar_escena(Dialogo(app, renglones, lambda: app.nueva_partida(modo=ModoHistoria(clase.numero)),
                                   "MISION %d" % clase.numero, clase.titulo, hasta.bioma["color"]))

    def _lugar_de_la_nave(self):
        # En la pantalla: al lado del sistema donde esta (o volando, durante el viaje)
        if self.viaje is None:
            return self.en_pantalla(self.ubicacion(), NAVE_X)
        avance = min(1, self.viaje["paso"] / VIAJE_PASOS)
        avance = avance * avance * (3 - 2 * avance)        # arranca y frena suave
        return _arco(self.en_pantalla(self.viaje["desde"], NAVE_X), self.en_pantalla(self.viaje["hasta"], NAVE_X), avance)

    # ---------- Dibujo ----------

    def dibujar(self, pantalla):
        self.dibujar_fondo(pantalla)
        elegido = self.sistema(self.elegida)
        abierta = self.lugar_en_la_carta(elegido)[0]
        for columna in range(COLUMNAS):
            self._dibujar_columna(pantalla, columna, columna == abierta)
        self._dibujar_ruta_del_viaje(pantalla)
        self._dibujar_nave(pantalla)
        self._dibujar_cabecera(pantalla)
        self._dibujar_informe(pantalla)
        interfaz.ayudas(pantalla, self.app.entrada, [("cambiar", "BIOMA"), ("elegir", "SISTEMA"),
                                                     ("volver", "VOLVER"), ("aceptar", "VIAJAR")])
        if self.aviso is not None:
            self._dibujar_aviso(pantalla)

    def _dibujar_cabecera(self, pantalla):
        texto(pantalla, "GALAXIA", MEDIA, CIAN, 48, 40, alinear="izquierda")
        # Los atajos al Archivo y al Hangar, arriba (en la barra de abajo no entran)
        x = 236
        for accion, etiqueta in (("opciones", "ARCHIVO"), ("pausa", "HANGAR")):
            for glifo in interfaz.GLIFOS[accion][1 if self.app.entrada.usando_mando() else 0]:
                x += interfaz.boton(pantalla, glifo, x, 40) + 6
            texto(pantalla, etiqueta, CHICA, TEXTO, x + 4, 41, alinear="izquierda")
            x += recursos.fuente(CHICA).size(etiqueta)[0] + 36
        anios = self.anios_que_se_ven()
        progreso = self.progreso
        if tiempo.historia_terminada(progreso):
            frase, color = ("SIGUE LAS MONEDAS", AMARILLO) if VERDAD in progreso.fragmentos else \
                ("EL COMPAS DICE: VENGAN", VIOLETA)
        elif anios >= MAREA_ANIOS:
            frase, color = "LA MAREA LLEGO", ROJO
        else:
            frase, color = "LA MAREA LLEGA EN %.1f AÑOS" % (MAREA_ANIOS - anios), ROJO
        texto(pantalla, frase, CHICA, color, ANCHO - 48, 32, alinear="derecha")
        texto(pantalla, "AÑO %.1f   PIEZAS %d" % (anios, progreso.piezas), CHICA, TEXTO_SUAVE,
              ANCHO - 48, 54, alinear="derecha")

    def _dibujar_columna(self, pantalla, columna, abierta):
        # Un bioma: su fondo, su nombre, sus sistemas y, si llego, la Marea
        rect = self.rect_columna(columna)
        sector = SECTORES[columna]
        color = sector["color"]
        capa = pygame.Surface(rect.size)
        capa.fill(interfaz.mezclar(PANEL_FONDO, color, 0.06) if abierta else PANEL_FONDO)
        capa.set_alpha(215 if abierta else 175)        # (detras se ve el paisaje, apagado)
        pantalla.blit(capa, rect.topleft)
        pygame.draw.rect(pantalla, interfaz.mezclar(color, FONDO, 0.55 if abierta else 0.75), rect, 2)
        if abierta:
            interfaz.esquinas(pantalla, rect, color)
        pantalla.set_clip(rect.inflate(-4, -4))         # (lo que no entra mientras se abre, no se ve)
        if abierta:
            texto(pantalla, sector["nombre"], CHICA, color, rect.left + 16, rect.top + 18, alinear="izquierda")
            texto(pantalla, sector["lema"], MINI, TEXTO_SUAVE, rect.left + 16, rect.top + 36, alinear="izquierda")
            self._dibujar_franja(pantalla, rect, color)
        else:
            texto(pantalla, sector["corto"], MINI, interfaz.mezclar(color, FONDO, 0.2), rect.centerx, rect.top + 24)
        pantalla.fill(interfaz.mezclar(color, FONDO, 0.75), (rect.left + 8, rect.top + CABECERA - 4, rect.width - 16, 2))
        for uno in self.filas(columna):
            self._dibujar_fila(pantalla, uno, rect, abierta)
        self._dibujar_marea(pantalla, columna, rect)
        pantalla.set_clip(None)

    def _dibujar_franja(self, pantalla, rect, color):
        # Detras del elegido: la franja de los menus, con su raya de color (se desliza de fila en fila)
        if self.viaje is not None or self.aviso is not None:
            return
        y = self.centro_fila(0) + self.fila.valor * ALTO_FILA
        franja = pygame.Rect(rect.left + 6, dibujo.en_grilla(y) - 22, rect.width - 12, 44)
        pantalla.fill(FILA_ELEGIDA, franja)
        pantalla.fill(color if self.por_que_no(self.sistema(self.elegida)) is None else TEXTO_SUAVE,
                      (franja.left, franja.top, 4, franja.height))

    def _dibujar_fila(self, pantalla, uno, rect, abierta):
        # Un sistema: la nave si estas ahi, su icono, y en la columna abierta su nombre, lo que
        # cuesta ir (o por que no) y el modulo que pide; a la derecha, candado o tilde
        x, y = rect.left + ICONO_X, self.en_pantalla(uno)[1]
        progreso = self.progreso
        motivo = self.por_que_no(uno)
        tragado = tiempo.tragado(uno, progreso.anios)
        self._dibujar_icono(pantalla, uno, x, y, motivo is not None and uno.tipo != "umbral", tragado)
        cumplido = (uno.mision is not None and uno.mision.numero in progreso.misiones) or uno.id in progreso.sistemas
        if tragado:
            pass
        elif cumplido:
            _pixel(pantalla, TILDE, rect.right - 28, y - 8, VERDE, 2)
        elif motivo is not None and uno.tipo != "umbral":
            _pixel(pantalla, CANDADO, rect.right - 26, y - 6, TEXTO_SUAVE, 2)
        if not abierta:
            return
        elegido = uno.id == self.elegida
        if uno.mision is not None and not uno.mision.disponible(progreso):
            nombre = "? ? ?"
        else:
            nombre = uno.nombre
        if tragado:
            color = TEXTO_APAGADO
        elif elegido:
            color = uno.bioma["color"] if motivo is None else TEXTO
        else:
            color = TEXTO if motivo is None else TEXTO_SUAVE
        texto(pantalla, nombre, CHICA, color, rect.left + NOMBRE_X, y - 8, alinear="izquierda")
        texto(pantalla, self._nota_de_la_fila(uno, motivo), MINI, TEXTO_APAGADO if tragado else TEXTO_SUAVE,
              rect.left + NOMBRE_X, y + 12, alinear="izquierda")
        if not tragado:
            self._dibujar_ambiente(pantalla, uno, rect.right - 62, y - 8)

    def _nota_de_la_fila(self, uno, motivo):
        # El renglon chico abajo del nombre (el panel de abajo lo dice entero)
        if uno is self.ubicacion():
            return "ESTAS AQUI"
        if motivo is not None:
            return "LA CASA" if uno.tipo == "umbral" else motivo
        costo = self.costo(uno)
        largo = costo >= VIAJE_LARGO_ANIOS and not tiempo.historia_terminada(self.progreso)
        return "VIAJE +%.1f AÑOS%s" % (costo, " (LARGO)" if largo else "")

    def _dibujar_icono(self, pantalla, uno, x, y, bloqueado, tragado):
        progreso = self.progreso
        color = TEXTO_APAGADO if tragado else uno.bioma["color"]
        # El Abismo late con el compas (sin destellos reducidos)
        if uno.id == LATE and not accesibilidad.destellos_reducidos():
            if sonando(escribir("ALBA"), COMPAS_UNIDAD * 2, pygame.time.get_ticks()):
                _anillo(pantalla, x, y, RADIO_MISION + 6, interfaz.mezclar(VIOLETA, FONDO, 0.3))
        if uno.tipo == "umbral":
            dibujo.pixel_art(pantalla, ESTACION, x, y, TEXTO_APAGADO if tragado else AMARILLO, 4)
        elif uno.mision is not None:
            clase = uno.mision
            if tragado or not clase.disponible(progreso):
                color = TEXTO_APAGADO
            elif clase.oculta:
                color = VIOLETA
            radio = 10 if clase.oculta else RADIO_MISION
            _circulo(pantalla, x, y, radio, interfaz.mezclar(color, FONDO, 0.55))
            _circulo(pantalla, x - 2, y - 2, radio - 6, color)
            texto(pantalla, "?" if clase.oculta else str(clase.numero), CHICA, TEXTO if not tragado else TEXTO_APAGADO,
                  x, y, contorno=CONTORNO)
        else:
            if uno.id in progreso.sistemas:
                brillo = color
            else:
                brillo = interfaz.mezclar(color, FONDO, 0.45 if bloqueado else 0.15)
            dibujo.pixel_art(pantalla, ESTRELLA, x, y, brillo, 4)

    def _dibujar_ambiente(self, pantalla, uno, izquierda, arriba):
        # El icono del modulo que pide (brillante: falta; apagado: ya lo tienes) y un puntito por nivel
        if uno.ambiente is None:
            return
        tipo, intensidad = uno.ambiente
        modulo = modulos.POR_PELIGRO[tipo]
        falta = modulos.falta(self.progreso, uno.ambiente) is not None
        color = modulo.color if falta else interfaz.mezclar(modulo.color, FONDO, 0.55)
        _pixel(pantalla, modulo.icono, izquierda, arriba, color, 2)
        ancho = len(modulo.icono[0]) * 2
        puntos = 4 * intensidad + 4 * (intensidad - 1)
        x = izquierda + (ancho - puntos) // 4 * 2
        for i in range(intensidad):
            pantalla.fill(color, (x + i * 8, arriba + ancho + 4, 4, 4))

    def _dibujar_marea(self, pantalla, columna, rect):
        # El agua roja que sube desde abajo hasta el frente de la Marea (con su borde que ondula)
        borde = self._borde_de_la_marea(columna, rect, tiempo.frente_de_la_marea(self.anios_que_se_ven()))
        if borde is None:
            return
        adentro = rect.inflate(-4, -4)
        if borde < adentro.top - 12:            # toda la columna bajo el agua
            pantalla.blit(self._rayas, adentro.topleft, area=adentro.move(-VISTA.left, -VISTA.top))
            return
        ahora = pygame.time.get_ticks()
        for x in range(adentro.left, adentro.right, 2):
            y = max(adentro.top, dibujo.en_grilla(borde + math.sin(x / 23 + ahora / 600) * 6))
            pantalla.blit(self._rayas, (x, y + 4), area=pygame.Rect(x - VISTA.left, y + 4 - VISTA.top, 2,
                                                                     max(0, adentro.bottom - y - 4)))
            pantalla.fill(ROJO, (x, y, 2, 4))

    def _borde_de_la_marea(self, columna, rect, frente):
        # Hasta donde sube el agua en esta columna (y en la pantalla; None = no llego). El frente
        # avanza por el mapa (x); en la columna se reparte entre las filas, de abajo a arriba:
        # justo al pasar el x de un sistema, el agua pasa su fila (y ese sistema queda tragado)
        desde = galaxia.ZONAS[columna]
        hasta = galaxia.ZONAS[columna + 1] if columna + 1 < len(galaxia.ZONAS) else galaxia.ANCHO_GALAXIA
        if frente <= desde:
            return None
        puntos = [(desde, rect.bottom)]
        puntos += [(uno.lugar[0], self.en_pantalla(uno)[1]) for uno in reversed(self.filas(columna))]
        puntos.append((hasta, rect.top + CABECERA - 6))
        for (x1, y1), (x2, y2) in zip(puntos, puntos[1:]):
            if frente <= x2:
                return y1 + (y2 - y1) * (frente - x1) / max(1, x2 - x1)
        return rect.top - 100

    def _dibujar_ruta_del_viaje(self, pantalla):
        # De la Alondra al elegido, si esta en otro bioma y se puede ir: el arco que haria (por
        # arriba de las filas, asi no pisa los iconos; en la misma columna alcanza con la franja)
        elegido = self.sistema(self.elegida)
        ubicacion = self.ubicacion()
        if self.viaje is not None or self.aviso is not None or self.por_que_no(elegido) is not None \
                or elegido.sector == ubicacion.sector:
            return
        desde, hasta = self.en_pantalla(ubicacion, NAVE_X), self.en_pantalla(elegido, NAVE_X)
        largo = math.hypot(hasta[0] - desde[0], hasta[1] - desde[1])
        color = interfaz.mezclar(BLANCO, FONDO, 0.55)
        for paso in range(2, int(largo // 12) - 1):
            x, y = _arco(desde, hasta, paso * 12 / largo)
            pantalla.fill(color, (dibujo.en_grilla(x) - 2, dibujo.en_grilla(y) - 2, 4, 4))

    def _dibujar_nave(self, pantalla):
        # La Alondra flota al lado de donde esta (o vuela, durante el viaje)
        x, y = self._lugar_de_la_nave()
        flota = round(math.sin(pygame.time.get_ticks() / 300) * 2) * 2 if self.viaje is None else 0
        dibujo.pegar(pantalla, nave.imagen("icono"), dibujo.en_grilla(x), dibujo.en_grilla(y) + flota, centrado=True)

    def _dibujar_informe(self, pantalla):
        uno = self.sistema(self.elegida)
        progreso = self.progreso
        motivo = self.por_que_no(uno)
        color = uno.bioma["color"] if motivo is None or uno.tipo == "umbral" else TEXTO_APAGADO
        if uno.mision is not None:
            rotulo = "MISION %d" % uno.mision.numero
            nombre = uno.nombre if uno.mision.disponible(progreso) else "? ? ?"
        else:
            rotulo, nombre = ("CASA" if uno.tipo == "umbral" else "SISTEMA LIBRE"), uno.nombre
        adentro = interfaz.panel(pantalla, INFORME, color, rotulo)
        texto(pantalla, nombre, MEDIA, color, adentro.left, adentro.top + 8, alinear="izquierda")
        texto(pantalla, uno.bioma["nombre"], CHICA, TEXTO_SUAVE, adentro.left, adentro.top + 42, alinear="izquierda")
        if uno.ambiente is not None:            # al lado del bioma: su peligro ambiental
            tipo, intensidad = uno.ambiente
            modulo = modulos.POR_PELIGRO[tipo]
            x = adentro.left + recursos.fuente(CHICA).size(uno.bioma["nombre"])[0] + 26
            _pixel(pantalla, modulo.icono, x, adentro.top + 36, modulo.color, 2)
            texto(pantalla, "%s %d" % (tipo.upper(), intensidad), CHICA, modulo.color, x + 22, adentro.top + 42,
                  alinear="izquierda")
        # El peligro: cinco cuadraditos (y el numero, para no depender del color)
        texto(pantalla, "PELIGRO %d" % galaxia.peligro(uno), CHICA, TEXTO_SUAVE, adentro.left, adentro.top + 72,
              alinear="izquierda")
        for i in range(5):
            caja = pygame.Rect(adentro.left + 160 + i * 20, adentro.top + 66, 14, 14)
            if i < galaxia.peligro(uno):
                pantalla.fill(ROJO if i >= 3 else AMARILLO, caja)
            else:
                pygame.draw.rect(pantalla, LINEA_APAGADA, caja, 2)
        # A la derecha (sin pisar el nombre): el viaje, o por que no se puede, y lo que hay
        derecha = adentro.right
        ancho_derecha = adentro.width - 440
        if motivo is not None:
            renglones = dibujo.partir_lineas(motivo, CHICA, ancho_derecha)
            if uno.tipo != "umbral":
                ancho = recursos.fuente(CHICA).size(renglones[0])[0]
                _pixel(pantalla, CANDADO, dibujo.en_grilla(derecha - ancho - 22), adentro.top + 4, TEXTO_SUAVE, 2)
            for i, renglon in enumerate(renglones):
                texto(pantalla, renglon, CHICA, TEXTO_SUAVE, derecha, adentro.top + 8 + 24 * i, alinear="derecha")
        else:
            costo = self.costo(uno)
            aqui = uno is self.ubicacion()
            viaje = "ESTAS AQUI: +%.2f AÑOS" % costo if aqui else "VIAJE: +%.1f AÑOS" % costo
            largo = costo >= VIAJE_LARGO_ANIOS and not tiempo.historia_terminada(progreso)
            texto(pantalla, viaje + ("  (LARGO)" if largo else ""), CHICA, AMARILLO if largo else TEXTO, derecha,
                  adentro.top + 8, alinear="derecha")
            llegada = progreso.anios + costo
            texto(pantalla, "LLEGAS EN EL AÑO %.1f" % llegada, CHICA, ROJO if llegada >= MAREA_ANIOS else TEXTO_SUAVE,
                  derecha, adentro.top + 32, alinear="derecha")
        notas = []
        if uno.gravedad:
            notas.append(("DILATACION +%.1f" % uno.gravedad, VIOLETA))
        if galaxia.unidos_por_puerta(self.ubicacion(), uno, progreso):
            notas.append(("PUERTA MENOR", VIOLETA))
        if uno.mision is not None and uno.mision.numero in progreso.misiones:
            notas.append(("CUMPLIDA", VERDE))
        elif uno.id in progreso.sistemas:
            notas.append(("DESPEJADO", VERDE))
        if uno.eco and uno.eco in progreso.fragmentos:
            notas.append(("ECO", VIOLETA))
        if uno.plano and uno.plano not in progreso.planos:
            notas.append(("PLANO", CIAN))       # (se consigue al despejarlo o cumplirla)
        x = derecha
        for nota, color_nota in reversed(notas):
            texto(pantalla, nota, CHICA, color_nota, x, adentro.top + 72, alinear="derecha")
            x -= recursos.fuente(CHICA).size(nota)[0] + 24

    def _dibujar_aviso(self, pantalla):
        # La pregunta antes de un viaje largo: cuanto tiempo pasa y que cambia. Por defecto, QUEDARME
        dibujo.oscurecer(pantalla, FONDO, 150)
        caja = AVISO.copy()
        caja.height = 46 + 10 + 24 * len(self.aviso["lineas"]) + 16 + 44 + 30      # franja, texto, aire y botones
        caja.center = (CENTRO_X, 280)
        hasta = self.aviso["hasta"]
        cambia = len(self.aviso["lineas"]) > 2
        color = ROJO if cambia else AMARILLO
        adentro = interfaz.panel(pantalla, caja, color, "¿VIAJAR A %s?" % hasta.nombre)
        y = adentro.top + 10
        for i, linea in enumerate(self.aviso["lineas"]):
            for renglon in dibujo.partir_lineas(linea, CHICA, adentro.width):
                texto(pantalla, renglon, CHICA, BLANCO if i < 2 else color, caja.centerx, y)
                y += 24
        for i, (nombre, es_viajar) in enumerate((("QUEDARME", False), ("VIAJAR", True))):
            boton = pygame.Rect(0, 0, 220, 44)
            boton.center = (caja.centerx - 124 + i * 248, adentro.bottom - 24)
            if self.aviso["viajar"] == es_viajar:
                pantalla.fill(color if es_viajar else CIAN, boton)
                texto(pantalla, nombre, MEDIA, FONDO, boton.centerx + 2, boton.centery + 1, sombra=None)
            else:
                pygame.draw.rect(pantalla, LINEA_APAGADA, boton, 2)
                texto(pantalla, nombre, MEDIA, TEXTO_SUAVE, boton.centerx + 2, boton.centery + 1)


def _arco(desde, hasta, avance):
    # Un punto del camino entre dos lugares (avance de 0 a 1): entre dos columnas, una curva que
    # sube una fila en el medio (asi pasa entre los iconos); en la misma columna, una recta
    (x1, y1), (x2, y2) = desde, hasta
    alto = ALTO_FILA if abs(x2 - x1) > ANCHO_CERRADA // 2 else 0
    control_x, control_y = (x1 + x2) / 2, (y1 + y2) / 2 - alto
    resto = 1 - avance
    return (resto * resto * x1 + 2 * resto * avance * control_x + avance * avance * x2,
            resto * resto * y1 + 2 * resto * avance * control_y + avance * avance * y2)


def _rayas_de_la_marea():
    # El agua de la Marea para toda la carta: una raya de 2 px si y una no (el negro es transparente)
    rayas = pygame.Surface(VISTA.size)
    rayas.fill((0, 0, 0))
    rayas.set_colorkey((0, 0, 0))
    for y in range(0, VISTA.height, 4):
        rayas.fill(RAYAS_MAREA, (0, y, VISTA.width, 2))
    return rayas


def _pixel(pantalla, filas, izquierda, arriba, color, tamano):
    # Un pixel art con su esquina de arriba a la izquierda ahi: calza en la grilla aunque tenga
    # columnas impares (dibujo.pixel_art lo centra, y la mitad de 7 x 2 px cae en un impar)
    dibujo.pixel_art(pantalla, filas, izquierda + len(filas[0]) * tamano // 2, arriba + len(filas) * tamano // 2,
                     color, tamano)


def _circulo(pantalla, centro_x, centro_y, radio, color):
    # Un circulo lleno en la grilla de 2 px (de a renglones)
    for dy in range(-radio, radio + 1, 2):
        mitad = dibujo.en_grilla(math.sqrt(max(0, radio * radio - dy * dy)))
        pantalla.fill(color, (dibujo.en_grilla(centro_x) - mitad, dibujo.en_grilla(centro_y + dy), 2 * mitad, 2))


def _anillo(pantalla, centro_x, centro_y, radio, color):
    # Un anillo de cuadraditos (el latido del Abismo)
    for i in range(24):
        angulo = 2 * math.pi * i / 24
        x = dibujo.en_grilla(centro_x + math.cos(angulo) * radio)
        y = dibujo.en_grilla(centro_y + math.sin(angulo) * radio)
        pantalla.fill(color, (x - 2, y - 2, 4, 4))
