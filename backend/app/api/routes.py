import json
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from openai import OpenAI

from app.ingestion.loader import load_directory
from app.retrieval.vector_store import LocalVectorStore

router = APIRouter()

LLM_BASE_URL = "http://localhost:1234/v1"
LLM_MODEL = "local-model"

store = LocalVectorStore()
llm_client = OpenAI(base_url=LLM_BASE_URL, api_key="not-needed")


class IndexRequest(BaseModel):
    directory_path: str


class ChatRequest(BaseModel):
    question: str
    top_k: int = 8


@router.get("/health")
def health_check():
    try:
        models = llm_client.models.list()
        loaded = [m.id for m in models.data]
        return {"status": "ok", "llm_connected": True, "models": loaded}
    except Exception as e:
        return {"status": "degraded", "llm_connected": False, "detail": str(e)}


@router.post("/index")
def index_workspace(req: IndexRequest):
    target = Path(req.directory_path)
    if not target.exists() or not target.is_dir():
        raise HTTPException(status_code=400, detail="La ruta especificada no es un directorio válido.")

    existing_hashes = store.get_indexed_hashes()
    new_docs = load_directory(str(target), existing_hashes=existing_hashes)
    indexed_count = store.index_documents(new_docs)

    return {
        "indexed_chunks": indexed_count,
        "total_chunks_in_db": store.collection.count(),
        "total_files": len(store.get_indexed_files())
    }


@router.post("/chat")
def chat_stream(req: ChatRequest):
    contexts = store.search(req.question, top_k=req.top_k)
    indexed_files = store.get_indexed_files()

    def event_generator():
        sources_payload = json.dumps({"type": "sources", "data": contexts}, ensure_ascii=False)
        yield f"data: {sources_payload}\n\n"

        if not contexts and not indexed_files:
            msg = json.dumps(
                {"type": "token", "data": "No hay documentos indexados todavía. Selecciona una carpeta primero."},
                ensure_ascii=False
            )
            yield f"data: {msg}\n\n"
            yield "data: [DONE]\n\n"
            return

        files_manifest = "\n".join(f"- {f}" for f in indexed_files) if indexed_files else "(Ninguno)"

        formatted_context = "\n\n---\n\n".join(
            f"[Fuente: {c['source']} | Fragmento {c['chunk']}]\n{c['text']}"
            for c in contexts
        )

        system_prompt = (
            "Eres DocuMind, un asistente técnico de ingeniería. Responde únicamente "
            "usando el inventario de archivos y los fragmentos de contexto proporcionados. "
            "Cita siempre el archivo fuente exacto entre corchetes, por ejemplo: [src/main.py]. "
            "Si el usuario pide un listado de archivos, enumera todos los del inventario y describe "
            "solo aquellos de los que tengas fragmentos en el contexto, indicando brevemente si de alguno "
            "no se han recuperado fragmentos detallados en esta consulta."
        )

        user_prompt = (
            f"Inventario completo de archivos indexados ({len(indexed_files)} archivos):\n"
            f"{files_manifest}\n\n"
            f"Fragmentos más relevantes recuperados:\n{formatted_context}\n\n"
            f"Pregunta: {req.question}"
        )

        stream = llm_client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.2,
            stream=True
        )

        for chunk in stream:
            delta = chunk.choices[0].delta.content
            if isinstance(delta, str) and delta:
                token_payload = json.dumps({"type": "token", "data": delta}, ensure_ascii=False)
                yield f"data: {token_payload}\n\n"

        yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")