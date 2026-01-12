"""Check status and logs of an ongoing or completed red teaming evaluation run."""

import os
import json
import sys
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient
from dotenv import load_dotenv


def _to_json_primitive(obj):
    """Convert object to JSON-serializable format."""
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, (list, tuple)):
        return [_to_json_primitive(i) for i in obj]
    if isinstance(obj, dict):
        return {k: _to_json_primitive(v) for k, v in obj.items()}
    for method in ("to_dict", "as_dict", "dict", "model_dump"):
        if hasattr(obj, method):
            try:
                return _to_json_primitive(getattr(obj, method)())
            except Exception:
                pass
    if hasattr(obj, "__dict__"):
        return _to_json_primitive({k: v for k, v in obj.__dict__.items() if not k.startswith("_")})
    return str(obj)


def main():
    """Check status of red team evaluation run."""
    
    if len(sys.argv) < 3:
        print("Usage: python check_run_status.py <eval_id> <run_id>")
        print("\nExample:")
        print("  python check_run_status.py eval_abc123 run_xyz789")
        sys.exit(1)
    
    eval_id = sys.argv[1]
    run_id = sys.argv[2]
    
    load_dotenv()
    
    project_name = os.getenv("AZURE_AI_PROJECT_NAME")
    resource_name = os.getenv("AZURE_RESOURCE_NAME")
    
    if not project_name or not resource_name:
        print("✗ Error: Missing required environment variables.")
        print("  Please ensure .env file contains:")
        print("  - AZURE_AI_PROJECT_NAME")
        print("  - AZURE_RESOURCE_NAME")
        sys.exit(1)
    
    endpoint = f"https://{resource_name}.services.ai.azure.com/api/projects/{project_name}"
    data_folder = "./redteam_outputs"
    os.makedirs(data_folder, exist_ok=True)
    
    print(f"Checking run status...")
    print(f"Eval ID: {eval_id}")
    print(f"Run ID: {run_id}\n")
    
    try:
        credential = DefaultAzureCredential(exclude_interactive_browser_credential=False)
        
        with AIProjectClient(endpoint=endpoint, credential=credential) as project_client:
            client = project_client.get_openai_client()
            
            # Get run status
            print("[Status] Retrieving run information...")
            run = client.evals.runs.retrieve(run_id=run_id, eval_id=eval_id)
            
            print(f"\n{'='*60}")
            print("RUN INFORMATION")
            print(f"{'='*60}")
            print(f"Status: {run.status}")
            print(f"ID: {run.id}")
            print(f"Name: {run.name if hasattr(run, 'name') else 'N/A'}")
            
            if hasattr(run, 'created_at'):
                print(f"Created: {run.created_at}")
            if hasattr(run, 'progress') and run.progress:
                print(f"Progress: {run.progress}")
            if hasattr(run, 'metrics') and run.metrics:
                print(f"Metrics: {run.metrics}")
            if hasattr(run, 'error') and run.error:
                print(f"Error: {run.error}")
            
            # Save full run details
            run_details_path = os.path.join(data_folder, f"run_details_{run_id}.json")
            with open(run_details_path, "w") as f:
                f.write(json.dumps(_to_json_primitive(run), indent=2))
            print(f"\nFull run details saved to: {run_details_path}")
            
            # Try to get output items
            print(f"\n{'='*60}")
            print("OUTPUT ITEMS")
            print(f"{'='*60}")
            
            try:
                items = list(client.evals.runs.output_items.list(run_id=run_id, eval_id=eval_id))
                
                if items:
                    print(f"Found {len(items)} output items")
                    
                    # Save output items
                    output_path = os.path.join(data_folder, f"output_items_{run_id}.json")
                    with open(output_path, "w") as f:
                        f.write(json.dumps(_to_json_primitive(items), indent=2))
                    print(f"Saved to: {output_path}")
                    
                    # Display summary of items
                    print("\nSummary:")
                    for i, item in enumerate(items[:5], 1):  # Show first 5
                        print(f"\n  Item {i}:")
                        item_dict = _to_json_primitive(item)
                        if isinstance(item_dict, dict):
                            for key in ['id', 'status', 'type', 'created_at']:
                                if key in item_dict:
                                    print(f"    {key}: {item_dict[key]}")
                    
                    if len(items) > 5:
                        print(f"\n  ... and {len(items) - 5} more items")
                else:
                    print("No output items available yet")
                    
            except Exception as e:
                print(f"Could not retrieve output items: {type(e).__name__}: {str(e)}")
            
            print(f"\n{'='*60}")
            print(f"\n🔍 View in Azure AI Foundry portal:")
            print(f"   https://ai.azure.com/")
            
    except Exception as e:
        print(f"\n❌ ERROR: {type(e).__name__}")
        print(f"   Message: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
