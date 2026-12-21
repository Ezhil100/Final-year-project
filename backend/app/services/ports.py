"""Ports (Protocols) that services depend on.

Repositories and infrastructure adapters implement these interfaces;
services never import concrete implementations or third-party libraries.
Concrete ports (vector index, embeddings, LLM, document store, ...) are
added here with the first feature that needs them.
"""
