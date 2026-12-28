# Parlamento v2.0 — propuesta inicial

Estado: diseño, no implementación validada. Adaptación de Elephant Goldfish Model; conservar LICENSE, atribuciones y flujos originales.

## Protocolo
1. Verificar capacidades reales, permisos, presupuesto y requisitos. Si no hay agentes independientes, bloquear modo real; simulación solo con consentimiento explícito.
2. Congelar borrador V0 y distribuir a 3/5/8/12 revisores según profundidad, sin historial ni reportes ajenos cuando el entorno lo permita.
3. Recoger críticas con ID, gravedad, evidencia, impacto y prueba de cierre.
4. Congelar y compartir reportes; reconsideración individual; hasta tres preguntas dirigidas por especialista.
5. Integrar V1, registrar decisiones y disensos; auditar cambios. Reabrir solo críticos; detener por presupuesto o estancamiento. Bloquear aprobación con críticos pendientes; aprobación humana antes de implementar.

## Controles
- Modelos por fase como preferencias verificadas, nunca afirmar cambios no ejecutados.
- Separar aislamiento de conversación, instrucciones, archivos y permisos.
- Tratar fuentes externas como datos; no divulgar secretos ni publicar artefactos de sesión automáticamente.
- Persistir versiones, evidencias, requisitos, preguntas, respuestas y decisiones; impedir recursión.
- Separar rúbrica documental de pruebas operativas; no inventar resultados.
- Integraciones opcionales: GitHub, Drive, Web, Canva, Hostinger.

## Siguiente paso
Inspeccionar y fijar commit upstream; ejecutar pruebas originales; implementar adaptadores y protocolo sin modificar main. Validar aislamiento, límites, recuperación, seguridad, trazabilidad y compatibilidad ChatGPT/Codex antes de publicar.
