% VOSK-CLI-DICTATION(1) vosk-cli-dictation | Comandos de usuario
% Ronan Davalan
% 2026-09-18

# NOMBRE

vosk-cli-dictation: dictado de voz sin conexión para la línea de comandos, disponible a nivel de sistema.

# SINOPSIS

**vosk-cli-dictation** [**-l** *LANG* | **--lang** *LANG*]

**vosk-cli-dictation** **\--diagnose**

**vosk-cli-dictation** **\--version**

**vosk-cli-dictation** **\--download-model** [*LANG*] [**\--model-size** *small*|*big*]

**vosk-cli-dictation** {**\--status** | **\--toggle** | **\--dictation-on** | **\--dictation-off** | **\--finalize** | **\--cancel** | **\--sleep** | **\--wake** | **\--sleep-toggle** | **\--stop** | **\--info**}

# DESCRIPCIÓN

**vosk-cli-dictation** es una herramienta de dictado de línea de comandos para Linux, impulsada por el motor de reconocimiento de voz offline Vosk. Escucha continuamente a través del micrófono y escribe el texto reconocido directamente en la aplicación que actualmente tiene el foco del teclado (terminal, navegador, editor o cualquier otra ventana), lo que permite que se utilice a nivel de sistema en lugar de dentro de un solo programa.

Todo el reconocimiento de voz se realiza localmente: ni el audio ni el texto transcrito se envían nunca a un servicio remoto.

La función de dictado se inicia y se detiene mediante la voz (una frase de activación y una frase de detención configurables, según el idioma) o a través de subcomandos que se pueden asignar a un atajo de teclado en el escritorio. Además, se puede poner en modo de espera para liberar completamente el micrófono y suspender el reconocimiento cuando no sea necesario, sin tener que cerrar el programa.

Solo una sesión se ejecuta por usuario a la vez. Abre un socket Unix privado en `$XDG_RUNTIME_DIR/vosk-cli-dictation.sock` (modo `0600`); el mismo comando
invocado con una bandera de control (ver CONTROLANDO UNA SESIÓN EN CURSO) se conecta a ese socket en lugar de iniciar una nueva sesión.

El texto se inyecta colocándolo en el portapapeles y simulando un pegado, por lo que se necesitan dos tipos de herramienta: un simulador de pulsaciones y una herramienta de portapapeles.
Bajo Wayland son **wtype** y **wl-clipboard**; si falta **wtype**, la pulsación recurre a **ydotool** (que necesita el demonio `ydotoold` y acceso a `/dev/uinput`), pero **wl-clipboard** sigue siendo necesario. Bajo X11 son **xdotool** y **xclip**. Los paquetes nativos dependen de **wl-clipboard** (el paquete Debian recomienda además **xclip**); una copia de Git debe instalarlos por su cuenta. Sin una herramienta de portapapeles, el texto dictado nunca llega al portapapeles y el pegado reinserta lo último que se copió a mano. Añadir su usuario al grupo `input` solo es necesario para el respaldo de **ydotool**; **wtype** y **xdotool** no lo necesitan. **vosk-cli-dictation \--diagnose**
informa qué herramientas, dispositivo de audio y acceso al portapapeles están disponibles, y luego finaliza.

Las combinaciones de teclas globales a través de `pynput` observan el servidor
X: en Wayland solo alcanzan las ventanas que pasan por XWayland, nunca una
ventana Wayland nativa enfocada. Vincule los subcomandos de control a la
configuración de acceso directo propia de su escritorio para un control que
funcione en todas partes.

# OPCIONES

**-l** *LANG*, **--lang** *LANG*
:   Fuerza el idioma de la interfaz y el reconocimiento de voz para esta sesión
    (`en`, `fr`, `de`, `es` o `zh`), sobrescribiendo la elección recordada y el valor de
    `default_model` del archivo de configuración. *LANG* debe coincidir con el nombre de uno de los
    modelos declarados en `vosk_models` en el archivo de configuración.

**\--version**
:   Muestre la versión y salga.

**\--diagnose**
:   Verifique el entorno (tipo de sesión, backend de inyección, herramientas, modelos,
    entrada de audio, portapapeles, socket de control) y salga. El código de salida es `0`
    cuando todas las verificaciones se aprueban.

**\--download-model** [*LANG*]
:   Descarga el modelo de Vosk para *LANG* (o el idioma actual si se
    omite) en `~/.local/share/vosk-models/`, verificando su suma de
    comprobación, y luego sale. También se ofrece un modelo de forma
    interactiva en el primer inicio cuando no hay ninguno instalado.

**\--model-size** *small*|*big*
:   Con **\--download-model**: el modelo pequeño (por defecto) o el modelo
    completo (de 1,3 a 1,9 GB según el idioma, unas tres veces ese tamaño de
    espacio libre en disco mientras se descomprime).

