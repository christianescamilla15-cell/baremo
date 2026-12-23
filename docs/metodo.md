# El método

> Un modelo de madurez cuyo número mejora al mirar menos no está midiendo madurez.

## Tres formas de subir la nota sin mejorar nada

Aparecen en casi cualquier tablero de madurez. Ninguna es un error de programación: son decisiones de diseño.

### 1. Todo o nada: corregir 57 de 58 fallas no mueve la nota

Lo habitual es resumir cada control en un solo estado: 100 puntos si todo pasó, 50 si hubo mezcla y 0 si todo
falló. Con un eje de 8 controles, uno de ellos sobre 59 piezas de infraestructura y los otros siete en orden:

| Piezas correctas | Estado del control | Nota del eje |
|---|---|---|
| 1 de 59 | mezcla | **93** |
| 58 de 59 | mezcla | **93** |
| 59 de 59 | pasó | **100** |

Todo el premio está en la última pieza. Quien va en 58 y quien va en 1 se ven iguales.

### 2. El alcance no se declara: mirar menos sube la nota

| Corrida | Piezas que hay | Piezas que miró | Correctas | Nota |
|---|---|---|---|---|
| Enero | 12 | 12 | 8 | **66 %** |
| Febrero | 12 | 6, las sanas | 6 | **100 %** |

Nadie tocó nada entre las dos. También pasa sin mala intención: el programa pagina mal, lee 10 de 48 y dice
100 %.

### 3. Lo que no se pudo medir suma puntos

| Un eje de 5 controles | Nota |
|---|---|
| 3 cumplen y 2 no | **60** |
| 3 cumplen y 2 no se pudieron leer, así que quedan en advertencia | **80** |

Quitar un permiso de lectura vale 20 puntos.

## Qué hace Assay en cada caso

| Problema | Respuesta |
|---|---|
| Todo o nada | Cada control vale por proporción: 58 de 59 es 98.3 % |
| Mirar menos | El alcance se declara en `baremo.yml`. Lo declarado que nadie midió pesa lo mismo que lo medido |
| No se pudo medir | `NO_MEDIBLE`: ni aprueba ni reprueba, baja la cobertura |
| No encontré nada que revisar | Tampoco aprueba. Sin evidencia no hay `CUMPLE` |
| Las excepciones se vuelven permanentes | Cada una lleva motivo, responsable y fecha. Al vencer, vuelve a contar |

## La cuenta

La unidad es la **casilla**: un control en un repositorio. De cada casilla se sabe qué parte se vio y qué parte,
además de verse, cumple.

```
cobertura     =  Σ peso · parte vista           /  Σ peso      de lo declarado, cuánto se miró
demostrado    =  Σ peso · parte que cumple      /  Σ peso      de lo declarado, cuánto se probó que cumple
cumplimiento  =  demostrado / cobertura                        de lo que se miró, cuánto cumple
```

De ahí sale `cumplimiento × cobertura = demostrado`. Los tres números se imprimen juntos porque dicen cosas
distintas: con cumplimiento bajo falta corregir; con cobertura baja falta mirar.

**Por qué tapar no sirve.** Taparle un renglón a una casilla sólo puede quitarle parte vista o parte que cumple.
El denominador es todo lo declarado y no cambia. Lo demostrado, entonces, baja o se queda igual.

**La regla de retención.** Con menos cobertura que el umbral (80 % de fábrica) el cumplimiento no se publica y la
corrida termina con `2`. Un cumplimiento calculado sobre el 40 % de las casillas no se puede poner en la misma
tabla que uno calculado sobre el 95 %.

**La compuerta.** `minimo` se compara con lo demostrado, no con el cumplimiento. Entre el umbral y el 100 % de
cobertura queda un margen en el que tapar lo que falla todavía sube el cumplimiento.

La cuenta usa fracciones exactas, y un porcentaje impreso se redondea hacia abajo: 99.96 % se lee 99.9 %.

## Los cinco veredictos

| Veredicto | Cuándo | En la cuenta |
|---|---|---|
| `CUMPLE` | Hay evidencia de que sí | Se vio y cumple |
| `NO_CUMPLE` | Hay evidencia de que no, o se dice dónde se buscó sin encontrarlo | Se vio y no cumple |
| `SUPRIMIDO` | No cumple, y hay una excepción firmada y vigente | Cumple, y se lista aparte |
| `NO_MEDIBLE` | No se puede afirmar ni una cosa ni la otra | No se vio |
| `NO_APLICA` | No se pudo medir, y se declaró con motivo que aquí no tiene sentido | Sale de la cuenta |

`NO_APLICA` es la única salida que quita casillas, y por eso es la más vigilada. Se declara en `baremo.yml`, el
motivo sale impreso en el informe y nunca cubre un hecho que sí se midió. Si una sonda encuentra evidencia de lo
contrario, el informe lo señala y el control cuenta.

## Lo que ninguna cuenta arregla

- **Se puede mentir en la declaración.** Quien escribe un motivo falso en `no_aplica` o firma una excepción que no
  debía sube su nota. Assay no lo impide: lo deja escrito, con nombre y fecha, en el informe.
- **Que exista no es que sirva.** Un repositorio impecable puede ser de alguien que despliega a mano los viernes.
- **Los pesos son una opinión.** De fábrica todos valen 1. Si para ti un control vale el triple, dilo en
  `baremo.yml` y queda versionado.
- **Dos catálogos distintos no se comparan.** Si cambian las sondas o la cuenta, cambia la nota sin que cambie el
  repositorio. Por eso el informe lleva la versión.
