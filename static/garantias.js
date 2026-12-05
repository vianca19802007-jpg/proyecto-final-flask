const formulario = document.getElementById('formLogin');

if (formulario) {
    formulario.addEventListener('submit', async function(e) {
        e.preventDefault();

        const username = document.getElementById('username').value;
        const password = document.getElementById('password').value;
        const mensaje = document.getElementById('mensaje');

        try {
            const respuesta = await fetch('/login', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    username: username,
                    password: password
                })
            });

            const datos = await respuesta.json();

            if (respuesta.ok) {
                sessionStorage.setItem('token', datos.token);
                sessionStorage.setItem('rol', datos.rol);

                window.location.href = '/inicio';
            } else {
                mensaje.textContent = datos.error;
            }

        } catch (error) {
            mensaje.textContent = 'Error al conectar con el servidor.';
        }
    });
}


// Verificar acceso a la pagina de inicio
if (window.location.pathname === '/inicio') {
    const token = sessionStorage.getItem('token');

    if (!token) {
        window.location.href = '/login';
    } else {
        fetch('/verificar-token', {
            headers: {
                'Authorization': 'Bearer ' + token
            }
        })
        .then(respuesta => {
            if (!respuesta.ok) {
                sessionStorage.clear();
                window.location.href = '/login';
            }
        })
        .catch(error => {
            sessionStorage.clear();
            window.location.href = '/login';
        });
    }
}
if (window.location.pathname === '/registrar_solicitud') {
    const selectCliente = document.getElementById('id_cliente');
    const selectUnidad = document.getElementById('id_garantia');
    const formSolicitud = document.getElementById('formSolicitud');
    const mensaje = document.getElementById('mensaje');
    const token = sessionStorage.getItem('token');

    fetch('/api/clientes', {
        headers: { 'Authorization': 'Bearer ' + token }
    })
    .then(res => res.json())
    .then(clientes => {
        clientes.forEach(c => {
            selectCliente.innerHTML += `<option value="${c.id_cliente}">${c.nombre}</option>`;
        });
    });

    selectCliente.addEventListener('change', function() {
        const idCliente = this.value;
        selectUnidad.innerHTML = '<option value="">Cargando unidades...</option>';
        
        if(idCliente) {
            fetch(`/api/unidades-cliente/${idCliente}`, {
                headers: { 'Authorization': 'Bearer ' + token }
            })
            .then(res => res.json())
            .then(unidades => {
                selectUnidad.innerHTML = '<option value="">Seleccione una unidad...</option>';
                selectUnidad.disabled = false;
                unidades.forEach(u => {
                    selectUnidad.innerHTML += `<option value="${u.id_garantia}">${u.producto} - Serie: ${u.numero_serie} (Vence: ${u.fecha_fin})</option>`;
                });
            });
        } else {
            selectUnidad.innerHTML = '<option value="">Primero seleccione un cliente...</option>';
            selectUnidad.disabled = true;
        }
    });

    formSolicitud.addEventListener('submit', async function(e) {
        e.preventDefault();
        const id_garantia = selectUnidad.value;
        const tipo = document.getElementById('tipo').value;
        const motivo = document.getElementById('motivo').value;

        const res = await fetch('/api/solicitudes', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': 'Bearer ' + token
            },
            body: JSON.stringify({ id_garantia, tipo, motivo })
        });

        const datos = await res.json();
        if (res.ok) {
            mensaje.style.color = "green";
            mensaje.textContent = datos.mensaje;
            formSolicitud.reset();
        } else {
            mensaje.style.color = "red";
            mensaje.textContent = datos.error;
        }
    });
}

// ==========================================================
// LISTADO DE SOLICITUDES (Con enlace a Detalle / Resolución)
// ==========================================================
if (window.location.pathname === '/solicitudes') {
    const token = sessionStorage.getItem('token');
    const cuerpoTabla = document.getElementById('cuerpoTabla');

    fetch('/api/solicitudes', {
        headers: { 'Authorization': 'Bearer ' + token }
    })
    .then(res => res.json())
    .then(solicitudes => {
        cuerpoTabla.innerHTML = '';
        solicitudes.forEach(s => {
            cuerpoTabla.innerHTML += `
                <tr>
                    <td>${s.id_solicitud}</td>
                    <td>${s.producto}</td>
                    <td>${s.tipo}</td>
                    <td>${s.motivo}</td>
                    <td>${s.fecha_solicitud}</td>
                    <td>${s.estado}</td>
                    <td><a href="/detalle_solicitud/${s.id_solicitud}">Atender / Detalle</a></td>
                </tr>
            `;
        });
    });
}

