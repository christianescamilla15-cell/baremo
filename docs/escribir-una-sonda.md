# Escribir una sonda

Una sonda responde una pregunta sobre un repositorio y entrega la evidencia. Es una clase registrada con
`@registrar("<eje>.<control>")`; su método `evaluar` recibe un `Contexto` y devuelve un renglón por cada cosa
que observó.

`subcheck()` hace cumplir el contrato: un `CUMPLE` o `NO_CUMPLE` sin evidencia, o un `NO_MEDIBLE` sin motivo,
lanzan `ValueError`.

Este ejemplo corre tal como está; `tests/test_docs.py` lo saca de aquí y lo prueba en cada cambio.

```python
"""Sonda de ejemplo: cada paquete distribuible trae su licencia."""
from baremo.model import Evidencia, ResultadoCheck, Veredicto
from baremo.probes import Contexto, Sonda, evidencia_de_ausencia, registrar, subcheck, sujeto_de


@registrar("operacion.licencia-por-paquete")
class SondaLicenciaPorPaquete(Sonda):
    titulo = "Cada paquete distribuible trae su licencia"
    eje = "Operación"
    descripciones = {"LIC_PAQUETE": "El paquete tiene archivo de licencia"}

    def evaluar(self, ctx: Contexto) -> ResultadoCheck:
        if not ctx.repo_legible:
            return self._sin_sujeto(ctx)          # todo NO_MEDIBLE, con su motivo
        paquetes = [m.parent for m in ctx.buscar(["*/pyproject.toml"])]
        if not paquetes:
            # No encontrar nada que revisar NO es cumplir.
            return self._check([subcheck(
                "LIC_PAQUETE", self.descripciones["LIC_PAQUETE"], Veredicto.NO_MEDIBLE,
                sujeto_de(ctx, "paquete", "*"),
                motivo="No hay paquetes distribuibles: no hay nada que afirmar ni que negar.",
            )])
        renglones = []
        for paquete in paquetes:
            licencia = next(iter(sorted(paquete.glob("LICENSE*"))), None)
            sujeto = sujeto_de(ctx, "paquete", ctx.rel(paquete))
            if licencia is None:
                # La evidencia de una AUSENCIA es dónde se buscó.
                renglones.append(subcheck(
                    "LIC_PAQUETE", self.descripciones["LIC_PAQUETE"], Veredicto.NO_CUMPLE, sujeto,
                    [evidencia_de_ausencia(ctx, [f"{ctx.rel(paquete)}/LICENSE*"])],
                ))
                continue
            primera = (ctx.leer(licencia) or "").strip().splitlines()[:1] or ["(vacío)"]
            renglones.append(subcheck(
                "LIC_PAQUETE", self.descripciones["LIC_PAQUETE"], Veredicto.CUMPLE, sujeto,
                [Evidencia(fuente=ctx.rel(licencia), extracto=primera[0])],
            ))
        return self._check(renglones)
```

Un renglón por cosa observada, evidencia en todos los caminos y ningún `CUMPLE` que salga de no haber encontrado
nada. Las sondas incluidas están en [`baremo/probes/`](../baremo/probes/), y el criterio completo para aceptar una
nueva, en [CONTRIBUTING.md](../CONTRIBUTING.md).
