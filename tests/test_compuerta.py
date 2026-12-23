"""Lo que no se puede ganar mirando menos.

La versión 0.2 publicaba dos números y la compuerta miraba el cumplimiento. Tres mediciones
mostraron que todavía se podía mejorar tapando:

  · declarar seis repositorios y mirar uno daba 94 % de cobertura y publicaba;
  · un control con cien renglones diluía a los demás: apagar el que reprobaba subía el
    cumplimiento de 50 % a 100 % con 96 % de cobertura;
  · al revés, un solo control con muchos renglones sin ver hundía a 46 % la cobertura de un
    repositorio del que se había visto casi todo.

Las tres primeras pruebas reproducen esos casos y fallan con aquella aritmética.
"""
from __future__ import annotations

import itertools

import pytest

from baremo.model import Alcance, Evidencia, ResultadoCheck, ResultadoSubcheck, Veredicto
from baremo.scoring import Nota, porcentaje, puntuar, repositorio_de

SI, NO, NM, NA = (Veredicto.CUMPLE, Veredicto.NO_CUMPLE, Veredicto.NO_MEDIBLE, Veredicto.NO_APLICA)


def _control(nombre: str, *veredictos: Veredicto, repo: str = "repo", peso: float = 1.0) -> ResultadoCheck:
    return ResultadoCheck(id=nombre, titulo=nombre, eje="e", peso=peso, subchecks=[
        ResultadoSubcheck(id=f"{nombre}_{i}", descripcion="d", veredicto=v, motivo="m",
                          evidencias=[Evidencia(fuente="x")], sujeto=f"{repo}/renglon:{i}")
        for i, v in enumerate(veredictos)
    ])


def _nota(*controles: ResultadoCheck, declarado: tuple[str, ...] = ("repo",),
          medido: tuple[str, ...] = ("repo",)) -> Nota:
    return puntuar(list(controles), Alcance(declarado=list(declarado), medido=list(medido)))


# --- los tres huecos medidos --------------------------------------------------------------

def test_un_repositorio_sin_mirar_pesa_lo_mismo_que_uno_mirado() -> None:
    """Seis declarados y uno mirado es un sexto, por muchos renglones que tenga el mirado."""
    nota = _nota(_control("A", *[SI] * 84), declarado=("repo", "b", "c", "d", "e", "f"))
    assert nota.cobertura == pytest.approx(1 / 6)
    assert nota.publicable is False
    assert "b, c, d, e, f" in nota.motivo_retencion


def test_un_control_con_cien_renglones_no_diluye_a_los_demas() -> None:
    visto = _nota(_control("GRANDE", *[SI] * 100), _control("CHICO", *[NO] * 4))
    tapado = _nota(_control("GRANDE", *[SI] * 100), _control("CHICO", *[NM] * 4))
    assert visto.cumplimiento == pytest.approx(0.5)
    assert tapado.cumplimiento == pytest.approx(1.0)
    assert tapado.cobertura == pytest.approx(0.5)      # antes: 100 de 104, y publicaba
    assert tapado.publicable is False


def test_muchos_renglones_sin_ver_en_un_control_no_hunden_lo_que_si_se_vio() -> None:
    nota = _nota(*(_control(f"C{i}", SI, SI) for i in range(9)), _control("REGLAS", *[NM] * 60))
    assert nota.cobertura == pytest.approx(0.9)        # antes: 18 de 78, y se retenía
    assert nota.publicable is True


# --- lo demostrado ------------------------------------------------------------------------

def test_tapar_lo_que_reprueba_no_mueve_lo_demostrado_ni_pasa_la_compuerta() -> None:
    """Queda un margen arriba del umbral en el que tapar SÍ sube el cumplimiento. Por eso la
    compuerta no mira el cumplimiento."""
    bien = [_control(f"C{i}", SI) for i in range(9)]
    visto, tapado = _nota(*bien, _control("MAL", NO)), _nota(*bien, _control("MAL", NM))

    assert visto.cumplimiento == pytest.approx(0.9)
    assert tapado.cumplimiento == pytest.approx(1.0)
    assert tapado.publicable is True                   # la cobertura es 90 %: se publica…
    assert tapado.demostrado == visto.demostrado == pytest.approx(0.9)
    assert not visto.alcanza(0.95) and not tapado.alcanza(0.95)      # …y no pasa


def test_lo_demostrado_es_cumplimiento_por_cobertura() -> None:
    nota = _nota(_control("A", SI, SI, NO, NM, peso=2.5), _control("B", SI, NM), _control("C", NO, NO))
    assert nota.cumplimiento is not None
    assert nota.demostrado == pytest.approx(nota.cumplimiento * nota.cobertura)


