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
    "preguntar": "Preguntar",
    "tablero": "Tablero",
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
PDF_TRUNCATED = "Aquí van los {n} avisos más recientes de {total}. El Excel los trae todos."

BRAND = "Vigía"
BRAND_SUB = "Gases en la mina"
ASK = "Preguntar"
ASK_SHORTCUT = "Atajo: Control + K"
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
ASK_THINKING_SLOW = "Está tardando más de lo normal…"
ASK_STOP = "Detener"
ASK_RATE_LIMIT = "Hiciste muchas preguntas seguidas. Espera un minuto."
ASK_THANKS = "Gracias."
ASK_COPY_REPLY = "Copiar respuesta"
ASK_FOLLOW_UP = "Hacer otra pregunta sobre esto"
ASK_USEFUL = "¿Te sirvió?"
ASK_HISTORIC = "Es una revisión histórica, no la situación en vivo."
ASK_LIVE = "Esto corresponde a los datos en vivo."
ASK_DENIED = "No puedes consultar eso con tu rol."
ASK_MIC = "Dictar pregunta"
ASK_MIC_LISTENING = "Escuchando… habla ahora"
ASK_MIC_UNSUPPORTED = "Tu navegador no permite dictado; escribe la pregunta."
ASK_MIC_DENIED = "No hay permiso para el micrófono. Escribe la pregunta o actívalo en el navegador."
ASK_MIC_NOSPEECH = "No se escuchó nada. Intenta de nuevo o escribe la pregunta."
ASK_MANUAL_LINK = "Ver en la ayuda: {title}"
ASK_DOWNLOAD_PDF = "Descargar informe PDF"
ASK_DOWNLOAD_XLSX = "Descargar informe Excel"
ASK_SOURCE_LABELS = {
    "resumen_estado": "Estado de los gases",
    "buscar_avisos": "Avisos",
    "detalle_aviso": "Detalle del aviso",
    "serie_gas": "Lecturas del gas",
    "estadisticas_gas": "Estadísticas",
    "episodios": "Episodios",
    "confiabilidad": "Confiabilidad",
    "limites": "Límites de seguridad",
    "cobertura_datos": "Cobertura de datos",
    "resultados_modelos": "Resultados del laboratorio",
    "crear_grafico": "Gráfico",
    "generar_informe": "Informe generado",
    "buscar_manual": "Manual de uso",
}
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
    "preguntar": "Pregunta por gases, avisos o cómo usar Vigía. Las respuestas salen de los datos de la mina.",
    "tablero": "Revisa lecturas y avisos por fechas. Si no eliges periodo, usamos los últimos datos disponibles.",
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
    "pronostico": "Aún no hay pronóstico para este equipo. Mostramos las últimas lecturas.",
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
    "stale": "Sin datos nuevos {edad}. Lo que ves puede no ser la situación actual.",
    "stale_short": "Sin datos nuevos {edad}",
    "historical": "Datos históricos hasta el {fecha}. Las pantallas se calculan respecto a esa fecha.",
    "historical_short": "Datos hasta {fecha}",
}
SITE_DEFAULT_NAME = "Zona principal"

BUSY = {
    "saving": "Guardando…",
    "loading": "Cargando…",
    "sending": "Enviando…",
    "acknowledging": "Marcando como visto…",
    "closing": "Cerrando aviso…",
    "preparing_report": "Preparando informe…",
    "uploading": "Cargando archivo…",
    "signing_in": "Ingresando…",
    "training": "Entrenando…",
    "generating": "Generando…",
    "filtering": "Aplicando filtros…",
    "thinking": "Pensando…",
}
ASK_DISCLAIMER = "Este asistente no reemplaza la comunicación de emergencia."
ASSISTANT_UI = {
    "off": "El asistente está apagado en esta instalación. Puedes buscar en la ayuda.",
    "no_key": "El asistente necesita una clave para responder. Pide a un administrador que la configure.",
    "no_key_admin": "Pide a quien administra el sistema que configure la clave del proveedor del asistente en el archivo .env y reinicie.",
    "offline": "No pudimos conectar con el asistente. Intenta de nuevo en un momento.",
    "retry": "Reintentar",
    "expand": "Ampliar",
    "new_chat": "Nueva conversación",
}
STALE_HELP = {
    "title": "¿Qué hago si no llegan datos?",
    "step1": "Revisa la conexión del gateway o del detector.",
    "step2": "Confirma que el archivo del turno se cargó.",
    "step3": "Si puedes, carga los datos a mano.",
}

