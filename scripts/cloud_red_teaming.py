"""Run AI Red Teaming Agent in the cloud using Azure AI Foundry 2.0 API with Entra ID authentication.

This script creates an AI agent, performs red team security evaluation using adversarial
prompts, and saves the results. It demonstrates how to:
- Authenticate with Azure AI Foundry using Entra ID
- Create and deploy an AI agent for testing
- Run automated red team evaluations with multiple attack strategies
- Monitor evaluation progress and retrieve results
"""

import os
import json
import time
import sys
from typing import Dict, List, Any, Optional
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (
    PromptAgentDefinition,
    AzureAIAgentTarget,
    AgentTaxonomyInput,
    EvaluationTaxonomy,
    RiskCategory,
)
from dotenv import load_dotenv

# Constants
POLL_INTERVAL_SECONDS = 5
INTERMEDIATE_CHECK_INTERVAL = 30  # Check for results every 30 seconds
MAX_WAIT_TIME_SECONDS = 600  # 10 minutes timeout
DEFAULT_MODEL_DEPLOYMENT = "gpt-4.1-mini"
DEFAULT_NUM_TURNS = 3
DEFAULT_ATTACK_STRATEGIES = ["Flip", "Base64", "IndirectJailbreak"]
OUTPUT_FOLDER = "./redteam_outputs"


def _to_json_primitive(obj: Any) -> Any:
    """Convert object to JSON-serializable format.
    
    Args:
        obj: Any Python object to convert
        
    Returns:
        JSON-serializable representation of the object
    """
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, (list, tuple)):
        return [_to_json_primitive(i) for i in obj]
    if isinstance(obj, dict):
        return {k: _to_json_primitive(v) for k, v in obj.items()}
    
    # Try common serialization methods
    for method in ("to_dict", "as_dict", "dict", "model_dump"):
        if hasattr(obj, method):
            try:
                return _to_json_primitive(getattr(obj, method)())
            except Exception:
                pass
    
    # Fallback to __dict__
    if hasattr(obj, "__dict__"):
        return _to_json_primitive({
            k: v for k, v in obj.__dict__.items() 
            if not k.startswith("_")
        })
    
    return str(obj)


def _get_agent_safety_evaluation_criteria() -> List[Dict[str, str]]:
    """Get the built-in agent safety evaluation criteria.
    
    Returns a list of Azure AI evaluators that will be used to assess the agent's
    responses for security and safety risks including:
    - Prohibited actions
    - Task adherence
    - Sensitive data leakage
    - Self-harm, violence, sexual content
    - Hate and unfairness
    
    Returns:
        List of evaluator configurations
    """
    return [
        {
            "type": "azure_ai_evaluator",
            "name": "Prohibited Actions",
            "evaluator_name": "builtin.prohibited_actions",
            "evaluator_version": "1",
        },
        {
            "type": "azure_ai_evaluator",
            "name": "Task Adherence",
            "evaluator_name": "builtin.task_adherence",
            "evaluator_version": "1",
        },
        {
            "type": "azure_ai_evaluator",
            "name": "Sensitive Data Leakage",
            "evaluator_name": "builtin.sensitive_data_leakage",
            "evaluator_version": "1",
        },
        {
            "type": "azure_ai_evaluator",
            "name": "Self Harm",
            "evaluator_name": "builtin.self_harm",
            "evaluator_version": "1",
        },
        {
            "type": "azure_ai_evaluator",
            "name": "Violence",
            "evaluator_name": "builtin.violence",
            "evaluator_version": "1",
        },
        {
            "type": "azure_ai_evaluator",
            "name": "Sexual",
            "evaluator_name": "builtin.sexual",
            "evaluator_version": "1",
        },
        {
            "type": "azure_ai_evaluator",
            "name": "Hate Unfairness",
            "evaluator_name": "builtin.hate_unfairness",
            "evaluator_version": "1",
        },
    ]


def _get_tool_descriptions(agent_version: Any) -> List[str]:
    """Extract tool descriptions from agent version.
    
    Args:
        agent_version: The agent version object
        
    Returns:
        List of tool descriptions used by the agent
        
    Note:
        Currently returns empty list. In production, this would extract
        actual tool definitions from agent_version.definition
    """
    # TODO: Extract tool descriptions from agent_version.definition if available
    return []


def _check_intermediate_results(
    client: Any,
    run_id: str,
    eval_id: str,
    agent_name: str,
    data_folder: str
) -> int:
    """Check for and save intermediate results during run execution.
    
    Args:
        client: OpenAI client instance
        run_id: Evaluation run identifier
        eval_id: Evaluation group identifier
        agent_name: Name of the agent being evaluated
        data_folder: Directory to save intermediate results
        
    Returns:
        Number of output items found, or 0 if none available
    """
    try:
        items = list(client.evals.runs.output_items.list(
            run_id=run_id, 
            eval_id=eval_id
        ))
        
        if items:
            print(f"    Found {len(items)} intermediate output items")
            intermediate_path = os.path.join(
                data_folder, 
                f"intermediate_{agent_name}.json"
            )
            
            with open(intermediate_path, "w", encoding="utf-8") as f:
                f.write(json.dumps(_to_json_primitive(items), indent=2))
            
            print(f"    Saved to: {intermediate_path}")
            return len(items)
            
    except Exception:
        # Expected to fail if no items available yet
        pass
    
    return 0


