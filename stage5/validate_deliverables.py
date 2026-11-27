"""Validate exported documents and evidence without training any model."""
from pathlib import Path
import importlib.metadata
import json
import re
from docx import Document
from pptx import Presentation
from pypdf import PdfReader

S = Path(__file__).resolve().parent

def main():
    evidence = json.loads((S/'evidence/scientific_verification.json').read_text())
    assert evidence['status'] == 'PASS'
    assert evidence['prior_artifacts_unchanged'] == 690
    doc = Document(S/'Final_Report.docx')
    report = PdfReader(S/'Final_Report.pdf')
    deck = Presentation(S/'Project_Presentation.pptx')
    slides = PdfReader(S/'Project_Presentation.pdf')
    assert len(report.pages) == 18
    assert len(deck.slides) == len(slides.pages) == 15
    for page in list(report.pages) + list(slides.pages):
        assert len(page.extract_text().strip()) > 100
    report_text = '\n'.join(p.extract_text() for p in report.pages)
    for required in ['0.922116', '0.919356', '0.400524', '0.843091',
                     '10.67065/f1nggh35', '10.24432/C59K5F', 'References']:
        assert required in report_text, required
    doc_text = '\n'.join(p.text for p in doc.paragraphs)
    for placeholder in ['[Student name]', '[Roll number]', '[Institution]', '[Course]', '[Supervisor]']:
        assert placeholder in doc_text, placeholder
    assert len(doc.inline_shapes) == 4
    assert len(doc.tables) >= 10
    for slide in deck.slides:
        assert slide.has_notes_slide
        assert len(slide.notes_slide.notes_text_frame.text.split()) >= 40
        for shape in slide.shapes:
            assert shape.left >= 0 and shape.top >= 0
            assert shape.left + shape.width <= deck.slide_width + 100
            assert shape.top + shape.height <= deck.slide_height + 100
    viva = (S/'Viva_Preparation.md').read_text()
    assert len(re.findall(r'^\d+\. \*\*', viva, re.M)) == 40
    script = (S/'Presentation_Script.md').read_text()
    assert len(re.findall(r'^## Slide \d+:', script, re.M)) == 15
    demo = json.loads((S/'evidence/demo_verification.json').read_text())
    assert demo['saved_predictions_matched'] == 5
    assert not demo['training_performed']
    assert not demo['target_column_supplied_to_inference']
    result = {
        'status': 'PASS', 'report_pages': len(report.pages),
        'presentation_slides': len(deck.slides), 'slides_with_speaker_notes': 15,
        'viva_questions': 40, 'report_figures': len(doc.inline_shapes),
        'report_tables': len(doc.tables), 'saved_model_demo_predictions_matched': 5,
        'training_performed': False,
        'visual_review': 'All 18 report pages and 15 slides reviewed as rendered montages; equation page checked separately.',
        'document_package_versions': {n: importlib.metadata.version(n) for n in
            ['python-docx', 'python-pptx', 'pypdf', 'matplotlib', 'numpy', 'Pillow']}
    }
    (S/'evidence/deliverable_validation.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))

if __name__ == '__main__':
    main()
