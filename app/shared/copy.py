"""Textos de la operación. Los templates no escriben jerga suelta (Plan 18)."""

from __future__ import annotations

from typing import Any

FORBIDDEN_TERMS: tuple[str, ...] = (
    "modelo",
    "algoritmo",
    "prediccion",
    "probabilidad",
    "inferencia",
    "cuantil",
    "percentil",
    "recall",
    "precision",
    "f1",
    "rmse",
    "mae",
    "mase",
    "dataset",
    "entrenamiento",
    "staging",
    "production",
    "threshold",
    "lead time",
    "ml",
    "machine learning",
    "ia",
    "transformer",
    "lstm",
    "tft",
    "etl",
    "json",
    "api",
    "id",
)

STATUS_WORD = {
    "normal": "Normal",
    "vigilar": "Vigilar",
    "actuar": "Actuar ya",
    "evacuar": "Evacuar",
    "sin_datos": "Sin datos",
    "NORMAL": "Normal",
    "PRECAUCION": "Vigilar",
    "ALERTA": "Actuar ya",
    "CRITICO": "Evacuar",
}

STATUS_ICON = {
    "normal": "st_normal",
    "vigilar": "st_vigilar",
    "actuar": "st_actuar",
    "evacuar": "st_evacuar",
    "sin_datos": "st_sin_datos",
}

NAV = {
    "hoy": "Hoy",
    "avisos": "Avisos",
    "zonas": "Zonas y sensores",
    "historial": "Historial",
    "informes": "Informes",
    "resumen": "Resumen para gerencia",
    "confiabilidad": "Qué tan bien avisa Vigía",
    "cargar": "Cargar datos",
    "calidad": "Calidad de los datos",
    "ajustes": "Límites de seguridad",
    "laboratorio": "Laboratorio",
    "equipo": "Personas",
    "contactos": "Contactos de emergencia",
    "pantallas": "Pantallas de sala",
    "bitacora": "Registro de actividad",
    "ayuda": "Ayuda",
    "cuenta": "Mi cuenta",
    "salir": "Salir",
    "mas": "Más",
    "menu": "Abrir menú",
    "cerrar_menu": "Cerrar menú",
    "saltar": "Saltar al contenido",
    "volver": "Volver",
}

NAV_GROUP = {
    "turno": "El turno",
    "informes": "Informes",
    "datos": "Datos y ajustes",
    "admin": "Administración",
}

PDF_AVISOS_TITLE = "Avisos del periodo"
PDF_AVISOS_EMPTY = "En este periodo no hubo avisos."
PDF_AVISOS_COUNT = "En este periodo hubo {n} avisos."
PDF_GERENCIA_TITLE = "Resumen para gerencia"
PDF_GERENCIA_LEAD = "Así estuvo la mina entre {inicio} y {fin}."
PDF_CONFIABILIDAD_TITLE = "Confiabilidad"
PDF_CONFIABILIDAD_LEAD = "Estas cifras salen de los avisos ya evaluados. No reemplazan el criterio del turno."
PDF_GAS_TITLE = "Comportamiento de {gas}"
PDF_BY_LEVEL = "Avisos por nivel"
PDF_BY_ZONE = "Avisos por zona"
PDF_BY_EQUIPO = "Avisos por equipo"
PDF_BY_GAS = "Lecturas por gas"
PDF_DETAIL = "Detalle"
PDF_CLOSE_TIME = "Tiempo medio de cierre"
PDF_TOTAL = "Total de avisos"
PDF_NO_CLOSE = "Sin cierres en el periodo"
PDF_SERIES = "Serie del periodo"
PDF_ON_TIME = "A tiempo"
PDF_MISSED = "Omitidos"
PDF_UNNECESSARY = "Innecesarios"
PDF_SAMPLE = "Avisos evaluados"
PDF_HOURS = "{n} h"

BRAND = "Vigía"
BRAND_SUB = "Gases en la mina"
ASK = "Preguntar"
ASK_WELCOME = "Pregúntame por los gases, los avisos o cómo usar Vigía. Los datos llegan hasta el {fecha}."
ASK_OFFLINE = "El asistente no está disponible sin conexión. Puedes usar los filtros de cada pantalla."
ASK_EMERGENCY = (
    "Si hay una emergencia, activa ya el protocolo de la mina y avisa al supervisor de turno. "
    "Este asistente no reemplaza la comunicación de emergencia."
)
ASK_OFF_TOPIC = (
    "Solo puedo ayudarte con información de los gases, los avisos, los informes y el uso de Vigía. "
    "¿Qué necesitas consultar?"
)
ASK_SAFETY = (
    "No puedo decidir si es seguro entrar. Esa decisión es del supervisor de turno con la medición en sitio."
)
ASK_PROTOCOL = "Sigue el protocolo de seguridad de la mina."
ASK_SOURCES = "De dónde sale esta respuesta"
ASK_WORKING = "Consultando datos…"
ASK_USEFUL = "¿Te sirvió?"
ASK_HISTORIC = "Es una revisión histórica, no la situación en vivo."
ASK_LIVE = "Esto corresponde a los datos en vivo."
ASK_DENIED = "No puedes consultar eso con tu rol."
NO_MODEL = "Por ahora mostramos solo lo que marcan los sensores"
NO_FORECAST = NO_MODEL
CHART_EMPTY = "Este sensor no tiene lecturas en este periodo"
CHART_EMPTY_LEAD = "Aún no hay cifras de anticipación para graficar"
CHART_EMPTY_GENERIC = "No hay datos para este gráfico"
CHART_ERROR = "No pudimos cargar el gráfico. Intenta de nuevo"
CHART_RETRY = "Reintentar"
LAB_BADGE = "Área técnica"
LOGIN_TITLE = "Ingresar"
LOGIN_SUB = "Saber a tiempo qué pasa con los gases en la mina."
LOGIN_HINT = "Usa el correo con el que te invitaron."
LOGIN_STATUS = "El sistema está funcionando y recibe datos"
MINE_LABEL = "Caso de estudio · Cundinamarca"
LOGIN_CTA = "Ingresar"
FORGOT = "¿Olvidaste tu contraseña?"
LOGIN_BAD = "El correo o la contraseña no coinciden. Revisa e intenta de nuevo."
LOGIN_LOCKED = "Por seguridad bloqueamos el acceso por 15 minutos. Si necesitas entrar ya, contacta al administrador."
LOGIN_TOTP = "Escribe el código de 6 dígitos de tu aplicación de autenticación"
KEEP_SESSION = "Mantener la sesión durante mi turno"
SHOW_PASSWORD = "Mostrar"
EMPTY_SENSORS_TITLE = "Aún no hay equipos con lecturas"
EMPTY_SENSORS_TEXT = "Cuando lleguen lecturas de un detector, aquí veremos cada gas de ese equipo."
EMPTY_ALERTS_TITLE = "No hay avisos abiertos"
EMPTY_ALERTS_TEXT = "Si algo cambia, aparecerá aquí con qué hacer."
ACK = "Ya lo vi"
RESOLVE = "Cerrar aviso"
BACK_HOME = "Volver al inicio"
TECHNICAL_NOTE = "Área técnica. Aquí se usan términos de ciencia de datos."
TECH_LABEL = "Técnico"

