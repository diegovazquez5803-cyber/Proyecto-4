# Título: Proyecto 4 - Persistencia Relacional con SQLite (db_handler.py)
# Autor: Diego Vázquez Hernández
# Fecha: 30/11/2026
# Descripción: Capa de datos: sqlite3, esquema normalizado, JOIN y pandas.
"""
Objetivo: Concentrar en un solo módulo todo el acceso a nodos.db y el
    procesamiento con pandas, para que app.py solo se encargue de la
    interfaz. Ningún otro archivo del proyecto importa sqlite3 ni pandas.
"""

import math
import sqlite3
from collections.abc import Generator
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from grafos import Grafo

RUTA_DB: Path = Path(__file__).resolve().parent / "nodos.db"

# Esquema normalizado: cada nombre se guarda una sola vez en 'nodos' y las
# conexiones solo guardan los id (llaves foráneas) y el peso.
ESQUEMA: str = """
CREATE TABLE IF NOT EXISTS nodos (
    id_nodo INTEGER PRIMARY KEY,
    nombre  TEXT    NOT NULL UNIQUE CHECK (length(trim(nombre)) > 0)
);

CREATE TABLE IF NOT EXISTS conexiones (
    id_conexion INTEGER PRIMARY KEY,
    id_origen   INTEGER NOT NULL,
    id_destino  INTEGER NOT NULL,
    peso        REAL    NOT NULL CHECK (peso > 0),
    FOREIGN KEY (id_origen) REFERENCES nodos (id_nodo),
    FOREIGN KEY (id_destino) REFERENCES nodos (id_nodo),
    CHECK (id_origen <> id_destino)
);

-- El grafo no es dirigido: A-B y B-A son la misma conexión, así que el
-- índice único se hace sobre el par ordenado (menor id, mayor id).
CREATE UNIQUE INDEX IF NOT EXISTS ux_conexiones_par ON conexiones (
    min(id_origen, id_destino),
    max(id_origen, id_destino)
);
"""

INSERTAR_NODO: str = "INSERT INTO nodos (nombre) VALUES (?);"
BUSCAR_NODO: str = "SELECT id_nodo FROM nodos WHERE nombre = ?;"
INSERTAR_CONEXION: str = (
    "INSERT INTO conexiones (id_origen, id_destino, peso) VALUES (?, ?, ?);"
)

# JOIN obligatorio: traduce los id de la conexión a los nombres de los nodos
CONSULTA_CONEXIONES: str = """
SELECT c.id_conexion, o.nombre, d.nombre, c.peso
FROM conexiones AS c
INNER JOIN nodos AS o ON o.id_nodo = c.id_origen
INNER JOIN nodos AS d ON d.id_nodo = c.id_destino
ORDER BY o.nombre, d.nombre;
"""

# LEFT JOIN para incluir también nodos sin conexiones (cuentan 0)
CONSULTA_NODOS: str = """
SELECT n.id_nodo, n.nombre, COUNT(c.id_conexion)
FROM nodos AS n
LEFT JOIN conexiones AS c ON n.id_nodo IN (c.id_origen, c.id_destino)
GROUP BY n.id_nodo, n.nombre
ORDER BY n.nombre;
"""


class ErrorBaseDatos(Exception):
    """No se pudo abrir, leer o escribir la base de datos."""


class ErrorIntegridad(Exception):
    """El registro viola una restricción (duplicado, CHECK, llave foránea)."""


@dataclass
class DatosRed:
    """Todo lo que la interfaz necesita de la base de datos."""

    grafo: Grafo
    conexiones: pd.DataFrame
    nodos: pd.DataFrame


@contextmanager
def _abrir(
    ruta: Path = RUTA_DB,
) -> Generator[sqlite3.Connection, None, None]:
    """Abre la base de datos, activa las llaves foráneas y crea el esquema.

    La conexión siempre se cierra al salir del bloque 'with'.
    """
    with closing(sqlite3.connect(ruta)) as conexion:
        # SQLite no revisa las FOREIGN KEY si no se activan en cada conexión
        conexion.execute("PRAGMA foreign_keys = ON;")
        conexion.executescript(ESQUEMA)
        yield conexion


