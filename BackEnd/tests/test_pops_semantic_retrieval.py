import os
import unittest
from pathlib import Path

import numpy as np

from app.modules.pops.embeddings import LocalEmbedder
from app.modules.pops.processing import chunk_text, extract_docx_text


@unittest.skipUnless(
    os.getenv("RUN_POP_MODEL_TESTS") == "1",
    "Set RUN_POP_MODEL_TESTS=1 to run local model retrieval validation.",
)
class TestPopsSemanticRetrieval(unittest.TestCase):
    def test_queries_rank_the_expected_company_pop_first(self):
        documents = sorted((Path(__file__).parents[2] / "arquivos").glob("*.docx"))
        embedder = LocalEmbedder()
        vectors_by_document = {}

        for document in documents:
            chunks = chunk_text(extract_docx_text(document.read_bytes()))
            vectors_by_document[document.name] = embedder.embed_documents(chunks)

        queries = {
            "avaliação 360 feedback e desempenho dos colaboradores":
                "POP_01_Avaliacao_360.docx",
            "índice de prontidão para promoção IPP travas de elegibilidade e mobilidade funcional":
                "POP_02_Carreira_Promocoes_IPP.docx",
            "rituais corporativos alinhamento planejamento reconhecimento "
            "acompanhamento de metas cultura Culture OS":
                "POP_03_Cultura_Rituais.docx",
            "controle de presença apuração de absenteísmo tratamento de "
            "justificativas e escala disciplinar":
                "POP_04_Ponto_Faltas_Disciplinar.docx",
        }

        for question, expected in queries.items():
            query = np.asarray(embedder.embed_query(question))
            scores = {
                name: max(
                    float(np.dot(query, vector) / (np.linalg.norm(query) * np.linalg.norm(vector)))
                    for vector in vectors
                )
                for name, vectors in vectors_by_document.items()
            }
            with self.subTest(question=question):
                self.assertEqual(max(scores, key=scores.get), expected)


if __name__ == "__main__":
    unittest.main()