PAGE_PURPOSE = {
    "avisos": "Aquí ves lo que necesita atención y marcas lo que ya revisaste.",
    "zonas": "Elige una zona para ver cómo van sus gases ahora y en los próximos minutos.",
    "informes": "Descarga un resumen en PDF o Excel para el equipo o para gerencia.",
    "ajustes": "Estos valores deciden cuándo Vigía muestra Vigilar, Actuar ya o Evacuar.",
    "historial": "Aquí revisas cómo estuvieron los gases en los días anteriores.",
    "confiabilidad": "Aquí ves si Vigía avisó a tiempo cuando la situación era peligrosa.",
    "resumen": "Cifras del periodo para contarle a gerencia cómo estuvo la mina.",
    "cargar": "Sube el archivo de lecturas para que Vigía pueda mostrar la mina.",
    "calidad": "Revisa si las lecturas llegan completas y sin problemas.",
    "equipo": "Invita a las personas del turno y define qué puede hacer cada una.",
    "contactos": "Personas a las que Vigía avisa cuando hay una situación grave.",
    "pantallas": "Pantallas de la sala de control que muestran la mina sin iniciar sesión.",
    "bitacora": "Quién ingresó, quién vio avisos y quién cambió límites.",
    "ayuda": "Guías cortas para leer Vigía en el turno.",
    "cuenta": "Tu nombre, tu contraseña y si quieres el modo noche o avisos con sonido.",
    "laboratorio": "Área técnica para comparar y revisar modelos con datos reales.",
}

LEGEND = {
    "normal": "Todo dentro de lo esperado.",
    "vigilar": "Está subiendo. Mantente atento.",
    "actuar": "Se espera que llegue al límite pronto. Sigue el protocolo.",
    "evacuar": "Nivel peligroso. Saca al personal de la zona.",
    "sin_datos": "El sensor no envía lecturas. No sabemos cómo está.",
}

EMPTY = {
    "hoy_avisos_title": "No hay avisos abiertos",
    "hoy_avisos_text": "La mina está tranquila. Si algo cambia, aparecerá aquí con qué hacer.",
    "hoy_sensores_title": "Todavía no llegan lecturas",
    "hoy_sensores_text": "Cuando los detectores envíen datos, aquí verás cada zona. Avísale al administrador si esperabas verlas.",
    "avisos_filtros_title": "Ningún aviso coincide",
    "avisos_filtros_text": "Prueba con otro nivel o con todas las zonas.",
    "avisos_filtros_action": "Quitar filtros",
    "informes_title": "Aún no has generado informes",
    "informes_text": "Elige un tipo y un periodo a la izquierda. El primero tarda unos segundos.",
    "tabla": "No hay nada en esta lista todavía.",
    "ayuda_title": "No encontramos esa búsqueda",
    "ayuda_q_title": "No encontramos «{q}»",
    "ayuda_text": "Prueba con otra palabra, por ejemplo aviso o límite.",
    "ayuda_action": "Ver todas las guías",
    "avisos_cerrados_title": "Aún no hay avisos cerrados",
    "avisos_cerrados_text": "Cuando cierres un aviso, quedará aquí con su nota.",
    "sensor_periodo_title": "Este sensor no tiene lecturas entre {desde} y {hasta}",
    "sensor_periodo_text": "Su última lectura fue el {fecha}.",
    "sensor_periodo_action": "Ver ese día",
    "confiabilidad_title": "Aún no hay suficientes situaciones para medir",
    "confiabilidad_text": "Necesitamos al menos {n} situaciones evaluadas. Llevamos {k}.",
    "historial_title": "No hay lecturas guardadas todavía",
    "historial_text": "El historial se llena con cada carga de datos.",
    "historial_action": "Cargar datos",
    "bitacora_title": "Sin actividad en este periodo",
    "bitacora_text": "Aquí queda quién ingresó, quién vio y cerró avisos, y quién cambió límites.",
    "cargar_title": "Aún no has cargado archivos",
    "cargar_text": "Cuando cargues el primer archivo del detector, aquí verás cómo quedó.",
}

