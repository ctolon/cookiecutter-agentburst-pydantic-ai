"""Maps a configured backend name to its adapter. Modules load on first use, so unused drivers stay optional."""

from __future__ import annotations

from importlib import import_module
from typing import Any

from agentburst.adapters.extras import needs

ADAPTERS: dict[str, dict[str, str]] = {
    "keys": {
        "database": "keys.database:DatabaseKeys",
        #% if cookiecutter.mongodb_keys or cookiecutter.all_adapters
        "mongodb": "keys.mongodb:MongoKeys",
        #% endif
    },
    "audit": {
        #% if cookiecutter.audit_copy == "s3" or cookiecutter.all_adapters
        "s3": "audit.s3:S3Audit",
        #% endif
        #% if cookiecutter.audit_copy == "postgres" or cookiecutter.all_adapters
        "postgres": "audit.postgres:PostgresAudit",
        #% endif
        #% if cookiecutter.audit_copy == "kafka" or cookiecutter.all_adapters
        "kafka": "audit.kafka:KafkaAudit",
        #% endif
    },
    "queue": {
        #% if cookiecutter.queue == "nats" or cookiecutter.all_adapters
        "nats": "queue.nats:NatsQueue",
        #% endif
        "postgres": "queue.postgres:PostgresQueue",
        #% if cookiecutter.queue == "kafka" or cookiecutter.all_adapters
        "kafka": "queue.kafka:KafkaQueue",
        #% endif
        #% if cookiecutter.queue == "rabbitmq" or cookiecutter.all_adapters
        "rabbitmq": "queue.rabbitmq:RabbitQueue",
        #% endif
        #% if cookiecutter.queue == "temporal" or cookiecutter.all_adapters
        "temporal": "queue.temporal:TemporalQueue",
        #% endif
        #% if cookiecutter.queue == "sqs" or cookiecutter.all_adapters
        "sqs": "queue.sqs:SqsQueue",
        #% endif
        #% if cookiecutter.queue == "pubsub" or cookiecutter.all_adapters
        "pubsub": "queue.pubsub:PubSubQueue",
        #% endif
        #% if cookiecutter.queue == "service_bus" or cookiecutter.all_adapters
        "service_bus": "queue.service_bus:ServiceBusQueue",
        #% endif
        "redis": "queue.redis:RedisQueue",
        "sqlite": "queue.sqlite:SqliteQueue",
        "memory": "queue.memory:MemoryQueue",
    },
    "eventbus": {
        "redis": "eventbus.redis:RedisEventBus",
        #% if cookiecutter.event_bus == "nats" or cookiecutter.all_adapters
        "nats": "eventbus.nats:NatsEventBus",
        #% endif
        #% if cookiecutter.event_bus == "postgres" or cookiecutter.all_adapters
        "postgres": "eventbus.postgres:PostgresEventBus",
        #% endif
        #% if cookiecutter.event_bus == "rabbitmq" or cookiecutter.all_adapters
        "rabbitmq": "eventbus.rabbitmq:RabbitEventBus",
        #% endif
        #% if cookiecutter.event_bus == "kafka" or cookiecutter.all_adapters
        "kafka": "eventbus.kafka:KafkaEventBus",
        #% endif
        "sqlite": "eventbus.sqlite:SqliteEventBus",
        "memory": "eventbus.memory:MemoryEventBus",
    },
    #% if cookiecutter.rag
    "vector": {
        #% if cookiecutter.vector_store == "milvus" or cookiecutter.all_adapters
        "milvus": "vector.milvus:MilvusStore",
        #% endif
        #% if cookiecutter.vector_store == "pgvector" or cookiecutter.all_adapters
        "pgvector": "vector.pgvector:PgVectorStore",
        #% endif
        #% if cookiecutter.vector_store == "qdrant" or cookiecutter.all_adapters
        "qdrant": "vector.qdrant:QdrantStore",
        #% endif
        #% if cookiecutter.vector_store == "elasticsearch" or cookiecutter.all_adapters
        "elasticsearch": "vector.elasticsearch:ElasticsearchStore",
        #% endif
        #% if cookiecutter.vector_store == "opensearch" or cookiecutter.all_adapters
        "opensearch": "vector.opensearch:OpenSearchStore",
        #% endif
        #% if cookiecutter.vector_store == "weaviate" or cookiecutter.all_adapters
        "weaviate": "vector.weaviate:WeaviateStore",
        #% endif
        #% if cookiecutter.vector_store == "chroma" or cookiecutter.all_adapters
        "chroma": "vector.chroma:ChromaStore",
        #% endif
        #% if cookiecutter.vector_store == "redis" or cookiecutter.all_adapters
        "redis": "vector.redis:RedisVectorStore",
        #% endif
        #% if cookiecutter.vector_store == "mongodb" or cookiecutter.all_adapters
        "mongodb": "vector.mongodb:MongoVectorStore",
        #% endif
        #% if cookiecutter.vector_store == "pinecone" or cookiecutter.all_adapters
        "pinecone": "vector.pinecone:PineconeStore",
        #% endif
        "sqlite": "vector.sqlite:SqliteVectorStore",
        "filesystem": "vector.filesystem:FilesystemVectorStore",
        "memory": "vector.memory:MemoryVectorStore",
    },
    "storage": {
        #% if cookiecutter.file_storage in ["s3", "ceph"] or cookiecutter.all_adapters
        "s3": "storage.s3:S3Storage",
        #% endif
        #% if cookiecutter.file_storage == "azure_blob" or cookiecutter.all_adapters
        "azure_blob": "storage.azure_blob:AzureBlobStorage",
        #% endif
        #% if cookiecutter.file_storage == "gcs" or cookiecutter.all_adapters
        "gcs": "storage.gcs:GcsStorage",
        #% endif
        "sqlite": "storage.sqlite:SqliteStorage",
        "filesystem": "storage.filesystem:FilesystemStorage",
        "memory": "storage.memory:MemoryStorage",
    },
    "embedding": {
        "openai_compatible": "embedding.service:ServiceEmbedder",
        "azure_openai": "embedding.service:ServiceEmbedder",
        "google_genai": "embedding.service:ServiceEmbedder",
        "bedrock": "embedding.service:ServiceEmbedder",
        "ollama": "embedding.service:ServiceEmbedder",
        "cohere": "embedding.service:ServiceEmbedder",
        "voyageai": "embedding.service:VoyageEmbedder",
        "hash": "embedding.hashing:HashEmbedder",
    },
    #% endif
}


def load(port: str, backend: str) -> Any:
    if backend not in ADAPTERS[port]:
        raise RuntimeError(f"{port} backend '{backend}' is not part of this project; there is: {', '.join(ADAPTERS[port]) or 'none'}")
    module, _, name = ADAPTERS[port][backend].partition(":")
    with needs(f"{port} backend '{backend}'", backend):
        return getattr(import_module(f"agentburst.adapters.{module}"), name)
