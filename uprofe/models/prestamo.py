from datetime import timedelta
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class Prestamo(models.Model):
    _name = 'uprofe.prestamo'
    _description = 'Préstamo de Biblioteca'
    _rec_name = 'sNumPrestamo'

    sNumPrestamo = fields.Char(string='numero de Préstamo', required=True, copy=False)
    dFechaPrestamo = fields.Date(string='Fecha de Préstamo', default=fields.Date.context_today, required=True)
    dFechaDevolucion = fields.Date(string='Fecha de Devolucion')
    observaciones = fields.Text(string='Observaciones')

    alumno_id = fields.Many2one('uprofe.alumno', string='Alumno', required=True)
    libro_id = fields.Many2one('uprofe.libro', string='Libro', required=True)

    dFechaLimite = fields.Date(
        string='Fecha Límite Devolución',
        compute='_compute_fecha_limite',
        store=True
    )
    dias_prestamo = fields.Integer(
        string='Días de préstamo',
        compute='_compute_dias_prestamo'
    )
    estado = fields.Selection([
        ('activo', 'En Préstamo'),
        ('devuelto', 'Devuelto'),
        ('retrasado', 'Con Retraso')
    ], string='Estado', compute='_compute_estado', store=True)

    # Evita números de préstamo repetidos en la base de datos
    _sql_constraints = [
        ('num_prestamo_unique', 'UNIQUE(sNumPrestamo)', 'El número de préstamo debe ser único.')
    ]

    # Comprueba si el libro tiene un préstamo asignado
    @api.constrains('libro_id')
    def _check_disponibilidad_libro(self):
        for record in self:
            if record.libro_id.estado == 'descatalogado':
                raise ValidationError("No se puede prestar un libro descatalogado.")
            prestamos_activos = len(record.libro_id.prestamo_ids.filtered(lambda p: not p.dFechaDevolucion))
            if prestamos_activos > record.libro_id.ejemplares_totales:
                raise ValidationError("No quedan ejemplares disponibles de este libro.")

    # 3. Comprueba la validez de la fecha de devolución
    @api.constrains('dFechaPrestamo', 'dFechaDevolucion')
    def _check_fechas(self):
        for record in self:
            if record.dFechaDevolucion and record.dFechaDevolucion < record.dFechaPrestamo:
                raise ValidationError("La fecha de devolución no puede ser anterior a la de préstamo!")

    # 4. Impide registrar un préstamo con fecha posterior al día de hoy
    @api.constrains('dFechaPrestamo')
    def _check_fecha_no_futura(self):
        hoy = fields.Date.context_today(self)
        for record in self:
            if record.dFechaPrestamo and record.dFechaPrestamo > hoy:
                raise ValidationError("La fecha de préstamo no puede ser posterior al día de hoy.")

    # Exige que el código de préstamo tenga al menos 3 caracteres
    @api.constrains('sNumPrestamo')
    def _check_num_prestamo_longitud(self):
        for record in self:
            if record.sNumPrestamo and len(record.sNumPrestamo.strip()) < 3:
                raise ValidationError("El número de préstamo debe tener al menos 3 caracteres.")

    # Calcula la fecha límite (15 días después del préstamo)
    @api.depends('dFechaPrestamo')
    def _compute_fecha_limite(self):
        for record in self:
            if record.dFechaPrestamo:
                record.dFechaLimite = record.dFechaPrestamo + timedelta(days=15)
            else:
                record.dFechaLimite = False

    # Calcula los días que dura el préstamo
    @api.depends('dFechaPrestamo', 'dFechaDevolucion')
    def _compute_dias_prestamo(self):
        hoy = fields.Date.context_today(self)
        for record in self:
            if record.dFechaPrestamo:
                fecha_fin = record.dFechaDevolucion or hoy
                record.dias_prestamo = max((fecha_fin - record.dFechaPrestamo).days, 0)
            else:
                record.dias_prestamo = 0

    # Calcula el estado del préstamo
    @api.depends('dFechaPrestamo', 'dFechaDevolucion', 'dFechaLimite')
    def _compute_estado(self):
        hoy = fields.Date.context_today(self)
        for record in self:
            if record.dFechaDevolucion:
                record.estado = 'devuelto'
            elif record.dFechaLimite and hoy > record.dFechaLimite:
                record.estado = 'retrasado'
            else:
                record.estado = 'activo'

    @api.model
    def _cron_actualizar_estado(self):
        prestamos = self.search([('dFechaDevolucion', '=', False)])
        self.env.add_to_compute(self._fields['estado'], prestamos)
        prestamos._recompute_recordset(['estado'])

    # Pone el número de préstamo en mayúsculas automáticamente al escribirlo
    @api.onchange('sNumPrestamo')
    def _onchange_num_prestamo(self):
        if self.sNumPrestamo:
            self.sNumPrestamo = self.sNumPrestamo.strip().upper()

    # Si no se escriben observaciones al crear el préstamo, pone un texto por defecto
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('observaciones'):
                vals['observaciones'] = 'Sin observaciones'
        return super().create(vals_list)