MODAL_UI = {
    "alert_quick_title": "Vista rápida del aviso",
    "see_detail": "Ver detalle completo",
    "equipo_ficha_title": "Ficha del equipo",
    "equipo_serial": "Serial",
    "equipo_last": "Última lectura",
    "equipo_history": "Ver historial",
    "equipo_alerts": "Ver avisos de este equipo",
    "level_title": "¿Qué significa {nivel}?",
    "level_thresholds": "Valores de referencia por gas",
    "level_no_thresholds": "En este nivel no hay un valor único: revisa el gas y el protocolo del turno.",
    "level_action": "Qué hacer",
    "level_who": "Quién actúa",
    "metric_goal": "Meta de la tesis",
    "metric_today_ok": "Hoy cumple la meta",
    "metric_today_miss": "Hoy aún no cumple la meta",
    "metric_today_unknown": "Aún no hay datos suficientes para evaluar",
    "metric_help_btn": "Cómo leemos esta cifra",
    "gas_info_title": "Sobre este gas",
    "gas_limits": "Límites que usa Vigía",
    "unit_label": "Unidad",
}

LEVEL_MODAL = {
    "normal": {
        "action": "Sigue el trabajo habitual y revisa que la ventilación esté encendida.",
        "who": "Operador del turno y supervisor de zona.",
    },
    "vigilar": {
        "action": "Aumenta las rondas, revisa ventilación y confirma que los detectores respondan.",
        "who": "Operador del turno avisa al supervisor.",
    },
    "actuar": {
        "action": "Aplica el protocolo de la mina: ventilar, acotar el frente y preparar la salida si empeora.",
        "who": "Supervisor de turno coordina con seguridad industrial.",
    },
    "evacuar": {
        "action": "Sacar al personal de la zona, ventilar y no reingresar hasta medir en sitio.",
        "who": "Supervisor de turno y seguridad industrial; gerencia si la situación se prolonga.",
    },
    "sin_datos": {
        "action": "Trata la zona como desconocida: no envíes personal hasta confirmar lecturas o medición manual.",
        "who": "Operador avisa a mantenimiento y al supervisor.",
    },
}

METRIC_GOALS = {
    "recall": "≥ 95 % (al menos 9 de cada 10 situaciones peligrosas avisadas a tiempo)",
    "precision": "≥ 90 % (pocos avisos innecesarios)",
    "f1": "≥ 0,92 (equilibrio entre avisar a tiempo y no molestar de más)",
    "lead": "5–10 min de anticipación",
    "close_time": "Respuesta ágil del personal (cuanto antes mejor)",
}

METRIC_HELP = {
    "recall": {
        "title": "Avisó a tiempo (recall)",
        "text": (
            "De cada diez situaciones peligrosas reales, ¿cuántas avisó Vigía antes de que la lectura "
            "llegara al límite? Es la cifra principal para la tesis."
        ),
        "unit": "proporción",
        "source": "Evaluación con avisos reales y su desenlace (alert_outcomes).",
    },
    "precision": {
        "title": "Precisión de los avisos",
        "text": (
            "Cuántos avisos fueron necesarios frente a los que resultaron innecesarios. "
            "Una precisión alta significa menos molestias al turno."
        ),
        "unit": "proporción",
        "source": "Comparación entre avisos emitidos y situaciones que no requerían actuación.",
    },
    "f1": {
        "title": "F1 (equilibrio)",
        "text": (
            "Resume en un solo número el balance entre avisar a tiempo y no generar avisos de más. "
            "Útil para comparar periodos."
        ),
        "unit": "índice 0–1",
        "source": "Combinación de recall y precisión del periodo evaluado.",
    },
    "lead": {
        "title": "Anticipación",
        "text": (
            "Minutos de margen entre el aviso anticipado y el momento en que la lectura llega al límite. "
            "La meta de la tesis está entre 5 y 10 minutos."
        ),
        "unit": "min",
        "source": "Tiempo entre emisión del aviso y cruce medido en la lectura.",
    },
    "close_time": {
        "title": "Tiempo hasta cerrar",
        "text": (
            "Cuánto tarda el personal en cerrar el aviso después de atender la zona. "
            "No es un gas: mide la respuesta humana del turno."
        ),
        "unit": "horas",
        "source": "Diferencia entre creación del aviso y cierre con nota en Vigía.",
    },
}

