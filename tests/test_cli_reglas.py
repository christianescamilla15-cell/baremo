"""Reglas de la CLI: códigos de salida 1, 3 y 64, y las dos excepciones que se pueden declarar.

Son simétricas: una supresión sólo cubre un NO_CUMPLE y un «no aplica» sólo cubre un NO_MEDIBLE.
Ninguna de las dos sirve para tapar lo que le toca a la otra."""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

import pytest

from baremo.cli import (
    SALIDA_BAJO_MINIMO,
    SALIDA_ERROR,
    SALIDA_USO,
    ErrorDeOperacion,
    aplicar_no_aplica,
    aplicar_supresiones,
    cargar_supresiones,
    main,
)
from baremo.model import Evidencia, ResultadoCheck, ResultadoSubcheck, Supresion, Veredicto

HOY = date(2026, 11, 19)


@pytest.fixture
def sujeto(repo) -> Path:
    return repo({"README.md": "# Demo\n", "src/app.py": "x = 1\n"})


def _check(*veredictos: Veredicto) -> ResultadoCheck:
    subs = [ResultadoSubcheck(id="SEC_POLITICA", descripcion="d", veredicto=v,
                              evidencias=[Evidencia(fuente="x")], motivo="m", sujeto=f"s{i}")
            for i, v in enumerate(veredictos)]
    return ResultadoCheck(id="seguridad", titulo="t", eje="e", subchecks=subs)


def _supresion(vence: date, sujeto: str = "*", autoriza: str = "Ana Pérez") -> Supresion:
    return Supresion(subcheck_id="SEC_POLITICA", sujeto=sujeto, justificacion="porque sí, por escrito",
                     vence=vence, autorizada_por=autoriza)


def test_salida_1_cuando_lo_demostrado_queda_bajo_el_minimo(sujeto: Path, tmp_path: Path) -> None:
    codigo = main(["evaluar", str(sujeto), "--umbral-cobertura", "0", "--minimo", "1.0",
                   "--formato", "json", "--salida", str(tmp_path / "i.json")])
    assert codigo == SALIDA_BAJO_MINIMO


def test_salida_3_cuando_el_excluido_no_trae_motivo(sujeto: Path, tmp_path: Path) -> None:
    config = tmp_path / "baremo.yml"
    config.write_text("alcance:\n  excluido: [servicio-b]\n", encoding="utf-8")
    assert main(["evaluar", str(sujeto), "--config", str(config)]) == SALIDA_ERROR


def test_salida_3_cuando_el_sujeto_no_existe(tmp_path: Path) -> None:
    assert main(["evaluar", str(tmp_path / "no-existe")]) == SALIDA_ERROR


def test_salida_64_ante_un_uso_incorrecto() -> None:
    with pytest.raises(SystemExit) as salida:
        main(["evaluar", "--opcion-que-no-existe"])
    assert salida.value.code == SALIDA_USO


def test_supresion_vigente_convierte_no_cumple_en_suprimido_y_se_lista() -> None:
    check = _check(Veredicto.NO_CUMPLE)
    aplicadas, vencidas, _ = aplicar_supresiones([check], [_supresion(date(2026, 12, 31))], HOY)
    assert check.subchecks[0].veredicto is Veredicto.SUPRIMIDO
    assert len(aplicadas) == 1 and not vencidas
    assert "Ana Pérez" in check.subchecks[0].motivo


def test_supresion_vencida_no_aplica_y_vuelve_a_contar() -> None:
    check = _check(Veredicto.NO_CUMPLE)
    aplicadas, vencidas, _ = aplicar_supresiones([check], [_supresion(date(2026, 1, 31))], HOY)
    assert check.subchecks[0].veredicto is Veredicto.NO_CUMPLE
    assert not aplicadas and len(vencidas) == 1


def test_una_supresion_que_vence_hoy_todavia_aplica_y_manana_ya_no() -> None:
    for dia, esperado in ((HOY, Veredicto.SUPRIMIDO), (HOY + timedelta(days=1), Veredicto.NO_CUMPLE)):
        check = _check(Veredicto.NO_CUMPLE)
        aplicar_supresiones([check], [_supresion(HOY)], dia)
        assert check.subchecks[0].veredicto is esperado


def test_una_supresion_sin_sujeto_aplica_a_todos_y_con_sujeto_solo_al_suyo() -> None:
    vence = date(2026, 12, 31)
    todos, uno = (_check(Veredicto.NO_CUMPLE, Veredicto.NO_CUMPLE) for _ in range(2))
    aplicar_supresiones([todos], [_supresion(vence, sujeto="")], HOY)
    aplicar_supresiones([uno], [_supresion(vence, sujeto="s1")], HOY)
    assert [s.veredicto for s in todos.subchecks] == [Veredicto.SUPRIMIDO] * 2
    assert [s.veredicto for s in uno.subchecks] == [Veredicto.NO_CUMPLE, Veredicto.SUPRIMIDO]


def test_la_supresion_que_nombra_al_sujeto_gana_a_la_general() -> None:
    """Sin importar el orden del archivo: responde quien firmó por ese caso."""
    vence = date(2026, 12, 31)
    check = _check(Veredicto.NO_CUMPLE)
    aplicadas, _, sin_efecto = aplicar_supresiones(
        [check], [_supresion(vence), _supresion(vence, sujeto="s0", autoriza="Luis Mora")], HOY)
    assert [s.autorizada_por for s in aplicadas] == ["Luis Mora"]
    assert [s.autorizada_por for s in sin_efecto] == ["Ana Pérez"]      # y la otra no se calla


