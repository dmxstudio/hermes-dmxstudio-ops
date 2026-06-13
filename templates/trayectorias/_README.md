# Banco de trayectorias

Ejecuciones **exitosas** del estudio: qué tarea fue, qué enfoque funcionó y el aprendizaje reutilizable. Es la "experiencia" que vuelve senior a los agentes — ante una tarea nueva, un perfil recupera trayectorias similares antes de abordarla.

- Se ingesta al dataset Cognee `estudio_trayectorias` con `~/estudio-cognee/ingest-trajectories.sh`.
- El agente recupera con `mcp_cognee_search(query, datasets='estudio_trayectorias')`.
- Una trayectoria = una nota. Se escribe cuando una tarea se **aprueba/cierra** (captura deliberada, NADA automático — regla del incidente).
- Las notas con `seed: true` son ejemplos sintéticos / plantillas; se reemplazan por trayectorias reales y se pueden podar.

## Relación con GEPA (mes 2)
Este banco es también el **dataset de entrenamiento** de GEPA: trayectorias aprobadas + el feedback de los rechazos → GEPA optimiza los prompts/SOULs. El banco se llena trabajando; cuando haya masa crítica (~20 por rol), GEPA tiene con qué entrenar.

## Formato de una trayectoria
Frontmatter (`dataset`, `rol`, `tarea`, `resultado`, `tags`) + secciones: Contexto · Enfoque que funcionó · Resultado · Aprendizaje reutilizable · Cuándo consultar.
