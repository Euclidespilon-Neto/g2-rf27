import unittest
from pathlib import Path

from app.modules.pops.embeddings import LocalEmbedder
from app.modules.pops.processing import chunk_text, extract_docx_text


class FakeEmbeddingModel:
    def __init__(self):
        self.inputs = []

    def embed(self, documents):
        self.inputs.extend(documents)
        return ([float(index), 1.0] for index, _ in enumerate(documents))


class TestPopsProcessing(unittest.TestCase):
    def test_extracts_text_from_company_pops(self):
        pop_directory = Path(__file__).parents[2] / "arquivos"
        documents = sorted(pop_directory.glob("*.docx"))

        self.assertEqual(len(documents), 4)
        for document in documents:
            with self.subTest(document=document.name):
                text = extract_docx_text(document.read_bytes())
                self.assertGreater(len(text), 100)

    def test_rejects_invalid_docx(self):
        with self.assertRaisesRegex(ValueError, "DOCX válido"):
            extract_docx_text(b"invalid document")

    def test_chunks_text_with_overlap_and_limits(self):
        text = "um dois tres quatro cinco seis sete oito nove dez"
        chunks = chunk_text(text, max_chars=20, overlap=5)

        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 20 for chunk in chunks))
        self.assertIn("quatro", chunks[0])
        self.assertIn("quatro", chunks[1])

    def test_rejects_invalid_chunk_sizes(self):
        with self.assertRaises(ValueError):
            chunk_text("conteudo", max_chars=10, overlap=10)

    def test_local_embedder_adds_model_prefixes(self):
        model = FakeEmbeddingModel()
        embedder = LocalEmbedder(model)

        vectors = embedder.embed_documents(["conteudo do POP"])
        query_vector = embedder.embed_query("como registrar uma falta?")

        self.assertEqual(vectors, [[0.0, 1.0]])
        self.assertEqual(query_vector, [0.0, 1.0])
        self.assertEqual(
            model.inputs,
            ["passage: conteudo do POP", "query: como registrar uma falta?"],
        )


if __name__ == "__main__":
    unittest.main()