ERRORS = {
    "network_title": "Sin conexión con Vigía",
    "network_text": "Lo que ves puede estar desactualizado. Vigía vuelve a intentar cada 30 s.",
    "network_action": "Reintentar ahora",
    "fragment_title": "No pudimos actualizar esta parte",
    "fragment_text": "El resto de la pantalla sigue funcionando.",
    "fragment_action": "Reintentar",
    "session_title": "Tu sesión terminó",
    "session_text": "Vuelve a ingresar para seguir donde ibas.",
    "session_action": "Ingresar",
    "forbidden_title": "Esta pantalla no es para tu rol",
    "forbidden_text": "Si la necesitas para tu trabajo, pídele acceso a quien administra las personas.",
    "forbidden_action": "Volver a Hoy",
    "not_found_title": "No encontramos esa página",
    "not_found_text": "Puede que el enlace sea viejo o que el aviso ya no exista.",
    "not_found_action": "Ir a Hoy",
    "server_title": "Algo falló en Vigía",
    "server_text": "Ya quedó registrado. Si se repite, avísale al administrador con la hora.",
    "server_text_at": "Ya quedó registrado. Si se repite, avísale al administrador con la hora: {hora}.",
    "server_action": "Volver a intentar",
    "not_found_help": "Buscar en Ayuda",
    "chart_title": "No pudimos dibujar el gráfico",
    "chart_text": "Las lecturas siguen en la tabla de abajo.",
    "chart_action": "Reintentar",
    "report_failed_title": "No pudimos preparar el informe",
    "report_failed_text": "Prueba con un periodo más corto o vuelve a intentar en un momento.",
    "report_failed_action": "Volver a intentar",
    "report_empty_title": "No hay datos en ese periodo",
    "report_empty_text": "Elige otras fechas.",
    "report_empty_range": "Elige otras fechas. Hay lecturas entre {desde} y {hasta}.",
    "report_empty_action": "Usar esas fechas",
    "upload_type_title": "Ese archivo no se puede cargar",
    "upload_type_text": "Usa un archivo Excel (.xlsx) o CSV exportado del detector.",
    "upload_type_action": "Ver ejemplo de archivo",
    "upload_columns_title": "Al archivo le faltan columnas",
    "upload_columns_text": "Necesitamos: fecha y hora, sensor, gas y valor. Faltan: {faltan}.",
    "upload_columns_action": "Descargar plantilla",
    "upload_size_title": "El archivo pesa más de {max} MB",
    "upload_size_text": "Divide el archivo por meses y cárgalos por separado.",
    "form_required": "Escribe {campo}.",
    "form_date_range": "La fecha final debe ser después del {desde}.",
    "validation_text": "Revisa los campos marcados y vuelve a intentar.",
    "ack_failed_title": "No se guardó Ya lo vi",
    "ack_failed_text": "Revisa la conexión y vuelve a tocar el botón.",
    "ack_failed_action": "Reintentar",
    "resolve_failed_title": "No se cerró el aviso",
    "resolve_failed_text": "Revisa la conexión y vuelve a intentar. La nota que escribiste sigue ahí.",
    "sessions_failed_title": "No pudimos cargar las sesiones",
    "sessions_failed_text": "Revisa la conexión y vuelve a abrir Mi cuenta.",
    "sessions_failed_action": "Reintentar",
    "request": "No pudimos completar la solicitud. Revisa la conexión y vuelve a intentar.",
}

SUPPORT_NOTE = (
    "Vigía es una herramienta de apoyo: ayuda a ver y anticipar, pero no reemplaza "
    "el detector personal ni los procedimientos de la mina."
)
LOGIN_CLAIM = "Información a tiempo para cuidar a las personas y al entorno."
LAST_UPDATED = "Actualizado por última vez a las {hora}"

FRESHNESS = {
    "none": "Sin lecturas todavía",
    "fresh_one": "Datos de hace 1 min",
    "fresh": "Datos de hace {n} min",
    "late": "Datos con retraso: última lectura hace {n} min",
    "stale": (
        "No llegan datos desde hace {n} min. "
        "Lo que ves puede no ser la situación actual. Revisa la conexión de los sensores."
    ),
}

BUSY = {
    "saving": "Guardando…",
    "loading": "Cargando…",
    "sending": "Enviando…",
    "acknowledging": "Marcando como visto…",
    "closing": "Cerrando aviso…",
    "preparing_report": "Preparando informe…",
    "uploading": "Cargando archivo…",
    "signing_in": "Ingresando…",
}

DONE = {
    "ack_ok": "Marcado como visto",
    "resolve_ok": "Aviso cerrado",
    "report_ready": "Informe listo",
    "limit_saved": "Límite guardado",
    "saved": "Cambios guardados",
    "invited": "Invitación enviada",
    "revoked": "Pantalla revocada",
    "deactivated": "Persona desactivada",
}

ACTIONS = {
    "cancel": "Cancelar",
    "confirm": "Confirmar",
    "close": "Cerrar",
    "dismiss": "Cerrar mensaje",
    "retry": "Reintentar",
    "show": "Mostrar",
    "hide": "Ocultar",
    "today": "Hoy",
    "days_7": "7 días",
    "days_30": "30 días",
    "days_90": "90 días",
    "previous": "Anteriores",
    "next": "Siguientes",
    "back": "Volver",
    "apply": "Ver",
    "clear_filters": "Quitar filtros",
    "filter": "Filtrar",
    "upload": "Cargar",
    "invite": "Invitar persona",
    "add_contact": "Agregar contacto",
    "connect_screen": "Conectar pantalla",
    "download_report": "Descargar informe para gerencia",
    "all": "Todos",
    "all_zones": "Todas las zonas",
    "hours_24": "24 h",
    "period": "Periodo",
    "level": "Nivel",
    "zone": "Zona",
    "origin": "Origen",
    "search": "Buscar",
}
PAGE_OF = "Página {n} de {total}"

CONFIRM = {
    "resolve_title": "Cerrar aviso",
    "resolve_text": "Escribe qué se revisó y qué se hizo. La nota queda en el registro del aviso.",
    "resolve_evacuar_text": (
        "¿Cerrar el aviso de Evacuar en {zona}? Confirma que la zona ya está ventilada y medida en sitio."
    ),
    "note_label": "Nota de cierre",
    "note_help": "Qué se revisó y qué se hizo.",
    "note_required": "Escribe la nota de cierre.",
    "limit_title": "Cambiar límite",
    "limit_text": "{gas}: {nivel} pasa de {antes} a {despues}.",
    "limit_who": "El cambio queda registrado a nombre de {nombre}.",
    "revoke_title": "Revocar pantalla de sala",
    "revoke_text": "La pantalla dejará de mostrar la mina. Para usarla otra vez hay que vincularla de nuevo.",
    "deactivate_title": "Desactivar a esta persona",
    "deactivate_text": "{nombre} no podrá ingresar a Vigía. Puedes activarla de nuevo después.",
}

MOTION = {
    "reduce_label": "Reducir animaciones",
    "reduce_help": "Quita los movimientos decorativos. Los avisos se siguen viendo igual.",
}

KPI_DELTA = {
    "less": "{n} menos que {ref}",
    "more": "{n} más que {ref}",
    "same": "Igual que {ref}",
}

UPLOAD_DROP = "Arrastra aquí el archivo del detector o elígelo"

ALERT_DETAIL = {
    "timeline": "Línea de tiempo",
    "created": "Creado",
    "seen_by": "Visto por {nombre}",
    "someone": "alguien del equipo",
    "closed": "Cerrado",
    "source_title": "De dónde sale este aviso",
    "source": "Origen: {archivo}",
    "source_accordion": "De dónde sale este aviso",
}