GAS_INFO = {
    "CH4": {
        "title": "Metano (CH₄)",
        "text": (
            "Gas inflamable típico del carbón. En alta concentración desplaza el oxígeno y puede explotar. "
            "En mina subterránea se vigila de cerca en frentes y retornos."
        ),
        "unit": "% vol (referencia LEL)",
        "source": "Decreto 1886 de 2015 y límites verificados en Vigía.",
    },
    "CO": {
        "title": "Monóxido de carbono (CO)",
        "text": (
            "Gas tóxico e inodoro. Reduce la capacidad de la sangre para llevar oxígeno. "
            "Suele aparecer con motores, explosiones puntuales o incendios internos."
        ),
        "unit": "ppm",
        "source": "Decreto 1886 de 2015 y límites verificados en Vigía.",
    },
    "H2S": {
        "title": "Ácido sulfhídrico (H₂S)",
        "text": (
            "Gas tóxico con olor a huevo podrido en bajas cantidades. "
            "En concentraciones altas puede causar pérdida de conciencia rápida."
        ),
        "unit": "ppm",
        "source": "Decreto 1886 de 2015 y límites verificados en Vigía.",
    },
    "CO2": {
        "title": "Dióxido de carbono (CO₂)",
        "text": (
            "Gas asfixiante: no es veneno como el CO, pero desplaza el oxígeno. "
            "Suele acumularse en pozos y áreas poco ventiladas."
        ),
        "unit": "% vol",
        "source": "Decreto 1886 de 2015 y límites verificados en Vigía.",
    },
    "O2": {
        "title": "Oxígeno (O₂)",
        "text": (
            "Aire respirable. Vigía avisa cuando baja del rango seguro de trabajo. "
            "Un descenso suele indicar ventilación insuficiente u otros gases."
        ),
        "unit": "% vol",
        "source": "Decreto 1886 de 2015 y límites verificados en Vigía.",
    },
    "NO2": {
        "title": "Dióxido de nitrógeno (NO₂)",
        "text": (
            "Gas irritante asociado a detonaciones y motores. Afecta vías respiratorias. "
            "Se vigila donde hay voladura o equipos diesel."
        ),
        "unit": "ppm",
        "source": "Decreto 1886 de 2015 y límites verificados en Vigía.",
    },
}

