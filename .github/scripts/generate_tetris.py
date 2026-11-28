#!/usr/bin/env python3
"""Genera una animación de Tetris a partir del gráfico de contribuciones de GitHub.

Cada día con contribuciones es un bloque; los bloques vecinos se agrupan en piezas
de hasta 4 cuadros que caen y encajan en su lugar exacto del gráfico.
Salida: assets/tetris-dark.svg y assets/tetris-light.svg
"""
import os
import re
import urllib.request
from collections import deque

USUARIO = os.environ.get("GITHUB_USER", "l-o-a11")
SALIDA = os.environ.get("SALIDA", "assets")

CELDA, SEPARACION, MARGEN = 12, 3, 16
PASO = CELDA + SEPARACION
CAIDA_FILAS = 9          # distancia de caída (en filas) igual para todas las piezas
CICLO = 14.0             # duración total del bucle (s)
DUR_CAIDA = 0.55         # duración de la caída de cada pieza (s)
INICIO, FIN_CONSTRUCCION = 0.4, 9.0

TEMAS = {
    "dark": {"fondo": "#0d1117", "borde": "#30363d",
             "niveles": ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]},
    "light": {"fondo": "#ffffff", "borde": "#d0d7de",
              "niveles": ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"]},
}


def descargar_contribuciones():
    url = f"https://github.com/users/{USUARIO}/contributions"
    req = urllib.request.Request(url, headers={"User-Agent": "tetris-contribuciones"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    celdas = {}
    for m in re.finditer(
        r'data-date="[^"]*"\s+id="contribution-day-component-(\d+)-(\d+)"\s+data-level="(\d)"', html
    ):
        fila, col, nivel = int(m[1]), int(m[2]), int(m[3])
        celdas[(col, fila)] = nivel
    if not celdas:
        raise SystemExit("No se encontraron celdas de contribuciones.")
    return celdas


def agrupar(celdas):
    """Agrupa celdas activas vecinas en piezas de hasta 4 cuadros."""
    libres = {p for p, n in celdas.items() if n > 0}
    piezas = []
    for inicio in sorted(libres):  # orden por columna y luego fila
        if inicio not in libres:
            continue
        pieza, cola = [], deque([inicio])
        libres.discard(inicio)
        while cola and len(pieza) < 4:
            c, f = cola.popleft()
            pieza.append((c, f))
            for v in ((c, f + 1), (c + 1, f), (c, f - 1), (c - 1, f)):
                if v in libres and len(pieza) + len(cola) < 4:
                    libres.discard(v)
                    cola.append(v)
        for restante in cola:  # por si quedó alguna en cola, devolverla
            libres.add(restante)
        piezas.append(pieza)
    return piezas


def generar(celdas, piezas, tema):
    cols = max(c for c, _ in celdas) + 1
    filas = 7
    ancho = MARGEN * 2 + cols * PASO - SEPARACION
    alto = MARGEN * 2 + filas * PASO - SEPARACION
    pal = TEMAS[tema]["niveles"]

    def x(c): return MARGEN + c * PASO
    def y(f): return MARGEN + f * PASO

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{ancho}" height="{alto}" '
        f'viewBox="0 0 {ancho} {alto}" role="img" aria-label="Tetris con mis contribuciones de GitHub">',
        f'<defs><clipPath id="t"><rect width="{ancho}" height="{alto}" rx="8"/></clipPath></defs>',
        f'<rect width="{ancho}" height="{alto}" rx="8" fill="{TEMAS[tema]["fondo"]}" '
        f'stroke="{TEMAS[tema]["borde"]}"/>',
        '<g clip-path="url(#t)">',
    ]
    # Cuadrícula vacía (los huecos donde encajan las piezas)
    for (c, f), n in sorted(celdas.items()):
        svg.append(f'<rect x="{x(c)}" y="{y(f)}" width="{CELDA}" height="{CELDA}" rx="2" fill="{pal[0]}"/>')

    # Las piezas de abajo caen primero, y de izquierda a derecha
    orden = sorted(piezas, key=lambda p: (-max(f for _, f in p), min(c for c, _ in p)))
    n = max(len(orden), 1)
    paso_t = (FIN_CONSTRUCCION - INICIO) / n
    distancia = CAIDA_FILAS * PASO
    for i, pieza in enumerate(orden):
        s = INICIO + i * paso_t
        e = s + DUR_CAIDA
        kt = f"0;{s / CICLO:.4f};{e / CICLO:.4f};1"
        svg.append("<g>")
        svg.append(
            f'<animateTransform attributeName="transform" type="translate" dur="{CICLO}s" '
            f'repeatCount="indefinite" keyTimes="{kt}" values="0,-{distancia};0,-{distancia};0,0;0,0"/>'
        )
        svg.append(
            f'<animate attributeName="opacity" dur="{CICLO}s" repeatCount="indefinite" '
            f'keyTimes="0;{(CICLO - 1.8) / CICLO:.4f};{(CICLO - 0.8) / CICLO:.4f};1" values="1;1;0;0"/>'
        )
        for c, f in pieza:
            svg.append(
                f'<rect x="{x(c)}" y="{y(f)}" width="{CELDA}" height="{CELDA}" rx="2" fill="{pal[celdas[(c, f)]]}"/>'
            )
        svg.append("</g>")
    svg.append("</g></svg>")
    return "\n".join(svg)


def main():
    celdas = descargar_contribuciones()
    piezas = agrupar(celdas)
    os.makedirs(SALIDA, exist_ok=True)
    for tema in TEMAS:
        ruta = os.path.join(SALIDA, f"tetris-{tema}.svg")
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(generar(celdas, piezas, tema))
    print(f"{sum(len(p) for p in piezas)} bloques en {len(piezas)} piezas -> {SALIDA}/")


if __name__ == "__main__":
    main()
