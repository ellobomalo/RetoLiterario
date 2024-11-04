import json  # Para manejar JSON
from kivy.app import App
from kivy.lang import Builder
from kivy.animation import Animation
from kivy.clock import Clock  # Importar Clock para manejar el retardo
from kivy.uix.popup import Popup
from kivy.uix.label icdmport Label
from random import shuffle, sample
from kivy.uix.screenmanager import ScreenManager, Screen
print("Probando si este cambio se refleja.")


from pito
class RetoLiterario(App):
    def build(self):
        Builder.load_file('retoliterario.kv')

        # Cargar preguntas desde el archivo JSON
        with open('libros.json', 'r', encoding='utf-8') as f:
            self.libros = json.load(f)

        # Generar preguntas a partir de los libros
        self.preguntas = self.generar_preguntas(self.libros)

        return self.root

    def generar_preguntas(self, libros):
        preguntas = []
        for libro in libros:
            autor_correcto = libro['autor']
            otros_autores = [l['autor']
                             for l in libros if l['autor'] != autor_correcto]
            # 2 autores incorrectos + 1 correcto
            opciones = sample(otros_autores, 2) + [autor_correcto]
            shuffle(opciones)  # Mezclar las opciones

            pregunta = {
                "pregunta": f"¿Quién es el autor de: {libro['titulo']}?",
                "opciones": opciones,
                "correcta": autor_correcto
            }
            preguntas.append(pregunta)
        return preguntas

def cargar_pregunta(self):
    if self.preguntas:  # Si aún hay preguntas
        pregunta_actual = self.preguntas[0]
        # Asignar el texto con salto de línea y negrita
        self.root.ids.pregunta_label.text = f"¿Quién es el autor de:\n{pregunta_actual['pregunta'].split(': ')[1]}?"
        opciones = pregunta_actual["opciones"]
        shuffle(opciones)
        # Actualizamos los textos de los botones
        self.root.ids.btn_opcion_1.text = opciones[0]
        self.root.ids.btn_opcion_2.text = opciones[1]
        self.root.ids.btn_opcion_3.text = opciones[2]
        # Reiniciar los botones a su color y tamaño iniciales
        for btn_id in ['btn_opcion_1', 'btn_opcion_2', 'btn_opcion_3']:
            boton = self.root.ids[btn_id]
            boton.background_color = (1, 1, 1, 1)  # Color blanco por defecto
            boton.size = (boton.width, boton.height)  # Restablece el tamaño original
        self.respuesta_correcta = pregunta_actual["correcta"]
    else:
        self.mostrar_juego_terminado()



    def cambiar_a_juego(self):
        # Cambiar a la pantalla del juego
        self.root.current = 'juego'
        self.cargar_pregunta()

    def verificar_respuesta(self, button):
        if button.text == self.respuesta_correcta:
            self.mostrar_mensaje_correcto(button)
        else:
            self.mostrar_mensaje_erroneo(button)

    def mostrar_mensaje_correcto(self, button):
        anim = Animation(size=(button.width * 1.2, button.height * 1.2), duration=0.2) + \
            Animation(size=(button.width, button.height), duration=0.2)
        anim.start(button)
        button.background_color = (0, 1, 0, 1)  # Verde
        button.text = 'Correcto ✅'
        Clock.schedule_once(self.siguiente_reto, 2)

    def mostrar_mensaje_erroneo(self, button):
        button.background_color = (1, 0, 0, 1)  # Rojo
        button.text = 'Incorrecto ❌'
        # Resaltar la opción correcta en verde
        for btn_id in ['btn_opcion_1', 'btn_opcion_2', 'btn_opcion_3']:
            boton = self.root.ids[btn_id]
            if boton.text == self.respuesta_correcta:
                boton.background_color = (0, 1, 0, 1)  # Verde
                boton.text = f'{self.respuesta_correcta} ✅'
        Clock.schedule_once(self.siguiente_reto, 2)

    def siguiente_reto(self, dt):
        if self.preguntas:
            self.preguntas.pop(0)
            if self.preguntas:
                self.cargar_pregunta()
            else:
                self.mostrar_juego_terminado()

    def mostrar_juego_terminado(self):
        popup = Popup(title='Juego Terminado',
                      content=Label(
                          text='¡Felicidades, has terminado el juego!'),
                      size_hint=(None, None), size=(300, 200))
        popup.open()

    def mostrar_puntaje(self):
        # Aquí se implementará la lógica para mostrar el puntaje
        print("Mostrando el puntaje actual.")

    def continuar_juego(self):
        # Aquí se puede agregar la lógica para continuar al siguiente nivel o conjunto de preguntas
        print("Continuando al siguiente nivel.")

    def salir_app(self):
        App.get_running_app().stop()


if __name__ == '__main__':
    RetoLiterario().run()
