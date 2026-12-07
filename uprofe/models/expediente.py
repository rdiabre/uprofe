# -*- coding: utf-8 -*-
from datetime import date

from odoo import models, fields, api

# La Universidad Pablo de Olavide se creó en 1997: no puede haber expedientes anteriores
FECHA_MINIMA = date(1997, 1, 1)
NOTA_APROBADO = 5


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
    # Notas del alumno en las actas (1,N)
    linea_ids = fields.One2many('uprofe.linea_acta', 'expediente_id', string="Calificaciones")

    # Campos calculados (store=True para poder usarlos en el gráfico y en los filtros)
    # Nombre que se muestra al elegir el expediente: "Exp. 3 - Ana Ruiz García"
    name = fields.Char(string="Expediente", compute='_compute_name', store=True)
    fCreditos_superados = fields.Float(string="Créditos superados", compute='_compute_creditos', store=True)
    iNum_asignaturas = fields.Integer(string="Nº de asignaturas superadas", compute='_compute_creditos', store=True)
    # Porcentaje de la titulación que lleva superado
    fProgreso = fields.Float(string="Progreso (%)", compute='_compute_creditos', store=True)
    fNota_media = fields.Float(string="Nota media", compute='_compute_nota_media', store=True, digits=(4, 2))

    # Unicidad con índice en la base de datos
    _sql_constraints = [
        ('num_expediente_unique', 'unique("iNum_expediente")', 'Ya existe un expediente con este número.'),
        # Un alumno solo tiene un expediente en cada titulación
        ('alumno_titulacion_unique', 'unique(alumno_id, titulacion_id)', 'Este alumno ya tiene un expediente en esta titulación.'),
    ]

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

    # Media de las notas aprobadas en las actas ya publicadas
    @api.depends('linea_ids.fNota', 'linea_ids.selEstado_acta')
    def _compute_nota_media(self):
        for record in self:
            aprobadas = record.linea_ids.filtered(lambda l: l.fNota >= NOTA_APROBADO and l.selEstado_acta != 'borrador')
            if aprobadas:
                record.fNota_media = sum(aprobadas.mapped('fNota')) / len(aprobadas)
            else:
                record.fNota_media = 0

    # Número de expediente mayor que 0
    @api.constrains('iNum_expediente')
    def _check_num_expediente(self):
        for record in self:
            if record.iNum_expediente <= 0:
                raise models.ValidationError("El número de expediente debe ser mayor que 0.")

    # La fecha de apertura no puede ser futura
    @api.constrains('dFecha_apertura')
    def _check_fecha_futura(self):
        for record in self:
            if record.dFecha_apertura > fields.Date.today():
                raise models.ValidationError("La fecha de apertura no puede ser posterior a hoy.")

    # Ni anterior a la creación de la universidad
    @api.constrains('dFecha_apertura')
    def _check_fecha_minima(self):
        for record in self:
            if record.dFecha_apertura < FECHA_MINIMA:
                raise models.ValidationError("La fecha de apertura no puede ser anterior a 1997, año de creación de la Universidad Pablo de Olavide.")

    # Ni anterior a la fecha de ingreso del alumno
    @api.constrains('dFecha_apertura', 'alumno_id')
    def _check_fecha_ingreso(self):
        for record in self:
            ingreso = record.alumno_id.dtFechaIngreso
            if ingreso and record.dFecha_apertura < ingreso:
                raise models.ValidationError(f"La fecha de apertura no puede ser anterior al ingreso del alumno ({ingreso}).")

    # No se pueden superar más créditos de los que tiene la titulación
    @api.constrains('asignatura_ids', 'titulacion_id')
    def _check_creditos(self):
        for record in self:
            maximo = record.titulacion_id.iCreditos_totales
            if maximo and record.fCreditos_superados > maximo:
                raise models.ValidationError(f"El expediente pasa de los {maximo} créditos de la titulación.")

    """REGLAS DE NEGOCIO (botones de la cabecera). Como en los btn_submit del gym, pero antes de escribir
    se valida: los atributos sencillos, las claves ajenas (FK) y el estado (si el botón se puede pulsar).
    No se usa create() ni unlink(): todo se hace con write() y las tuplas del Tema 6"""

    # Cerrar el expediente cuando el alumno ha superado todos los créditos
    def btn_submit_to_cerrado(self):
        for record in self:
            # Botón
            if record.selEstado == 'cerrado':
                raise models.ValidationError(f"El {record.name} ya está cerrado.")
            # FK
            if not record.titulacion_id.iCreditos_totales:
                raise models.ValidationError(f"{record.titulacion_id.name} no tiene los créditos totales.")
            # Atributo sencillo
            if record.fCreditos_superados < record.titulacion_id.iCreditos_totales:
                raise models.ValidationError(f"El alumno solo ha superado {record.fCreditos_superados} de "
                                             f"{record.titulacion_id.iCreditos_totales} créditos.")
        self.write({'selEstado': 'cerrado'})

    # Reabrir un expediente cerrado
    def btn_submit_to_abierto(self):
        for record in self:
            # Botón
            if record.selEstado == 'abierto':
                raise models.ValidationError(f"El {record.name} ya está abierto.")
        self.write({'selEstado': 'abierto'})

    # Poner al alumno en el curso que le corresponde por los créditos que ha superado
    def btn_actualizar_curso(self):
        for record in self:
            # Botón
            if record.selEstado == 'cerrado':
                raise models.ValidationError(f"El {record.name} está cerrado.")
            # FK
            titulacion = record.titulacion_id
            if not titulacion.fCreditos_por_curso:
                raise models.ValidationError(f"{titulacion.name} no tiene los créditos por curso.")
            # Atributo sencillo: un curso más por cada bloque de créditos superado (// es la división entera),
            # sin pasar del último curso de la titulación
            curso = int(record.fCreditos_superados // titulacion.fCreditos_por_curso) + 1
            if curso > titulacion.iDuracion_cursos:
                curso = titulacion.iDuracion_cursos
            if curso == record.alumno_id.iCursoActual:
                raise models.ValidationError(f"El alumno ya está en {curso}º.")
            # write en otro modelo a través de la FK
            record.alumno_id.write({'iCursoActual': curso})

    # Registrar en el expediente las asignaturas aprobadas en las actas publicadas
    def btn_actualizar_asignaturas(self):
        for record in self:
            # Botón
            if record.selEstado == 'cerrado':
                raise models.ValidationError(f"El {record.name} está cerrado.")
            # FK
            if not record.linea_ids:
                raise models.ValidationError(f"El {record.name} no tiene calificaciones.")
            aprobadas = record.linea_ids.filtered(lambda l: l.fNota >= NOTA_APROBADO and l.selEstado_acta != 'borrador')
            asignaturas = aprobadas.mapped('asignatura_id')
            if asignaturas == record.asignatura_ids:
                raise models.ValidationError("Las asignaturas superadas ya están al día.")
            # (6, 0, ids): la relación pasa a ser exactamente esta lista
            record.write({'asignatura_ids': [(6, 0, asignaturas.ids)]})

    # Abrir las calificaciones del expediente
    def btn_ver_calificaciones(self):
        self.ensure_one()
        if not self.linea_ids:
            raise models.ValidationError(f"El {self.name} no tiene calificaciones.")
        return {
            'name': self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'uprofe.linea_acta',
            'view_mode': 'list,pivot,form',
            'domain': [('expediente_id', '=', self.id)],
        }


# Herencia por extensión (Tema 5): se añaden los expedientes al modelo Alumno, que es de otro compañero,
# sin tocar su fichero. Los campos se guardan en la misma tabla de Alumno
class Alumno(models.Model):
    _inherit = 'uprofe.alumno'

    expediente_ids = fields.One2many('uprofe.expediente', 'alumno_id', string="Expedientes")
    iNum_expedientes = fields.Integer(string="Nº de expedientes", compute='_compute_num_expedientes')

    @api.depends('expediente_ids')
    def _compute_num_expedientes(self):
        for record in self:
            record.iNum_expedientes = len(record.expediente_ids)
