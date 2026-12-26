"""Reglas clave de las cinco sondas de la 0.1.0, que no tenían prueba propia."""
from __future__ import annotations

import pytest

from baremo.model import Veredicto
from conftest import medir


def _sub(check, id_sub: str):
    return next(s for s in check.subchecks if s.id == id_sub)


def test_secretos_se_buscan_por_valor_no_por_nombre(repo) -> None:
    nombres = "EnableSecretRotation: true\nSECRET_NAME=credencial-de-app\napi_key_name: catalogo\n"
    assert _sub(medir("vcs", repo({"config.yml": nombres})), "VCS_SIN_SECRETOS").veredicto is Veredicto.CUMPLE


def test_una_clave_privada_versionada_no_cumple_y_se_redacta(repo) -> None:
    # Se arma en tiempo de ejecución: el literal no debe existir en el árbol de Baremo.
    pem = "-----BEGIN " + "PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0BAQEFAASC\n"
    sub = _sub(medir("vcs", repo({"llave.pem.txt": pem})), "VCS_SIN_SECRETOS")
    assert sub.veredicto is Veredicto.NO_CUMPLE
    assert "MIIEvQ" not in " ".join(e.extracto for e in sub.evidencias)


@pytest.mark.parametrize(("linea", "esperado"), [
    # Sólo abre algo en la misma máquina, o ni siquiera es la contraseña:
    ("URL: postgresql://postgres:{c}@localhost:5432/x", Veredicto.CUMPLE),
    ("URL: postgresql://postgres:{c}@[::1]:5432/x", Veredicto.CUMPLE),
    ("Host=127.0.0.1;Port=5432;Password={c};Database=x", Veredicto.CUMPLE),
    ("Host=bd.interna;Password=$CLAVE_BD;Database=x", Veredicto.CUMPLE),
    ("url = f'postgresql://{usuario}:{clave}@{servidor}/x'", Veredicto.CUMPLE),
    ("url=postgresql://app:$CLAVE_BD@bd.interna/x", Veredicto.CUMPLE),
    # Control negativo: la misma cadena con la contraseña escrita y hacia otro servidor.
    ("URL: postgresql://postgres:{c}@bd.interna:5432/x", Veredicto.NO_CUMPLE),
    ("URL: postgresql://postgres:{c}@localhost.empresa.mx/x", Veredicto.NO_CUMPLE),
    ("Host=bd.interna;Port=5432;Password={c};Database=x", Veredicto.NO_CUMPLE),
])
def test_una_contrasena_local_o_una_variable_no_es_una_credencial_filtrada(
    repo, linea: str, esperado: Veredicto,
) -> None:
    raiz = repo({"config.yml": linea.replace("{c}", "clave" + "-larga-1") + "\n"})
    assert _sub(medir("vcs", raiz), "VCS_SIN_SECRETOS").veredicto is esperado


@pytest.mark.parametrize("sonda", ["documentacion", "documentacion.readme-estandar"])
def test_con_traducciones_se_mide_el_readme_principal(repo, sonda: str) -> None:
    """`README.en.md` va antes en orden alfabético; quien llega al repositorio ve `README.md`."""
    raiz = repo({"README.en.md": "# Short\n", "README.es.md": "# Corto\n",
                 "README.md": "# Servicio\n\n## Cómo ejecutar\n```bash\npip install -e .\n```\n"})
    sub = _sub(medir(sonda, raiz), "DOC_ARRANQUE" if sonda == "documentacion" else "README_EJECUTAR")
    assert sub.veredicto is Veredicto.CUMPLE
    assert sub.evidencias[0].fuente == "README.md"


def test_sin_dockerfile_el_usuario_de_la_imagen_es_no_medible(repo) -> None:
    sub = _sub(medir("entrega", repo({"src/app.py": "x = 1\n"})), "ENT_IMAGEN_NO_ROOT")
    assert sub.veredicto is Veredicto.NO_MEDIBLE


def test_imagen_que_corre_como_root_no_cumple_y_con_usuario_cumple(repo) -> None:
    root = medir("entrega", repo({"Dockerfile": "FROM python:3.12-slim\nUSER root\n"}))
    assert _sub(root, "ENT_IMAGEN_NO_ROOT").veredicto is Veredicto.NO_CUMPLE
    app = medir("entrega", repo({"Dockerfile": "FROM python:3.12-slim\nUSER app\n"}))
    assert _sub(app, "ENT_IMAGEN_NO_ROOT").veredicto is Veredicto.CUMPLE


