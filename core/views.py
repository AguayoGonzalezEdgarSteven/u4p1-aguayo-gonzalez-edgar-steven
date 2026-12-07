# render, redirect, get_object_or_404: atajos de Django para mostrar páginas, redirigir y buscar registros
from django.shortcuts import render, redirect, get_object_or_404
# connection: datos de la conexión a la base (los usa la vista inicio)
from django.db import connection
# login_required: decorador que exige sesión iniciada
from django.contrib.auth.decorators import login_required
# login, logout: inician y cierran la sesión de un usuario
from django.contrib.auth import login, logout
# UserCreationForm, AuthenticationForm: formularios listos de registro e inicio de sesión
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
# messages: mensajes que se muestran una sola vez
from django.contrib import messages
# NUEVO · Paginator: la clase de Django que divide una lista larga en páginas
from django.core.paginator import Paginator
# Servicio: el modelo de la tabla de servicios
from .models import Servicio
# ServicioForm: el formulario para crear y editar servicios
from .forms import ServicioForm


# inicio: muestra a qué base de datos está conectado el proyecto
def inicio(request):
    # settings_dict: ENGINE, HOST y demás datos de la conexión activa
    info_bd = connection.settings_dict
    # contexto: el motor y el servidor de la base
    contexto = {'motor': info_bd['ENGINE'], 'host': info_bd['HOST']}
    # render: junta inicio.html con el contexto
    return render(request, 'core/inicio.html', contexto)


# NUEVO · @login_required: si no hay sesión, manda a la página de login
@login_required
# NUEVO · servicios: el listado de servicios, ahora con búsqueda y paginación
def servicios(request):
    # 1) filtra: solo los servicios del usuario con sesión, del más nuevo al más viejo
    lista_servicios = Servicio.objects.filter(propietario=request.user).order_by('-creado_en', '-id')
    # q: el texto del buscador que llega en la URL (?q=...); '' si no se buscó nada
    query = request.GET.get('q', '').strip()
    # si el usuario escribió algo...
    if query:
        # 2) busca: titulo__icontains encuentra el texto en el título sin importar mayúsculas
        lista_servicios = lista_servicios.filter(titulo__icontains=query)
    # 3) pagina al final: Paginator reparte la lista ya filtrada en páginas de 5
    paginator = Paginator(lista_servicios, 5)
    # get_page: la página que pide ?page=; si no existe (por ejemplo 99) entrega la última
    pagina = paginator.get_page(request.GET.get('page'))
    # render: manda la página de servicios y el texto buscado a la plantilla
    return render(request, 'core/servicios.html', {'servicios': pagina, 'query': query})


# @login_required: solo con sesión
@login_required
# crear_servicio: alta de un servicio nuevo
def crear_servicio(request):
    # POST: el usuario envió el formulario
    if request.method == 'POST':
        # reconstruye el formulario con lo que escribió
        form = ServicioForm(request.POST)
        # valida los datos
        if form.is_valid():
            # crea el objeto sin guardarlo todavía
            nuevo = form.save(commit=False)
            # el dueño lo pone la vista, no el formulario
            nuevo.propietario = request.user
            # ahora sí lo guarda en MySQL
            nuevo.save()
            # regresa al listado
            return redirect('servicios')
    # GET: formulario vacío
    else:
        form = ServicioForm()
    # dibuja el formulario (vacío o con errores)
    return render(request, 'core/servicio_form.html', {'form': form, 'titulo_pagina': 'Nuevo servicio'})


# @login_required: solo con sesión
@login_required
# editar_servicio: cambia un servicio que sea tuyo
def editar_servicio(request, pk):
    # el id correcto y que sea tuyo; si no, error 404
    servicio = get_object_or_404(Servicio, pk=pk, propietario=request.user)
    # POST: se enviaron cambios
    if request.method == 'POST':
        # instance: actualiza ese registro
        form = ServicioForm(request.POST, instance=servicio)
        # valida y guarda
        if form.is_valid():
            form.save()
            return redirect('servicios')
    # GET: formulario precargado
    else:
        form = ServicioForm(instance=servicio)
    # usa la misma plantilla de crear
    return render(request, 'core/servicio_form.html', {'form': form, 'titulo_pagina': 'Editar servicio'})


# @login_required: solo con sesión
@login_required
# eliminar_servicio: borra un servicio que sea tuyo
def eliminar_servicio(request, pk):
    # el id correcto y que sea tuyo; si no, error 404
    servicio = get_object_or_404(Servicio, pk=pk, propietario=request.user)
    # solo se borra con el botón de confirmar (POST)
    if request.method == 'POST':
        servicio.delete()
        # mensaje de confirmación
        messages.success(request, f'Se eliminó "{servicio.titulo}".')
        return redirect('servicios')
    # GET: muestra la pantalla de confirmación
    return render(request, 'core/servicio_confirm_delete.html', {'servicio': servicio})


# registro: crea una cuenta nueva e inicia sesión
def registro(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            # crea el usuario con la contraseña cifrada
            usuario_nuevo = form.save()
            # inicia sesión automáticamente
            login(request, usuario_nuevo)
            messages.success(request, f'Cuenta creada. ¡Bienvenido, {usuario_nuevo.username}!')
            return redirect('servicios')
    else:
        form = UserCreationForm()
    return render(request, 'core/registro.html', {'form': form})


# iniciar_sesion: valida usuario y contraseña
def iniciar_sesion(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            messages.success(request, 'Sesión iniciada correctamente.')
            return redirect('servicios')
    else:
        form = AuthenticationForm()
    return render(request, 'core/login.html', {'form': form})


# cerrar_sesion: cierra la sesión y regresa al login
def cerrar_sesion(request):
    logout(request)
    messages.info(request, 'Sesión cerrada correctamente.')
    return redirect('login')