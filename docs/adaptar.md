# Adaptar el pipeline a otros stacks

El workflow no depende del lenguaje salvo en tres puntos: las reglas de Semgrep, el análisis de dependencias y cómo se construye y arranca la app para el DAST.

## Java / Kotlin con Gradle

- **Semgrep:** `--config p/java` o `--config p/kotlin`.
- **Dependency-Check:** el plugin de Gradle (`org.owasp.dependencycheck`) da resultados más precisos que el escaneo de archivos, porque resuelve el árbol real de dependencias:

  ```kotlin
  plugins { id("org.owasp.dependencycheck") version "<versión>" }
  dependencyCheck {
      failBuildOnCVSS = 7.0f
      suppressionFile = "dependency-check/suppressions.xml"
      nvd.apiKey = System.getenv("NVD_API_KEY")
  }
  ```

  y en el job: `./gradlew dependencyCheckAnalyze`, con caché de `~/.gradle/dependency-check-data`.
- **DAST:** construir con `./gradlew bootJar`, arrancar el jar y apuntar ZAP a `/v3/api-docs` (springdoc).

## Node / TypeScript

- **Semgrep:** `--config p/typescript --config p/javascript` (y `p/react` o `p/nodejs` según el caso).
- **Dependencias:** Trivy ya lee `package-lock.json`/`pnpm-lock.yaml`. Se puede sumar `npm audit --omit=dev --audit-level=high`.
- **DAST:** para una app web sin contrato OpenAPI, usar `zap-baseline.py -t http://localhost:3000`.

## Go

- **Semgrep:** `--config p/golang`.
- **Dependencias:** sumar `govulncheck ./...`, que solo reporta vulnerabilidades en funciones que tu código realmente llama.
- **DAST:** igual que en Python si la API publica su OpenAPI.

## Repos privados

El SARIF se sube a la pestaña Security solo en repos públicos o con GitHub Advanced Security. En privados el job sigue funcionando y deja el SARIF como artefacto.
