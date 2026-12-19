"""Optional semantic re-ranking of the BM25 candidates. Off unless an embeddings endpoint is configured.

Configuration (environment variables):

    PROJECT_KNOWLEDGE_EMBEDDINGS_URL      an OpenAI-compatible ``/embeddings`` endpoint, for example
                                          http://localhost:11434/v1/embeddings (Ollama) or
                                          https://api.openai.com/v1/embeddings
    PROJECT_KNOWLEDGE_EMBEDDINGS_MODEL    the model name sent in the request (for example nomic-embed-text)
    PROJECT_KNOWLEDGE_EMBEDDINGS_API_KEY  optional; sent as "Authorization: Bearer <key>"
    PROJECT_KNOWLEDGE_EMBEDDINGS_WEIGHT   0..1, share of the semantic score in the final order (default 0.5)

Only the top BM25 candidates are embedded, and chunk vectors are cached in memory by content, so a query costs one
request (plus one per chunk not seen before). Any failure is logged to stderr and the BM25 order is kept: the
re-ranker can make results better, never make the server fail.
"""
import hashlib
import json
import math
import sys
import urllib.request

ENV_PREFIX = "PROJECT_KNOWLEDGE_EMBEDDINGS_"
CANDIDATES = 20
MAX_CHARS = 2000


def _cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


class Reranker:
    def __init__(self, url, model="", api_key="", weight=0.5, timeout=15.0):
        self.url, self.model, self.api_key, self.timeout = url, model, api_key, timeout
        self.weight = min(1.0, max(0.0, weight))
        self.cache = {}
        self.last_error = ""

    @classmethod
    def from_env(cls, env):
        url = env.get(ENV_PREFIX + "URL", "").strip()
        if not url:
            return None
        try:
            weight = float(env.get(ENV_PREFIX + "WEIGHT", "0.5"))
        except ValueError:
            weight = 0.5
        return cls(url, env.get(ENV_PREFIX + "MODEL", ""), env.get(ENV_PREFIX + "API_KEY", ""), weight)

    def describe(self):
        return f"embeddings re-ranking via {self.url} (model {self.model or 'default'}, weight {self.weight})"

    def _embed(self, texts):
        body = json.dumps({"model": self.model, "input": texts}).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key
        request = urllib.request.Request(self.url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            data = json.loads(response.read().decode("utf-8"))["data"]
        return [item["embedding"] for item in sorted(data, key=lambda item: item.get("index", 0))]

    def rerank(self, query, scored):
        """``scored``: ``[(bm25 score, text, payload)]`` best first. Returns ``[(score, payload)]`` best first."""
        if not scored:
            return []
        try:
            keys = [hashlib.sha1(text.encode("utf-8")).hexdigest() for _, text, _ in scored]
            missing = [(k, text[:MAX_CHARS]) for k, (_, text, _) in zip(keys, scored) if k not in self.cache]
            vectors = self._embed([query] + [text for _, text in missing])
            for (key, _), vector in zip(missing, vectors[1:]):
                self.cache[key] = vector
            query_vector = vectors[0]
            top = scored[0][0] or 1.0
            mixed = [((1 - self.weight) * score / top + self.weight * _cosine(query_vector, self.cache[key]), payload)
                     for key, (score, _, payload) in zip(keys, scored)]
            self.last_error = ""
            return sorted(mixed, key=lambda pair: -pair[0])
        except Exception as error:  # network, HTTP, JSON shape: never fatal, BM25 order stands
            self.last_error = f"{type(error).__name__}: {error}"
            print(f"project-knowledge: embeddings re-ranking skipped ({self.last_error})", file=sys.stderr)
            return [(score, payload) for score, _, payload in scored]
