from base64 import b64decode
from io import BytesIO
import json
import unittest
from unittest.mock import patch

from docx import Document
from openpyxl import Workbook
from werkzeug.datastructures import MultiDict

from app import app
from detector import CATEGORIES


class DetectionOptionsTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.headers = {"Origin": "http://localhost"}
        self.password = "test-password-2048"

    def process(self, lines=(), categories=(), *, rules="", upload=None, llm=False, instructions=""):
        if upload is None:
            source = Document()
            for line in lines:
                source.add_paragraph(line)
            stream = BytesIO()
            source.save(stream)
            upload = ("sample.docx", stream.getvalue())
        filename, original = upload
        data = MultiDict([
            ("document", (BytesIO(original), filename)),
            ("password", self.password),
            ("regexes", rules),
            ("llm_instructions", instructions),
        ])
        if categories is not None:
            data.add("category_selection", "1")
            for category in categories:
                data.add("categories", category)
        if llm:
            data.add("llm", "on")
        return self.client.post("/api/anonymize", headers=self.headers, data=data)

    def payload(self, response):
        self.assertEqual(response.status_code, 200, response.get_json())
        return response.get_json()

    def test_iban_only_and_exact_recovery(self):
        doc = Document()
        doc.add_paragraph("Nome: Giulia")
        doc.add_paragraph("Email: giulia@example.test")
        doc.add_paragraph("IBAN: IT00 A000 0000 0000 0000 0000 000")
        stream = BytesIO()
        doc.save(stream)
        original = stream.getvalue()
        with patch("detector.get_llm_terms") as ollama:
            result = self.payload(self.process(categories=["IBAN"], upload=("sample.docx", original), llm=True))
            ollama.assert_not_called()
        self.assertEqual(result["preview"], "Nome: Giulia\nEmail: giulia@example.test\nIBAN: [IBAN_001]")
        restored = self.client.post("/api/restore", headers=self.headers, data={
            "document": (BytesIO(b64decode(result["document"])), "masked.docx"),
            "recovery": (BytesIO(b64decode(result["recovery"])), "recupero.json"),
            "password": self.password,
        })
        self.assertEqual(restored.data, original)

    def test_name_parts_in_labeled_fields_and_prose(self):
        lines = ["Nome: Giulia", "Cognome: Verdi", "Cognome e nome: Verdi Giulia",
                 "Giulia Verdi ha telefonato."]
        first = self.payload(self.process(lines, ["NOME"]))["preview"]
        last = self.payload(self.process(lines, ["COGNOME"]))["preview"]
        self.assertEqual(first.splitlines(), [
            "Nome: [NOME_001]", "Cognome: Verdi", "Cognome e nome: Verdi [NOME_001]",
            "[NOME_001] Verdi ha telefonato.",
        ])
        self.assertEqual(last.splitlines(), [
            "Nome: Giulia", "Cognome: [COGNOME_001]", "Cognome e nome: [COGNOME_001] Giulia",
            "Giulia [COGNOME_001] ha telefonato.",
        ])

    def test_all_categories_match_the_legacy_default(self):
        lines = ["Nome: Giulia", "Email: giulia@example.test"]
        default = self.payload(self.process(lines, None))["preview"]
        selected = self.payload(self.process(lines, CATEGORIES))["preview"]
        self.assertEqual(default, "Nome: [PERSONA_001]\nEmail: [EMAIL_001]")
        self.assertEqual(selected, default)

    def test_excel_name_headers(self):
        book = Workbook()
        book.active.append(["Nome", "Cognome"])
        book.active.append(["Giulia", "Verdi"])
        stream = BytesIO()
        book.save(stream)
        result = self.payload(self.process(categories=["COGNOME"], upload=("sample.xlsx", stream.getvalue())))
        self.assertIn("colonna 1   Giulia", result["preview"])
        self.assertIn("colonna 2   [COGNOME_001]", result["preview"])

    def test_regex_only_preserves_the_label(self):
        result = self.payload(self.process(
            ["Pratica interna: PRAT-123456", "Nome: Giulia"],
            rules=r"^Pratica interna: (?P<value>PRAT-\d{6})$",
        ))
        self.assertEqual(result["preview"], "Pratica interna: [REGEX_1_001]\nNome: Giulia")

    def test_ollama_instructions_add_context_within_selected_categories(self):
        instructions = "I valori dopo «Matricola» sono identificativi dei dipendenti."
        lines = ["Matricola: MAT-123456", "Giulia Verdi ha telefonato.", "Riferimento FAKE-999"]
        proposals = [
            {"text": "MAT-123456", "category": "ALTRO"},
            {"text": "Giulia Verdi", "category": "PERSONA"},
            {"text": "FAKE", "category": "ALTRO"},
            {"text": "NEVER-991", "category": "ALTRO"},
        ]
        reply = json.dumps({"message": {"content": json.dumps({"entities": proposals})}}).encode()
        with patch("detector.build_opener") as opener:
            opener.return_value.open.return_value.__enter__.return_value.read.return_value = reply
            result = self.payload(self.process(lines, ["ALTRO"], llm=True, instructions=instructions))
        request = opener.return_value.open.call_args.args[0]
        prompt = json.loads(request.data)
        self.assertEqual(json.loads(prompt["messages"][1]["content"]), {
            "istruzioni": instructions, "documento": "\n".join(lines),
        })
        category = prompt["format"]["properties"]["entities"]["items"]["properties"]["category"]
        self.assertEqual(category["enum"], ["ALTRO"])
        self.assertEqual(result["preview"].splitlines(), [
            "Matricola: [ALTRO_001]", lines[1], lines[2],
        ])

    def test_ollama_instruction_limit_only_applies_when_enabled(self):
        with patch("detector.get_llm_terms") as ollama:
            result = self.process(["Nome: Giulia"], ["NOME"], llm=True, instructions="a" * 1001)
            self.assertEqual(result.status_code, 400)
            self.assertIn("1000", result.get_json()["error"])
            self.payload(self.process(["Nome: Giulia"], ["NOME"], instructions="a" * 1001))
            ollama.assert_not_called()

    def test_ollama_explicit_field_masks_free_text_and_preserves_the_label(self):
        lines = ["Stato: richiesta in lavorazione", "Nome: Giulia", "Altro: richiesta in lavorazione"]
        instructions = 'Anonimizza il campo "Stato" lasciando l’intestazione. Maschera il campo «Nome».'
        with patch("detector.get_llm_terms", return_value=[]):
            result = self.payload(self.process(lines, ["ALTRO"], llm=True, instructions=instructions))
            name_only = self.payload(self.process(lines, ["NOME"], llm=True, instructions=instructions))
            no_ollama = self.payload(self.process(lines, ["NOME"], instructions=instructions))
        self.assertEqual(result["preview"].splitlines(), ["Stato: [ALTRO_001]", *lines[1:]])
        self.assertEqual(name_only["preview"].splitlines()[0], lines[0])
        self.assertEqual(no_ollama["preview"].splitlines()[0], lines[0])

    def test_rejects_empty_options_and_invalid_or_slow_regex(self):
        self.assertEqual(self.process(["Test"]).status_code, 400)
        self.assertEqual(self.process(["Test"], ["INVALID"]).status_code, 400)
        invalid = self.process(["Test"], rules="[")
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("regex 1", invalid.get_json()["error"])
        slow = self.process(["a" * 200 + "!"], rules=r"^(a|aa)+$")
        self.assertEqual(slow.status_code, 400)
        self.assertIn("regex 1", slow.get_json()["error"])


if __name__ == "__main__":
    unittest.main()