# CONTROLANDO UNA SESIÓN EN CURSO

Cada una de las siguientes opciones de configuración se conecta al socket de la sesión en ejecución,
realiza la acción, imprime el estado que la sesión anuncia al recibir el comando (`OK DICTÉE`,
`OK ÉCOUTE`, `OK VEILLE`; la acción se aplica justo después y **\--status** da entonces el estado nuevo) o `ERR <reason>`, y finaliza. Están diseñadas para
ser asignadas a atajos de teclado del escritorio.

**\--status**
:   Imprimir el estado actual sin modificarlo. Cuando se elige un refinado, una
    segunda línea da sus contadores.

**\--info**
:   Imprime el estado completo de la sesión en curso en una línea: `OK` seguido
    de un objeto JSON (`state`, `lang`, `lang_source`, `langs`, `model`,
    `models`, `loading`, `last_error`…).

**\--toggle**
:   Alterna entre el modo de dictado (DICTÉE) y el modo de escucha (ÉCOUTE).

**\--dictation-on**, **\--dictation-off**
:   Activar o desactivar el dictado por voz.

**\--finalize**
:   Detenga la dictación y copie el texto acumulado; equivalente a la
    frase de parada.

**\--cancel**
:   Descartar el búfer de la sesión actual sin escribir nada.

**\--sleep**, **\--wake**, **\--sleep-toggle**
:   Entrar, salir o activar/desactivar el modo de suspensión (VEILLE).

**\--stop**
:   Cerrar la sesión en ejecución de forma limpia.

Cuatro peticiones más se escriben directamente en el socket (por ejemplo
`printf 'set-lang en\n' | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/vosk-cli-dictation.sock`). Cambian una
sesión en curso sin reiniciarla:

`set-lang` *fr*|*en*|*de*|*es*|*zh*|*system*
:   Cambia el idioma. El modelo de ese idioma, del tamaño actual si está
    instalado, se carga en segundo plano y reemplaza al actual entre dos
    enunciados.

`set-model` *carpeta*
:   Pasa a una carpeta de modelo instalada, de la lista del campo `models` de
    **\--info**.

`set-refine` *none*|*whisper:TAMAÑO*
:   Cambia el refinado de cada enunciado por Whisper (TAMAÑO: *tiny*, *base*,
    *small*, *medium*, *large-v3-turbo*). El tamaño se carga en segundo plano
    mientras se teclea el texto de Vosk; el primer uso descarga sus pesos. Responde
    `ERR unsupported` cuando `faster-whisper` no está instalado.

`reset-selection`
:   Olvida la elección recordada, refinado incluido, y vuelve a lo que dan
    `config.yaml` o el idioma del sistema. No lleva argumento.

Las cuatro responden enseguida `OK <estado>`, o `ERR bad-argument`, `ERR no-model`,
`ERR busy`. Si la carga falla, se mantiene el modelo actual y `last_error` de
**\--info** da el motivo. La elección se recuerda en `selection.yaml`.

# COMANDOS DE VOZ

La frase de activación y la frase de detención constan de dos palabras cada una, y son configurables por idioma en `language_settings.<lang>.voice_commands`. Se utilizan dos palabras en lugar de una para evitar que una oración común las active accidentalmente. Con la configuración de fábrica:

Inglés
:   Diga **"start dictation"** para comenzar y **"stop dictation"** para terminar y copiar el resultado al portapapeles.

Francés
:   **"active dictée"** / **"stop dictée"**.

Alemán
:   **"diktat starten"** / **"diktat stoppen"**.

Español
:   **"iniciar dictado"** / **"terminar dictado"**.

Chino
:   **"开始 输入"** / **"停止 输入"**. El texto chino se escribe sin espacios entre
    caracteres, con puntuación de ancho completo (`逗号` ，, `句号` 。, `问号` ？).

Una frase disparadora solo se activa cuando la confianza promedio de reconocimiento
de sus palabras supera el umbral `recognition.confidence_threshold` (valor predeterminado
`0.55`, redefinible por idioma). Una frase de parada oída por debajo del umbral se
descarta — ni se ejecuta ni se escribe en el documento — y se muestra una indicación;
repítala o use `--finalize`. Durante el dictado, un segundo reconocedor ligero
restringido a la frase de parada proporciona una parada de alta confianza independiente
de ese umbral (`recognition.restricted_stop_in_dictation`, inactivo de forma predeterminada,
redefinible por idioma). Decir una frase dos veces consecutivas la transcribe
literalmente en lugar de activarla.

Durante el dictado, el texto de un enunciado se escribe cuando su final se ha
mantenido `recognition.endpoint_hold_ms` (valor predeterminado `750`), para que no
se pierda una palabra dicha tras una breve pausa. Una parada por atajo, icono o
subcomando escribe lo ya dicho.

