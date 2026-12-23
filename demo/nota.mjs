// La misma cuenta que baremo/scoring.py, con enteros: nada se redondea antes de tiempo.
// tests/test_demo.py corre las dos con los mismos casos y exige el mismo resultado.

const mcd = (a, b) => (b ? mcd(b, a % b) : a);
const mcm = (a, b) => (a / mcd(a, b)) * b;

/** Porcentaje con un decimal, hacia abajo: un 99.96 % nunca se lee como 100 %. */
export const porcentaje = (parte, todo) => (todo ? Math.floor((parte * 1000) / todo) / 10 : null);

/** El área de cada casilla en enteros: todas miden `unidad`, traigan un renglón o cien. */
function medir(casillas) {
  const unidad = casillas.reduce((m, c) => mcm(m, c.total), 1);
  return {
    tablero: unidad * casillas.length,
    areas: casillas.map((c) => [(c.medibles * unidad) / c.total, (c.conformes * unidad) / c.total]),
  };
}

function dictaminar(vista, conforme, tablero, { umbral = 80, minimo = 70 } = {}) {
  const publicable = vista > 0 && vista * 100 >= umbral * tablero;
  return {
    cumplimiento: porcentaje(conforme, vista),     // de lo que se midió, cuánto cumple
    cobertura: porcentaje(vista, tablero),         // de lo declarado, cuánto se midió
    demostrado: porcentaje(conforme, tablero),     // de lo declarado, cuánto se probó que cumple
    publicable,
    pasa: publicable && conforme * 100 >= minimo * tablero,
    // Un tablero común promedia lo que alcanzó a ver: compara el cumplimiento.
    pasaElComun: vista > 0 && conforme * 100 >= minimo * vista,
  };
}

/** Cada casilla es un control: { conformes, medibles, total }. */
export function puntuar(casillas, opciones) {
  const { tablero, areas } = medir(casillas);
  let vista = 0;
  let conforme = 0;
  for (const [v, c] of areas) { vista += v; conforme += c; }
  return dictaminar(vista, conforme, tablero, opciones);
}

export const tapar = (c) => ({ ...c, conformes: 0, medibles: 0 });
export const arreglar = (c) => ({ ...c, conformes: c.total, medibles: c.total });

/** Todas las maneras de dejar de medir controles, y hasta dónde llega cada tablero. */
export function todasLasManeras(casillas, opciones) {
  const { tablero, areas } = medir(casillas);
  const r = { maneras: 2 ** casillas.length, comun: 0, assay: 0, mejorComun: 0, mejorAssay: 0 };
  // Cada manera es un número: si su bit `i` está prendido, el control `i` se dejó de medir.
  for (let manera = 0; manera < r.maneras; manera += 1) {
    let vista = 0;
    let conforme = 0;
    for (let i = 0; i < areas.length; i += 1) {
      if ((manera >> i) & 1) continue;
      vista += areas[i][0];
      conforme += areas[i][1];
    }
    const nota = dictaminar(vista, conforme, tablero, opciones);
    if (nota.pasaElComun) r.comun += 1;
    if (nota.pasa) r.assay += 1;
    r.mejorComun = Math.max(r.mejorComun, nota.cumplimiento ?? 0);
    r.mejorAssay = Math.max(r.mejorAssay, nota.demostrado);
  }
  return r;
}

/** De los veredictos del informe a la casilla de cada control. */
export const casillaDe = (control) => ({
  id: control.id,
  conformes: control.subchecks.filter((s) => s.veredicto === 'CUMPLE').length,
  medibles: control.subchecks.filter((s) => s.veredicto !== 'NO_MEDIBLE').length,
  total: control.subchecks.length,
});