def test_sin_pipeline_los_checks_que_dependen_de_el_son_no_medibles(repo) -> None:
    check = medir("ci", repo({"README.md": "# x\n"}))
    assert _sub(check, "CI_EXISTE_PIPELINE").veredicto is Veredicto.NO_CUMPLE
    assert {s.veredicto for s in check.subchecks if s.id != "CI_EXISTE_PIPELINE"} == {Veredicto.NO_MEDIBLE}


def test_accion_anclada_a_rama_movil_no_cumple(repo) -> None:
    movil = "jobs:\n  a:\n    steps:\n      - uses: actions/checkout@main\n      - run: pytest\n"
    assert _sub(medir("ci", repo({".github/workflows/ci.yml": movil})), "CI_ACCIONES_ANCLADAS").veredicto \
        is Veredicto.NO_CUMPLE
    anclada = movil.replace("@main", "@v4")
    assert _sub(medir("ci", repo({".github/workflows/ci.yml": anclada})), "CI_ACCIONES_ANCLADAS").veredicto \
        is Veredicto.CUMPLE


_FLUJO = "on: [push]\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n"


@pytest.mark.parametrize("pasos", [
    "      - run: pytest || true\n",
    "      - run: \"npm test || exit 0\"\n",
    "      - run: pytest; true\n",
    "      - run: pytest || echo 'ya lo veremos'\n",
    "      - run: pytest -q\n        continue-on-error: true\n",
    "      - continue-on-error: true\n        run: |\n          pip install -e .\n          pytest -q\n",
])
def test_una_prueba_que_no_puede_fallar_no_cuenta(repo, pasos: str) -> None:
    sub = _sub(medir("ci", repo({".github/workflows/ci.yml": _FLUJO + pasos})), "CI_CORRE_PRUEBAS")
    assert sub.veredicto is Veredicto.NO_CUMPLE
    assert "nadie se entera" in sub.evidencias[0].detalle


def test_un_job_opcional_no_cuenta_y_un_comentario_tampoco(repo) -> None:
    opcional = _FLUJO.replace("    steps:", "    continue-on-error: true\n    steps:") + "      - run: pytest\n"
    assert _sub(medir("ci", repo({".github/workflows/ci.yml": opcional})), "CI_CORRE_PRUEBAS").veredicto \
        is Veredicto.NO_CUMPLE
    comentado = _FLUJO + "      # - run: pytest\n      - run: echo listo\n"
    assert _sub(medir("ci", repo({".github/workflows/ci.yml": comentado})), "CI_CORRE_PRUEBAS").veredicto \
        is Veredicto.NO_CUMPLE


@pytest.mark.parametrize("pasos", [
    "      - run: pytest -q\n",
    "      - run: pytest -q || true\n      - run: pytest -q\n",
    "      - run: pytest || (tail -50 registro.txt; exit 1)\n",
    "      - run: pytest -q\n        continue-on-error: true\n      - run: pytest -q\n",
])
def test_basta_una_corrida_que_si_detenga_el_flujo(repo, pasos: str) -> None:
    assert _sub(medir("ci", repo({".github/workflows/ci.yml": _FLUJO + pasos})), "CI_CORRE_PRUEBAS").veredicto \
        is Veredicto.CUMPLE


def test_el_proceso_de_excepciones_se_reconoce_en_espanol(repo) -> None:
    politica = "# Seguridad\n\nCada excepción lleva fecha de vencimiento y quién la autoriza.\n"
    sub = _sub(medir("seguridad", repo({"SECURITY.md": politica})), "SEC_PROCESO_EXCEPCIONES")
    assert sub.veredicto is Veredicto.CUMPLE


def test_una_politica_dentro_de_las_dependencias_no_cuenta(repo) -> None:
    raiz = repo({"node_modules/paquete/SECURITY.md": "# Security\nwaiver\n", "README.md": "# x\n"})
    assert _sub(medir("seguridad", raiz), "SEC_POLITICA").veredicto is Veredicto.NO_CUMPLE
