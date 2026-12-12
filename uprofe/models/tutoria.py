from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError

class Tutoria(models.Model):
    _name = 'uprofe.tutoria'
    _description = 'Tutoría Programada'

    # Atributos nativos
    dFecha = fields.Date(string='Fecha', default=fields.Date.context_today, required=True)
    sUsuProfesor = fields.Char(string='Usuario Profesor', required=True)
    sUsuAlumno = fields.Char(string='Usuario Alumno', required=True)
    bTelematico = fields.Boolean(string='Es Telemática', default=False)
    bAsiste = fields.Boolean(string='Asiste', default=False)
    sEnlace = fields.Char(string='Enlace Videollamada')

    # Relación interna
    horario_tutoria_id = fields.Many2one('uprofe.horario_tutoria', string='Horario de Tutoría', required=True)

    fHoraIni = fields.Float(related='horario_tutoria_id.fHoraIni', string='Hora de Inicio', readonly=True)
    fHoraFin = fields.Float(related='horario_tutoria_id.fHoraFin', string='Hora de Fin', readonly=True)

    name = fields.Char(string='Referencia', compute='_compute_name', store=True)
    fDuracion = fields.Float(string='Duración (h)', compute='_compute_duracion', store=True)
    estado = fields.Selection([
        ('pendiente', 'Pendiente'),
        ('realizada', 'Realizada'),
        ('no_asistida', 'No Asistida')
    ], string='Estado', compute='_compute_estado', store=True)

    # --- DEPENDENCIAS BLOQUEADAS ---
    # alumno_id = fields.Many2one('uprofe.alumno', string='Alumno')

    # SQL: Evita reservar el mismo horario exactamente en la misma fecha dos veces
    _sql_constraints = [
        ('horario_fecha_unique', 'UNIQUE(horario_tutoria_id, dFecha)',
         'Ya existe una tutoría reservada para ese horario en esa fecha.')
    ]

    # Comprueba que el horario de tutoría no tenga más de una tutoría asignada
    @api.constrains('horario_tutoria_id')
    def _check_horario_unico(self):
        for record in self:
            otras = self.search_count([
                ('horario_tutoria_id', '=', record.horario_tutoria_id.id),
                ('id', '!=', record.id),
            ])
            if otras:
                raise ValidationError("Este horario de tutoría ya está reservado")

    # Impide que el profesor y el alumno tengan exactamente el mismo usuario
    @api.constrains('sUsuProfesor', 'sUsuAlumno')
    def _check_usuarios_distintos(self):
        for record in self:
            if record.sUsuProfesor and record.sUsuAlumno:
                if record.sUsuProfesor.strip().lower() == record.sUsuAlumno.strip().lower():
                    raise ValidationError("El usuario del profesor y del alumno no pueden ser el mismo.")

    # Si es telemática, exige indicar un enlace de videollamada
    @api.constrains('bTelematico', 'sEnlace')
    def _check_enlace_telematico(self):
        for record in self:
            if record.bTelematico and not record.sEnlace:
                raise ValidationError("Si la tutoría es telemática, debes indicar un enlace de videollamada.")

    # Impide marcar asistencia si la fecha de la tutoría aún no ha llegado
    @api.constrains('bAsiste', 'dFecha')
    def _check_asistencia_futura(self):
        hoy = fields.Date.context_today(self)
        for record in self:
            if record.bAsiste and record.dFecha and record.dFecha > hoy:
                raise ValidationError("No se puede marcar asistencia en una tutoría futura.")

    # Genera automáticamente un nombre descriptivo para la tutoría
    @api.depends('sUsuAlumno', 'sUsuProfesor', 'dFecha')
    def _compute_name(self):
        for record in self:
            if record.sUsuAlumno and record.dFecha:
                record.name = f"Tutoría {record.sUsuAlumno} ({record.dFecha})"
            else:
                record.name = "Nueva Tutoría"

    # Calcula la duración en horas a partir de fHoraFin y fHoraIni
    @api.depends('fHoraIni', 'fHoraFin')
    def _compute_duracion(self):
        for record in self:
            if record.fHoraFin and record.fHoraIni:
                record.fDuracion = max(record.fHoraFin - record.fHoraIni, 0.0)
            else:
                record.fDuracion = 0.0

    # Calcula el estado según si asistió o si la fecha ya pasó
    @api.depends('bAsiste', 'dFecha')
    def _compute_estado(self):
        hoy = fields.Date.context_today(self)
        for record in self:
            if record.bAsiste:
                record.estado = 'realizada'
            elif record.dFecha and record.dFecha < hoy:
                record.estado = 'no_asistida'
            else:
                record.estado = 'pendiente'

    @api.model
    def _cron_actualizar_estado(self):
        tutorias = self.search([('bAsiste', '=', False)])
        self.env.add_to_compute(self._fields['estado'], tutorias)
        tutorias._recompute_recordset(['estado'])

    # Limpia espacios y pasa a minúsculas los nombres de usuario al escribirlos
    @api.onchange('sUsuProfesor', 'sUsuAlumno', 'bTelematico')
    def _onchange_limpiar_campos(self):
        if self.sUsuProfesor:
            self.sUsuProfesor = self.sUsuProfesor.strip().lower()
        if self.sUsuAlumno:
            self.sUsuAlumno = self.sUsuAlumno.strip().lower()
        if not self.bTelematico:
            self.sEnlace = False

    # Acción rápida para confirmar asistencia desde un botón en el formulario
    def action_confirmar_asistencia(self):
        hoy = fields.Date.context_today(self)
        for record in self:
            if record.dFecha and record.dFecha > hoy:
                raise UserError("No puedes confirmar asistencia antes de la fecha de la tutoría.")
            record.bAsiste = True

