# -*- coding: utf-8 -*-
from datetime import timedelta

from odoo import models, fields, api

# Duración mínima y máxima de las sesiones (en horas: 0.5 = media hora)
DURACION_MIN = 0.5
DURACION_MAX = 6.0

class Sesion(models.Model):
    _name = 'uprofe.sesion'
    _description = 'UPROFE Sesión'
    _order = 'dtInicio asc'

    # Asignatura de la sesión
    asignatura_id = fields.Many2one('uprofe.asignatura', string="Asignatura", required=True)
    # Tipo de sesión de la sesión
    tipo_sesion_id = fields.Many2one('uprofe.tipo_sesion', string="Tipo de sesión", required=True)
    # Profesores de la sesión. Normalmente 1, pero podrían haber más
    profesor_ids = fields.Many2many('uprofe.profesor', string="Profesores")

    # AULA (1,1) y ALUMNO (se matricula, 0,N) se añadirán cuando existan esos modelos
    #hola, soy paco, añado esto porque se peta 'aula' al querer usar odoo, un beso <3
    aula_id = fields.Many2one('uprofe.aula', string='Aula')

    # iN_sesion es PK, junto con la asignatura
    iN_sesion = fields.Integer(string="Número de sesión", required=True, default=1)

    dtInicio = fields.Datetime(string="Inicio", required=True, default=fields.Datetime.now) # Lo último viene en el enunciado de la EPD 3
    dtFin = fields.Datetime(string="Fin", required=True, default=fields.Datetime.now)

    # Campos calculados
    # Nombre que se muestra al elegir la sesión en otros modelos: "702023 · Sesión 3"
    name = fields.Char(string="Sesión", compute='_compute_name')
    fDuracion = fields.Float(string="Duración (horas)", compute='_compute_duracion', store=True) # Se usa para calcular las estadísticas del graph de Tipo_Sesion

    # Alumnos matriculados en la sesión. Es el otro lado del Many2many sesion_ids de Alumno: como no se indica
    # la tabla, Odoo usa la misma para los dos lados (uprofe_alumno_uprofe_sesion_rel)
    alumno_ids = fields.Many2many('uprofe.alumno', string="Alumnos")
    iNum_alumnos = fields.Integer(string="Nº de alumnos", compute='_compute_num_alumnos')

    # El número de sesión no se puede repetir dentro de una asignatura
    _sql_constraints = [
        ('asignatura_n_sesion_unique', 'unique(asignatura_id, "iN_sesion")',
         'Ya existe una sesión con ese número en esta asignatura.'),
    ]

    @api.depends('asignatura_id', 'iN_sesion')
    def _compute_name(self):
        for record in self:
            codigo_asig = record.asignatura_id.sCod_asig 
            if not codigo_asig:
                codigo_asig = ''
            record.name = f"{codigo_asig} · Sesión {record.iN_sesion}"

    # Calcula la duración restando los segundos. total_seconds() / 3600 la pasa a horas
    @api.depends('dtInicio', 'dtFin')
    def _compute_duracion(self):
        for record in self:
            if record.dtInicio and record.dtFin:
                record.fDuracion = (record.dtFin - record.dtInicio).total_seconds() / 3600
            else:
                record.fDuracion = 0

    @api.onchange('iN_sesion')
    def onchange_n_sesion(self):
        if self.iN_sesion <= 0:
            return {
                'value': {'iN_sesion': 1},
                'warning': {
                    'title': 'Valores incorrectos',
                    'message': 'El número de sesión debe ser mayor que 0. ¿Quisiste escribir 1?'
                }
            }

    # Número de sesión mayor que 0
    @api.constrains('iN_sesion')
    def _check_n_sesion(self):
        for record in self:
            if record.iN_sesion <= 0:
                raise models.ValidationError("El número de sesión debe ser mayor que 0.")

    # El fin después del inicio, el mismo día y con una duración razonable
    @api.constrains('dtInicio', 'dtFin')
    def _check_horas(self):
        for record in self:
            if record.dtFin <= record.dtInicio:
                raise models.ValidationError("La hora de fin debe ser posterior a la hora de inicio.")
            if record.dtInicio.date() != record.dtFin.date():
                raise models.ValidationError("La sesión debe empezar y terminar el mismo día.")
            if record.fDuracion < DURACION_MIN or record.fDuracion > DURACION_MAX:
                raise models.ValidationError(f"Una sesión debe durar entre {DURACION_MIN} y {DURACION_MAX} horas.")

    # Las sesiones son de lunes a viernes (weekday(): lunes = 0 ... sábado = 5, domingo = 6)
    @api.constrains('dtInicio')
    def _check_fecha(self):
        for record in self:
            if record.dtInicio.weekday() >= 5:
                raise models.ValidationError("No se pueden programar sesiones en sábado ni en domingo.")

    # Al menos un profesor. Se añade 'asignatura_id' para que la validación salte
    # también al crear la sesión sin profesores.
    @api.constrains('profesor_ids', 'asignatura_id')
    def _check_profesores(self):
        for record in self:
            if not record.profesor_ids:
                raise models.ValidationError("La sesión debe tener al menos un profesor.")

    # Un profesor no puede impartir dos sesiones a la vez: se solapan si una empieza
    # antes de que acabe la otra y acaba después de que empiece la otra
    @api.constrains('profesor_ids', 'dtInicio', 'dtFin')
    def _check_solapamiento(self):
        for record in self:
            solapada = self.search([
                ('id', '!=', record.id),
                ('profesor_ids', 'in', record.profesor_ids.ids),
                ('dtInicio', '<', record.dtFin),
                ('dtFin', '>', record.dtInicio),
            ], limit=1)
            if solapada:
                # &: profesores que están en las dos sesiones
                profesores = (solapada.profesor_ids & record.profesor_ids).mapped('name')
                raise models.ValidationError(f"{', '.join(profesores)} ya tiene la sesión {solapada.name} a esa hora.")

    # Al elegir la asignatura, propone el siguiente número de sesión
    @api.onchange('asignatura_id')
    def _onchange_asignatura(self):
        if self.asignatura_id:
            ultima = self.search([('asignatura_id', '=', self.asignatura_id.id)], order='iN_sesion desc', limit=1)
            if ultima:
                self.iN_sesion = ultima.iN_sesion + 1
            else:
                self.iN_sesion = 1

    @api.depends('alumno_ids')
    def _compute_num_alumnos(self):
        for record in self:
            record.iNum_alumnos = len(record.alumno_ids)

    """REGLAS DE NEGOCIO (botones de la cabecera). Como en los btn_submit del gym, pero antes de escribir
    se valida: los atributos sencillos, las claves ajenas (FK) y el estado (si el botón se puede pulsar).
    No se usa create() ni unlink(): todo se hace con write() y las tuplas del Tema 6"""

    # Desmatricular a todos los alumnos (como btn_desapuntarSocios del gym en la EPD 6)
    def btn_desmatricular_alumnos(self):
        hoy = fields.Datetime.now()
        for record in self:
            # Botón: una sesión que ya se ha dado no se cambia
            if record.dtInicio < hoy:
                raise models.ValidationError(f"La sesión {record.name} ya se ha dado.")
            # FK
            if not record.alumno_ids:
                raise models.ValidationError(f"La sesión {record.name} no tiene alumnos.")
        # (5,): quita todos los alumnos de la relación. Un solo write para todas las sesiones
        self.write({'alumno_ids': [(5,)]})

    # Matricular a los alumnos que ya van a otras sesiones de la misma asignatura
    def btn_matricular_alumnos(self):
        hoy = fields.Datetime.now()
        for record in self:
            # Botón
            if record.dtInicio < hoy:
                raise models.ValidationError(f"La sesión {record.name} ya se ha dado.")
            alumnos = self.env['uprofe.alumno'].search([('sesion_ids.asignatura_id', '=', record.asignatura_id.id)])
            nuevos = alumnos - record.alumno_ids
            # FK
            if not nuevos:
                raise models.ValidationError(f"No hay alumnos nuevos de {record.asignatura_id.name} que matricular.")
            # (6, 0, ids): la relación pasa a ser esta lista (los que ya estaban y los nuevos)
            record.write({'alumno_ids': [(6, 0, (record.alumno_ids | nuevos).ids)]})

    # Poner los mismos profesores que en la sesión anterior de la asignatura
    def btn_mismos_profesores(self):
        for record in self:
            anterior = self.search([('asignatura_id', '=', record.asignatura_id.id),
                                    ('dtInicio', '<', record.dtInicio)], order='dtInicio desc', limit=1)
            # FK
            if not anterior:
                raise models.ValidationError(f"No hay ninguna sesión de {record.asignatura_id.name} antes de esta.")
            # Botón
            if anterior.profesor_ids == record.profesor_ids:
                raise models.ValidationError("La sesión ya tiene los mismos profesores que la anterior.")
            # Si algún profesor tiene otra sesión a esa hora, salta la validación _check_solapamiento
            record.write({'profesor_ids': [(6, 0, anterior.profesor_ids.ids)]})

    # Mover la sesión a la misma hora de la semana siguiente
    def btn_mover_semana_siguiente(self):
        hoy = fields.Datetime.now()
        for record in self:
            # Botón
            if record.dtInicio < hoy:
                raise models.ValidationError(f"La sesión {record.name} ya se ha dado: no se puede mover.")
            # FK: la asignatura no puede tener ya otra sesión a esa hora
            inicio = record.dtInicio + timedelta(days=7)
            ocupada = self.search([('asignatura_id', '=', record.asignatura_id.id), ('dtInicio', '=', inicio)], limit=1)
            if ocupada:
                raise models.ValidationError(f"La semana siguiente ya está la sesión {ocupada.name} a esa hora.")
            # Cada sesión tiene sus fechas: un write por registro (timedelta, Tema 6)
            record.write({'dtInicio': inicio, 'dtFin': record.dtFin + timedelta(days=7)})

    # Repetir la sesión la semana siguiente: crea otra igual 7 días después
    def btn_repetir_semana(self):
        for record in self:
            inicio = record.dtInicio + timedelta(days=7)
            # FK: la asignatura no puede tener ya otra sesión a esa hora
            ocupada = self.search([('asignatura_id', '=', record.asignatura_id.id), ('dtInicio', '=', inicio)], limit=1)
            if ocupada:
                raise models.ValidationError(f"La semana siguiente ya está la sesión {ocupada.name} a esa hora.")
            # Atributo sencillo: el siguiente número de sesión de la asignatura (como en _onchange_asignatura)
            ultima = self.search([('asignatura_id', '=', record.asignatura_id.id)], order='iN_sesion desc', limit=1)
            # (0, 0, {...}): crea la sesión desde la relación de la asignatura (en lugar de create)
            record.asignatura_id.write({'sesion_ids': [(0, 0, {
                'iN_sesion': ultima.iN_sesion + 1,
                'tipo_sesion_id': record.tipo_sesion_id.id,
                'profesor_ids': [(6, 0, record.profesor_ids.ids)],
                'aula_id': record.aula_id.id,
                'alumno_ids': [(6, 0, record.alumno_ids.ids)],
                'dtInicio': inicio,
                'dtFin': record.dtFin + timedelta(days=7),
            })]})
