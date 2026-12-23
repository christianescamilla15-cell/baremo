"""Puntuación de Baremo: cumplimiento × cobertura = demostrado.

La unidad de la cuenta es la CASILLA: un control sobre un repositorio. De cada casilla se sabe
qué parte se alcanzó a ver y qué parte, además de verse, cumple. La segunda nunca supera a la
primera.

  cobertura    = Σ(peso · vista)    / Σ(peso)     de lo declarado, cuánto se miró
  demostrado   = Σ(peso · conforme) / Σ(peso)     de lo declarado, cuánto se probó que cumple
  cumplimiento = demostrado / cobertura           de lo que se miró, cuánto cumple

Reglas de diseño, cada una cerrando un defecto medido:

  · PROPORCIONAL — corregir 58 de 59 sujetos debe subir la nota. En un modelo
    "mezcla = 50 puntos" el esfuerzo no se ve y se desincentiva terminar.
  · LO NO MEDIBLE NO PROMEDIA — nunca cuenta como aprobado ni como reprobado:
    baja la COBERTURA.
  · UNA CASILLA PESA LO MISMO CON 1 SUB-CHECK QUE CON 100 — si no, un control con muchos
    renglones diluye a los demás y un repositorio entero sin mirar cuesta casi nada.
  · SIN COBERTURA NO SE PUBLICA — bajo el umbral, el cumplimiento se retiene.
  · LA COMPUERTA MIRA LO DEMOSTRADO — arriba del umbral queda un margen en el que tapar lo que
    reprueba todavía sube el cumplimiento. Lo demostrado no sube: es lo que se compara con el
    mínimo. Un número que mejora al mirar menos no mide madurez.
  · LAS SUPRESIONES SE VEN — una excepción declarada y vigente no reprueba, pero
    aparece en el reporte y expira. Una supresión vencida vuelve a contar.

La aritmética es exacta (fracciones): un 80 % justo llega a un umbral de 0.80 y un 79.99 % no.
"""
from __future__ import annotations

from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, field
from fractions import Fraction

from baremo.model import Alcance, ResultadoCheck, ResultadoSubcheck, Veredicto

UMBRAL_COBERTURA_POR_DEFECTO = 0.80

_CONFORMES = (Veredicto.CUMPLE, Veredicto.SUPRIMIDO)


def _exacto(valor: float) -> Fraction:
    """El decimal tal como se escribió: 0.8 es 4/5, no el doble más cercano."""
    return Fraction(str(valor))


def porcentaje(valor: float | Fraction) -> str:
    """Porcentaje con un decimal, redondeado HACIA ABAJO: un 99.96 % nunca se lee como 100 %."""
    decimas = int(Fraction(valor) * 1000 + Fraction(1, 10**9))   # absorbe el ruido del doble
    entero, decima = divmod(decimas, 10)
    return f"{entero}.{decima}%" if decima else f"{entero}%"


@dataclass(frozen=True)
class Casilla:
    """Un control sobre un repositorio. `total` 0: se declaró y nadie lo miró."""
    repositorio: str
    conformes: int = 0
    medibles: int = 0
    total: int = 0

    @property
    def vista(self) -> Fraction:
        return Fraction(self.medibles, self.total) if self.total else Fraction(0)

    @property
    def conforme(self) -> Fraction:
        return Fraction(self.conformes, self.total) if self.total else Fraction(0)


def _vista(casilla: Casilla) -> Fraction:
    return casilla.vista


def _conforme(casilla: Casilla) -> Fraction:
    return casilla.conforme


@dataclass
class NotaCheck:
    id: str
    titulo: str
    eje: str
    peso: float
    aprobados: int
    reprobados: int
    suprimidos: int
    no_medibles: int
    no_aplican: int = 0
    casillas: list[Casilla] = field(default_factory=list)

    @property
    def medibles(self) -> int:
        return self.aprobados + self.reprobados + self.suprimidos

    def _media(self, parte: Callable[[Casilla], Fraction]) -> Fraction | None:
        if not self.casillas:
            return None
        return sum((parte(c) for c in self.casillas), Fraction(0)) / len(self.casillas)

    @property
    def cobertura(self) -> float | None:
        """Qué parte del control se alcanzó a ver. None si no aplica en ningún repositorio."""
        media = self._media(_vista)
        return None if media is None else float(media)

    @property
    def demostrado(self) -> float | None:
        """Qué parte del control se probó que cumple. None si no aplica en ninguno."""
        media = self._media(_conforme)
        return None if media is None else float(media)

    @property
    def cumplimiento(self) -> float | None:
        """De lo que se vio, cuánto cumple. None si nada fue medible."""
        vista, conforme = self._media(_vista), self._media(_conforme)
        if not vista or conforme is None:
            return None
        return float(conforme / vista)


