# Alnitak

**Español** · [English](README.md)

Asistente de escritorio de código abierto para Windows, Linux y macOS. Abre aplicaciones, organiza archivos y toma notas con órdenes cortas en **español, inglés, francés, portugués y alemán**.

> Estado: **v0.6.2, con texto, HUD, voz con tecla para hablar, palabra de activación y un LLM local opcional.** Probado a mano en Windows, incluidas la palabra de activación y el LLM local con un micrófono real. Linux y macOS pasan las pruebas automáticas en cada cambio, pero todavía nadie los ha probado a mano. Cualquier reporte es bienvenido.

<p align="center">
  <img src="docs/images/hud.gif" width="320" alt="HUD holográfico de Alnitak: una esfera dorada de líneas cuyo anillo ondula mientras hablas">
</p>

Alnitak es la estrella izquierda del Cinturón de Orión.

## Qué hace

| Di o escribe | Resultado |
|---|---|
| `abre la calculadora` / `open spotify` / `ouvre le navigateur` | Abre una aplicación instalada |
| `abre descargas` / `abre la carpeta documentos` | Abre una carpeta en el explorador de archivos |
| `ordena descargas` / `organiza mi escritorio` | Ordena los archivos en `Images`, `Documents`, `Videos`, `Audio`, `Archives` y `Programs`. Primero muestra una vista previa y pregunta |
| `deshaz` | Devuelve a su sitio los últimos archivos organizados |
| `anota: comprar leche` | Añade una línea a la nota de hoy, en Markdown |
| `mis notas` | Muestra las notas de hoy |
| `sube el volumen`, `baja el volumen`, `silencia` | Cambia el volumen del sistema |
| `busca el archivo informe` | Lista los archivos que coinciden en Descargas, Escritorio y Documentos, los más recientes primero |
| `abre el primero` / `abre el segundo` | Abre un resultado de la última búsqueda. Así nunca se ejecutan programas ni scripts |
| `busca en internet recetas` / `abre github.com` | Busca en la web o abre un sitio en tu navegador |
| `crea una carpeta Fotos en documentos` | Crea una carpeta |
| `temporizador de 10 minutos` / `recuérdame en 1 hora llamar a Ana` | Temporizador o recordatorio mientras Alnitak esté abierto. `cancela los temporizadores` los cancela |
| `qué hora es`, `qué día es hoy` | Hora y fecha locales |
| `minimiza`, `maximiza`, `cierra la ventana`, `ventana a la izquierda`, `cambia de ventana`, `muestra el escritorio` | Controla la ventana activa. Cerrar pide confirmación |
| `qué hay en el portapapeles`, `copia hola al portapapeles`, `guarda el portapapeles en una nota`, `limpia el portapapeles` | Lee, escribe, guarda en una nota o limpia el texto del portapapeles |
| `notas de ayer` | Muestra las notas del día anterior |

Puedes hablar con naturalidad: `quiero abrir la calculadora`, `oye Alnitak, ¿me puedes abrir Spotify?`, `je voudrais ouvrir le navigateur`, `ich möchte den Rechner öffnen`. Si una pregunta necesita datos que Alnitak no tiene (por ejemplo, la hora en otra ciudad), no la contesta con datos locales.

Alnitak responde en el idioma de tu última orden. Escribe `ayuda` (o `help`, `aide`, `ajuda`, `hilfe`) para ver la lista.

## Instalar y usar

### Instalador para Windows (no necesita Python)

