"""Pinecone serverless vectors API; text stays in the local chunk store."""

import json
import time
from urllib.parse import quote

from src.embeddings import request_json, validate_vector


def source_type(chunk):
    """Return a supported source type, inferring it from the filename if absent.

    Raise ValueError when neither the explicit type nor the filename identifies
    a handout, transcript, glossary, or live-chat source.
    """
    value = chunk.get('source_type')
    if value is None:
        name = chunk['source'].lower().replace('_', '-').replace(' ', '-')
        value = ('live-chat' if 'live-chat' in name else 'glossary' if 'glossary' in name
                 else 'transcript' if 'transcript' in name else 'handout' if name.endswith('.pdf') else None)
    if value not in ('handout', 'transcript', 'glossary', 'live-chat'):
        raise ValueError('Unknown source_type')
    return value


def metadata(chunk):
    """Build citation metadata suitable for storage alongside a vector.

    Replace missing values with empty strings and reject non-scalar or oversized
    metadata so provenance is preserved without silent truncation.
    """
    result = {key: chunk[key] for key in ('source', 'topic', 'heading', 'page', 'level', 'parent_id')}
    result['source_type'] = source_type(chunk)
    # Pinecone metadata cannot contain JSON null. Empty string means not available.
    result = {key: '' if value is None else value for key, value in result.items()}
    if any(not isinstance(value, (str, int, float, bool)) for value in result.values()):
        raise ValueError('Metadata must contain scalar values')
    if len(json.dumps(result, ensure_ascii=False).encode('utf-8')) > 38000:
        raise ValueError('Citation metadata too large; refusing to truncate provenance')
    return result


class VectorStore:
    def __init__(self, api_key, name, dimension, namespace, cloud, region, transport=request_json):
        """Store index settings and the HTTP transport; require a Pinecone API key.

        The data host is set later by ensure_index after compatibility checks.
        """
        if not api_key:
            raise ValueError('PINECONE_API_KEY required')
        self.headers = {'Api-Key': api_key, 'X-Pinecone-API-Version': '2025-10'}
        self.name, self.dimension, self.namespace = name, dimension, namespace
        self.cloud, self.region, self.transport = cloud, region, transport
        self.host = None

    def ensure_index(self, timeout=180):
        """Create the index if needed, validate its settings, and wait until ready.

        Save the data host and return the index description on success. Reject
        incompatible indexes or raise TimeoutError after the timeout in seconds.
        """
        control = 'https://api.pinecone.io/indexes'
        indexes = self.transport(control, self.headers)['indexes']
        if self.name not in [index['name'] for index in indexes]:
            self.transport(control, self.headers, {'name': self.name, 'dimension': self.dimension,
                           'metric': 'cosine', 'spec': {'serverless': {'cloud': self.cloud, 'region': self.region}}})
        deadline = time.monotonic() + timeout
        while True:
            description = self.transport(control + '/' + quote(self.name, safe=''), self.headers)
            if description['dimension'] != self.dimension:
                raise ValueError(f"Existing index dimension {description['dimension']} differs from required {self.dimension}; stopped")
            if description['metric'] != 'cosine' or 'serverless' not in description['spec']:
                raise ValueError('Existing index must use cosine metric and serverless deployment; stopped')
            if description['status']['ready']:
                self.host = 'https://' + description['host']
                return description
            if time.monotonic() >= deadline:
                raise TimeoutError('Index readiness timed out')
            time.sleep(2)

    def call(self, path, payload):
        """Send a data request to the host established by ensure_index.

        Reject requests until index readiness and compatibility are checked.
        """
        if self.host is None:
            raise ValueError('Check index compatibility before data operations')
        return self.transport(self.host + path, self.headers, payload)

    def upsert(self, chunks, vectors, batch_size=32):
        """Validate chunk/vector pairs and upload them in namespace batches.

        Store each chunk ID and citation metadata with its vector, and require
        Pinecone to acknowledge every record in each batch.
        """
        if len(chunks) != len(vectors) or batch_size < 1:
            raise ValueError('One vector per chunk and a positive batch size required')
        records = [{'id': chunk['chunk_id'], 'values': validate_vector(vector, self.dimension),
                    'metadata': metadata(chunk)} for chunk, vector in zip(chunks, vectors)]
        for start in range(0, len(records), batch_size):
            batch = records[start:start + batch_size]
            result = self.call('/vectors/upsert', {'namespace': self.namespace, 'vectors': batch})
            if result.get('upsertedCount', result.get('upserted_count')) != len(batch):
                raise ValueError('Pinecone did not acknowledge every upsert')

    def verify(self, chunks, timeout=180):
        """Wait for the namespace count, expected IDs, and metadata to match.

        Return verification counts once writes become visible. Raise ValueError
        if the timeout in seconds expires; this method never deletes records.
        """
        expected = {chunk['chunk_id']: metadata(chunk) for chunk in chunks}
        deadline = time.monotonic() + timeout
        while True:
            stats = self.call('/describe_index_stats', {})
            count = stats.get('namespaces', {}).get(self.namespace, {}).get('vectorCount', 0)
            found = {}
            if count == len(expected):
                ids = list(expected)
                for start in range(0, len(ids), 100):
                    query = '&'.join('ids=' + quote(key, safe='') for key in ids[start:start + 100])
                    result = self.transport(self.host + '/vectors/fetch?namespace=' + quote(self.namespace, safe='') + '&' + query, self.headers)
                    found.update(result.get('vectors', {}))
                if all(found.get(key, {}).get('metadata') == value for key, value in expected.items()):
                    return {'namespace_record_count': count, 'expected_ids_verified': len(expected),
                            'handout_records': sum(v['source_type'] == 'handout' for v in expected.values())}
            if time.monotonic() >= deadline:
                raise ValueError(f'Namespace verification failed: expected {len(expected)}, observed {count}; no records deleted')
            time.sleep(3)

    def query(self, vector, top_k=3, filters=None):
        """Return the closest vector matches with their citation metadata.

        Validate the query vector and apply optional Pinecone metadata filters
        within the configured namespace. Vector values are excluded from results.
        """
        payload = {'namespace': self.namespace, 'vector': validate_vector(vector, self.dimension),
                   'topK': top_k, 'includeMetadata': True, 'includeValues': False}
        if filters:
            payload['filter'] = filters
        return self.call('/query', payload)['matches']