@dataclass
class Nota:
    checks: list[NotaCheck] = field(default_factory=list)
    alcance: Alcance = field(default_factory=Alcance)
    umbral_cobertura: float = UMBRAL_COBERTURA_POR_DEFECTO

    def _peso_total(self) -> Fraction:
        """El peso de TODAS las casillas, también las que nadie miró: el divisor de la nota."""
        return sum((_exacto(c.peso) * len(c.casillas) for c in self.checks), Fraction(0))

    def _ponderar(self, parte: Callable[[Casilla], Fraction]) -> Fraction:
        peso_total = self._peso_total()
        if not peso_total:
            return Fraction(0)          # sin nada que mirar no hay nada visto ni demostrado
        suma = sum((_exacto(c.peso) * parte(k) for c in self.checks for k in c.casillas), Fraction(0))
        return suma / peso_total

    def por_ganar(self, check: NotaCheck, sub: ResultadoSubcheck) -> float:
        """Cuánto subiría lo demostrado si ESE renglón cumpliera. 0 si ya cuenta o no aplica."""
        if sub.veredicto not in (Veredicto.NO_CUMPLE, Veredicto.NO_MEDIBLE):
            return 0.0
        repositorio = repositorio_de(sub.sujeto, self.alcance.medido)
        casilla = next(k for k in check.casillas if k.repositorio == repositorio)
        return float(_exacto(check.peso) / casilla.total / self._peso_total())

    @property
    def cobertura(self) -> float:
        """De lo declarado, cuánto se miró. Lo omitido sin declarar pesa casillas enteras."""
        return float(self._ponderar(_vista))

    @property
    def demostrado(self) -> float:
        """De lo declarado, cuánto se probó que cumple. No puede subir por mirar menos."""
        return float(self._ponderar(_conforme))

    @property
    def cumplimiento(self) -> float | None:
        """De lo que se miró, cuánto cumple. None si no se miró nada."""
        visto = self._ponderar(_vista)
        return float(self._ponderar(_conforme) / visto) if visto else None

    @property
    def publicable(self) -> bool:
        visto = self._ponderar(_vista)
        return visto > 0 and visto >= _exacto(self.umbral_cobertura)

    def alcanza(self, minimo: float) -> bool:
        """¿Pasa la compuerta? Se compara lo DEMOSTRADO, nunca el cumplimiento."""
        return self.publicable and self._ponderar(_conforme) >= _exacto(minimo)

    @property
    def motivo_retencion(self) -> str:
        if self.cumplimiento is None:
            return "Ningún check pudo medirse: no hay cumplimiento que reportar."
        if not self.publicable:
            faltantes = self.alcance.omitido_sin_declarar
            extra = f" Sujetos declarados que no se midieron ni se excluyeron: {', '.join(faltantes)}." if faltantes else ""
            return (
                f"Cobertura {porcentaje(self._ponderar(_vista))} por debajo del umbral "
                f"{porcentaje(_exacto(self.umbral_cobertura))}: el cumplimiento se retiene porque "
                f"el número no sería comparable.{extra}"
            )
        return ""


def repositorio_de(sujeto: str, medidos: Collection[str]) -> str:
    """A qué repositorio pertenece un sujeto con nombre `<repositorio>/<tipo>:<nombre>`."""
    candidatos = [r for r in medidos if sujeto == r or sujeto.startswith(f"{r}/")]
    return max(candidatos, key=len, default=sujeto)


def _casillas(check: ResultadoCheck, alcance: Alcance) -> list[Casilla]:
    """Una casilla por repositorio declarado o medido, aunque el control no haya dicho nada de él.

    Si TODO lo que había que ver en un repositorio se declaró «no aplica», ahí no hay casilla.
    """
    por_repo: dict[str, list[ResultadoSubcheck]] = {
        r: [] for r in (*alcance.medido, *alcance.omitido_sin_declarar)
    }
    for sub in check.subchecks:
        por_repo.setdefault(repositorio_de(sub.sujeto, alcance.medido), []).append(sub)

    casillas: list[Casilla] = []
    for repositorio, subs in por_repo.items():
        aplican = [s for s in subs if s.veredicto is not Veredicto.NO_APLICA]
        if subs and not aplican:
            continue
        casillas.append(Casilla(
            repositorio=repositorio,
            conformes=sum(1 for s in aplican if s.veredicto in _CONFORMES),
            medibles=sum(1 for s in aplican if s.medible),
            total=len(aplican),
        ))
    return casillas


def puntuar_check(check: ResultadoCheck, alcance: Alcance) -> NotaCheck:
    conteo = {v: sum(1 for s in check.subchecks if s.veredicto is v) for v in Veredicto}
    return NotaCheck(
        id=check.id, titulo=check.titulo, eje=check.eje, peso=check.peso,
        aprobados=conteo[Veredicto.CUMPLE],
        reprobados=conteo[Veredicto.NO_CUMPLE],
        suprimidos=conteo[Veredicto.SUPRIMIDO],
        no_medibles=conteo[Veredicto.NO_MEDIBLE],
        no_aplican=conteo[Veredicto.NO_APLICA],
        casillas=_casillas(check, alcance),
    )


def puntuar(checks: Sequence[ResultadoCheck], alcance: Alcance,
            umbral_cobertura: float = UMBRAL_COBERTURA_POR_DEFECTO) -> Nota:
    return Nota(
        checks=[puntuar_check(ch, alcance) for ch in checks],
        alcance=alcance,
        umbral_cobertura=umbral_cobertura,
    )
