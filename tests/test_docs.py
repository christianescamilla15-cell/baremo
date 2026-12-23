"""Lo que la documentación enseña a escribir, corre."""
from __future__ import annotations

import re
import runpy
from pathlib import Path

import pytest

from baremo.cli import main
from baremo.model import Veredicto
from baremo.probes import REGISTRO
from conftest import construir, medir
from test_paridad_golden import REPOSITORIO

RAIZ = Path(__file__).resolve().parents[1]
ID = "operacion.licencia-por-paquete"


def test_la_sonda_de_ejemplo_corre_y_respeta_los_tres_caminos(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    guia = (RAIZ / "docs" / "escribir-una-sonda.md").read_text(encoding="utf-8")
    (codigo,) = re.findall(r"```python\n(.*?)```", guia, flags=re.DOTALL)
    monkeypatch.setitem(REGISTRO, ID, None)             # al terminar, el catálogo queda como estaba
    del REGISTRO[ID]
    runpy.run_path(str(construir(tmp_path, {"sonda_de_ejemplo.py": codigo}) / "sonda_de_ejemplo.py"))

    raiz = construir(tmp_path / "demo", {
        "con/pyproject.toml": "x = 1\n", "con/LICENSE": "MIT License\n", "sin/pyproject.toml": "x = 1\n",
    })
    vacio = construir(tmp_path / "vacio", {"a.py": "x = 1\n"})
    assert {s.sujeto: s.veredicto for s in medir(ID, raiz).subchecks} == {
        "demo/paquete:con": Veredicto.CUMPLE, "demo/paquete:sin": Veredicto.NO_CUMPLE,
    }
    for sin_nada in (vacio, tmp_path / "no-existe"):
        assert [s.veredicto for s in medir(ID, sin_nada).subchecks] == [Veredicto.NO_MEDIBLE]


@pytest.mark.parametrize("readme", ["README.md", "README.en.md"])
def test_la_salida_de_ejemplo_de_los_readmes_es_real(
    readme: str, tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    """Regresión: el README enseñaba una salida inventada, con controles que no existían."""
    texto = (RAIZ / readme).read_text(encoding="utf-8")
    (muestra,) = re.findall(r"^```\n(NO CUMPLE .*?)^```$", texto, flags=re.DOTALL | re.MULTILINE)
    main(["evaluar", str(construir(tmp_path / "saldos", REPOSITORIO)), "--minimo", "0.70", "--sin-color"])
    salida = capsys.readouterr().out.splitlines()
    pedidas = [linea for linea in muestra.splitlines() if linea.strip() != "..."]
    assert len(pedidas) > 5
    assert [linea for linea in pedidas if linea not in salida] == []
