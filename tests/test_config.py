"""La configuración: lo que está mal escrito se rechaza, lo que está bien se imprime.

Hasta la 0.2 una clave desconocida se ignoraba en silencio: `umbral_covertura: 0.95` corría con
0.80 y nadie se enteraba. El propio `examples/baremo.yml` documentaba opciones que la
herramienta no leía.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from baremo.cli import SALIDA_ERROR, SALIDA_NO_PUBLICABLE, SALIDA_USO, cargar_supresiones, descubrir_sondas, main
from baremo.probes import CONVENCIONES

EJEMPLOS = Path(__file__).resolve().parents[1] / "examples"


@pytest.fixture
def sujeto(repo) -> Path:
    return repo({"README.md": "# Demo\n", "src/app.py": "x = 1\n"})


def _correr(sujeto: Path, tmp_path: Path, cuerpo: str) -> tuple[int, dict]:
    config, destino = tmp_path / "baremo.yml", tmp_path / "informe.json"
    config.write_text(cuerpo, encoding="utf-8")
    codigo = main(["evaluar", str(sujeto), "--config", str(config), "--umbral-cobertura", "0",
                   "--formato", "json", "--salida", str(destino)])
    return codigo, json.loads(destino.read_text(encoding="utf-8")) if destino.exists() else {}


@pytest.mark.parametrize(("cuerpo", "pista"), [
    ("umbral_covertura: 0.95\n", "quiza buscabas 'umbral_cobertura'"),
    ("sondas: {excluir: [ci]}\n", "no conozco la clave 'sondas'"),
    ("version: 2\n", "lee el formato 1"),
    ("umbral_cobertura: 80\n", "80 % se escribe 0.80"),
    ("minimo: alto\n", "debe ser un numero"),
    ("minimo: true\n", "debe ser un numero"),
    ("minimo: .nan\n", "debe ser un numero"),
    ("alcance: {excluidos: {a: b}}\n", "quiza buscabas 'excluido'"),
    ("alcance: {excluido: {servicio-b: }}\n", "falta el motivo de 'servicio-b'"),
    ("alcance: {no_aplica: {api.openapi-documentada: ''}}\n", "falta el motivo"),
    ("alcance: {no_aplica: [api.openapi-documentada]}\n", "nombre -> motivo"),
    ("alcance: {no_aplica: {api.openapi: no hay API}}\n", "quiza buscabas 'api.openapi-documentada'"),
    ("pesos: {seguridat: 2}\n", "quiza buscabas 'seguridad'"),
    ("pesos: {seguridad: 0}\n", "mayor que 0"),
    ("pesos: {seguridad: -1}\n", "mayor que 0"),
    ("pesos: {VCS_CODEOWNERS: 2}\n", "no hay ningun control"),
    ("convenciones: {rama: main}\n", "no conozco la clave 'rama'"),
    ("convenciones: {min_caracteres_readme: mucho}\n", "de tipo int"),
    ("sujetos: [{nombre: a, path: .}]\n", "no conozco la clave 'path'"),
    ("sujetos: demo\n", "debe ser una lista"),
    ("- a\n- b\n", "debe contener un mapa"),
])
def test_una_configuracion_mal_escrita_sale_con_3_y_dice_que_corregir(
    sujeto: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], cuerpo: str, pista: str,
) -> None:
    codigo, informe = _correr(sujeto, tmp_path, cuerpo)
    assert codigo == SALIDA_ERROR
    assert pista in capsys.readouterr().err
    assert informe == {}                               # no se midió ni se escribió nada


@pytest.mark.parametrize("opcion", ["--minimo", "--umbral-cobertura"])
def test_una_proporcion_fuera_de_rango_en_la_linea_de_comandos_es_uso_incorrecto(opcion: str) -> None:
    with pytest.raises(SystemExit) as salida:
        main(["evaluar", ".", opcion, "80"])
    assert salida.value.code == SALIDA_USO


def test_el_informe_imprime_el_peso_que_uso_y_no_el_de_fabrica(sujeto: Path, tmp_path: Path) -> None:
    _, informe = _correr(sujeto, tmp_path, "version: 1\npesos: {seguridad: 3}\n")
    pesos = {s["id"]: s["peso"] for s in informe["manifiesto"]["sondas"]}
    assert pesos["seguridad"] == 3.0 and pesos["ci"] == 1.0
    assert next(c["peso"] for c in informe["checks"] if c["id"] == "seguridad") == 3.0


@pytest.mark.parametrize(("convencion", "sonda", "archivos", "sin", "con"), [
    ("artefactos_gitignore: [target]", "VCS_GITIGNORE", {".gitignore": "target/\n"}, "NO_CUMPLE", "CUMPLE"),
    ("min_caracteres_readme: 3", "DOC_README", {}, "NO_CUMPLE", "CUMPLE"),
    ("mapa_de_reglas: reglas.md", "REGLA_CON_PRUEBA",
     {"reglas.md": "| Regla | Prueba |\n|---|---|\n| R1 | `tests/test_a.py::test_uno` |\n",
      "tests/test_a.py": "def test_uno():\n    assert True\n"}, "NO_MEDIBLE", "CUMPLE"),
])
def test_cada_convencion_cambia_lo_que_mide_su_sonda_y_queda_en_el_manifiesto(
    repo, tmp_path: Path, convencion: str, sonda: str, archivos: dict[str, str], sin: str, con: str,
) -> None:
    raiz = repo({"README.md": "# Demo\n\nUn servicio.\n", **archivos})

    def veredicto(cuerpo: str) -> tuple[str, dict]:
        _, informe = _correr(raiz, tmp_path, cuerpo)
        subs = [s for c in informe["checks"] for s in c["subchecks"] if s["id"] == sonda]
        return subs[0]["veredicto"], informe["manifiesto"]["convenciones"]

    clave = convencion.partition(":")[0]
    assert clave in CONVENCIONES
    assert veredicto("version: 1\n") == (sin, {})
    obtenido, declaradas = veredicto(f"convenciones: {{{convencion}}}\n")
    assert obtenido == con and list(declaradas) == [clave]


# --- los archivos de ejemplo --------------------------------------------------------------

def test_el_ejemplo_corre_tal_cual_y_lo_que_declara_sale_en_el_informe(
    repo, tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    """Se copia al repositorio evaluado, como dice su encabezado, y se corre."""
    raiz = repo({"README.md": "# Demo\n", "src/app.py": "x = 1\n"})
    for nombre in ("baremo.yml", "supresiones.yml"):
        shutil.copy(EJEMPLOS / nombre, raiz / nombre)

    codigo = main(["evaluar", "--config", str(raiz / "baremo.yml"), "--sin-color", "--hoy", "2026-12-23"])
    salida = capsys.readouterr().out
    assert codigo == SALIDA_NO_PUBLICABLE              # declara un repositorio que nadie midió
    for declarado in ("servicio-pagos", "api.openapi-documentada", "artefactos_gitignore",
                      "VIGENTES (1)", "VENCIDAS (1)", "OMITIDO SIN DECLARAR (1): servicio-avisos"):
        assert declarado in salida, declarado


def test_las_supresiones_de_ejemplo_nombran_sub_checks_que_existen() -> None:
    existentes = {c for s in descubrir_sondas() for c in s.objeto.descripciones}
    supresiones = cargar_supresiones(EJEMPLOS / "supresiones.yml")
    assert supresiones and {s.subcheck_id for s in supresiones} <= existentes