DOWNLOAD_UI = {
    "preparing": "Preparando informe…",
    "downloading": "Descargando… {pct} %",
    "downloading_indeterminate": "Descargando…",
    "ready": "Informe listo: {nombre}",
    "open": "Abrir",
    "retry": "Reintentar",
}
TABLERO_UI = {
    "ultimos": "Últimos datos",
    "h24": "24 h",
    "lecturas": "Lecturas",
    "avisos": "Avisos del periodo",
    "calor_help": "Mientras más intenso el color, más cerca estuvo del primer límite. En blanco no hubo lecturas.",
    "pico": "Pico máximo",
    "all_zones": "Todas las zonas",
    "apply": "Aplicar",
    "see_ultimos": "Ver últimos datos",
    "chart_serie": "Evolución por gas",
    "chart_avisos": "Avisos por día",
    "chart_calor": "Intensidad por zona y hora",
    "chart_ranking": "Detectores con más avisos",
    "chart_ranking_readings": "Detectores con más lecturas",
    "serie_help": "Los puntos de color marcan los avisos: naranja, Actuar ya; rojo, Evacuar.",
    "avisos_help": "Avisos ocurridos en el periodo, abiertos y cerrados.",
    "evacuar_help": "Avisos del nivel más alto en el periodo",
    "range": "Del {desde} al {hasta}",
    "list_title": "Avisos del periodo",
    "list_help": "Primero los de Evacuar y, dentro de cada nivel, los más recientes. Toca uno para ver qué pasó.",
    "list_part": "Se muestran {n} de {total}. Acorta el periodo para ver los demás.",
    "list_none": "No hubo avisos en este periodo.",
    "col_when": "Cuándo",
    "col_duration": "Duró",
    "one_reading": "Una sola lectura",
    "col_state": "Situación",
    "download_xlsx": "Descargar Excel",
    "gas_filter": "Gas",
    "from_date": "Desde",
    "to_date": "Hasta",
    "custom_period": "Personalizado",
}
ALERT_STATE = {"abierta": "Abierto", "reconocida": "Visto", "resuelta": "Cerrado"}
TABLERO_EXPORT_TOO_MANY = (
    "Hay más de {max} filas en ese periodo. Acota la zona, el gas o las fechas y vuelve a descargar."
)
REPORT_HOW_TO = {
    "title": "Cómo leer este archivo",
    "filters_label": "Filtros de esta descarga",
    "columns_title": "Qué significa cada columna",
    "generated": "Generado el {fecha}",
    "chart_levels": "Avisos por nivel",
}
REPORT_EJECUTIVO_DATOS_COLUMNS: list[tuple[str, str]] = [
    ("ID", "Número del aviso en Vigía."),
    ("Nivel", "Gravedad: Normal, Vigilar, Actuar ya o Evacuar."),
    ("Zona", "Área de la mina donde está el equipo."),
    ("Equipo", "Nombre del sensor que generó el aviso."),
    ("Gas", "Gas que se estaba midiendo."),
    ("Estado", "Si el aviso sigue abierto o ya se cerró."),
    ("Fecha", "Cuándo se creó el aviso."),
    ("Mensaje", "Qué detectó Vigía en ese momento."),
    ("Recomendación", "Qué conviene revisar o hacer."),
]
TABLERO_EXPORT_DATOS_COLUMNS: list[tuple[str, str]] = [
    ("Fecha y hora", "Momento en que el sensor registró el valor."),
    ("Zona", "Área de la mina."),
    ("Equipo", "Sensor que midió."),
    ("Gas", "Gas medido."),
    ("Valor", "Concentración u otro valor registrado."),
    ("Unidad", "Unidad de medida (por ejemplo ppm o % vol)."),
]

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
    "all_record": "Todo el registro",
    "from": "Desde",
    "to": "Hasta",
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
    "preview_empty": "Elige un periodo con datos para ver la vista previa.",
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
    "period_90": "90 días",
    "period_month": "Último mes con datos",
    "period_all": "Todo el registro",
    "period_help": "Hay lecturas entre {desde} y {hasta}. Los botones cuentan desde la última lectura.",
    "kpi_readings": "Lecturas del periodo",
    "no_alerts_note": "En este periodo hubo lecturas pero ningún aviso. El informe lo deja por escrito.",
    "reliability_empty": "Todavía no hay avisos evaluados. Este informe se arma cuando el turno marca si los avisos acertaron.",
    "preview_pdf": "Así queda el PDF",
    "preview_open": "Abrir en otra pestaña",
    "preview_xlsx": "Ver cómo queda el Excel",
    "preview_rows": "Primeras {n} de {total} filas de la hoja de datos. Hojas del archivo: {hojas}.",
    "preview_no_rows": "La hoja de datos queda vacía porque no hubo avisos. Las otras hojas sí llevan cifras.",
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

PROFILE = {
    "saved": "Guardamos tus datos",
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
    "saved": "Guardamos tus datos",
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
    "train_title": "Nuevo entrenamiento",
    "train_purpose": "Solo el zoo de pronóstico probabilístico.",
    "compare_title": "Comparativa de modelos",
    "detail_title": "Ficha del modelo",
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
    "shortcuts": "Accesos directos",
    "shortcuts_items": (
        ("tablero", "/tablero", "Exploración de datos", "Lecturas y avisos por zona, gas y periodo."),
        ("laboratorio", "/laboratorio/comparar", "Comparación de modelos", "Error y aciertos de cada modelo sobre los mismos datos."),
        ("historial", "/laboratorio/resultados", "Experimentos", "Resultados de los entrenamientos y evaluaciones guardadas."),
    ),
}

