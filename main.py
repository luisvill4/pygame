"""
La Marea: arranca el juego.

Todo el codigo esta en la carpeta juego/ (ver juego/__init__.py para el mapa).
En el navegador (pygbag) el bucle tiene que ser "async": ver App.ejecutar_en_navegador.
"""
import asyncio

from juego.app import App
from juego.config import EN_NAVEGADOR

if __name__ == "__main__":
    if EN_NAVEGADOR:
        asyncio.run(App().ejecutar_en_navegador())
    else:
        App().ejecutar()
