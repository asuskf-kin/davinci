# Decisiones

Lo que no se ve en el código y la compactación de una sesión pierde (plantilla T7 de `harness-prompting`). La más
nueva arriba. Las reglas firmes del usuario están en `.claude/CLAUDE.md`; aquí va el porqué de decisiones puntuales.

## 2026-12-23: se aplica la auditoría de prompts solo dentro del proyecto
- Motivo: el usuario aprobó el diff propuesto y lo lleva a un PR. Los cambios de `~/.claude` quedan fuera porque afectan a
  todos sus proyectos y no entran en el repo.
- Hook de Mérida vs CDMX = PdV (3.9×) y crecimiento (−22.0% vs −13.7%). Rechazado: revenue por tienda compradora, porque
  suma 11 meses en Mérida y 12 en CDMX.
- Pendiente de decidir: copias duplicadas de `ponytail`, `buenas-practicas-claude-code` y `harness-prompting`, y las
  contradicciones de marca en `brand-guidelines-kin`.

## 2026-12-02: Embonor Chile = ¿Moderno? 0 y "comer y beber" aparte del tradicional
- Motivo: Embonor solo etiqueta TRADICIONAL y COMER Y BEBER en todas sus bases; no hay cadenas. El 0 es del dato.
  Comer y beber (on premise) se muestra en su propia columna para no inflar "tradicional".
- Coordenadas sin punto decimal (Base Clientes oct-2025) se reescalan entre 1e6: es formato, no estimación.

## 2026-12-01: moderno de CDF = todos los subcanales de cadena
- Motivo: CDF no trae etiqueta moderno/tradicional; contar solo "CADENA TIENDAS CONVE" (3,910) dejaba fuera farmacias,
  súper, minisúper, hiper, bodegas y club de precios de cadena (5,266 en total). Sigue siendo **inferido**.
- Alternativa rechazada: solo conveniencia (subestimaba el moderno 26%).
- Además: `ko-raw-data/cdf_mexico/geodata/mexico_cdf_clean.csv` es Dataplor (proveedor), no clientes de CDF.

## 2026-11-24: comando `inventario` con bases fijas en config, no descubrimiento automático
- Motivo: el usuario quiere que otra persona reproduzca el inventario sin esta sesión. Con las bases en
  `src/config/inventario.BASES` el resultado es el mismo cada vez y se revisa en un solo archivo.
- Alternativa rechazada: recorrer el blob en cada corrida (lento, frágil, y elige bases distintas según el día).
- Restricción: si llega un archivo nuevo hay que agregarlo a mano (docs/inventario-clients-bottler.md §3.4).

## 2026-11-24: base principal por canal = la que más PdV con lat/long trae
- Motivo: el extracto NSR de Arca (2026-09-24) es más nuevo que la maestra (2026-07-02) pero solo trae 839
  tradicionales con coordenada contra 261,948.
- Alternativa rechazada: "la más reciente" (daba Arca tradicional = 839).

## 2026-11-24: el "hecho" del inventario lo decide `verificar()`, no el agente
- Motivo: práctica de harness (quien hace no se califica). Errores con formato ERROR · WHY · FIX y salida 1.
- Alternativa rechazada: QA visual del PNG como única comprobación.

## 2026-11-24: "Nogales" junto a otras embotelladoras = la embotelladora BRN
- Motivo: el usuario lo aclaró con el mapa de embotelladoras de Coca-Cola en México. BRN atiende el norte de Sonora
  (Nogales, Agua Prieta, Cananea, Magdalena) y no tiene datos en ninguno de los 49 contenedores.
- Alternativa rechazada: interpretarlo como municipio (primer entregable, `outputs/20261124_clientes_nogales_mx/`).
- Lección: si un nombre puede ser lugar o embotelladora, resolverlo con el mapa o preguntar una vez.

## 2026-11-19/24: `rastreo` e `inventario` leen drop_zone y legado (excepción a "de bronze para arriba")
- Motivo: pedido explícito del usuario para inventariar fuentes; son conteos de inventario, no análisis.
- Restricción: solo lectura; nunca subir nada. `evaluar` y `cadenas` siguen de bronze para arriba.

## 2026-11-19: variantes de OXXO solo cuentan con pista del canal
- Motivo: revisado con los datos, "MINI SUPER OXX", "MISCELANEA OXXXO", "MOXXO" son tiendas de barrio que imitan el nombre.
- Alternativa rechazada: contar toda variante a una letra de distancia.

## 2026-11-19: `cadenas.clasificar` exige alias exacto al juntar palabras y largo ±1 en el aproximado
- Motivo: "SUPER AMAYA" se contaba como Walmart (SUPERAMA) y "COSTO" como Costco.
- Pendiente: `SUPER\s?CENTER` (regla del Excel de referencia de Femsa) sigue contando "SUPER CENTER" sin marca como Walmart.
