from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError

class TipoEvento(models.Model):
    _name = 'uprofe.tipo_evento'
    _description = 'Tipos de Eventos'
    _rec_name = 'sTipoEvento'

    sCodigoEvento = fields.Char(string='Código del Tipo', required=True, copy=False)
    sTipoEvento = fields.Char(string='Tipo de Evento', required=True)

    evento_ids = fields.One2many('uprofe.evento', 'tipo_evento_id', string='Eventos de este tipo')

    _sql_constraints = [
        ('codigo_unique', 'UNIQUE(sCodigoEvento)', 'Ya existe un tipo de evento con este código.'),
        ('tipo_unique', 'UNIQUE(sTipoEvento)', 'Ya existe un tipo de evento con este nombre.'),
    ]

    @api.constrains('sCodigoEvento')
    def _check_codigo_longitud(self):
        for record in self:
            if len(record.sCodigoEvento.strip()) < 2:
                raise ValidationError('El código debe tener al menos 2 caracteres.')

    @api.constrains('sCodigoEvento')
    def _check_codigo_sin_espacios(self):
        for record in self:
            if ' ' in record.sCodigoEvento.strip():
                raise ValidationError('El código no puede contener espacios.')

    @api.constrains('sTipoEvento')
    def _check_tipo_longitud(self):
        for record in self:
            if len(record.sTipoEvento.strip()) < 3:
                raise ValidationError('El nombre del tipo de evento debe tener al menos 3 caracteres.')

    @api.onchange('sCodigoEvento')
    def _onchange_codigo(self):
        if self.sCodigoEvento:
            self.sCodigoEvento = self.sCodigoEvento.strip().upper()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('sCodigoEvento'):
                vals['sCodigoEvento'] = vals['sCodigoEvento'].strip().upper()
            if vals.get('sTipoEvento'):
                vals['sTipoEvento'] = vals['sTipoEvento'].strip()
        return super().create(vals_list)

    def write(self, vals):
        if vals.get('sCodigoEvento'):
            vals['sCodigoEvento'] = vals['sCodigoEvento'].strip().upper()
        if vals.get('sTipoEvento'):
            vals['sTipoEvento'] = vals['sTipoEvento'].strip()
        return super().write(vals)

    def unlink(self):
        if self.evento_ids:
            raise UserError('No se puede eliminar un tipo de evento que tiene eventos asociados.')
        return super().unlink()

    def copy_data(self, default=None):
        vals_list = super().copy_data(default=default)
        for record, vals in zip(self, vals_list):
            vals.setdefault('sCodigoEvento', f"{record.sCodigoEvento}-COPIA")
            if not (default or {}).get('sTipoEvento'):
                vals['sTipoEvento'] = f"{record.sTipoEvento} (copia)"
        return vals_list
