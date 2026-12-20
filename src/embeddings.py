"""Mistral embeddings with a durable, content-addressed JSONL cache (stdlib only)."""

import hashlib
import json
import math
import os
from pathlib import Path
import random
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from urllib.parse import urlsplit


class ProviderError(RuntimeError):
    """Sanitized provider failure: never include response bodies or credentials."""


def request_json(url, headers, payload=None, method=None, attempts=3, timeout=60):
    """Retry transient failures at most twice, with exponential backoff/jitter."""
    if type(attempts) is not int or not 1 <= attempts <= 3:
        raise ValueError("Provider attempts must be between 1 and 3")
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 0 < timeout <= 60:
        raise ValueError('Provider timeout must be between zero and 60 seconds')
    host = urlsplit(url).hostname or "unknown"
    def failure(status, kind, message):
        error = ProviderError(f"endpoint_host={host} HTTP_status={status} error_type={kind} message={message}")
        return error
    for attempt in range(attempts):
        try:
            data = None if payload is None else json.dumps(payload).encode('utf-8')
            request = Request(url, data=data, headers={**headers, 'Content-Type': 'application/json'}, method=method)
            with urlopen(request, timeout=timeout) as response:
                return json.load(response)
        except HTTPError as error:
            status = error.code
            retry_after = error.headers.get('Retry-After', '0')
            error.close()
            if status not in (408, 429, 500, 502, 503, 504) or attempt == attempts - 1:
                raise failure(status, 'HTTPError', {401: 'Authentication rejected; check API key', 403: 'Access denied; check key scope and workspace permissions', 404: 'Model or endpoint unavailable', 422: 'Request payload or JSON schema rejected', 429: 'Rate or quota limit reached'}.get(status, 'Provider HTTP request failed; response body suppressed')) from None
            try:
                delay = min(30, max(0, float(retry_after)))
            except ValueError:
                delay = 0
        except (URLError, TimeoutError, ConnectionError) as error:
            if attempt == attempts - 1:
                reason = getattr(error, 'reason', error)
                kind = type(reason).__name__
                message = 'Connection failed after bounded retries'
                if isinstance(reason, PermissionError):
                    message = 'Network access denied by execution environment or firewall'
                elif isinstance(reason, TimeoutError):
                    message = 'Request timed out after bounded retries'
                raise failure('unavailable', kind, message) from None
            delay = 0
        time.sleep(max(delay, 2 ** attempt + random.random()))


def load_env(path):
    """Load simple KEY=value entries without overriding the process environment."""
    if Path(path).exists():
        for line in Path(path).read_text(encoding='utf-8-sig').splitlines():
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ.setdefault(key.strip(), value.strip().strip('\"\''))


def validate_vector(vector, dimension):
    if (not isinstance(vector, list) or len(vector) != dimension
            or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in vector)
            or not any(vector)):
        raise ValueError('Invalid embedding vector or dimension')
    return vector


class Embeddings:
    def __init__(self, api_key, model, dimension, cache_path, batch_size=16, transport=request_json):
        if not model or dimension < 1 or batch_size < 1:
            raise ValueError('Model, dimension and positive batch size required')
        self.api_key, self.model, self.dimension = api_key, model, dimension
        self.cache_path, self.batch_size = Path(cache_path), batch_size
        self.transport = transport
        self.tokens = 0
        self.cache_hits = 0
        self.embedded = 0
        self.cache = {}
        if self.cache_path.exists():
            lines = self.cache_path.read_text(encoding='utf-8').splitlines()
            for i, line in enumerate(lines):
                if not line.strip():
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    # A killed process may leave only the last append incomplete.
                    if i == len(lines) - 1:
                        break
                    raise ValueError('Malformed embedding cache; refusing to re-spend') from None
                if entry['model'] == model and entry['dimension'] == dimension:
                    self.cache[entry['key']] = validate_vector(entry['vector'], dimension)
            # Remove an incomplete tail before any future append.
            if lines and lines[-1].strip():
                try:
                    json.loads(lines[-1])
                except json.JSONDecodeError:
                    with self.cache_path.open('w', encoding='utf-8', newline='\n') as handle:
                        handle.write('\n'.join(lines[:-1]) + ('\n' if len(lines) > 1 else ''))

    def key(self, text):
        return hashlib.sha256(json.dumps([self.model, self.dimension, text], ensure_ascii=False).encode('utf-8')).hexdigest()

    def embed(self, records):
        """Records contain chunk_id/text; query records share the same cache."""
        pending = {}
        for record in records:
            key = self.key(record['text'])
            if key in self.cache:
                self.cache_hits += 1
            else:
                pending.setdefault(key, record)
        items = list(pending.items())
        for start in range(0, len(items), self.batch_size):
            batch = items[start:start + self.batch_size]
            if not self.api_key:
                raise ValueError('MISTRAL_API_KEY required for uncached embeddings')
            response = self.transport('https://api.mistral.ai/v1/embeddings',
                                      {'Authorization': f'Bearer {self.api_key}'},
                                      {'model': self.model, 'input': [r['text'] for _, r in batch]})
            data = sorted(response['data'], key=lambda item: item['index'])
            if [item['index'] for item in data] != list(range(len(batch))):
                raise ValueError('Embedding response has missing or duplicate indices')
            vectors = [validate_vector(item['embedding'], self.dimension) for item in data]
            tokens = response.get('usage', {}).get('total_tokens')
            if not isinstance(tokens, int) or tokens < 0:
                raise ValueError('Embedding response missing token usage')
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            with self.cache_path.open('a', encoding='utf-8', newline='\n') as handle:
                # A newline also separates valid existing files lacking a final newline.
                handle.write('\n')
                for (key, record), vector in zip(batch, vectors):
                    handle.write(json.dumps({'key': key, 'chunk_id': record['chunk_id'], 'model': self.model,
                                             'dimension': self.dimension, 'vector': vector,
                                             'batch_tokens': tokens if key == batch[0][0] else 0}) + '\n')
                handle.flush()
                os.fsync(handle.fileno())
            for (key, _), vector in zip(batch, vectors):
                self.cache[key] = vector
            self.tokens += tokens
            self.embedded += len(batch)
            print(f'Embedded/cache-saved {self.embedded} records; provider tokens {self.tokens}', flush=True)
        return [self.cache[self.key(record['text'])] for record in records]
