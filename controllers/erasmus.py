# -*- coding: utf-8 -*-
# Autor: Isabel Cherino

import csv
import io
import json

from odoo import http
from odoo.exceptions import AccessError
from odoo.http import request


class ErasmusController(http.Controller):
    
    # 1. Catálogo de universidades (QWeb + request.params)
    @http.route('/uprofe/erasmus/universidades', type='http', auth='user')
    def listar_universidades(self, **kw):
        # Filtro opcional por país: /uprofe/erasmus/universidades?pais=IT
        codigo_pais = (request.params.get('pais') or '').strip().upper()
        dominio = [('pais_id.sCodigo_iso', '=', codigo_pais)] if codigo_pais else []

        universidades = request.env['uprofe.universidad_destino'].search(dominio)
        paises = request.env['uprofe.pais'].search([('sCodigo_iso', '!=', False)], order='sName')
        usuario = request.env.user
        return request.render('uprofe.erasmus_web_universidades', {
            'universidades': universidades,
            'paises': paises,
            'pais_actual': codigo_pais,
            'usuario': usuario,
        })

    # 2. Ficha de una universidad (parámetro de tipo modelo en la ruta)
    @http.route('/uprofe/erasmus/universidad/<model("uprofe.universidad_destino"):universidad>',
                type='http', auth='user')
    def ver_universidad(self, universidad, **kw):
        # El convertidor <model(...)> no comprueba que el id exista: si no existe, 404 en vez de error 500
        if not universidad.exists():
            return request.not_found("No existe la universidad %s." % universidad.id)
        # Plazas con vacantes libres primero (sorted del ORM)
        plazas = universidad.plaza_ids.sorted(lambda p: p.iVacantes_libres, reverse=True)
        return request.render('uprofe.erasmus_web_universidad', {
            'universidad': universidad,
            'plazas': plazas,
            'asignaturas': universidad.asignatura_ids,
        })

    # 3. API JSON de plazas
    @http.route('/uprofe/erasmus/api/plazas', type='http', auth='user', methods=['GET'])
    def api_plazas(self, **kw):
        # Filtros opcionales: ?pais=IT  ?nivel_idioma=b2  ?libres=1
        dominio = []
        if request.params.get('pais'):
            dominio.append(('pais_id.sCodigo_iso', '=', request.params['pais'].upper()))
        if request.params.get('nivel_idioma'):
            dominio.append(('sNivel_idioma', '=', request.params['nivel_idioma'].lower()))

        plazas = request.env['uprofe.plaza_erasmus'].search(dominio)
        if request.params.get('libres') == '1':
            # iVacantes_libres no está almacenado, así que se filtra en memoria
            plazas = plazas.filtered(lambda p: p.iVacantes_libres > 0)

        datos = {
            'status': 'success',
            'total': len(plazas),
            'plazas': plazas.datos_api(),
        }
        return http.Response(json.dumps(datos, ensure_ascii=False),
                             content_type='application/json; charset=utf-8')

    # 4. Descarga de las líneas de un learning agreement en CSV
    @http.route('/uprofe/erasmus/learning_agreement/<int:la_id>/csv', type='http', auth='user')
    def descargar_lineas_csv(self, la_id, **kw):
        acuerdo = request.env['uprofe.learning_agreement'].browse(la_id)
        try:
            if not acuerdo.exists():
                return request.not_found("No existe el learning agreement %s." % la_id)

            salida = io.StringIO()
            escritor = csv.writer(salida, delimiter=';')
            escritor.writerow(['Línea', 'Asignatura destino', 'ECTS', 'Asignatura UPO',
                               'Estado', 'Nota', 'Calificación', 'Créditos reconocidos'])
            for linea in acuerdo.linea_ids:
                escritor.writerow([
                    linea.iNum_linea,
                    linea.asignatura_destino_id.display_name,
                    linea.fCreditos_ects,
                    linea.asignatura_id.display_name,
                    linea.estado_id.sName,
                    linea.fNota,
                    linea.sCalificacion or '',
                    linea.fCreditos_reconocidos,
                ])
        except AccessError:
            # El usuario no tiene permiso de lectura sobre el acuerdo o sus líneas
            return request.make_response("No tienes permiso para ver este learning agreement.",
                                         status=403, headers=[('Content-Type', 'text/plain; charset=utf-8')])

        # utf-8-sig para que Excel muestre bien las tildes
        contenido = salida.getvalue().encode('utf-8-sig')
        nombre = '%s_v%s.csv' % (acuerdo.sNum_la, acuerdo.iVersion)
        return request.make_response(contenido, headers=[
            ('Content-Type', 'text/csv; charset=utf-8'),
            ('Content-Disposition', 'attachment; filename="%s"' % nombre),
        ])

    # 5. Acceso directo al PDF del learning agreement (redirección)
    @http.route('/uprofe/erasmus/learning_agreement/<int:la_id>/pdf', type='http', auth='user')
    def ver_pdf(self, la_id, **kw):
        acuerdo = request.env['uprofe.learning_agreement'].browse(la_id)
        if not acuerdo.exists():
            return request.not_found("No existe el learning agreement %s." % la_id)
        # Reutiliza el informe QWeb que ya existe en lugar de generar otro PDF aquí
        return request.redirect('/report/pdf/uprofe.report_learning_agreement/%s' % acuerdo.id)
