# Validación de Parlamento 2.0 Alpha 2

Prueba de integración del 28 de diciembre de 2026 en ChatGPT Work con
herramientas nativas. Se usó una sesión nueva de tres revisores, una ronda
y límite de 21 llamadas con reserva de 20 000 tokens por llamada.
El sondeo con contexto nuevo no recibió el marcador privado del padre.
El sistema de archivos siguió siendo compartido.

## Caso sintético

Un plan proponía desplegar para todos el lunes, exigía un piloto exitoso y
situaba el primer piloto el martes posterior. La revisión se haría «cuando
pueda» el equipo. Se presentó como un único párrafo.

| Revisor EGM | Hallazgo inicial | Reconsideración | Cambio integrado |
|---|---|---|---|
| Diseño | DC-1, bloqueo por orden imposible | Mantiene el bloqueo | Piloto previo y autorización escrita |
| Estilo | STYLE-01, plazo indefinido | Mantiene la gravedad | Dictamen de Calidad antes del martes a las 11 UTC |
| Estructura | STR-001, sin secciones | Mantiene la observación | Separar piloto, evaluación y decisión |

Diseño preguntó a Estilo qué hacer si vence el plazo sin confirmación. Estilo
propuso aplazar y confirmar otra fecha únicamente tras la aprobación.
Los otros revisores no solicitaron aclaraciones. No hubo disensos pendientes.

## Propuesta de prueba


### Piloto
El lunes 09:00 UTC, Operaciones habilitará la versión para 100 cuentas de prueba durante 24 horas. No habilitará el acceso general durante el piloto.

### Evaluación
El martes 09:00 UTC termina el piloto. Calidad verificará los registros de las 100 cuentas y entregará su dictamen antes del martes 11:00 UTC. Se exige que las 100 completen la operación de prueba sin errores y que el monitor registre cero interrupciones durante las 24 horas. La falta de datos impide aprobar.

### Decisión y despliegue
Sin aprobación escrita de Calidad dentro del plazo o si falla cualquier requisito, se cancela el despliegue y se revierte el piloto. Operaciones corregirá la causa y programará otro ciclo completo. Únicamente tras la aprobación, Operaciones confirmará la fecha y habilitará el acceso general el miércoles 09:00 UTC de esa misma semana. Ante una interrupción, revertirá a la versión anterior y avisará a Calidad.

## Evidencia y alcance

Estilo verificó de forma independiente las dos apariciones del mismo bloqueo,
una en la crítica ciega y otra en la reconsideración. Comprobó el orden de los
cuatro hitos, la aprobación escrita y la cancelación. Repitió el control y
comparó su salida y el candidato con los archivos de la prueba.
Es una comprobación documental. Los umbrales son ficticios y no se desplegó software.

- SHA-256 del candidato original en UTF-8 antes de adaptar sus títulos a este informe
  `8d5214e92f49b483d2aabc1f7f0fbdd75fc993560547aeeeccc80e0bf30d87d1`
- SHA-256 de la salida del control
  `410a04fca6fb3e73c97313ef4b1dd13069ba994481aad21f370d37297c747595`

La sesión terminó en AWAITING_HUMAN, sin críticos abiertos ni tareas
pendientes. Los tres auditores devolvieron listas de hallazgos vacías.
No se otorgó aprobación humana ni se modificó un plan de producción.

| Fase | Ejecuciones nativas completas | Selección enviada y aceptada |
|---|---:|---|
| Crítica ciega | 3 | gpt-6-luna / max |
| Reconsideración | 3 | gpt-6.2-sol / high |
| Preguntas | 3 | gpt-6.2-sol / high |
| Respuesta | 1 | gpt-6.2-sol / high |
| Auditoría | 3 | gpt-6.2-sol / high |

El coordinador de ChatGPT Work invocó los agentes en serie con contexto
nuevo y registró sus resultados. El host no devolvió telemetría del modelo
efectivo ni tokens facturados. Los datos anteriores excluyen el sondeo inicial.
El código extraído del ZIP procesó la sesión desde la reconsideración hasta
el cierre. Los módulos del motor coinciden con los del inicio de la prueba.

Se ejecutaron 16 pruebas en el código fuente y en una instalación temporal de
Codex CLI 0.172.0-alpha.2. Todas pasaron. Se validó la ejecución en ChatGPT
Work con herramientas disponibles en el chat. La importación desde el directorio
web y el descubrimiento automático en una conversación nueva no se comprobaron.
