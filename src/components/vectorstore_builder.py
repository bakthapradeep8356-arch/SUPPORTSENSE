import hashlib
import json
import os
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEndpointEmbeddings
from langchain_pinecone import PineconeVectorStore
from pinecone import Pinecone, ServerlessSpec
from pinecone.exceptions import NotFoundException

from config.settings import (
    DATASET_CHUNK_OVERLAP,
    DATASET_CHUNK_SIZE,
    DATASET_MANIFEST_FILE,
    DATA_DIR,
    PINECONE_INDEX_NAME,
    PINECONE_NAMESPACE,
)
from src.utils.exception import Custom_exception
from src.utils.logger import logging

load_dotenv()


@dataclass
class VectorStoreBuilderConfig:
    data_dir: Path = DATA_DIR
    manifest_path: Path = DATASET_MANIFEST_FILE
    index_name: str = PINECONE_INDEX_NAME
    namespace: str = PINECONE_NAMESPACE
    chunk_size: int = DATASET_CHUNK_SIZE
    chunk_overlap: int = DATASET_CHUNK_OVERLAP


class VectorStoreBuilder:
    """Build and maintain the Pinecone vector store from datasets in data/."""

    INGESTION_SCHEMA_VERSION = 2

    SKIP_FILES = {
        "users.csv",
        "chat_sessions.csv",
        "chat_messages.csv",
        "tickets.csv",
        "tokens.json",
    }

    SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls"}

    def __init__(self):
        self.config = VectorStoreBuilderConfig()
        self.pinecone_api_key = os.getenv("PINECONE_API_KEY")
        if not self.pinecone_api_key:
            raise ValueError("PINECONE_API_KEY is required")

    def create_embeddings(self) -> HuggingFaceEndpointEmbeddings:
        """Create embedding model used for ingestion and retrieval."""
        try:
            logging.info("Initializing HF BGE Embeddings for dataset ingestion.")
            return HuggingFaceEndpointEmbeddings(
                model="BAAI/bge-small-en-v1.5",
                huggingfacehub_api_token=os.getenv("HF_API_KEY"),
            )
        except Exception as e:
            logging.error("Error initializing embeddings: %s", str(e))
            raise Custom_exception(e, sys)

    def _discover_dataset_files(self) -> List[Path]:
        """Find CSV/Excel files inside data directory, excluding runtime state files."""
        dataset_files: List[Path] = []
        self.config.data_dir.mkdir(parents=True, exist_ok=True)

        for path in sorted(self.config.data_dir.iterdir()):
            if not path.is_file():
                continue
            if path.name.startswith("."):
                continue
            if path.name in self.SKIP_FILES:
                continue
            if path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
                continue
            dataset_files.append(path)

        return dataset_files

    def _compute_file_signatures(self, dataset_files: List[Path]) -> Dict[str, str]:
        """Create stable per-file signatures for incremental ingestion."""
        signatures: Dict[str, str] = {}
        for file_path in dataset_files:
            stat = file_path.stat()
            payload = f"{file_path.name}|{stat.st_size}|{round(stat.st_mtime, 6)}"
            signatures[file_path.name] = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        return signatures

    def _compute_dataset_fingerprint(self, file_signatures: Dict[str, str]) -> str:
        """Create a global fingerprint based on per-file signatures."""
        canonical = json.dumps(file_signatures, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def _load_manifest(self) -> Dict[str, Any]:
        if not self.config.manifest_path.exists():
            return {}
        try:
            with open(self.config.manifest_path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:
            return {}

    def _save_manifest(self, data: Dict[str, Any]) -> None:
        self.config.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config.manifest_path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=True, indent=2)

    def _read_dataset(self, file_path: Path) -> Dict[str, pd.DataFrame]:
        """Read CSV/Excel datasets and return a sheet-name to dataframe mapping."""
        suffix = file_path.suffix.lower()
        if suffix == ".csv":
            df = pd.read_csv(file_path)
            normalized_df = df.fillna("")
            return {"default": normalized_df}
        elif suffix in {".xlsx", ".xls"}:
            try:
                # Primary engine for modern Excel parsing as requested.
                sheet_map = pd.read_excel(file_path, sheet_name=None, engine="openpyxl")
            except Exception:
                # Some legacy .xls files may require xlrd.
                sheet_map = pd.read_excel(file_path, sheet_name=None)

            frames: List[pd.DataFrame] = []
            for sheet_name, sheet_df in sheet_map.items():
                normalized_df = sheet_df.fillna("").copy()
                normalized_df["__sheet_name"] = str(sheet_name)
                frames.append(normalized_df)

            if not frames:
                return {"combined": pd.DataFrame()}

            combined_df = pd.concat(frames, ignore_index=True).fillna("")
            return {"combined": combined_df}
        else:
            raise ValueError(f"Unsupported dataset format: {file_path}")

    def _is_empty_value(self, value: Any) -> bool:
        if value is None:
            return True
        value_str = str(value).strip()
        return value_str == ""

    def _format_column_name(self, name: Any) -> str:
        column = str(name).replace("_", " ").replace("-", " ").strip()
        return " ".join(word.capitalize() for word in column.split())

    def _row_to_text(self, dataset_name: str, sheet_name: str, row: Dict[str, Any]) -> str:
        """Convert one row into a retrieval-friendly text document."""
        lines = [f"Dataset Name: {dataset_name}"]
        if sheet_name != "default":
            lines.append(f"Sheet Name: {sheet_name}")

        for col, value in row.items():
            if self._is_empty_value(value):
                continue
            value_str = str(value).strip()
            lines.append(f"{self._format_column_name(col)}: {value_str}")
        return "\n".join(lines)

    def _extract_category(self, row: Dict[str, Any]) -> str:
        """Pick category-like metadata if available."""
        by_lower = {str(k).strip().lower(): v for k, v in row.items()}
        for key in ("category", "ticket type", "ticket_type", "type", "queue"):
            value = by_lower.get(key)
            if value is None:
                continue
            value_str = str(value).strip()
            if value_str:
                return value_str
        return ""

    def _chunk_text(self, text: str) -> List[str]:
        """Chunk long rows for better retrieval quality and lower embedding payload size."""
        if len(text) <= self.config.chunk_size:
            return [text]

        chunks: List[str] = []
        start = 0
        step = max(1, self.config.chunk_size - self.config.chunk_overlap)
        while start < len(text):
            end = start + self.config.chunk_size
            chunks.append(text[start:end])
            if end >= len(text):
                break
            start += step
        return chunks

    def _build_documents(self, dataset_files: List[Path]) -> List[Document]:
        """Convert all dataset rows into chunked LangChain documents."""
        documents: List[Document] = []

        for file_path in dataset_files:
            dataset_name = file_path.name
            sheet_map = self._read_dataset(file_path)

            total_rows = sum(len(df) for df in sheet_map.values())
            docs_before = len(documents)
            chunks_created = 0

            if file_path.suffix.lower() in {".xlsx", ".xls"}:
                logging.info("Loaded Excel file: %s", dataset_name)
            else:
                logging.info("Loaded CSV file: %s", dataset_name)

            logging.info("Rows detected: %s", total_rows)

            for sheet_name, df in sheet_map.items():
                for row_idx, row in df.iterrows():
                    row_dict = row.to_dict()
                    actual_sheet_name = str(row_dict.pop("__sheet_name", sheet_name))
                    category = self._extract_category(row_dict)
                    text = self._row_to_text(dataset_name, actual_sheet_name, row_dict)
                    if not text.strip():
                        continue

                    row_chunks = self._chunk_text(text)
                    chunks_created += len(row_chunks)

                    for chunk_idx, chunk in enumerate(row_chunks):
                        metadata = {
                            "dataset_name": dataset_name,
                            "row_index": int(row_idx),
                            "sheet_name": actual_sheet_name,
                            "chunk_index": int(chunk_idx),
                        }
                        if category:
                            metadata["category"] = category

                        documents.append(Document(page_content=chunk, metadata=metadata))

            docs_created = len(documents) - docs_before
            logging.info("Documents created: %s", docs_created)
            logging.info("Chunks created: %s", chunks_created)

        return documents

    def _list_index_names(self, pc: Pinecone) -> List[str]:
        raw = pc.list_indexes()
        if hasattr(raw, "names"):
            return list(raw.names())
        names: List[str] = []
        try:
            for item in raw:
                if isinstance(item, str):
                    names.append(item)
                elif isinstance(item, dict) and "name" in item:
                    names.append(str(item["name"]))
        except TypeError:
            pass
        return names

    def _ensure_index_exists(self, pc: Pinecone, index_name: str) -> None:
        names = self._list_index_names(pc)
        if index_name in names:
            return

        logging.info("Creating Pinecone index %s", index_name)
        pc.create_index(
            name=index_name,
            dimension=384,
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1"),
        )
        time.sleep(5)

    def _get_namespace_vector_count(self, pc: Pinecone, index_name: str, namespace: str) -> int:
        """Get vector count for a namespace, returning 0 when missing."""
        try:
            stats = pc.Index(index_name).describe_index_stats()
            namespaces = stats.get("namespaces", {}) if isinstance(stats, dict) else getattr(stats, "namespaces", {})
            namespace_info = namespaces.get(namespace, {}) if namespaces else {}
            if isinstance(namespace_info, dict):
                return int(namespace_info.get("vector_count", 0) or 0)
            return int(getattr(namespace_info, "vector_count", 0) or 0)
        except Exception:
            return 0

    def _rebuild_namespace(
        self,
        embeddings: HuggingFaceEndpointEmbeddings,
        documents: List[Document],
        index_name: str,
        namespace: str,
    ) -> PineconeVectorStore:
        """Rebuild vectors for our managed namespace only."""
        pc = Pinecone(api_key=self.pinecone_api_key)
        self._ensure_index_exists(pc, index_name)

        index = pc.Index(index_name)
        logging.info("Clearing Pinecone namespace %s before rebuild", namespace)
        try:
            index.delete(delete_all=True, namespace=namespace)
        except NotFoundException:
            # First ingestion for a new namespace is expected to hit this path.
            logging.info("Namespace %s does not exist yet; continuing with fresh ingestion.", namespace)

        if not documents:
            logging.warning("No dataset documents found; namespace %s remains empty", namespace)
            return PineconeVectorStore.from_existing_index(
                index_name=index_name,
                embedding=embeddings,
                namespace=namespace,
            )

        logging.info("Uploading %s documents into Pinecone namespace %s", len(documents), namespace)
        PineconeVectorStore.from_documents(
            documents=documents,
            index_name=index_name,
            embedding=embeddings,
            namespace=namespace,
        )
        logging.info("Vectors inserted into Pinecone: %s", len(documents))

        return PineconeVectorStore.from_existing_index(
            index_name=index_name,
            embedding=embeddings,
            namespace=namespace,
        )

    def _delete_vectors_for_dataset(self, index: Any, namespace: str, dataset_name: str) -> None:
        """Delete vectors for a specific dataset file from the namespace."""
        try:
            index.delete(
                namespace=namespace,
                filter={"dataset_name": {"$eq": dataset_name}},
            )
            logging.info("Deleted outdated vectors for dataset: %s", dataset_name)
        except NotFoundException:
            logging.info("No existing vectors found for dataset: %s", dataset_name)

    def _upsert_documents(
        self,
        embeddings: HuggingFaceEndpointEmbeddings,
        documents: List[Document],
        index_name: str,
        namespace: str,
    ) -> None:
        """Upsert documents into Pinecone namespace without wiping unchanged datasets."""
        if not documents:
            return
        vector_store = PineconeVectorStore.from_existing_index(
            index_name=index_name,
            embedding=embeddings,
            namespace=namespace,
        )
        vector_store.add_documents(documents=documents)
        logging.info("Vectors inserted into Pinecone: %s", len(documents))

    def ensure_vectorstore_current(
        self,
        embeddings: HuggingFaceEndpointEmbeddings,
        index_name: str | None = None,
        namespace: str | None = None,
    ) -> PineconeVectorStore:
        """
        Ensure Pinecone index is synced with current datasets.

        If dataset files did not change, reuse existing embeddings.
        If dataset files changed, rebuild vectors in the managed namespace.
        """
        try:
            index_name = index_name or self.config.index_name
            namespace = namespace or self.config.namespace

            dataset_files = self._discover_dataset_files()
            file_signatures = self._compute_file_signatures(dataset_files)
            fingerprint = self._compute_dataset_fingerprint(file_signatures)
            manifest = self._load_manifest()

            pc = Pinecone(api_key=self.pinecone_api_key)
            self._ensure_index_exists(pc, index_name)

            existing_count = self._get_namespace_vector_count(pc, index_name, namespace)

            # Manifest migration fast-path: old manifest format without per-file signatures.
            if manifest and not manifest.get("file_signatures") and existing_count > 0:
                self._save_manifest(
                    {
                        "index_name": index_name,
                        "namespace": namespace,
                        "ingestion_schema_version": self.INGESTION_SCHEMA_VERSION,
                        "fingerprint": fingerprint,
                        "file_signatures": file_signatures,
                        "dataset_files": [p.name for p in dataset_files],
                        "document_count": existing_count,
                        "updated_at": datetime.utcnow().isoformat(),
                    }
                )
                logging.info(
                    "Manifest upgraded to file-signature format; reusing existing vectors (%s).",
                    existing_count,
                )
                return PineconeVectorStore.from_existing_index(
                    index_name=index_name,
                    embedding=embeddings,
                    namespace=namespace,
                )

            # Bootstrap fast-path: existing vectors without manifest should be reused.
            if not manifest:
                if existing_count > 0:
                    self._save_manifest(
                        {
                            "index_name": index_name,
                            "namespace": namespace,
                            "fingerprint": fingerprint,
                            "file_signatures": file_signatures,
                            "dataset_files": [p.name for p in dataset_files],
                            "document_count": existing_count,
                            "updated_at": datetime.utcnow().isoformat(),
                        }
                    )
                    logging.info(
                        "Existing namespace vectors detected (%s); reusing embeddings without rebuild.",
                        existing_count,
                    )
                    return PineconeVectorStore.from_existing_index(
                        index_name=index_name,
                        embedding=embeddings,
                        namespace=namespace,
                    )

            unchanged = (
                manifest.get("fingerprint") == fingerprint
                and manifest.get("index_name") == index_name
                and manifest.get("namespace") == namespace
            )

            if unchanged:
                logging.info("Dataset fingerprint unchanged; reusing existing vector embeddings.")
                return PineconeVectorStore.from_existing_index(
                    index_name=index_name,
                    embedding=embeddings,
                    namespace=namespace,
                )

            index = pc.Index(index_name)
            previous_signatures = manifest.get("file_signatures", {}) if isinstance(manifest, dict) else {}

            current_names = {p.name for p in dataset_files}
            previous_names = set(previous_signatures.keys()) if isinstance(previous_signatures, dict) else set()

            removed_files = sorted(previous_names - current_names)
            changed_or_new_files = sorted(
                [
                    p.name for p in dataset_files
                    if not isinstance(previous_signatures, dict)
                    or previous_signatures.get(p.name) != file_signatures.get(p.name)
                ]
            )

            if manifest:
                for dataset_name in removed_files + changed_or_new_files:
                    self._delete_vectors_for_dataset(index=index, namespace=namespace, dataset_name=dataset_name)

            target_files = [p for p in dataset_files if p.name in changed_or_new_files] if manifest else dataset_files
            documents = self._build_documents(target_files)
            self._upsert_documents(
                embeddings=embeddings,
                documents=documents,
                index_name=index_name,
                namespace=namespace,
            )

            vector_store = PineconeVectorStore.from_existing_index(
                index_name=index_name,
                embedding=embeddings,
                namespace=namespace,
            )

            self._save_manifest(
                {
                    "index_name": index_name,
                    "namespace": namespace,
                    "ingestion_schema_version": self.INGESTION_SCHEMA_VERSION,
                    "fingerprint": fingerprint,
                    "file_signatures": file_signatures,
                    "dataset_files": [p.name for p in dataset_files],
                    "document_count": len(documents),
                    "updated_at": datetime.utcnow().isoformat(),
                }
            )
            logging.info("Dataset ingestion complete. Indexed documents: %s", len(documents))
            return vector_store

        except Exception as e:
            logging.error("Error ensuring vectorstore freshness: %s", str(e))
            raise Custom_exception(e, sys)

    def run_pipeline(self) -> PineconeVectorStore:
        """Backward-compatible entry point for manual/CLI ingestion."""
        embeddings = self.create_embeddings()
        return self.ensure_vectorstore_current(embeddings=embeddings)


if __name__ == "__main__":
    builder = VectorStoreBuilder()
    builder.run_pipeline()