HOY_GAS_COLS = ("Estado", "Gas", "Detector", "Última lectura", "Medida")
HOY_ZONE = {
    "table_title": "Última lectura de cada detector",
    "table_help": "Primero los que necesitan atención. Toca una fila para ver su detalle.",
    "see_all": "Ver los {n} detectores de la zona",
    "last_known": "Es la última situación conocida: los datos llegan hasta el {fecha}.",
}

# Título y explicación de los gráficos de un detector.
CHART_NOW = {
    "title": "{gas}: lo que marcó el detector {codigo}",
    "sub": "Zona {zona}. Últimas lecturas, hasta el {fecha}. La línea punteada es el límite permitido.",
    "sub_alert": "Zona {zona}. Una hora antes y media hora después del aviso del {fecha}.",
    "alert_mark": "Aviso",
    "last_mark": "Última lectura",
    "sub_no_limit": "Zona {zona}. Últimas lecturas, hasta el {fecha}.",
}
CHART_UI = {
    "axis_time": "Hora de la medición",
    "axis_date": "Fecha de la medición",
    "axis_day": "Día",
    "axis_hour": "Hora del día",
    "axis_value": "Cantidad de gas",
    "axis_alerts": "Número de avisos",
    "axis_cases": "Número de casos",
    "axis_readings": "Número de lecturas",
    "axis_sensor": "Detector",
    "axis_zone": "Zona",
    "peak": "Más alto",
    "low": "Más bajo",
    "last": "Última lectura",
    "save": "Guardar imagen",
    "zoom_reset": "Ver todo",
    "far": "Lejos del límite",
    "over": "Pasó el límite",
    "no_readings": "sin lecturas",
    "at_limit": "{pct} % del límite",
    "alerts_here": "{n} avisos de {nivel}",
    "one_alert_here": "1 aviso de {nivel}",
    "measured_at": "A las {t} el detector marcó {v}",
    "measured_on": "El {t} el detector marcó {v}",
    "expected_at": "A las {t} se esperan {v}",
    "band": "entre {lo} y {hi}",
    "total": "Total: {n}",
    "help": "Arrastra la barra de abajo para acercar un tramo.",
}

HELP = {
    "search_label": "Buscar en el manual",
    "search_button": "Buscar",
    "no_pages": "Todavía no hay páginas para tu rol.",
    "guides": "Guías del manual",
    "guides_intro": "Elige un tema. Las guías están agrupadas por el momento del trabajo.",
    "group_start": "Para empezar",
    "group_shift": "Durante el turno",
    "group_reports": "Cifras e informes",
    "group_admin": "Datos y administración",
    "group_more": "Más ayuda",
    "faq_title": "Preguntas frecuentes",
    "faq_q1": "¿Qué significan Normal, Vigilar, Actuar ya y Evacuar?",
    "faq_a1": "Son los niveles de la situación del gas. Cada uno tiene un color, un ícono y una acción sugerida. Abre la guía «Qué significa cada nivel» para el detalle.",
    "faq_q2": "¿Qué hago cuando aparece un aviso?",
    "faq_a2": "Lee «Qué hacer», marca «Ya lo vi» cuando lo revises y cierra el aviso cuando la zona ya esté medida y segura según el protocolo.",
    "faq_q3": "¿Vigía decide si es seguro entrar?",
    "faq_a3": "No. Vigía apoya la lectura; la decisión es del supervisor de turno con la medición en sitio.",
    "levels_guide": "Qué significa cada nivel",
    "levels_slug": "niveles",
    "ask_cta": "¿No encuentras lo que buscas?",
    "ask_cta_btn": "Preguntar a Vigía",
}

AVISOS_UI = {
    "open": "Abiertos",
    "seen": "Vistos",
    "closed": "Cerrados",
    "historic": "Históricos: no son del turno de hoy",
    "origin_live": "En vivo",
    "origin_historic": "Histórico",
    "tab_aria": "Estado de avisos",
    "none_open_title": "No hay avisos abiertos ahora",
    "none_open_text": "Los avisos de las lecturas cargadas ya están cerrados. Los encuentras en Cerrados.",
    "none_seen_title": "No hay avisos marcados como vistos",
    "see_closed": "Ver los {n} avisos cerrados",
}