REPORTS_UI = {
    "generate": "Generar",
    "preview_title": "Vista previa",
    "pick_type": "Tipo de informe",
    "type_alertas": "Avisos del periodo",
    "type_alertas_help": "Listado de avisos con nivel, zona y tiempo hasta cerrar.",
    "type_ejecutivo": "Resumen para gerencia",
    "type_ejecutivo_help": "Cifras del periodo, comparación y zonas que más avisaron.",
    "type_confiabilidad": "Qué tan bien avisa Vigía",
    "type_confiabilidad_help": "Avisos a tiempo y situaciones que no alcanzó a anticipar.",
    "period_label": "Periodo",
    "period_7": "7 días",
    "period_30": "30 días",
    "period_month": "Este mes",
    "period_custom": "Personalizado",
    "from": "Desde",
    "to": "Hasta",
    "download_pdf": "Descargar PDF",
    "download_xlsx": "Descargar Excel",
    "generated_title": "Informes anteriores",
    "col_type": "Tipo",
    "col_period": "Periodo",
    "col_date": "Fecha",
    "col_action": "Descargar",
    "preparing": "Preparando el informe…",
    "ready": "Listo. Descargando…",
}

PROFILE_UI = {
    "subtitle": "Datos, contraseña, verificación en dos pasos y sesiones.",
    "tab_data": "Datos",
    "tab_security": "Seguridad",
    "tab_prefs": "Preferencias",
    "name": "Nombre",
    "email": "Correo",
    "roles": "Roles",
    "logout": "Cerrar sesión",
    "password_title": "Cambiar contraseña",
    "password_current": "Contraseña actual",
    "password_new": "Nueva contraseña",
    "password_hint": "Al menos 12 caracteres. Evita tu nombre y las claves demasiado comunes.",
    "password_save": "Actualizar",
    "must_change": "Crea tu nueva contraseña para seguir.",
    "totp_required": "Activa la verificación en dos pasos. Es obligatoria para tu rol.",
    "totp_title": "Verificación en dos pasos",
    "totp_on": "Ya está activa. Guarda los códigos de respaldo en un lugar seguro.",
    "totp_off": "Usa una aplicación de autenticación. Te pediremos un código de 6 dígitos al ingresar.",
    "totp_activate": "Activar",
    "totp_code": "Código actual",
    "totp_confirm": "Confirmar",
    "totp_add_app": "Añade esta cuenta en tu aplicación: ",
    "totp_done": "Listo. Guarda estos códigos.",
    "totp_bad_code": "Ese código no coincide.",
    "backup_title": "Códigos de respaldo (un solo uso):",
    "sessions_title": "Sesiones activas",
    "sessions_close_one": "Cerrar esta sesión",
    "sessions_close_all": "Cerrar todas",
    "sessions_empty": "No hay otras sesiones activas.",
    "theme_label": "Tema",
    "theme_light": "Claro",
    "theme_dark": "Noche",
    "theme_auto": "Automático",
    "prefs_saved": "Preferencias guardadas en este equipo.",
}

RECOVER = {
    "title": "Recuperar contraseña",
    "new_title": "Crea una contraseña nueva",
    "hint_reset": "Elige una contraseña nueva de al menos 12 caracteres.",
    "hint_request": "Te enviaremos un enlace si el correo está en el sistema.",
    "email": "Correo",
    "save": "Guardar",
    "send": "Enviar enlace",
    "back_login": "Volver a ingresar",
}

INVITE = {
    "title": "Crea tu contraseña",
    "hint": "Mínimo 12 caracteres. Evita tu nombre y las contraseñas demasiado comunes.",
    "enter": "Entrar",
}

TURNO = {
    "title": "Revisar un turno",
    "purpose": "Avisos y lecturas de un turno pasado.",
    "date": "Fecha",
    "shift": "Turno",
    "shift_morning": "Mañana",
    "shift_afternoon": "Tarde",
    "shift_night": "Noche",
    "apply": "Ver turno",
    "alerts_title": "Avisos del turno",
    "empty_pick": "Elige una fecha con lecturas",
    "empty_pick_text": "Selecciona fecha y turno para ver qué pasó.",
    "no_alerts": "En ese turno no hubo avisos.",
    "no_data": "No hay lecturas para esa fecha. La última lectura disponible es del {fecha}.",
}

LAB_TABS = {
    "overview": "Resultados",
    "por-que-gano": "Por qué ganó",
    "contra-realidad": "Contra realidad",
    "curva": "Curva de decisión",
    "calibracion": "Calibración",
    "que-mira": "Qué mira el modelo",
    "ficha": "Ficha del modelo",
}

LAB_UI = {
    "zoo_title": "Catálogo de modelos",
    "zoo_purpose": "Métricas, umbrales thesis y estado de promoción.",
    "col_name": "Nombre",
    "col_algo": "Algoritmo",
    "col_status": "Estado",
    "col_family": "Familia",
    "col_metrics": "Métricas",
    "promote": "Promover",
    "empty": "Sin modelos registrados",
    "compare": "Comparar",
    "train": "Entrenar",
    "results": "Resultados",
}

INGENIERO_UI = {
    "title": "Datos y laboratorio",
    "purpose": "Cargas recientes y catálogo del laboratorio.",
    "loads": "Cargas",
    "models": "Modelos",
    "empty_loads": "Sin cargas",
    "empty_models": "Sin modelos",
    "readings": "lecturas",
}

HOY_GAS_COLS = ("Gas", "Ahora", "En 12 min", "Estado")

HELP = {
    "search_label": "Buscar en el manual",
    "search_button": "Buscar",
    "no_pages": "Todavía no hay páginas para tu rol.",
    "guides": "Guías",
    "faq_title": "Preguntas frecuentes",
    "faq_q1": "¿Qué significan Normal, Vigilar, Actuar ya y Evacuar?",
    "faq_a1": "Son los niveles de la situación del gas. Cada uno tiene un color, un ícono y una acción sugerida. Abre la guía «Qué significa cada nivel» para el detalle.",
    "faq_q2": "¿Qué hago cuando aparece un aviso?",
    "faq_a2": "Lee «Qué hacer», marca «Ya lo vi» cuando lo revises y cierra el aviso cuando la zona ya esté medida y segura según el protocolo.",
    "faq_q3": "¿Vigía decide si es seguro entrar?",
    "faq_a3": "No. Vigía apoya la lectura; la decisión es del supervisor de turno con la medición en sitio.",
    "levels_guide": "Qué significa cada nivel",
    "levels_slug": "niveles",
}

