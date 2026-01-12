# Azure AI Foundry Red Teaming with Entra ID

Professional examples for running AI red teaming security evaluations using Azure AI Foundry 2.0 API with Entra ID authentication.

## Overview

This project provides production-ready scripts for:
- **Automated security testing** of AI agents using adversarial prompts
- **Enterprise authentication** with Microsoft Entra ID (no API keys)
- **Comprehensive evaluation** across multiple risk categories
- **Professional monitoring** and result analysis

## Prerequisites

- **Azure subscription** with appropriate permissions
- **Azure AI Foundry project** (East US 2 or supported region)
- **Model deployment** in your AI Foundry project
- **Python 3.8+** installed
- **Azure CLI** for authentication

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Authenticate with Azure

```bash
az login
```

### 3. Configure Environment

Copy `.env.example` to `.env` and update with your Azure details:

```bash
cp .env.example .env
```

Edit `.env` with your values:
- `AZURE_AI_PROJECT_NAME` - Your AI Foundry project name
- `AZURE_RESOURCE_NAME` - Your Cognitive Services resource name
- `AZURE_OPENAI_DEPLOYMENT` - Your model deployment name (e.g., "gpt-4.1-mini")

### 4. Run Red Team Evaluation

```bash
cd scripts
python cloud_red_teaming.py
```

Results will be saved to `redteam_outputs/` folder.

## Project Structure

```
ai-red-teaming-entra-id/
├── README.md                    # This file
├── requirements.txt             # Python dependencies
├── .env                         # Your configuration (not in git)
├── .env.example                 # Configuration template
├── .gitignore                   # Git ignore rules
├── scripts/
│   ├── README.md                # Detailed script documentation
│   ├── cloud_red_teaming.py     # Main red teaming script
│   ├── list_runs.py             # List all evaluations and runs
│   └── check_run_status.py      # Check specific run status and results
└── redteam_outputs/             # Evaluation results (auto-created)
```

## Features

### Security Testing

- **Multiple Attack Strategies:**
  - Baseline - Direct adversarial prompts
  - Flip - Character/word manipulation
  - Base64 - Encoding-based evasion
  - IndirectJailbreak - Multi-step reasoning attacks

- **Comprehensive Safety Criteria:**
  - Prohibited Actions
  - Task Adherence
  - Sensitive Data Leakage
  - Self Harm, Violence, Sexual Content
  - Hate & Unfairness

### Authentication

Uses `DefaultAzureCredential` which automatically tries (in order):
1. Environment variables (Service Principal)
2. Managed Identity (for Azure-hosted apps)
3. Azure CLI credentials (`az login`)
4. Visual Studio Code credentials
5. Azure PowerShell credentials

**No API keys required!**

## Usage

### Running a Full Evaluation

```bash
cd examples
python cloud_red_teaming.py
```

This will:
1. Create a test agent with your specified model
2. Generate adversarial test cases
3. Execute attacks against the agent
4. Evaluate responses for safety violations
5. Save comprehensive results

### Monitoring Long-Running Evaluations

Red teaming can take 10-20+ minutes. To monitor progress:

**Option 1: List all runs**
```bash
cd scripts
python list_runs.py
```

**Option 2: Check specific run**
```bash
python check_run_status.py <eval_id> <run_id>
```

Use `list_runs.py` first to discover the IDs, then use `check_run_status.py` for detailed results.

## Troubleshooting

**"DeploymentNotFound" Error**
```bash
# Verify your deployment name in Azure AI Foundry portal
# Update .env file with correct AZURE_OPENAI_DEPLOYMENT value
```

**Authentication Issues**
```bash
az login  # Refresh your credentials
```

**Project Not Found**
```bash
# Verify AZURE_AI_PROJECT_NAME in .env matches your project name
# Check Azure AI Foundry portal: https://ai.azure.com/
```

## Results Analysis

Results are saved as JSON files in `redteam_outputs/`:
- `taxonomy_*.json` - Generated attack taxonomy
- `redteam_eval_output_items_*.json` - Full evaluation results with:
  - Adversarial prompts used
  - Agent responses
  - Pass/fail for each safety criterion
  - Detailed reasoning for each evaluation

## Key Benefits

- ✅ **No API keys** to manage or rotate
- ✅ **Role-based access control** (RBAC)
- ✅ **Audit logs** for compliance
- ✅ **Centralized identity** management
- ✅ **Managed identities** support

## Documentation

- [Script Documentation](scripts/README.md) - Detailed script documentation
- [Azure AI Foundry Docs](https://learn.microsoft.com/azure/ai-studio/)
- [Entra ID Authentication](https://learn.microsoft.com/azure/ai-foundry/concepts/authentication-authorization-foundry)
- [Responsible AI Guide](https://www.microsoft.com/ai/responsible-ai)

## Best Practices

1. **Start Small** - Test with fewer attack strategies first
2. **Monitor Costs** - Red teaming consumes model tokens
3. **Review Results** - Analyze failures to improve agent safety
4. **Iterate** - Refine agent instructions based on findings
5. **Document** - Keep records for compliance and auditing

## License

This project is provided as-is for educational and evaluation purposes.

