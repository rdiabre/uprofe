
/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const MODELO_INVENTARIO = "uprofe.inventario";
const MODELO_LINEA = "uprofe.inventario.linea";
const MODELO_OBJETO = "maintenance.equipment";

export class RevisionInventario extends Component {
    static template = "uprofe.RevisionInventario";

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");

        this.state = useState({
            cargando: true,
            cargandoLineas: false,
            inventarios: [],
            inventarioId: false,
            lineas: [],
            busqueda: "",
            filtro: "todos",
            guardandoId: false,
        });

        onWillStart(async () => {
            await this.cargarInventarios();
        });
    }

    // Carga los inventarios disponibles
    async cargarInventarios() {
        try {
            this.state.inventarios = await this.orm.searchRead(
                MODELO_INVENTARIO,
                [],
                ["name", "dFecha_inventariado", "espacio_id", "responsable_id"],
                {
                    order: "dFecha_inventariado desc, id desc",
                    limit: 100,
                }
            );

            // Seleccionamos inicialmente el inventario más reciente
            if (this.state.inventarios.length) {
                this.state.inventarioId = this.state.inventarios[0].id;
                await this.cargarLineas(this.state.inventarioId);
            }
        } catch (error) {
            this.mostrarError(error);
        } finally {
            this.state.cargando = false;
        }
    }

    // Carga las líneas del inventario seleccionado
    async cargarLineas(inventarioId) {
        this.state.lineas = [];

        if (!inventarioId) {
            return;
        }

        this.state.cargandoLineas = true;

        try {
            const lineas = await this.orm.searchRead(
                MODELO_LINEA,
                [["inventario_id", "=", inventarioId]],
                ["objeto_id", "bEncontrado", "sObservaciones"],
                { order: "id asc" }
            );

            // Obtenemos los objetos relacionados para mostrar sus datos
            const idsObjetos = lineas
                .map((linea) => linea.objeto_id && linea.objeto_id[0])
                .filter(Boolean);

            let objetos = [];

            if (idsObjetos.length) {
                objetos = await this.orm.searchRead(
                    MODELO_OBJETO,
                    [["id", "in", idsObjetos]],
                    ["name", "sTipo_objeto", "state"]
                );
            }

            const objetosPorId = Object.fromEntries(
                objetos.map((objeto) => [objeto.id, objeto])
            );

            const tipos = {
                mobiliario: "Mobiliario",
                equipo: "Equipo",
            };

            const estados = {
                nuevo: "Nuevo",
                seminuevo: "Seminuevo",
                desgastado: "Desgastado",
                averiado: "Averiado",
                desaparecido: "Desaparecido",
            };

            this.state.lineas = lineas.map((linea) => {
                const objetoId = linea.objeto_id && linea.objeto_id[0];
                const objeto = objetosPorId[objetoId];

                return {
                    ...linea,
                    objetoNombre: objeto
                        ? objeto.name
                        : (linea.objeto_id && linea.objeto_id[1]) || "Objeto no disponible",
                    tipoTexto: objeto
                        ? (tipos[objeto.sTipo_objeto] || objeto.sTipo_objeto)
                        : "-",
                    estadoTexto: objeto
                        ? (estados[objeto.state] || objeto.state)
                        : "-",
                    sObservaciones: linea.sObservaciones || "",
                    modificado: false,
                };
            });
        } catch (error) {
            this.mostrarError(error);
        } finally {
            this.state.cargandoLineas = false;
        }
    }

    // Inventario seleccionado
    get inventarioSeleccionado() {
        return this.state.inventarios.find(
            (inventario) => inventario.id === this.state.inventarioId
        );
    }

    // Resumen de la revisión
    get totalObjetos() {
        return this.state.lineas.length;
    }

    get totalEncontrados() {
        return this.state.lineas.filter((linea) => linea.bEncontrado).length;
    }

    get totalPendientes() {
        return this.totalObjetos - this.totalEncontrados;
    }

    get porcentajeEncontrados() {
        if (!this.totalObjetos) {
            return 0;
        }

        return Math.round((this.totalEncontrados / this.totalObjetos) * 100);
    }

    // Líneas visibles según búsqueda y filtro
    get lineasVisibles() {
        const texto = this.state.busqueda.trim().toLowerCase();

        return this.state.lineas.filter((linea) => {
            if (this.state.filtro === "encontrados" && !linea.bEncontrado) {
                return false;
            }

            if (this.state.filtro === "pendientes" && linea.bEncontrado) {
                return false;
            }

            const contenido = [
                linea.objetoNombre,
                linea.tipoTexto,
                linea.estadoTexto,
                linea.sObservaciones,
            ].join(" ").toLowerCase();

            return !texto || contenido.includes(texto);
        });
    }

    // Cambiar de inventario
    async onInventarioChange(ev) {
        this.state.inventarioId = Number(ev.target.value) || false;
        this.state.busqueda = "";
        this.state.filtro = "todos";

        await this.cargarLineas(this.state.inventarioId);
    }

    onBusqueda(ev) {
        this.state.busqueda = ev.target.value;
    }

    cambiarFiltro(filtro) {
        this.state.filtro = filtro;
    }

    // Modificar el estado encontrado
    cambiarEncontrado(linea, ev) {
        linea.bEncontrado = ev.target.checked;
        linea.modificado = true;
    }

    // Modificar las observaciones
    cambiarObservaciones(linea, ev) {
        linea.sObservaciones = ev.target.value;
        linea.modificado = true;
    }

    // Guardar una línea en el ORM
    async guardarLinea(linea) {
        if (this.state.guardandoId) {
            return;
        }

        this.state.guardandoId = linea.id;

        try {
            await this.orm.write(
                MODELO_LINEA,
                [linea.id],
                {
                    bEncontrado: linea.bEncontrado,
                    sObservaciones: linea.sObservaciones || false,
                }
            );

            linea.modificado = false;

            this.notification.add("Línea de inventario actualizada correctamente.", {
                type: "success",
            });
        } catch (error) {
            this.mostrarError(error);
        } finally {
            this.state.guardandoId = false;
        }
    }

    // Actualizar los datos
    async actualizar() {
        await this.cargarLineas(this.state.inventarioId);
    }

    formatearFecha(fecha) {
        if (!fecha) {
            return "-";
        }

        const [anyo, mes, dia] = fecha.split("-");
        return `${dia}/${mes}/${anyo}`;
    }

    mostrarError(error) {
        const mensaje =
            (error && error.data && error.data.message) ||
            (error && error.message) ||
            String(error);

        this.notification.add(mensaje, {
            title: "Error",
            type: "danger",
        });
    }
}

registry.category("actions").add(
    "uprofe.action_revision_inventario",
    RevisionInventario
);
