import os
import unittest
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

from app.modules.pops.embeddings import LocalEmbedder
from app.modules.pops.processing import chunk_text, extract_docx_text


@unittest.skipUnless(
    os.getenv("RUN_POP_MODEL_TESTS") == "1",
    "Set RUN_POP_MODEL_TESTS=1 to run local model retrieval validation.",
)
class TestPopsSemanticRetrieval(unittest.TestCase):
    def test_rephrased_questions_find_the_expected_pop(self):
        documents = sorted((Path(__file__).parents[2] / "arquivos").glob("*.docx"))
        embedder = LocalEmbedder()
        tokenizer = Tokenizer.from_str(embedder._model.model.tokenizer.to_str())
        tokenizer.no_truncation()
        indexed_chunks = []

        for document in documents:
            chunks = chunk_text(extract_docx_text(document.read_bytes()))
            self.assertTrue(
                all(len(tokenizer.encode(chunk).ids) <= 384 for chunk in chunks),
                document.name,
            )
            indexed_chunks.extend(
                (document.name, np.asarray(vector))
                for vector in embedder.embed_documents(chunks)
            )

        queries = {
            "Qual o peso do gestor na avaliação 360?": "POP_01_Avaliacao_360.docx",
            "como subo de cargo na empresa?": "POP_02_Carreira_Promocoes_IPP.docx",
            "o que acontece se eu chegar atrasado?": "POP_04_Ponto_Faltas_Disciplinar.docx",
            "quais encontros a empresa faz para fortalecer a cultura?": "POP_03_Cultura_Rituais.docx",
            "faltei sem atestado, tem punição?": "POP_04_Ponto_Faltas_Disciplinar.docx",
            "meus colegas sabem quem me avaliou?": "POP_01_Avaliacao_360.docx",
            "o que preciso para ganhar um aumento?": "POP_02_Carreira_Promocoes_IPP.docx",
            "como funciona o reconhecimento dos colaboradores?": "POP_03_Cultura_Rituais.docx",
        }

        ranks = {}
        for question, expected in queries.items():
            query = np.asarray(embedder.embed_query(question))
            scores = sorted(
                (
                    float(np.dot(query, vector) / (np.linalg.norm(query) * np.linalg.norm(vector))),
                    name,
                )
                for name, vector in indexed_chunks
            )
            ranking = [name for _, name in reversed(scores)]
            ranks[question] = ranking.index(expected) + 1

        self.assertGreaterEqual(sum(rank == 1 for rank in ranks.values()), 6, ranks)
        self.assertGreaterEqual(sum(rank <= 3 for rank in ranks.values()), 7, ranks)


if __name__ == "__main__":
    unittest.main()
