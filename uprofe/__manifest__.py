# -*- coding: utf-8 -*-
{
    'name': "uprofe",

    'summary': "Módulo de gestión de la UPO",

    'description': """
Descripción del módulo
    """,

    'author': "Grupo 7",
    'website': "https://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '0.1',

    # any module necessary for this one to work correctly
    'depends': ['base', 'web', 'maintenance', 'resource'],

    # always loaded
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        # Datos iniciales (uno por entidad, 10 registros cada uno).
        # El orden importa: cada CSV va después de los catálogos a los que apunta.
        # Antes de los CSV: recupera el xmlid de registros que ya existen (ver models/datos_iniciales.py)
        'data/datos_iniciales.xml',
        'data/uprofe.pais.csv',
        'data/uprofe.idioma.csv',
        'data/uprofe.nivel_estudios.csv',
        'data/uprofe.estado_movilidad.csv',
        'data/uprofe.estado_learning_agreement.csv',
        'data/uprofe.estado_la_linea.csv',
        # Datos de prueba de Fernando: catálogos de convenio y acuerdo, y convenios
        'data/uprofe.estado_convenio.csv',
        'data/uprofe.estado_acuerdo.csv',
        'data/uprofe.convenio.csv',
        # Datos de prueba de entidades de compañeros que exigen plaza, movilidad y línea
        'data/uprofe.tipo_convocatoria.csv',
        'data/uprofe.estado_convocatoria.csv',
        'data/uprofe.convocatoria.csv',
        'data/uprofe.tipo_solicitud.csv',
        'data/uprofe.estado_solicitud.csv',
        'data/uprofe.solicitud.csv',
        'data/uprofe.doc_adjunta.csv',
        'data/uprofe.asignatura.csv',
        'data/uprofe.ciudad.csv',
        'data/uprofe.universidad_destino.csv',
        'data/uprofe.plaza_erasmus.csv',
        'data/uprofe.asignatura_destino.csv',
        'data/uprofe.movilidad.csv',
        'data/uprofe.learning_agreement.csv',
        'data/uprofe.la_linea.csv',
        # Datos de prueba de Ignacio: direcciones, departamentos y titulaciones (entidades de compañeros que
        # necesitan sus modelos) y después personas, sesiones, expedientes, actas, reclamaciones...
        'data/uprofe.direccion.csv',
        'data/uprofe.departamento.csv',
        'data/uprofe.titulacion.csv',
        'data/datos_prueba_docencia.xml',
        # Datos de prueba de Rodrigo: apartado investigacion
        'data/datos_prueba_investigacion.xml',
        'data/uprofe.libro.csv',
        'data/uprofe.prestamo.csv',
        'data/prestamo_cron.xml',
        'data/uprofe.horario_tutoria.csv',
        'data/uprofe.tutoria.csv',
        'data/tutoria_cron.xml',
        #Informes
        'reports/reports.xml',
        'reports/financiacion_report.xml',
        'reports/proyecto_investigacion_report.xml',
        'reports/defensa_tf_report.xml',
        'reports/tribunal_tf_report.xml',
        'reports/solicitud_report.xml',
        'reports/acta_report.xml',
        #Vistas
        'views/titulacion_views.xml',
        'views/estado_convenio_views.xml',
        'views/pregunta_views.xml',
        'views/persona_views.xml',
        'views/convocatoria_views.xml',
        'views/solicitud_views.xml',
        'views/tipo_convocatoria_views.xml',
        'views/estado_solicitud_views.xml',
        'views/estado_acuerdo_views.xml',
        'views/libro_inv_views.xml',
        'views/congreso_views.xml',
        'views/patente_views.xml',
        'views/articulo_views.xml',
        'views/convenio_views.xml',
        'views/estado_convocatoria_views.xml',
        'views/doc_adjunta_views.xml',
        'views/ubicacion_views.xml',
        'views/edificio_views.xml',
        'views/espacio_views.xml',
        'views/inventario_views.xml',
        'views/objeto_inventariable_views.xml',
        'views/incidencia_views.xml',
        'views/horario_disponibilidad_views.xml',
        'views/reserva_horario_views.xml',
        'views/acuerdo_views.xml',
        'views/seguimiento_practica_views.xml',
        'views/tasa_views.xml',
        'views/tipo_tasa_views.xml',
        'views/metodo_pago_views.xml',
        'views/recibo_views.xml',
        'views/empresa_views.xml',
        'views/direccion_views.xml',
        'views/convenio_empresa_views.xml',
        'views/oferta_practica_views.xml',
        'views/tutor_externo_views.xml',
        'views/profesor_views.xml',
        'views/tipo_sesion_views.xml',
        'views/sesion_views.xml',
        'views/tipo_respuesta_views.xml',
        'views/proyecto_investigacion_views.xml',
        'views/linea_investigacion_views.xml',
        'views/grupo_inv_views.xml',
        'views/financiacion_views.xml',
        'views/catalogos_views.xml',
        'views/movilidad_views.xml',
        'report/learning_agreement_report.xml',
        'report/learning_agreement_templates.xml',
        'report/oferta_erasmus.xml',
        'views/learning_agreement_views.xml',
        'views/la_linea_views.xml',
        'views/plaza_erasmus_views.xml',
        'views/asignatura_destino_views.xml',
        'views/universidad_destino_views.xml',
        'views/usuario_views.xml',
        'views/asignatura_views.xml',
        'views/guia_docente_views.xml',
        'views/tutoria_views.xml',
        'views/tipo_evento_views.xml',
        'views/prestamo_views.xml',
        'views/alumno_views.xml',
        'views/investigador_views.xml',
        'views/plan_estudio_views.xml',
        'views/master_views.xml',
        'views/grado_views.xml',
        'views/laboratorio_views.xml',
        'views/horario_tutoria_views.xml',
        'views/evento_views.xml',
        'views/convocatoria_asignatura_views.xml',
        'views/aula_views.xml',
        'views/libro_views.xml',
        'views/encuesta_views.xml',
        'views/respuesta_alumno_views.xml',
        'views/seguimiento_alu_int_views.xml',
        'views/tipo_solicitud_views.xml',
        'views/trabajo_final_views.xml',
        'views/tribunal_tf_views.xml',
        'views/defensa_tf_views.xml',
        'views/departamento_views.xml',
        'views/expediente_views.xml',
        'views/acta_views.xml',
        'views/linea_acta_views.xml',
        'views/reclamacion_views.xml',
        'views/owl_views.xml',
        'views/panel_views.xml',
        'views/menu.xml',
        'views/owl_panel_views.xml'
    ],
    # only loaded in demonstration mode
    'demo': [

    ],
    'assets': {
        # Hoja de estilos del informe del acta
        'web.report_assets_common': [
            'uprofe/static/src/css/uprofe_report.css',
        ],
        # Componente OWL: en su carpeta con su .js, .xml y .scss (como en la EPD 10)
        'web.assets_backend': [
            'uprofe/static/src/components/*/*.js',
            'uprofe/static/src/components/*/*.xml',
            'uprofe/static/src/components/*/*.scss',
        ],
    },
    'application': True,
}
