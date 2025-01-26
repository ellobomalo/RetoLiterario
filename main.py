from kivy.app import App
from kivy.lang import Builder
from kivy.core.audio import SoundLoader
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.uix.popup import Popup
from kivy.uix.label import Label
from random import shuffle, sample
# Importar SlideTransition
from kivy.uix.screenmanager import ScreenManager, Screen, SlideTransition
import json
from kivy.resources import resource_find
from kivy.utils import platform
from kivy.storage.jsonstore import JsonStore
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from threading import Thread
from kivy.core.window import Window

# Registrar SlideTransition en el contexto de Kivy
Builder.load_string('''
#:import SlideTransition kivy.uix.screenmanager.SlideTransition
''')

# Definimos la ruta del archivo progreso.json según la plataforma
if platform == 'android':
    from android.storage import app_storage_path
    ruta_progreso = f"{app_storage_path()}/progreso.json"
    store = JsonStore(ruta_progreso)
else:
    ruta_progreso = 'progreso.json'
    store = JsonStore(ruta_progreso)


class RetoLiterario(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.juego_reiniciado = False
        self.preguntas = {}
        self.puntaje = {}
        self.errores = {}
        self.tomos = {}
        self.indice_pregunta = {}
        self.continuar = {}
        self.nombre_coleccion = ""
        self.puntaje_total = 0
        self.total_preguntas = {}
        self.root = None

    def cargar_sonido(self, nombre_archivo):
        ruta = resource_find(f'sounds/{nombre_archivo}')
        if ruta:
            sonido = SoundLoader.load(ruta)
            if sonido:
                sonido.bind(on_load=self.reproducir_sonido)
            return sonido
        print(f"Error: No se pudo cargar el sonido {nombre_archivo}.")
        return None

    def reproducir_sonido(self, sonido):
        if sonido:
            sonido.play()

    def cargar_sonidos_en_fondo(self):
        """Carga los sonidos en segundo plano."""
        def cargar():
            self.sonido_puntaje = self.cargar_sonido('aplausos.wav')
            self.sonido_correcto = self.cargar_sonido('bonus.wav')
            self.sonido_incorrecto = self.cargar_sonido('pedo.wav')
            self.sonido_ultimo_tomo = self.cargar_sonido('miraquetecomo.wav')
            print("Sonidos cargados correctamente.")

        hilo = Thread(target=cargar)
        hilo.start()

    def build(self):
        self.root = Builder.load_file('retoliterario.kv')
        print("Ya cargue la interfaz")
        # Cargar sonidos en segundo plano
        self.cargar_sonidos_en_fondo()
        print("Cargando sonidos en segundo plano...")
        # Cambiar a la pantalla de inicio después de una breve pausa
        Clock.schedule_once(self.cambiar_a_pantalla_inicio, 0.1)
        return self.root

    def on_touch_down(self, touch):
        if self.root.current == 'juego':
            if (touch.dx > 40):
                self.root.transition.direction = 'right'
                self.cambiar_a_pantalla_inicio()
            elif (touch.dx < -40):
                self.root.transition.direction = 'left'
                self.root.current = 'juego'
                self.cargar_pregunta()
        return super().on_touch_down(touch)

    def guardar_progreso(self):
        clave_progreso = f'progreso_{self.nombre_coleccion}'
        store.put(
            clave_progreso,
            puntaje=self.puntaje[self.nombre_coleccion],
            errores=self.errores[self.nombre_coleccion],
            indice_pregunta=self.indice_pregunta[self.nombre_coleccion],
            continuar=self.continuar[self.nombre_coleccion],
            # Guardar la cantidad de tomos restantes
            tomos=self.tomos[self.nombre_coleccion],
            total_preguntas=self.total_preguntas[self.nombre_coleccion]
        )
        self.actualizar_puntaje_total()
        self.actualizar_progreso()  # Actualizar el progreso en la pantalla de juego

    def seleccionar_json(self, nombre_json):
        """
        Actualiza la colección JSON seleccionada por el usuario y gestiona el progreso.
        Si existe progreso guardado para la colección, se carga automáticamente.
        """
        # Actualiza los atributos relacionados con la colección
        self.nombre_json = nombre_json
        self.nombre_coleccion = nombre_json.replace(".json", "")

        if self.nombre_coleccion not in self.preguntas:
            self.preguntas[self.nombre_coleccion] = []
            self.puntaje[self.nombre_coleccion] = 0
            self.errores[self.nombre_coleccion] = 0
            self.tomos[self.nombre_coleccion] = 5
            self.indice_pregunta[self.nombre_coleccion] = 0
            self.continuar[self.nombre_coleccion] = 0
            self.total_preguntas[self.nombre_coleccion] = 0

        # Genera la clave específica para la colección
        clave_progreso = f'progreso_{self.nombre_coleccion}'

        # Verifica si existe progreso guardado para la colección seleccionada
        if store.exists(clave_progreso):
            progreso = store.get(clave_progreso)
            self.puntaje[self.nombre_coleccion] = progreso.get('puntaje', 0)
            self.errores[self.nombre_coleccion] = progreso.get('errores', 0)
            self.indice_pregunta[self.nombre_coleccion] = progreso.get(
                'indice_pregunta', 0)
            self.continuar[self.nombre_coleccion] = progreso.get(
                'continuar', 0)
            self.total_preguntas[self.nombre_coleccion] = progreso.get(
                'total_preguntas', 0)
            # Asegurarse de cargar los tomos
            self.tomos[self.nombre_coleccion] = progreso.get('tomos', 5)
            self.actualizar_tomos_visuales()  # Actualizar la interfaz visual de los tomos
        else:
            # Si no hay progreso guardado, inicializa los valores
            self.inicializar_progreso()
            self.total_preguntas[self.nombre_coleccion] = len(
                self.preguntas[self.nombre_coleccion])
            print("No se encontró progreso guardado. Inicializando desde cero.")

        # Carga las preguntas desde el archivo JSON
        self.cargar_libros()

        # Verifica si la colección ya fue completada
        if self.continuar[self.nombre_coleccion] >= self.total_preguntas[self.nombre_coleccion]:
            print(
                f"La colección {self.nombre_coleccion} ya ha sido completada.")
            self.mostrar_mensaje(
                "Colección completada", f"La colección {self.nombre_coleccion} ya ha sido completada.")
            self.cambiar_a_pantalla_inicio()  # Redirigir a la pantalla de inicio
            self.actualizar_puntaje_total()  # Asegurarse de actualizar el puntaje total
            self.verificar_victoria()  # Verificar si todas las colecciones están completadas
            return

        # Actualiza la interfaz del juego y muestra la pregunta correspondiente
        self.actualizar_progreso()
        self.root.current = 'juego'
        self.cargar_pregunta()

    def actualizar_tomos_visuales(self):
        if not self.nombre_coleccion:
            return
        total_tomos = 5  # Número total de tomos
        # Número de tomos visibles
        tomos_visibles = self.tomos[self.nombre_coleccion]

        # Mostrar u ocultar los tomos según el número de tomos visibles
        print(f"Total de tomos: {total_tomos}")
        print(f"Tomos visibles: {tomos_visibles}")

        for i in range(1, total_tomos + 1):
            tomo = self.root.ids.get(f'tomo_{i}')
            if tomo:
                tomo.opacity = 1 if i <= tomos_visibles else 0
                print(f"Tomo {i} - Opacidad: {tomo.opacity}")

        # Calcular el espacio restante para los espaciadores
        espacio_total = (total_tomos - tomos_visibles) * \
            2  # Ajusta según el espaciado
        print(f"Espacio total para espaciadores: {espacio_total}")

        espaciador_izquierdo = espacio_total / 2
        espaciador_derecho = espacio_total / 2

        print(f"Espaciador izquierdo: {espaciador_izquierdo}")
        print(f"Espaciador derecho: {espaciador_derecho}")

        # Ajustar el tamaño de los espaciadores
        self.root.ids.espaciador_izquierdo.width = espaciador_izquierdo
        self.root.ids.espaciador_derecho.width = espaciador_derecho

    def siguiente_reto(self, dt=None):
        """Avanza a la siguiente pregunta o verifica si se ha completado la colección."""
        if self.indice_pregunta[self.nombre_coleccion] < len(self.preguntas[self.nombre_coleccion]):
            # Cargar la siguiente pregunta
            self.cargar_pregunta()
        else:
            # Si no hay más preguntas, verificar victoria o completar colección
            self.reproducir_sonido(self.sonido_puntaje)
            self.guardar_progreso()
            if not self.verificar_victoria():
                self.mostrar_mensaje_coleccion_completada()

    def cargar_libros(self):
        try:
            with open(self.nombre_json, 'r', encoding='utf-8') as f:
                self.libros = json.load(f)
                self.preguntas[self.nombre_coleccion] = self.generar_preguntas(
                    self.libros)
                self.total_preguntas[self.nombre_coleccion] = len(
                    self.preguntas[self.nombre_coleccion])
                self.actualizar_progreso()
            self.cargar_pregunta()
        except FileNotFoundError:
            print(f"El archivo {self.nombre_json} no fue encontrado.")
        except json.JSONDecodeError:
            print(f"El archivo {self.nombre_json} no contiene un JSON válido.")
        except Exception as e:
            print(f"Error al cargar los libros: {e}")

    def actualizar_progreso(self):
        if not self.nombre_coleccion:
            return
        if not hasattr(self, 'total_preguntas') or self.total_preguntas[self.nombre_coleccion] == 0:
            self.total_preguntas[self.nombre_coleccion] = len(
                self.preguntas[self.nombre_coleccion]) if self.preguntas[self.nombre_coleccion] else 0
        self.root.ids.nombre_json.text = f'{self.nombre_coleccion} ({self.continuar[self.nombre_coleccion]}/{self.total_preguntas[self.nombre_coleccion]})'

    def generar_preguntas(self, libros):
        preguntas = []
        for libro in libros:
            autor_correcto = libro['autor']
            otros_autores = [l['autor']
                             for l in libros if l['autor'] != autor_correcto]

            # Seleccionar dos autores incorrectos y mezclarlos con el correcto
            opciones = sample(otros_autores, 2) + [autor_correcto]
            shuffle(opciones)

            pregunta = {
                "pregunta": f"¿Quién es el autor de:\n{libro['titulo']}?",
                "opciones": opciones,
                "correcta": autor_correcto
            }
            preguntas.append(pregunta)
        return preguntas

    def cargar_pregunta(self):
        if self.indice_pregunta[self.nombre_coleccion] < len(self.preguntas[self.nombre_coleccion]):
            pregunta_actual = self.preguntas[self.nombre_coleccion][self.indice_pregunta[self.nombre_coleccion]]
            self.root.ids.pregunta_label.text = pregunta_actual["pregunta"]

            opciones = pregunta_actual["opciones"]
            shuffle(opciones)

            self.root.ids.btn_opcion_1.text = opciones[0]
            self.root.ids.btn_opcion_2.text = opciones[1]
            self.root.ids.btn_opcion_3.text = opciones[2]

            # Reiniciar los botones a su estado inicial y habilitarlos
            for btn_id in ['btn_opcion_1', 'btn_opcion_2', 'btn_opcion_3']:
                boton = self.root.ids[btn_id]
                boton.background_color = (1, 1, 1, 1)
                boton.disabled = False
            self.respuesta_correcta = pregunta_actual["correcta"]
        else:
            if not self.verificar_victoria():
                self.mostrar_mensaje_coleccion_completada()

    def mostrar_mensaje_correcto(self, button):
        anim = Animation(size=(button.width * 1.2, button.height * 1.2), duration=0.2) + \
            Animation(size=(button.width, button.height), duration=0.2)
        anim.start(button)

        # Cambiar el color del botón a verde y mostrar un mensaje
        button.background_color = (0, 1, 0, 1)  # Color verde
        button.text = 'Correcto ✅'

        # Animación de abrir y cerrar el libro
        self.animar_libro()

        Clock.schedule_once(self.siguiente_reto, 2)

    def animar_libro(self):
        libro = self.root.ids.libro_abierto
        anim_abrir = Animation(opacity=0, duration=0.5)
        anim_cerrar = Animation(opacity=1, duration=0.5)
        anim_abrir.bind(on_complete=lambda *args: anim_cerrar.start(libro))
        anim_abrir.start(libro)

    def mostrar_mensaje_erroneo(self, button):
        # Cambiar el color del botón a rojo y mostrar un mensaje de incorrecto
        button.background_color = (1, 0, 0, 1)  # Rojo
        button.text = 'Incorrecto ❌'

        # Resaltar la respuesta correcta
        for btn_id in ['btn_opcion_1', 'btn_opcion_2', 'btn_opcion_3']:
            boton = self.root.ids[btn_id]
            if boton.text == self.respuesta_correcta:
                boton.background_color = (0, 1, 0, 1)  # Verde
                boton.text = f'{self.respuesta_correcta} ✅'

        Clock.schedule_once(self.siguiente_reto, 2)

    def cargar_progreso(self):
        clave_progreso = f'progreso_{self.nombre_coleccion}'
        if store.exists(clave_progreso):
            progreso = store.get(clave_progreso)
            self.puntaje[self.nombre_coleccion] = progreso.get('puntaje', 0)
            self.errores[self.nombre_coleccion] = progreso.get('errores', 0)
            self.indice_pregunta[self.nombre_coleccion] = progreso.get(
                'indice_pregunta', 0)
            self.continuar[self.nombre_coleccion] = progreso.get(
                'continuar', 0)
            # Cargar la cantidad de tomos restantes
            self.tomos[self.nombre_coleccion] = progreso.get('tomos', 5)
            self.total_preguntas[self.nombre_coleccion] = progreso.get(
                'total_preguntas', 0)
            self.actualizar_tomos_visuales()  # Actualizar la interfaz visual de los tomos
        else:
            self.inicializar_progreso()
            self.actualizar_puntaje_total()

    def inicializar_progreso(self):
        self.puntaje[self.nombre_coleccion] = 0
        self.errores[self.nombre_coleccion] = 0
        self.indice_pregunta[self.nombre_coleccion] = 0
        self.continuar[self.nombre_coleccion] = 0

    def actualizar_puntaje_total(self):
        self.puntaje_total = sum(
            store.get(clave).get('puntaje', 0) for clave in store.keys()
        )
        self.errores_totales = sum(
            store.get(clave).get('errores', 0) for clave in store.keys()
        )

    def verificar_respuesta(self, button):
        # Deshabilitar los botones de respuesta para evitar múltiples clics
        for btn_id in ['btn_opcion_1', 'btn_opcion_2', 'btn_opcion_3']:
            self.root.ids[btn_id].disabled = True

        if self.continuar[self.nombre_coleccion] >= self.total_preguntas[self.nombre_coleccion]:
            return

        if button.text == self.respuesta_correcta:
            self.reproducir_sonido(self.sonido_correcto)
            self.puntaje[self.nombre_coleccion] += 1
            self.continuar[self.nombre_coleccion] += 1
            self.indice_pregunta[self.nombre_coleccion] += 1
            self.guardar_progreso()
            self.mostrar_mensaje_correcto(button)
            if self.verificar_victoria():
                self.mostrar_popup_victoria()
            else:
                Clock.schedule_once(self.siguiente_reto, 2)
        else:
            self.reproducir_sonido(self.sonido_incorrecto)
            self.errores[self.nombre_coleccion] += 1
            if self.errores[self.nombre_coleccion] >= 5:
                self.errores[self.nombre_coleccion] = 0
                self.tomos[self.nombre_coleccion] -= 1
                self.actualizar_tomos_visuales()
                if self.tomos[self.nombre_coleccion] == 1:
                    self.mostrar_mensaje_ultimo_tomo()
                if self.tomos[self.nombre_coleccion] == 0:
                    if self.continuar[self.nombre_coleccion] < self.total_preguntas[self.nombre_coleccion]:
                        self.mostrar_popup_juego_perdido()
                    return
            self.mostrar_mensaje_erroneo(button)
            self.guardar_progreso()
            Clock.schedule_once(lambda dt: self.cargar_pregunta(), 2)

    def verificar_victoria(self):
        """Verifica si todas las colecciones están completadas."""
        print("Verificando progreso de todas las colecciones...")
        todas_completadas = True
        puntaje_total = 0  # Inicializar puntaje total
        errores_totales = 0  # Inicializar errores totales
        total_preguntas_global = 0  # Inicializar total de preguntas global

        colecciones = ['Literatura_universal', 'Latinoamericana',
                       'Literatura_argentina']  # Lista de colecciones

        for coleccion in colecciones:
            clave_progreso = f'progreso_{coleccion}'
            if store.exists(clave_progreso):
                progreso = store.get(clave_progreso)
                continuar = progreso.get('continuar', 0)
                total_preguntas = progreso.get('total_preguntas', 0)

                puntaje_total += progreso.get('puntaje', 0)
                errores_totales += progreso.get('errores', 0)
                total_preguntas_global += total_preguntas

                if continuar < total_preguntas:
                    todas_completadas = False
                    print(f"La colección {coleccion} no está completada.")
                    break
            else:
                todas_completadas = False
                print(
                    f"No se encontró progreso para la colección {coleccion}.")
                break

        self.puntaje_total = puntaje_total
        self.errores_totales = errores_totales

        if todas_completadas and puntaje_total == total_preguntas_global:
            print("¡Todas las colecciones completadas!")
            self.mostrar_popup_victoria()
            return True
        return False

    def cambiar_a_pantalla_inicio(self, dt=None):
        self.root.current = 'presentacion'
        self.nombre_coleccion = ""
        if self.root.ids.get('nombre_json'):
            self.root.ids.nombre_json.text = ""
        self.actualizar_progreso()

    def mostrar_popup_victoria(self):
        """Muestra el popup de victoria una sola vez."""
        if hasattr(self, 'popup_victoria') and self.popup_victoria is not None:
            self.popup_victoria.dismiss()

        mensaje = (
            "¡Felicidades, has completado todas las colecciones!\n\n"
            f"Puntaje final: {self.puntaje_total}\n"
            f"Errores totales: {self.errores_totales}\n"
        )
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)

        label = Label(text=mensaje, halign='center', valign='middle')
        label.bind(size=label.setter('text_size'))
        layout.add_widget(label)

        boton_reiniciar = Button(
            text='Reiniciar Juego',
            size_hint=(1, 0.2),
            on_release=lambda x: self.reiniciar_juego(self.popup_victoria)
        )
        boton_salir = Button(
            text='Salir',
            size_hint=(1, 0.2),
            on_release=lambda x: App.get_running_app().stop()
        )
        layout.add_widget(boton_reiniciar)
        layout.add_widget(boton_salir)

        self.popup_victoria = Popup(
            title='¡Victoria!',
            content=layout,
            size_hint=(0.8, 0.6),
            auto_dismiss=False
        )
        self.popup_victoria.open()
        self.reproducir_sonido(self.sonido_puntaje)  # Reproducir aplausos

    def mostrar_popup_juego_perdido(self):
        """Muestra el popup de juego perdido con puntaje y errores totales."""
        mensaje = (
            "¡Has perdido el juego!\n\n"
            f"Puntaje obtenido: {self.puntaje_total}\n"
            f"Errores cometidos: {self.errores_totales}\n\n"
            "Te has quedado sin tomos.\n"
            "Puedes reiniciar el juego o salir."
        )
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)

        label = Label(text=mensaje, halign='center', valign='middle')
        label.bind(size=label.setter('text_size'))
        layout.add_widget(label)

        boton_reiniciar = Button(
            text='Reiniciar Juego',
            size_hint=(1, 0.2),
            on_release=lambda x: self.reiniciar_juego(self.popup_juego_perdido)
        )
        boton_salir = Button(
            text='Salir',
            size_hint=(1, 0.2),
            on_release=lambda x: App.get_running_app().stop()
        )
        layout.add_widget(boton_reiniciar)
        layout.add_widget(boton_salir)

        self.popup_juego_perdido = Popup(
            title='Juego Perdido',
            content=layout,
            size_hint=(0.8, 0.6),
            auto_dismiss=False
        )
        self.popup_juego_perdido.open()

    def reiniciar_juego(self, popup):
        """Reinicia el juego, cierra el popup y regresa a la pantalla de presentación."""
        # Cerrar el popup si aún está visible
        if popup and popup.parent:
            popup.dismiss()

        # Limpiar todo el progreso
        for clave in store.keys():
            store.delete(clave)

        self.preguntas.clear()
        self.puntaje.clear()
        self.errores.clear()
        self.tomos.clear()
        self.indice_pregunta.clear()
        self.continuar.clear()
        self.nombre_coleccion = ""
        self.puntaje_total = 0
        self.total_preguntas.clear()

        # Cambiar a la pantalla inicial
        Clock.schedule_once(lambda dt: self.cambiar_a_pantalla_inicio())

        # Actualizar la cantidad de tomos
        self.actualizar_tomos_visuales()

    def mostrar_mensaje(self, titulo, mensaje):
        """Muestra un mensaje simple en un popup."""
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        label = Label(text=mensaje, halign='center', valign='middle')
        label.bind(size=label.setter('text_size'))
        layout.add_widget(label)

        boton_cerrar = Button(
            text='Cerrar', size_hint=(1, 0.2),
            on_release=lambda x: popup.dismiss()
        )
        layout.add_widget(boton_cerrar)

        popup = Popup(
            title=titulo,
            content=layout,
            size_hint=(0.8, 0.6),
            auto_dismiss=False
        )
        popup.open()

    def mostrar_mensaje_coleccion_completada(self):
        mensaje = (
            f"¡Felicidades! Has completado la colección {self.nombre_coleccion}.\n"
            "Puedes seleccionar otra colección para continuar."
        )
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        label = Label(text=mensaje, halign='center', valign='middle')
        label.bind(size=label.setter('text_size'))
        layout.add_widget(label)

        boton_cerrar = Button(
            text='Cerrar', on_release=lambda x: self.cerrar_popup_ir_inicio(popup))
        layout.add_widget(boton_cerrar)

        popup = Popup(title='Colección Completada',
                      content=layout, size_hint=(0.8, 0.6), auto_dismiss=False)
        popup.open()

    def cerrar_popup_ir_inicio(self, popup):
        popup.dismiss()
        self.cambiar_a_pantalla_inicio()

    def cambiar_a_pantalla_inicio(self, dt=None):
        self.root.current = 'presentacion'
        self.nombre_coleccion = ""
        if self.root.ids.get('nombre_json'):
            self.root.ids.nombre_json.text = ""
        self.actualizar_progreso()

    def salir_app(self):
        self.juego_reiniciado = False
        self.limpiar_screen_manager()
        App.get_running_app().stop()

    def limpiar_screen_manager(self):
        self.root.clear_widgets()
        self.root.add_widget(Screen(name='presentacion'))
        self.root.add_widget(Screen(name='juego'))
        Builder.load_file('retoliterario.kv')

    def on_start(self):
        self.root.current = 'presentacion'

    def instrucciones(self):
        instrucciones_texto = (
            "Bienvenido al juego 'Reto Literario'. Aquí están las instrucciones:\n\n"
            "1. Responde las preguntas correctamente para avanzar.\n"
            "2. Todas tus preguntas correctas de las distintas colecciones se acumulan.\n"
            "3. Si cometes 5 errores seguidos, perderás un tomo.\n"
            "4. Si te quedas sin ningún tomo, pierdes la partida y los puntos.\n\n"
            "¡Buena suerte y que empiece el desafío literario!"
        )

        label = Label(
            text=instrucciones_texto,
            color=(1, 1, 1, 1),
            halign='center',
            valign='middle',
            line_height=1.5
        )
        label.bind(size=label.setter('text_size'))

        ancho = 0.9
        alto = 0.6

        boton_cerrar = Button(text='Cerrar', size_hint=(1, 0.2))
        boton_cerrar.bind(on_release=lambda *args: popup.dismiss())

        layout = BoxLayout(orientation='vertical')
        layout.add_widget(label)
        layout.add_widget(boton_cerrar)

        popup = Popup(
            title='Instrucciones',
            title_align='center',
            content=layout,
            size_hint=(ancho, alto),
            background='atlas://data/images/defaulttheme/button',
            separator_color=(0, 0, 0, 1),
        )
        popup.open()

    def mostrar_puntaje(self):
        puntajes, total_errores = self.obtener_puntajes_desempeño()
        print("Puntajes obtenidos:", puntajes)
        print("Total de errores cometidos:", total_errores)

        if not puntajes:
            print("Error: No se obtuvieron puntajes válidos.")
            return

        texto_puntajes = f"{puntajes}\n\nTotal de errores cometidos: {total_errores}"

        label_puntajes = Label(
            text=texto_puntajes,
            color=(1, 1, 1, 1),
            halign='center',
            valign='middle',
            line_height=1.5
        )
        label_puntajes.bind(size=label_puntajes.setter('text_size'))

        ancho = 0.9
        alto = 0.6

        boton_cerrar = Button(text='Cerrar', size_hint=(1, 0.2))
        boton_cerrar.bind(on_release=lambda *args: popup.dismiss())

        layout = BoxLayout(orientation='vertical')
        layout.add_widget(label_puntajes)
        layout.add_widget(boton_cerrar)

        popup = Popup(
            title='Puntaje General',
            title_align='center',
            content=layout,
            size_hint=(ancho, alto),
            background='atlas://data/images/defaulttheme/button',
            separator_color=(0, 0, 0, 1),
        )
        popup.open()

    def obtener_puntajes_desempeño(self):
        try:
            if not store.keys():
                print("No hay datos de progreso guardados.")
                return "No se encontró progreso guardado.", 0

            resultados = []
            puntaje_total = 0
            errores_totales = 0

            for clave in store.keys():
                progreso = store.get(clave)
                coleccion = progreso.get(
                    'coleccion', clave.replace('progreso_', ''))
                puntaje = progreso.get('puntaje', 0)
                errores = progreso.get('errores', 0)

                # Formatear el nombre de la colección para mostrarlo correctamente
                nombre_coleccion = coleccion.replace('_', ' ').title()

                resultados.append(
                    f"{nombre_coleccion}: {puntaje} puntos, {errores} errores"
                )
                puntaje_total += puntaje
                errores_totales += errores

            resultados.append(f"\nPuntaje Total: {puntaje_total}")
            resultados.append(f"Errores Totales: {errores_totales}")

            return "\n".join(resultados), errores_totales
        except Exception as e:
            print(f"Error al obtener puntajes: {e}")
            return "Error al obtener puntajes.", 0

    def mostrar_mensaje_ultimo_tomo(self):
        """Muestra un mensaje cuando queda el último tomo y reproduce un sonido de manera continua."""
        mensaje = (
            "¡Atención! Solo te queda un tomo.\n"
            "Debes responder correctamente para evitar perder el juego."
        )
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        label = Label(text=mensaje, halign='center', valign='middle')
        label.bind(size=label.setter('text_size'))
        layout.add_widget(label)

        boton_cerrar = Button(
            text='Cerrar', size_hint=(1, 0.2),
            on_release=lambda x: self.cerrar_popup_ultimo_tomo(popup)
        )
        layout.add_widget(boton_cerrar)

        popup = Popup(
            title='Último Tomo',
            content=layout,
            size_hint=(0.8, 0.6),
            auto_dismiss=False
        )
        popup.open()

        # Reproducir el sonido de manera continua
        if self.sonido_ultimo_tomo:
            self.sonido_ultimo_tomo.loop = True
            self.sonido_ultimo_tomo.play()

    def cerrar_popup_ultimo_tomo(self, popup):
        """Cierra el popup y detiene el sonido."""
        popup.dismiss()
        if self.sonido_ultimo_tomo:
            self.sonido_ultimo_tomo.stop()


if __name__ == '__main__':
    RetoLiterario().run()
