# Parlamento 2.0 Alpha 3

## Protocolo de prueba

El panel real de esta sesión de ChatGPT Work usó tres puestos simultáneos
para auditar orden de fases, presupuestos y recuperación. Un sondeo sin
historial no vio el marcador del padre. Los agentes comparten archivos.
El coordinador entregó solicitudes en paralelo y registró recibos en serie.
Se solicitaron Luna 6 con esfuerzo máximo en crítica ciega y Sol 6.2 en alto
en las demás fases. El host aceptó esas opciones sin atestiguar el modelo
efectivo. Se usaron reservas y no se midió el coste de los modelos.

## Hallazgos y decisiones

La crítica ciega no produjo hallazgos. La reconsideración detectó dos bloqueos.

* **reinicio-init**. Al interrumpir el primer guardado ya completado, la sesión
  anterior carecía de panel. Se reprodujo el KeyError y se guardó la configuración
  desde el primer checkpoint. La prueba interrumpe inmediatamente después de
  escribir y exige recuperar doce solicitudes.
* **PRESUPUESTO-1**. El motor por sí solo no puede impedir consumo superior a la
  reserva. Diseño preguntó qué exigir antes del lanzamiento. El revisor de
  presupuesto especificó un tope por agente que cubra entrada y salida. Se
  añadió una comprobación antes de despachar y un límite explícito por solicitud.
  El modo enforced depende de un host que realmente aplique ese tope. La prueba
  simula esa capacidad y verifica rechazo de consumos excesivos. No demuestra
  un límite de facturación en ChatGPT.

## Prueba sintética del modo máximo

La prueba test_five_rounds simula 12 revisores, tres preguntas por revisor y
cinco rondas completas. Entrega los recibos en orden inverso y deja un nuevo
bloqueo en cada auditoría para justificar la reapertura. Se verificaron 420
reservas, la correspondencia de las 180 respuestas, la conservación de los
cinco bloqueos y el rechazo de la sexta ronda. No se gastaron 420 llamadas
a modelos. Para reproducir, desde la raíz del repositorio ejecuta

    python3 -m unittest discover -s parlamento/tests -v

Se verificaron 24 pruebas tanto en el código fuente como en la instalación
temporal de Codex. SHA-256 del paquete de esta prueba

`22d7e1e76a7f99f803b1111136567236a74f8646a6e1da07998ca0252bd66cd5`

## Cierre de la auditoría

El motor registró 13 ejecuciones reales, incluidas una pregunta y una respuesta.
Dos revisores distintos de los autores repitieron las verificaciones y cerraron
los dos bloqueos. El candidato llegó a AWAITING_HUMAN sin críticos abiertos.
No se concedió aprobación humana.

Después del dictamen se corrigieron dos observaciones Major. Ahora se rechazan
sesiones enforced antiguas sin verificación del host y se comprueba el presupuesto
del primer lote antes de consumir una ronda al reabrir. Las dos pruebas nuevas
fallaron antes y pasaron tras las correcciones. Estas últimas modificaciones se
validaron mediante regresión, sin otra deliberación ni transferencia de aprobación.
