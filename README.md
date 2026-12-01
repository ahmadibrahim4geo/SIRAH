<div align="center">

# SIRAH | سِيرَة

### Smart Integrated Resume Authoring Hub
**المركز الذكي المتكامل لإنشاء السير الذاتية**

*Your Experience. Your Identity. Your Future.*

[العربية](README.ar.md) · [Master Plan](docs/SIRAH_MASTER_DEVELOPMENT_PLAN_v1.1.md) · [Roadmap](ROADMAP.md) · [Acceptance](docs/ACCEPTANCE_REPORT.md)

![Stage](https://img.shields.io/badge/Stage-Development-1F4E79)
![Principle](https://img.shields.io/badge/Principle-Evidence--First-1F4E79)

</div>

> Improve how professional facts are presented — never invent the facts themselves.

**Status:** Development checkpoint 3; not a production release. [Verified synthetic CI](https://github.com/ahmadibrahim4geo/SIRAH/actions/runs/46679599539): 29 Python + 14 Node tests passed, standalone rebuild and both package checksums passed for commit `41cc0a6`.

| Component | Current state |
| --- | --- |
| Governance, advisory and professional roles | Instructional core authored |
| Specialist skills | 29 instruction modules |
| Data models | 19 initial JSON schemas |
| Career profile and variants | Evidence-linked exact selection, versioned additions and confirmed correction |
| Job requirements | Explicit heading/bullet candidate extraction, reviewed matching and unknown gaps |
| Templates | Classic Professional Blue and ATS-minimal structured DOCX/HTML prototypes; configurable sections and optional expertise grid |
| Intake | Bounded TXT/MD/CSV/basic DOCX/raw XLSX; credential candidates; optional PDF/OCR and public GitHub metadata paths |
| Document export | Structured and linear DOCX/HTML/TXT/MD/JSON, structural checks; optional local PDF conversion (linear path; actual conversion not yet tested) |
| Standalone and full source packages | Builder and checksums verified in CI; native host tests pending |

## Workflow

Authorized inputs → scope and discovery → interactive advisory → evidence-linked career profile → master CV → independent job-specific variants → factual, language, ATS and output review.

## Start here

Read [SKILL.md](SKILL.md) for the framework or use [standalone instructions](packages/standalone/SIRAH.md) in a text-only assistant. Local tests: `python -m unittest discover -s tests -p 'test_*.py'` and `node --test tests/*.test.mjs`. See [local adapters](docs/LOCAL_ADAPTERS.md), [document export](docs/DOCUMENT_EXPORT.md), [structured templates](docs/STRUCTURED_TEMPLATES.md), and [execution workflows](core/executable-workflows.md). See [user guide](docs/USER_GUIDE.en.md), [tracker](docs/IMPLEMENTATION_TRACKER.md), [traceability](docs/REQUIREMENTS_TRACEABILITY.md) and [acceptance](docs/ACCEPTANCE_REPORT.md).

## Privacy and portability

No real CVs, contact details, private profiles, credentials or secrets in this public repository. User-confirmed claims are not independently verified. No commercial ATS score or hiring guarantee. Platform support is documented only after actual testing; no mandatory paid dependency. Project license and final release await owner approval. See [Security](SECURITY.md) and [Notice](NOTICE.md).

---

<div align="center">SIRAH — سِيرَة</div>
