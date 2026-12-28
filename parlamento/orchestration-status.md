# Estado de la orquestación en Alpha 3

La ruta activa es skills/parlamento/SKILL.md con parlamento/provider.py.
El coordinador nativo distribuye solicitudes y registra resultados. El
proveedor reserva lotes de la misma fase, admite resultados fuera de orden
y conserva las barreras, los informes y los cierres independientes.

Consulta README.md de este directorio para el contrato, presupuestos y
recuperación. La persistencia requiere un único escritor. Los recibos no
son una prueba autenticada de ejecución. Los ensayos con respuestas sintéticas
miden el comportamiento del protocolo, no la calidad de los revisores.
