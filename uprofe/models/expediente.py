# -*- coding: utf-8 -*-

from odoo import models, fields, api



class Expediente(models.Model):
    _name = 'uprofe.expediente'
    _description = 'UPROFE Expediente'
    _order = 'iNum_expediente desc'

    """Número de expediente: el siguiente al último que existe. Va antes de los campos porque se usa
    como valor por defecto de iNum_expediente (igual que _curso_actual en Guía docente)"""
    def _siguiente_numero(self):
        ultimo = self.search([], order='iNum_expediente desc', limit=1)
        return ultimo.iNum_expediente + 1

    # PK
    iNum_expediente = fields.Integer(string="Número de expediente", required=True, default=_siguiente_numero)
    dFecha_apertura = fields.Date(string="Fecha de apertura", required=True, default=fields.Date.today)
    selEstado = fields.Selection([('abierto', 'Abierto'),
                                  ('cerrado', 'Cerrado')],
                                 string="Estado", default='abierto')

    # Un expediente es de un alumno (1,1) y de una titulación (1,1). ondelete='restrict': no se puede
    # borrar un alumno o una titulación que tengan expedientes
    alumno_id = fields.Many2one('uprofe.alumno', string="Alumno", required=True, ondelete='restrict')
    titulacion_id = fields.Many2one('uprofe.titulacion', string="Titulación", required=True, ondelete='restrict')
    # Asignaturas superadas que se registran en el expediente (N a M)
    asignatura_ids = fields.Many2many('uprofe.asignatura', string="Asignaturas superadas")

    # Campos calculados (store=True para poder usarlos en el gráfico y en los filtros)
    # Nombre que se muestra al elegir el expediente: "Exp. 3 - Ana Ruiz García"
    name = fields.Char(string="Expediente", compute='_compute_name', store=True)
    fCreditos_superados = fields.Float(string="Créditos superados", compute='_compute_creditos', store=True)
    iNum_asignaturas = fields.Integer(string="Nº de asignaturas superadas", compute='_compute_creditos', store=True)
    # Porcentaje de la titulación que lleva superado
    fProgreso = fields.Float(string="Progreso (%)", compute='_compute_creditos', store=True)

    @api.depends('iNum_expediente', 'alumno_id')
    def _compute_name(self):
        for record in self:
            alumno = ''
            if record.alumno_id:
                alumno = f"{record.alumno_id.name} {record.alumno_id.sApellidos}"
            record.name = f"Exp. {record.iNum_expediente} - {alumno}"

    @api.depends('asignatura_ids', 'asignatura_ids.fCreditos', 'titulacion_id.iCreditos_totales')
    def _compute_creditos(self):
        for record in self:
            record.fCreditos_superados = sum(record.asignatura_ids.mapped('fCreditos'))
            record.iNum_asignaturas = len(record.asignatura_ids)
            if record.titulacion_id.iCreditos_totales:
                record.fProgreso = record.fCreditos_superados * 100 / record.titulacion_id.iCreditos_totales
            else:
                record.fProgreso = 0
