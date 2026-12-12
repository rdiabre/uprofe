# -*- coding: utf-8 -*-
import re
from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError

class Aula(models.Model):
    _name = 'uprofe.aula'
    _description = 'Aula'
    _inherits = {'uprofe.espacio': 'espacio_id'}

    espacio_id = fields.Many2one('uprofe.espacio', required=True)

    # Atributos propios de Aula
    calendario_academico = fields.Char(
        string='Calendario Académico',
        required=True
    )
    tipo_aula = fields.Selection(
        selection=[
            ('docente', 'Aula Docente'),
            ('informatica', 'Aula de Informática'),
            ('seminario', 'Seminario'),
            ('laboratorio', 'Laboratorio')
        ],
        string='Tipo de Aula',
        default='docente',
        required=True
    )

    horario_tutoria_ids = fields.One2many(
        comodel_name='uprofe.horario_tutoria',
        inverse_name='aula_id',
        string='Horarios de Tutoría'
    )
    sesion_ids = fields.One2many(
        comodel_name='uprofe.sesion',
        inverse_name='aula_id',
        string='Sesiones'
    )
    convocatoria_asignatura_ids = fields.One2many(
        comodel_name='uprofe.convocatoria_asignatura',
        inverse_name='aula_id',
        string='Convocatorias de Asignatura'
    )

    TIPOS_ESPACIO = [
        'uprofe.aula',
        'uprofe.laboratorio',
    ]

    @api.constrains('iCapacidad')
    def _check_capacidad(self):
        for record in self:
            if record.iCapacidad <= 0:
                raise ValidationError('La capacidad debe ser mayor que 0.')

    @api.constrains('sCod_espacio')
    def _check_cod_espacio(self):
        for record in self:
            if not record.sCod_espacio or not record.sCod_espacio.strip():
                raise ValidationError('El código de espacio no puede estar vacío.')

    _sql_constraints = [
        ('espacio_unique', 'UNIQUE(espacio_id)', 'Este espacio ya está registrado como aula.')
    ]

    @api.constrains('iPlanta')
    def _check_planta(self):
        for record in self:
            if record.iPlanta < -3 or record.iPlanta > 10:
                raise ValidationError('La planta debe estar entre -3 y 10.')

    @api.constrains('calendario_academico')
    def _check_calendario_academico(self):
        for record in self:
            if not re.match(r'^\d{4}-\d{4}$', record.calendario_academico.strip()):
                raise ValidationError('El calendario académico debe tener el formato AAAA-AAAA, por ejemplo 2026-2027.')

    @api.depends('sCod_espacio', 'edificio_id')
    def _compute_display_name(self):
        for record in self:
            record.display_name = f"{record.sCod_espacio or ''} ({record.edificio_id.sNombre or ''})"

    @api.onchange('sCod_espacio')
    def _onchange_cod_espacio(self):
        if self.sCod_espacio:
            self.sCod_espacio = self.sCod_espacio.strip().upper()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('sCod_espacio'):
                vals['sCod_espacio'] = vals['sCod_espacio'].strip().upper()
        return super().create(vals_list)

    def write(self, vals):
        if vals.get('sCod_espacio'):
            vals['sCod_espacio'] = vals['sCod_espacio'].strip().upper()
        return super().write(vals)

    def unlink(self):
        if self.horario_tutoria_ids or self.sesion_ids or self.convocatoria_asignatura_ids:
            raise UserError('No se puede eliminar un aula con horarios de tutoría, sesiones o convocatorias asignadas.')
        return super().unlink()
