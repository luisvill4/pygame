"""
Arma la version del juego para el navegador (la prueba del port a YouTube Playables).

Usa pygbag: compila Python + pygame a WebAssembly y empaqueta el juego en un .apk (un zip)
que la pagina descarga entera al abrir.

    python herramientas/web.py            # arma y abre el servidor de prueba en localhost:8000
    python herramientas/web.py --armar    # solo arma (queda en build_web/la_marea/build/web)
    python herramientas/web.py --celular  # el servidor se abre a la red: en el celular (misma
                                          # wifi) abrir http://<ip de la PC>:8000

pygbag empaqueta TODA la carpeta que se le da, asi que primero se copia aca solo lo que
el juego necesita (sin tests, herramientas ni los .json del jugador).
Al final muestra cuanto pesa: YouTube pide menos de 30 MiB hasta que el juego esta listo.
"""
import os
import shutil
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESTINO = os.path.join(RAIZ, "build_web", "la_marea")
LO_QUE_VA = ["main.py", "juego", "efectos", "sprites", "fuentes"]
ANCHO, ALTO = 1066, 600         # el lienzo (config.ANCHO y config.ALTO)


def copiar_el_juego():
    # Copia limpia: si quedaba algo de un armado anterior, se borra
    if os.path.exists(DESTINO):
        shutil.rmtree(DESTINO)
    os.makedirs(DESTINO)
    for nombre in LO_QUE_VA:
        origen = os.path.join(RAIZ, nombre)
        if os.path.isdir(origen):
            shutil.copytree(origen, os.path.join(DESTINO, nombre),
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        else:
            shutil.copy2(origen, DESTINO)


def megas(carpeta):
    total = 0
    for raiz, _, archivos in os.walk(carpeta):
        for archivo in archivos:
            total += os.path.getsize(os.path.join(raiz, archivo))
    return total / (1024 * 1024)


def mostrar_pesos():
    web = os.path.join(DESTINO, "build", "web")
    print()
    print("Lo que se copio:      %6.1f MiB" % (megas(DESTINO) - megas(os.path.join(DESTINO, "build"))))
    for archivo in sorted(os.listdir(web)):
        print("  %-20s %6.1f MiB" % (archivo, os.path.getsize(os.path.join(web, archivo)) / (1024 * 1024)))
    print("(mas el runtime de Python, que pygbag baja de su CDN)")


def main():
    solo_armar = "--armar" in sys.argv
    copiar_el_juego()
    comando = [sys.executable, "-m", "pygbag", "--app_name", "La Marea", "--title", "La Marea",
               "--width", str(ANCHO), "--height", str(ALTO)]
    if solo_armar:
        comando.append("--build")
    if "--celular" in sys.argv:
        comando += ["--bind", "0.0.0.0"]
    comando.append(DESTINO)
    if solo_armar:
        subprocess.run(comando, check=True)
        mostrar_pesos()
    else:
        print("Abri http://localhost:8000 (Ctrl+C para cortar)")
        subprocess.run(comando)


if __name__ == "__main__":
    main()
