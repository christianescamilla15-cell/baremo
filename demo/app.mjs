import { arreglar, casillaDe, puntuar, tapar, todasLasManeras } from './nota.mjs';
import { CONTROLES, TEXTOS } from './textos.mjs';

const OPCIONES = { umbral: 80, minimo: 70 };
const pedido = new URLSearchParams(location.search).get('lang');
const idioma = pedido in TEXTOS ? pedido : navigator.language.startsWith('es') ? 'es' : 'en';
const T = TEXTOS[idioma];
const $ = (selector) => document.querySelector(selector);
const decir = (clave, datos = {}) => T[clave].replace(/\{(\w+)\}/g, (_, dato) => datos[dato]);
const miles = (n) => n.toLocaleString(idioma === 'es' ? 'es-MX' : 'en-US');
const controles = (n) => `${n} ${n === 1 ? 'control' : idioma === 'es' ? 'controles' : 'controls'}`;
const quieto = matchMedia('(prefers-reduced-motion: reduce)');
const pausa = (ms) => new Promise((listo) => { setTimeout(listo, quieto.matches ? 0 : ms); });

function traducir() {
  document.documentElement.lang = idioma;
  document.title = `Assay · ${T.titulo}`;
  $('meta[name="description"]').content = T.descripcion;
  for (const nodo of document.querySelectorAll('[data-t]')) nodo.textContent = decir(nodo.dataset.t, OPCIONES);
  const otro = idioma === 'es' ? 'en' : 'es';
  Object.assign($('#idioma'), { textContent: T.otro_idioma, href: `?lang=${otro}`, hreflang: otro, lang: otro });
}

const informe = await (await fetch('informe.json')).json();
const originales = informe.controles.map(casillaDe);
const inicial = puntuar(originales, OPCIONES);
const cambios = new Map();              // id del control -> 'tapado' | 'arreglado'

const casillaActual = (c) => ({ tapado: tapar, arreglado: arreglar }[cambios.get(c.id)]?.(c) ?? c);
const cuantos = (cambio) => [...cambios.values()].filter((c) => c === cambio).length;

function pintarCasilla(boton, original) {
  const cambio = cambios.get(original.id);
  boton.className = `casilla ${cambio ?? ''}`;
  boton.setAttribute('aria-pressed', String(Boolean(cambio)));
  boton.style.setProperty('--p-si', (100 * original.conformes) / original.total);
  boton.style.setProperty('--p-no', (100 * original.medibles) / original.total);
  boton.lastElementChild.textContent = cambio ? T[cambio]
    : original.medibles ? decir('casilla', { n: original.conformes, total: original.total }) : T.sin_medir;
}

function pintarTablero(nodo, cifra, dictamen, pasa) {
  nodo.classList.toggle('pasa', pasa);
  nodo.querySelector('.cifra').textContent = cifra === null ? '—' : `${cifra}${idioma === 'es' ? ' ' : ''}%`;
  nodo.querySelector('.dictamen').textContent = dictamen;
  nodo.style.setProperty('--nivel', cifra ?? 0);
  nodo.style.setProperty('--minimo', OPCIONES.minimo);
}

function frase(nota) {
  const tapados = cuantos('tapado');
  const arreglados = cuantos('arreglado');
  if (nota.cumplimiento === null) return T.estado_vacio;
  if (nota.pasa) return decir('estado_pasa', { n: controles(arreglados) });
  if (arreglados) return decir('estado_arreglado', { n: controles(arreglados), demostrado: nota.demostrado });
  if (tapados) return decir(nota.pasaElComun ? 'estado_aprobado' : 'estado_tapado', { n: controles(tapados), ...nota });
  return T.estado_inicio;
}