AVISOS_UI = {
    "open": "Abiertos",
    "seen": "Vistos",
    "closed": "Cerrados",
    "historic": "Históricos: no son del turno de hoy",
    "origin_live": "En vivo",
    "origin_historic": "Histórico",
    "tab_aria": "Estado de avisos",
}

ZONAS_UI = {
    "attention_only": "Solo las que necesitan atención",
    "sensors_count": "{n} detectores",
    "tab_gases": "Gases",
    "tab_detectors": "Detectores",
    "tab_alerts": "Avisos de la zona",
    "empty_zone": "Esta zona aún no tiene sensores",
    "empty_zone_text": "Cuando haya lecturas, el estado aparecerá aquí.",
    "detector_code": "Código",
    "gas": "Gas",
    "reading": "Lectura",
    "updated": "Última lectura",
}

SENSOR_UI = {
    "title": "{gas} en {zona}",
    "code": "Código del detector: {code}",
    "now_next": "Ahora y lo que viene",
    "readings": "Últimas lecturas",
    "col_time": "Hora",
    "col_value": "Valor",
    "data_until": "Datos hasta el {fecha}",
}

HISTORIAL_UI = {
    "pick_title": "Elige una zona para ver cómo se comportaron sus gases.",
    "pick_text": "Selecciona zona y periodo. Los avisos del periodo aparecen marcados en la serie.",
}

SALA_UI = {
    "title": "Sala de control",
    "sound_off": "Sonido para Evacuar (opcional)",
    "sound_on": "Sonido activo",
    "hint": "Pantalla de sala. El corte de la mina se actualiza solo.",
}

RESUMEN_UI = {
    "kpi_alerts": "Avisos del periodo",
    "kpi_evacuar": "Evacuar",
    "kpi_evacuar_help": "Zonas que llegaron al nivel más alto",
    "kpi_close": "Horas hasta cerrar",
    "kpi_close_help": "Tiempo medio de respuesta del personal",
    "kpi_top": "Zona con más avisos",
    "kpi_days": "Últimos {n} días",
    "ranking": "Zonas con más avisos",
    "trend": "Avisos por día",
    "no_data": "Sin datos",
}

CONFIABILIDAD_UI = {
    "pictogram_label": "De cada 10 situaciones peligrosas",
    "timely": "Avisó a tiempo",
    "lead": "Anticipación",
    "missed": "No avisadas",
    "missed_help": "Situaciones peligrosas que no se avisaron. Las mostramos para no ocultar fallos.",
    "sample": "Calculado con {n} situaciones reales.",
    "unit_min": "{n} min",
}

CARGAR_UI = {
    "recent": "Cargas recientes",
    "col_status": "Estado",
    "col_ok": "Leídas",
    "col_bad": "Con problemas",
    "col_start": "Inicio",
    "result_link": "Ver calidad de los datos",
}

CALIDAD_UI = {
    "horizon": "Horizonte que podemos mirar",
    "coverage": "Lecturas del último día",
    "issues": "Problemas detectados",
    "col_sensor": "Sensor",
    "col_readings": "Lecturas",
    "col_code": "Qué pasó",
    "col_sev": "Gravedad",
    "col_when": "Cuándo",
    "ok_sensors": "Sensores al día",
    "gap_sensors": "Sensores con huecos",
    "rejected": "Lecturas con problema",
}

LIMITS_UI = {
    "source": "Valores de referencia del Decreto 1886 de 2015",
    "col_gas": "Gas",
    "col_level": "Nivel",
    "col_value": "Valor",
    "col_metric": "Cómo se mide",
    "col_article": "Artículo",
    "col_state": "Estado",
    "undefined_title": "No definido por la norma",
    "undefined_text": "La empresa puede definirlo. Queda registrado como decisión de la empresa, no como norma.",
}

ADMIN_UI = {
    "roles_title": "Roles y permisos",
    "roles_purpose": "Qué puede hacer cada rol, en frases.",
    "roles_tech": "Matriz técnica de permisos",
    "col_person": "Nombre",
    "col_email": "Correo",
    "col_role": "Rol",
    "col_zones": "Zonas",
    "col_login": "Último ingreso",
    "col_status": "Estado",
    "col_actions": "Acciones",
    "invite_title": "Invitar",
    "invite_help": "La persona recibe un enlace para crear su contraseña. No se inventan claves a mano.",
    "invite_name": "Nombre",
    "invite_email": "Correo",
    "invite_roles": "Rol",
    "invite_sites": "Zonas",
    "invite_send": "Enviar invitación",
    "edit_role_zones": "Cambiar rol o zonas",
    "edit_help": "Elige a la persona en la tabla. Los cambios quedan en el registro de actividad.",
    "save_role": "Guardar rol",
    "save_zones": "Guardar zonas",
    "btn_role": "Rol",
    "btn_zones": "Zonas",
    "btn_unlock": "Desbloquear",
    "btn_force": "Pedir contraseña",
    "btn_off": "Desactivar",
    "contact_form": "Alta o edición",
    "contact_name": "Nombre",
    "contact_type": "Tipo",
    "contact_org": "Organización",
    "contact_email": "Correo",
    "contact_phone": "Teléfono",
    "contact_channels": "Canales",
    "contact_save": "Guardar",
    "contact_subs": "Avisos de {nombre}",
    "contact_add_sub": "Añadir",
    "contact_type_in": "Interno",
    "contact_type_out": "Externo",
    "contact_empty": "No hay contactos todavía",
    "kiosk_new": "Nueva pantalla",
    "kiosk_name": "Nombre",
    "kiosk_sites": "Zonas que muestra",
    "kiosk_create": "Crear enlace",
    "kiosk_active": "Activa",
    "kiosk_revoked": "Revocada",
    "kiosk_stale": "La pantalla de la sala no se actualiza desde hace 5 min",
    "kiosk_revoke": "Revocar",
    "kiosk_last": "Última vez vista",
    "bitacora_search": "Buscar acción",
    "bitacora_empty": "No hay movimientos con estos filtros",
    "perm_can": "Puede {accion}",
    "yes": "sí",
    "no_mark": "·",
    "more_actions": "Más acciones",
}

