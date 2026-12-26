# Cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/); versiones
[semánticas](https://semver.org/lang/es/). Las notas de versiones con catálogos distintos **no se
comparan**: cambia el denominador.

## [0.3.1] - 2026-12-26

### Corregido
- **Una prueba que no puede fallar ya no cuenta como prueba.** `CI_CORRE_PRUEBAS` buscaba el nombre del corredor y
  aprobaba `pytest || true`, un paso con `continue-on-error: true` y hasta un comentario. Ahora pide una corrida que
  detenga el flujo, y si no la hay enseña la línea que la calla. Un repositorio que tenía sus pruebas así pierde ese
  control.

## [0.3.0] - 2026-12-23

**Las notas de 0.2.0 y 0.3.0 no se comparan**: cambió la cuenta. El mismo repositorio puede dar otra cobertura y
otra nota sin que nadie lo haya tocado.

### Corregido
- **Se podía subir la nota mirando menos**, que es justo lo que Baremo promete impedir. La cobertura contaba
  renglones: declarar seis repositorios y medir uno daba 94.4 % y publicaba; tapar el control que reprobaba,
  junto a otro con cien renglones, subía el cumplimiento de 50 % a 100 %. Ahora cada control pesa una casilla por
  repositorio y la compuerta mira lo demostrado ([ADR 0005](docs/adr/0005-casillas-y-lo-demostrado.md)).
- Una clave mal escrita en `baremo.yml` se ignoraba en silencio. Ahora sale con 3 y dice qué corregir. Los
  ejemplos de `examples/` enseñaban claves que la herramienta no leía; hoy corren tal como están.
- El manifiesto imprimía los pesos de fábrica aunque el perfil los cambiara.
- `vcs` marcaba como filtrada una contraseña que sólo abre `localhost`, la referencia a una variable
  (`Password=$CLAVE_BD`) y el hueco de un texto por armar (`postgresql://{usuario}:{clave}@…`).
- Con traducciones, las sondas de documentación leían `README.en.md` en lugar de `README.md`.
- `documentacion.readme-estandar` negaba secciones con otro título («Pruébalo», «Cómo está probado»). Lo que
  acredita sigue siendo lo que hay debajo: un comando, un enlace que resuelve.
- El recorrido entraba a entornos virtuales con nombres fuera de lo común y se repetía por cada sonda. Con un solo
  recorrido, un repositorio con un entorno así pasó de 14,486 archivos recorridos a 139.

### Añadido
- `demostrado` = cumplimiento × cobertura, en texto, JSON y HTML.
- La consola dice **qué corregir primero**: cada renglón que no cumple, con su evidencia y lo que sumaría a lo
  demostrado, de mayor a menor. Antes sólo decía cuántos eran. En el JSON, el mismo dato es `por_ganar`.
- `alcance.no_aplica`: lo que no tiene sentido en un repositorio, con su motivo. Nunca cubre un hecho medido.
- `convenciones`: artefactos que debe excluir `.gitignore`, mapa de reglas y longitud mínima del README.
- La demo pública es ahora un juego sobre un informe real: intenta subir la nota sin arreglar nada (`demo/`).
- Guías: [el método](docs/metodo.md) y [escribir una sonda](docs/escribir-una-sonda.md).

### Cambiado
- `minimo` se compara con lo **demostrado**, no con el cumplimiento. El mismo valor exige más que antes.
- El informe JSON pasa a `esquema_version: 2`.
- Los porcentajes se redondean hacia abajo: 99.96 % se lee 99.9 %.

### Eliminado
- `baremo/config.py`, `baremo/manifiesto.py` y `baremo/supresiones.py`: repetían, con otras reglas, lo que la
  línea de comandos hacía por su cuenta, y nadie los usaba.

## [0.2.0] - 2026-11-19

### Añadido
- Once sondas nuevas, cada una con pruebas de sus tres caminos (`CUMPLE`, `NO_CUMPLE`,
  `NO_MEDIBLE`):
  - `documentacion.arquitectura-c4`: un diagrama C4 real por nivel (Mermaid o Structurizr); una
    plantilla sin adaptar no cuenta.
  - `documentacion.adr`: ADR numerados con estado, contexto, decisión y consecuencias.
  - `documentacion.readme-estandar`, `documentacion.licencia`,
    `documentacion.politica-de-seguridad`.
  - `api.openapi-documentada`: un sub-check por operación; `NO_MEDIBLE` si no hay API.
  - `pruebas.e2e-presente`, `pruebas.paridad-golden`, `pruebas.regla-por-prueba`.
  - `seguridad.confidencialidad`: términos vetados sin imprimir nunca el término.
  - `entrega.check-que-analiza`: cada escaneo prueba que analizó algo.
- `sujeto_de()` para nombrar sub-checks por elemento (`<sujeto>/<tipo>:<nombre>`).
- Pruebas del contrato de sondas, de la CLI (salidas 1, 3 y 64; supresiones), de las sondas de la
  0.1.0, E2E de la CLI como proceso y paridad contra un informe golden con control negativo.
- CI (pruebas en Python 3.12 y 3.13, autoevaluación con `baremo.yml`), flujo de seguridad
  (confidencialidad, gitleaks, CodeQL, Semgrep, Trivy, SBOM), Dependabot, CODEOWNERS, ruleset de
  la rama principal, `SECURITY.md`, `RUNBOOK.md`, modelo C4, ADR y `docs/reglas.md`.

### Cambiado
- La tabla «Sondas incluidas» del README describe el catálogo real (antes listaba 21 checks que el
  código no tenía) y el ejemplo de «Escribir tu propia sonda» usa el API real de clases.
- Dos importaciones dinámicas de `cli.py` llevan `nosemgrep` justificado.

### Notas
- El catálogo pasa de 5 a 16 sondas: las notas de 0.1.0 y 0.2.0 no se comparan.

## [0.1.0] - 2026-08-21

### Añadido
- Primera versión: puntuación proporcional, veredicto `NO_MEDIBLE`, dos números (cumplimiento y
  cobertura) con regla de retención, supresiones con vencimiento y cinco sondas (`vcs`,
  `documentacion`, `entrega`, `ci`, `seguridad`).
