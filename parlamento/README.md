# Parlamento 2.0 Alpha 3

Adaptación de Elephant-Goldfish Model de Google bajo Apache-2.0. Desde el
repositorio ejecuta con Python 3.10+ en un destino nuevo.

    python3 -m unittest discover -s parlamento/tests -v
    python3 scripts/pack_parlamento.py dist

Extrae parlamento.zip en una carpeta vacía. En Codex CLI, desde esa carpeta,
instala el catálogo local y el plugin. Conserva la carpeta del catálogo.

    codex plugin marketplace add .
    codex plugin add parlamento@parlamento

En una sesión nueva pide «Usa Parlamento con tres revisores sobre este plan».
El paquete integra las skills EGM. Evita activar otra copia simultánea. El
generador original de EGM no empaqueta el motor. En ChatGPT la ejecución
depende de que el entorno permita cargar el paquete y exponga las herramientas
necesarias. La instalación en Codex no instala el plugin en ChatGPT.

## Protocolo del coordinador

Desde la raíz instalada ejecuta un proceso por transición. Sustituye las rutas
de ejemplo por rutas privadas absolutas. El archivo de sesión debe ser nuevo.

    python3 -B -m parlamento.provider /priv/s.json init < /priv/config.json
    python3 -B -m parlamento.provider /priv/s.json submit < /priv/receipt.json
    python3 -B -m parlamento.provider /priv/s.json next

Ejemplo de configuración. Completa files con los estándares y objetivos
autorizados, y probe_task con el ID real de la prueba previa.

```json
{"draft":"Texto íntegro V0","max_rounds":1,"max_calls":21,"max_tokens":420000,
 "panel":{"cap":20000,"accounting":"reservation","probe_passed":true,
 "probe_task":"REEMPLAZAR","isolation":{"fork_turns":"none"},"scopes":{
 "design":{"persona":"/plugin/agents/design_critic.md","files":[]},
 "style":{"persona":"/plugin/agents/style.md","files":[]},
 "structure":{"persona":"/plugin/agents/structural.md","files":[]}}}}
```

init, next, reopen y audit pueden devolver key, digest y request. El host
ejecuta el agente. Copia key y digest exactos en el recibo, junto al ID único
de ejecución y al resultado real. Omite model si no se conoce.

```json
{"key":"1:blind:design","digest":"REEMPLAZAR","task_id":"ID_REAL",
 "completed":true,"reads_verified":true,"tokens":null,
 "output":[{"reviewer":"design","id":"D1","severity":"Blocker",
 "detail":"Ubicación, evidencia, impacto y corrección propuesta"}]}
```

- blind y reconsider devuelven listas, incluso vacías. Severidades admitidas
  son Blocker, critical, Major y Nit. questions devuelve pares como
  [["style","¿Cómo afecta este cambio al criterio de aceptación?"]].
  answer-N devuelve texto. Tras submit vuelve a next hasta synthesis.
- Para auditar usa audit con {"candidate":"texto V1"} por entrada estándar.
  Tras cada submit repite audit con el mismo texto. El output del agente es
  {"findings":[],"closures":{}}. Cada clave de closures es una clave de
  request.critical. Su valor debe seguir este ejemplo y referirse a un archivo
  regular en el directorio privado de la sesión.

```json
{"revision":"COPIAR_REQUEST_REVISION","status":"verified_fixed","test_result":"PASS",
 "reason":"Prueba y resultado comprobado","evidence":"prueba.txt","sha256":"SHA256_HEX"}
```

También se admite verified_refuted. Cada aparición crítica requiere cobertura.
Si hay BLOCKED usa reopen con {"draft":"texto V2"} si quedan rondas. Tras
AWAITING_HUMAN y consentimiento explícito repite audit agregando el campo
approval con el token presentado. Para cambiar una propuesta sin críticos inicia
otra sesión. Conserva el historial de la anterior.

## Límites

pending muestra solicitudes incompletas. Reconcilia con el host antes de
continuar. Si no puedes recuperar el resultado, detente. La escritura es
secuencial. El coordinador utiliza herramientas nativas, Python no crea agentes
por sí solo. El registro local confía en el host y en un único escritor. No
autentica recibos, aprobaciones ni pruebas. No publiques la sesión.

Cada solicitud reserva cap sin reembolso. reservation admite consumo desconocido.
Usa enforced solo si el host limita y mide los tokens de entrada y salida e
informa tokens en cada recibo. Ni el sondeo inicial ni la síntesis del coordinador
se cuentan en este presupuesto. Los módulos native.py y audit.py son prototipos
anteriores. Para este flujo usa provider.py y skills/parlamento/SKILL.md.

## Selección opcional de modelos

Antes de init consulta el catálogo real del host. Si el usuario solicita
selección por fase, añade a panel los campos siguientes con los valores
permitidos por ese catálogo. Este ejemplo muestra un subconjunto.

```json
{"catalog":{"gpt-6-luna":["max"],"gpt-6.2-sol":["high"]},
 "routing":{"blind":{"model":"gpt-6-luna","effort":"max"},
            "review":{"model":"gpt-6.2-sol","effort":"high"}}}
```

El coordinador transmite request.selection al lanzador y copia la selección
que envió en requested del recibo. Los campos model y effort del recibo
solo se usan para datos efectivos devueltos por el host. Se rechazan
discrepancias explícitas. Si el host no informa estos datos quedan en null.
La aceptación del lanzamiento no constituye certificación del modelo interno.
Sin routing se conserva la configuración predeterminada de Alpha 1.

## Lotes paralelos

Define `panel.parallelism` con un entero entre 1 y el tamaño del panel.
Con 1 o sin este campo se mantiene la respuesta individual de Alpha 2.
Con un valor mayor, la respuesta de despacho tiene la forma
`{"batch":[{"key":"…","digest":"…","request":{}}]}`, incluso si solo queda
un trabajo. Cada elemento lleva su propia solicitud completa.

Elige como máximo los puestos nativos libres. El coordinador lanza cada
elemento en un contexto separado y guarda el identificador de la ejecución.
Solo el coordinador escribe la sesión. Procesa cada recibo con submit, de uno
en uno, en cualquier orden. Cuando no queden pendientes, repite next o audit
según corresponda. Nunca envíes el lote completo a un revisor. pending permite
reconciliar el lote interrumpido, sin volver a reservar tareas.

La reserva se realiza por lote antes del despacho. Un lote que no cabe en el
presupuesto se bloquea entero. Cada ronda de N revisores requiere entre 4N y
7N llamadas, incluida la auditoría. Con 12 revisores, tres preguntas por
persona y cinco rondas, el máximo es 420 llamadas más el sondeo y la síntesis.
Solo se reabre ante críticos. El número de rondas es un límite, no una meta.

Para sesiones nuevas con enforced es obligatorio verificar el límite duro
del host y declarar panel.host_cap_verified con valor true. El lanzador debe
aplicar request.max_total_tokens antes de ejecutar cada agente. Si el host
solo limita la salida o informa el uso después, el modo enforced no es viable.
El indicador expresa la verificación del coordinador, no mide el consumo.
No reanudes sesiones enforced antiguas sin esa verificación.
