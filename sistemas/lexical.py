"""Cada fábrica recebe somente o corpus e seus parâmetros, e devolve etapas em ordem."""
import bm25s
import re

# Unicode; preserva números e sequências com hífen, ponto ou barra (ex.: "271/2005", "8.666/93").
TOKEN_RE = re.compile(r"\w+(?:[-./]\w+)*", re.UNICODE)


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def bm25(corpus, params):
    docids = list(corpus)
    index = bm25s.BM25(method=params["method"], k1=params["k1"], b=params["b"])
    index.index([tokenize(corpus[d]) for d in docids], show_progress=False)

    def retrieve(context, query, previous):
        tokens = [t for t in tokenize(query) if t in index.vocab_dict]
        if not tokens:
            return []
        scores = index.get_scores(tokens)
        # A ordenação estável preserva a ordem dos artigos na lei em caso de empate.
        matches = (i for i, score in enumerate(scores) if score > 0)
        ranked = sorted(matches, key=lambda i: -scores[i])[:params["top_k"]]
        return [[docids[i], float(scores[i])] for i in ranked]

    return {"recuperar": retrieve}


def normalize(ranking):
    high, low = ranking[0][1], ranking[-1][1]
    return {d: (s - low) / (high - low) if high > low else 0.0 for d, s in ranking}


def fuse(lexical, semantic, docs):
    scaled_lex, scaled_sem = normalize(lexical), normalize(semantic)
    pos_lex = {d: i for i, (d, _) in enumerate(lexical, 1)}
    pos_sem = {d: i for i, (d, _) in enumerate(semantic, 1)}
    linear = [(d, 0.5 * scaled_lex[d] + 0.5 * scaled_sem[d]) for d in docs]
    rrf = [(d, 0.5 / (60 + pos_lex[d]) + 0.5 / (60 + pos_sem[d])) for d in docs]
    return tuple(sorted(pairs, key=lambda pair: -pair[1]) for pairs in (linear, rrf))
