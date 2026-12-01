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

**Status:** Initial development checkpoint; not a production release.

| Component | Current state |
| --- | --- |
| Governance, advisory and professional roles | Instructional core authored |
| Specialist skills | 29 instruction modules |
| Data models | 19 initial JSON schemas |
| Career profile and variants | Limited deterministic evidence-linked prototype |
| Job requirements | Reviewed links and unknown gaps; not automated semantic extraction |
| Templates | Classic Professional Blue and ATS-minimal specs; basic HTML prototype |
| Standalone | Self-contained text instructions; host tests pending |
| Native extraction / DOCX / PDF / OCR / integrations | Not yet implemented or tested |

## Workflow

Authorized inputs → scope and discovery → interactive advisory → evidence-linked career profile → master CV → independent job-specific variants → factual, language, ATS and output review.

## Start here

Read [SKILL.md](SKILL.md) for the framework or use [standalone instructions](packages/standalone/SIRAH.md) in a text-only assistant. Local prototype tests: `node --test tests/core-evidence.test.mjs` (Node test execution not yet verified in this checkpoint). See [user guide](docs/USER_GUIDE.en.md), [tracker](docs/IMPLEMENTATION_TRACKER.md), [traceability](docs/REQUIREMENTS_TRACEABILITY.md) and [acceptance](docs/ACCEPTANCE_REPORT.md).

## Privacy and portability

No real CVs, contact details, private profiles, credentials or secrets in this public repository. User-confirmed claims are not independently verified. No commercial ATS score or hiring guarantee. Platform support is documented only after actual testing; no mandatory paid dependency. Project license and final release await owner approval. See [Security](SECURITY.md) and [Notice](NOTICE.md).

---

<div align="center">SIRAH — سِيرَة</div>
