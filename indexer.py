"""Lot 1 — Découpe la politique Carthage Air par section et l'indexe dans Chroma.

Usage : uv run indexer.py
À relancer seulement si data/politique_carthage_air.md change.
"""

import shutil
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import MarkdownHeaderTextSplitter

RACINE = Path(__file__).resolve().parent
CHEMIN_POLITIQUE = RACINE / "data" / "politique_carthage_air.md"
DOSSIER_CHROMA = RACINE / "chroma_db"
COLLECTION = "politique_carthage_air"
MODELE_EMBEDDINGS = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def charger_embeddings() -> HuggingFaceEmbeddings:
    """Modèle d'embeddings multilingue, exécuté en local (téléchargé une seule fois)."""
    return HuggingFaceEmbeddings(model_name=MODELE_EMBEDDINGS)


def decouper_politique() -> list[Document]:
    """Un chunk par section (##) ou sous-section (###) de la politique."""
    texte = CHEMIN_POLITIQUE.read_text(encoding="utf-8")
    splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[("#", "titre_doc"), ("##", "section"), ("###", "sous_section")],
        strip_headers=True,
    )
    chunks = []
    for doc in splitter.split_text(texte):
        if "section" not in doc.metadata:  # introduction du document : pas une règle
            continue
        titre = doc.metadata.get("sous_section") or doc.metadata["section"]
        if "sous_section" in doc.metadata:
            titre = f"{doc.metadata['section']} > {doc.metadata['sous_section']}"
        doc.metadata["titre"] = titre
        # Le titre est ajouté au contenu : il améliore beaucoup la recherche sémantique.
        doc.page_content = f"{titre}\n\n{doc.page_content}"
        chunks.append(doc)
    return chunks


def main() -> None:
    chunks = decouper_politique()
    if DOSSIER_CHROMA.exists():
        shutil.rmtree(DOSSIER_CHROMA)
    Chroma.from_documents(
        chunks,
        embedding=charger_embeddings(),
        collection_name=COLLECTION,
        persist_directory=str(DOSSIER_CHROMA),
    )
    print(f"{len(chunks)} sections indexées dans {DOSSIER_CHROMA.name}/ :")
    for c in chunks:
        print("  -", c.metadata["titre"])


if __name__ == "__main__":
    main()
