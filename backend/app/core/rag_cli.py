import sys
from openai import OpenAI
from app.ingestion.loader import load_directory
from app.retrieval.vector_store import LocalVectorStore

LLM_BASE_URL = "http://localhost:1234/v1"
LLM_MODEL = "local_model"

def ask_question(store: LocalVectorStore, client: OpenAI, question: str) -> None:
    contexts = store.search(question, top_k = 4)
    if not contexts:
        print("No se encontró contexto relevante en el índice")
        return

    formatted_context = "\n\n---\n\n".join(
        f"[Fuente: {c['source']} | Fragmento {c['chunk']}]\n{c['text']}"
        for c in contexts
    )

    system_prompt = (
        "Eres DocuMind, un asistente técnico de ingeniería. Responde únicamente "
        "usando el contexto proporcionado: Cita siempre el archivo fuente exacto "
        "entre corchetes, por ejemplo: [src/main.py]. Si la respuesta no está en "
        "el contexto, indícalo claramente sin inventar información."
    )

    stream = client.chat.completions.create(
        model = LLM_MODEL,
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Contexto:\n{formatted_context}\n\nPregunta: {question}"}
        ],
        temperature = 0.2,
        stream = True
    )

    print("\nRespuesta:\n")
    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            print(delta, end = "", flush = True)
    print("\n")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python -m app.core.rag_cli <ruta_carpeta_proyecto>")
        sys.exit(1)

    target_dir = sys.argv[1]
    store = LocalVectorStore()
    llm_client = OpenAI(base_url = LLM_BASE_URL, api_key = "not_needed")

    print(f"Indexando {target_dir}...")
    docs = load_directory(target_dir)
    count = store.index_documents(docs)
    print(f"Indexados {count} fragmentos.\n")

    while True:
        q = input("Consulta (o 'salir'): ").strip()
        if q.lower() in {"salir", "exit", "quit"}:
            break
        if q:
            ask_question(store, llm_client, q)