ZONAS_UI = {
    "attention_only": "Solo las que necesitan atención",
    "sensors_count": "{n} detectores",
    "tab_gases": "Gases",
    "tab_detectors": "Detectores",
    "tab_alerts": "Avisos de la zona",
    "gases_title": "Lo que marca cada detector, por gas",
    "gases_help": "Cada fila es un detector con su última lectura. Toca la fila para ver el detalle y su gráfica.",
    "group_title": "{gas}: {n} detectores",
    "group_title_one": "{gas}: 1 detector",
    "detectors_title": "Detectores de la zona",
    "alerts_title": "Avisos abiertos de la zona",
    "status": "Estado",
    "limit": "Límite más cercano",
    "see": "Ver detalle",
    "see_aria": "Ver el detalle del detector {codigo}",
    "code_title": "¿Qué es el código del detector?",
    "code_help": (
        "Es la identificación del aparato. Lo que va antes de «#» es el número de serie del equipo; "
        "lo que va después dice cuál de sus sensores midió, porque un mismo equipo mide varios gases. "
        "Por ejemplo, 2209366013#S0001 es el sensor de monóxido de carbono del equipo 2209366013."
    ),
    "negative": (
        "Una lectura por debajo de cero no es gas: es el cero del sensor que se corrió. "
        "La mostramos tal como llegó y conviene calibrar ese detector."
    ),
    "negative_mark": "Por debajo de cero: revisar calibración",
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
    "detector": "Código del detector",
    "now_next": "Ahora y lo que viene",
    "readings": "Últimas lecturas",
    "col_time": "Medida",
    "col_loaded": "Cargada",
    "col_value": "Valor",
    "data_until": "Datos hasta el {fecha}",
}

