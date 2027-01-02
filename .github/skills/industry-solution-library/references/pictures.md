# Pictures

## What is allowed

| Source | Use in the web app and in GitHub | Why |
| --- | --- | --- |
| Pictures in this library | Yes | Composed from Microsoft Fluent Emoji artwork, MIT licence. Keep the licence file with them. The artwork was collected from the public Iconify copy of the set. |
| Photos from Microsoft Brand Central | After you check the photo's own terms | Add them with `add_photo.py`. Each photo needs an approver. |
| Microsoft 365 stock images | No | Microsoft allows them inside Microsoft 365 documents, not as separate files on a website. [Terms](https://support.microsoft.com/en-gb/office/foundations-experiences/what-am-i-allowed-to-use-premium-creative-content-for) |
| Pictures from customer stories | No | They belong to the customers. |

## AI-generated pictures

The photos in this library were made with AI (Microsoft 365 Copilot). They show no real people, companies or brands, and
each is recorded with its source and approver in `data/photos.json`. This must always be declared:

- `apply_images.py` and `photos.py use` write `AI-GENERATED.txt` beside the pictures in the scenario app. The app then
  shows a footer saying the pictures are AI-generated. The file is removed when no AI picture is left, for example after
  every slot was replaced with an approved real photo (`add_photo.py`).
- `package_skillable.py` and the drafts add an "About the pictures" section to the repository README and the instruction
  READMEs, and `LICENSE-NOTES.md` carries the source, the approver and the CELA reminder.
- Never remove the declaration while an AI picture is in use. Confirm with CELA that AI-generated pictures may be
  published before a public upload.

## Slots in the web app

| Slot | File | Filled with |
| --- | --- | --- |
| Top of the workspace page | `hero.webp` | The business type, else the sector, else the industry |
| Story section | `story.webp` | The business pattern |
| Sign-in page | `signin.webp` | The industry |
| Agent page | `agent.webp` | The sector |

Without an industry, every slot shows the generic business set. The pictures are decoration, so their alternative text stays empty.

## Add an approved photo

```text
python scripts/add_photo.py <picture-key> <photo file> --source "Brand Central, asset <number>" --licence "<the terms shown with the photo>" --approved-by "<name>"
```

The photo then replaces the artwork for that key. Search words for Brand Central:

| Industry | Look for |
| --- | --- |
| Financial Services | bank branch meeting; financial adviser with tablet; payment at a counter |
| Healthcare / Life Sciences | hospital corridor; nurse at a workstation; laboratory bench |
| Manufacturing & Mobility | factory line; technician with tablet; car workshop |
| Retail & Consumer Goods | store aisle; stock room scanner; online order packing |
| Media & Communications | studio control room; network engineer; content team at a table |
| Energy & Resources | wind turbines; control room; field engineer with helmet |
| Government | city hall service desk; public office meeting; emergency operations room |
| Education | classroom with laptops; campus library; research lab |
| Professional & Business Services | consulting workshop; law office meeting; accountant at a desk |
| Hospitality & Travel | hotel reception; airport terminal; train platform |
| Nonprofit | volunteers packing boxes; community event; field project |
| Generic (default) | modern office; team around a laptop; video meeting |
