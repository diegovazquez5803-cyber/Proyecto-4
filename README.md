# Ruta más corta con Dijkstra, Streamlit y SQLite

Proyecto 4 de Programación III: Persistencia Relacional con SQLite y Buenas Prácticas.

## ¿Qué es el programa?

El objetivo es calcular de manera rápida el camino con menor peso entre dos nodos. Aquí puedes calcular las rutas, agregar conexiones y ver la red en tablas. A diferencia del Proyecto 3, este guarda los datos en una base de datos en lugar de un CSV.

## ¿Cómo funciona?

- Se abrirá una página que lee los datos de "nodos.db" una sola vez y los guarda en memoria.
- Después de agregar una conexión, esta se guardará en la base de datos y se volverá a cargar la memoria.
- Al calcular una ruta, Dijkstra trabaja con el grafo que está en memoria.
- La base de datos "nodos.db" contiene únicamente dos tablas: nodos (cada nombre una sola vez) y conexiones (usa los id de los nodos).

## Estructura

```
proyecto_grafos/
├── .streamlit/config.toml   # Tema oscuro de la interfaz
├── app.py                   # Interfaz en Streamlit (sin acceso directo a la BD)
├── db_handler.py            # sqlite3, pandas, esquema de tablas y consultas JOIN
├── grafos.py                # Clases Nodo y Grafo, algoritmo de Dijkstra
├── nodos.db                 # Base de datos SQLite con datos de prueba
├── fondo.jpg                # Imagen de fondo
├── requirements.txt         # Librerías y versiones
└── README.md
```

## Base de datos

| Tabla | Columnas | Restricciones |
|---|---|---|
| `nodos` | `id_nodo`, `nombre` | `PRIMARY KEY`, `NOT NULL`, `UNIQUE`, nombre no vacío |
| `conexiones` | `id_conexion`, `id_origen`, `id_destino`, `peso` | `PRIMARY KEY`, `FOREIGN KEY` hacia `nodos`, `NOT NULL`, `CHECK (peso > 0)`, origen ≠ destino, sin conexiones repetidas |

## Herramientas

- Python 3.14.3
- Streamlit y pandas (versiones en `requirements.txt`)
- SQLite con el módulo `sqlite3` de Python
- DBeaver para revisar las tablas, las llaves foráneas y los registros
- flake8 para revisar el estilo PEP 8

## Cómo ejecutarlo

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Conclusión de la materia

A pesar de que empecé la materia confiado y algo aburrido porque, personalmente, ya conocía muchos de los temas que estuvimos viendo, las últimas semanas se me hicieron algo complicadas porque fueron muchas cosas nuevas que tuve que aprender de un momento a otro.

Lo que más me gustó fue cuando implementamos bases de datos, ya que se juntaron varias cosas que aprendí en la clase de Bases de Datos y fue genial ver cómo se podían juntar ambas cosas en este último proyecto. Hasta cierto punto, lo que no me gustó y podría mejorar fue la gran dependencia que tuve de la IA para crear y entender las últimas partes.

Cosas que si aprendí fue streamlite y me familiaricé aun más con lo que es el algoritmo Dijkstra, SQLite y los nodos.