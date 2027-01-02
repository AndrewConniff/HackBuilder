# Business patterns

28 patterns found in Microsoft's customer stories. Each one is already mapped to the Foundry design patterns and to allowed resources.

## BP01

**Customer service desk.** A customer asks for help, and different teams own different answers.

- **Build with:** P04, P08, K2, M1, P17 (combination C3)
- **Resources:** foundry, managed-identity, monitor, storage, ai-search, container-apps
- **Data to make:** customers, cases, orders or contracts, policy articles
- **A person decides:** An employee approves refunds, credits and exceptions.
- **Measure:** Share of cases solved without a transfer
- **Hack idea:** Build a service desk that routes three kinds of request and asks a person before it gives money back.
- **Examples:** [Commerzbank](https://www.microsoft.com/en/customers/story/25676-commerzbank-ag-azure-ai-foundry-agent-service), [Banco Bradesco](https://www.microsoft.com/en/customers/story/25660-banco-bradesco-sa-azure-ai-foundry/), [BNY](https://www.microsoft.com/en/customers/story/27322-bny-microsoft-365-copilot), [Deutscher Maklerverbund](https://www.microsoft.com/en/customers/story/26598-demv-deutscher-maklerverbund-microsoft-foundry), [healow contact center](https://www.microsoft.com/en/customers/story/23912-healow-azure-ai-foundry), [Carvana](https://www.microsoft.com/en/customers/story/23952-carvana-azure-kubernetes-service/)
- **Picture:** `pattern-bp01`

## BP02

**Policy and procedure assistant.** Staff lose time looking for the right rule.

- **Build with:** P01, K2, K4, L1 (combination C2)
- **Resources:** foundry, managed-identity, monitor, storage, ai-search
- **Data to make:** policies, procedures, change log, site list
- **A person decides:** The policy owner approves each changed document.
- **Measure:** Time to find the right rule, and answers with a source
- **Hack idea:** Answer staff questions from 20 policies, always with the source, and say so when no rule exists.
- **Examples:** [Vylor](https://www.microsoft.com/en/customers/story/27512-vylor-microsoft-foundry), [Harris County](https://www.microsoft.com/en/customers/story/27102-tx-county-of-harris-microsoft-foundry), [Rumo](https://www.microsoft.com/en/customers/story/25656-rumo-microsoft-copilot-studio/), [Cancer Council Victoria](https://www.microsoft.com/en/customers/story/26341-cancer-council-victoria-microsoft-foundry), [Uniting NSW.ACT](https://www.microsoft.com/en/customers/story/24758-uniting-nsw-act-azure), [Bayer](https://www.microsoft.com/en/customers/story/25255-bayer-azure-phi)
- **Picture:** `pattern-bp02`

## BP03

**Claims and case triage.** Claims arrive in many forms and wait for someone to read them.

- **Build with:** P14, P02, P11, P17 (combination C4)
- **Resources:** foundry, managed-identity, monitor, storage, event-grid, functions
- **Data to make:** claims, policies or contracts, evidence files, limits
- **A person decides:** A handler decides every rejected, unclear or high-value claim.
- **Measure:** Minutes per claim, and claims sent to the right handler
- **Hack idea:** Read a new claim, check it against the cover, and prepare a payout or a question for a handler.
- **Take care:** Never let the agent reject a claim on its own.
- **Examples:** [DOMCURA](https://www.microsoft.com/en/customers/story/27007-domcura-microsoft-foundry), [Direct Pojišťovna](https://www.microsoft.com/en/customers/story/26862-direct-pojistovna-azure-document-intelligence-in-foundry-tools), [Gallagher](https://www.microsoft.com/en/customers/story/26479-gallagher-microsoft-foundry/), [UNIQA SEE](https://www.microsoft.com/en/customers/story/26467-uniqa-insurance-group-azure), [WTW Benefits](https://www.microsoft.com/en/customers/story/27598-willis-towers-watson-microsoft-foundry)
- **Picture:** `pattern-bp03`

## BP04

**Document intake.** People retype data from forms, invoices and certificates.

- **Build with:** P14, P02, P11 (combination C4)
- **Resources:** foundry, managed-identity, monitor, storage, event-grid, functions
- **Data to make:** incoming documents, field list, master records, exceptions
- **A person decides:** A person corrects every record that fails a check.
- **Measure:** Documents handled without retyping
- **Hack idea:** Turn 30 mixed documents into checked records, and explain each one that fails.
- **Examples:** [BNY](https://www.microsoft.com/en/customers/story/27322-bny-microsoft-365-copilot), [CSOP Asset Management](https://www.microsoft.com/en/customers/story/24963-csop-asset-management-azure-ai-foundry/), [Aon](https://www.microsoft.com/en/customers/story/27292-aon-microsoft-foundry), [UNIQA SEE](https://www.microsoft.com/en/customers/story/26467-uniqa-insurance-group-azure), [Körber](https://www.microsoft.com/en/customers/story/26966-koerber-azure), [NIQ](https://www.microsoft.com/en/customers/story/25893-niq-microsoft-foundry/)
- **Picture:** `pattern-bp04`

## BP05

**Troubleshooting assistant.** Technicians wait for the one expert who knows the machine.

- **Build with:** P08, K3, P17, L1 (combination C7)
- **Resources:** foundry, managed-identity, monitor, storage, ai-search, container-apps
- **Data to make:** equipment, fault codes, manuals, past repairs
- **A person decides:** A qualified technician confirms each step that affects safety.
- **Measure:** Time to the first correct fix
- **Hack idea:** Guide a technician from a fault code to the three most likely causes, with the manual page.
- **Take care:** Show safety steps first, exactly as the manual states them.
- **Examples:** [Rockwell Automation](https://www.microsoft.com/en/customers/story/27644-rockwell-automation-azure), [KUKA](https://www.microsoft.com/en/customers/story/24526-kuka-azure-ai-foundry-models), [Textron Aviation](https://www.microsoft.com/en/customers/story/23024-textron-aviation-azure-open-ai-service), [MEO](https://www.microsoft.com/en/customers/story/26174-meo-azure)
- **Picture:** `pattern-bp05`

## BP06

**Maintenance and work planning.** Work orders compete for people, parts and time.

- **Build with:** P10, P11, P17, K3 (combination C7)
- **Resources:** foundry, managed-identity, monitor, storage, ai-search, container-apps
- **Data to make:** assets, work orders, parts, crew skills, inspection results
- **A person decides:** A planner approves the plan before any order changes.
- **Measure:** Overdue work orders, and unplanned stops
- **Hack idea:** Propose next week's maintenance plan from open orders, skills and parts, for a planner to approve.
- **Examples:** [ABB](https://www.microsoft.com/en/customers/story/25697-abb-azure), [Sight Machine](https://www.microsoft.com/en/customers/story/26648-sight-machine-microsoft-foundry), [Omega 365](https://www.microsoft.com/en/customers/story/27672-omega-365-azure-openai-in-foundry-models), [Hancock Iron Ore](https://www.microsoft.com/en/customers/story/27229-hancock-iron-ore-microsoft-foundry), [AD Ports Group](https://www.microsoft.com/en/customers/story/25589-ad-ports-group-azure-ai-foundry)
- **Picture:** `pattern-bp06`

## BP07

**Order and quote preparation.** Requests arrive by email, and prices are put together by hand.

- **Build with:** P02, P11, K2, P17 (combination C3)
- **Resources:** foundry, managed-identity, monitor, storage, ai-search, container-apps
- **Data to make:** requests, price list, customer terms, stock
- **A person decides:** A seller approves discounts and the final quote.
- **Measure:** Time from request to quote, and quotes that needed correction
- **Hack idea:** Turn an email into a checked quote that follows the customer's terms.
- **Examples:** [Gallagher](https://www.microsoft.com/en/customers/story/26479-gallagher-microsoft-foundry/), [Deutscher Maklerverbund](https://www.microsoft.com/en/customers/story/26598-demv-deutscher-maklerverbund-microsoft-foundry), [The ODP Corporation](https://www.microsoft.com/en/customers/story/24030-the-odp-corporation-azure-ai-foundry), [Zones](https://www.microsoft.com/en/customers/story/27917-zones-microsoft-foundry), [Lifetime Products](https://www.microsoft.com/en/customers/story/27087-lifetime-products-microsoft-copilot-studio), [C.H. Robinson](https://www.microsoft.com/en/customers/story/19575-ch-robinson-azure-ai-studio)
- **Picture:** `pattern-bp07`

## BP08

**Product and service finder.** Customers leave because they cannot find what fits.

- **Build with:** P01, K2, M1, M2 (combination C8)
- **Resources:** foundry, managed-identity, monitor, storage, ai-search
- **Data to make:** products or services, stock or availability, reviews, preferences
- **A person decides:** The customer confirms before anything is added or booked.
- **Measure:** Searches that end in a choice
- **Hack idea:** Help a shopper choose from 200 products in a normal conversation, and remember what they like.
- **Examples:** [Ghassan Aboud Holding](https://www.microsoft.com/en/customers/story/26778-ghassan-aboud-holding-microsoft-foundry), [SK Telecom](https://www.microsoft.com/en/customers/story/25680-sk-telecom-azure-ai-foundry), [Premier League](https://www.microsoft.com/en/customers/story/25725-premier-league-azure-ai-foundry), [Miral](https://www.microsoft.com/en/customers/story/1752311260413528820-miral-azure-open-ai-service-other-unsegmented-en-united-arab-emirates), [Alaska Airlines](https://www.microsoft.com/en/customers/story/25850-alaska-airlines-azure-openai/), [CoStar Group](https://www.microsoft.com/en/customers/story/24028-costar-group-inc-azure-ai-foundry)
- **Picture:** `pattern-bp08`

## BP09

**Notes and report drafting.** Skilled people spend evenings writing notes.

- **Build with:** P02, P12, P17 (combination C5)
- **Resources:** foundry, managed-identity, monitor, storage, container-apps
- **Data to make:** raw notes or transcripts, report template, case facts
- **A person decides:** The author signs each note or report.
- **Measure:** Minutes per note, and corrections before signing
- **Hack idea:** Turn rough notes into a complete report in the house style, with open questions marked.
- **Take care:** The draft never adds a fact that is not in the notes.
- **Examples:** [CSOP Asset Management](https://www.microsoft.com/en/customers/story/24963-csop-asset-management-azure-ai-foundry/), [healow (Sunoh.ai)](https://www.microsoft.com/en/customers/story/24772-healow-azure), [Everstar](https://www.microsoft.com/en/customers/story/27410-everstar-foundry-models), [Wellington College Education (China)](https://www.microsoft.com/en/customers/story/26232-wellington-college-education-china-azure), [Assembly Software](https://www.microsoft.com/en/customers/story/23921-assembly-software-azure-ai-foundry), [The Salvation Army NZFTS](https://www.microsoft.com/en/customers/story/27760-the-salvation-army-nz-azure-openai-in-foundry-models)
- **Picture:** `pattern-bp09`

## BP10

**Expert knowledge search.** Know-how sits in thousands of reports that nobody can search.

- **Build with:** P01, K3, K5, E1 (combination C2)
- **Resources:** foundry, managed-identity, monitor, storage, ai-search
- **Data to make:** reports, projects, authors, access groups
- **A person decides:** The expert judges whether an old result still applies.
- **Measure:** Time to find earlier work, and work that was not repeated
- **Hack idea:** Search 100 technical reports with questions in plain language, and respect who may see what.
- **Examples:** [UCB](https://www.microsoft.com/en/customers/story/25625-ucb-azure), [Almirall](https://www.microsoft.com/en/customers/story/25322-almirall-azure-openai/), [SICK](https://www.microsoft.com/en/customers/story/27706-sick-ag-microsoft-foundry), [Square Enix](https://www.microsoft.com/en/customers/story/21034-square-enix-co-ltd-azure-ai-search), [Unity](https://www.microsoft.com/en/customers/story/1769469533256482338-unity-technologies-azure-open-ai-service-gaming-en-united-states), [Slovenské Elektrárne](https://www.microsoft.com/en/customers/story/26619-slovenske-elektrarne-microsoft-foundry)
- **Picture:** `pattern-bp10`

## BP11

**Conversation quality review.** Only a few calls or chats are ever checked.

- **Build with:** P09, P12, E2 (combination C6)
- **Resources:** foundry, managed-identity, monitor, storage, container-apps
- **Data to make:** transcripts, quality rules, customers, outcomes
- **A person decides:** A team lead reviews the examples. The result describes the service, not the employee.
- **Measure:** Conversations reviewed, and repeated problems found
- **Hack idea:** Check 40 transcripts against five service rules and find the three most common problems.
- **Take care:** Do not score or rank individual employees.
- **Examples:** [Carvana](https://www.microsoft.com/en/customers/story/23952-carvana-azure-kubernetes-service/), [CallRevu](https://www.microsoft.com/en/customers/story/25097-callrevu-azure-openai), [Skylark Group](https://www.microsoft.com/en/customers/story/23639-skylark-holdings-co-ltd-azure-ai-content-safety)
- **Picture:** `pattern-bp11`

## BP12

**Audit and compliance evidence review.** Evidence is spread over many files, and samples miss problems.

- **Build with:** P03, P12, P15 (combination C5)
- **Resources:** foundry, managed-identity, monitor, storage, container-apps
- **Data to make:** controls, evidence files, rules, earlier findings
- **A person decides:** An auditor or compliance officer signs every finding.
- **Measure:** Controls with complete evidence
- **Hack idea:** Check ten controls against their evidence from three sides, and list what is missing.
- **Examples:** [BNY Data & Analytics](https://www.microsoft.com/en/customers/story/27291-bny-azure-openai-in-foundry-models), [Everstar](https://www.microsoft.com/en/customers/story/27410-everstar-foundry-models), [Relativity](https://www.microsoft.com/en/customers/story/25991-relativity-azure-openai-in-foundry-models), [EisnerAmper](https://www.microsoft.com/en/customers/story/26018-eisneramper-microsoft-foundry/), [KPMG Clara AI](https://www.microsoft.com/en/customers/story/25353-kpmg-international-azure), [CARE](https://www.microsoft.com/en/customers/story/1782023295346525585-care-power-bi-nonprofit-en-united-states)
- **Picture:** `pattern-bp12`

## BP13

**Content production with review.** More content is needed than the team can write and check.

- **Build with:** P02, P12, P17 (combination C5)
- **Resources:** foundry, managed-identity, monitor, storage, container-apps
- **Data to make:** briefs, approved claims, brand rules, channels
- **A person decides:** An editor approves each item before it is published.
- **Measure:** Time from brief to approved text, and unsupported claims
- **Hack idea:** Write a campaign text from a brief, check each claim against approved facts, and wait for an editor.
- **Examples:** [Opella](https://www.microsoft.com/en/customers/story/27580-opella-microsoft-foundry), [Fashable](https://www.microsoft.com/en/customers/story/27637-fashable-foundry-agent-service), [Pacers Sports & Entertainment](https://www.microsoft.com/en/customers/story/23957-pacers-sports-and-entertainment-azure-ai-foundry), [Photon Education](https://www.microsoft.com/en/customers/story/26342-photon-education-microsoft-defender-for-cloud/), [Sinyi Realty](https://www.microsoft.com/en/customers/story/25738-sinyi-realty-azure-ai-foundry)
- **Picture:** `pattern-bp13`

## BP14

**Scheduling and shift filling.** An open shift or appointment takes ten calls to fill.

- **Build with:** P10, P11, P17 (combination C7)
- **Resources:** foundry, managed-identity, monitor, storage, ai-search, container-apps
- **Data to make:** shifts or slots, people, skills, rules, requests
- **A person decides:** A manager approves each change to the plan.
- **Measure:** Time to fill an open slot
- **Hack idea:** Find three rule-compliant ways to cover an open shift, for a manager to choose from.
- **Take care:** Check working-time and skill rules in code.
- **Examples:** [Wellstar Health System](https://www.microsoft.com/en/customers/story/27115-wellstar-health-system-microsoft-foundry), [Sight Machine](https://www.microsoft.com/en/customers/story/26648-sight-machine-microsoft-foundry), [Munich Fire Department](https://www.microsoft.com/en/customers/story/27907-munich-fire-department-microsoft-foundry), [SNÖ Hotels](https://www.microsoft.com/en/customers/story/25861-sno-hotels-dynamics-365-business-central/)
- **Picture:** `pattern-bp14`

## BP15

**Alarm and incident triage.** Hundreds of alarms arrive, and only a few matter.

- **Build with:** P14, P04, P03, P17 (combination C4)
- **Resources:** foundry, managed-identity, monitor, storage, event-grid, functions, container-apps
- **Data to make:** alarms, assets or systems, runbooks, earlier incidents
- **A person decides:** The operator decides each action.
- **Measure:** Time to find the alarm that matters
- **Hack idea:** Group 200 alarms into a few causes and show the matching runbook.
- **Take care:** The agent advises. It never controls equipment.
- **Examples:** [ABB](https://www.microsoft.com/en/customers/story/25697-abb-azure), [MEO](https://www.microsoft.com/en/customers/story/26174-meo-azure), [AEMO](https://www.microsoft.com/en/customers/story/27668-australian-energy-market-operator-limited-microsoft-foundry)
- **Picture:** `pattern-bp15`

## BP16

**Tutor and learning coach.** Learners wait for help, and teachers repeat themselves.

- **Build with:** P01, K1, M1, E3 (combination C1)
- **Resources:** foundry, managed-identity, monitor
- **Data to make:** course material, questions, learning goals
- **A person decides:** The teacher sets the material and the limits.
- **Measure:** Questions answered with the course material
- **Hack idea:** Build a tutor that asks leading questions from the course material and does not give the answer away.
- **Take care:** Use synthetic learners. Do not grade people automatically.
- **Examples:** [Terra Mater Studios](https://www.microsoft.com/en/customers/story/24004-terra-mater-studios-azure-ai-foundry), [Unity](https://www.microsoft.com/en/customers/story/1769469533256482338-unity-technologies-azure-open-ai-service-gaming-en-united-states), [Wellington College Education (China)](https://www.microsoft.com/en/customers/story/26232-wellington-college-education-china-azure), [The Cathedral College](https://www.microsoft.com/en/customers/story/27715-the-cathedral-college-azure-openai-in-foundry-models), [Photon Education](https://www.microsoft.com/en/customers/story/26342-photon-education-microsoft-defender-for-cloud/), [UC Chile](https://www.microsoft.com/en/customers/story/26054-puc-chile-azure-openai-in-foundry-models)
- **Picture:** `pattern-bp16`

## BP17

**Eligibility and application guide.** People give up because they do not know what they qualify for.

- **Build with:** P04, K2, P11, P17 (combination C3)
- **Resources:** foundry, managed-identity, monitor, storage, ai-search, container-apps
- **Data to make:** programs, rules, applications, required documents
- **A person decides:** A caseworker makes every decision about a person.
- **Measure:** Complete applications on the first try
- **Hack idea:** Ask five questions, explain which programs may fit and why, and list the missing documents.
- **Take care:** Explain the rule. Never announce a decision.
- **Examples:** [WTW Benefits](https://www.microsoft.com/en/customers/story/27598-willis-towers-watson-microsoft-foundry), [Czech Ministry of Labor and Social Affairs](https://www.microsoft.com/en/customers/story/25129-czech-republic-ministry-of-labor-and-social-affairs-azure-openai/), [YoungWilliams](https://www.microsoft.com/en/customers/story/23958-young-williams-azure-ai-agent-service), [Cancer Council Victoria](https://www.microsoft.com/en/customers/story/26341-cancer-council-victoria-microsoft-foundry)
- **Picture:** `pattern-bp17`

## BP18

**Trip and itinerary planner.** Planning one trip takes hours over many sites.

- **Build with:** P10, K3, M2, P17 (combination C7)
- **Resources:** foundry, managed-identity, monitor, storage, ai-search, container-apps
- **Data to make:** destinations, hotels or flights, prices, preferences
- **A person decides:** The traveler approves before anything is booked.
- **Measure:** Planning time per trip
- **Hack idea:** Plan a three-day trip within a budget, and change it when a flight is cancelled.
- **Examples:** [Miral](https://www.microsoft.com/en/customers/story/1752311260413528820-miral-azure-open-ai-service-other-unsegmented-en-united-arab-emirates), [Alpitour World](https://www.microsoft.com/en/customers/story/1766879961346806976-alpitour-world-azure-open-ai-service-other-en-italy), [Alaska Airlines](https://www.microsoft.com/en/customers/story/25850-alaska-airlines-azure-openai/), [Global Travel Collection](https://www.microsoft.com/en/customers/story/23943-global-travel-collection-azure-ai-foundry)
- **Picture:** `pattern-bp18`

## BP19

**Contract and document comparison.** Every contract is compared with the standard by hand.

- **Build with:** P03, K1, P12 (combination C5)
- **Resources:** foundry, managed-identity, monitor, storage, container-apps
- **Data to make:** contracts, standard clauses, risk rules
- **A person decides:** A lawyer or contract owner decides on each deviation.
- **Measure:** Time per contract, and deviations missed
- **Hack idea:** Compare a supplier contract with the standard and explain the five differences that matter.
- **Take care:** This is preparation for a lawyer, not legal advice.
- **Examples:** [White & Case](https://www.microsoft.com/en/customers/story/27870-white-and-case-azure), [Assembly Software](https://www.microsoft.com/en/customers/story/23921-assembly-software-azure-ai-foundry), [DraftWise](https://www.microsoft.com/en/customers/story/23918-draftwise-azure-ai-foundry/), [Relativity](https://www.microsoft.com/en/customers/story/25991-relativity-azure-openai-in-foundry-models)
- **Picture:** `pattern-bp19`

## BP20

**Product data enrichment.** Product data is incomplete, and every channel wants another format.

- **Build with:** P09, P11, P12 (combination C6)
- **Resources:** foundry, managed-identity, monitor, storage, container-apps
- **Data to make:** product records, attribute rules, images or labels, channel rules
- **A person decides:** A product owner approves changed claims and allergens.
- **Measure:** Complete product records
- **Hack idea:** Complete 50 product records, and mark each value that has no source.
- **Examples:** [NIQ](https://www.microsoft.com/en/customers/story/25893-niq-microsoft-foundry/), [Syndigo](https://www.microsoft.com/en/customers/story/27847-syndigo-microsoft-365-e7)
- **Picture:** `pattern-bp20`

## BP21

**Ask-your-data analyst.** Only specialists can get an answer from the data.

- **Build with:** P01, P11, P12 (combination C5)
- **Resources:** foundry, managed-identity, monitor, storage, container-apps, cosmos-db
- **Data to make:** business records, metric definitions, example questions
- **A person decides:** The data owner approves each metric definition.
- **Measure:** Questions answered without a specialist
- **Hack idea:** Answer ten questions about sales or operations, with the numbers calculated in code.
- **Take care:** The model explains. Code calculates.
- **Examples:** [BNY Data & Analytics](https://www.microsoft.com/en/customers/story/27291-bny-azure-openai-in-foundry-models), [SimCorp](https://www.microsoft.com/en/customers/story/26553-simcorp-azure), [WTW Radar](https://www.microsoft.com/en/customers/story/27492-willis-towers-watson-azure), [SICK](https://www.microsoft.com/en/customers/story/27706-sick-ag-microsoft-foundry), [Enhans](https://www.microsoft.com/en/customers/story/27587-enhans-azure), [BMW](https://www.microsoft.com/en/customers/story/25683-bmw-ag-azure)
- **Picture:** `pattern-bp21`

## BP22

**Supplier search and comparison.** Offers arrive in different formats and are hard to compare.

- **Build with:** P09, P03, P17 (combination C6)
- **Resources:** foundry, managed-identity, monitor, storage, container-apps
- **Data to make:** requirements, suppliers, offers, limits
- **A person decides:** A buyer approves every commitment.
- **Measure:** Time from request to shortlist
- **Hack idea:** Compare six offers on price, time and risk, and prepare questions for the best two.
- **Examples:** [Enhans](https://www.microsoft.com/en/customers/story/27587-enhans-azure), [Fashable](https://www.microsoft.com/en/customers/story/27637-fashable-foundry-agent-service)
- **Picture:** `pattern-bp22`

## BP23

**Research assistant.** Scientists and analysts read more than they discover.

- **Build with:** P10, K3, P12 (combination C7)
- **Resources:** foundry, managed-identity, monitor, storage, ai-search, container-apps
- **Data to make:** papers or reports, experiments, research questions
- **A person decides:** The researcher judges the evidence.
- **Measure:** Time to a sourced summary
- **Hack idea:** Plan a small literature review, run it on 50 synthetic papers, and grade the strength of the evidence.
- **Take care:** No clinical or safety conclusion without an expert.
- **Examples:** [UCB](https://www.microsoft.com/en/customers/story/25625-ucb-azure), [Astellas](https://www.microsoft.com/en/customers/story/26922-astellas-pharma-microsoft-foundry)
- **Picture:** `pattern-bp23`

## BP24

**Sales and proposal preparation.** Each proposal starts from an empty page.

- **Build with:** P02, K2, P12 (combination C2)
- **Resources:** foundry, managed-identity, monitor, storage, ai-search
- **Data to make:** accounts, past proposals, references, price rules
- **A person decides:** The account owner approves before it is sent.
- **Measure:** Hours per proposal
- **Hack idea:** Write the first version of a proposal from a request and the best earlier examples.
- **Examples:** [Aon (AonGPT)](https://www.microsoft.com/en/customers/story/25693-aon-plc-azure), [Armanino](https://www.microsoft.com/en/customers/story/27624-armanino-advisory-microsoft-foundry), [Fujitsu](https://www.microsoft.com/en/customers/story/21885-fujitsu-azure-ai-foundry), [Renuity](https://www.microsoft.com/en/customers/story/27528-renuity-azure)
- **Picture:** `pattern-bp24`

## BP25

**Quality deviation review.** Each deviation needs facts from several teams.

- **Build with:** P03, P15, P17 (combination C5)
- **Resources:** foundry, managed-identity, monitor, storage, container-apps
- **Data to make:** deviations, batches or products, test results, procedures
- **A person decides:** A quality manager decides on release and corrective action.
- **Measure:** Days per deviation
- **Hack idea:** Collect the facts for one deviation from three views and propose the likely cause.
- **Take care:** The agent never releases a batch or product.
- **Examples:** [Körber](https://www.microsoft.com/en/customers/story/26966-koerber-azure), [Catalent](https://www.microsoft.com/en/customers/story/27171-catalent-azure-openai-in-foundry-models), [Rockwell Automation](https://www.microsoft.com/en/customers/story/27644-rockwell-automation-azure)
- **Picture:** `pattern-bp25`

## BP26

**Employee help desk.** HR, IT and facilities answer the same questions every day.

- **Build with:** P04, K2, P17, L1 (combination C3)
- **Resources:** foundry, managed-identity, monitor, storage, ai-search, container-apps
- **Data to make:** policies, tickets, employees, assets
- **A person decides:** HR or IT approves each change to an account or record.
- **Measure:** Questions solved without a ticket
- **Hack idea:** Answer HR and IT questions, and open a complete ticket for the rest.
- **Take care:** Use synthetic employees. Keep personal topics for people.
- **Examples:** [Banco Bradesco](https://www.microsoft.com/en/customers/story/25660-banco-bradesco-sa-azure-ai-foundry/), [AUDI](https://www.microsoft.com/en/customers/story/24786-audi-ag-azure-ai-foundry), [Levi Strauss & Co.](https://www.microsoft.com/en/customers/story/26647-levi-strauss-and-co-microsoft-foundry), [The ODP Corporation](https://www.microsoft.com/en/customers/story/24030-the-odp-corporation-azure-ai-foundry), [AT&T](https://www.microsoft.com/en/customers/story/25679-at-and-t-azure/), [Square Enix](https://www.microsoft.com/en/customers/story/21034-square-enix-co-ltd-azure-ai-search)
- **Picture:** `pattern-bp26`

## BP27

**Photo and site inspection.** Photos and site reports pile up before anyone looks at them.

- **Build with:** P14, P02, P11, P17 (combination C4)
- **Resources:** foundry, managed-identity, monitor, storage, event-grid, functions
- **Data to make:** photos, sites or assets, defect types, reports
- **A person decides:** An inspector confirms each defect.
- **Measure:** Time from photo to work order
- **Hack idea:** Describe 20 inspection photos, classify the damage, and prepare work orders for an inspector.
- **Take care:** Use images without people, number plates or house numbers.
- **Examples:** [Hancock Iron Ore](https://www.microsoft.com/en/customers/story/27229-hancock-iron-ore-microsoft-foundry), [Manchester City Council](https://www.microsoft.com/en/customers/story/26194-manchester-city-council-microsoft-365-copilot)
- **Picture:** `pattern-bp27`

## BP28

**Handover summary.** Important details get lost when a shift or case changes hands.

- **Build with:** P02, P12, P17 (combination C5)
- **Resources:** foundry, managed-identity, monitor, storage, container-apps
- **Data to make:** events, open tasks, notes, people on duty
- **A person decides:** The person handing over confirms the summary.
- **Measure:** Open points that were missed
- **Hack idea:** Create a one-page handover from a day of notes, with open points first.
- **Examples:** [The Salvation Army NZFTS](https://www.microsoft.com/en/customers/story/27760-the-salvation-army-nz-azure-openai-in-foundry-models)
- **Picture:** `pattern-bp28`
