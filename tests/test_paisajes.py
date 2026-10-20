"""Los paisajes: la pieza grande y viva del fondo de cada sector (paquete paisajes/)."""
import math

import numpy
import pygame
import pytest

from juego import paisajes
from juego.paisajes.base import Paleta, Vista, TECHO
from juego.config import ANCHO, ALTO, SECTORES, PIXEL_ARTE, BRILLO_FONDO_JUGANDO, CARTEL_JEFE, CARTEL_RANGO, MS_POR_FRAME
from juego.fondo import ETAPA_MENU
from juego.escenas.juego import Juego
from tests.ayudas import jugar
from tests.test_progresion import subir_hasta_el_jefe

AMBIENTES = sorted({sector["ambiente"] for sector in SECTORES})
NEGRO = (0, 0, 0)
# Momentos en que pasa algo (el cometa, la eyeccion, el leviatan, la nube de esporas, la estrella que cae)
MOMENTOS = (0, 37.3, 433.9, 700, 1250.5, 1777.5, 2950)


def dibujado(ambiente, t, luz=1.0, dx=0.0, dy=0.0, avance=3.0, mira=None):
    # El paisaje solo, sobre negro: un arreglo (ancho, alto, 3) con los colores
    pantalla = pygame.Surface((ANCHO, ALTO))
    pantalla.fill(NEGRO)
    paisajes.dibujar_paisaje(ambiente, pantalla, Vista(t, luz, dx, dy, avance, mira))
    return pygame.surfarray.array3d(pantalla)


def test_cada_sector_tiene_su_paisaje():
    for sector in SECTORES:
        assert sector["ambiente"] in paisajes.PAISAJES, sector["nombre"]


@pytest.mark.parametrize("ambiente", AMBIENTES)
def test_el_paisaje_calza_en_la_grilla(app, ambiente):
    # En cualquier momento, etapa y corrimiento (con decimales): todo cambio de color en una x y una y par
    for numero, t in enumerate(MOMENTOS):
        avance = (0.6, 1, 2.5, 3.7, 4.5, 5, 6)[numero]
        dx, dy = (0, 3.7, -1.3, 0, 5.1, -4.9, 2.2)[numero], (0, -5.1, 2.9, 0, 1.7, 3.3, -0.7)[numero]
        colores = dibujado(ambiente, t, dx=dx, dy=dy, avance=avance, mira=(300.5, 451.3))
        cambia_en_x = (colores[1:, :] != colores[:-1, :]).any(axis=(1, 2))
        cambia_en_y = (colores[:, 1:] != colores[:, :-1]).any(axis=(0, 2))
        columnas = numpy.nonzero(cambia_en_x)[0] + 1
        filas = numpy.nonzero(cambia_en_y)[0] + 1
        assert not [x for x in columnas if x % PIXEL_ARTE], (ambiente, t)
        assert not [y for y in filas if y % PIXEL_ARTE], (ambiente, t)


@pytest.mark.parametrize("ambiente", AMBIENTES)
def test_el_paisaje_es_apagado_y_jugando_mas(app, ambiente):
    # La paleta del fondo: ningun canal por encima de ~110 (asi no se confunde con lo que
    # importa), y mientras se juega todavia mas oscuro. Tambien con el jefe, que lo enciende
    for t in MOMENTOS:
        for avance in (3, 5):
            assert dibujado(ambiente, t, avance=avance).max() <= TECHO, (ambiente, t)
            jugando = dibujado(ambiente, t, BRILLO_FONDO_JUGANDO, avance=avance).max()
            assert jugando <= TECHO * BRILLO_FONDO_JUGANDO + 1, (ambiente, t)


@pytest.mark.parametrize("ambiente", AMBIENTES)
def test_dibujar_no_cambia_nada_y_el_paisaje_se_mueve(app, ambiente):
    # El mismo momento da siempre el mismo dibujo (dibujar puede correr varias veces por paso)...
    assert (dibujado(ambiente, 500, avance=4) == dibujado(ambiente, 500, avance=4)).all()
    # ...y con el tiempo cambia: esta vivo
    assert (dibujado(ambiente, 500, avance=4) != dibujado(ambiente, 530, avance=4)).any()


@pytest.mark.parametrize("ambiente", AMBIENTES)
def test_el_paisaje_cambia_con_el_avance_por_el_sector(app, ambiente):
    # Tramo a tramo te acercas, y el jefe lo despierta: el primer tramo, el asedio y el jefe
    # se ven distintos. Recien llegado al sector, todavia casi no se ve (llega desde lejos)
    tramo_1, asedio, jefe = (dibujado(ambiente, 900, avance=avance) for avance in (1, 4, 5))
    assert (tramo_1 != asedio).any() and (asedio != jefe).any()
    llegando = dibujado(ambiente, 900, avance=0)
    assert numpy.count_nonzero(llegando.any(axis=2)) < numpy.count_nonzero(asedio.any(axis=2)) * 0.6


