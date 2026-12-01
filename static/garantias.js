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