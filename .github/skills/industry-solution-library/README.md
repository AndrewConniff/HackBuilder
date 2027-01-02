# Industry solution library

Version 1.0.0, 1 January 2027. Works with `foundry-agent-patterns` 1.1.0 or later, in the same skills folder.

## What is inside

| Content | Amount | Where |
| --- | --- | --- |
| Industries and sectors | 11 and 35, the same names as `microsoft_industry_verticals.csv` | `references/industries/` |
| Business types and teams | 220, with other names for each | `references/business-types.md` |
| Business patterns | 28, mapped to the design patterns | `references/business-patterns.md` |
| Azure workloads | 15, reworked for the allowed resources | `references/workloads.md` |
| Customer stories | 108 with links. 93 name Foundry or its models, 15 do not | `references/industries/` |
| Picture sets | 294, each in two sizes | `assets/images/` |

## Test it

```text
python .github/skills/industry-solution-library/scripts/tests/test_library.py
```

It needs Python 3.10 or later. Pillow is needed only to add photos.

## Good to know

- Pictures are drawings, not photos. They are composed from Microsoft Fluent Emoji artwork (MIT licence).
- Three industries have no Skillable industry yet: Education, Professional & Business Services, and Nonprofit.
- 30 business types are only a nearest match, for example farms, restaurants and builders. The lookup says so.
- No Foundry customer story was found for Defense & Intelligence.
