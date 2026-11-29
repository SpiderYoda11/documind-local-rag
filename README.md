<div align="center">

# 🧠 DocuMind — 100% Local RAG Desktop Assistant

**Asistente inteligente de consulta sobre código y documentación local, impulsado por aceleración GPU (CUDA) e inferencia privada sin conexión a la nube.**

[![.NET](https://img.shields.io/badge/.NET-11.0-512BD4?style=for-the-badge&logo=dotnet&logoColor=white)](https://dotnet.microsoft.com/)
[![Avalonia UI](https://img.shields.io/badge/Avalonia_UI-12.2-8B44AC?style=for-the-badge)](https://avaloniaui.net/)
[![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![CUDA](https://img.shields.io/badge/NVIDIA_CUDA-12.8_FP16-76B900?style=for-the-badge&logo=nvidia&logoColor=white)](https://developer.nvidia.com/cuda-toolkit)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](LICENSE)

</div>

---

## ✨ Descripción

**DocuMind** es una aplicación de escritorio nativa para Windows que permite indexar repositorios de código fuente, apuntes y documentación técnica (`.py`, `.cs`, `.java`, `.cpp`, `.md`, `.pdf`, `.txt`, `.json`, etc.) y conversar con ellos en lenguaje natural mediante arquitectura **RAG (Retrieval-Augmented Generation)**.

Toda la tubería —desde el cálculo de *embeddings* vectoriales hasta la generación de respuestas en *streaming*— se ejecuta **100 % en local** sobre tu propia tarjeta gráfica, garantizando **privacidad total** y cero dependencia de APIs externas o suscripciones.

<div align="center">
  <img src="docs/screenshots/main-workspace.png" alt="Interfaz principal de DocuMind" width="900" />
</div>

---

## 🚀 Características principales

* **🔒 Privacidad absoluta (Offline-First):** Ningún archivo ni consulta abandona tu equipo.
* **⚡ Indexación acelerada por GPU (CUDA + FP16):** Generación de *embeddings* multilingües (`intfloat/multilingual-e5-base`) en precisión media sobre GPUs NVIDIA RTX.
* **🔄 Indexación incremental inteligente:** Cálculo de hashes SHA-256 por archivo para omitir documentos sin cambios y actualizar únicamente archivos nuevos o modificados.
* **💬 Respuestas en tiempo real (SSE Streaming) con Markdown:** Recepción token a token desde modelos locales ejecutados en **LM Studio** (Gemma 4, Qwen 3 Coder, Llama, etc.) con renderizado enriquecido de listas, tablas y bloques de código.
* **📑 Trazabilidad y citas exactas:** Cada respuesta incluye referencias al archivo y fragmento exacto, mostrando los extractos originales en un panel lateral dedicado.
* **📦 Instalador autónomo para Windows:** Empaquetado como aplicación de escritorio con gestión automática del ciclo de vida del motor Python en segundo plano.

---

## 🏗️ Arquitectura del sistema

El proyecto sigue una arquitectura desacoplada cliente-servidor local con gestión automática de procesos:

```mermaid
flowchart LR
    subgraph Desktop["Aplicación de Escritorio (C# / Avalonia UI)"]
        UI["Interfaz MVVM<br/>(Chat Markdown + Panel de Fuentes)"]
        PM["BackendProcessManager<br/>(Ciclo de vida del motor)"]
        API_C["RagApiService<br/>(Cliente HTTP / SSE)"]
    end

    subgraph Engine["Motor RAG Local (Python / FastAPI)"]
        FAST["API REST + SSE<br/>(127.0.0.1:8000)"]
        LOAD["Ingestion & Chunking<br/>(SHA-256 + PyPDF)"]
        VEC["LocalVectorStore<br/>(PyTorch CUDA FP16)"]
        DB[("ChromaDB<br/>(%LOCALAPPDATA%)")]
    end

    subgraph LLM["Servidor de Inferencia Local"]
        LMS["LM Studio API<br/>(localhost:1234/v1)"]
    end

    UI <--> API_C
    PM -.->|Arranque / Cierre silencioso| FAST
    API_C <-->|JSON / Server-Sent Events| FAST
    FAST --> LOAD --> VEC <--> DB
    FAST <-->|OpenAI-Compatible Streaming| LMS
```

---

## 🛠️ Stack tecnológico

| Capa | Tecnología | Propósito |
| :--- | :--- | :--- |
| **Frontend Desktop** | C# · .NET 11 · Avalonia UI (MVVM) | Interfaz nativa con efecto Mica/Fluent, Markdown y streaming asíncrono |
| **Backend & API** | Python 3.13 · FastAPI · Uvicorn | Orquestación RAG, validación Pydantic y emisión de eventos SSE |
| **Embeddings & IA** | PyTorch (CUDA 12.8) · Sentence-Transformers | Vectorización semántica acelerada por hardware (`multilingual-e5-base`) |
| **Base Vectorial** | ChromaDB (SQLite persistente) | Almacenamiento y búsqueda por similitud coseno en local |
| **Inferencia LLM** | LM Studio (API compatible con OpenAI) | Ejecución local de modelos GGUF cuantizados (Gemma 4 12B / 26B) |
| **Empaquetado** | PyInstaller · .NET Self-Contained · Inno Setup | Compilación autocontenida y generación de instalador `Setup.exe` |

---

## 📥 Instalación y uso

### Opción 1: Instalador para Windows (Recomendado)
1. Descarga el último instalador **`DocuMind-Setup-v1.0.0.exe`** desde la sección [Releases](../../releases).
2. Ejecuta el asistente de instalación en Windows.
3. Abre **LM Studio**, carga tu modelo GGUF preferido (ej. `google/gemma-4-12b`) e inicia el servidor local en el puerto `1234`.
4. Inicia **DocuMind** desde el menú Inicio o el acceso directo del escritorio, selecciona una carpeta de proyecto y comienza a preguntar.

### Opción 2: Ejecución desde código fuente (Desarrollo)

#### Requisitos previos
* **Windows 10/11 (x64)** con GPU NVIDIA compatible con CUDA (recomendado ≥ 8 GB VRAM).
* **Python 3.11+** y **SDK de .NET 11**.
* **LM Studio** ejecutándose en `http://localhost:1234`.

#### 1. Configurar el backend en Python
```powershell
git clone https://github.com/TU_USUARIO/documind-local-rag.git
cd documind-local-rag

python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
pip install torch --index-url "https://download.pytorch.org/whl/cu128"

cd backend
uvicorn app.main:app --reload --port 8000
```

#### 2. Ejecutar la interfaz de escritorio en C#
En una segunda terminal:
```powershell
cd frontend\DocuMind.UI
dotnet run
```

---

## 📂 Estructura del repositorio

```text
documind-local-rag/
├── backend/
│   ├── app/
│   │   ├── api/            # Endpoints REST y streaming SSE (routes.py)
│   │   ├── core/           # Utilidades CLI y configuración
│   │   ├── ingestion/      # Escaneo recursivo, hashing y chunking (loader.py)
│   │   └── retrieval/      # Motor vectorial ChromaDB + CUDA (vector_store.py)
│   └── run_engine.py       # Punto de entrada silencioso para PyInstaller
├── frontend/
│   └── DocuMind.UI/
│       ├── Services/       # Cliente SSE y gestor de procesos (BackendProcessManager)
│       ├── ViewModels/     # Lógica MVVM y estado reactivo
│       └── Views/          # Vistas XAML de Avalonia UI
├── docs/
│   └── screenshots/        # Capturas de pantalla de la interfaz
├── installer.iss           # Script de compilación para Inno Setup
└── requirements.txt
```

---

## 📄 Licencia

Distribuido bajo la licencia **MIT**. Consulta el archivo [`LICENSE`](LICENSE) para más información.