def limpiar_nombre(texto: str) -> str:
    """Quita espacios sobrantes y pasa el nombre a mayúsculas.

    Lanza ValueError si el nombre queda vacío.
    """
    nombre = texto.strip().upper()
    if not nombre:
        raise ValueError("El nombre del nodo no puede estar vacío.")
    return nombre


def validar_peso(peso: float) -> float:
    """Verifica que el peso sea un número finito mayor que cero.

    Lanza ValueError si no lo es (Dijkstra no admite pesos negativos y la
    tabla exige CHECK (peso > 0)).
    """
    if not math.isfinite(peso) or peso <= 0:
        raise ValueError("El peso debe ser un número mayor que cero.")
    return float(peso)


def _id_nodo(cursor: sqlite3.Cursor, nombre: str) -> int:
    """Devuelve el id del nodo; si todavía no existe, lo inserta."""
    cursor.execute(BUSCAR_NODO, (nombre,))
    fila = cursor.fetchone()
    if fila is not None:
        return fila[0]
    cursor.execute(INSERTAR_NODO, (nombre,))
    cursor.execute(BUSCAR_NODO, (nombre,))
    return cursor.fetchone()[0]


def registrar_conexion(
    origen: str,
    destino: str,
    peso: float,
    ruta: Path = RUTA_DB,
) -> tuple[str, str, float]:
    """Valida y guarda una conexión; devuelve los datos ya limpios.

    Los nodos que no existen se crean en la misma transacción: si algo
    falla, no queda ningún cambio a medias.
    Lanza ValueError (datos inválidos), ErrorIntegridad (conexión
    repetida o restricción violada) o ErrorBaseDatos (fallo de SQLite).
    """
    origen = limpiar_nombre(origen)
    destino = limpiar_nombre(destino)
    if origen == destino:
        raise ValueError("El destino debe ser distinto al origen.")
    peso = validar_peso(peso)

    try:
        # 'with conexion' confirma (commit) o deshace (rollback) todo junto
        with _abrir(ruta) as conexion, conexion:
            cursor = conexion.cursor()
            id_origen = _id_nodo(cursor, origen)
            id_destino = _id_nodo(cursor, destino)
            cursor.execute(INSERTAR_CONEXION, (id_origen, id_destino, peso))
    except sqlite3.IntegrityError as error:
        if "UNIQUE" in str(error):
            raise ErrorIntegridad(
                f"La conexión {origen} ↔ {destino} ya existe."
            ) from error
        raise ErrorIntegridad(
            f"Los datos no cumplen las reglas de la base de datos: {error}"
        ) from error
    except sqlite3.OperationalError as error:
        raise ErrorBaseDatos(
            f"No se pudo escribir en '{ruta.name}': {error}"
        ) from error
    except sqlite3.DatabaseError as error:
        raise ErrorBaseDatos(
            f"'{ruta.name}' no es una base de datos válida: {error}"
        ) from error

    return origen, destino, peso


def cargar_datos(ruta: Path = RUTA_DB) -> DatosRed:
    """Consulta la base con JOIN y arma el grafo y las tablas de pandas.

    Lanza ErrorBaseDatos si no se puede leer la base y ValueError si
    algún peso guardado no es un número válido.
    """
    try:
        with _abrir(ruta) as conexion:
            filas_conexiones = conexion.execute(CONSULTA_CONEXIONES).fetchall()
            filas_nodos = conexion.execute(CONSULTA_NODOS).fetchall()
    except sqlite3.OperationalError as error:
        raise ErrorBaseDatos(
            f"No se pudo leer '{ruta.name}': {error}"
        ) from error
    except sqlite3.DatabaseError as error:
        raise ErrorBaseDatos(
            f"'{ruta.name}' no es una base de datos válida: {error}"
        ) from error

    # Reconstruir el grafo en memoria con los nombres que trajo el JOIN
    grafo = Grafo()
    for _id_nodo_fila, nombre, _total in filas_nodos:
        grafo.agregar_nodo(nombre)
    for _id_conexion, origen, destino, peso in filas_conexiones:
        grafo.agregar_arista(origen, destino, float(peso))

    conexiones = pd.DataFrame(
        filas_conexiones, columns=["ID", "Origen", "Destino", "Peso"]
    )
    nodos = pd.DataFrame(filas_nodos, columns=["ID", "Nodo", "Conexiones"])
    return DatosRed(grafo=grafo, conexiones=conexiones, nodos=nodos)
