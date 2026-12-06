# -*- coding: utf-8 -*-

from odoo import models, fields, api

NOTA_APROBADO = 5
NOTA_MAXIMA = 10
# Como mucho una matrícula de honor por cada 20 alumnos del acta (y al menos una)
ALUMNOS_POR_MATRICULA = 20
# Con un 4,5 o más se puede aprobar por compensación
NOTA_COMPENSACION = 4.5


class LineaActa(models.Model):
    _name = 'uprofe.linea_acta'
    _description = 'UPROFE Línea de acta'
    _order = 'acta_id, id'

    # La línea es de un acta (entidad débil: si se borra el acta, se borran sus líneas)
    acta_id = fields.Many2one('uprofe.acta', string="Acta", required=True, ondelete='cascade')
    expediente_id = fields.Many2one('uprofe.expediente', string="Expediente", required=True, ondelete='restrict')
    convocatoria_id = fields.Many2one('uprofe.convocatoria_asignatura', string="Convocatoria")
    fNota = fields.Float(string="Nota", required=True, default=0, digits=(3, 1))
    # Número de línea dentro del acta (1, 2, 3...). Es calculado: no se puede repetir ni hay que escribirlo
    iNum_linea = fields.Integer(string="Línea", compute='_compute_num_linea', store=True)

    # Nombre de la línea para que se lea bien en los desplegables (por ejemplo, en las reclamaciones)
    name = fields.Char(string="Alumno y nota", compute='_compute_name', store=True)

    # Datos del acta y del expediente que se copian en la línea (store=True para poder agrupar y filtrar por ellos)
    alumno_id = fields.Many2one('uprofe.alumno', string="Alumno", compute='_compute_datos', store=True)
    asignatura_id = fields.Many2one('uprofe.asignatura', string="Asignatura", compute='_compute_datos', store=True)
    profesor_id = fields.Many2one('uprofe.profesor', string="Profesor", compute='_compute_datos', store=True)
    selEstado_acta = fields.Selection([('borrador', 'Borrador'),
                                       ('publicada', 'Publicada'),
                                       ('cerrada', 'Cerrada')],
                                      string="Estado del acta", compute='_compute_datos', store=True)

    # Campos calculados
    selCalificacion = fields.Selection([('suspenso', 'Suspenso'),
                                        ('aprobado', 'Aprobado'),
                                        ('notable', 'Notable'),
                                        ('sobresaliente', 'Sobresaliente'),
                                        ('matricula', 'Matrícula de honor')],
                                       string="Calificación", compute='_compute_calificacion', store=True)
    # Veces que el alumno se ha examinado de la asignatura (contando esta)
    iConvocatoria = fields.Integer(string="Nº de convocatoria", compute='_compute_convocatoria')

    # Un alumno solo puede estar una vez en cada acta
    _sql_constraints = [
        ('acta_alumno_unique', 'unique(acta_id, alumno_id)', 'Este alumno ya está en el acta.'),
    ]

    @api.depends('expediente_id.alumno_id', 'acta_id.asignatura_id', 'acta_id.profesor_id', 'acta_id.selEstado')
    def _compute_datos(self):
        for record in self:
            record.alumno_id = record.expediente_id.alumno_id
            record.asignatura_id = record.acta_id.asignatura_id
            record.profesor_id = record.acta_id.profesor_id
            record.selEstado_acta = record.acta_id.selEstado

    @api.depends('alumno_id', 'fNota')
    def _compute_name(self):
        for record in self:
            alumno = ''
            if record.alumno_id:
                alumno = f"{record.alumno_id.name} {record.alumno_id.sApellidos}"
            record.name = f"{alumno} ({record.fNota})"

    # Posición de la línea entre las del acta
    @api.depends('acta_id.linea_ids')
    def _compute_num_linea(self):
        for record in self:
            record.iNum_linea = 0
            numero = 1
            for linea in record.acta_id.linea_ids:
                if linea == record:
                    record.iNum_linea = numero
                numero += 1

    @api.depends('fNota')
    def _compute_calificacion(self):
        for record in self:
            if record.fNota < NOTA_APROBADO:
                record.selCalificacion = 'suspenso'
            elif record.fNota < 7:
                record.selCalificacion = 'aprobado'
            elif record.fNota < 9:
                record.selCalificacion = 'notable'
            elif record.fNota < NOTA_MAXIMA:
                record.selCalificacion = 'sobresaliente'
            else:
                record.selCalificacion = 'matricula'

    # Busca las líneas del mismo alumno y asignatura en actas de esa fecha o anteriores
    @api.depends('alumno_id', 'asignatura_id', 'acta_id.dFecha')
    def _compute_convocatoria(self):
        for record in self:
            anteriores = self.search([('alumno_id', '=', record.alumno_id.id),
                                      ('asignatura_id', '=', record.asignatura_id.id),
                                      ('acta_id.dFecha', '<=', record.acta_id.dFecha)])
            record.iConvocatoria = len(anteriores)

    # Nota entre 0 y 10
    @api.constrains('fNota')
    def _check_nota(self):
        for record in self:
            if record.fNota < 0 or record.fNota > NOTA_MAXIMA:
                raise models.ValidationError(f"La nota debe estar entre 0 y {NOTA_MAXIMA}.")

    # Un alumno no puede estar a la vez en dos actas en borrador de la misma asignatura
    @api.constrains('expediente_id', 'acta_id')
    def _check_otra_acta_borrador(self):
        for record in self:
            if record.acta_id.selEstado == 'borrador':
                otra = self.search([('id', '!=', record.id),
                                    ('alumno_id', '=', record.alumno_id.id),
                                    ('asignatura_id', '=', record.asignatura_id.id),
                                    ('selEstado_acta', '=', 'borrador')], limit=1)
                if otra:
                    raise models.ValidationError(f"El alumno ya está en el {otra.acta_id.name}, que también está en borrador.")

    # En un acta cerrada no se puede poner ni cambiar ninguna nota
    @api.constrains('fNota', 'acta_id')
    def _check_acta_cerrada(self):
        for record in self:
            if record.acta_id.selEstado == 'cerrada':
                raise models.ValidationError(f"El {record.acta_id.name} está cerrada: no se pueden cambiar sus notas.")

    # El alumno tiene que tener el expediente abierto y estar matriculado en alguna sesión de la asignatura
    @api.constrains('expediente_id', 'acta_id')
    def _check_alumno(self):
        for record in self:
            if record.expediente_id.selEstado == 'cerrado':
                raise models.ValidationError(f"El {record.expediente_id.name} está cerrado.")
            asignaturas = record.alumno_id.sesion_ids.mapped('asignatura_id')
            if record.asignatura_id not in asignaturas:
                raise models.ValidationError(f"{record.alumno_id.name} {record.alumno_id.sApellidos} no está matriculado en {record.asignatura_id.name}.")

    # Como mucho una matrícula de honor por cada 20 alumnos del acta
    @api.constrains('fNota')
    def _check_matriculas(self):
        for record in self:
            acta = record.acta_id
            matriculas = acta.linea_ids.filtered(lambda l: l.fNota == NOTA_MAXIMA)
            # // es la división entera: 35 alumnos -> 1, 40 alumnos -> 2. Al menos una
            maximo = max(1, len(acta.linea_ids) // ALUMNOS_POR_MATRICULA)
            if len(matriculas) > maximo:
                raise models.ValidationError(f"En esta acta solo puede haber {maximo} matrícula(s) de honor.")

    # Si se escribe una nota mayor que 10, se pone un 10 y se avisa (como onchange_classes del gym)
    @api.onchange('fNota')
    def onchange_nota(self):
        if self.fNota > NOTA_MAXIMA:
            return {
                'value': {'fNota': NOTA_MAXIMA},
                'warning': {
                    'title': 'Valores incorrectos',
                    'message': 'La nota máxima es un 10.'
                }
            }

    # Si el alumno ya tiene la asignatura aprobada en su expediente, se avisa
    @api.onchange('expediente_id')
    def _onchange_expediente(self):
        if self.expediente_id and self.acta_id.asignatura_id in self.expediente_id.asignatura_ids:
            return {
                'warning': {
                    'title': 'Asignatura ya superada',
                    'message': 'Este alumno ya tiene la asignatura aprobada en su expediente.'
                }
            }

    """REGLAS DE NEGOCIO (botones del formulario de la nota). Como en los btn_submit del gym, pero antes de escribir
    se valida: los atributos sencillos, las claves ajenas (FK) y el estado (si el botón se puede pulsar).
    No se usa create() ni unlink(): todo se hace con write() y las tuplas del Tema 6"""

    # Poner la matrícula de honor (un 10)
    def btn_matricula_honor(self):
        for record in self:
            # Botón
            if record.acta_id.selEstado != 'borrador':
                raise models.ValidationError("Solo se pueden cambiar las notas de un acta en borrador.")
            # Atributo sencillo
            if record.fNota < 9:
                raise models.ValidationError("La matrícula de honor solo se da con un sobresaliente (9 o más).")
            if record.fNota == NOTA_MAXIMA:
                raise models.ValidationError("Ya tiene matrícula de honor.")
        # El cupo de matrículas del acta lo comprueba la validación _check_matriculas
        self.write({'fNota': NOTA_MAXIMA})

    # Aprobado por compensación: con un 4,5 o más se pone un 5
    def btn_aprobar_compensacion(self):
        for record in self:
            # Botón
            if record.acta_id.selEstado != 'borrador':
                raise models.ValidationError("Solo se pueden cambiar las notas de un acta en borrador.")
            # Atributo sencillo
            if record.fNota < NOTA_COMPENSACION or record.fNota >= NOTA_APROBADO:
                raise models.ValidationError(f"Solo se compensa una nota de {NOTA_COMPENSACION} o más y menor que {NOTA_APROBADO}.")
            # FK
            if record.expediente_id.selEstado == 'cerrado':
                raise models.ValidationError(f"El {record.expediente_id.name} está cerrado.")
        self.write({'fNota': NOTA_APROBADO})

    # Poner la asignatura en el expediente si la nota es un aprobado, o quitarla si no (tras una reclamación, por ejemplo)
    def btn_actualizar_expediente(self):
        for record in self:
            # Botón: solo con el acta publicada
            if record.acta_id.selEstado == 'borrador':
                raise models.ValidationError("El acta todavía está en borrador.")
            expediente = record.expediente_id
            # FK
            if expediente.selEstado == 'cerrado':
                raise models.ValidationError(f"El {expediente.name} está cerrado.")
            if record.fNota >= NOTA_APROBADO:
                # Atributo sencillo
                if record.asignatura_id in expediente.asignatura_ids:
                    raise models.ValidationError("La asignatura ya está en el expediente.")
                # (4, id): añade la asignatura al expediente
                expediente.write({'asignatura_ids': [(4, record.asignatura_id.id)]})
            else:
                # Solo se quita si no la tiene aprobada en otra acta
                otra = expediente.linea_ids.filtered(lambda l: l != record and l.asignatura_id == record.asignatura_id
                                                     and l.fNota >= NOTA_APROBADO)
                if otra:
                    raise models.ValidationError(f"El alumno tiene la asignatura aprobada en el {otra[0].acta_id.name}.")
                if record.asignatura_id not in expediente.asignatura_ids:
                    raise models.ValidationError("La asignatura no está en el expediente.")
                # (3, id): quita la asignatura del expediente (sin borrarla)
                expediente.write({'asignatura_ids': [(3, record.asignatura_id.id)]})

    # Quitar al alumno del acta (en lugar de unlink)
    def btn_quitar_del_acta(self):
        for record in self:
            # Botón
            if record.acta_id.selEstado != 'borrador':
                raise models.ValidationError("Solo se pueden quitar alumnos de un acta en borrador.")
            # Atributo sencillo: si ya tiene nota, no se quita sin querer
            if record.fNota > 0:
                raise models.ValidationError("El alumno ya tiene nota: ponla a 0 antes de quitarlo.")
            # (2, id): borra la línea desde la relación del acta
            record.acta_id.write({'linea_ids': [(2, record.id)]})

    # Abrir el expediente del alumno
    def btn_ver_expediente(self):
        self.ensure_one()
        return {
            'name': self.expediente_id.name,
            'type': 'ir.actions.act_window',
            'res_model': 'uprofe.expediente',
            'view_mode': 'form',
            'res_id': self.expediente_id.id,
        }
