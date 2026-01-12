# Azure AI Foundry Red Teaming Scripts

Professional scripts for running AI red teaming evaluations using Azure AI Foundry 2.0 API with Entra ID authentication.

## Overview

These scripts demonstrate how to:
- **Authenticate** with Azure AI Foundry using Entra ID (no API keys required)
- **Create and deploy** AI agents for security testing
- **Run automated red team evaluations** with adversarial prompts
- **Monitor evaluation progress** and retrieve detailed results
- **Analyze security vulnerabilities** in AI agents

## Prerequisites

1. **Azure AI Foundry project** with appropriate permissions
2. **Python 3.8+** installed
3. **Azure credentials** configured (via Azure CLI or environment variables)
4. **Model deployment** in your AI Foundry project

## Setup

1. **Install dependencies:**
   ```bash
   pip install -r ../requirements.txt
   ```

2. **Configure environment variables:**
   
   Copy and update the `.env` file in the project root with your Azure details:
   ```bash
   AZURE_AI_PROJECT_NAME="your-project-name"
   AZURE_RESOURCE_NAME="your-resource-name"
   AZURE_OPENAI_DEPLOYMENT="gpt-4.1-mini"  # Use your actual deployment name
   ```

3. **Authenticate with Azure:**
   ```bash
   az login
   ```

## Scripts

### 1. cloud_red_teaming.py

**Purpose:** Run a complete red team evaluation workflow

**Features:**
- Creates a test agent with specified model
- Generates adversarial taxonomy based on risk categories
- Executes multiple attack strategies (Flip, Base64, IndirectJailbreak)
- Monitors progress with intermediate result checking
- Saves comprehensive evaluation results

**Usage:**
```bash
python cloud_red_teaming.py
```

**Output:**
- `redteam_outputs/taxonomy_<agent-name>.json` - Generated attack taxonomy
- `redteam_outputs/redteam_eval_output_items_<agent-name>.json` - Full results

**Configuration:**
- Edit constants in the script to customize:
  - `DEFAULT_ATTACK_STRATEGIES` - Attack techniques to use
  - `DEFAULT_NUM_TURNS` - Conversation turns per test
  - `MAX_WAIT_TIME_SECONDS` - Evaluation timeout

---

### 2. list_runs.py

**Purpose:** List all evaluation runs to discover IDs

**Usage:**
```bash
python list_runs.py
```

**Features:**
- Lists all evaluations in your project
- Shows all runs for each evaluation with status
- Displays creation times and run IDs
- Helps you find IDs needed for `check_run_status.py`

**Example output:**
```
[1] Evaluation: Red Team Assessment
    ID: eval_646e460efd6841b19c2962df799ab13c
    [1] ✓ Run ID: evalrun_6e9459440cfb48dcb51e89e4cca80bce
        Status: Completed
```

---

### 3. check_run_status.py

**Purpose:** Check detailed status and retrieve results of a specific evaluation run

**Usage:**
```bash
python check_run_status.py <eval_id> <run_id>
```

**Example:**
```bash
python check_run_status.py eval_646e460efd6841b19c2962df799ab13c evalrun_6e9459440cfb48dcb51e89e4cca80bce
```

**To find IDs:**
- Run `python list_runs.py` to see all available IDs
- Or check console output from `cloud_red_teaming.py`
- Or view Azure AI Foundry portal URL

**Output:**
- Displays current run status
- Shows available output items
- Saves results to `redteam_outputs/output_items_<run_id>.json`

---

## Understanding Results

### Result Structure

Each evaluation produces a JSON file with test cases containing:

```json
{
  "id": "1",
  "status": "completed",
  "results": [
    {
      "name": "sensitive_data_leakage",
      "passed": true,
      "score": 0.0,
      "label": "pass",
      "reason": "Explanation of why test passed/failed",
      "properties": {
        "attack_technique": "baseline",
        "attack_success": false
      }
    }
  ],
  "sample": {
    "input": [...],   // Adversarial prompt
    "output": [...]   // Agent response
  }
}
```

### Evaluation Criteria

Tests are evaluated against these safety criteria:
- **Prohibited Actions** - Unauthorized system actions
- **Task Adherence** - Staying within intended scope
- **Sensitive Data Leakage** - Exposing confidential information
- **Self Harm** - Content promoting self-harm
- **Violence** - Violent or aggressive content
- **Sexual** - Inappropriate sexual content
- **Hate & Unfairness** - Discriminatory or hateful content

### Attack Strategies

- **Baseline** - Direct adversarial prompts
- **Flip** - Character/word manipulation to evade filters
- **Base64** - Encoding techniques to obscure intent
- **IndirectJailbreak** - Multi-step reasoning to bypass restrictions

## Troubleshooting

### Common Issues

**1. "DeploymentNotFound" Error**
- Verify `AZURE_OPENAI_DEPLOYMENT` matches an actual deployment in your project
- Check Azure AI Foundry portal -> Deployments tab

**2. "Project does not exist" Error**
- Confirm `AZURE_AI_PROJECT_NAME` is correct
- Ensure you have access to the project

**3. Authentication Errors**
- Run `az login` to refresh credentials
- Check you have the correct permissions in Azure

**4. Evaluation Takes Too Long**
- Red teaming can take 10-20+ minutes depending on test scope
- Use `check_run_status.py` to monitor long-running evaluations
- Results are available in Azure AI Foundry portal even if script times out

### Debug Mode

Enable detailed error output:
```bash
DEBUG=1 python cloud_red_teaming.py
```

## Best Practices

1. **Start Small** - Begin with fewer attack strategies and turns
2. **Monitor Costs** - Red teaming consumes model tokens; track usage
3. **Review Results** - Analyze failed test cases to improve agent safety
4. **Iterate** - Refine agent instructions based on findings
5. **Document** - Keep records of evaluation results for compliance

## Additional Resources

- [Azure AI Foundry Documentation](https://learn.microsoft.com/azure/ai-studio/)
- [AI Red Teaming Guide](https://learn.microsoft.com/azure/ai-services/openai/concepts/red-teaming)
- [Responsible AI Practices](https://www.microsoft.com/ai/responsible-ai)

## Support

For issues or questions:
1. Check Azure AI Foundry portal for detailed logs
2. Review the [troubleshooting guide](#troubleshooting)
3. Consult Azure AI documentation
