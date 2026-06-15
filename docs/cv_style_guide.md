# CV Style Guide

Status: Draft v0.1

This guide defines the visual and editorial style that future renderers should follow.

The current target is a sober Harvard-style CV rendered with LaTeX. The renderer owns layout; the LLM only fills approved content slots from validated profile data and CV plans.

## Principles

- Keep the CV readable for recruiters and defensible for technical managers.
- Prefer a clean CV over a compressed one-page CV when evidence needs room; the default maximum is two pages unless a job portal or recruiter explicitly requires one.
- Use a fixed template and macros instead of model-generated layout.
- Use spacing intentionally so sections breathe without looking padded.
- Use bold only for role-relevant keywords, not for decoration.
- Preserve evidence discipline: no unsupported claims, no inflated ownership, no unnecessary skills inventory.

## Page And Typography

Default visual target:

- page size: letterpaper;
- font family: LaTeX default serif unless a future template changes it;
- body font: compact but readable;
- margins: tight enough for technical evidence, not cramped;
- links: hidden borders, visible readable text;
- color: black text with a light gray section rule.

The style may use a slightly compact body font as long as the CV remains readable after PDF export.

## Header

The header should be centered and contain:

- candidate name in large bold uppercase or profile-provided display form;
- location, email, and phone on the first contact line;
- portfolio, GitHub, and LinkedIn on the second contact line when useful.

Do not include:

- photo;
- age;
- national ID;
- exact street address;
- marital status;
- visible target role by default.

## Sections

Section order is profile-policy driven. The template must not hardcode one universal order.

Recommended section labels:

- `Education`;
- `Academic Projects` when all selected projects are academic;
- `Academic & Technical Projects` when academic and personal/portfolio projects are mixed;
- `Experience`;
- `Technical Skills`;
- `Languages`.

Each section should use:

- modest vertical space before the label;
- bold section label;
- thin horizontal rule;
- small space after the rule before content.

## Education Entries

Education entries should use a two-column visual rhythm:

```text
INSTITUTION                                      Location
Program or credential                           Dates/status
```

Guidelines:

- institution in bold;
- program or credential in italic;
- location right-aligned;
- dates/status right-aligned;
- use expected graduation when applicable;
- keep certificate programs visually consistent with degree entries.

## Project Entries

Project entries should usually contain:

```text
Project context
Project title
Stack or role-relevant methods
Bullets
```

Project context examples:

- `Academic team project`;
- `Self-initiated technical project`;
- `Instituto Tecnologico de Costa Rica, Power Electronics course project`;
- `Portfolio project`.

Guidelines:

- project title in bold;
- stack/method line in small italic or regular text depending on template;
- stack should be filtered, not a dump of every library used;
- contextual libraries should appear when the JD or project evidence makes them useful, not by default;
- bullets should open with purpose or result before deep technical detail;
- validate role-critical keywords through `CVPlan` before bolding them.

## Experience Entries

Experience entries should use the same two-column rhythm as education:

```text
ORGANIZATION                                    Location
Role                                            Dates/status
```

Guidelines:

- include experience only when it strengthens the target role narrative;
- reduce older or less relevant experience instead of forcing it into every CV;
- use role-specific variants for recurring experience bullets;
- keep bullets concrete and evidence-backed.

## Bullet Style

Strong bullets usually include:

- action;
- what was built or done;
- method/tool;
- purpose;
- validation, result, or evidence;
- connection to the target role when natural.

Avoid:

- generic employability language;
- tool lists without purpose;
- unexplained jargon;
- unsupported metrics;
- model/framework explanations that read like documentation instead of CV evidence.

## Spacing

Spacing is part of the style contract. The renderer should use named layout policy values instead of one-off hardcoded spacing.

Useful spacing patterns:

- modest space before each section;
- small space after the section rule;
- small space between education entries;
- larger space before the project section when the header/education block is dense;
- compact `itemize` settings for technical bullets;
- controlled item spacing so bullets remain readable.

The existing preferred style uses explicit `\vspace` values to improve reading flow. The future renderer should preserve that idea through `layout_policy.yaml`.

## Bold Keyword Policy

Bold should be selective.

Good bold candidates:

- JD-required skills supported by evidence;
- track-critical methods;
- validation concepts when relevant to the job;
- role-specific project outcomes.

Avoid:

- bolding entire bullets;
- bolding every tool in a stack;
- bolding contextual libraries unless the JD or project evidence justifies them;
- bolding terms only because they sound impressive.

## Skills Section

The skills section should be filtered by:

- JD requirements;
- selected track;
- selected projects;
- evidence references;
- candidate-specific skill policy.

It should not become an inventory of every library, framework, or course tool the candidate has touched. Contextual libraries can still be included when the job description asks for them or when they are central to selected project evidence.

## Anti-Patterns

- Letting an LLM generate raw LaTeX layout.
- Changing margins per CV without policy.
- Adding unrequested ML libraries to Skills by default.
- Over-compressing to force one page.
- Using many projects superficially instead of fewer projects with stronger evidence.
- Treating group projects as weak by default.
- Presenting academic projects as employment.
