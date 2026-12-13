# -*- coding: utf-8 -*-
import re
from odoo import models, fields, api

MAX_CODIGO = 10
MAX_NOMBRE = 60
MAX_CURSO = 6             # un grado tiene 4 cursos, a veces hasta 6
MAX_CREDITOS = 30         # el TFG puede tener más de 6
HORAS_POR_CREDITO = 25    # 1 crédito ECTS equivale a 25-30 horas de trabajo del alumno
REGEX_CODIGO = r'^[A-Z0-9]+$'  # letras mayúsculas y números, sin espacios. Ej: 702023
CURSOS_GUIA = 5           # se guardan las guías de los últimos 5 cursos
PORCENTAJE_FALTAS = 20    # se puede faltar al 20 % de las sesiones


class Asignatura(models.Model):
    _name = 'uprofe.asignatura'
    _description = 'UPROFE Asignatura'
    _order = 'iCurso asc, selCuatrimestre asc, name asc'

    sCod_asig = fields.Char(string="Código", required=True, help="Código de la asignatura. Por ejemplo: 702023") # PK
    name = fields.Char(string="Nombre", required=True)
    iCurso = fields.Integer(string="Curso", required=True, default=1)
    selCuatrimestre = fields.Selection([('1', 'Primer cuatrimestre'),
                                        ('2', 'Segundo cuatrimestre'),
                                        ('anual', 'Anual')],
                                       string="Cuatrimestre", required=True, default='1')
    fCreditos = fields.Float(string="Créditos ECTS", required=True, default=6.0)
    iLimite_faltas = fields.Integer(string="Límite de faltas", default=0,
                                    help="Número máximo de faltas de asistencia permitidas")

    # Una asignatura tiene sus guías docentes (1,N)
    guia_ids = fields.One2many('uprofe.guia_docente', 'asignatura_id', string="Guías docentes")
    # Una asignatura tiene sus sesiones (1,N)
    sesion_ids = fields.One2many('uprofe.sesion', 'asignatura_id', string="Sesiones")

    # Campos calculados (no se guardan)
    # Horas de trabajo que supone la asignatura para el alumno
    fHoras_trabajo = fields.Float(string="Horas de trabajo del alumno", compute='_compute_horas_trabajo',
                                  help=f"Créditos ECTS x {HORAS_POR_CREDITO} horas")
    # La guía docente vigente es la del curso académico más reciente
    guia_actual_id = fields.Many2one('uprofe.guia_docente', string="Guía docente vigente", compute='_compute_guia_actual')
    # Número de sesiones y horas programadas
    iNum_sesiones = fields.Integer(string="Número de sesiones", compute='_compute_sesiones')
    fHoras_programadas = fields.Float(string="Horas programadas", compute='_compute_sesiones')
    # Alumnos matriculados en alguna sesión de la asignatura
    iNum_alumnos = fields.Integer(string="Alumnos matriculados", compute='_compute_alumnos')

    # Unicidad de la clave con índice en la base de datos
    _sql_constraints = [
        ('cod_asig_unique', 'unique("sCod_asig")', 'Ya existe una asignatura con este código.'),
    ]

    @api.depends('fCreditos')
    def _compute_horas_trabajo(self):
        for record in self:
            record.fHoras_trabajo = record.fCreditos * HORAS_POR_CREDITO

    # Recorre las guías y se queda con la de curso más reciente. Los cursos se pueden comparar
    # como texto porque tienen el mismo formato: "2026/2027" > "2025/2026"
    @api.depends('guia_ids', 'guia_ids.sCurso_academico')
    def _compute_guia_actual(self):
        for record in self:
            actual = False
            for guia in record.guia_ids:
                if not actual or guia.sCurso_academico > actual.sCurso_academico:
                    actual = guia
            record.guia_actual_id = actual

    @api.depends('sesion_ids', 'sesion_ids.fDuracion')
    def _compute_sesiones(self):
        for record in self:
            record.iNum_sesiones = len(record.sesion_ids)
            record.fHoras_programadas = sum(record.sesion_ids.mapped('fDuracion'))

    # Sin vacíos, máximo de caracteres y solo letras mayúsculas y números
    @api.constrains('sCod_asig')
    def _check_codigo(self):
        for record in self:
            codigo = record.sCod_asig
            if not codigo or codigo.strip() == '':
                raise models.ValidationError("El código de la asignatura no puede estar vacío.")
            codigo = codigo.strip()
            if len(codigo) > MAX_CODIGO:
                raise models.ValidationError(f"El código no puede tener más de {MAX_CODIGO} caracteres.")
            if not re.match(REGEX_CODIGO, codigo):
                raise models.ValidationError("El código solo puede contener letras mayúsculas y números, sin espacios.")

    # Sin vacíos y con máximo de caracteres
    @api.constrains('name')
    def _check_nombre(self):
        for record in self:
            nombre = record.name
            if not nombre or nombre.strip() == '':
                raise models.ValidationError("El nombre de la asignatura no puede estar vacío.")
            nombre = nombre.strip()
            if len(nombre) > MAX_NOMBRE:
                raise models.ValidationError(f"El nombre no puede tener más de {MAX_NOMBRE} caracteres.")

    # Entre 1 y el máximo de cursos de una titulación
    @api.constrains('iCurso')
    def _check_curso(self):
        for record in self:
            if record.iCurso < 1 or record.iCurso > MAX_CURSO:
                raise models.ValidationError(f"El curso debe estar entre 1 y {MAX_CURSO}.")

    # Mayores que 0, con un máximo y en múltiplos de 0,5 (3, 4,5, 6...)
    @api.constrains('fCreditos')
    def _check_creditos(self):
        for record in self:
            if record.fCreditos <= 0:
                raise models.ValidationError("Los créditos deben ser mayores que 0.")
            if record.fCreditos > MAX_CREDITOS:
                raise models.ValidationError(f"Una asignatura no puede tener más de {MAX_CREDITOS} créditos.")
            # Si al multiplicar por 2 sale un número entero, es múltiplo de 0,5 (4,5 x 2 = 9; 4,3 x 2 = 8,6)
            if (record.fCreditos * 2) % 1 != 0:
                raise models.ValidationError("Los créditos deben ser un múltiplo de 0,5 (por ejemplo: 4,5 o 6).")

    # No puede ser negativo
    @api.constrains('iLimite_faltas')
    def _check_limite_faltas(self):
        for record in self:
            if record.iLimite_faltas < 0:
                raise models.ValidationError("El límite de faltas no puede ser negativo.")

    # Mayúsculas y sin espacios
    @api.onchange('sCod_asig')
    def _onchange_codigo(self):
        if self.sCod_asig:
            self.sCod_asig = self.sCod_asig.replace(' ', '').upper()

    # Sin espacios sobrantes y con la primera letra en mayúscula
    @api.onchange('name')
    def _onchange_nombre(self):
        if self.name:
            nombre = self.name.strip()
            self.name = nombre[:1].upper() + nombre[1:]

    # Busca en otro modelo con self.env[...] (Tema 6): los alumnos que van a alguna sesión de la asignatura
    def _compute_alumnos(self):
        for record in self:
            alumnos = self.env['uprofe.alumno'].search([('sesion_ids.asignatura_id', '=', record.id)])
            record.iNum_alumnos = len(alumnos)

    """REGLAS DE NEGOCIO (botones de la cabecera). Como en los btn_submit del gym, pero antes de escribir
    se valida: los atributos sencillos, las claves ajenas (FK) y el estado (si el botón se puede pulsar).
    No se usa create() ni unlink(): todo se hace con write() y las tuplas del Tema 6"""

    # Borrar las sesiones que aún no se han dado
    def btn_borrar_sesiones_futuras(self):
        hoy = fields.Datetime.now()
        for record in self:
            futuras = record.sesion_ids.filtered(lambda s: s.dtInicio > hoy)
            # FK
            if not futuras:
                raise models.ValidationError(f"{record.name} no tiene sesiones futuras.")
            # FK: si hay alumnos matriculados en ellas, antes hay que desmatricularlos
            alumnos = self.env['uprofe.alumno'].search([('sesion_ids', 'in', futuras.ids)])
            if alumnos:
                raise models.ValidationError(f"Hay {len(alumnos)} alumnos matriculados en las sesiones futuras: desmatricúlalos antes.")
            # (2, id): borra cada sesión (en lugar de unlink). Todas las tuplas en un solo write
            record.write({'sesion_ids': [(2, sesion.id) for sesion in futuras]})

    # Copiar la guía docente más reciente en el curso académico actual
    def btn_copiar_guia(self):
        for record in self:
            curso = self.env['uprofe.guia_docente']._curso_actual()
            # FK
            if not record.guia_actual_id:
                raise models.ValidationError(f"{record.name} no tiene ninguna guía docente que copiar.")
            # Botón: si ya existe la del curso actual, no se copia
            if record.guia_actual_id.sCurso_academico == curso:
                raise models.ValidationError(f"Ya existe la guía docente del curso {curso}.")
            # Atributo sencillo
            if not record.guia_actual_id.binFichero:
                raise models.ValidationError("La guía docente que se quiere copiar no tiene fichero.")
            # (0, 0, {...}): crea la guía nueva desde la relación (en lugar de create)
            record.write({'guia_ids': [(0, 0, {'sCurso_academico': curso,
                                                'binFichero': record.guia_actual_id.binFichero,
                                                'sNombre_fichero': record.guia_actual_id.sNombre_fichero})]})

    # Borrar las guías de hace más de 5 cursos (nunca la vigente)
    def btn_borrar_guias_antiguas(self):
        inicio_actual = int(self.env['uprofe.guia_docente']._curso_actual()[:4])
        for record in self:
            antiguas = record.guia_ids.filtered(lambda g: int(g.sCurso_academico[:4]) <= inicio_actual - CURSOS_GUIA
                                                and g != record.guia_actual_id)
            # FK
            if not antiguas:
                raise models.ValidationError(f"{record.name} no tiene guías de hace más de {CURSOS_GUIA} cursos.")
            # (2, id): borra cada guía
            record.write({'guia_ids': [(2, guia.id) for guia in antiguas]})

    # El límite de faltas es el 20 % de las sesiones programadas
    def btn_calcular_limite_faltas(self):
        for record in self:
            # FK
            if not record.sesion_ids:
                raise models.ValidationError(f"{record.name} no tiene sesiones programadas.")
            # Atributo sencillo: // es la división entera (12 sesiones -> 2 faltas)
            limite = record.iNum_sesiones * PORCENTAJE_FALTAS // 100
            if limite == record.iLimite_faltas:
                raise models.ValidationError(f"El límite de faltas ya es {limite}.")
            # Cada asignatura tiene su valor: un write por registro
            record.write({'iLimite_faltas': limite})

    # Poner a las sesiones sin aula el aula de la primera sesión que sí la tiene
    def btn_asignar_aula(self):
        for record in self:
            con_aula = record.sesion_ids.filtered(lambda s: s.aula_id)
            sin_aula = record.sesion_ids - con_aula
            # FK
            if not sin_aula:
                raise models.ValidationError("Todas las sesiones ya tienen aula.")
            if not con_aula:
                raise models.ValidationError("Ninguna sesión tiene aula: pon el aula a mano en alguna.")
            # sorted() del Tema 6: la primera sesión por fecha
            aula = con_aula.sorted(key=lambda s: s.dtInicio)[0].aula_id
            # Todas las sesiones sin aula con el mismo valor: un solo write (opción 3 del Tema 6)
            sin_aula.write({'aula_id': aula.id})
