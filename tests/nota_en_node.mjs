// Puente de tests/test_demo.py: recibe casos por la entrada estándar y responde lo que
// calcula y dice la página, con los mismos módulos que carga el navegador.
import { readFileSync } from 'node:fs';
import { arreglar, casillaDe, puntuar, tapar, todasLasManeras } from '../demo/nota.mjs';
import { CONTROLES, TEXTOS } from '../demo/textos.mjs';

const { controles, casos, opciones } = JSON.parse(readFileSync(0, 'utf8'));
const casillas = controles.map(casillaDe);
const cambiar = { igual: (c) => c, tapado: tapar, arreglado: arreglar };

process.stdout.write(JSON.stringify({
  notas: casos.map((caso) => puntuar(casillas.map((c, i) => cambiar[caso[i]](c)), opciones)),
  todas: todasLasManeras(casillas, opciones),
  controles: CONTROLES,
  textos: TEXTOS,
}));