HISTORIAL_UI = {
    "available": "Hay lecturas entre {desde} y {hasta}.",
    "showing": "Lecturas del {desde} al {hasta}. Las franjas marcan los avisos del periodo.",
    "peaks_minuto": "Cada punto es el valor más alto del minuto (en oxígeno, el más bajo).",
    "peaks_hora": "Cada punto es el valor más alto de la hora (en oxígeno, el más bajo).",
    "peaks_dia": "Cada punto es el valor más alto del día (en oxígeno, el más bajo).",
    "peaks_semana": "Cada punto es el valor más alto de la semana (en oxígeno, el más bajo).",
    "summary": "{n} lecturas · mínimo {min} · máximo {max} {unidad}",
    "alerts": "{n} avisos en el periodo",
    "alerts_none": "Sin avisos en el periodo",
    "empty_title": "No hay lecturas en ese periodo",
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
    "kpi_duration": "Duración media",
    "kpi_duration_help": "Tiempo que el gas estuvo fuera del límite",
    "kpi_top": "Zona con más avisos",
    "kpi_top_count": "{n} avisos",
    "anchored": "Contamos hacia atrás desde la última lectura: {periodo}.",
    "ranking_help": "Avisos de cada zona en el periodo.",
    "trend_help": "Cuántos avisos hubo cada día y de qué nivel.",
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
    "unnecessary": "Avisos innecesarios",
    "unnecessary_help": "Avisó y el gas no pasó el límite en los minutos siguientes.",
    "chart_title": "Qué pasó con cada situación y cada aviso",
    "chart_help": "Las dos primeras barras son situaciones peligrosas; la última, avisos que no hacían falta.",
    "sample": "Calculado con {n} situaciones reales, del {periodo}.",
    "sample_aug": "Calculado con {n} situaciones de datos aumentados, del {periodo}. No mide la mina real.",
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
ORIGIN_AUGMENTED = "aumentado"
# Avisos que nacen de una medición: guardan la hora de pared del detector, no UTC real.
WALL_CLOCK_ORIGINS = (ORIGIN_HISTORIC, ORIGIN_AUGMENTED)

MINE3D = {
    "list_label": "Zonas de la mina por nivel",
    "open_zone": "Abrir {zona}",
    "no_reading": "Sin lectura",
    "controls": "Controles de la vista 3D",
    "spin": "Girar",
    "spin_on": "Dejar de girar",
    "zoom_in": "Acercar",
    "zoom_out": "Alejar",
    "reset": "Vista inicial",
    "view_2d": "Vista en lista",
    "help": "Arrastra para girar, usa + y − para acercar y toca un gas para ver su detalle.",
    "note": "El dibujo es ilustrativo: aún no hay ubicación registrada de cada detector.",
    "gas_label": "{gas}: {lectura}",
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
READING_DATES = {
    "measured": "Medida",
    "loaded": "Cargada",
    "same_day": "La medición es del mismo día de la carga.",
    "previous_day": "La medición corresponde al día anterior a la carga.",
    "days_before": "La medición es de {n} días antes de la carga.",
    "title": "Fechas de la lectura",
    "last_reading": "Última lectura",
}

# Tipo de aviso. La diferencia se lee por texto e ícono, no solo por color.
ALERT_KIND = {
    "anticipado": {
        "label": "Aviso anticipado",
        "icon": "aviso_anticipado",
        "help": "Todavía no cruza el límite: lo que viene indica que podría cruzarlo pronto.",
    },
    "confirmado": {
        "label": "Cruce confirmado por lectura",
        "icon": "aviso_confirmado",
        "help": "El detector ya registró un valor fuera del límite.",
    },
}

ALERT_FACTS = {
    "gas": "Gas",
    "equipo": "Equipo",
    "zona": "Zona",
    "lectura": "Lectura",
    "umbral": "Umbral",
    "medida": "Hora de medición",
    "cargada": "Cargada en Vigía",
    "estimado": "Valor estimado",
    "horizonte": "Horizonte",
    "horizonte_valor": "en {n} min",
    "accion": "Acción según el procedimiento de la mina",
    "priority_note": "Ordenados por prioridad: primero Evacuar y los cruces confirmados.",
}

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


LIMIT_METRIC = {
    "instantaneo": "",
    "twa_8h": "promedio de 8 horas",
    "stel_15min": "promedio de 15 minutos",
}


def limit_label(level: str, metric: str, value: float, unit: str) -> str:
    """Etiqueta de un límite en un gráfico: nivel, valor y sobre qué promedio aplica."""
    detail = LIMIT_METRIC.get(metric, "")
    text = f"{status_word(level)} · {number_es(value)} {unit}".strip()
    return f"{text} ({detail})" if detail else text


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
    below: bool = False,
) -> dict[str, str]:
    word = status_word(level)
    if kind == "confirmado":
        side = "por debajo del mínimo permitido" if below else "por encima del límite"
        headline = f"El sensor ya marca un nivel {side}"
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
    return f"{number_es(n)} avisos innecesarios" if n != 1 else "1 aviso innecesario"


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


def zone_measured_title(site_name: str) -> str:
    return f"{site_name}: últimas lecturas"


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
            "saved": PROFILE["saved"],
        },
        "reports": {
            "ready": REPORTS_UI["ready"],
            "preview_empty": REPORTS_UI["preview_empty"],
        },
        "download": dict(DOWNLOAD_UI),
        "charts": {
            "empty": CHART_EMPTY,
            "now": "Ahora",
            "alerts": "Avisos",
            **CHART_UI,
            "levels": {key: STATUS_WORD[key] for key in ("vigilar", "actuar", "evacuar")},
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
        "ask": {
            "working": ASK_WORKING,
            "thinking": BUSY["thinking"],
            "thinking_slow": ASK_THINKING_SLOW,
            "stop": ASK_STOP,
            "offline": ASK_OFFLINE,
            "rate_limit": ASK_RATE_LIMIT,
            "retry": ASSISTANT_UI["retry"],
            "sources": ASK_SOURCES,
            "useful": ASK_USEFUL,
            "thanks": ASK_THANKS,
            "yes": "Sí",
            "no": "No",
            "manual_link": ASK_MANUAL_LINK,
            "download_pdf": ASK_DOWNLOAD_PDF,
            "download_xlsx": ASK_DOWNLOAD_XLSX,
            "disclaimer": ASK_DISCLAIMER,
            "copy_reply": ASK_COPY_REPLY,
            "follow_up": ASK_FOLLOW_UP,
            "status": dict(ASSISTANT_UI),
        },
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
        *HOY_ZONE.values(),
        *CHART_NOW.values(),
        *CHART_UI.values(),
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
        ASK_MIC,
        ASK_MIC_LISTENING,
        ASK_MIC_UNSUPPORTED,
        ASK_MIC_DENIED,
        ASK_MIC_NOSPEECH,
        ASK_MANUAL_LINK,
        ASK_DOWNLOAD_PDF,
        ASK_DOWNLOAD_XLSX,
        *ASK_SOURCE_LABELS.values(),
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

# Modo datos aumentados (fuente alternativa, solo analista y admin).
AUG_MODE = {
    "band_title": "DATOS AUMENTADOS – NO OPERATIVO",
    "band_text": (
        "Estás viendo el conjunto aumentado: el 92 % de las lecturas son copias de meses reales. "
        "Nada de lo que ves aquí envía avisos ni cuenta en los informes reales."
    ),
    "back_to_real": "Volver a datos reales",
    "switch_to_aug": "Ver datos aumentados",
    "switch_label": "Fuente de datos",
    "real": "Ver datos reales",
    "aug": "Ver datos con data augmentation",
    "report_stamp": "DATOS AUMENTADOS – NO OPERATIVO",
    "report_note": "Conjunto aumentado: lecturas clonadas de meses reales. Solo para análisis; no usar para decisiones.",
    "offer": "Mira esta pantalla con datos aumentados",
    "offer_text": "Son copias de meses reales, solo para practicar y analizar. No envían avisos.",
    "origin": "Datos aumentados",
    "empty": "El modo aumentado todavía no tiene datos. Ejecuta scripts/build_augmented_mode.py.",
}

# Avisos anticipados del modo aumentado (scripts/build_augmented_alerts.py).
AUG_EARLY_MESSAGE = "{gas} venía acercándose al límite"
AUG_EARLY_NOTE = "Aviso reconstruido con datos aumentados. No se envió a nadie."

# Laboratorio: aviso anticipado entrenado con datos reales vs aumentados (lenguaje técnico permitido).
LAB_AVISO = {
    "title": "Aviso anticipado: datos reales vs data augmentation",
    "purpose": (
        "Los mismos modelos entrenados con lecturas reales o con el conjunto aumentado. "
        "Validación y prueba son siempre las mismas lecturas reales."
    ),
    "selector_label": "Datos de entrenamiento",
    "aug_note": (
        "Conjunto aumentado: el 92 % de sus filas son copias de meses reales (dataset _24m). "
        "Se quitaron del entrenamiento los bloques copiados hacia o desde los meses de validación y prueba. "
        "La prueba (diciembre 2025) es siempre real."
    ),
    "data_title": "Lecturas por mes",
    "col_month": "Mes",
    "col_real": "Reales",
    "col_synthetic": "Copiadas",
    "total": "Total",
    "training_title": "Filas sintéticas en el entrenamiento",
    "used": "Usadas en el entrenamiento",
    "excl_target": "Excluidas: mes destino en validación o prueba",
    "excl_source": "Excluidas: copias de meses de validación o prueba",
    "excl_other": "Excluidas: sin bloque en el manifiesto o choque con lectura real",
    "models_title": "Modelos en la prueba final (diciembre 2025, real)",
    "goals_text": "Metas: recall ≥ 0,95 · precisión ≥ 0,90 · F1 ≥ 0,92 · anticipación ≥ 5 min",
    "col_model": "Modelo",
    "col_precision": "Precisión",
    "col_recall": "Recall",
    "col_f1": "F1",
    "col_other_f1": "F1 con la otra fuente",
    "col_lead": "Anticipación media (min)",
    "col_alert_rate": "Avisa en (% lecturas)",
    "col_goals": "Metas",
    "goals_ok": "Cumple",
    "goals_no": "No cumple",
    "not_evaluated": "No evaluado",
    "empty": "Aún no hay corridas. Ejecuta scripts/train_lab_variants.py.",
    "batch": "Corrida",
    "open": "Real vs aumentado",
    "models": {
        "persistencia": "Persistencia (pura)",
        "persistencia_umbral_val": "Persistencia (umbral en validación)",
        "ets": "ETS Holt (pura)",
        "ets_umbral_val": "ETS Holt (umbral en validación)",
        "xgboost": "XGBoost",
        "random_forest": "Random Forest",
        "lstm": "LSTM",
    },
}
