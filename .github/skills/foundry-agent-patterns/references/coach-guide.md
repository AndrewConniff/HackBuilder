# Fill the coach guide from a pattern page

Coach pages use five fixed sections. Everything they need is on the pattern page.

| Coach page section | Take it from |
| --- | --- |
| Build this | The page's first line, and its portal or code steps as short goals |
| Sample prompts | Test prompts, with the expected results |
| Agent instructions | Agent instructions, complete, with every placeholder filled |
| Done when | Done when |
| Fast track | The exact portal steps, then the first test prompt and its result |

Also put "If a team is stuck" and the failure test under **Fast track**, for the coach only.

## Fit it into the hack

| Page | Minutes | Library pages |
| --- | --- | --- |
| 00 Secure foundation | 40 | B1, T1 |
| 01 Build the agent | 40 | B2 and the first role of the chosen pattern |
| 02 Ground it | 40 | K1 or K2, then the pattern's other roles |
| 03 Bonus: tools and hardening | 30 | One of P17, E1, L1 or M2, then B4 |

- At most six steps per challenge. Move the rest to the coach's fast track.
- Indexing and role assignments take time. Start them at the end of the challenge before, or provide them ready-made.
- Learners get goals, hints and links. Coaches get answers, instructions and exact clicks.

## hack-spec.json

- `agent.instructions`: the filled instructions of the main agent.
- `tests`: one `lookup`, one `count`, one `absent` and one `behavior` test. Base the absent and behavior tests on the
  page's own test prompts.
- Calculate every expected count or total from the data files. Never ask a model for it.

## Evidence for the suitability review

Keep these for each pattern: the pinned version number, the results of all test prompts, the failure test, and one trace.
