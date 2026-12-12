# Secure Pipeline Template

[![Security](../../actions/workflows/security.yml/badge.svg)](../../actions/workflows/security.yml)

Plantilla de pipeline DevSecOps para GitHub Actions: secretos, SAST, SCA, escaneo de configuración y de contenedores, SBOM y DAST en un solo workflow, con una API de ejemplo como objetivo real del escaneo.

Nace del pipeline de seguridad que uso en mis proyectos en producción, extraído y generalizado para que cualquiera lo pueda reutilizar. No contiene código de esos productos.

> **English summary:** a reusable GitHub Actions DevSecOps pipeline (gitleaks, Semgrep, OWASP Dependency-Check, Trivy, CycloneDX SBOM and OWASP ZAP API scan) with SHA-pinned actions, digest-pinned images, least-privilege tokens and a small FastAPI target app. Docs are in Spanish.

## Qué revisa

```mermaid
flowchart LR
    PR[push / PR / lunes] --> S[Secretos<br/>gitleaks]
    PR --> SAST[SAST<br/>Semgrep]
    PR --> SCA[SCA<br/>Dependency-Check]
    PR --> FS[Deps, IaC y secretos<br/>Trivy fs]
    PR --> IMG[Imagen<br/>build + Trivy]
    PR --> SBOM[SBOM<br/>CycloneDX]
    PR --> DAST[DAST<br/>ZAP API scan]
    S & SAST & SCA & FS & IMG & DAST --> G{¿HIGH/CRITICAL<br/>o aviso nuevo?}
    G -- sí --> X[Build roto]
    G -- no --> OK[Merge]
```

| Job | Herramienta | Qué encuentra | Rompe el build si |
|---|---|---|---|
| Secretos | gitleaks | Llaves, tokens y contraseñas en **todo el historial** de git | Encuentra cualquiera |
| SAST | Semgrep (`p/default`, `p/python`, `p/secrets`, `p/dockerfile`) | Inyecciones, malas prácticas, secretos en código | Hay hallazgos |
| SCA | OWASP Dependency-Check | CVE en dependencias según la NVD | CVSS ≥ 7 |
| Trivy fs | Trivy | CVE en dependencias, errores de configuración (Dockerfile, IaC) y secretos | HIGH/CRITICAL con parche |
| Contenedor | Trivy image | CVE en la imagen final (sistema operativo y librerías) | HIGH/CRITICAL con parche |
| SBOM | Syft (CycloneDX) | Inventario de componentes para auditoría y respuesta a incidentes | Nunca: es un artefacto |
| DAST | OWASP ZAP `zap-api-scan` | Fallos en ejecución: encabezados, fugas de información, errores 5xx, inyecciones | Cualquier aviso nuevo |

Además:

- **pre-commit** con gitleaks, `detect-private-key` y ruff: frena el secreto antes de que llegue al repositorio.
- **Dependabot** semanal y agrupado, con `cooldown` de 7 días para no adoptar una versión recién publicada que pueda venir comprometida.
- **SECURITY.md** con una política de divulgación responsable.

## Decisiones de diseño

- **Acciones fijadas por SHA e imágenes por digest.** Una etiqueta (`v3`, `latest`) se puede reapuntar a código malicioso; un hash no. Por eso Trivy se usa como imagen fijada y no como acción: en marzo de 2026 se comprometieron etiquetas de la acción de Trivy.
- **Permisos mínimos.** El `GITHUB_TOKEN` es de solo lectura por defecto y `persist-credentials: false` evita que el token quede en el disco del runner. Solo el job de SAST pide `security-events: write`.
- **Fallar de verdad.** Los escáneres usan `--exit-code 1` y ZAP corre sin `-I`. Ignorar algo se hace por escrito, con el motivo, en `.zap/rules.tsv` o `dependency-check/suppressions.xml` (con fecha de vencimiento).
- **No dar falsos "todo bien".** Si falta la clave de la NVD, Dependency-Check avisa con un warning visible en lugar de pasar en silencio.
- **Ejecución semanal.** Una dependencia que ayer estaba limpia puede tener una CVE hoy.

Más detalle en [`docs/decisiones.md`](docs/decisiones.md).

## Usarlo en tu proyecto

1. Copia `.github/workflows/security.yml`, `.zap/`, `dependency-check/`, `.pre-commit-config.yaml` y `.github/dependabot.yml`.
2. Ajusta los `--config` de Semgrep a tus lenguajes y el build/arranque del job de DAST a tu app.
3. Crea el secreto `NVD_API_KEY` (gratis en [nvd.nist.gov](https://nvd.nist.gov/developers/request-an-api-key)).
4. En el repo, activa la regla de rama para que el workflow sea obligatorio antes de hacer merge.

Guía para Java/Gradle, Node y Go en [`docs/adaptar.md`](docs/adaptar.md).

## Probar la app de ejemplo

```bash
cd app
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --no-server-header
# http://localhost:8000/docs
```

## Licencia

MIT. Autor: Santiago Caicedo ([@santyxswc](https://github.com/santyxswc)).