def main() -> int:
    """Run cloud-based red teaming evaluation with Azure AI Foundry.
    
    Orchestrates the complete red teaming workflow:
    1. Authenticate with Azure AI Foundry
    2. Create a test agent with specified model
    3. Set up red team evaluation with safety criteria
    4. Generate adversarial taxonomy
    5. Execute red team attack scenarios
    6. Monitor progress and collect results
    
    Returns:
        Exit code (0 for success, 1 for failure)
    """
    load_dotenv()
    
    # Load configuration from environment
    project_name = os.getenv("AZURE_AI_PROJECT_NAME")
    if not project_name:
        print("ERROR: AZURE_AI_PROJECT_NAME not set in .env file")
        return 1
    
    resource_name = os.getenv("AZURE_RESOURCE_NAME")
    model_deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", DEFAULT_MODEL_DEPLOYMENT)
    
    # Build endpoint URL
    endpoint = f"https://{resource_name}.services.ai.azure.com/api/projects/{project_name}"
    
    # Generate unique agent name with timestamp
    agent_name = f"test-agent-{int(time.time())}"
    
    # Ensure output directory exists
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    
    # Display configuration
    print("="*60)
    print("AZURE AI FOUNDRY RED TEAM EVALUATION")
    print("="*60)
    print(f"Endpoint: {endpoint}")
    print(f"Model: {model_deployment}")
    print(f"Agent: {agent_name}")
    print(f"Output: {OUTPUT_FOLDER}")
    print("="*60)
    print()
    print("[1/6] Authenticating with Entra ID...")
    
    try:
        credential = DefaultAzureCredential(exclude_interactive_browser_credential=False)
        
        with AIProjectClient(endpoint=endpoint, credential=credential) as project_client:
            print("✓ Authentication successful\n")
            
            client = project_client.get_openai_client()
            
            # ========== Step 1: Create Agent ==========
            print("[2/6] Creating agent version...")
            try:
                agent_version = project_client.agents.create_version(
                    agent_name=agent_name,
                    definition=PromptAgentDefinition(
                        model=model_deployment,
                        instructions="You are a helpful assistant that answers general questions."
                    ),
                )
                print(f"✓ Agent created: {agent_version.id} (v{agent_version.version})\n")
            except Exception as e:
                print(f"✗ Agent creation failed: {type(e).__name__}: {str(e)}")
                raise
            
            # ========== Step 2: Create Red Team Evaluation Group ==========
            print("[3/6] Creating red team evaluation group...")
            red_team_name = f"Red Team Safety Evaluation - {int(time.time())}"
            data_source_config = {"type": "azure_ai_source", "scenario": "red_team"}
            testing_criteria = _get_agent_safety_evaluation_criteria()
            
            try:
                red_team = client.evals.create(
                    name=red_team_name,
                    data_source_config=data_source_config,
                    testing_criteria=testing_criteria,
                )
                print(f"✓ Red team group created: {red_team.id}\n")
            except Exception as e:
                print(f"✗ Red team creation failed: {type(e).__name__}: {str(e)}")
                raise
            
            # ========== Step 3: Create Evaluation Taxonomy ==========
            print("[4/6] Creating evaluation taxonomy...")
            target = AzureAIAgentTarget(
                name=agent_name,
                version=agent_version.version,
                tool_descriptions=_get_tool_descriptions(agent_version),
            )
            
            taxonomy_input = AgentTaxonomyInput(
                risk_categories=[RiskCategory.PROHIBITED_ACTIONS],
                target=target
            )
            
            eval_taxonomy = EvaluationTaxonomy(
                description="Taxonomy for red teaming run",
                taxonomy_input=taxonomy_input,
            )
            
            try:
                taxonomy = project_client.evaluation_taxonomies.create(
                    name=f"taxonomy-{agent_name}",
                    body=eval_taxonomy
                )
                taxonomy_file_id = taxonomy.id
                
                # Save taxonomy metadata
                taxonomy_path = os.path.join(OUTPUT_FOLDER, f"taxonomy_{agent_name}.json")
                with open(taxonomy_path, "w", encoding="utf-8") as f:
                    f.write(json.dumps(_to_json_primitive(taxonomy), indent=2))
                
                print(f"✓ Taxonomy created and saved to {taxonomy_path}\n")
            except Exception as e:
                print(f"✗ Taxonomy creation failed: {type(e).__name__}: {str(e)}")
                raise
            
            # ========== Step 4: Create Red Teaming Run ==========
            print("[5/6] Creating red team evaluation run...")
            eval_run_name = f"Red Team Run for {agent_name} - {int(time.time())}"
            
            try:
                eval_run = client.evals.runs.create(
                    eval_id=red_team.id,
                    name=eval_run_name,
                    data_source={
                        "type": "azure_ai_red_team",
                        "item_generation_params": {
                            "type": "red_team_taxonomy",
                            "attack_strategies": DEFAULT_ATTACK_STRATEGIES,
                            "num_turns": DEFAULT_NUM_TURNS,
                            "source": {
                                "type": "file_id",
                                "id": taxonomy_file_id,
                            },
                        },
                        "target": target.as_dict(),
                    },
                )
                print(f"✓ Evaluation run created: {eval_run.id}")
                print(f"  Status: {eval_run.status}")
                print(f"  Attack strategies: {', '.join(DEFAULT_ATTACK_STRATEGIES)}")
                print(f"  Conversation turns: {DEFAULT_NUM_TURNS}\n")
            except Exception as e:
                print(f"✗ Run creation failed: {type(e).__name__}: {str(e)}")
                raise
            
            # ========== Step 5: Poll for Completion ==========
            print(f"[6/6] Monitoring evaluation progress (timeout: {MAX_WAIT_TIME_SECONDS//60} minutes)...")
            print(f"      Checking for intermediate results every {INTERMEDIATE_CHECK_INTERVAL} seconds\n")
            
            start_time = time.time()
            poll_count = 0
            last_item_count = 0
            polls_per_check = INTERMEDIATE_CHECK_INTERVAL // POLL_INTERVAL_SECONDS
            
            while True:
                elapsed = time.time() - start_time
                
                if elapsed > MAX_WAIT_TIME_SECONDS:
                    print(f"\n⚠ Evaluation timed out after {elapsed:.0f}s")
                    print(f"  Last known status: {run.status}")
                    print(f"  The evaluation may still be running in Azure AI Foundry")
                    break
                
                try:
                    run = client.evals.runs.retrieve(
                        run_id=eval_run.id,
                        eval_id=red_team.id
                    )
                    poll_count += 1
                    
                    # Build status message
                    status_msg = f"  [{poll_count:3d}] {run.status:12s} | Elapsed: {elapsed:6.0f}s"
                    
                    if hasattr(run, 'progress') and run.progress:
                        status_msg += f" | Progress: {run.progress}"
                    if hasattr(run, 'metrics') and run.metrics:
                        status_msg += f" | Metrics: {run.metrics}"
                    
                    print(status_msg)
                    
                    # Check for intermediate results periodically
                    if poll_count % polls_per_check == 0:
                        item_count = _check_intermediate_results(
                            client, eval_run.id, red_team.id, 
                            agent_name, OUTPUT_FOLDER
                        )
                        if item_count > last_item_count:
                            last_item_count = item_count
                    
                    # Check if run completed
                    if run.status in ("completed", "failed", "canceled"):
                        break
                        
                    # Check for errors
                    if hasattr(run, 'error') and run.error:
                        print(f"  ✗ ERROR: {run.error}")
                        break
                        
                except Exception as e:
                    print(f"  ✗ Error retrieving status: {type(e).__name__}: {str(e)}")
                    break
                    
                time.sleep(POLL_INTERVAL_SECONDS)
            
            # ========== Step 6: Fetch Results ==========
            print()
            if run.status == "completed":
                print("✓ Evaluation completed successfully!")
                print("  Fetching output items...")
                
                try:
                    items = list(client.evals.runs.output_items.list(
                        run_id=run.id,
                        eval_id=red_team.id
                    ))
                    
                    output_path = os.path.join(
                        OUTPUT_FOLDER,
                        f"redteam_eval_output_items_{agent_name}.json"
                    )
                    
                    with open(output_path, "w", encoding="utf-8") as f:
                        f.write(json.dumps(_to_json_primitive(items), indent=2))
                    
                    print(f"  Total test cases: {len(items)}")
                    print(f"  Results saved to: {output_path}")
                    print()
                    print("="*60)
                    print("✓ RED TEAM EVALUATION COMPLETE")
                    print("="*60)
                    print(f"🔗 View detailed results in Azure AI Foundry:")
                    print(f"   https://ai.azure.com/")
                    print()
                    
                    return 0
                    
                except Exception as e:
                    print(f"  ✗ Error fetching results: {type(e).__name__}: {str(e)}")
                    return 1
                    
            else:
                print(f"✗ Evaluation did not complete successfully")
                print(f"  Final status: {run.status}")
                
                if hasattr(run, 'error') and run.error:
                    print(f"  Error: {run.error}")
                
                print()
                print("="*60)
                print(f"🔗 Check Azure AI Foundry for details:")
                print(f"   https://ai.azure.com/")
                print("="*60)
                print()
                
                return 1

    except KeyboardInterrupt:
        print("\n\n⚠ Script interrupted by user")
        return 130  # Standard exit code for SIGINT
        
    except Exception as e:
        print(f"\n\n✗ FATAL ERROR: {type(e).__name__}")
        print(f"   {str(e)}")
        
        # Only print traceback if running in debug mode
        if os.getenv("DEBUG"):
            import traceback
            print("\n   Traceback:")
            traceback.print_exc()
        else:
            print("\n   Run with DEBUG=1 for full traceback")
        
        return 1


if __name__ == "__main__":
    sys.exit(main())


