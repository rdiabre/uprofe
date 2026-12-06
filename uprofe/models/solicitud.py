# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError

class solicitud(models.Model):
    _name = 'uprofe.solicitud'
    _description = 'Solicitudes'
    _order = 'dFechaSolicitud desc'
    _rec_name = 'name'

    name = fields.Char(string="Número de solicitud", size=50, required=True)
    dFechaSolicitud = fields.Date(string="Fecha de solicitud", required=True, default=fields.Date.today)
    sObservaciones = fields.Text(string="Observaciones")

    tipo_solicitud_id = fields.Many2one('uprofe.tipo_solicitud', string="Tipo de solicitud", required=True)
    estado_solicitud_id = fields.Many2one('uprofe.estado_solicitud', string="Estado de la solicitud", required=True)

    @api.constrains('name')
    def _check_name_unique(self):
        for record in self:
            if self.search_count([("id", "!=", record.id), ("name", "=ilike", record.name.strip())]):
                raise ValidationError("Ya existe una solicitud con este número.")

    @api.constrains('name')
    def _check_name_not_empty(self):
        for record in self:
            if len(record.name.strip()) == 0:
                raise ValidationError("El número de solicitud no puede estar vacío.")

    def obtener_solicitudes_en_revision(self):
        en_revision = self.env.ref('uprofe.estado_sol_revision')
        return self.filtered(lambda s: s.estado_solicitud_id == en_revision)

    def obtener_estados_solicitudes(self):
        return self.mapped('estado_solicitud_id')

    def ordenar_solicitudes_por_fecha(self):
        return self.sorted(key=lambda s: s.dFechaSolicitud)

    def combinar_solicitudes(self, otras_solicitudes):
        return self | otras_solicitudes

    def obtener_solicitudes_comunes(self, otras_solicitudes):
        return self & otras_solicitudes

    def obtener_solicitudes_exclusivas(self, otras_solicitudes):
        return self - otras_solicitudes

    def comprobar_pertenencia(self, solicitud):
        return solicitud in self

    def comprobar_no_pertenencia(self, solicitud):
        return solicitud not in self

    def comprobar_subconjunto(self, otras_solicitudes):
        return self <= otras_solicitudes

    def comprobar_subconjunto_estricto(self, otras_solicitudes):
        return self < otras_solicitudes

    def comprobar_superconjunto(self, otras_solicitudes):
        return self >= otras_solicitudes

    def comprobar_superconjunto_estricto(self, otras_solicitudes):
        return self > otras_solicitudes
    
    def action_analizar(self):
        """Botón de la vista de lista: aplica los métodos de recordsets a las solicitudes seleccionadas."""
        en_revision = self.obtener_solicitudes_en_revision()
        resto = self.obtener_solicitudes_exclusivas(en_revision)
        ordenadas = self.ordenar_solicitudes_por_fecha()
        estados = self.obtener_estados_solicitudes()
        mensaje = "Seleccionadas: %d | En revisión: %d | Resto: %d | Estados distintos: %s | Más antigua: %s" % (
            len(self),
            len(en_revision),
            len(resto),
            ", ".join(estados.mapped('name')) or "-",
            ordenadas[:1].dFechaSolicitud or "-",
        )
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Análisis de solicitudes',
                'message': mensaje,
                'type': 'info',
                'sticky': False,
            },
        }
