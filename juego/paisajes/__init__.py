"""
Los paisajes: la pieza grande y viva del fondo de cada sector (su personalidad).

    asteroides  EL GIGANTE ANILLADO   un gigante de gas con anillos y un ojo dormido en su tormenta
    brasas      EL SOL MORIBUNDO      una gigante roja que hierve, y la Armada Imperial que cruza
    esporas     EL PANTANO ESTELAR    auroras, un bosque de esporas que brilla y algo enorme que nada
    panal       LA COLMENA            torres de panal sobre un mar de ambar, con ojos que te siguen
    abismo      EL OJO DEL ABISMO     un agujero negro con su disco, la luz doblada y sus chorros

Cada uno cambia mientras avanzas por el sector (tramo a tramo te acercas, y el jefe lo
despierta) y tiene un momento raro que pasa cada tanto (un cometa, una eyeccion del sol...).
Como se animan: ver paisajes/base.py (el color cycling).

Patron Registry (como los enemigos o los jefes): cada paisaje es una clase con el decorador
@paisaje("ambiente") en su archivo. Para darle un paisaje a un bioma nuevo: escribir su
archivo e importarlo aqui.
"""
import time

from juego.paisajes.base import PAISAJES, Vista, paisaje

# Importarlos es lo que los anota en el registro
from juego.paisajes import cinturon, carmesi, esmeralda, ambar, abismo  # noqa: F401

__all__ = ["PAISAJES", "Vista", "paisaje", "dibujar_paisaje", "preparar", "el_paisaje"]

_hechos = {}                    # ambiente -> el paisaje ya creado (uno solo por ambiente)


def el_paisaje(ambiente):
    # El paisaje de ese ambiente (lo crea la primera vez), o None si no tiene
    if ambiente not in PAISAJES:
        return None
    if ambiente not in _hechos:
        _hechos[ambiente] = PAISAJES[ambiente]()
    return _hechos[ambiente]


def dibujar_paisaje(ambiente, pantalla, vista):
    elegido = el_paisaje(ambiente)
    if elegido is not None:
        elegido.dibujar(pantalla, vista)


def preparar(ms, primero=None):
    # Arma los paisajes de a poco durante 'ms' milisegundos (el de 'primero' antes que los
    # demas). Devuelve True cuando ya estan todos listos
    hasta = time.perf_counter() + ms / 1000
    orden = sorted(PAISAJES, key=lambda ambiente: ambiente != primero)
    for ambiente in orden:
        elegido = el_paisaje(ambiente)
        elegido.preparar(hasta)
        if not elegido.listo:
            return False
    return True