// ==========================================================
// INTEGRANTE 5: DETALLE Y RESOLUCIÓN DE SOLICITUD
// ==========================================================
if (window.location.pathname.startsWith('/detalle_solicitud/')) {
    const token = sessionStorage.getItem('token');
    const rol = sessionStorage.getItem('rol');
    const idSolicitud = document.getElementById('spanIdSolicitud').textContent;
    const infoDiv = document.getElementById('infoSolicitud');
    const formResolver = document.getElementById('formResolverSolicitud');
    const selectEstado = document.getElementById('id_estado');
    const grupoSolucion = document.getElementById('grupoSolucion');
    const mensaje = document.getElementById('mensajeResolucion');

    if (!token) {
        window.location.href = '/login';
    }

    // Ocultar formulario si no es Administrador
    if (rol !== 'Administrador') {
        document.getElementById('contenedorFormularioAdmin').innerHTML =
            '<p style="color:red;">Solo los usuarios con rol Administrador pueden resolver solicitudes.</p><a href="/solicitudes">Volver</a>';
    }

    // Cargar datos de la solicitud
    fetch(`/api/solicitudes/${idSolicitud}`, {
        headers: { 'Authorization': 'Bearer ' + token }
    })
    .then(res => res.json())
    .then(s => {
        if (s.error) {
            infoDiv.innerHTML = `<p style="color:red;">${s.error}</p>`;
            return;
        }
        infoDiv.innerHTML = `
            <p><strong>Cliente:</strong> ${s.cliente} (CI: ${s.ci} | Tel: ${s.telefono || 'N/A'})</p>
            <p><strong>Producto:</strong> ${s.producto} | <strong>N° Serie:</strong> ${s.numero_serie}</p>
            <p><strong>Vigencia Garantía:</strong> ${s.fecha_inicio} al ${s.fecha_fin}</p>
            <p><strong>Tipo:</strong> ${s.tipo} | <strong>Fecha Solicitud:</strong> ${s.fecha_solicitud}</p>
            <p><strong>Motivo:</strong> ${s.motivo}</p>
            <p><strong>Estado Actual:</strong> ${s.estado}</p>
            ${s.solucion ? `<p><strong>Resolución Registrada:</strong> ${s.solucion} (${s.observacion}) - ${s.fecha_resolucion}</p>` : ''}
        `;
    });

    // Mostrar campo solución solo cuando el estado sea Aprobada (3)
    selectEstado.addEventListener('change', function() {
        if (this.value === '3') {
            grupoSolucion.style.display = 'block';
        } else {
            grupoSolucion.style.display = 'none';
            document.getElementById('solucion').value = '';
        }
    });
    grupoSolucion.style.display = 'none';

    if (formResolver) {
        formResolver.addEventListener('submit', async function(e) {
            e.preventDefault();
            const id_estado = selectEstado.value;
            const solucion = document.getElementById('solucion').value;
            const observacion = document.getElementById('observacion').value;

            const res = await fetch(`/api/solicitudes/${idSolicitud}/resolver`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': 'Bearer ' + token
                },
                body: JSON.stringify({ id_estado, solucion, observacion })
            });

            const datos = await res.json();
            if (res.ok) {
                mensaje.style.color = 'green';
                mensaje.textContent = datos.mensaje;
                setTimeout(() => location.reload(), 1000);
            } else {
                mensaje.style.color = 'red';
                mensaje.textContent = datos.error;
            }
        });
    }
}

// ==========================================================
// INTEGRANTE 5: REPORTES Y ESTADÍSTICAS
// ==========================================================
if (window.location.pathname === '/reportes') {
    const token = sessionStorage.getItem('token');
    if (!token) {
        window.location.href = '/login';
    }

    async function cargarReporteSolicitudes() {
        const estado = document.getElementById('filtroEstado').value;
        const inicio = document.getElementById('filtroFechaInicio').value;
        const fin = document.getElementById('filtroFechaFin').value;

        const params = new URLSearchParams({ estado, fecha_inicio: inicio, fecha_fin: fin });
        const res = await fetch(`/api/reportes/solicitudes?${params.toString()}`, {
            headers: { 'Authorization': 'Bearer ' + token }
        });
        const data = await res.json();

        // Llenar resumen por estado
        const tbodyResumen = document.getElementById('tablaResumenEstados');
        tbodyResumen.innerHTML = '';
        data.resumen.forEach(item => {
            tbodyResumen.innerHTML += `<tr><td>${item.estado}</td><td>${item.total}</td></tr>`;
        });

        // Llenar detalle de solicitudes filtradas
        const tbodyDetalle = document.getElementById('tablaDetalleReportes');
        tbodyDetalle.innerHTML = '';
        data.solicitudes.forEach(s => {
            tbodyDetalle.innerHTML += `
                <tr>
                    <td>${s.id_solicitud}</td>
                    <td>${s.cliente}</td>
                    <td>${s.producto}</td>
                    <td>${s.tipo}</td>
                    <td>${s.fecha_solicitud}</td>
                    <td>${s.estado}</td>
                    <td>${s.solucion}</td>
                    <td>${s.observacion}</td>
                </tr>
            `;
        });
    }

    async function cargarReporteProductos() {
        const tipo = document.getElementById('filtroTipoReclamo').value;
        const params = new URLSearchParams({ tipo });
        const res = await fetch(`/api/reportes/productos-reclamos?${params.toString()}`, {
            headers: { 'Authorization': 'Bearer ' + token }
        });
        const productos = await res.json();

        const tbodyProd = document.getElementById('tablaProductosReclamos');
        tbodyProd.innerHTML = '';
        productos.forEach(p => {
            tbodyProd.innerHTML += `
                <tr>
                    <td>${p.producto}</td>
                    <td>${p.meses_garantia}</td>
                    <td>${p.total_reclamos}</td>
                    <td>${p.aprobadas}</td>
                    <td>${p.rechazadas}</td>
                </tr>
            `;
        });
    }

    document.getElementById('formFiltrosSolicitudes').addEventListener('submit', function(e) {
        e.preventDefault();
        cargarReporteSolicitudes();
    });

    document.getElementById('formFiltroProductos').addEventListener('submit', function(e) {
        e.preventDefault();
        cargarReporteProductos();
    });

    cargarReporteSolicitudes();
    cargarReporteProductos();
}
