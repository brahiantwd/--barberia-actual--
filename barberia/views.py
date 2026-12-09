from bson import ObjectId
from bson.errors import InvalidId
from django.utils import timezone
from .conexion import clientes as coleccion_clientes
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login as auth_login
from django.contrib import messages 
from .models import Cliente, Servicio
from .conexion import barberos as coleccion_barberos
from .conexion import usuarios as coleccion_usuarios
from django.contrib.auth.hashers import make_password, check_password
from datetime import datetime, timezone as dt_timezone
from pymongo.errors import DuplicateKeyError
from pymongo import ReturnDocument
from .conexion import db
from datetime import date, timedelta

def inicio(request):
    return render(request, 'barberia/inicio.html')

def servicios(request):
    return render(request, 'barberia/servicios.html')

def base(request):
    return render(request, 'barberia/base.html')

def clientes(request):
    if request.method == 'POST':

        nombre_completo = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip().lower()
        telefono = request.POST.get('telefono', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        acepta_terminos = request.POST.get('terms')

        if not all([nombre_completo, email, telefono, password, confirm_password]):
            messages.error(request, "Todos los campos son obligatorios.")
            return redirect('clientes')

        if not acepta_terminos:
            messages.error(request, "Debes aceptar los términos y condiciones.")
            return redirect('clientes')

        if password != confirm_password:
            messages.error(request, "Las contraseñas no coinciden.")
            return redirect('clientes')

        if len(password) < 8:
            messages.error(request, "La contraseña debe tener al menos 8 caracteres.")
            return redirect('clientes')

        if coleccion_clientes.find_one({'correo': email}):
            messages.error(request, "Este correo ya está registrado.")
            return redirect('clientes')

        if coleccion_usuarios.find_one({'email': email}):
            messages.error(request, "Este correo ya está registrado.")
            return redirect('clientes')

        partes_nombre = nombre_completo.split(maxsplit=1)
        nombre = partes_nombre[0]
        apellido = partes_nombre[1] if len(partes_nombre) > 1 else ''

        if not apellido:
                    messages.error(request, "Debes ingresar tu nombre y apellido.")
                    return redirect('clientes')

        try:
            contador = db.contadores.find_one_and_update(
                {'_id': 'clientes'},
                {'$inc': {'secuencia': 1}},
                upsert=True,
                return_document=ReturnDocument.AFTER
            )

            nuevo_cliente = {
                'idCliente': contador['secuencia'],
                'nombre': nombre,
                'apellido': apellido,
                'correo': email,
                'telefono': telefono,
                'fechaRegistro': timezone.now()
            }

            resultado_cliente = coleccion_clientes.insert_one(nuevo_cliente)

            nuevo_usuario = {
                'email': email,
                'password': make_password(password),
                'rol': 'cliente',
                'activo': True,
                'cliente_id': resultado_cliente.inserted_id,
                'fecha_registro': timezone.now()
            }

            coleccion_usuarios.insert_one(nuevo_usuario)

            messages.success(
                request,
                "¡Tu cuenta fue creada correctamente! Ya puedes iniciar sesión."
            )

            return redirect('login')

        except DuplicateKeyError:

            if 'resultado_cliente' in locals():
                coleccion_clientes.delete_one(
                    {'_id': resultado_cliente.inserted_id}
                )

        messages.error(request, "Este correo ya está registrado.")

        return redirect('clientes')

    return render(request, 'barberia/clientes.html')


def editar_cliente(request, id):
    try:
        cliente_id = ObjectId(id)
    except (InvalidId, TypeError):
        messages.error(request, "El identificador del cliente no es válido.")
        return redirect('clientes')

    cliente = coleccion_clientes.find_one({'_id': cliente_id})

    if not cliente:
        messages.error(request, "No se encontró el cliente.")
        return redirect('clientes')

    if request.method == 'POST':
        nombre = (request.POST.get('nombre') or request.POST.get('username') or '').strip()
        apellido = request.POST.get('apellido', '').strip()
        email = (request.POST.get('email') or request.POST.get('correo') or '').strip().lower()
        telefono = request.POST.get('telefono', '').strip()

        if not all([nombre, apellido, email, telefono]):
            messages.error(request, "Todos los campos son obligatorios.")
            return redirect('editar_cliente', id=id)

        # Comprobar si el correo ya pertenece a otro cliente
        correo_existente = coleccion_clientes.find_one({
            'correo': email,
            '_id': {'$ne': cliente_id}
        })

        # Comprobar si el correo ya pertenece a otro usuario
        usuario_existente = coleccion_usuarios.find_one({
            'email': email,
            'cliente_id': {'$ne': cliente_id}
        })

        if correo_existente or usuario_existente:
            messages.error(request, "Este correo ya está registrado.")
            return redirect('editar_cliente', id=id)

        try:
            # Actualizar información del cliente
            coleccion_clientes.update_one(
                {'_id': cliente_id},
                {
                    '$set': {
                        'nombre': nombre,
                        'apellido': apellido,
                        'correo': email,
                        'telefono': telefono
                    }
                }
            )

            # Actualizar el correo de su cuenta de usuario
            usuario = coleccion_usuarios.find_one({
                'cliente_id': cliente_id
            })

            if usuario:
                coleccion_usuarios.update_one(
                    {'cliente_id': cliente_id},
                    {
                        '$set': {
                            'email': email
                        }
                    }
                )

            messages.success(request, "Cliente actualizado correctamente.")
            return redirect('clientes')

        except Exception as e:
            messages.error(request, f"Error al actualizar el cliente: {e}")
            return redirect('editar_cliente', id=id)

    return render(
        request,
        'barberia/editar_cliente.html',
        {'cliente': cliente}
    )




def eliminar_cliente(request, id):
    if request.method != 'POST':
        return redirect('clientes')

    try:
        cliente_id = ObjectId(id)
    except (InvalidId, TypeError):
        messages.error(request, "El identificador del cliente no es válido.")
        return redirect('clientes')

    try:
        cliente = coleccion_clientes.find_one({'_id': cliente_id})

        if not cliente:
            messages.error(request, "No se encontró el cliente.")
            return redirect('clientes')

        # Eliminar la cuenta asociada al cliente
        coleccion_usuarios.delete_many({
            'cliente_id': cliente_id
        })

        # Eliminar el documento del cliente
        resultado = coleccion_clientes.delete_one({
            '_id': cliente_id
        })

        if resultado.deleted_count > 0:
            messages.success(request, "Cliente y cuenta asociada eliminados correctamente.")
        else:
            messages.error(request, "No se pudo eliminar el cliente.")

    except Exception as e:
        messages.error(request, f"Error al eliminar el cliente: {e}")

    return redirect('clientes')




def iniciar_sesion(request):
    if request.method == 'POST':
        correo = request.POST.get('username', '').strip().lower()
        password = request.POST.get('password', '')
        recordar = request.POST.get('remember')
        usuario = coleccion_usuarios.find_one({'email': correo})

        if not usuario or not check_password(
            password,
            usuario.get('password', '')
        ):
            messages.error(request, "Correo o contraseña incorrectos.")
            return redirect('login')

        if not usuario.get('activo', False):
            messages.error(request, "Esta cuenta se encuentra desactivada.")
            return redirect('login')

        rol = usuario.get('rol')

        if rol not in ['cliente', 'barbero']:
            messages.error(
                request,
                "Este tipo de cuenta debe ingresar por el panel administrativo."
            )
            return redirect('login')

        request.session.cycle_key()
        request.session['usuario_email'] = correo
        request.session['usuario_rol'] = rol

        if usuario.get('cliente_id'):
            request.session['cliente_id'] = str(usuario['cliente_id'])

        if recordar:
            request.session.set_expiry(60 * 60 * 24 * 14)
        else:
            request.session.set_expiry(0)

        messages.success(request, "¡Inicio de sesión exitoso!")

        return redirect('inicio')

    return render(request, 'barberia/login.html')


def administrar_servicios(request):
    if request.method == 'POST':
        nombre_form = request.POST.get('nombre', '').strip()
        descripcion_form = request.POST.get('descripcion', '').strip()
        fecha_form = request.POST.get('fecha')
        barbero_form = request.POST.get('barbero')
        duracion_form = request.POST.get('duracion', '').strip()

        # Precios definidos para cada tipo de servicio
        precios = {
            'Mohitaper': 20000,
            'Mohicano': 20000,
            'Mullet': 25000,
            'Cesar': 20000,
            'Burst Fade': 20000,
            'Low/Mid Fade': 25000,
            'Taper Fade': 20000,
            'Personalizado': 30000
        }

        if not all([
            nombre_form,
            descripcion_form,
            fecha_form,
            barbero_form,
            duracion_form
        ]):
            messages.error(request, "Todos los campos son obligatorios.")
            return redirect('administrar_servicios')

        try:
            if descripcion_form not in precios:
                raise ValueError("El servicio seleccionado no es válido.")

            duracion = int(duracion_form)

            if duracion <= 0:
                raise ValueError("La duración debe ser mayor que cero.")

            fecha = datetime.strptime(fecha_form, '%Y-%m-%d')

            contador = db.contadores.find_one_and_update(
                {'_id': 'servicios'},
                {'$inc': {'secuencia': 1}},
                upsert=True,
                return_document=ReturnDocument.AFTER
            )

            nuevo_servicio = {
                'idServicio': contador['secuencia'],
                'nombre': nombre_form,
                'descripcion': descripcion_form,
                'precio': precios[descripcion_form],
                'duracion': duracion,
                'fecha': fecha,
                'barbero': barbero_form
            }

            db.servicios.insert_one(nuevo_servicio)

            messages.success(
                request,
                "¡Servicio registrado correctamente!"
            )

        except Exception as e:
            messages.error(
                request,
                f"Error al registrar el servicio: {e}"
            )

        return redirect('administrar_servicios')

    todos_los_servicios = list(
        db.servicios.find({}).sort('idServicio', 1)
    )

    try:
        lista_barberos = list(coleccion_barberos.find({}))
    except Exception:
        lista_barberos = []

    return render(
        request,
        'barberia/administrar_servicios.html',
        {
            'servicios': todos_los_servicios,
            'barberos': lista_barberos
        }
    )



def editar_servicio(request, id):
    servicio = db.servicios.find_one({'idServicio': id})

    if not servicio:
        messages.error(request, "El servicio no existe.")
        return redirect('administrar_servicios')

    if request.method == 'POST':
        try:
            nombre = request.POST.get('nombre', '').strip()
            descripcion = request.POST.get('descripcion', '').strip()
            precio = int(request.POST.get('precio'))
            duracion = int(request.POST.get('duracion'))

            if not nombre or not descripcion:
                messages.error(request, "Todos los campos son obligatorios.")
                return redirect('editar_servicio', id=id)

            if precio < 0 or duracion < 1:
                messages.error(request, "El precio o la duración no son válidos.")
                return redirect('editar_servicio', id=id)

            db.servicios.update_one(
                {'idServicio': id},
                {
                    '$set': {
                        'nombre': nombre,
                        'descripcion': descripcion,
                        'precio': precio,
                        'duracion': duracion
                    }
                }
            )

            messages.success(
                request,
                "¡Servicio actualizado correctamente!"
            )
            return redirect('administrar_servicios')

        except (ValueError, TypeError):
            messages.error(request, "Verifica el precio y la duración.")
            return redirect('editar_servicio', id=id)

        except Exception as e:
            messages.error(
                request,
                f"Error al actualizar el servicio: {e}"
            )
            return redirect('editar_servicio', id=id)

    return render(
        request,
        'barberia/editar_servicio.html',
        {'servicio': servicio}
    )


def eliminar_servicio(request, id):
    if request.method == 'POST':
        resultado = db.servicios.delete_one(
            {'idServicio': id}
        )

        if resultado.deleted_count > 0:
            messages.success(
                request,
                "Servicio eliminado de la base de datos."
            )
        else:
            messages.error(
                request,
                "No se encontró el servicio que deseas eliminar."
            )

    return redirect('administrar_servicios')



def barberos(request):
    try:
        lista = list(coleccion_barberos.find({"disponible": True}))
    except Exception:
        lista = []

    total_disponibles = len(lista)

    return render(
        request,
        'barberia/barberos.html',
        {
            'barberos': lista,
            'total_disponibles': total_disponibles
        }
    )


def contactos(request):
    return render(request, 'barberia/contactos.html')

from django.shortcuts import render
from datetime import date, timedelta


from datetime import date, timedelta

def reservas(request):

    hoy = date.today()

    # Calcular el inicio y final de la semana
    lunes = hoy - timedelta(days=hoy.weekday())
    domingo = lunes + timedelta(days=6)

    nombres_dias = [
        ('lunes', 'Lunes'),
        ('martes', 'Martes'),
        ('miercoles', 'Miércoles'),
        ('jueves', 'Jueves'),
        ('viernes', 'Viernes'),
        ('sabado', 'Sábado'),
        ('domingo', 'Domingo')
    ]

    dias_semana = []

    for i, (identificador, nombre) in enumerate(nombres_dias):

        fecha = lunes + timedelta(days=i)

        dias_semana.append({
            'id': identificador,
            'nombre': nombre,
            'fecha': fecha,
            'reservas': []
        })

    return render(request, 'barberia/reservas.html', {
        'dias_semana': dias_semana,
        'lunes': lunes,
        'domingo': domingo
    })