@pytest.mark.parametrize("ambiente", ["asteroides", "panal"])
def test_los_ojos_siguen_a_la_nave(app, ambiente):
    # El ojo de la tormenta (Cinturon) y los de la colmena (Ambar), con el jefe: miran a la nave
    a_la_izquierda = dibujado(ambiente, 700, avance=5, mira=(40, 300))
    a_la_derecha = dibujado(ambiente, 700, avance=5, mira=(ANCHO - 40, 300))
    assert (a_la_izquierda != a_la_derecha).any()
    # En el primer tramo todavia duermen: no siguen a nadie
    if ambiente == "asteroides":
        assert (dibujado(ambiente, 700, avance=1, mira=(40, 300)) ==
                dibujado(ambiente, 700, avance=1, mira=(ANCHO - 40, 300))).all()


def test_la_paleta_gira_suave():
    # El color cycling: con medio lugar de corrimiento, cada color esta a mitad de camino
    paleta = Paleta()
    inicio = paleta.reservar(3)
    colores = [(0, 0, 0), (100, 100, 100), (50, 50, 50)]
    paleta.ciclo(inicio, colores, 1)
    assert paleta.colores[inicio:inicio + 3] == [colores[1], colores[2], colores[0]]
    paleta.ciclo(inicio, colores, 0.5)
    assert paleta.colores[inicio] == (50, 50, 50)
    with pytest.raises(ValueError):
        paleta.reservar(256)            # un lienzo tiene 255 colores


def test_los_paisajes_se_arman_de_a_poco():
    # Nunca se arma todo de una (se trabaria el juego): cada paso arma un poco
    for ambiente in AMBIENTES:
        paisaje = paisajes.PAISAJES[ambiente]()
        paisaje.preparar(0)
        assert not paisaje.listo
        paisaje.terminar()
        assert paisaje.listo


# ---------- El Fondo ----------

def test_el_fondo_dibuja_el_paisaje_del_sector(app):
    fondo = app.fondo
    for sector in SECTORES:
        fondo.ir_a_sector(sector, instantaneo=True)
        fondo.mover()
        dibujados = []
        original = paisajes.dibujar_paisaje
        paisajes.dibujar_paisaje = lambda ambiente, pantalla, vista: dibujados.append(ambiente)
        try:
            fondo.dibujar(app.pantalla)
        finally:
            paisajes.dibujar_paisaje = original
        assert dibujados == [sector["ambiente"]]


def test_el_avance_sigue_a_la_etapa_despacio(app):
    # Al pasar de tramo el paisaje no salta: se acerca en unos segundos
    fondo = app.fondo
    fondo.ir_a_etapa(1, instantaneo=True)
    fondo.ir_a_etapa(2)
    fondo.mover()
    assert 1 < fondo.avance < 1.1
    for _ in range(600):
        fondo.mover()
    assert fondo.avance == 2


def test_al_llegar_a_un_sector_su_paisaje_viene_desde_lejos(app):
    fondo = app.fondo
    fondo.ir_a_sector(SECTORES[0], instantaneo=True)
    fondo.ir_a_etapa(4, instantaneo=True)
    fondo.ir_a_sector(SECTORES[1])
    assert fondo.avance == 0
    assert fondo.avance_anterior == 4       # (el que se va se queda donde estaba)


def test_los_ojos_del_fondo_siguen_a_la_nave_despacio(app):
    fondo = app.fondo
    fondo.mirar(100, 500)
    fondo.mover()
    assert fondo.mirada != (100, 500)       # no salta...
    for _ in range(300):
        fondo.mover()
    assert math.hypot(fondo.mirada[0] - 100, fondo.mirada[1] - 500) < 1     # ...pero llega


def test_en_los_menus_el_paisaje_esta_en_su_etapa(app):
    for _ in range(600):
        app.paso()
    assert app.fondo.etapa == ETAPA_MENU and app.fondo.avance == ETAPA_MENU


# ---------- La partida le dice al fondo donde vas ----------

def test_la_etapa_del_paisaje_sigue_a_la_partida(app, partida):
    director, fondo = partida.director, app.fondo
    assert fondo.avance == 0                # la partida empieza con el paisaje llegando...
    assert director.etapa_del_paisaje() == 1
    app.reloj_falso += 2000                 # ...que espera el READY y llega con el GO
    app.paso()
    assert isinstance(app.escena, Juego)
    app.paso()
    assert fondo.etapa == 1 and 0 < fondo.avance < 1
    partida.subir_nivel()
    assert director.etapa_del_paisaje() == 2
    subir_hasta_el_jefe(partida)
    assert director.etapa_del_paisaje() == 5
    app.paso()
    assert fondo.mira == partida.nave.centro()


def test_durante_el_cierre_se_ve_el_sector_del_jefe_vencido(app, partida):
    # El paisaje del jefe vencido se calma (etapa 6); el sector nuevo llega con su cartel
    director = partida.director
    subir_hasta_el_jefe(partida)
    partida.jefe_vencido()
    jugar(partida, 5)
    assert director.sector is SECTORES[1]
    assert director.sector_del_paisaje() is SECTORES[0]
    assert director.etapa_del_paisaje() == 6
    jugar(partida, int((CARTEL_JEFE + CARTEL_RANGO) / MS_POR_FRAME) + 2)
    assert director.sector_del_paisaje() is SECTORES[1]
    assert director.etapa_del_paisaje() == 1