function pintar() {
  const nota = puntuar(originales.map(casillaActual), OPCIONES);
  for (const boton of $('#casillas').querySelectorAll('button')) {
    pintarCasilla(boton, originales.find((c) => c.id === boton.dataset.id));
  }
  const sinDatos = nota.cumplimiento === null;
  pintarTablero($('#comun'), nota.cumplimiento, sinDatos ? T.sin_datos : T[nota.pasaElComun ? 'pasa' : 'no_pasa'], nota.pasaElComun);
  pintarTablero($('#assay'), nota.demostrado, T[nota.pasa ? 'pasa' : nota.publicable ? 'no_pasa' : 'retenida'], nota.pasa);
  $('#assay .como').textContent = decir(nota.publicable ? 'assay_como' : 'retenida_como', { ...OPCIONES, ...nota });
  $('#estado').textContent = frase(nota);
  $('#reiniciar').hidden = cambios.size === 0;
}

function montarCasillas() {
  $('#casillas').replaceChildren(...originales.map((c) => {
    const boton = Object.assign(document.createElement('button'), { type: 'button' });
    boton.dataset.id = c.id;
    const texto = (className, textContent) => Object.assign(document.createElement('span'), { className, textContent });
    boton.append(texto('nombre', CONTROLES[c.id][idioma]), texto('oculto', ': '), texto('cuantas', ''));
    boton.addEventListener('click', () => {
      const modo = $('input[name="modo"]:checked').value;
      if (cambios.get(c.id) === modo) cambios.delete(c.id);
      else cambios.set(c.id, modo);
      pintar();
    });
    const lugar = document.createElement('li');
    lugar.append(boton);
    return lugar;
  }));
}

/** Tapa, del peor al mejor, todo lo que tenga algo que no cumple. */
async function hacerTrampa(boton) {
  boton.disabled = true;
  cambios.clear();
  pintar();
  const fallan = originales.filter((c) => c.conformes < c.medibles)
    .sort((a, b) => a.conformes / a.medibles - b.conformes / b.medibles);
  for (const c of fallan) {
    cambios.set(c.id, 'tapado');
    pintar();
    await pausa(130);
  }
  boton.disabled = false;
  boton.focus({ preventScroll: true });
}

function probarTodas() {
  const inicio = performance.now();
  const r = todasLasManeras(originales, OPCIONES);
  const ms = Math.max(1, Math.round(performance.now() - inicio));
  $('#resultado dl').hidden = false;
  $('[data-de="comun"]').textContent = miles(r.comun);
  $('[data-de="assay"]').textContent = miles(r.assay);
  $('[data-t-de="comun"]').textContent = decir('todas_comun', { mejor: r.mejorComun });
  $('[data-t-de="assay"]').textContent = decir('todas_assay', { mejor: r.mejorAssay });
  const tiempo = $('#resultado .menor');
  tiempo.hidden = false;
  tiempo.textContent = decir('todas_tiempo', { ms: miles(ms) });
}

function montarInforme() {
  const VEREDICTOS = { CUMPLE: T.cumple, NO_CUMPLE: T.no_cumple, NO_MEDIBLE: T.sin_medir };
  const celda = (texto, tipo = 'td', extra = {}) => Object.assign(document.createElement(tipo), { textContent: texto, ...extra });
  $('#informe').replaceChildren(...informe.controles.flatMap((control) => {
    const titulo = document.createElement('tr');
    titulo.append(celda(control.titulo, 'th', { colSpan: 3, scope: 'rowgroup' }));
    return [titulo, ...control.subchecks.map((s) => {
      const fila = Object.assign(document.createElement('tr'), { className: `v-${s.veredicto}` });
      fila.append(celda(VEREDICTOS[s.veredicto], 'td', { lang: idioma }), celda(s.descripcion), celda(s.evidencia));
      return fila;
    })];
  }));
}

traducir();
montarCasillas();
montarInforme();
const maneras = miles(2 ** originales.length);
$('#todas-texto').textContent = decir('todas_texto', { maneras });
$('#probar').textContent = decir('todas_boton', { maneras });
$('#trampa').addEventListener('click', (e) => hacerTrampa(e.currentTarget));
$('#reiniciar').addEventListener('click', () => { cambios.clear(); pintar(); $('#trampa').focus({ preventScroll: true }); });
$('#probar').addEventListener('click', probarTodas);
pintar();
$('#juego').hidden = false;