La puntuación y la disposición también se dictan mediante la voz; la lista completa, específica para cada idioma, se define en `language_settings.<lang>.punctuation` en el archivo de configuración, y se imprime por el propio programa al iniciarse.

# MODOS DE ACTIVACIÓN

`interaction.mode` en el archivo de configuración elige cómo empieza y termina una sesión de dictado. Por defecto `toggle`, sin cambios respecto a versiones anteriores: un gesto inicia, un gesto distinto detiene (frase de voz, atajo o subcomando de control). Otros dos modos:

**maintenue**
:   Pulsar para hablar. El dictado dura exactamente el tiempo que se mantiene pulsada la tecla configurada en `hotkeys.push_to_talk` (por defecto `ctrl_r`, una sola tecla, no una combinación). Alcance best-effort X11/XWayland, como los atajos de abajo; en Wayland nativo, vincule en su lugar una herramienta de atajos capaz de distinguir pulsación de liberación (`sway bindsym --release`, `xbindkeys`) a **\--dictation-on** / **\--finalize**.

**silence**
:   Una sola pulsación (o la frase de activación) inicia la sesión; se detiene y se copia sola una vez transcurrido `interaction.silence_timeout_ms` (por defecto `700`, sobrescribible por idioma) sin salida del decodificador, siempre que ya se haya capturado al menos una palabra — una vacilación antes de hablar nunca finaliza una sesión vacía.

En los tres modos, la frase de parada hablada y **\--finalize** / **\--cancel** siguen funcionando como red de seguridad.

# TECLAS DE ACCESO RÁPIDO

Los atajos de teclado globales de `pynput` se inician en cuanto un servidor X está accesible y `hotkeys.pynput_enabled` es verdadero. `pynput` observa el servidor X, así que en Wayland los atajos solo alcanzan las ventanas que pasan por XWayland (muchas aplicaciones Electron y antiguas), nunca una ventana Wayland nativa enfocada; los subcomandos de control asociados a un acceso directo del escritorio cubren todas las ventanas. El listener de `pynput` tampoco consume el evento de teclado: la combinación llega también a la ventana enfocada, por lo que usarla con el cursor en un terminal inserta una secuencia de escape (por ejemplo `^[s` para **Alt+S**). Para una parada limpia desde cualquier ventana, vincule en su lugar **\--finalize** (o **\--toggle**, **\--sleep-toggle**) a un atajo de teclado del escritorio. La configuración predeterminada define:

**Alt+H**
:   Activa o desactiva el dictado. Esto solo pausa o reanuda; **no**
    copia nada al portapapeles, a diferencia de **Alt+S** y la frase de parada.
    Mientras está pausado, el micrófono permanece activo y la frase de activación
    sigue funcionando.

**Alt+S**
: Detiene el dictado actual y copia el texto acumulado al portapapeles; equivalente a la frase de parada. La combinación también se filtra a la ventana enfocada (véase más arriba) y no llega a las ventanas Wayland nativas; prefiera **\--finalize** vinculado a un atajo del escritorio.

**Alt+W**
:   Activa/desactiva el modo de suspensión, un tercer estado distinto de los dos anteriores. En el modo de suspensión, el flujo de audio se cierra (el micrófono se libera) y el reconocimiento se bloquea, por lo que el uso de la CPU disminuye hasta casi cero; la frase de activación no se puede escuchar hasta que el modo de suspensión se desactiva. **Alt+W** sigue funcionando mientras está en modo de suspensión, ya que no depende del audio. Activar el modo de suspensión durante una dictado la detiene limpiamente primero, para que no se pierda audio en medio de una frase.

**Ctrl+C**
:   Salir del programa.

Las tres primeras teclas de acceso directo son configurables en la sección `hotkeys` del
archivo de configuración. **Ctrl+C** no lo es: es la señal de interrupción estándar, siempre activa y
nunca remapeada a través de la configuración.

`hotkeys.push_to_talk` (por defecto `ctrl_r`) es una cuarta entrada, de una sola tecla, usada solo cuando `interaction.mode` vale `maintenue` — véase MODOS DE ACTIVACIÓN más arriba.

# COMANDOS MANUALES

Mientras el programa se está ejecutando, escribir uno de los siguientes comandos en su ventana de terminal y presionar Enter también le permite controlarlo:

**/cancel**
:   Detener la sesión de grabación actual sin generar ninguna salida de texto.

**/delete-word**
: Elimina la última palabra que se escribió.

**/nl**
:   Insertar una nueva línea (simula presionar la tecla Enter).

# CONFIGURACIÓN