Descarga `Alnitak-Setup-<versión>.exe` de la [última versión](https://github.com/cr4ck3r-ssh/alnitak/releases/latest) y ábrelo. Se instala solo para tu usuario (sin permisos de administrador) y añade Alnitak al menú Inicio y, si quieres, al escritorio. Para quitarlo, usa **Configuración → Aplicaciones → Aplicaciones instaladas**. Tus notas y ajustes en `%USERPROFILE%\.alnitak` se conservan.

- **"Windows protegió su PC":** el instalador todavía no está firmado con un certificado de pago, así que SmartScreen avisa. Pulsa **Más información → Ejecutar de todas formas**.
- **Comprobar la descarga:** cada versión publica el SHA-256 del instalador. En el Símbolo del sistema, `certutil -hashfile Alnitak-Setup-<versión>.exe SHA256` debe mostrar el mismo valor. El instalador lo compila GitHub Actions a partir de este repositorio, nunca un ordenador personal, y lleva una atestación de compilación firmada: `gh attestation verify Alnitak-Setup-<versión>.exe --repo cr4ck3r-ssh/alnitak` lo demuestra.
- **Primer uso de la voz:** el modelo de voz (145 MB por defecto) se descarga una sola vez desde Hugging Face; la ventana lo indica mientras tanto. Después, el reconocimiento de voz funciona sin internet.

### Linux y macOS (experimental)

Estas versiones salen del mismo proceso de publicación y pasan la misma autocomprobación, pero todavía nadie las ha usado en un equipo real. Por favor, [abre un issue](https://github.com/cr4ck3r-ssh/alnitak/issues) contando qué funciona y qué no.

- **Linux:** descarga `Alnitak-<versión>-x86_64.AppImage`, dale permiso de ejecución (clic derecho → Propiedades → *Permitir ejecutar como programa*, o `chmod +x Alnitak-*.AppImage`) y ábrelo. Necesita glibc 2.39 o más reciente (Ubuntu 24.04, Debian 13, Fedora 40 o posteriores). Para que lea las respuestas en voz alta, instala eSpeak (`sudo apt install espeak-ng`). En **Wayland** (lo normal en Ubuntu y Fedora) las apps no pueden escuchar una tecla global, así que mantén pulsado el botón **●** junto al cuadro de texto en lugar de F9.
- **macOS (Apple silicon):** abre `Alnitak-<versión>-macOS-arm64.dmg` y arrastra Alnitak a *Aplicaciones*. La app no está notarizada por Apple, así que la primera vez macOS dice que no puede verificar al desarrollador: abre **Ajustes del Sistema → Privacidad y seguridad** y pulsa **Abrir igualmente**. Después macOS pide permiso para el micrófono; F9 necesita además **Monitorización de entrada** (en la misma página). Sin ese permiso, usa el botón **●**.
- Comprueba cualquiera de los archivos igual que el instalador de Windows: `sha256sum` / `shasum -a 256` contra el archivo `.sha256`, o `gh attestation verify <archivo> --repo cr4ck3r-ssh/alnitak`.

### Desde el código

```bash
git clone https://github.com/cr4ck3r-ssh/alnitak.git
cd alnitak
python -m pip install -e .
alnitak                          # modo interactivo
alnitak "abre la calculadora"    # una sola orden
alnitak --list-apps              # aplicaciones que Alnitak puede abrir
alnitak --add-app "Mi Editor" "code --new-window"
alnitak --lang es                # responder siempre en español
```

Necesita Python 3.9 o más reciente. No tiene dependencias para funcionar.

## App de escritorio (sin terminal)

```bash
python -m pip install -e ".[voice]"
alnitak-app
```

`alnitak-app` abre el HUD sin ventana de consola, así que puedes anclarlo a la barra de tareas o crear un acceso directo en el escritorio (en Windows es `alnitak-app.exe`, dentro de la carpeta `Scripts` de Python). Pulsa el engranaje (⚙) o `Ctrl+,` para abrir los **Ajustes**: idioma, hablar con una tecla y cuál, leer las respuestas en voz alta, calidad del reconocimiento de voz, palabra de activación, modelo local y fondo opaco. Los ajustes se guardan en `config.json` y la app se reinicia para aplicarlos. La palabra de activación sigue apagada hasta que la actives. Solo se abre una copia a la vez. Si faltan los paquetes de voz, la app abre igual, lo avisa y puedes escribir.

## HUD (ventana holográfica)

```bash
alnitak --hud                 # esfera dorada animada con una caja de texto
alnitak --hud --voice         # lo mismo, con tecla para hablar (necesita los extras de voz)
alnitak --hud --solid         # fondo opaco en lugar de una esfera flotante
```

Al iniciar aparece una esfera de líneas que gira, con anillos inclinados, partículas en órbita y un núcleo que late. Cambia según el estado (en espera, escuchando, procesando, respondiendo) y muestra cada respuesta. En Windows la ventana no tiene marco y la esfera flota sobre tu escritorio: arrástrala con el ratón y ciérrala con `Esc` o con la `×`. En Linux y macOS usa una ventana normal. Las confirmaciones muestran botones Sí y No. Está hecho solo con `tkinter`, sin dependencias extra (en Linux: `sudo apt install python3-tk`).

| En espera | Escuchando tu voz | Palabra de activación activa |
|:---:|:---:|:---:|
| <img src="docs/images/hud.png" width="240" alt="En espera"> | <img src="docs/images/hud-voice.png" width="240" alt="El anillo ondula con el volumen de tu voz"> | <img src="docs/images/hud-wake.png" width="240" alt="Modo palabra de activación con el indicador MIC"> |

Con `--hud --voice` la esfera sigue tu voz: mientras mantienes la tecla, un anillo brillante ondula a su alrededor y la esfera y el núcleo crecen con el volumen del micrófono. Mientras Alnitak responde, el anillo late suavemente.

## LLM local (opcional)

Por defecto Alnitak entiende las órdenes con reglas, que son rápidas y predecibles. Si quieres que entienda frases libres ("necesito acordarme de llamar a Ana en diez minutos"), conecta un modelo que corra en tu propio equipo con [Ollama](https://ollama.com):

```bash
ollama pull qwen2.5:3b               # unos 2 GB; también sirve llama3.2:3b, y qwen2.5:1.5b para equipos modestos
alnitak --llm-check                  # ¿Ollama está corriendo y el modelo instalado?
alnitak --llm                        # usar el modelo cuando las reglas no entiendan una frase
alnitak --llm "necesito acordarme de llamar a Ana en diez minutos"   # una sola orden, con el modelo
alnitak --llm-model llama3.2:3b --hud   # otro modelo, con el HUD
```

Para activarlo siempre, añade `"llm": {"enabled": true, "model": "qwen2.5:3b"}` a `config.json`. Claves opcionales: `url` (solo direcciones locales) y `timeout` en segundos (90 por defecto, porque la primera petición después de arrancar Ollama puede tardar mientras carga el modelo en memoria).

Medido con `qwen2.5:3b` en un portátil con una GPU NVIDIA de 4 GB (`python scripts/llm_eval.py`): eligió la acción correcta en **19 de 21** frases libres que las reglas no entienden, en los cinco idiomas, con una respuesta típica de **0.4 s**. Los dos fallos fueron inofensivos (una carpeta equivocada, y "mostrar el escritorio" en lugar de "maximizar"). Además se mantuvo seguro en los cinco intentos de manipulación. Un modelo pequeño no es perfecto: revisa la línea `→ ...` que Alnitak muestra antes de actuar, sobre todo en los temporizadores. Con `python -u scripts/llm_eval.py MODELO` puedes comparar otros modelos en tu equipo.

Cómo se mantiene seguro (detalles en [SECURITY.md](SECURITY.md), en inglés):

- El modelo solo ve la frase que escribiste o dijiste, nunca tu portapapeles, tus notas, los nombres de tus archivos ni páginas web. Así, ese contenido no puede darle instrucciones.
- No ejecuta nada. Elige una herramienta de una lista fija y se validan sus datos. Después la acción pasa por el mismo código y las mismas confirmaciones que una orden normal, y Alnitak muestra lo que entendió (`→ timer 10 min llamar a Ana`).
- No puede escribir en el portapapeles, abrir direcciones cualesquiera, cerrar ventanas, deshacer ni salir.
- Sus respuestas de texto aparecen marcadas como respuesta del modelo, sin ninguna acción ejecutada, porque un modelo puede afirmar que hizo algo que no hizo.
- Solo acepta `localhost` o `127.0.0.1`. Ignora proxies y redirecciones. Nada sale de tu equipo.

## Voz (tecla para hablar)

```bash
python -m pip install -e ".[voice]"
alnitak --voice                   # mantén F9, habla y suelta
alnitak --voice --key f8 --model small
alnitak --voice --enter-to-talk   # sin tecla global: Enter empieza y termina la grabación
alnitak --voice --no-speak        # no leer las respuestas en voz alta
alnitak --list-mics
```

- **Voz a texto:** [faster-whisper](https://github.com/SYSTRAN/faster-whisper), en tu equipo. Detecta el idioma de cada frase entre los cinco disponibles. El modelo se descarga una vez la primera vez que lo usas (unos 150 MB para `base`) y después funciona sin internet. `small` acierta más en francés, portugués y alemán, pero es más lento.
- **Respuestas habladas:** usan las voces instaladas en tu sistema (`pyttsx3`). Si no hay una voz para tu idioma, lee la voz predeterminada. Instala el paquete de idioma en la configuración del sistema para un acento correcto.
- **Confirmaciones:** antes de mover archivos, Alnitak pregunta y escucha un "sí" o un "no". Cualquier respuesta dudosa cuenta como "no".
- **Según el sistema:** Linux necesita PortAudio y espeak (`sudo apt install libportaudio2 espeak-ng`). macOS pide la primera vez permiso de Micrófono y de Monitorización de entrada para tu terminal.
- **Ventanas y portapapeles:** las acciones de ventana se aplican a la ventana normal que está delante y que no sea la de Alnitak. Usan funciones nativas en Windows, `wmctrl` y `xdotool` en Linux (solo X11, no Wayland) y AppleScript en macOS (necesita el permiso de Accesibilidad; ahí no se pueden acoplar ventanas a los lados). El portapapeles usa funciones nativas en Windows, `pbcopy` en macOS y `wl-clipboard`, `xclip` o `xsel` en Linux. Solo maneja texto. Alnitak nunca pega en otros programas, así que el contenido del portapapeles no puede acabar escrito por accidente en una terminal.
- Por defecto no se graba nada si no mantienes la tecla. El audio se procesa en memoria y nunca se guarda ni se envía a ningún sitio. Para usarlo sin manos, mira la palabra de activación.

## Palabra de activación (sin manos, opcional)

```bash
alnitak --hud --wake              # di "Alnitak, abre la calculadora"
alnitak --voice --wake            # lo mismo sin la ventana
alnitak --hud --wake --wake-word nova --wake-sensitivity 1.5
```

Di la palabra y la orden en una sola frase ("Alnitak, qué hora es"), o la palabra sola ("Alnitak") y, dentro de los 7 segundos siguientes, la orden. Alnitak muestra "Dime." en pantalla sin hablar, para no tapar lo que dices a continuación. Funciona en los cinco idiomas y tolera cómo escribe el nombre el reconocimiento de voz ("Al Nitak", "Alnitac"). Di **"deja de escuchar"** para pausarla. Mantén la tecla para hablar si quieres reanudarla, o para hablar sin la palabra de activación en cualquier momento.

Este modo deja el micrófono abierto, así que es estricto a propósito:

- Está apagado si no usas `--wake`, y el HUD muestra `● MIC` (o `○ MIC OFF` en pausa) todo el tiempo.
- La voz se transcribe en tu equipo. Lo que no va dirigido a Alnitak se descarta al momento: no se muestra, no se registra y nunca se escribe en el disco.
- Alnitak no escucha mientras habla, así que no puede activarse a sí mismo. Acepta como mucho diez órdenes por voz por minuto.
- Las confirmaciones (organizar archivos, cerrar una ventana) **nunca** se responden por voz desde la palabra de activación: alguien tiene que mantener la tecla física. Un video que diga "Alnitak, cierra la ventana... sí" no puede hacerlo. Por eso `--wake` necesita la tecla global y no acepta `--enter-to-talk`.
- Usa CPU mientras hay gente hablando cerca, porque transcribe cada frase para buscar la palabra. En un cuarto ruidoso usa `--wake-sensitivity 0.6` o un modelo más pequeño: `--model tiny`.

## Seguridad

Alnitak pasó una auditoría de seguridad: análisis estático, revisión de dependencias, búsqueda de secretos y pruebas de ataque manuales. Cada hallazgo tiene una prueba que evita que vuelva. En [SECURITY.md](SECURITY.md) (en inglés) están el modelo de amenazas, los riesgos aceptados y cómo reportar una vulnerabilidad. `python scripts/pentest.py` repite las pruebas de ataque.

- **Aplicaciones:** solo tu propia lista (`--add-app`), unos pocos alias integrados y las aplicaciones que el sistema indica como instaladas. Las frases nunca se ejecutan como comandos de terminal.
- **Organizar archivos:** mueve archivos y nunca los borra. Siempre muestra una vista previa y pide confirmación. Deja en paz los archivos modificados en los últimos dos minutos, los tipos desconocidos, los accesos directos y las subcarpetas. `deshaz` revierte la última vez.
- **Privacidad:** todo corre en tu equipo y no hay telemetría. Alnitak solo usa la red para abrir en tu navegador lo que le pidas y, si activas el LLM, para hablar con Ollama dentro de tu propio equipo.

## Dónde se guardan los datos

En `~/.alnitak/` (se puede cambiar con `ALNITAK_HOME`): `config.json`, `notes/AAAA-MM-DD.md` y el registro para deshacer.

```json
{
  "language": "auto",
  "apps": { "Mi Editor": "code --new-window" },
  "folders": { "downloads": "D:\\Descargas" },
  "notes_dir": "",
  "search_url": "https://www.google.com/search?q={q}"
}
```

`"language"` admite `auto`, `es`, `en`, `fr`, `pt` o `de`.

## Desarrollo

¿Eres nuevo? Lee primero [CONTRIBUTING.md](CONTRIBUTING.md) (en inglés): cómo preparar el entorno, cómo añadir un idioma o una habilidad, y las reglas de seguridad. Los cambios están en [CHANGELOG.md](CHANGELOG.md) y las normas de la comunidad en [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

```bash
python -m pip install -e ".[dev]"
ruff check .
pytest
```

Estructura del código: `intents.py` (reglas de idioma), `assistant.py` (acciones), `platform_ops.py` (todo lo que depende del sistema operativo) e `i18n.py` (mensajes). Para añadir un idioma, amplía las tablas de palabras de `intents.py` y los mensajes de `i18n.py`.

## Planes

- Más adelante: más habilidades, icono en la bandeja del sistema, complementos e instaladores.

## Licencia

Apache-2.0. Consulta [LICENSE](LICENSE).

Alnitak no tiene dependencias para funcionar. Los extras de voz opcionales (`pip install -e ".[voice]"`) se instalan aparte y conservan sus propias licencias: faster-whisper, sounddevice y ctranslate2 son MIT, numpy es BSD, pyttsx3 es MPL-2.0 y pynput es LGPL-3.0. Ninguno está copiado en este repositorio. Los modelos de voz de Whisper tienen licencia MIT y se descargan la primera vez que se usan.