ORIGIN_LIVE = "en_vivo"
ORIGIN_HISTORIC = "historico"

MINE3D = {
    "list_label": "Zonas de la mina por nivel",
    "open_zone": "Abrir {zona}",
    "no_reading": "Sin lectura",
}

MINE_LEVELS = {
    "superficie": "Superficie",
    "manto1": "Manto 1",
    "manto2": "Manto 2",
}

FIRST_STEPS = {
    "title": "Primeros pasos",
    "text": "Sigue estos pasos para que el turno pueda usar Vigía.",
    "done": "Hecho",
    "pending": "Pendiente",
    "cargar": "Carga el primer archivo de lecturas",
    "limites": "Revisa los límites de cada gas",
    "equipo": "Invita a las personas del turno",
    "contactos": "Agrega los contactos de emergencia",
    "pantallas": "Conecta la pantalla de la sala de control",
}

TOUR = {
    "welcome_title": "Bienvenido a Vigía",
    "welcome_text": "Vigía te muestra cómo están los gases en la mina y te avisa antes de que lleguen al límite. Te mostramos cómo leerlo en tres pasos.",
    "start": "Empezar",
    "later": "Ahora no",
    "next": "Siguiente",
    "done": "Listo",
    "again": "Ver el recorrido otra vez",
    "operador": (
        "Esta franja resume toda la mina. Si dice Normal, no hay nada que hacer.",
        "Los colores siempre van con una palabra: Normal, Vigilar, Actuar ya, Evacuar o Sin datos.",
        "Cuando algo cambia, aparece en Avisos con qué hacer. Toca Ya lo vi para que tu equipo sepa que lo estás atendiendo.",
    ),
    "gerencia": (
        "En Resumen ves las cifras del periodo y si hubo más o menos avisos que antes.",
        "En Informes descargas ese resumen para compartirlo.",
    ),
    "analista": (
        "En Cargar datos entran las lecturas de los detectores.",
        "El Laboratorio es el área técnica. El turno no lo necesita para decidir.",
    ),
}

IDLE_TITLE = "Tu sesión se cerrará en 60 s por inactividad."
IDLE_STAY = "Seguir conectado"
IDLE_LEAVE = "Salir"
NIGHT = "Modo noche"
SOUND_ON = "Activar avisos con sonido"
FRESH_STALE_TITLE = "Sin datos"
GLANCE = "De un vistazo"
PDF_COLUMNS = ("Fecha", "Zona", "Sensor", "Nivel", "Estado")
WHAT_TO_DO = "Qué hacer"
WHY = "Por qué avisamos"
NOW_LABEL = "Ahora"
NEXT_LABEL = "En 10 min"
LIMIT_LABEL = "Límite"
MINE_NOW = "La mina ahora"
OPEN_ALERTS = "Avisos abiertos"
SEE_ALL = "Ver los avisos"
YOUR_SHIFT = "Tu turno"
HOW_TO = "Cómo usar esta pantalla"
EMAIL_LABEL = "Correo"
PASSWORD_LABEL = "Contraseña"


def status_word(level: str | None) -> str:
    if not level:
        return STATUS_WORD["sin_datos"]
    return STATUS_WORD.get(level, STATUS_WORD.get(str(level).lower(), str(level)))


def status_key(level: str | None) -> str:
    raw = (level or "sin_datos").lower()
    mapping = {
        "normal": "normal",
        "vigilar": "vigilar",
        "precaucion": "vigilar",
        "precaución": "vigilar",
        "actuar": "actuar",
        "alerta": "actuar",
        "evacuar": "evacuar",
        "critico": "evacuar",
        "crítico": "evacuar",
        "sin_datos": "sin_datos",
    }
    return mapping.get(raw, "sin_datos" if raw in {"", "none"} else raw)


def status_icon(level: str | None) -> str:
    return STATUS_ICON.get(status_key(level), "st_sin_datos")


def number_es(value: float | int | None, decimals: int = 2) -> str:
    if value is None:
        return "—"
    try:
        num = float(value)
    except (TypeError, ValueError):
        return "—"
    q = f"{num:.{decimals}f}"
    whole, frac = q.split(".")
    sign = ""
    if whole.startswith("-"):
        sign = "-"
        whole = whole[1:]
    grouped = ""
    while len(whole) > 3:
        grouped = "." + whole[-3:] + grouped
        whole = whole[:-3]
    grouped = whole + grouped
    frac = frac.rstrip("0")
    if not frac:
        return sign + grouped
    return f"{sign}{grouped},{frac}"


def possibility(p: float | None, pi: float = 0.55) -> str:
    if p is None:
        return "Sin dato"
    if p >= pi:
        return "Alta"
    if p >= pi / 2:
        return "Media"
    return "Baja"


def confidence_phrase(level: str | None) -> str:
    key = (level or "").lower()
    if key in {"alta", "high"}:
        return "Estimación muy confiable por ahora"
    if key in {"media", "medium"}:
        return "Estimación confiable por ahora"
    if key in {"baja", "low"}:
        return "Estimación poco confiable por ahora"
    return "Estimación en revisión"


def missing_since(minutes: int) -> str:
    return f"Este sensor no ha enviado datos desde hace {minutes} min"


def expected_around(value: float, unit: str = "%") -> str:
    return f"Se espera alrededor de {number_es(value)} {unit}".strip()


def range_phrase(lo: float, hi: float, unit: str = "%") -> str:
    return f"Podría estar entre {number_es(lo)} {unit} y {number_es(hi)} {unit}".strip()


def zone_reading(gas: str | None, value: str | None, unit: str | None) -> str:
    if value in (None, ""):
        return MINE3D["no_reading"]
    parts = [gas or "", str(value), unit or ""]
    return " ".join(p for p in parts if p).strip()


def kpi_delta(diff: float | int | None, ref: str) -> str:
    if diff is None:
        return ""
    if diff == 0:
        return KPI_DELTA["same"].format(ref=ref)
    key = "less" if diff < 0 else "more"
    return KPI_DELTA[key].format(n=number_es(abs(diff), 1), ref=ref)


