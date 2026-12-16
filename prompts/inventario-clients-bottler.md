# Prompt · Inventario de clients bottler por embotelladora

Copia el bloque **PROMPT** en Claude Code con este repo abierto. Solo cambia **Parámetros**. Con los parámetros de
ejemplo sale el entregable de referencia `outputs/20261124_clients_bottler_mx/` (Arca, Bepensa, Femsa, Rica, Colima,
CDF y Nogales/BRN). Escrito con las plantillas T1 (tarea puntual) y T17 (errores ERROR · WHY · FIX) de
`harness-prompting`.

---

## PROMPT

```text
Tarea: inventario de clients bottler por embotelladora con el comando `inventario` de davinci (una sola corrida).

### Parámetros
- país: mx
- embotelladoras: arca,bepensa,femsa,rica,colima,cdf   (las de SIN_DATOS, p. ej. Nogales/BRN, salen siempre)

### Qué quiero por embotelladora
Solo PdV con lat/long: ¿tiene moderno?, ¿tiene tradicional?, fecha del dato, path y un JSON corto de cómo se
distribuye por canal y subcanal.

### Contexto que no está en el código
- Metodología, bases elegidas y trampas: skill `dwh-navegacion` → `clientes-mx.md`, sección "Inventario de clients
  bottler". Léela antes de correr.
- "Nogales" junto a otras embotelladoras = la embotelladora BRN (norte de Sonora), sin datos en el blob; no es el
  municipio. Si otro nombre puede ser lugar o embotelladora, resuélvelo con esa sección o pregunta una vez.
- Base principal de cada canal = la que más PdV con lat/long trae (no la más nueva).

### Hecho significa (cada punto con su comando)
1. La corrida termina con "VERIFICACIÓN OK" (código 0):
   uv run python -m src.main inventario --pais mx --embotelladores <lista>
   Si imprime líneas "ERROR: … · WHY: … · FIX: …", aplica el FIX (normalmente en src/config/inventario.BASES) y vuelve
   a correr. Máximo 2 intentos; si sigue fallando, para y reporta el error tal cual.
2. Las pruebas siguen pasando: uv run python -m unittest discover -s tests -t .
3. Existen outputs/<AAAAMMDD>_clients_bottler_mx/clients_bottler_mx.xlsx y clients_bottler_mx.json.

### Antes de correr (solo si pasaron semanas desde la última base)
Mira si hay una base más nueva con pos_id + lat/long + canal: el manifiesto data/rastreo/mx/oxxo/manifiesto.json o
las carpetas drop_zone/ko/mx/<emb>/ listadas nivel por nivel (nunca el contenedor entero). Si la hay, agrega UNA
entrada en src/config/inventario.BASES con su regla de canal; no escribas código nuevo.

### No tocar
src/tools/*, otras skills, outputs anteriores. Nada se sube al blob (solo lectura). Sin commits.

### Al terminar
Responde con la tabla del Resumen, el JSON de cada embotelladora (del .json), la línea de verificación y lo que quedó
POR VERIFICAR (moderno "inferido", Rica "minisuper y conveniencia"). Nunca 0 donde no hay dato: "No hay datos" con
la razón. Si agregaste una base o aprendiste algo nuevo, anótalo en clientes-mx.md (sección del inventario).
```

---

## Quién juzga

El "hecho" lo decide `inventario.verificar()` (determinista y probado en `tests/test_arnes.py`, clase `Inventario`),
no el agente. Para una segunda mirada, pide un subagente revisor con contexto fresco (plantilla T11 de
`harness-prompting`) que compare la hoja Resumen con "Bases revisadas" y el JSON.