El comportamiento en tiempo de ejecución se controla mediante un archivo de configuración YAML: modelos de voz disponibles, parámetros de audio, umbral de confianza de reconocimiento, comandos de voz y puntuación específicos para cada idioma, atajos de teclado, sonido de notificación y tema de color de la consola.

El archivo de configuración se encuentra mediante la primera regla que coincida; una vez que una regla coincide, las reglas restantes no se consultan.

1. La ruta especificada en la variable de entorno **VOSK_CONFIG**, si está definida. Se utiliza tal cual; nunca se crea automáticamente.
2. `config/config.yaml`, relativa al directorio del proyecto, cuando se ejecuta desde un repositorio Git (modo de desarrollo).
3. `$XDG_CONFIG_HOME/vosk-cli-dictation/config.yaml` (predeterminado
   `~/.config/vosk-cli-dictation/config.yaml`). Se crea automáticamente en la primera ejecución, a partir de la plantilla predeterminada, cuando se instala desde un paquete nativo.
4. La plantilla predeterminada incluida en el paquete, de solo lectura.

El idioma activo se elige, en el siguiente orden: la opción **\--lang**, si se
indica; si no, la elección recordada (`selection.yaml`); si no, el valor
`default_model` del archivo de configuración, donde `system` (valor de fábrica)
significa el idioma de la sesión (`LC_ALL`, `LC_MESSAGES` y luego `LANG`) si hay
un modelo instalado para él, y el inglés en caso contrario. **\--diagnose**
muestra cada valor con su origen.

Consulte **configuration.md** en la documentación del proyecto para obtener la
referencia completa de cada clave de configuración.

# ARCHIVOS

`~/.config/vosk-cli-dictation/config.yaml`
:   Archivo de configuración por usuario (instalación desde un paquete nativo).

`/usr/share/vosk-cli-dictation/config.yaml`
:   Plantilla de configuración de fábrica (instalación desde un paquete nativo), de solo lectura.

`~/.local/share/vosk-models/`
:   Ubicación predeterminada donde se buscan los modelos acústicos de Vosk (instalación desde un paquete nativo).

`config/config.yaml`
:   Archivo de configuración utilizado al ejecutar desde un repositorio Git.

`vosk-model/`
:   Ubicación predeterminada donde se buscan los modelos acústicos de Vosk cuando se ejecuta desde un repositorio Git.

`~/.local/state/vosk-cli-dictation/selection.yaml`
:   Idioma y modelo recordados de una sesión en curso; se lee en el siguiente
    arranque. Borrarlo devuelve al archivo de configuración.

`~/.local/share/vosk-cli-dictation/whisper-models/`
:   Pesos de Whisper descargados en el primer uso de un tamaño (sección **refine**
    del archivo de configuración).

`$XDG_RUNTIME_DIR/vosk-cli-dictation.sock`
:   Socket de control de la sesión en ejecución (modo `0600`). Se elimina al
    salir correctamente; un socket obsoleto dejado por un fallo se detecta y
    se reemplaza al iniciar la próxima vez.

# PLATAFORMAS

vosk-cli-dictation se entrega en paquetes nativos: **Debian** 12 y posteriores y Ubuntu 24.04 y posteriores (`sudo apt install ./vosk-cli-dictation_*_all.deb`), **Fedora** (`sudo dnf install ./vosk-cli-dictation-*.noarch.rpm`), **openSUSE** Leap (`sudo zypper install ./vosk-cli-dictation-*.noarch.rpm`) y **Arch** Linux (`sudo pacman -U ./vosk-cli-dictation-*.pkg.tar.zst`). La instalación y el diagnóstico están validados en contenedor; un contenedor no prueba ni el micrófono ni la inyección de teclas en una sesión gráfica.

# ESTADO DE SALIDA

**0**
: El programa finalizó correctamente, incluso después de presionar **Ctrl+C**.

No nulo.
:   Error al iniciar: ni **ydotool** ni **xdotool** están disponibles, no se pudo cargar ningún modelo de reconocimiento de voz, o no se pudo abrir el dispositivo de audio.

# EJEMPLOS

Comience con el idioma predeterminado del archivo de configuración:

```
vosk-cli-dictation
```

Fuerza en inglés para esta sesión:

```
vosk-cli-dictation --lang en
```

# VEA TAMBIÉN

**vosk-cli-dictation-tray**(1), el icono del área de notificación.

Modelos de Vosk y descargas: *https://alphacephei.com/vosk/models*

Página de inicio del proyecto: *https://vosk.davalan.fr/*

# ERRORES

Informe los errores en el rastreador de problemas del proyecto:
*https://github.com/RonanDavalan/vosk-cli-dictation/issues*

# AUTOR

Ronan Davalan, y los colaboradores mencionados en CONTRIBUTORS.md.