def ahead_minutes(n: int) -> str:
    return f"En los próximos {n} minutos"


def alert_card(
    *,
    level: str,
    gas: str,
    zone: str,
    minutes: int | None,
    now_value: str,
    expected: str,
    limit: str,
    why: str,
    action: str,
    kind: str = "anticipado",
) -> dict[str, str]:
    word = status_word(level)
    if kind == "confirmado":
        headline = "El sensor ya marca un nivel por encima del límite"
    elif minutes is not None:
        headline = f"Se espera que llegue al límite en unos {minutes} minutos."
    else:
        headline = "El sistema espera un cambio en los próximos minutos."
    return {
        "title": f"{word} · {gas} · {zone}",
        "headline": headline,
        "now": f"Ahora: {now_value}",
        "expected": f"Esperado: {expected}",
        "limit": f"Límite: {limit}",
        "why": f"Por qué avisamos: {why}",
        "action": f"Qué hacer: {action}",
        "ack": ACK,
        "detail": "Ver detalle",
    }


def reliability_recall(ok: int, total: int = 10) -> str:
    return f"De cada {total} situaciones peligrosas, el sistema avisó a tiempo {ok}"


def reliability_lead(minutes: int) -> str:
    return f"Avisa en promedio {minutes} minutos antes"


def reliability_fa(n: float) -> str:
    pretty = number_es(n, 1)
    return f"{pretty} aviso innecesario por turno"


def banner_summary(n_attention: int) -> str:
    if n_attention <= 0:
        return "Todo está dentro de lo esperado"
    if n_attention == 1:
        return "Una zona necesita atención"
    return f"{n_attention} zonas necesitan atención"


def see_all_alerts(n: int) -> str:
    if n <= 0:
        return SEE_ALL
    return f"Ver los {n} avisos"


def hoy_turno_summary(open_count: int, seen_count: int) -> str:
    return f"{open_count} avisos · {seen_count} atendidos"


def hoy_ack_wait(minutes: int) -> str:
    if minutes <= 0:
        return "Marca «Ya lo vi» en cada aviso abierto."
    return f"{minutes} min hasta «Ya lo vi»"


def zone_ahead_title(site_name: str, horizon: int) -> str:
    return f"{site_name}: ahora y en los próximos {horizon} min"


def banner_sentence(
    *,
    level: str,
    zone: str | None = None,
    gas: str | None = None,
    minutes: int | None = None,
    n_attention: int = 0,
) -> str:
    key = status_key(level)
    if key == "sin_datos":
        return "No llegan datos. Lo que ves puede no ser la situación actual."
    if n_attention <= 0 or key == "normal":
        return "Todo está dentro de lo esperado. No hay nada que hacer."
    place = f"En {zone}" if zone else "En la mina"
    gas_bit = f" el {gas}" if gas else ""
    if minutes:
        return f"{place}{gas_bit} podría llegar al límite en unos {minutes} minutos."
    word = status_word(key)
    return f"{place}{gas_bit} está en {word}."


def client_strings() -> dict[str, Any]:
    """Textos para el navegador. `PG.t("errors.offline")` lee las claves anidadas."""
    return {
        "errors": {
            "offline": ERRORS["network_title"],
            "offline_text": ERRORS["network_text"],
            "offline_action": ERRORS["network_action"],
            "generic": ERRORS["request"],
            "validation": ERRORS["validation_text"],
            "http_401": ERRORS["session_title"],
            "http_401_text": ERRORS["session_text"],
            "http_401_action": ERRORS["session_action"],
            "http_403": ERRORS["forbidden_title"],
            "http_403_text": ERRORS["forbidden_text"],
            "http_404": ERRORS["not_found_title"],
            "http_404_text": ERRORS["not_found_text"],
            "http_422": ERRORS["validation_text"],
            "http_500": ERRORS["server_title"],
            "http_500_text": ERRORS["server_text_at"],
            "fragment": ERRORS["fragment_title"],
            "fragment_text": ERRORS["fragment_text"],
            "fragment_action": ERRORS["fragment_action"],
            "chart": ERRORS["chart_title"],
            "chart_text": ERRORS["chart_text"],
            "chart_action": ERRORS["chart_action"],
            "ack_failed": ERRORS["ack_failed_title"],
            "ack_failed_text": ERRORS["ack_failed_text"],
            "resolve_failed": ERRORS["resolve_failed_title"],
            "resolve_failed_text": ERRORS["resolve_failed_text"],
            "report_failed": ERRORS["report_failed_title"],
            "report_failed_text": ERRORS["report_failed_text"],
            "report_empty": ERRORS["report_empty_title"],
            "report_empty_text": ERRORS["report_empty_text"],
            "report_failed_action": ERRORS["report_failed_action"],
            "sessions_failed": ERRORS["sessions_failed_title"],
            "sessions_failed_text": ERRORS["sessions_failed_text"],
            "sessions_failed_action": ERRORS["sessions_failed_action"],
            "form_required": ERRORS["form_required"],
            "form_date_range": ERRORS["form_date_range"],
            "last_updated": LAST_UPDATED,
        },
        "alerts": {
            "ack_ok": DONE["ack_ok"],
            "resolve_ok": DONE["resolve_ok"],
            "note_required": CONFIRM["note_required"],
        },
        "profile": {
            "sessions_empty": PROFILE_UI["sessions_empty"],
            "sessions_close_one": PROFILE_UI["sessions_close_one"],
            "totp_add": PROFILE_UI["totp_add_app"],
            "totp_done": PROFILE_UI["totp_done"],
            "totp_bad": PROFILE_UI["totp_bad_code"],
        },
        "reports": {
            "ready": REPORTS_UI["ready"],
        },
        "charts": {
            "empty": CHART_EMPTY,
            "empty_lead": CHART_EMPTY_LEAD,
            "empty_generic": CHART_EMPTY_GENERIC,
        },
        "done": dict(DONE),
        "busy": dict(BUSY),
        "actions": dict(ACTIONS),
        "idle": {"title": IDLE_TITLE, "stay": IDLE_STAY, "leave": IDLE_LEAVE},
        "network_title": ERRORS["network_title"],
        "network_text": ERRORS["network_text"],
        "network_action": ERRORS["network_action"],
        "fragment_title": ERRORS["fragment_title"],
        "fragment_text": ERRORS["fragment_text"],
        "fragment_action": ERRORS["fragment_action"],
        "session_title": ERRORS["session_title"],
        "request": ERRORS["request"],
        "chart_error": CHART_ERROR,
        "chart_retry": CHART_RETRY,
        "idle_title": IDLE_TITLE,
        "idle_stay": IDLE_STAY,
        "idle_leave": IDLE_LEAVE,
        "ack_failed_title": ERRORS["ack_failed_title"],
        "ack_failed_text": ERRORS["ack_failed_text"],
    }


