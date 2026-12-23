"""La demo pública no puede contar otra cosa que el programa.

`demo/` es una página estática que deja hacer trampa con el informe de un repositorio de
ejemplo. Aquí se exige que ese informe sea el que imprime la herramienta, que la cuenta de la
página (`demo/nota.mjs`, en JavaScript) sea la de `baremo/scoring.py`, y que la página diga lo
mismo en sus dos idiomas.

Regenerar el informe de la página (sólo tras revisar la diferencia):
BAREMO_REGENERAR_DEMO=1 pytest tests/test_demo.py
"""
from __future__ import annotations

import itertools
import json
import os
import random
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from baremo.cli import main
from baremo.model import Alcance, Evidencia, ResultadoCheck, ResultadoSubcheck, Veredicto
from baremo.scoring import Nota, porcentaje, puntuar
from conftest import construir
from test_paridad_golden import REPOSITORIO

RAIZ = Path(__file__).resolve().parents[1]
DEMO = RAIZ / "demo"
UMBRAL, MINIMO = 0.80, 0.70


def _controles_del_programa(tmp_path: Path) -> list[dict[str, Any]]:
    """El informe de la herramienta, reducido a lo que enseña la página."""
    raiz = construir(tmp_path / "repo-golden", REPOSITORIO)
    destino = tmp_path / "informe.json"
    main(["evaluar", str(raiz), "--formato", "json", "--salida", str(destino), "--hoy", "2026-11-19"])

    def evidencia(sub: dict[str, Any]) -> str:
        if not sub["evidencias"]:
            return sub["motivo"]
        primera = sub["evidencias"][0]
        archivo = [] if primera["fuente"] == "." else [primera["fuente"]]    # «.» = todo el árbol
        return " · ".join([*archivo, primera["extracto"]])

    return [
        {"id": c["id"], "titulo": c["titulo"], "subchecks": [
            {"descripcion": s["descripcion"], "veredicto": s["veredicto"], "evidencia": evidencia(s)}
            for s in c["subchecks"]
        ]}
        for c in json.loads(destino.read_text(encoding="utf-8"))["checks"]
    ]


def _informe_de_la_pagina() -> list[dict[str, Any]]:
    return json.loads((DEMO / "informe.json").read_text(encoding="utf-8"))["controles"]


def test_el_informe_de_la_demo_es_el_que_imprime_la_herramienta(tmp_path: Path) -> None:
    obtenido = _controles_del_programa(tmp_path)
    if os.environ.get("BAREMO_REGENERAR_DEMO"):
        texto = json.dumps({"controles": obtenido}, ensure_ascii=False, indent=1)
        (DEMO / "informe.json").write_text(texto + "\n", encoding="utf-8")
        pytest.fail("demo/informe.json regenerado: revisa el diff y vuelve a correr sin la variable")
    assert _informe_de_la_pagina() == obtenido


# -------------------------------------------------------------- la misma cuenta

def _nota_del_programa(controles: list[dict[str, Any]], caso: tuple[str, ...]) -> Nota:
    forzado = {"tapado": Veredicto.NO_MEDIBLE, "arreglado": Veredicto.CUMPLE}
    checks = [
        ResultadoCheck(id=c["id"], titulo=c["titulo"], eje="x", subchecks=[
            ResultadoSubcheck(
                id=f"S{i}", descripcion="x", sujeto="ejemplo", motivo="tapado",
                veredicto=forzado.get(cambio) or Veredicto(s["veredicto"]),
                evidencias=[Evidencia(fuente="x")],
            )
            for i, s in enumerate(c["subchecks"])
        ])
        for c, cambio in zip(controles, caso, strict=True)
    ]
    return puntuar(checks, Alcance(declarado=["ejemplo"], medido=["ejemplo"]), UMBRAL)


def _casos(cuantos: int) -> list[tuple[str, ...]]:
    """Como está, cada control y cada par tapados o arreglados, todo, y 300 mezclas al azar."""
    base = ("igual",) * cuantos
    casos = [base, ("tapado",) * cuantos, ("arreglado",) * cuantos]
    for tocados in itertools.chain(((i,) for i in range(cuantos)), itertools.combinations(range(cuantos), 2)):
        for cambio in ("tapado", "arreglado"):
            casos.append(tuple(cambio if i in tocados else v for i, v in enumerate(base)))
    azar = random.Random(20261223)
    casos += [tuple(azar.choices(("igual", "tapado", "arreglado"), k=cuantos)) for _ in range(300)]
    return casos


