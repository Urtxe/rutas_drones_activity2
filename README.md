# Actividad 2 — Rutas multiobjetivo de drones urbanos

**Autor:** Mikel Urtxegi Garcia  
**Asignatura:** Diseño Avanzado de Algoritmos — UNIPRO  
**Fecha:** 20/11/2026

## Ejecutar con un comando

Requisito previo: **Python 3.10+** y `matplotlib` (`python -m pip install -r requirements.txt`). Desde la carpeta raíz:

```bash
python main.py
```

Este comando genera las cuatro instancias JSON, construye grafos dirigidos, ejecuta **tres enfoques × cuatro tamaños × cinco réplicas**, valida todas las rutas, exporta `results/replicas.csv`, `results/resumen.csv`, 60 archivos JSON de soluciones Pareto y cuatro gráficas PNG. No requiere internet ni datos externos. El resultado varía con el equipo; los números de la memoria reflejan una ejecución concreta documentada.

Para pasar pruebas: `python -m unittest discover -s tests -v`.

Para analizar una instancia JSON externa: `python main.py --instance ruta/a/mi_instancia.json` (con cinco réplicas). Para ensayo rápido, `python main.py --quick`, pero **estos datos no sirven como experimento final**.

## Estructura

- `exact_bb/solver.py`: backtracking + Branch-and-Bound con cota de MST y dominancia triobjetivo, semillas constructivas y límite de nodos. **Solo es exacto cuando `complete=True`.**
- `geo_heuristic/solver.py`: rutas constructivas sobre una red de visibilidad geométrica con pruebas de intersección.
- `metaheuristic/solver.py`: simulated annealing con cinco reinicios, 3 vecindades y archivo Pareto.
- `core/geometry.py`: intersección de segmentos, point-in-polygon y Dijkstra en grafo de visibilidad.
- `core/model.py`: costes de aristas dirigidas, consumo y recarga, evaluación y validación.
- `core/metrics.py`: hipervolumen **3D** exacto de cajas y diversidad normalizada.
- `instances/`: cuatro datasets con `N=10,15,20,25`, cada uno con tres polígonos, cinco recargadores y zonas sensibles.
- `results/`, `figures/`: mediciones y gráficas generadas por `python main.py`.
- `tests/`: validación independiente.

## Definiciones

`hub` es el vértice 0; destinos son 1..N; estaciones son N+1..N+5, visitables varias veces. El circuito Hamiltoniano aplica **solo a las N entregas y el hub**: cada entrega exactamente una vez y retorno al hub. Las estaciones son paradas auxiliares, no entregas. Cada tramo entre entregas puede ir directo o vía una estación de recarga; la carga se repone al salir de una estación. Un camino entre nodos de la red puede rodear los obstáculos usando vértices auxiliares de visibilidad; nunca entra ni toca el interior o borde de los polígonos.

Pesos dirigidos por arco: `(distancia, riesgo, consumo)`. Distancia es la longitud de la ruta de visibilidad más corta; riesgo integra exposición gaussiana a tres zonas sensibles en la misma trayectoria; consumo incorpora anisotropía por viento oeste–este. Se minimizan **tres objetivos** `(distancia, riesgo, recargas)`; en código se usa `risk` como denominación del riesgo. Consumo funciona como **restricción de batería**, no como cuarto objetivo independiente.

La suite incluye una prueba de exhaustividad con **N=3**: cuando el B&B termina, su frente coincide con el enumerado por fuerza bruta. Este resultado de prueba no equivale a haber agotado el árbol de N=10 a 25.

## Qué NO certifica la práctica

- El solver B&B es un algoritmo exacto si termina el árbol entero; con límites por tamaño (`node_limit`) funciona como algoritmo **anytime** y **no demuestra optimalidad global**. Los CSV incluyen `complete` y `nodes` para la auditabilidad.
- La geometría usa la ruta más corta por **distancia** entre cada par de nodos y la misma trayectoria para calcular riesgo: no enumera todos los posibles itinerarios geométricos Pareto.
- La heurística y la metaheurística usan tres políticas constructivas de recarga; no exploran exhaustivamente todas las políticas para una permutación dada.
- Los datos son sintéticos y no son mapas ni riesgos aeronáuticos reales; no deben emplearse para vuelo físico.

## Convenciones estadísticas

Tiempo de solución con `time.perf_counter()` y memoria pico de asignaciones Python con `tracemalloc`. Ambos excluyen preprocesado geométrico común; su duración se informa aparte en CSV. Cinco réplicas, semilla `20261120 + 1000*N + 37*i`, `i=0..4`. Media y desviación típica muestral. La comparación de hipervolumen usa minimización 3D con normalización global común **por instancia** (`mínimo` y `rango` de unión de todas las réplicas y técnicas), punto de referencia `(1.10,1.10,1.10)` y exactitud geométrica de unión de cajas. Diversidad = distancia euclídea normalizada media al vecino más próximo; una frontera de un único punto tiene diversidad 0.

## Repositorio de la actividad y entrega

**Repositorio oficial:** https://github.com/Urtxe/rutas_drones_activity2

**Entrega solicitada por UNIPRO:** subir al aula virtual la memoria PDF (máximo 7 páginas, tipografía de al menos 11 pt) y facilitar el repositorio público con el código, los datasets y el README. El PDF final está disponible además en `docs/memoria_tecnica.pdf` cuando se suba el paquete completo a GitHub. Los archivos de programación y los datos se entregan **en el repositorio**, tal como permite el enunciado; no hace falta anexarlos al PDF ni subir el ZIP al aula virtual, salvo que el profesor lo requiera.

### Dónde encontrar cada requisito

| Elemento | Ruta |
|---|---|
| Memoria técnica | `docs/memoria_tecnica.pdf` |
| Algoritmo Branch-and-Bound | `exact_bb/solver.py` |
| Heurística geométrica | `geo_heuristic/solver.py` |
| Simulated annealing | `metaheuristic/solver.py` |
| Cuatro datasets JSON | `instances/instancia_N{10,15,20,25}.json` |
| Mediciones, medias y desviaciones | `results/replicas.csv`, `results/resumen.csv` |
| Frentes individuales | `results/pareto/` (60 JSON) |
| Gráficas | `figures/` |
| Pruebas de corrección | `tests/test_project.py` |

**Nota de publicación:** Para que GitHub cumpla efectivamente el requisito, deben subirse los archivos y carpetas de esta distribución al repositorio: el enlace por sí solo no contiene los datasets.
