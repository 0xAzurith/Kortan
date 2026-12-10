# Komponenten Dritter

Kortan selbst steht unter der GNU GPLv3 (siehe [LICENSE](LICENSE)). Es bündelt die
folgenden Bibliotheken und Daten; alle Lizenzen sind mit der GPLv3 vereinbar
(MIT, BSD, Apache-2.0, LGPL-3.0, PSF).

| Komponente | Zweck | Lizenz |
|---|---|---|
| [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) (ONNX-Export von [Xenova](https://huggingface.co/Xenova/multilingual-e5-small)) | KI-Modell für die semantische Suche | MIT |
| [Qt 6](https://www.qt.io/) / [PySide6](https://doc.qt.io/qtforpython-6/) | Benutzeroberfläche | LGPL-3.0 (dynamisch gelinkt, austauschbar im Programmordner) |
| [LanceDB](https://github.com/lancedb/lancedb), [Lance](https://github.com/lancedb/lance) | Vektor-Datenbank | Apache-2.0 |
| [Apache Arrow / pyarrow](https://arrow.apache.org/) | Datenformat für LanceDB | Apache-2.0 |
| [ONNX Runtime](https://onnxruntime.ai/) | Ausführung des KI-Modells | MIT |
| [Hugging Face tokenizers](https://github.com/huggingface/tokenizers) | Zerlegung von Text für das Modell | Apache-2.0 |
| [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) / [PDFium](https://pdfium.googlesource.com/pdfium/) | PDF lesen und für die Texterkennung rendern | Apache-2.0 / BSD-3-Clause |
| [python-docx](https://github.com/python-openxml/python-docx) | Word-Dateien lesen | MIT |
| [openpyxl](https://foss.heptapod.net/openpyxl/openpyxl) | Excel-Dateien lesen | MIT |
| [PyWinRT](https://github.com/pywinrt/pywinrt) | Zugriff auf die Windows-Texterkennung | MIT |
| [NumPy](https://numpy.org/), [Pillow](https://python-pillow.org/) | Rechnen, Bildverarbeitung | BSD-3-Clause / MIT-CMU |
| [Python](https://www.python.org/) | Laufzeitumgebung | PSF-2.0 |

Die Texterkennung selbst ist Teil von Windows 10/11 (`Windows.Media.Ocr`) und wird
nicht mitgeliefert.

Diese Datei wird mit installiert (Installationsordner von Kortan). Die
vollständigen Lizenztexte stehen auf den verlinkten Projektseiten.
