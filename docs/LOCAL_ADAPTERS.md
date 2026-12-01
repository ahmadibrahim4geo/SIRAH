# Local source adapters — development implementation

Use only with explicit consent, in a private workspace. The Python adapter has no automatic network calls or installs. For example, from the repository root, in a local Python interpreter:

    from adapters.local_sources import inventory
    report = inventory(r"D:\Examples\Certificates", authorized=True, recursive=True)

The return value contains private extracted text and relative locators: do not print into shared logs or commit it. Input files are read-only. UTF-8 TXT/MD/CSV, basic DOCX body text and raw XLSX cells are supported by bounded parsers; DOCX headers, links and visual ordering, XLSX styles/date interpretation and formula semantics need separate review. Optional pypdf is not installed automatically. Scanned PDF/images without an authorized OCR capability are BLOCKED. Structured credential and skill candidate adapters retain pending status. A separate opt-in public GitHub metadata adapter reads one explicitly specified repository; it does not execute code or establish candidate competence. The live network path is not yet tested. No claim of hostile-file sandboxing; use isolated OS environment for untrusted documents. File-system race resistance against concurrent hostile modification is not guaranteed.

Run tests: python -m unittest discover -s tests -p 'test_*.py'.
