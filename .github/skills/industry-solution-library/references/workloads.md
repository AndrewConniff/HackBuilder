# Azure workloads, reworked for the allowed resources

15 designs from the Azure Architecture Center. "Replace" shows what HackBuilder's resource policy does not allow, and what to use instead.

## W01

**[Basic agent chat](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/architecture/basic-microsoft-foundry-chat)** (Microsoft's page, updated 2026-12-03)

- **Microsoft uses:** Foundry, Azure Container Registry, Azure AI Search
- **Keep:** Foundry, Azure Container Registry, Azure AI Search
- **Build as:** C2, with P01, K2, M1
- **Note:** Fits almost as it is. This is the best starting point for a hack.

| Replace | With | Why |
| --- | --- | --- |
| Search tier of your choice | AI Search Basic, or S1 | Free and larger tiers are not allowed |

## W02

**[Baseline agent chat for production](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/architecture/baseline-microsoft-foundry-chat)** (Microsoft's page, updated 2026-08-18)

- **Microsoft uses:** Foundry Agent Service, Application Gateway, Virtual Network, Private Link, Azure Firewall, Azure DNS, Azure Storage
- **Keep:** Foundry Agent Service, Azure Storage
- **Build as:** C2, with P01, K2, B4
- **Note:** Explain the production version to the customer, and build the basic version in the hack.

| Replace | With | Why |
| --- | --- | --- |
| Application Gateway, firewall and DNS | Container Apps with HTTPS and sign-in | Network services are not on the allowed list |
| Private endpoints and virtual network | Managed identity, role-based access and no keys | Private networking is denied for hacks |
| Standard agent setup | Basic agent setup | Standard is only for a security review that requires it |

## W03

**[Workflow automation with several agents](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/idea/multiple-agent-workflow-automation)** (Microsoft's page, updated 2026-08-18)

- **Microsoft uses:** App Service, Container Apps, Foundry, Azure Cosmos DB, Container Registry
- **Keep:** Container Apps, Foundry, Azure Cosmos DB, Container Registry
- **Build as:** C3, with P08, P10, P15, P17

| Replace | With | Why |
| --- | --- | --- |
| App Service website | The shared web app on Container Apps | The starter app already exists |
| Cosmos DB for plans and history | Blob case file (P15), or Cosmos DB NoSQL up to 4,000 RU/s | One store is enough for a hack |

## W04

**[Document classification](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/architecture/automate-document-classification-durable-functions)** (Microsoft's page, updated 2026-06-03)

- **Microsoft uses:** Durable Functions, Azure Cosmos DB, Azure Storage, Service Bus, App Service, Document Intelligence, Azure AI Search, Foundry
- **Keep:** Azure Storage, Document Intelligence, Azure AI Search, Foundry
- **Build as:** C4, with P14, P02, P11, K2

| Replace | With | Why |
| --- | --- | --- |
| Service Bus and Durable Functions | Event Grid and one Function on Flex Consumption | Fewer parts for the same result |
| Cosmos DB for metadata | JSON files in the same Storage account | One store is enough for a hack |
| App Service | The shared web app on Container Apps | The starter app already exists |

## W05

**[Call center analysis](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/architecture/call-center-openai-analytics)** (Microsoft's page, updated 2026-12-04)

- **Microsoft uses:** Blob Storage, Foundry Models, Azure Speech, Azure Language, Content Understanding, Power BI
- **Keep:** Blob Storage, Foundry Models, Azure Speech, Content Understanding
- **Build as:** C6, with P09, P12, E2
- **Note:** Start from transcripts. Add speech only if the brief asks for it.

| Replace | With | Why |
| --- | --- | --- |
| Power BI reports | A results page in the web app | Keeps the hack inside Azure and needs no extra licence |
| Real recordings | Synthetic transcripts | No personal data in a hack |

## W06

**[Information from mixed content](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/idea/multi-modal-content-processing)** (Microsoft's page, updated 2026-02-14)

- **Microsoft uses:** Container Apps, Foundry, Azure Cosmos DB, Blob Storage, Container Registry, Power BI
- **Keep:** Container Apps, Foundry, Blob Storage, Container Registry
- **Build as:** C4, with P14, P02, P11, P17

| Replace | With | Why |
| --- | --- | --- |
| Cosmos DB for results | JSON files in the same Storage account | One store is enough for a hack |
| Power BI | A results page in the web app | No extra licence |

## W07

**[Insights from conversations](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/idea/unlock-insights-from-conversational-data)** (Microsoft's page, updated 2026-08-18)

- **Microsoft uses:** Storage, Content Understanding, SQL Database, App Service, Agent Framework, Azure Cosmos DB, Container Registry, Foundry
- **Keep:** Storage, Content Understanding, Agent Framework, Container Registry, Foundry
- **Build as:** C6, with P09, P12, M1

| Replace | With | Why |
| --- | --- | --- |
| SQL Database | JSON files with totals calculated in code | SQL Database is not on the allowed list |
| App Service | The shared web app on Container Apps | The starter app already exists |
| Cosmos DB for chat history | Foundry conversations (M1) | The service already keeps them |

## W08

**[Search by content and metadata](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/architecture/search-blob-metadata)** (Microsoft's page, updated 2026-12-08)

- **Microsoft uses:** Blob Storage, Table Storage, Azure AI Search
- **Keep:** Blob Storage, Table Storage, Azure AI Search
- **Build as:** C2, with P01, K2, K4, K5
- **Note:** Fits as it is. Use the metadata for filters by audience.

| Replace | With | Why |
| --- | --- | --- |
| Second index source in Table Storage | Metadata on each blob, when there are only a few fields | Simpler to explain |

## W09

**[RAG design and evaluation](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/rag/rag-solution-design-and-evaluation-guide)** (Microsoft's page, updated 2026-12-08)

- **Microsoft uses:** Guide without fixed services
- **Keep:** Chunking, search and evaluation steps
- **Build as:** C2, with K2, K3, E1, E5
- **Note:** Use it to explain why an answer was wrong: the chunk, the search or the instructions.

| Replace | With | Why |
| --- | --- | --- |
| Evaluation in Azure Machine Learning | Foundry evaluations (E1, E5) | Machine Learning workspaces are denied |

## W10

**[Plant assistant on machine data](https://learn.microsoft.com/en-us/azure/architecture/guide/iot/agentic-ai-for-the-solution)** (Microsoft's page, updated 2026-11-16)

- **Microsoft uses:** Foundry, read-only MCP tools, Azure Data Explorer or Fabric eventhouse
- **Keep:** Foundry, read-only tools
- **Build as:** C7, with P08, K3, P11
- **Note:** Keep its best idea: the agent sees only a few read-only tools, never the database.

| Replace | With | Why |
| --- | --- | --- |
| Data Explorer or Fabric | Synthetic readings in Blob Storage or Cosmos DB | Neither is on the allowed list |
| Real machines | Simulated readings, loaded in stages | No physical devices in a hack |

## W11

**[Image processing](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/idea/intelligent-apps-image-processing)** (Microsoft's page, updated 2026-08-04)

- **Microsoft uses:** Content Understanding, Azure Functions, Event Grid, Blob Storage, Azure Cosmos DB for NoSQL
- **Keep:** Content Understanding, Azure Functions, Event Grid, Blob Storage
- **Build as:** C4, with P14, P02, P11, P17
- **Note:** Fits well. Functions must run on Flex Consumption.

| Replace | With | Why |
| --- | --- | --- |
| Cosmos DB for results | JSON files in the same Storage account | One store is enough for a hack |

## W12

**[Video analysis](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/architecture/analyze-video-computer-vision-machine-learning)** (Microsoft's page, updated 2026-11-03)

- **Microsoft uses:** Blob Storage, Machine Learning, Data Lake Storage, Azure Vision, Custom Vision, Logic Apps, Microsoft Fabric, Power BI
- **Keep:** Blob Storage
- **Build as:** C4, with P14, P02, P17
- **Note:** Use photos instead of video for a three-hour hack.

| Replace | With | Why |
| --- | --- | --- |
| Machine Learning and Custom Vision | A few still images and Content Understanding | Machine Learning is denied, and training takes too long |
| Fabric and Power BI | A results page in the web app | Not on the allowed list |

## W13

**[Many agents at scale](https://learn.microsoft.com/en-us/azure/architecture/solution-ideas/articles/ai-agents-at-scale)** (Microsoft's page, updated 2026-12-08)

- **Microsoft uses:** Foundry, Azure AI Search, Azure OpenAI, Azure Managed Redis, Application Insights, Azure Monitor, NAT Gateway
- **Keep:** Foundry, Azure AI Search, Application Insights, Azure Monitor
- **Build as:** C3, with P04, P18, T3
- **Note:** Teach the idea with three specialists: find the right agent first, then load only that one.

| Replace | With | Why |
| --- | --- | --- |
| Managed Redis cache | No cache, and a small number of agents | Redis is not on the allowed list |
| NAT Gateway | Nothing | Network services are denied |

## W14

**[Gateway in front of models](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/generative-ai-gateway)** (Microsoft's page, updated 2026-12-08)

- **Microsoft uses:** Azure API Management, several model deployments
- **Keep:** Azure API Management
- **Build as:** C3, with P18, T3, B4
- **Note:** Use it only when limits or costs per team are the topic of the hack.

| Replace | With | Why |
| --- | --- | --- |
| Premium gateway with private network | API Management Consumption, Developer or BasicV2 | Only these tiers are allowed |

## W15

**[Event-driven architecture](https://learn.microsoft.com/en-us/azure/architecture/guide/architecture-styles/event-driven)** (Microsoft's page, updated 2026-11-17)

- **Microsoft uses:** Event producers, channels and consumers
- **Keep:** Event Grid, Service Bus, Functions
- **Build as:** C4, with P14
- **Note:** One event type and one consumer are enough to teach it.

| Replace | With | Why |
| --- | --- | --- |
| Event Hubs or Kafka | Event Grid, or Service Bus Basic or Standard | Event Hubs is not on the allowed list |
