# Historial

Registro del desarrollo hasta la 1.0. No hace falta para usar ni continuar el proyecto: lo vigente está en [DESARROLLO.md](../DESARROLLO.md) y [ROADMAP.md](../../ROADMAP.md).

- CONTINUIDAD.md: decisiones y detalles técnicos de cada bloque, lo más reciente arriba.
- ROADMAP.md: plan original.
- PRUEBAS_*.md: qué se comprobó en cada bloque y cómo.
- PMNEXT_SCHEMA_3.md: uno de los primeros formatos de archivo.

Estos documentos conservan los nombres de su momento. El 24 de diciembre de 2026 se reordenaron las carpetas:

| Antes | Ahora |
|---|---|
| docs/PRUEBAS_EJECUTABLE.md | docs/EMPAQUETADO.md |
| docs/PRUEBAS_IMPORTACION.md | docs/IMPORTACION.md |
| research/promodel/specifications/MOD_FORMAT.md | docs/FORMATO_MOD.md |
| research/promodel/samples y exports | tests/muestras |
| assets/icons/ProModelNext.ico | Empaquetado/ProModelNext.ico |
| examples | src/promodel_next/ayuda/ejemplos |
| scripts/capturas_manual.py | Empaquetado/capturas_manual.py |
| docs/ROADMAP.md | ROADMAP.md, resumido |

Se retiraron las herramientas de research, que ya forman parte de la app, scripts/cierre_vb20.py, PROMPT_CLAUDE.md y txt_parser.py, sin uso. Siguen en el historial de Git, hasta el commit 109a30b.

Las pruebas pasaron a nombrarse por tema:

| Antes | Ahora |
|---|---|
| test_motor01.py | test_motor_agenda.py |
| test_motor02.py | test_motor_colas.py |
| test_motor03.py | test_ui_simulacion.py |
| test_motor04.py | test_motor_traza.py |
| test_motor05.py | test_ui_progreso.py |
| test_motor06.py | test_ui_animacion.py |
| test_motor07.py | test_motor_rutas.py |
| test_motor08.py | test_motor_movimiento.py |
| test_motor09.py | test_ui_indicadores.py |
| test_motor091.py | test_ui_animacion_en_vivo.py |
| test_motor092.py | test_ui_animacion_final.py |
| test_motor093.py | test_ui_animacion_reloj.py |
| test_motor094.py | test_ui_animacion_ajuste.py |
| test_motor10.py | test_motor_recursos.py |
| test_motor11.py | test_motor_get_free.py |
| test_motor12.py | test_motor_distribuciones.py |
| test_motor12_1.py | test_ui_distribuciones.py |
| test_motor13.py | test_motor_interbloqueos.py |
| test_motor14.py | test_motor_variables.py |
| test_motor15.py | test_motor_condiciones.py |
| test_motor16.py | test_motor_redes.py |
| test_motor17.py | test_motor_moviles.py |
| test_motor18.py | test_motor_turnos.py |
| test_motor19.py | test_motor_escenarios.py |
| test_rendimiento.py | test_motor_rendimiento.py |
| test_reloj.py | test_motor_reloj.py |
| test_alpha1.py | test_ui_inicio.py |
| test_alpha2.py | test_lienzo_textos.py |
| test_alpha3.py | test_motor_integracion.py |
| test_alpha4.py | test_ciclos_excel_y_respaldo.py |
| test_beta3.py | test_regresiones.py |
| test_builder.py | test_datos_formularios.py |
| test_catalog_numbers.py | test_tablas_numeros.py |
| test_catalog_ui.py | test_tablas_edicion.py |
| test_row_guard.py | test_tablas_filas.py |
| test_flow19.py | test_tablas_arribos_y_rutas.py |
| test_canvas10.py | test_lienzo_herramientas.py |
| test_canvas11.py | test_lienzo_estampar.py |
| test_canvas13.py | test_lienzo_mover.py |
| test_canvas14.py | test_lienzo_capas.py |
| test_canvas15.py | test_ui_ventana.py |
| test_canvas16.py | test_lienzo_componentes.py |
| test_canvas17.py | test_lienzo_deshacer.py |
| test_canvas18.py | test_lienzo_tarjetas.py |
| test_redimensionar.py | test_lienzo_ocho_puntos.py |
| test_composer08.py | test_lienzo_puntos_de_entidad.py |
| test_composer18.py | test_lienzo_editor.py |
| test_vb21.py | test_lienzo_decoraciones.py |
| test_figures07.py | test_figuras_archivos.py |
| test_figures96.py | test_figuras_biblioteca.py |
| test_gallery.py | test_figuras_galeria.py |
| test_identity.py | test_datos_identificadores.py |
| test_project.py | test_datos_proyecto.py |
| test_workspace.py | test_datos_posiciones.py |
| test_importers.py | test_importar_lectores.py |
| test_importacion.py | test_importar_revision.py |
| test_importacion_completa.py | test_importar_completo.py |
| test_velocidad.py | test_ui_velocidad.py |
| test_vb20.py | test_ui_modos.py |
| test_vb20_1.py | test_ui_modo_grafico.py |
| test_vb22.py | test_ui_atajos.py |
