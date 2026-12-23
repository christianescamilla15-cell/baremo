# Assay · `baremo`

[![ci](https://github.com/christianescamilla15-cell/baremo/actions/workflows/ci.yml/badge.svg)](https://github.com/christianescamilla15-cell/baremo/actions/workflows/ci.yml)
[![seguridad](https://github.com/christianescamilla15-cell/baremo/actions/workflows/seguridad.yml/badge.svg)](https://github.com/christianescamilla15-cell/baremo/actions/workflows/seguridad.yml)

[Español](README.md) · **English**

**Grades how well a repository is engineered, and the grade does not go up when you stop looking.**

An ordinary maturity scorecard averages whatever it managed to measure. If a control fails and you stop measuring it, the
average goes up. Assay divides by everything that was declared, measured or not, so hiding a control never raises the
grade.

**[Try to cheat it in your browser](https://ch-demo-baremo.vercel.app/?lang=en)**, on the real report of a sample
repository.

[![With 11 of 16 controls hidden, the ordinary scorecard reads 100% and passes; Assay reads 25% and withholds the grade](docs/capturas/trampa-en.png)](https://ch-demo-baremo.vercel.app/?lang=en)

## The arithmetic

```
COMPLIANCE                x   COVERAGE               =   PROVEN
of what was measured,         of what was declared,      of what was declared,
how much is met               how much was measured      how much was shown to be met
```

The three numbers are always printed together, and the last one decides whether it passes. On the sample repository, which
needs 70%:

| What you do | Ordinary scorecard | Assay |
|---|---|---|
| Nothing | 60.2%, does not pass | 60.2% × 92.1% = **55.5%**, does not pass |
| Hide the 11 controls with failures | **100%, passes** | **25%**, and withholds the grade: only 25% was measured |
| Hide controls in all 65,536 possible ways | 9,594 pass | None passes, and none goes above 55.5% |
| Fix three controls | 78.2%, passes | 78.2% × 92.1% = **72.1%, passes** |

The reasoning and the hard cases are in [the method](docs/metodo.md) (in Spanish).

## How to run it

It needs Python 3.12 or later. The program and its report speak Spanish.

```bash
pip install git+https://github.com/christianescamilla15-cell/baremo
baremo evaluar .
```

It reads the files in the repository and its local git history. It uses no network and never runs the code it checks. The
report says what is most worth fixing first, with the file, the line and what it said:

```
NO CUMPLE (15) - que corregir primero. A la izquierda, lo que sumaria a lo DEMOSTRADO
  +6.2%   ANALISIS_VERIFICADO @ saldos/job:.github/workflows/ci.yml#pruebas  [entrega.check-que-analiza]
          Cada escaneo del job verifica que su reporte tenga resultados
          .github/workflows/ci.yml: semgrep scan --config p/default --error (linea 9 - semgrep sin
          verificacion de su reporte: el paso puede terminar en verde sin analizar nada)
  ...
  CUMPLIMIENTO           x  COBERTURA              =  DEMOSTRADO
  60.2%                     92.1%                     55.5%
  Minimo exigido sobre lo demostrado: 70%
```

That first entry says: this job runs a security scanner and never checks that it analyzed anything, so it can go green
over nothing. Fixing it is worth 6.2 points.

To use it as a gate in a pipeline, declare the scope and the minimum in a [`baremo.yml`](examples/baremo.yml):

| Exits with | Meaning |
|---|---|
| `0` | It measured enough, and what is proven reaches the minimum |
| `1` | It measured enough, and what is proven falls short |
| `2` | It did not measure enough: the grade is withheld |
| `3` | The configuration has an error, and it says which |
| `64` | The command is written wrong |

## What it checks

| Control | What it asks for |
|---|---|
| `vcs` | A useful `.gitignore`, code owners, a protected branch and no written credentials |
| `documentacion` | A README with substance, a command to start, decisions and a license |
| `documentacion.readme-estandar` | Badges that point to workflows that exist and do what they say; sections with something verifiable in them |
| `documentacion.arquitectura-c4` | A real diagram per level. An unfilled template does not count |
| `documentacion.adr` | Every decision with its status, context, decision and consequences |
| `documentacion.licencia` | A recognizable license, the same one the package declares |
| `documentacion.politica-de-seguridad` | A private channel and a response time |
| `api.openapi-documentada` | Every API operation with a summary, responses and schemas |
| `ci` | A pipeline that runs tests, with actions pinned to a version |
| `entrega` | A container, an unprivileged user, a health check and infrastructure as code |
| `entrega.check-que-analiza` | Every security scan proves that it analyzed something. An empty report does not count |
| `pruebas.e2e-presente` | Tests that use the system from the outside and assert something |
| `pruebas.paridad-golden` | Every reference result is compared by a test |
| `pruebas.regla-por-prueba` | Every business rule points to tests that exist and are not skipped |
| `seguridad` | A policy, a way to handle exceptions, dependency scanning and code analysis |
| `seguridad.confidencialidad` | No term from a banned list, and it never prints which one it found |

## Tests

| | |
|---|---|
| Rules | [55 rules](docs/reglas.md), each with its test. Assay checks that none is missing |
| Hiding does not pay | Every possible report of a small case, and the 65,536 ways of hiding the controls in the sample |
| Known result | A sample repository with its 44 entries checked by hand. If a file is altered, the test catches it |
| No evidence, no pass | The 16 controls against an empty repository and an unreadable one: none says it complies |
| The demo | Its report and its arithmetic are compared with the program’s on every change |
| Itself | Every change is graded by Assay and stops if what is proven falls below 90% |

```bash
pip install -e ".[dev]"
pytest -q
```

Across ten repositories of mine it published nine grades, from 65% to 96.6%, and withheld one: it could only measure 75.5%
of it (December 23, 2026).

## What it is not

- **It is not an audit.** It measures what is in the repository, not people or what already runs in production.
- **It does not tell what exists from what works**, except where it can read it. Having a scan does not mean it finds
  anything.
- **You can lie to it in writing.** An exception or a “does not apply” with a false reason raises the grade. The report
  prints the reason and, for exceptions, who signed it.
- **It does not know what matters most to you.** Out of the box every control weighs the same; weights are declared in
  `baremo.yml`.

## Architecture

A command-line program in Python with PyYAML as its only dependency. The C4 diagrams are in
[docs/arquitectura/README.md](docs/arquitectura/README.md) and the decisions in [docs/adr/](docs/adr/). The package and the
command keep the technical name `baremo`.

## Security

Policy and private reporting channel in [SECURITY.md](SECURITY.md). Every change goes through CodeQL, Semgrep, Trivy,
gitleaks and a confidentiality check.

## Origin and license

An original project built from scratch: it contains no code, data or references from any client. [MIT](LICENSE) license.
