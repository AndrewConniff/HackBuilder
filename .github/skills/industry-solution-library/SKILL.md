---
name: industry-solution-library
description: >
  Fast index for the start of a Foundry hack: 220 business types, 11 industries, 28 business patterns from Microsoft
  customer stories, 15 Azure workloads reworked for the allowed resources, and ready pictures for the web app. Use when
  a new scenario starts, when someone names an industry or kind of business, when a story or challenge outline is
  needed, or when the web app needs pictures. Do not search the web for these first.
---

# Industry solution library

Look up first, then assemble, then write. Everything needed to start a hack is in one local index.

## Start of a scenario

```text
python .github/skills/industry-solution-library/scripts/find.py --request <request.json>
```

The answer is one build sheet. Pass it on. Nobody needs to repeat the lookup.

| Part of the sheet | Who uses it | For |
| --- | --- | --- |
| `business`, `askTheUser` | Conductor | The industry, and what the user must confirm |
| `story` | Requirements and story writer | Situation, data to make, who decides, what good looks like |
| `challenges` | Challenge writer | The four pages, each with its pattern pages |
| `architecture`, `deployment` | Architecture and Bicep | Design patterns, resources, template, settings, missing modules |
| `pictures` | Application | One picture for each slot |
| `customerStories` | Story writer | Up to three real examples with links |

Use `--pattern BP05` when the user prefers another business pattern. The sheet lists the next best three.

## Pictures

`build_starter.py` runs `apply_images.py` for every scenario with a web app. It fills four slots and the story text.
Without an industry, the generic business set is used. To change them later:

```text
python .github/skills/industry-solution-library/scripts/apply_images.py generated-scenarios/<slug> "<words>"
```

Only the pictures in this library, or photos added with `add_photo.py`, may be used. Never use Microsoft 365 stock images
or pictures from customer stories. Details: [pictures.md](references/pictures.md).

## Photos

Every scenario gets four photos automatically: its own business, its story, its industry, and its sector or a neutral
office. The build sheet says what each one shows in `picturesShow`, so there is no need to open the files. To use another photo:

```text
python .github/skills/industry-solution-library/scripts/photos.py find "<words>"
python .github/skills/industry-solution-library/scripts/photos.py use <photo> <hero|story|signin|agent> generated-scenarios/<slug>
```

All photos and what they show: [photo-index.md](references/photo-index.md). They are AI-generated, and the app,
the READMEs and the licence notes must say so: see [AI-generated pictures](references/pictures.md#ai-generated-pictures).

## Rules

- The allowed-resource policy wins over every page here.
- Read every line in `askTheUser`. A nearest match or a missing Skillable industry is a question for the user, not a guess.
- Customer stories are examples. Never use a customer's name, logo or numbers for the company in the hack.
- A result in a story was reported by that customer. Do not promise it to anyone.
- Write the story in your own words, from the sheet and the brief. Learner pages get goals, never answers.

## Read more only when needed

[Index](references/index.md), [business types](references/business-types.md),
[business patterns](references/business-patterns.md), [workloads](references/workloads.md),
[pictures](references/pictures.md)

## Keep it current

The architecture pages have update dates. Check them together with the pattern library:

```text
python .github/skills/foundry-agent-patterns/scripts/check_sources.py --root .github/skills/industry-solution-library run --scenario <slug>
```

Customer stories show no update dates. They were read on the date in `sources/manifest.json`.
