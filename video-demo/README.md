# 🎬 Video Demo — NightShift-SecOps Guard con Hyperframes

Este directorio contiene todo lo necesario para generar el **video demo de 3 minutos** del hackathon Night Shift 2026 usando [Hyperframes](https://github.com/heygen-com/hyperframes) (HeyGen).

## ¿Qué es Hyperframes?

Hyperframes es un editor de video de código abierto (Apache 2.0) de HeyGen que permite:
- Escribir **HTML/CSS/JS** para definir una composición de video
- Renderizar a **MP4** usando headless Chrome + FFmpeg
- Animaciones deterministas con GSAP, CSS, Lottie, etc.
- CLI para preview y render local o en la nube

**No necesitas grabar pantalla ni editar video manualmente.** Solo renderizas la composición HTML.

---

## 📋 Requisitos previos

| Herramienta | Versión | Estado |
| :--- | :--- | :--- |
| **Node.js** | 22.19+ | ✅ v22.24.0 |
| **FFmpeg** | Cualquiera | ✅ `/usr/bin/ffmpeg` |
| **npm/npx** | — | ✅ Instalado |

---

## 🚀 Inicio rápido

### 1. Instalar el CLI de Hyperframes

```bash
cd /home/miguelb/Documentos/Systembeer/haka/video-demo

# Instalar el paquete de Hyperframes (una sola vez)
npm install -g hyperframes

# O usar npx sin instalar globalmente
npx hyperframes --version
```

### 2. Inicializar el proyecto de video

```bash
# Ya está inicializado (index.html existe)
# Pero si quieres regenerar:
npx hyperframes init nightshift-demo
```

### 3. Previsualizar en el navegador

```bash
npx hyperframes preview
```

Esto abrirá el video en tu navegador para que revises que se vea bien antes de renderizar.

### 4. Renderizar a MP4

```bash
# Renderizar localmente
npx hyperframes render

# El video se guardará en: ./dist/nightshift-demo.mp4
```

O renderizar en la nube de HeyGen:

```bash
npx hyperframes cloud render
```

---

## 📁 Estructura del proyecto

```
video-demo/
├── index.html          # Composición HTML con las 5 escenas
├── README.md           # Este archivo
└── assets/             # Aquí puedes agregar imágenes, logos, sonidos
    ├── logo.png
    └── background-music.mp3
```

---

## 🎬 Las 5 escenas del video (3:00 total)

| Tiempo | Escena | Qué muestra |
| :--- | :--- | :--- |
| **0:00 – 0:25** | Gancho y problema | Título, stack (Omega + Tirion + SonarQube), propósito |
| **0:25 – 1:05** | Stack y 6 agentes | Grid con los 6 agentes y sus roles |
| **1:05 – 1:55** | Pull-the-plug test | Checkpoint JSON, resiliencia ante caídas |
| **1:55 – 2:35** | SonarQube + Log 6h | Quality gate PASSED, log nocturno, métricas |
| **2:35 – 2:55** | Morning Report + cierre | Premios, enlace al repo, fecha límite |

---

## 🎨 Personalizar el video

### Cambiar el enlace del repo
Edita `index.html`, busca:
```html
<a href="https://github.com/Beer17/LLMHackaton" class="repo-link">
```
Y reemplaza `Beer17/LLMHackaton` con tu usuario/repo real.

### Cambiar colores o textos
Edita las clases CSS en `<style>` o el contenido de texto en los elementos HTML.

### Agregar tu propio logo
1. Coloca tu imagen en `video-demo/assets/logo.png`
2. Agrega un `<img src="assets/logo.png">` en la escena correspondiente

### Agregar música de fondo
```html
<audio
  data-start="0"
  data-duration="180"
  data-track-index="2"
  data-volume="0.3"
  src="assets/background-music.mp3"
></audio>
```

---

## 📤 Entrega del hackathon

Una vez generado el video MP4:

1. **Sube el video** a YouTube (no listado), Vimeo, o plataforma permitida
2. **Prueba el enlace** en ventana de incógnito para verificar que se puede ver
3. **Entrega antes del 23 de diciembre de 2026, 23:59 IST** en:
   - [WeMakeDevs Night Shift Hackathon](https://www.wemakedevs.org/hackathons/nightshift/resources)
4. **Incluye en tu entrega:**
   - ✅ Repositorio público: https://github.com/Beer17/LLMHackaton.git
   - ✅ Enlace a proyecto en SonarQube Cloud
   - ✅ Enlace al video demo (≤ 3 min)
   - ✅ Feedback form del hackathon
   - ✅ Posts en X y LinkedIn (opcional, para premio Keychron)

---

## 🛠️ Comandos útiles

```bash
# Ver ayuda del CLI
npx hyperframes --help

# Ver comandos disponibles
npx hyperframes --help render
npx hyperframes --help preview
npx hyperframes --help init

# Render con salida en carpeta específica
npx hyperframes render --output ./mi-video.mp4

# Autenticar para compartir (opcional)
npx hyperframes auth login

# Compartir video para revisión
npx hyperframes share
```

---

## 🔗 Enlaces útiles

- [Hyperframes Studio (navegador)](https://hyperframes.studio/)
- [Descarga la app de escritorio](https://hyperframes.studio/studio/download)
- [Documentación oficial](https://hyperframes.heygen.com/introduction)
- [Quickstart](https://hyperframes.heygen.com/quickstart)
- [Catálogo de bloques](https://hyperframes.heygen.com/catalog/blocks)
- [Discord de HyperFrames](https://discord.gg/fzbdWyjphr)

---

## ✅ Checklist antes de entregar

- [ ] Video renderizado y se reproduce correctamente
- [ ] Duración ≤ 3:00 minutos
- [ ] Fuente de terminal legible (si hay terminal)
- [ ] No hay credenciales ni `.env` visibles
- [ ] Enlace al repo público funciona
- [ ] Enlace al video funciona en incógnito
- [ ] Feedback form del hackathon llenado
