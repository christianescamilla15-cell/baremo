# ADR 0005 · La cuenta es por casillas y la compuerta mira lo demostrado

- Estado: aceptada · Fecha: 2026-12-23 · Reemplaza la fórmula de cobertura de la [0002](0002-dos-numeros-y-no-medible.md)

## Contexto
La 0002 prometía que mirar menos nunca sube la nota. Con su fórmula no era cierto. La cobertura contaba
renglones (sub-checks), y un repositorio declarado y sin medir contaba como un solo renglón. Medido con la
0.2.0:

| Lo que se hizo | Lo que decía la 0.2.0 |
|---|---|
| Declarar seis repositorios y medir uno | Cobertura 94.4 %: publica |
| Tapar el control que reprueba, junto a otro con 100 renglones | El cumplimiento sube de 50 % a 100 %, con cobertura 96.2 %: publica |
| Un solo control con 60 renglones imposibles de leer, y los demás bien medidos | Cobertura 23.1 %: retiene una nota legítima |

El tercer caso no era teórico: a un repositorio con 56 reglas que la sonda no sabía leer le daba 46.4 % de
cobertura, aunque de los otros 15 controles se había visto casi todo.

El umbral de cobertura tampoco cerraba los dos primeros. Entre 80 % y 100 % de cobertura queda un margen en el que tapar lo
que reprueba todavía sube el cumplimiento, y el cumplimiento era lo que se comparaba con el mínimo.

## Decisión
- La unidad de la cuenta es la **casilla**: un control en un repositorio. Pesa lo mismo con un renglón que con
  cien, y un repositorio declarado que nadie midió pesa todas sus casillas.
- `cobertura` es la parte vista del tablero, `demostrado` es la parte vista **y** conforme, y `cumplimiento`
  es una entre la otra. Por eso cumplimiento × cobertura = demostrado.
- La compuerta (`minimo`) compara **lo demostrado**. Tapar una casilla sólo puede quitarle, nunca sumarle.
- Lo que no tiene sentido en un repositorio se declara en `alcance.no_aplica` con su motivo y sale de las dos
  cuentas. Sólo cubre lo que no se pudo medir.
- La aritmética usa fracciones exactas y los porcentajes se imprimen redondeados hacia abajo.

## Alternativas consideradas
- **Subir el umbral de cobertura.** Reduce el margen, no lo quita, y castiga a quien tiene un control ilegible.
- **Publicar sólo lo demostrado.** Un 55 % no diría si falta corregir o falta mirar, y son dos trabajos
  distintos. Por eso salen siempre los tres números juntos.
- **Pesar los controles por su número de renglones.** Es lo que había: premia a los controles que imprimen
  mucho.

## Consecuencias
- Las notas de la 0.2.0 y la 0.3.0 no se comparan, y `minimo` cambió de significado: el mismo valor exige más.
- El cumplimiento, visto solo, todavía puede subir al mirar menos: es una proporción sobre lo visto. Ya no
  decide nada por su cuenta.
- La propiedad se prueba de forma exhaustiva en dos tamaños: los 243 informes posibles de dos controles y cinco
  renglones, tapando cada renglón de cada uno (`tests/test_compuerta.py`), y las 65,536 maneras de tapar los 16
  controles del ejemplo de la demo (`tests/test_demo.py`).