def test_corregir_un_renglon_suma_exactamente_lo_que_dice_el_informe() -> None:
    controles = [_control("A", SI, NO, NM, peso=2.5), _control("B", NO), _control("C", SI, NA, NM, NO)]
    antes = _nota(*controles)
    por_ganar = {}
    for control, nota_control in zip(controles, antes.checks, strict=True):
        for i, sub in enumerate(control.subchecks):
            por_ganar[control.id, i] = antes.por_ganar(nota_control, sub)
            corregidos = [
                _control(c.id, *(SI if (c is control and j == i) else s.veredicto
                                 for j, s in enumerate(c.subchecks)), peso=c.peso)
                for c in controles
            ]
            if sub.veredicto is not NA:            # declararlo y luego medirlo ya es otra cuenta
                assert _nota(*corregidos).demostrado - antes.demostrado == pytest.approx(por_ganar[control.id, i])
    assert por_ganar["A", 0] == por_ganar["C", 1] == 0          # lo que ya cuenta, o no aplica
    # Lo demostrado y todo lo que falta por ganar completan el tablero.
    assert antes.demostrado + sum(por_ganar.values()) == pytest.approx(1)


def test_dejar_de_mirar_nunca_mejora_nada_de_lo_que_se_compara() -> None:
    """Exhaustiva: los 243 informes posibles de dos controles y cinco renglones, apagando
    cada renglón de cada uno."""
    minimos = [i / 20 for i in range(21)]
    casos = 0
    for veredictos in itertools.product((SI, NO, NM), repeat=5):
        antes = _nota(_control("A", *veredictos[:2], peso=2.5), _control("B", *veredictos[2:]))
        for i, quitado in enumerate(veredictos):
            if quitado is NM:
                continue
            tapados = [NM if j == i else v for j, v in enumerate(veredictos)]
            despues = _nota(_control("A", *tapados[:2], peso=2.5), _control("B", *tapados[2:]))
            casos += 1
            assert despues.cobertura < antes.cobertura
            assert despues.demostrado <= antes.demostrado
            assert not any(despues.alcanza(m) and not antes.alcanza(m) for m in minimos)
            if quitado is SI and despues.cumplimiento is not None:
                assert antes.cumplimiento is not None
                assert despues.cumplimiento <= antes.cumplimiento + 1e-12
    assert casos == 810                                # el control negativo: sí se recorrió


def test_dejar_un_repositorio_declarado_sin_mirar_nunca_mejora_nada() -> None:
    for a, b in itertools.product(itertools.product((SI, NO, NM), repeat=2), repeat=2):
        completo = ResultadoCheck(id="A", titulo="A", eje="e", subchecks=[
            *_control("A", *a, repo="uno").subchecks, *_control("A", *b, repo="dos").subchecks])
        antes = _nota(completo, declarado=("uno", "dos"), medido=("uno", "dos"))
        despues = _nota(_control("A", *a, repo="uno"), declarado=("uno", "dos"), medido=("uno",))
        assert despues.cobertura <= antes.cobertura
        assert despues.demostrado <= antes.demostrado


# --- casillas -----------------------------------------------------------------------------

def test_un_control_que_no_dijo_nada_de_un_repositorio_cuenta_como_no_visto() -> None:
    nota = _nota(_control("A", SI, repo="uno"), declarado=("uno", "dos"), medido=("uno", "dos"))
    assert nota.cobertura == pytest.approx(0.5)


def test_lo_que_no_aplica_sale_de_las_dos_cuentas() -> None:
    nota = _nota(_control("A", SI, NO), _control("API", NA), _control("B", SI, NA))
    assert nota.cobertura == pytest.approx(1.0)
    assert nota.demostrado == pytest.approx(0.75)      # A 1/2 y B 1/1; API no tiene casilla
    assert nota.checks[1].cobertura is None
    assert nota.checks[1].no_aplican == 1


@pytest.mark.parametrize(("sujeto", "esperado"), [
    ("api", "api"),
    ("api/operacion:GET /x", "api"),
    ("org/api/regla:R1", "org/api"),                   # gana el nombre más largo
    ("api-web/regla:R1", "api-web/regla:R1"),          # no es «api»: no se le carga
])
def test_a_que_repositorio_pertenece_un_sujeto(sujeto: str, esperado: str) -> None:
    assert repositorio_de(sujeto, ["org", "api", "org/api"]) == esperado


# --- exactitud ----------------------------------------------------------------------------

def test_el_umbral_se_compara_con_aritmetica_exacta() -> None:
    """1 + 1 + 2/5 entre 3 es 80 % justo; con dobles da 0.7999999999999999 y se retenía."""
    assert (1 + 1 + 0.4) / 3 < 0.8
    justo = _nota(_control("A", SI), _control("B", SI), _control("C", SI, SI, NM, NM, NM))
    assert justo.publicable is True
    casi = _nota(_control("A", *[SI] * 7999, *[NM] * 2001))
    assert casi.publicable is False
    assert "79.9%" in casi.motivo_retencion            # no «80 % por debajo de 80 %»


@pytest.mark.parametrize(("valor", "texto"), [
    (1.0, "100%"), (0.9996, "99.9%"), (0.7, "70%"), (0.29, "29%"), (1 / 3, "33.3%"), (0.0, "0%"),
])
def test_un_porcentaje_nunca_se_redondea_hacia_arriba(valor: float, texto: str) -> None:
    assert porcentaje(valor) == texto
