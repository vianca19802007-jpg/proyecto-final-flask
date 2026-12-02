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

if (window.location.pathname === '/solicitudes') {
    const token = sessionStorage.getItem('token');
    const cuerpoTabla = document.getElementById('cuerpoTabla');

    fetch('/api/solicitudes', {
        headers: { 'Authorization': 'Bearer ' + token }
    })
    .then(res => res.json())
    .then(solicitudes => {
        solicitudes.forEach(s => {
            cuerpoTabla.innerHTML += `
                <tr>
                    <td>${s.id_solicitud}</td>
                    <td>${s.producto}</td>
                    <td>${s.tipo}</td>
                    <td>${s.motivo}</td>
                    <td>${s.fecha_solicitud}</td>
                    <td>${s.estado}</td>
                </tr>
            `;
        });
    });
}