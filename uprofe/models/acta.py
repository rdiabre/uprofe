# -*- coding: utf-8 -*-

from odoo import models, fields, api



class Acta(models.Model):
    _name = 'uprofe.acta'
    _description = 'UPROFE Acta'
    _order = 'dFecha desc, iNum_acta desc'

    # Número de acta: el siguiente al último que existe (se usa como valor por defecto)
    def _siguiente_numero(self):
        ultima = self.search([], order='iNum_acta desc', limit=1)
        return ultima.iNum_acta + 1

    # PK
    iNum_acta = fields.Integer(string="Número de acta", required=True, default=_siguiente_numero)
    dFecha = fields.Date(string="Fecha", required=True, default=fields.Date.today)
    binFirma = fields.Binary(string="Firma del profesor")
    selEstado = fields.Selection([('borrador', 'Borrador'),
                                  ('publicada', 'Publicada'),
                                  ('cerrada', 'Cerrada')],
                                 string="Estado", default='borrador')

    # Asignatura del acta y profesor que la firma
    asignatura_id = fields.Many2one('uprofe.asignatura', string="Asignatura", required=True, ondelete='restrict')
    profesor_id = fields.Many2one('uprofe.profesor', string="Profesor", required=True, ondelete='restrict')

    # Campos calculados (store=True para poder usarlos en los filtros y en el informe)
    # Nombre que se muestra al elegir el acta: "Acta 4 - Bases de Datos"
    name = fields.Char(string="Acta", compute='_compute_name', store=True)

    @api.depends('iNum_acta', 'asignatura_id')
    def _compute_name(self):
        for record in self:
            asignatura = record.asignatura_id.name
            if not asignatura:
                asignatura = ''
            record.name = f"Acta {record.iNum_acta} - {asignatura}"
