# Decisiones de diseño

## 1. Todo fijado por hash

- **Acciones de GitHub por SHA de commit**, con la etiqueta en un comentario (`# v7.0.1`). Dependabot las actualiza y el comentario sigue legible.
- **Imágenes de Docker por digest** (`imagen:versión@sha256:...`).
- **Ganchos de pre-commit por SHA.**

Motivo: las etiquetas son mutables. Varios incidentes de cadena de suministro (tj-actions/changed-files en 2025, las etiquetas de la acción de Trivy en marzo de 2026) consistieron en reapuntar etiquetas existentes a código malicioso. Quien fijaba por hash no se vio afectado.

## 2. Permisos mínimos

- `permissions: contents: read` a nivel de workflow; cada job pide más solo si lo necesita.
- `persist-credentials: false` en `actions/checkout`: el token no queda guardado en `.git/config` del runner, así un paso comprometido más adelante no lo puede leer.

## 3. Defensa en capas para dependencias

Dependency-Check (base de la NVD) y Trivy (bases de GitHub Advisory, OSV y de cada distribución) no ven exactamente lo mismo. Usar los dos reduce falsos negativos. El SBOM deja un inventario para responder rápido cuando sale una CVE nueva ("¿usamos esa librería?").

## 4. Política de fallo

| Herramienta | Umbral | Por qué |
|---|---|---|
| Trivy | HIGH/CRITICAL con parche disponible (`--ignore-unfixed`) | Romper el build por algo que nadie puede arreglar genera fatiga y acaba en `--exit-code 0` |
| Dependency-Check | CVSS ≥ 7 | Mismo criterio que Trivy |
| Semgrep | Cualquier hallazgo de las reglas elegidas | Las reglas `p/default` son de baja tasa de falsos positivos |
| ZAP | Cualquier aviso no listado en `rules.tsv` | Lo conocido se documenta; lo nuevo se revisa |

## 5. Excepciones documentadas

Ignorar un hallazgo exige escribir el motivo:

- `.zap/rules.tsv`: id de la regla, acción y motivo.
- `dependency-check/suppressions.xml`: nota con el porqué y fecha `until` para que la excepción caduque y se revise.

## 6. Cobertura del DAST

El job de DAST usa `zap-api-scan.py` contra el contrato OpenAPI, así recorre cada operación declarada y no solo lo que encuentra un spider. Corre sin autenticación: cubre la superficie pública (encabezados, manejo de errores, fugas de información). Para cubrir rutas autenticadas, se añade un script de contexto o un token de prueba vía `-z` (ver la documentación de ZAP).

## 7. Imagen de contenedor mínima

La primera ejecución del pipeline rompió el build: la imagen base oficial, aun en su digest más reciente, traía 9 CVE HIGH del sistema con parche ya publicado por Debian y 5 en librerías vendorizadas dentro de pip. Por eso el Dockerfile:

- construye en dos etapas e instala las dependencias en un entorno virtual que se copia a la imagen final;
- aplica los parches de seguridad del sistema con `apt-get upgrade` en la imagen final;
- elimina pip y `ensurepip` de la imagen final, porque la app no los usa en ejecución.

Es el pipeline haciendo su trabajo: un escáner que nunca falla no protege nada.
