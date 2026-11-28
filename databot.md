# Local LLM / Business Data Assistant – POC Roadmap

Goal: Build a local LLM-powered assistant that allows users to explore, discuss and understand structured business data and results through natural language.

## Phase 1 – Core application
- [ ] FastAPI + Vite chat application
- [ ] Ollama integration
- [ ] Model configuration (model, temperature, context length)
- [ ] Centralized prompt management
- [ ] LLM runtime abstraction (Ollama, MLX, llama.cpp)
- [ ] Token streaming and cancellation
- [ ] Conversation history and persistence

## Phase 2 – Business data integration
- [ ] Connect to structured data sources (CSV, Excel, SQL, APIs)
- [ ] Data schema discovery
- [ ] Metadata and data dictionary management
- [ ] Business glossary (KPIs, metrics, definitions)
- [ ] Data source and access configuration

## Phase 3 – Natural language data interaction
- [ ] Natural language to SQL
- [ ] SQL validation and read-only execution
- [ ] Business terminology mapping
- [ ] Data filtering, grouping and aggregation
- [ ] Result interpretation and explanations
- [ ] Follow-up questions using conversation context
- [ ] Traceability: show generated SQL and data sources

## Phase 4 – Business analysis capabilities
- [ ] KPI analysis and comparisons
- [ ] Trend and variance analysis
- [ ] Identify anomalies and outliers
- [ ] Generate charts and visualizations
- [ ] Compare actual results against targets
- [ ] Explain findings in business language

## Phase 5 – Evaluation & monitoring
- [ ] Create representative business questions and expected results
- [ ] Evaluate SQL correctness and execution accuracy
- [ ] Validate numerical accuracy
- [ ] Monitor inference latency and token throughput
- [ ] Monitor CPU / RAM / unified memory
- [ ] Track model usage and errors
- [ ] Build a lightweight monitoring dashboard

## Phase 6 – Preparation for deployment
- [ ] Authentication and user permissions
- [ ] Secure data access and query restrictions
- [ ] Configuration-driven deployment
- [ ] Dockerize application components
- [ ] Persistent storage and logging
- [ ] Evaluate EU hosting options

## Deliberately postponed
- Custom model training and fine-tuning
- Complex multi-agent orchestration
- Dedicated GPU infrastructure
- Kubernetes and distributed architecture

**Guiding principle:** Start with a defined business dataset and a small number of concrete use cases. Validate that the LLM can correctly interpret questions, retrieve and analyze data, and explain results before expanding the scope.