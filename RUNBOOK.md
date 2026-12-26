# Runbook · Baremo

Baremo **no tiene despliegue**: no hay servicio, ni nube, ni paquete publicado en un índice. Se
distribuye como código fuente desde este repositorio y se instala con `pip` desde una etiqueta de
versión. Este runbook cubre cómo se publica una versión, cómo se vuelve a la anterior y cómo se
diagnostica una corrida.

## Publicar una versión

1. Todo cambio entra por PR a `main` con los checks requeridos en verde (`ci`, `seguridad`;
   lista exacta en `.github/rulesets/main.json`). El job «Baremo se evalúa a sí mismo» falla si
   Baremo queda por debajo de su propio umbral.
2. La versión se sube en **dos** lugares que una prueba mantiene iguales: `pyproject.toml` y
   `baremo/__init__.py`. Si cambia el catálogo de sondas o la aritmética, sube la versión menor:
   las corridas de versiones distintas no se comparan.
3. Se registra el cambio en `CHANGELOG.md` y se etiqueta el commit fusionado: `git tag v0.3.0`.
4. Prueba de humo sobre la versión etiquetada, en un entorno limpio:

   ```bash
   python -m venv /tmp/humo && /tmp/humo/bin/pip install "git+https://github.com/christianescamilla15-cell/baremo@v0.3.1"
   /tmp/humo/bin/baremo --version            # baremo 0.3.1
   /tmp/humo/bin/baremo sondas | tail -1     # 16 sonda(s) registrada(s).
   /tmp/humo/bin/baremo evaluar . --formato json --salida /tmp/humo/informe.json; echo $?   # 0, 1 o 2; nunca 3
   ```

## Revertir

Volver a la versión anterior es instalar su commit (las versiones 0.1.0 y 0.2.0 no tienen etiqueta):

```bash
pip install --force-reinstall "git+https://github.com/christianescamilla15-cell/baremo@cfe9b0e"
baremo --version     # baremo 0.2.0
baremo sondas        # 16 sonda(s) registrada(s)
```

Dos cosas cambian al volver a la 0.2.0: `alcance.no_aplica` y `convenciones` no existen y esa versión las ignora
sin avisar, y `minimo` vuelve a compararse con el cumplimiento. **Las notas de versiones distintas no se
comparan**: en la 0.2.0 cambió el catálogo de sondas y en la 0.3.0, la cuenta.

## La demo pública

`demo/` es una página estática en https://ch-demo-baremo.vercel.app. Se publica sólo con `tests/test_demo.py` en
verde: esa prueba compara su informe y su cuenta con los de la herramienta. Para verla en local:

```bash
python -m http.server 8080 --directory demo     # http://localhost:8080
```

Si una sonda cambia el informe del ejemplo, la prueba lo dice. Después de revisar la diferencia,
`BAREMO_REGENERAR_DEMO=1 pytest tests/test_demo.py` lo vuelve a escribir.

## Diagnóstico

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| Sale con `2` y dice «CUMPLIMIENTO RETENIDO» | La cobertura no alcanzó el umbral: demasiado sin medir, o repositorios declarados que nadie midió | Leer la sección «NO MEDIBLE» del informe: cada motivo dice qué haría falta para medir. Si algo de verdad no aplica, declararlo en `alcance.no_aplica` con su motivo |
| Sale con `1` aunque el cumplimiento se ve alto | `minimo` se compara con lo demostrado: cumplimiento × cobertura | Corregir lo que reprueba o medir lo que falta; el informe dice cuál de los dos pesa más |
| Sale con `3` | Configuración ilegible, con una clave o un control que no existe, sujeto inexistente o supresión incompleta | El mensaje de `stderr` nombra el archivo, el campo y lo que esperaba |
| Sale con `64` | Uso incorrecto de la línea de comandos | `baremo evaluar --help` |
| Un check aparece con el sub-check `<sonda>.ejecucion` en `NO_MEDIBLE` | La sonda lanzó una excepción (defecto de la sonda) | El motivo trae el tipo y el mensaje de la excepción; reproducir con una prueba en `tests/` |
| `seguridad.confidencialidad` en `NO_MEDIBLE` | No hay lista de términos (secreto `CONFIDENCIAL_TERMINOS` vacío o sin `~/.config/confidencial/terminos.txt`) | Configurar el secreto del repositorio; nunca versionar la lista |
| El job de secretos falla en «probar que escaneó commits» | gitleaks no escaneó la historia (clon superficial o imagen que no arrancó) | Revisar `fetch-depth: 0` y el log de `gitleaks.log` en el job |
| Semgrep falla con un hallazgo nuevo | Regla de `p/default` sobre código nuevo | Corregir; si es falso positivo, `nosemgrep` con la regla y el motivo en la línea anterior, y anotarlo en `SECURITY.md` |
