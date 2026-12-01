# Structured template renderer (development)
This module realizes the visual reference without the owner's CV contents. It accepts a reviewed private profile and a layout spec; layout never generates new factual prose.

    from scripts.structured_resume import export_structured
    spec = {
        "baseProfileVersion": profile["version"],
        "template": "classic-original",  # classic-ats, classic-extended, ats-minimal
        "locale": "ar-EG", "page": "A4", "fontPt": 11, "marginCm": 2,
        "identity": {"nameClaimId": "approved-name", "headlineClaimId": "approved-title"},
        "includeContact": False,
        "sections": [
            {"key": "summary", "claimIds": ["reviewed-summary"]},
            {"key": "expertise", "claimIds": ["reviewed-skill-1", "reviewed-skill-2"]},
            {"key": "experience", "claimIds": ["reviewed-work"]},
        ],
    }
    result = export_structured(profile, spec, private_output_dir, authorized=True)

Example IDs are placeholders, not career facts. Every selected ID must refer to reviewed exact text and evidence; contact fields require explicit opt-in and contact predicates. Preset classic-original permits optional two-column expertise grid, classic-ats and ats-minimal force a linear structure, classic-extended permits long sections. Page size, font, font size, margins, section order and colors are configurable within bounds. Arabic has actual RTL paragraphs, direction and localized headings; mixed-script native rendering still needs visual review. Word heading styles, a centered header and section rules are generated. Current outputs: DOCX/HTML/TXT/MD/JSON, and optional local PDF conversion for both renderers with allow_local_pdf=True. No automatic installation; visual acceptance remains separate. Actual native layout QA, actual hyperlinks, page breaks and commercial ATS support are not certified.

Opted-in exact contact URLs and emails now become actual DOCX/HTML hyperlinks when syntactically safe. No guessed target, no JavaScript/file links, no automatic network validation. Relationship targets are compared with the approved contact view. Unsafe or noncanonical strings remain visible as plain text for review.

PDF output checks now compare pypdf and optional Poppler default/raw/layout without reordering. Any extractor failure sets BLOCKED_ORDERED_EXTRACTION for ATS readiness; preserve the visual copy and suggest a separately verified linear DOCX when permitted by the employer. Passing one extractor does not establish compatibility with another.