def test_suprimir_lo_que_cumple_no_cambia_nada_y_se_avisa() -> None:
    check = _check(Veredicto.CUMPLE)
    aplicadas, _, sin_efecto = aplicar_supresiones([check], [_supresion(date(2026, 12, 31))], HOY)
    assert check.subchecks[0].veredicto is Veredicto.CUMPLE
    assert not aplicadas and len(sin_efecto) == 1


def test_una_supresion_nunca_tapa_un_no_medible() -> None:
    check = _check(Veredicto.NO_MEDIBLE)
    aplicadas, _, sin_efecto = aplicar_supresiones([check], [_supresion(date(2026, 12, 31))], HOY)
    assert check.subchecks[0].veredicto is Veredicto.NO_MEDIBLE
    assert not aplicadas and len(sin_efecto) == 1


@pytest.mark.parametrize("cuerpo", [
    "supresiones:\n  - subcheck: X\n    vence: 2026-12-31\n    autorizada_por: Ana\n",
    "supresiones:\n  - subcheck: X\n    vence: 2026-12-31\n    justificacion: motivo\n",
    "supresiones:\n  - subcheck: X\n    justificacion: motivo\n    autorizada_por: Ana\n",
    "supresiones:\n  - {subcheck: X, justificacion: '', vence: 2026-12-31, autorizada_por: Ana}\n",
    "supresiones:\n  - {subcheck: X, justificacion: m, vence: cuando se pueda, autorizada_por: Ana}\n",
    "supresiones:\n  - {subcheck: X, justificacion: m, vense: 2026-12-31, autorizada_por: Ana}\n",
    "supresiones: {subcheck: X}\n",
])
def test_una_supresion_sin_justificacion_autor_o_vencimiento_se_rechaza(tmp_path: Path, cuerpo: str) -> None:
    archivo = tmp_path / "supresiones.yml"
    archivo.write_text(cuerpo, encoding="utf-8")
    with pytest.raises(ErrorDeOperacion):
        cargar_supresiones(archivo)


def test_un_vencimiento_con_hora_se_lee_como_fecha(tmp_path: Path) -> None:
    archivo = tmp_path / "supresiones.yml"
    archivo.write_text("supresiones:\n  - {subcheck: X, justificacion: m, vence: 2026-12-31 00:00:00, "
                       "autorizada_por: Ana}\n", encoding="utf-8")
    assert cargar_supresiones(archivo)[0].vence == date(2026, 12, 31)


# --- «no aplica» --------------------------------------------------------------------------

@pytest.mark.parametrize("declarado", ["seguridad", "SEC_POLITICA"])
def test_no_aplica_cubre_un_no_medible_por_control_o_por_sub_check(declarado: str) -> None:
    check = _check(Veredicto.NO_MEDIBLE)
    aplicar_no_aplica([check], {declarado: "es una biblioteca"})
    assert check.subchecks[0].veredicto is Veredicto.NO_APLICA
    assert "es una biblioteca" in check.subchecks[0].motivo
    assert "la sonda dijo: m" in check.subchecks[0].motivo              # el motivo original sigue


@pytest.mark.parametrize("veredicto", [Veredicto.NO_CUMPLE, Veredicto.CUMPLE])
def test_no_aplica_nunca_tapa_lo_que_si_se_pudo_medir(veredicto: Veredicto) -> None:
    check = _check(veredicto)
    aplicar_no_aplica([check], {"seguridad": "no va con nosotros"})
    assert check.subchecks[0].veredicto is veredicto


def test_no_aplica_no_cubre_una_sonda_que_se_cayo() -> None:
    check = _check(Veredicto.NO_MEDIBLE)
    check.subchecks[0].id = "seguridad.ejecucion"
    aplicar_no_aplica([check], {"seguridad": "no va con nosotros"})
    assert check.subchecks[0].veredicto is Veredicto.NO_MEDIBLE


def test_un_no_aplica_desmentido_por_la_evidencia_se_dice_y_cuenta(
    repo, tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    """Se declara que no hay API, pero el código expone una ruta sin documentar."""
    raiz = repo({"app.py": "from fastapi import FastAPI\napp = FastAPI()\n\n@app.get('/saldo')\n"
                           "def saldo():\n    return 1\n"})
    config, destino = tmp_path / "baremo.yml", tmp_path / "i.json"
    config.write_text("alcance:\n  no_aplica:\n    api.openapi-documentada: no hay API\n", encoding="utf-8")
    main(["evaluar", str(raiz), "--config", str(config), "--formato", "json", "--salida", str(destino)])
    informe = json.loads(destino.read_text(encoding="utf-8"))
    api = next(c for c in informe["checks"] if c["id"] == "api.openapi-documentada")
    assert [s["veredicto"] for s in api["subchecks"]] == ["NO_CUMPLE"]
    assert [d["declarado"] for d in informe["alcance"]["no_aplica_desmentido"]] == ["api.openapi-documentada"]

    main(["evaluar", str(raiz), "--config", str(config), "--sin-color"])
    assert "SI se pudo medir en" in capsys.readouterr().out
