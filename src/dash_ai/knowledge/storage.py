"""SQLite storage backend for documents."""

import json
import re
import sqlite3
from pathlib import Path
from typing import List, Sequence, Tuple

from dash_ai.core.errors import StorageError
from dash_ai.core.interfaces import Document, StorageInterface


class SQLiteStorage(StorageInterface):
    """Store documents in SQLite with full-text search indexing."""

    def __init__(self, db_path: str):
        """Initialize SQLite storage.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        # Initialize database on first run
        self._init_db()

    def _init_db(self) -> None:
        """Initialize database schema."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Create documents table
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    source TEXT NOT NULL,
                    format TEXT NOT NULL,
                    metadata TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            # Create FTS5 virtual table for full-text search
            # Use 'unicode61' tokenizer for multilingual support (German, English, etc.)
            # This tokenizer is language-agnostic and handles Unicode properly
            cursor.execute(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS documents_fts USING fts5(
                    id UNINDEXED,
                    title,
                    content,
                    tokenize = 'unicode61'
                )
                """
            )

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            cursor.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_conversations_session
                ON conversations(session_id, id)
                """
            )

            conn.commit()

    def save_conversation_message(
        self, session_id: str, role: str, content: str
    ) -> None:
        """Persist one conversation message."""
        if role not in ("user", "assistant"):
            raise StorageError(
                "Conversation role must be 'user' or 'assistant'",
                suggestion="Use the supported conversation role",
            )
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO conversations (session_id, role, content)
                    VALUES (?, ?, ?)
                    """,
                    (session_id, role, content),
                )
                conn.commit()
        except sqlite3.DatabaseError as e:
            raise StorageError(
                f"Failed to save conversation message: {e}",
                suggestion="Check database is not corrupted",
            ) from e

    def get_conversation_history(
        self, session_id: str
    ) -> List[Tuple[str, str]]:
        """Get persisted (user question, assistant answer) pairs for a session."""
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT role, content
                FROM conversations
                WHERE session_id = ?
                ORDER BY id
                """,
                (session_id,),
            ).fetchall()

        history: List[Tuple[str, str]] = []
        pending_question: str | None = None
        for role, content in rows:
            if role == "user":
                pending_question = content
            elif role == "assistant" and pending_question is not None:
                history.append((pending_question, content))
                pending_question = None
        return history

    def save_document(self, doc: Document) -> None:
        """Save document to storage.

        Args:
            doc: Document to save

        Raises:
            StorageError: If save operation fails
        """
        self.save_documents([doc])

    def save_documents(self, docs: Sequence[Document]) -> None:
        """Save multiple documents in a single transaction."""
        if not docs:
            return

        try:
            documents_by_id = {doc.id: doc for doc in docs}
            unique_documents = list(documents_by_id.values())
            document_rows = [
                (
                    doc.id,
                    doc.title,
                    doc.content,
                    doc.source,
                    doc.format,
                    json.dumps(doc.metadata),
                )
                for doc in unique_documents
            ]
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.executemany(
                    """
                    INSERT OR REPLACE INTO documents
                    (id, title, content, source, format, metadata, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                    """,
                    document_rows,
                )

                cursor.executemany(
                    "DELETE FROM documents_fts WHERE id = ?",
                    [(doc.id,) for doc in unique_documents],
                )
                cursor.executemany(
                    "INSERT INTO documents_fts (id, title, content) VALUES (?, ?, ?)",
                    [(doc.id, doc.title, doc.content) for doc in unique_documents],
                )
                conn.commit()
        except sqlite3.DatabaseError as e:
            raise StorageError(
                f"Failed to save document: {e}",
                suggestion="Check database is not corrupted",
            ) from e
        except OSError as e:
            raise StorageError(
                f"Failed to write to database: {e}",
                suggestion="Check disk space and file permissions",
            ) from e

    def get_document(self, doc_id: str) -> Document:
        """Retrieve document by ID.

        Args:
            doc_id: Document identifier

        Returns:
            Document object

        Raises:
            StorageError: If document not found or retrieval fails
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT id, title, content, source, format, metadata
                    FROM documents WHERE id = ?
                    """,
                    (doc_id,),
                )
                row = cursor.fetchone()

            if not row:
                raise StorageError(
                    f"Document not found: {doc_id}",
                    suggestion="Check document ID is correct",
                )

            doc_id, title, content, source, format_, metadata_json = row
            metadata = json.loads(metadata_json) if metadata_json else {}

            return Document(
                id=doc_id,
                title=title,
                content=content,
                source=source,
                format=format_,
                metadata=metadata,
            )
        except StorageError:
            raise
        except sqlite3.DatabaseError as e:
            raise StorageError(
                f"Database error while retrieving document: {e}",
                suggestion="Check database is not corrupted",
            ) from e

    def list_documents(self) -> List[Document]:
        """List all stored documents.

        Returns:
            List of all documents
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, title, content, source, format, metadata
                FROM documents ORDER BY created_at DESC
                """
            )
            rows = cursor.fetchall()

        documents = []
        for row in rows:
            doc_id, title, content, source, format_, metadata_json = row
            metadata = json.loads(metadata_json) if metadata_json else {}
            doc = Document(
                id=doc_id,
                title=title,
                content=content,
                source=source,
                format=format_,
                metadata=metadata,
            )
            documents.append(doc)

        return documents

    def search(self, query: str, top_k: int = 5) -> List[Tuple[Document, float]]:
        """Full-text search with relevance scoring.

        Supports both English and German queries. Uses prefix matching
        to handle compound words and partial matches effectively.

        Args:
            query: Plain-text query; results match any word
            top_k: Maximum number of results

        Returns:
            List of (Document, relevance_score) tuples, score from 0.0 to 1.0
        """
        # Common stop words in English and German to filter out
        # These words are too common to be useful for search
        stop_words = {
            # English
            "the", "a", "an", "and", "or", "but", "in", "on", "at", "to",
            "for", "of", "with", "by", "from", "is", "are", "was", "were",
            "be", "have", "has", "do", "does", "did", "will", "would", "should",
            "could", "can", "may", "might", "must", "shall", "what", "which",
            "who", "where", "when", "why", "how", "this", "that", "it", "its",
            "me", "you", "him", "her", "us", "them", "about", "tell", "get", "say",
            # German
            "der", "die", "das", "den", "dem", "des", "ein", "eine", "einen",
            "einem", "eines", "einer", "und", "oder", "aber", "in", "auf", "an",
            "mit", "von", "zu", "für", "nach", "über", "unter", "aus", "durch",
            "ist", "sind", "war", "waren", "bin", "bist", "seid", "habt", "habe",
            "hat", "haben", "hatte", "hatten", "wird", "werde", "werdet", "werden",
            "würde", "würden", "kann", "kannst", "könnt", "könnte", "sollte",
            "müsse", "musste", "darf", "darfst", "dürft", "durfte", "was", "wer",
            "wen", "wem", "welche", "welcher", "welches", "welch", "dieser",
            "diese", "dieses", "diesen", "jener", "jene", "jenes", "so", "solche",
        }
        
        # FTS5 reserved keywords that need to be escaped
        fts5_keywords = {"and", "or", "not"}

        # Extract words including German umlauts (ä, ö, ü, ß)
        terms = re.findall(r"\w+", query, re.UNICODE)
        
        # Filter out stop words and FTS5 keywords (case-insensitive)
        filtered_terms = [
            term for term in terms 
            if term.lower() not in stop_words and term.lower() not in fts5_keywords
        ]
        
        # If all terms were stop words, fall back to original terms (minus FTS5 keywords)
        if not filtered_terms:
            filtered_terms = [term for term in terms if term.lower() not in fts5_keywords]
        
        if not filtered_terms:
            return []
        
        # Use OR operator (spaces between OR) for broader matching
        # This allows matching documents that contain ANY of the search terms
        # Prefix matching with * for better compound word support
        fts_query = " OR ".join(term + "*" for term in filtered_terms)

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # FTS5 search with ranking
            query_sql = """
                SELECT
                    d.id, d.title, d.content, d.source, d.format, d.metadata,
                    fts.rank
                FROM documents_fts fts
                JOIN documents d ON fts.id = d.id
                WHERE documents_fts MATCH ?
                ORDER BY fts.rank
                LIMIT ?
                """
            cursor.execute(query_sql, (fts_query, top_k))
            rows = cursor.fetchall()

        if not rows:
            return []

        # Normalize scores (FTS5 rank is negative, closer to 0 is better)
        results = []
        for row in rows:
            doc_id, title, content, source, format_, metadata_json, rank_score = row
            metadata = json.loads(metadata_json) if metadata_json else {}

            doc = Document(
                id=doc_id,
                title=title,
                content=content,
                source=source,
                format=format_,
                metadata=metadata,
            )

            # Normalize score: FTS5 rank is negative (e.g., -0.5)
            # Convert to 0.0-1.0 scale where 1.0 is best match
            if rank_score < 0:
                # score = 1 / (1 + abs(rank_score)) gives 0-1 scale
                score = 1.0 / (1.0 + abs(rank_score))
            else:
                score = 1.0

            results.append((doc, score))

        return results

    def delete_document(self, doc_id: str) -> None:
        """Delete document by ID.

        Args:
            doc_id: Document identifier to delete

        Raises:
            StorageError: If document not found or delete fails
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # Check if document exists
                cursor.execute("SELECT id FROM documents WHERE id = ?", (doc_id,))
                if not cursor.fetchone():
                    raise StorageError(
                        f"Document not found: {doc_id}",
                        suggestion="Check document ID is correct",
                    )

                # Delete from both tables
                cursor.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
                cursor.execute("DELETE FROM documents_fts WHERE id = ?", (doc_id,))

                conn.commit()
        except StorageError:
            raise
        except sqlite3.DatabaseError as e:
            raise StorageError(
                f"Failed to delete document: {e}",
                suggestion="Check database is not corrupted",
            ) from e
