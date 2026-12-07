# -*- coding: utf-8 -*-
from datetime import date

from odoo import models, fields, api

# Años permitidos para el curso académico: desde 2000/2001 hasta el curso que viene
PRIMER_ANIO = 2000

class GuiaDocente(models.Model):
    _name = 'uprofe.guia_docente'
    _description = 'UPROFE Guía docente'
    _order = 'sCurso_academico desc, asignatura_id'

    """Curso académico actual con el formato 2026/2027. Si estamos entre septiembre y diciembre de 2026,
    el curso es 2026/2027. Si estamos en enero de 2027, también es 2026/2027.
    Va antes de los campos porque se usa como valor por defecto de sCurso_academico."""
    def _curso_actual(self):
        hoy = fields.Date.context_today(self)
        if hoy.month >= 9:
            inicio = hoy.year
        else:
            inicio = hoy.year - 1
        return f"{inicio}/{inicio + 1}"

    # PK = (asignatura_id, sCurso_academico)
    # Una guía describe una asignatura (1,1). Si se borra la asignatura, se borran sus guías
    asignatura_id = fields.Many2one('uprofe.asignatura', string="Asignatura", required=True, ondelete='cascade')
    sCurso_academico = fields.Char(string="Curso académico", required=True, default=_curso_actual, help="Con el formato 2026/2027")
    binFichero = fields.Binary(string="Fichero", required=True, help="Guía docente en PDF")
    # Nombre del fichero subido (la vista lo rellena con filename="sNombre_fichero"). Sirve para comprobar que es .pdf
    sNombre_fichero = fields.Char(string="Nombre del fichero")
    
    # Copia del fichero solo para verlo con el visor de PDF (widget pdf_viewer) una vez guardada la guía
    binVista = fields.Binary(string="Vista previa", compute='_compute_vista')

    # Nombre que se muestra al elegir la guía en otros modelos: "702023 (2026/2027)"
    name = fields.Char(string="Guía docente", compute='_compute_name')
    # Si la guía es la del curso académico actual (no se guarda)
    bEs_actual = fields.Boolean(string="Curso actual", compute='_compute_es_actual')

    # Una guía se prepara en borrador y después se publica (workflow como el de Users en el gym, EPD 5)
    selEstado = fields.Selection([('borrador', 'Borrador'),
                                  ('publicada', 'Publicada')],
                                 string="Estado", default='borrador')
    dFecha_publicacion = fields.Date(string="Fecha de publicación", readonly=True)

    # Solo puede haber una guía por asignatura y curso académico
    _sql_constraints = [
        ('asignatura_curso_unique', 'unique(asignatura_id, "sCurso_academico")',
         'Esta asignatura ya tiene una guía docente para ese curso académico.'),
    ]

    @api.depends('asignatura_id', 'sCurso_academico')
    def _compute_name(self):
        for record in self:
            codigo = record.asignatura_id.sCod_asig
            if not codigo:
                codigo = ''
            curso = record.sCurso_academico
            if not curso:
                curso = ''
            record.name = f"{codigo} ({curso})"
    
    @api.depends('binFichero')
    def _compute_vista(self):
        for record in self:
            record.binVista = record.binFichero

    @api.depends('sCurso_academico')
    def _compute_es_actual(self):
        for record in self:
            record.bEs_actual = record.sCurso_academico == record._curso_actual()

    # Curso académico: formato 2026/2027, años consecutivos y dentro del rango permitido
    @api.constrains('sCurso_academico')
    def _check_curso(self):
        for record in self:
            curso = record.sCurso_academico
            if not curso or curso.strip() == '':
                raise models.ValidationError("El curso académico no puede estar vacío.")
            curso = curso.strip()
            # "2026/2027": 9 caracteres, 4 cifras, una barra y 4 cifras
            if len(curso) != 9 or curso[4] != '/' or not curso[:4].isdigit() or not curso[5:].isdigit():
                raise models.ValidationError("El curso académico debe tener el formato 2026/2027.")
            inicio = int(curso[:4])
            fin = int(curso[5:])
            if fin != inicio + 1:
                raise models.ValidationError("Los dos años del curso académico deben ser consecutivos (por ejemplo: 2026/2027).")
            siguiente = int(record._curso_actual()[:4]) + 1
            if inicio < PRIMER_ANIO:
                raise models.ValidationError(f"El curso académico no puede ser anterior a {PRIMER_ANIO}/{PRIMER_ANIO + 1}.")
            if inicio > siguiente:
                raise models.ValidationError(f"Solo se pueden crear guías hasta el curso {siguiente}/{siguiente + 1}.")

    # Fichero obligatorio. Se añade 'asignatura_id' para que la validación salte
    # también al crear la guía sin fichero (igual que 'partner_id' en Persona)
    @api.constrains('binFichero', 'asignatura_id')
    def _check_fichero(self):
        for record in self:
            if not record.binFichero:
                raise models.ValidationError("Hay que adjuntar el fichero de la guía docente.")

    # El fichero tiene que terminar en .pdf (lower(): también vale .PDF)
    @api.constrains('sNombre_fichero')
    def _check_pdf(self):
        for record in self:
            if record.sNombre_fichero and not record.sNombre_fichero.lower().endswith('.pdf'):
                raise models.ValidationError("La guía docente debe ser un fichero PDF.")

    # Curso académico sin espacios y con barra: "2026 - 2027" -> "2026/2027"
    @api.onchange('sCurso_academico')
    def _onchange_curso_academico(self):
        if self.sCurso_academico:
            self.sCurso_academico = self.sCurso_academico.replace(' ', '').replace('-', '/')

    # Una guía publicada tiene que tener la fecha de publicación, y esa fecha no puede ser futura
    @api.constrains('dFecha_publicacion', 'selEstado')
    def _check_fecha_publicacion(self):
        for record in self:
            if record.selEstado == 'publicada' and not record.dFecha_publicacion:
                raise models.ValidationError("Una guía publicada tiene que tener la fecha de publicación.")
            if record.dFecha_publicacion and record.dFecha_publicacion > fields.Date.context_today(self):
                raise models.ValidationError("La fecha de publicación no puede ser posterior a hoy.")

    # No se puede publicar una guía después de que acabe su curso (31 de agosto del segundo año)
    @api.constrains('dFecha_publicacion', 'sCurso_academico')
    def _check_publicacion_curso(self):
        for record in self:
            if record.dFecha_publicacion and record.sCurso_academico:
                fin_curso = int(record.sCurso_academico[5:])
                if record.dFecha_publicacion > date(fin_curso, 8, 31):
                    raise models.ValidationError(f"El curso {record.sCurso_academico} ya ha terminado: su guía no se puede publicar.")

    """REGLAS DE NEGOCIO (botones de la cabecera). Como en los btn_submit del gym, pero antes de escribir
    se valida: los atributos sencillos, las claves ajenas (FK) y el estado (si el botón se puede pulsar).
    No se usa create() ni unlink(): todo se hace con write() y las tuplas del Tema 6"""

    # Publicar la guía
    def btn_submit_to_publicada(self):
        for record in self:
            # Botón
            if record.selEstado == 'publicada':
                raise models.ValidationError(f"La guía {record.name} ya está publicada.")
            # Atributo sencillo
            if not record.sNombre_fichero or not record.sNombre_fichero.lower().endswith('.pdf'):
                raise models.ValidationError(f"La guía {record.name} tiene que tener un fichero PDF.")
            # FK: la asignatura tiene que tener las sesiones programadas
            if not record.asignatura_id.sesion_ids:
                raise models.ValidationError(f"{record.asignatura_id.name} todavía no tiene sesiones programadas.")
        self.write({'selEstado': 'publicada', 'dFecha_publicacion': fields.Date.context_today(self)})

    # Volver a borrador para poder cambiarla
    def btn_submit_to_borrador(self):
        for record in self:
            # Botón
            if record.selEstado == 'borrador':
                raise models.ValidationError(f"La guía {record.name} ya está en borrador.")
            # Atributo sencillo: la guía de un curso que ya ha terminado no se cambia
            fin_curso = int(record.sCurso_academico[5:])
            if fields.Date.context_today(self) > date(fin_curso, 8, 31):
                raise models.ValidationError(f"El curso {record.sCurso_academico} ya ha terminado: su guía no se puede cambiar.")
        self.write({'selEstado': 'borrador', 'dFecha_publicacion': False})

    # Copiar la guía en el curso siguiente (la copia queda en borrador)
    def btn_copiar_siguiente_curso(self):
        for record in self:
            # Botón: solo se copian las guías publicadas
            if record.selEstado != 'publicada':
                raise models.ValidationError("Solo se pueden copiar las guías publicadas.")
            inicio = int(record.sCurso_academico[:4]) + 1
            curso = f"{inicio}/{inicio + 1}"
            # FK
            existe = self.search([('asignatura_id', '=', record.asignatura_id.id), ('sCurso_academico', '=', curso)], limit=1)
            if existe:
                raise models.ValidationError(f"Ya existe la guía de {record.asignatura_id.name} del curso {curso}.")
            # (0, 0, {...}): crea la guía desde la relación de la asignatura (en lugar de create)
            record.asignatura_id.write({'guia_ids': [(0, 0, {'sCurso_academico': curso,
                                                              'binFichero': record.binFichero,
                                                              'sNombre_fichero': record.sNombre_fichero})]})

    # Poner al fichero el nombre estándar: GD_código_curso.pdf (por ejemplo GD_702023_2026-2027.pdf)
    def btn_nombre_estandar(self):
        for record in self:
            # Botón: una guía publicada no se cambia
            if record.selEstado == 'publicada':
                raise models.ValidationError("La guía está publicada: pásala a borrador para cambiarla.")
            # Atributo sencillo
            if not record.binFichero:
                raise models.ValidationError("La guía no tiene fichero.")
            nombre = f"GD_{record.asignatura_id.sCod_asig}_{record.sCurso_academico.replace('/', '-')}.pdf"
            if record.sNombre_fichero == nombre:
                raise models.ValidationError("El fichero ya tiene el nombre estándar.")
            record.write({'sNombre_fichero': nombre})

    # Publicar de una vez todas las guías del curso actual que siguen en borrador
    def btn_publicar_curso_actual(self):
        borradores = self.search([('selEstado', '=', 'borrador'), ('sCurso_academico', '=', self._curso_actual())])
        # FK
        if not borradores:
            raise models.ValidationError("No hay guías del curso actual en borrador.")
        # Atributo sencillo: todas tienen que tener un PDF
        sin_pdf = borradores.filtered(lambda g: not g.sNombre_fichero or not g.sNombre_fichero.lower().endswith('.pdf'))
        if sin_pdf:
            raise models.ValidationError(f"Estas guías no tienen un PDF: {', '.join(sin_pdf.mapped('name'))}.")
        # FK: sus asignaturas tienen que tener las sesiones programadas
        sin_sesiones = borradores.filtered(lambda g: not g.asignatura_id.sesion_ids)
        if sin_sesiones:
            raise models.ValidationError(f"Estas asignaturas no tienen sesiones: {', '.join(sin_sesiones.mapped('asignatura_id.name'))}.")
        # Todas con los mismos valores: un solo write (opción 3 del Tema 6)
        borradores.write({'selEstado': 'publicada', 'dFecha_publicacion': fields.Date.context_today(self)})
