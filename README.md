# Assay · `baremo`

[![ci](https://github.com/christianescamilla15-cell/baremo/actions/workflows/ci.yml/badge.svg)](https://github.com/christianescamilla15-cell/baremo/actions/workflows/ci.yml)
[![seguridad](https://github.com/christianescamilla15-cell/baremo/actions/workflows/seguridad.yml/badge.svg)](https://github.com/christianescamilla15-cell/baremo/actions/workflows/seguridad.yml)

**Español** · [English](README.en.md)

**Califica la ingeniería de un repositorio, y la nota no sube por dejar de mirar.**

Un tablero de madurez común promedia lo que alcanzó a medir. Si un control falla y dejas de medirlo, el promedio sube.
Assay divide entre todo lo que se declaró, medido o no: tapar un control nunca sube la nota.

**[Intenta hacerle trampa en tu navegador](https://ch-demo-baremo.vercel.app/?lang=es)**, con el informe real de un
repositorio de ejemplo.

[![Con 11 de 16 controles tapados, el tablero común marca 100 % y aprueba; Assay marca 25 % y retiene la nota](docs/capturas/trampa.png)](https://ch-demo-baremo.vercel.app/?lang=es)

## La cuenta

```
CUMPLIMIENTO              x   COBERTURA            =   DEMOSTRADO
de lo que se midió,           de lo declarado,         de lo declarado, cuánto
cuánto cumple                 cuánto se midió          se probó que cumple
```

Los tres números salen siempre juntos, y el que decide si pasa es el último. Con el repositorio de ejemplo, que necesita
70 %:

| Qué haces | Tablero común | Assay |
|---|---|---|
| Nada | 60.2 %, no pasa | 60.2 % × 92.1 % = **55.5 %**, no pasa |
| Tapar los 11 controles con fallas | **100 %, pasa** | **25 %**, y no publica la nota: sólo midió 25 % |
| Tapar controles de las 65,536 maneras posibles | 9,594 pasan | Ninguna pasa, y ninguna supera 55.5 % |
| Arreglar tres controles | 78.2 %, pasa | 78.2 % × 92.1 % = **72.1 %, pasa** |

Las razones y los casos difíciles están en [el método](docs/metodo.md).

## Cómo ejecutar

Necesita Python 3.12 o superior.

```bash
pip install git+https://github.com/christianescamilla15-cell/baremo
baremo evaluar .
```

Lee los archivos del repositorio y su historia local de git. No usa la red ni ejecuta el código que revisa. El informe
dice qué conviene corregir primero, con el archivo, la línea y lo que decía:

```
NO CUMPLE (15) - que corregir primero. A la izquierda, lo que sumaria a lo DEMOSTRADO
  +6.2%   ANALISIS_VERIFICADO @ saldos/job:.github/workflows/ci.yml#pruebas  [entrega.check-que-analiza]
          Cada escaneo del job verifica que su reporte tenga resultados
          .github/workflows/ci.yml: semgrep scan --config p/default --error (linea 9 - semgrep sin
          verificacion de su reporte: el paso puede terminar en verde sin analizar nada)
  ...
  CUMPLIMIENTO           x  COBERTURA              =  DEMOSTRADO
  60.2%                     92.1%                     55.5%
  Minimo exigido sobre lo demostrado: 70%
```

Para usarlo como compuerta en un pipeline, declara el alcance y el mínimo en un [`baremo.yml`](examples/baremo.yml):

| Sale con | Quiere decir |
|---|---|
| `0` | Midió lo suficiente y lo demostrado llega al mínimo |
| `1` | Midió lo suficiente y lo demostrado no llega |
| `2` | No midió lo suficiente: la nota se retiene |
| `3` | La configuración tiene un error, y dice cuál |
| `64` | El comando está mal escrito |

## Qué revisa

`baremo sondas` los lista y `baremo explicar` detalla cada renglón.

| Control | Qué exige |
|---|---|
| `vcs` | `.gitignore` útil, dueños del código, rama protegida y ninguna credencial escrita |
| `documentacion` | README con contenido, comando de arranque, decisiones y licencia |
| `documentacion.readme-estandar` | Insignias que apuntan a flujos que existen y hacen lo que dicen; secciones con algo comprobable debajo |
| `documentacion.arquitectura-c4` | Un diagrama real por nivel. Una plantilla sin llenar no cuenta |
| `documentacion.adr` | Cada decisión con estado, contexto, decisión y consecuencias |
| `documentacion.licencia` | Licencia reconocible, igual a la que declara el paquete |
| `documentacion.politica-de-seguridad` | Canal privado y plazo de respuesta |
| `api.openapi-documentada` | Cada operación de la API con resumen, respuestas y esquemas |
| `ci` | Un pipeline que corre pruebas, con acciones ancladas a una versión |
| `entrega` | Contenedor, usuario sin privilegios, comprobación de salud e infraestructura como código |
| `entrega.check-que-analiza` | Cada escaneo de seguridad prueba que analizó algo. Un reporte vacío no cuenta |
| `pruebas.e2e-presente` | Pruebas que usan el sistema desde fuera y afirman algo |
| `pruebas.paridad-golden` | Cada resultado de referencia lo compara una prueba |
| `pruebas.regla-por-prueba` | Cada regla de negocio apunta a pruebas que existen y no se saltan |
| `seguridad` | Política, manejo de excepciones, escaneo de dependencias y análisis de código |
| `seguridad.confidencialidad` | Ningún término de una lista de vetados, y nunca imprime cuál encontró |

¿Falta uno que te importa? [Así se escribe](docs/escribir-una-sonda.md).

## Pruebas

| | |
|---|---|
| Reglas | [55 reglas](docs/reglas.md), cada una con su prueba. Assay revisa que no falte ninguna |
| Tapar no sirve | Se prueban todos los informes posibles de un caso chico y las 65,536 maneras de tapar los controles del ejemplo |
| Resultado conocido | Un repositorio de ejemplo con sus 44 renglones revisados a mano. Si se altera un archivo, la prueba lo detecta |
| Sin evidencia no aprueba | Los 16 controles frente a un repositorio vacío y a uno ilegible: ninguno dice que cumple |
| La demo | Su informe y su cuenta se comparan con los del programa en cada cambio |
| Consigo mismo | Cada cambio se evalúa con Assay y se detiene si lo demostrado baja de 90 % |

```bash
pip install -e ".[dev]"
pytest -q
```

En diez repositorios míos publicó nueve notas, de 65 % a 96.6 %, y retuvo una: de ese sólo pudo medir 75.5 %
(23 de diciembre de 2026).

## Lo que no es

- **No es una auditoría.** Mide lo que está en el repositorio, no a las personas ni lo que ya corre en producción.
- **No distingue lo que existe de lo que sirve**, salvo donde puede leerlo. Que haya un escaneo no dice que encuentre algo.
- **Se le puede mentir por escrito.** Una excepción o un «no aplica» con un motivo falso sube la nota; el informe lo
  imprime con su motivo y, en las excepciones, con quién la firmó.
- **No sabe qué te importa más.** De fábrica todos los controles pesan lo mismo; los pesos se declaran en `baremo.yml`.

## Arquitectura

Un programa de línea de comandos en Python, con PyYAML como única dependencia. Los diagramas C4 están en
[docs/arquitectura/README.md](docs/arquitectura/README.md) y las decisiones, en [docs/adr/](docs/adr/). El paquete y el
comando conservan el nombre técnico `baremo`.

## Seguridad

Política y canal privado de reporte en [SECURITY.md](SECURITY.md). Cada cambio pasa por CodeQL, Semgrep, Trivy, gitleaks y
la revisión de confidencialidad. Cómo se publica una versión y cómo se vuelve a la anterior: [RUNBOOK.md](RUNBOOK.md).

## Origen y licencia

Proyecto original, construido de cero: no contiene código, datos ni referencias de ningún cliente. Licencia
[MIT](LICENSE). Para proponer un cambio, [CONTRIBUTING.md](CONTRIBUTING.md).
