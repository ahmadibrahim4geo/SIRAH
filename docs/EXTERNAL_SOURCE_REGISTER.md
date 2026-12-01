# External source register — preliminary
Prior session inspected four skill files directly: [vignzpie/resume-agent-skills](https://github.com/vignzpie/resume-agent-skills) (profile separation, MIT stated in skill frontmatter), [varunr89/resume-tailoring-skill](https://github.com/varunr89/resume-tailoring-skill) (truth-preserving branching questions), [chasey-myagi/resume-agent-skill](https://github.com/chasey-myagi/resume-agent-skill) (stage gates, MIT stated in skill frontmatter), [rendercv/rendercv-skill](https://github.com/rendercv/rendercv-skill) (content/design/locale separation).
Decision: ACCEPT_METHOD only; no copied code, install or integration. License-file, pinned revision and dependency audits remain NOT_RUN. RenderCV, Reactive Resume, OpenResume, JSON Resume, ESCO, O*NET, W3C Arabic Layout, Agent Skills, Impeccable and Skill Atlas remain references/candidates, not verified dependencies. Do not claim exhaustive discovery.

## License-file follow-up
Read LICENSE directly via GitHub connector; observed blob IDs (not dependency pins):
| Repository | Observed license | Blob |
|---|---|---|
| vignzpie/resume-agent-skills | MIT | 688dd0a0c19e5dac208818b8a2a1bc1b44bf12c3 |
| varunr89/resume-tailoring-skill | MIT | 723471e792fddf869a0732cfece982f41bc560c7 |
| chasey-myagi/resume-agent-skill | MIT | ba32a1b773d2f8d687cf366b78893517a61ace20 |
| rendercv/rendercv | MIT | c3611e888bbcace7e551a0aeb6a319a55a669e66 |
| reactive-resume/reactive-resume | MIT | 474c93d9dc3f213c2fd6d735162777f6e9022021 |
| pbakaus/impeccable | Apache-2.0 | bb3f6d23b1f8025514a62a12b51b47d73e3c9aa9 |
| rendercv/rendercv-skill | LICENSE path not found | unknown |
| jsonresume/resume-schema | LICENSE path not found | unknown |

Decision remains methodological reference only; no code copied, dependency installed, or license inferred from missing file. Full dependency, security, revision and alternative review pending.

## Further source review — 2026-12-01
| Plan ID | Directly inspected material / revision evidence | Decision and limits |
|---|---|---|
| EXT-01 | agentskills/agentskills README blob 247e4a18e908d3bf27092f886f25c2515d84ecbc | ACCEPT_METHOD: progressive disclosure and named skill folder. README states Apache-2.0 code and CC-BY-4.0 docs; no code copied. |
| EXT-07 | https://www.open-resume.com/resume-parser | ACCEPT_METHOD: actual PDF extraction diagnostics; no commercial ATS score, no external resume upload. Not benchmarked against OpenResume. |
| EXT-09 | https://jsonresume.org/docs/guides/schema | ADAPT: original loss-preserving pending intake; JSON Resume uses draft-07, SIRAH internal draft-2020-12 remains separate. No claim of full schema conversion. |
| EXT-13 | https://agentskillsatlas.com/skills/ and https://agentskillsatlas.com/docs/writing-effective-skills/ | DISCOVERY_REFERENCE: focus, triggers and source verification; not an exhaustive catalog search. |
| EXT-14 | Meowdicine/codex-job-search-skills-template skills/ats-resume-tailor/SKILL.md blob cb231e12abcd379f214415be4b8c13cc85be9286 | ACCEPT_METHOD: private baseline, hard gates, independent application variants; reject automatic workspace searches beyond authorization and fixed keyword counts. No copy/install. |
| EXT-15 | NoahMustafa/open-resume-agent skills/tailor.md blob 8ed7186a711d8386f0fa095b3b12b19933697741 | ACCEPT_METHOD: reviewed module selection and provenance; reject compulsory executables, heuristically inferred identity or mandatory one-page limit. No copy/install. |
| EXT-16 | JayRHa/agent-skills resume-writer/SKILL.md blob b02af698126c7673547a429995ad445bdde7a51a | ADAPT: clear skills sections and relevant wording; REJECT ATS-pass promises, infer-the-rest guidance and pressure to quantify. MIT stated in frontmatter, full LICENSE not verified; no copy/install. |
| EXT-17 | https://www.w3.org/International/alreq/ and https://www.w3.org/International/articles/inline-bidi-markup/index.en | ACCEPT_METHOD: genuine bidi direction and actual rendered checks; not a guarantee of PDF extraction. |

Remaining references EXT-06/08/10/11/12 and full transitive or license audits are not prerequisites for the original dependency-free core: DEFER external code incorporation, no external code bundled. Optional native tools are distro-provided in disposable CI only. No inferred license for unverified material. No claim of exhaustive discovery or reuse permission.
