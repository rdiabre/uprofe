# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError


class Laboratorio(models.Model):
    _name = 'uprofe.laboratorio'
    _description = 'Laboratorio'
    _inherits = {'uprofe.espacio': 'espacio_id'}

    espacio_id = fields.Many2one('uprofe.espacio', required=True)

    cod_espacio = fields.Char(string='Código de Espacio', required=True)
    capacidad = fields.Integer(string='Capacidad')
    planta = fields.Char(string='Planta')


    especialidad = fields.Char(
        string='Especialidad',
        required=True,
        help='Ej: Química Orgánica, Robótica, Biología Celular...'
    )
    normas_seguridad = fields.Text(
        string='Normas de Seguridad',
        help='Protocolos de protección y seguridad obligatorios en el laboratorio'
    )


    grupo_inv_ids = fields.One2many(
        comodel_name='uprofe.grupo_inv',
        inverse_name='laboratorio_id',
        string='Grupos de Investigación'
    )

    TIPOS_ESPACIO = [
    'uprofe.aula',
    'uprofe.laboratorio',
    ]

    _sql_constraints = [
        ('espacio_unique', 'UNIQUE(espacio_id)', 'Este espacio ya está registrado como laboratorio.')
    ]

    @api.constrains('iCapacidad')
    def _check_capacidad(self):
        for record in self:
            if record.iCapacidad <= 0:
                raise ValidationError('La capacidad debe ser mayor que 0.')

    @api.constrains('iPlanta')
    def _check_planta(self):
        for record in self:
            if record.iPlanta < -3 or record.iPlanta > 10:
                raise ValidationError('La planta debe estar entre -3 y 10.')

    @api.constrains('especialidad')
    def _check_especialidad(self):
        for record in self:
            if len(record.especialidad.strip()) < 3:
                raise ValidationError('La especialidad debe tener al menos 3 caracteres.')

    @api.constrains('normas_seguridad')
    def _check_normas_seguridad(self):
        for record in self:
            if record.normas_seguridad and len(record.normas_seguridad.strip()) < 10:
                raise ValidationError('Las normas de seguridad deben tener al menos 10 caracteres.')

    @api.depends('sCod_espacio', 'edificio_id')
    def _compute_display_name(self):
        for record in self:
            record.display_name = f"{record.sCod_espacio or ''} ({record.edificio_id.sNombre or ''})"

    @api.onchange('sCod_espacio')
    def _onchange_cod_espacio(self):
        if self.sCod_espacio:
            self.sCod_espacio = self.sCod_espacio.strip().upper()

    def _sincronizar_datos_espacio(self, vals):
        if vals.get('sCod_espacio'):
            vals['sCod_espacio'] = vals['sCod_espacio'].strip().upper()
            vals['cod_espacio'] = vals['sCod_espacio']
        if 'iCapacidad' in vals:
            vals['capacidad'] = vals['iCapacidad']
        if 'iPlanta' in vals:
            vals['planta'] = str(vals['iPlanta'])
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._sincronizar_datos_espacio(vals)
        return super().create(vals_list)

    def write(self, vals):
        self._sincronizar_datos_espacio(vals)
        return super().write(vals)

    def unlink(self):
        if self.grupo_inv_ids:
            raise UserError('No se puede eliminar un laboratorio que tiene grupos de investigación asignados.')
        return super().unlink()
