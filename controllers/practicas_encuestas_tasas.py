# -*- coding: utf-8 -*-
# Autor: Sandra Megolla Fernández

from odoo import http
from odoo.http import request
from werkzeug.exceptions import Forbidden


def comprobar_acceso():
    # compruebo los permisos por si se accede directamente desde la URL
    if not request.env.user.has_group('uprofe.group_uprofe_manager'):
        raise Forbidden()


# consulto las ofertas disponibles y filtro por empresa
class OfertasPracticasController(http.Controller):
    @http.route('/uprofe/practicas/ofertas', type='http', auth='user', methods=['GET'])
    def ofertas(self, **kw):
        comprobar_acceso()
        empresa = (request.params.get('empresa') or '').strip()
        dominio = [('sEstado', '=', 'abierta'), ('iPlazas_disp', '>', 0)]
        if empresa:
            dominio.append(('empresa_id.name', 'ilike', empresa))
        ofertas = request.env['uprofe.oferta_practica'].search(
            dominio, order='dFecha_inicio, id')
        return request.render('uprofe.web_ofertas_practicas', {
            'ofertas': ofertas, 'empresa': empresa,
            'plazas': sum(ofertas.mapped('iPlazas_disp')),
        })


# consulto las encuestas y sus preguntas por curso académico
class EncuestasDocentesController(http.Controller):
    @http.route('/uprofe/encuestas', type='http', auth='user', methods=['GET'])
    def encuestas(self, **kw):
        comprobar_acceso()
        curso = (request.params.get('curso') or '').strip()
        dominio = [('sCurso_academico', '=', curso)] if curso else []
        encuestas = request.env['uprofe.encuesta'].search(
            dominio, order='dtFecha_inicio desc, id')
        return request.render('uprofe.web_encuestas_docentes', {
            'encuestas': encuestas, 'curso': curso,
        })


# consulto las tasas de los alumnos según el estado del pago
class TasasController(http.Controller):
    @http.route('/uprofe/tasas', type='http', auth='user', methods=['GET'])
    def tasas(self, **kw):
        comprobar_acceso()
        estado = request.params.get('estado') or ''
        if estado not in ('', 'pendiente', 'pagada'):
            return request.not_found()
        dominio = [('sEstado', '=', estado)] if estado else []
        tasas = request.env['uprofe.tasa'].search(dominio, order='id desc')

        # sumo el importe de las tasas filtradas sin descontar los pagos parciales
        return request.render('uprofe.web_tasas', {
            'tasas': tasas, 'estado': estado, 'total': sum(tasas.mapped('fImporte')),
        })
