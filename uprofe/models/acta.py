# -*- coding: utf-8 -*-

from odoo import models, fields, api

NOTA_APROBADO = 5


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
    # Un acta contiene las notas de sus alumnos (1,N)
    linea_ids = fields.One2many('uprofe.linea_acta', 'acta_id', string="Notas")

    # Campos calculados (store=True para poder usarlos en los filtros y en el informe)
    # Nombre que se muestra al elegir el acta: "Acta 4 - Bases de Datos"
    name = fields.Char(string="Acta", compute='_compute_name', store=True)
    iNum_alumnos = fields.Integer(string="Alumnos", compute='_compute_resumen', store=True)
    iNum_aprobados = fields.Integer(string="Aprobados", compute='_compute_resumen', store=True)
    iNum_suspensos = fields.Integer(string="Suspensos", compute='_compute_resumen', store=True)
    fNota_media = fields.Float(string="Nota media", compute='_compute_resumen', store=True, digits=(4, 2))
    fPorcentaje_aprobados = fields.Float(string="% de aprobados", compute='_compute_resumen', store=True)

    @api.depends('iNum_acta', 'asignatura_id')
    def _compute_name(self):
        for record in self:
            asignatura = record.asignatura_id.name
            if not asignatura:
                asignatura = ''
            record.name = f"Acta {record.iNum_acta} - {asignatura}"

    @api.depends('linea_ids', 'linea_ids.fNota')
    def _compute_resumen(self):
        for record in self:
            aprobados = record.linea_ids.filtered(lambda l: l.fNota >= NOTA_APROBADO)
            record.iNum_alumnos = len(record.linea_ids)
            record.iNum_aprobados = len(aprobados)
            record.iNum_suspensos = record.iNum_alumnos - record.iNum_aprobados
            if record.linea_ids:
                record.fNota_media = sum(record.linea_ids.mapped('fNota')) / record.iNum_alumnos
                record.fPorcentaje_aprobados = record.iNum_aprobados * 100 / record.iNum_alumnos
            else:
                record.fNota_media = 0
                record.fPorcentaje_aprobados = 0
