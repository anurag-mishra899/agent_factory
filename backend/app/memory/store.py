"""Filesystem-based context store with embedding index."""

import json
import uuid
from pathlib import Path
from datetime import datetime
from typing import Any

from ..config import get_settings
from .embeddings import embed_text_sync, cosine_similarity

settings = get_settings()


class FilesystemContextStore:
    """Archive context to local filesystem with embedding index.

    Provides persistent storage for conversation context with semantic
    search capabilities using embeddings.
    """

    def __init__(self, root_path: str = None):
        """Initialize filesystem context store.

        Args:
            root_path: Root path for storage (defaults to config).
        """
        self.root_path = Path(root_path or settings.memory_root_path)
        self.root_path.mkdir(parents=True, exist_ok=True)
        self.index_path = self.root_path / "embeddings_index.json"
        self._load_index()

    def _load_index(self) -> None:
        """Load embedding index from disk."""
        if self.index_path.exists():
            try:
                with open(self.index_path, "r") as f:
                    self.index = json.load(f)
            except (json.JSONDecodeError, IOError):
                self.index = {"entries": []}
        else:
            self.index = {"entries": []}

    def _save_index(self) -> None:
        """Persist embedding index to disk."""
        with open(self.index_path, "w") as f:
            json.dump(self.index, f, indent=2)

    def archive(self, user_id: str, messages: list) -> list[str]:
        """Archive messages to filesystem.

        Args:
            user_id: User identifier for namespace.
            messages: List of messages to archive.

        Returns:
            List of context IDs for archived messages.
        """
        user_dir = self.root_path / user_id / "archived_context"
        user_dir.mkdir(parents=True, exist_ok=True)

        ids = []
        for msg in messages:
            context_id = str(uuid.uuid4())
            file_path = user_dir / f"{context_id}.json"

            # Get message content
            content = msg.content if hasattr(msg, "content") else str(msg)
            msg_type = msg.type if hasattr(msg, "type") else "unknown"
            metadata = msg.additional_kwargs if hasattr(msg, "additional_kwargs") else {}

            # Create archive record
            record = {
                "id": context_id,
                "content": content,
                "role": msg_type,
                "metadata": metadata,
                "archived_at": datetime.utcnow().isoformat(),
            }

            # Write to filesystem
            with open(file_path, "w") as f:
                json.dump(record, f, indent=2)

            # Generate embedding and add to index
            try:
                embedding = embed_text_sync(content)
                self.index["entries"].append({
                    "id": context_id,
                    "user_id": user_id,
                    "file_path": str(file_path),
                    "embedding": embedding,
                    "preview": content[:100],
                })
            except Exception as e:
                # Log error but don't fail the operation
                print(f"Failed to generate embedding for context {context_id}: {e}")

            ids.append(context_id)

        self._save_index()
        return ids

    def retrieve(self, user_id: str, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        """Semantic search over archived context.

        Args:
            user_id: User identifier for namespace.
            query: Search query.
            top_k: Number of results to return.

        Returns:
            List of matching context records with similarity scores.
        """
        try:
            query_embedding = embed_text_sync(query)
        except Exception as e:
            # If embedding fails, return empty results
            print(f"Failed to generate query embedding: {e}")
            return []

        # Filter entries for user and compute similarity
        user_entries = [e for e in self.index["entries"] if e["user_id"] == user_id]

        if not user_entries:
            return []

        scored = []
        for entry in user_entries:
            if "embedding" not in entry:
                continue
            score = cosine_similarity(query_embedding, entry["embedding"])
            scored.append((score, entry))

        # Sort by similarity and return top_k
        scored.sort(key=lambda x: x[0], reverse=True)
        top_entries = scored[:top_k]

        # Load content from filesystem
        results = []
        for score, entry in top_entries:
            try:
                with open(entry["file_path"], "r") as f:
                    record = json.load(f)
                    record["similarity_score"] = score
                    results.append(record)
            except (IOError, json.JSONDecodeError) as e:
                print(f"Failed to load context from {entry['file_path']}: {e}")

        return results

    def get_by_id(self, user_id: str, context_id: str) -> dict[str, Any] | None:
        """Get a specific context record by ID.

        Args:
            user_id: User identifier.
            context_id: Context ID.

        Returns:
            Context record or None if not found.
        """
        file_path = self.root_path / user_id / "archived_context" / f"{context_id}.json"

        if not file_path.exists():
            return None

        try:
            with open(file_path, "r") as f:
                return json.load(f)
        except (IOError, json.JSONDecodeError):
            return None

    def delete(self, user_id: str, context_id: str) -> bool:
        """Delete a context record.

        Args:
            user_id: User identifier.
            context_id: Context ID.

        Returns:
            True if deleted, False if not found.
        """
        file_path = self.root_path / user_id / "archived_context" / f"{context_id}.json"

        if not file_path.exists():
            return False

        try:
            file_path.unlink()
            # Remove from index
            self.index["entries"] = [
                e for e in self.index["entries"]
                if not (e["user_id"] == user_id and e["id"] == context_id)
            ]
            self._save_index()
            return True
        except IOError:
            return False

    def list_user_contexts(self, user_id: str) -> list[dict[str, Any]]:
        """List all context records for a user.

        Args:
            user_id: User identifier.

        Returns:
            List of context summaries.
        """
        user_entries = [e for e in self.index["entries"] if e["user_id"] == user_id]
        return [
            {
                "id": e["id"],
                "preview": e.get("preview", ""),
                "file_path": e["file_path"],
            }
            for e in user_entries
        ]

    def cleanup_old_contexts(self, user_id: str, max_age_days: int = 30) -> int:
        """Delete contexts older than specified age.

        Args:
            user_id: User identifier.
            max_age_days: Maximum age in days.

        Returns:
            Number of contexts deleted.
        """
        from datetime import timedelta

        cutoff = datetime.utcnow() - timedelta(days=max_age_days)
        deleted = 0

        user_dir = self.root_path / user_id / "archived_context"
        if not user_dir.exists():
            return 0

        for file_path in user_dir.glob("*.json"):
            try:
                with open(file_path, "r") as f:
                    record = json.load(f)

                archived_at = datetime.fromisoformat(record.get("archived_at", ""))
                if archived_at < cutoff:
                    context_id = record.get("id")
                    if self.delete(user_id, context_id):
                        deleted += 1
            except (IOError, json.JSONDecodeError, ValueError):
                continue

        return deleted
