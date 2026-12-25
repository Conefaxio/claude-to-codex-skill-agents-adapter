# Preflight | Codex Adapter v0.1.0-alpha.1 | piloto 3
**Fuente:** [Anthropic Explanatory Output Style](https://github.com/anthropics/claude-plugins-official/tree/c9308d8f85c0dd11919e9c9620743e5246980241/plugins/explanatory-output-style), plugin completo 1.0.1, 5 archivos, Apache-2.0, commit c9308d8f85c0dd11919e9c9620743e5246980241. No se migra el marketplace completo.
**Analizador determinista:** inventario, clasificación, mapa de evento y salida, licencia presente. No ejecuta Bash del origen. Reconoce exclusivamente scripts que escriben un JSON literal mediante heredoc entrecomillado; bloquea operaciones adicionales, expansiones, archivos no clasificados y eventos no admitidos.
**Resultado previo:** 1 de 1 handler convertible; 100% de la lógica de inyección estimada, aún no certificada. Plan SHA-256 bbbdd41b0e5fc8bfae8529b15255f65f1815c7cee000c737c02c5262e9e2eb82.
**Dependencia Claude:** manifiesto, variable CLAUDE_PLUGIN_ROOT, SessionStart y additionalContext. El adaptador transforma automáticamente la configuración y obtiene el texto literal del script sin escribir manualmente el contenido educativo. Genera un pequeño hook Python sin Bash ni dependencias pip en destino. El original se conserva con licencia.
## Contrato de aceptación
- A1: análisis e inventario íntegro de los cinco archivos; mismos hashes al construir.
- A2: salida del hook generado igual al script original ejecutado como oráculo (JSON y texto de contexto).
- A3: todos los artefactos de destino creados por el adaptador, no por edición manual. Dos construcciones idénticas.
- A4: instalación reversible, preserva hooks previos y exige confianza específica; modificaciones o archivos no clasificados bloquean.
- A5: Codex real recibe el texto de contexto en sesión nueva y en una reanudada. Se prueba con proveedor local de fixture, no se pretende medir cumplimiento no determinista de un modelo real.
- A6: casos negativos: operaciones adicionales, expansion de shell, ruta insegura, evento no compatible, campo desconocido, fuente cambiada.
## Brechas y condiciones
El original instruye al modelo para dar explicaciones educativas antes/después de escribir código. Se puede verificar la entrega literal de instrucciones, no que dos modelos diferentes redacten exactamente igual o sigan todas las instrucciones siempre. Los eventos clear/compact están mapeados, pero requieren comprobación adicional en runtime para certificar su ciclo completo. No se instala nada global ni se usa cuota. La migración automática se limita al conjunto reconocido por el adaptador; el 100% global de repositorios no está prometido.
## Permisos
Creación de candidato aislado; tras aprobación, escritura de un único hooks.json de prueba y recibo de rollback, revisión y confianza específica, ejecución nativa Codex contra proveedor 127.0.0.1 con datos sintéticos. Sin publicación ni modificación de otros proyectos.