@pytest.fixture(scope="module")
def pagina() -> dict[str, Any]:
    node = shutil.which("node")
    if node is None:
        # En el CI, saltarse esta prueba sería dar por buena una cuenta que nadie comparó.
        assert not os.environ.get("CI"), "el CI necesita node para comparar la cuenta de la demo"
        pytest.skip("sin node no se puede correr la cuenta de la página")
    controles = _informe_de_la_pagina()
    casos = _casos(len(controles))
    entrada = {"controles": controles, "casos": casos, "opciones": {"umbral": 80, "minimo": 70}}
    salida = subprocess.run([node, str(RAIZ / "tests" / "nota_en_node.mjs")], input=json.dumps(entrada),
                            capture_output=True, text=True, timeout=120, check=True)
    return {"informe": controles, "casos": casos, **json.loads(salida.stdout)}


def test_la_cuenta_de_la_pagina_es_la_del_programa(pagina: dict[str, Any]) -> None:
    def leida(valor: float | None) -> str | None:
        return None if valor is None else f"{valor:g}%"

    publicadas = 0
    for caso, nota in zip(pagina["casos"], pagina["notas"], strict=True):
        esperada = _nota_del_programa(pagina["informe"], caso)
        assert {
            "cumplimiento": leida(nota["cumplimiento"]), "cobertura": leida(nota["cobertura"]),
            "demostrado": leida(nota["demostrado"]), "publicable": nota["publicable"], "pasa": nota["pasa"],
        } == {
            "cumplimiento": None if esperada.cumplimiento is None else porcentaje(esperada.cumplimiento),
            "cobertura": porcentaje(esperada.cobertura), "demostrado": porcentaje(esperada.demostrado),
            "publicable": esperada.publicable, "pasa": esperada.alcanza(MINIMO),
        }, caso
        publicadas += nota["publicable"]
    # Los casos cubren los dos lados de la retención y de la compuerta.
    assert 0 < publicadas < len(pagina["casos"])
    assert 0 < sum(n["pasa"] for n in pagina["notas"]) < publicadas


def test_ninguna_manera_de_tapar_controles_sube_lo_demostrado(pagina: dict[str, Any]) -> None:
    """Exhaustiva: las 65,536 maneras, que es lo que la página invita a probar."""
    todas, inicial = pagina["todas"], pagina["notas"][0]
    assert todas["maneras"] == 2 ** len(pagina["informe"]) == 65536
    assert (todas["assay"], todas["mejorAssay"]) == (0, inicial["demostrado"])
    # Control negativo: al tablero común sí se le puede hacer trampa, y hasta el 100 %.
    assert not inicial["pasaElComun"] and todas["comun"] > 0
    assert todas["mejorComun"] == 100


def test_las_cifras_de_los_readmes_son_las_del_programa(pagina: dict[str, Any]) -> None:
    controles, todas = pagina["informe"], pagina["todas"]
    con_fallas = {c["id"] for c in controles if any(s["veredicto"] == "NO_CUMPLE" for s in c["subchecks"])}
    tres = {"pruebas.e2e-presente", "entrega.check-que-analiza", "documentacion.arquitectura-c4"}

    def nota(cambio: str, ids: set[str]) -> Nota:
        return _nota_del_programa(controles, tuple(cambio if c["id"] in ids else "igual" for c in controles))

    notas = [nota("igual", set()), nota("tapado", con_fallas), nota("arreglado", tres)]
    assert [n.alcanza(MINIMO) for n in notas] == [False, False, True]
    cifras = {porcentaje(v) for n in notas for v in (n.cumplimiento, n.cobertura, n.demostrado) if v is not None}
    for archivo, signo in (("README.md", " %"), ("README.en.md", "%")):
        renglones = (RAIZ / archivo).read_text(encoding="utf-8").splitlines()
        tabla = "\n".join(r for r in renglones if r.startswith("|") and "%" in r)
        for cifra in (*cifras, str(len(con_fallas)), f"{todas['maneras']:,}", f"{todas['comun']:,}"):
            assert re.search(rf"(?<![\d.,]){re.escape(cifra.replace('%', signo))}(?![\d.])", tabla), (archivo, cifra)


# ------------------------------------------------------------------ los textos

def test_la_pagina_dice_lo_mismo_en_los_dos_idiomas(pagina: dict[str, Any]) -> None:
    es, en = pagina["textos"]["es"], pagina["textos"]["en"]
    assert es.keys() == en.keys()
    huecos = {i: {k: sorted(re.findall(r"\{\w+\}", t)) for k, t in textos.items()}
              for i, textos in pagina["textos"].items()}
    assert huecos["es"] == huecos["en"]
    assert list(pagina["controles"]) == [c["id"] for c in pagina["informe"]]
    assert all(nombre["es"] and nombre["en"] for nombre in pagina["controles"].values())


def test_cada_texto_que_pide_la_pagina_existe(pagina: dict[str, Any]) -> None:
    pedidos = set(re.findall(r'data-t="(\w+)"', (DEMO / "index.html").read_text(encoding="utf-8")))
    assert pedidos, "la página ya no marca sus textos con data-t"
    assert pedidos <= pagina["textos"]["es"].keys()