def audit_phrase(who: str, action: str, when: str, details: str | None = None) -> str:
    mapping = {
        "alert.acknowledge": "marcó como visto el aviso",
        "alert.resolve": "cerró el aviso",
        "ml.promote": "activó un cambio en el laboratorio",
        "ingestion.upload": "cargó datos",
        "auth.login_ok": "ingresó",
        "auth.login_fail": "intentó ingresar sin éxito",
        "auth.locked": "quedó bloqueado por intentos fallidos",
        "auth.logout": "cerró la sesión",
        "auth.password_reset_requested": "pidió restablecer la contraseña",
        "auth.password_reset_done": "cambió la contraseña con un enlace",
        "auth.totp_enabled": "activó la verificación en dos pasos",
        "auth.session_revoked": "cerró una sesión",
        "user.invited": "invitó a una persona",
        "user.invitation_accepted": "aceptó la invitación",
        "user.role_changed": "cambió el rol de una persona",
        "user.scope_changed": "cambió las zonas de una persona",
        "user.unlocked": "desbloqueó a una persona",
        "user.create": "añadió a una persona al equipo",
        "kiosk.created": "creó una pantalla de sala",
        "kiosk.revoked": "revocó una pantalla de sala",
        "threshold.changed": "cambió un límite",
    }
    if details:
        return f"{who} {details} a las {when}"
    verb = mapping.get(action, "hizo un cambio")
    return f"{who} {verb} a las {when}"


def stage_label(code: str) -> str:
    return {
        "E1": "Leyendo archivo…",
        "E2": "Revisando datos…",
        "E3": "Pasando a unidades de la mina…",
        "E4": "Marcando lecturas con problemas…",
        "E5": "Guardando lecturas…",
        "E6": "Armando la línea de tiempo…",
    }.get(code, "Trabajando…")


def g0_note(horizons: list[int]) -> str:
    hs = ", ".join(str(h) for h in horizons)
    return (
        f"Con las lecturas actuales el sistema puede mirar {hs} minutos hacia adelante. "
        "No prometemos avisos a 5 minutos hasta tener datos más seguidos."
    )


def operative_strings() -> list[str]:
    """Todas las cadenas que ve la operación (para el verificador)."""
    bag: list[str] = [
        BRAND,
        NO_MODEL,
        LOGIN_TITLE,
        LOGIN_SUB,
        LOGIN_CTA,
        FORGOT,
        LOGIN_BAD,
        LOGIN_LOCKED,
        LOGIN_TOTP,
        KEEP_SESSION,
        EMPTY_SENSORS_TITLE,
        EMPTY_SENSORS_TEXT,
        EMPTY_ALERTS_TITLE,
        EMPTY_ALERTS_TEXT,
        ACK,
        RESOLVE,
        BACK_HOME,
        *NAV.values(),
        *NAV_GROUP.values(),
        *STATUS_WORD.values(),
        *PAGE_PURPOSE.values(),
        *LEGEND.values(),
        *EMPTY.values(),
        *ERRORS.values(),
        TOUR["welcome_title"],
        TOUR["welcome_text"],
        *TOUR["operador"],
        *TOUR["gerencia"],
        *TOUR["analista"],
        IDLE_TITLE,
        SUPPORT_NOTE,
        LOGIN_CLAIM,
        LAST_UPDATED,
        UPLOAD_DROP,
        PAGE_OF,
        *BUSY.values(),
        *DONE.values(),
        *ACTIONS.values(),
        *CONFIRM.values(),
        *MOTION.values(),
        *KPI_DELTA.values(),
        *MINE3D.values(),
        *MINE_LEVELS.values(),
        *HELP.values(),
        *FRESHNESS.values(),
        *ALERT_DETAIL.values(),
        *FIRST_STEPS.values(),
        *AVISOS_UI.values(),
        *ZONAS_UI.values(),
        *SENSOR_UI.values(),
        *HISTORIAL_UI.values(),
        *SALA_UI.values(),
        *RESUMEN_UI.values(),
        *CONFIABILIDAD_UI.values(),
        *CARGAR_UI.values(),
        *CALIDAD_UI.values(),
        *LIMITS_UI.values(),
        *ADMIN_UI.values(),
        *PROFILE_UI.values(),
        *TURNO.values(),
        NIGHT,
        SOUND_ON,
        GLANCE,
        banner_summary(0),
        banner_summary(2),
        reliability_recall(9),
        reliability_lead(7),
        reliability_fa(1),
        missing_since(15),
        expected_around(0.8),
        range_phrase(0.6, 1.0),
        ahead_minutes(10),
        confidence_phrase("alta"),
        confidence_phrase("media"),
        confidence_phrase("baja"),
        g0_note([6, 12, 18]),
        "Por ahora mostramos solo lo que marcan los sensores",
        ASK,
        ASK_WELCOME,
        ASK_OFFLINE,
        ASK_EMERGENCY,
        ASK_OFF_TOPIC,
        ASK_SAFETY,
        ASK_PROTOCOL,
        ASK_SOURCES,
        ASK_WORKING,
        ASK_USEFUL,
        ASK_HISTORIC,
        ASK_LIVE,
        "Cargar datos",
        "Ya lo vi",
        "Cerrar aviso",
        "Qué hacer",
        "Por qué avisamos",
        "Zona",
        "Sensor",
        "Ahora",
        "Lo que viene",
    ]
    sample = alert_card(
        level="actuar",
        gas="Metano",
        zone="Zona",
        minutes=7,
        now_value="—",
        expected="—",
        limit="—",
        why="viene subiendo sin pausa desde hace 20 minutos",
        action="revisar la ventilación y preparar la salida del personal",
    )
    bag.extend(sample.values())
    bag.extend(stage_label(f"E{i}") for i in range(1, 7))
    return bag
