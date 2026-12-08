from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError

class Evento(models.Model):
    _name = 'uprofe.evento'
    _description = "Eventos de la universidad"
    _rec_name = 'sTitulo'

    sCodEvento = fields.Char(string='Código evento', required = True, copy=False)
    iAforo = fields.Integer(string='Aforo máximo')
    sTitulo = fields.Char(string='Título evento',required=True)
    sDescripcion = fields.Text(string='Descripción del evento')
    dFecha = fields.Date(string='Fecha del evento')

    fHoraIni = fields.Float(string='Hora de inicio del evento')

    #DEPENDENCIAS BLOQUEADAS#

    tipo_evento_id = fields.Many2one('uprofe.tipo_evento', string='Tipo de Evento')
    # imparte_persona_ids = fields.Many2many('uprofe.persona', 'evento_imparte_rel', 'evento_id', 'persona_id', string='Impartido por')
    # organiza_persona_ids = fields.Many2many('uprofe.persona', 'evento_organiza_rel', 'evento_id', 'persona_id', string='Organizado por')

    inscripcion_ids = fields.One2many('uprofe.evento_inscripcion', 'evento_id', string='Inscripciones')

    _sql_constraints = [
        ('cod_evento_unique', 'UNIQUE(sCodEvento)', 'Ya existe un evento con este código.')
    ]

    @api.constrains('dFecha')
    def _check_fechas_evento(self):
        for record in self:
            if not record.dFecha:
                continue
            posteriores = record.inscripcion_ids.filtered(
                lambda i: i.fecha_inscripcion and i.fecha_inscripcion > record.dFecha
            )
            if posteriores:
                raise ValidationError('La fecha del evento no puede ser anterior a la fecha de sus inscripciones.')

    @api.constrains('iAforo')
    def _check_aforo(self):
        for record in self:
            if record.iAforo <= 0:
                raise ValidationError('El aforo máximo debe ser superior a cero.')

    @api.constrains('iAforo')
    def _check_aforo_inscripciones(self):
        for record in self:
            confirmadas = len(record.inscripcion_ids.filtered(lambda i: i.estado == 'confirmado'))
            if record.iAforo < confirmadas:
                raise ValidationError(
                    f'El aforo no puede ser inferior a las {confirmadas} inscripciones ya confirmadas.'
                )

    @api.constrains('fHoraIni')
    def _check_hora_inicio(self):
        for record in self:
            if record.fHoraIni < 0 or record.fHoraIni >= 24:
                raise ValidationError('La hora de inicio debe estar entre las 0:00 y las 23:59.')

    @api.constrains('sTitulo')
    def _check_titulo(self):
        for record in self:
            if record.sTitulo and len(record.sTitulo.strip()) < 3:
                raise ValidationError('El título del evento debe tener al menos 3 caracteres.')

    @api.depends('sCodEvento', 'sTitulo')
    def _compute_display_name(self):
        for record in self:
            record.display_name = f"[{record.sCodEvento or ''}] {record.sTitulo or ''}"

    @api.onchange('sCodEvento')
    def _onchange_cod_evento(self):
        if self.sCodEvento:
            self.sCodEvento = self.sCodEvento.strip().upper()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('sCodEvento'):
                vals['sCodEvento'] = vals['sCodEvento'].strip().upper()
            if vals.get('sTitulo'):
                vals['sTitulo'] = vals['sTitulo'].strip()
        return super().create(vals_list)

    def copy_data(self, default=None):
        vals_list = super().copy_data(default=default)
        for record, vals in zip(self, vals_list):
            vals.setdefault('sCodEvento', f"{record.sCodEvento}-COPIA")
            if not (default or {}).get('sTitulo'):
                vals['sTitulo'] = f"{record.sTitulo} (copia)"
        return vals_list

    def unlink(self):
        if self.inscripcion_ids.filtered(lambda i: i.estado == 'confirmado'):
            raise UserError('No se puede eliminar un evento que tiene inscripciones confirmadas.')
        return super().unlink()

    def action_confirmar_inscripciones(self):
        for record in self:
            confirmadas = len(record.inscripcion_ids.filtered(lambda i: i.estado == 'confirmado'))
            pendientes = record.inscripcion_ids.filtered(lambda i: i.estado == 'pendiente').sorted('fecha_inscripcion')
            plazas = max(record.iAforo - confirmadas, 0)
            pendientes[:plazas].write({'estado': 'confirmado'})

    
