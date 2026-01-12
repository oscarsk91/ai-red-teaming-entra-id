"""
List all red team evaluation runs in your Azure AI Foundry project.

This script helps you discover evaluation IDs and run IDs needed for check_run_status.py.
It displays all evaluations with their runs, status, and creation times.

Usage:
    python list_runs.py

Requirements:
    - .env file configured with Azure AI Foundry project details
    - Azure CLI authentication (az login)
"""

import os
import sys
from datetime import datetime
from typing import Dict, Any, Optional
from dotenv import load_dotenv
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

# Constants
MAX_EVALUATIONS = 100
MAX_RUNS_PER_EVAL = 50


def _format_timestamp(timestamp: Optional[str]) -> str:
    """Format ISO timestamp to readable format."""
    if not timestamp:
        return "N/A"
    try:
        dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        return dt.strftime('%Y-%m-%d %H:%M:%S UTC')
    except (ValueError, AttributeError):
        return str(timestamp)


def _print_evaluation(eval_data: Dict[str, Any], index: int) -> None:
    """Print formatted evaluation information."""
    eval_id = eval_data.get('id', 'Unknown')
    display_name = eval_data.get('display_name', 'N/A')
    description = eval_data.get('description', 'N/A')
    created_at = _format_timestamp(eval_data.get('created_at'))
    
    print(f"\n{'='*80}")
    print(f"[{index}] Evaluation: {display_name}")
    print(f"{'='*80}")
    print(f"ID:          {eval_id}")
    print(f"Description: {description}")
    print(f"Created:     {created_at}")


def _print_run(run_data: Dict[str, Any], index: int) -> None:
    """Print formatted run information."""
    run_id = run_data.get('id', 'Unknown')
    status = run_data.get('status', 'Unknown')
    created_at = _format_timestamp(run_data.get('created_at'))
    
    # Status indicators
    status_icon = "✓" if status == "Completed" else "⏳" if status == "InProgress" else "✗"
    
    print(f"  [{index}] {status_icon} Run ID: {run_id}")
    print(f"      Status:  {status}")
    print(f"      Created: {created_at}")


def list_evaluations_and_runs() -> int:
    """
    List all evaluations and their runs from Azure AI Foundry project.
    
    Returns:
        int: Exit code (0 for success, 1 for failure)
    """
    # Load environment variables
    load_dotenv()
    
    project_name = os.getenv("AZURE_AI_PROJECT_NAME")
    resource_name = os.getenv("AZURE_RESOURCE_NAME")
    
    if not project_name or not resource_name:
        print("✗ Error: Missing required environment variables.")
        print("  Please ensure .env file contains:")
        print("  - AZURE_AI_PROJECT_NAME")
        print("  - AZURE_RESOURCE_NAME")
        return 1
    
    project_endpoint = f"https://{resource_name}.services.ai.azure.com/api/projects/{project_name}"
    
    print("Azure AI Foundry - Red Team Evaluations")
    print(f"Project: {project_name}")
    print(f"Endpoint: {project_endpoint}\n")
    
    try:
        # Initialize client with context manager
        with AIProjectClient.from_connection_string(
            conn_str=project_endpoint,
            credential=DefaultAzureCredential()
        ) as client:
            
            print("Retrieving evaluations...")
            
            # Get all evaluations
            evaluations = client.evaluations.list(max_count=MAX_EVALUATIONS)
            eval_list = list(evaluations)
            
            if not eval_list:
                print("\n⚠ No evaluations found in this project.")
                print("\nTo create an evaluation, run:")
                print("  python cloud_red_teaming.py")
                return 0
            
            print(f"Found {len(eval_list)} evaluation(s)\n")
            
            # Iterate through evaluations
            total_runs = 0
            for eval_idx, evaluation in enumerate(eval_list, 1):
                _print_evaluation(evaluation, eval_idx)
                
                eval_id = evaluation.get('id')
                if not eval_id:
                    print("  ⚠ Warning: Evaluation has no ID, skipping runs...")
                    continue
                
                # Get runs for this evaluation
                try:
                    runs = client.evaluations.list_runs(
                        evaluation_id=eval_id,
                        max_count=MAX_RUNS_PER_EVAL
                    )
                    run_list = list(runs)
                    
                    if run_list:
                        print(f"\n  Runs ({len(run_list)}):")
                        for run_idx, run in enumerate(run_list, 1):
                            _print_run(run, run_idx)
                            total_runs += 1
                    else:
                        print("\n  No runs found for this evaluation.")
                
                except Exception as run_error:
                    print(f"\n  ✗ Error retrieving runs: {run_error}")
            
            # Summary
            print(f"\n{'='*80}")
            print(f"Summary: {len(eval_list)} evaluation(s), {total_runs} run(s)")
            print(f"{'='*80}\n")
            
            if total_runs > 0:
                print("To check detailed status of a run, use:")
                print("  python check_run_status.py <eval_id> <run_id>")
                print("\nExample:")
                print("  python check_run_status.py eval_abc123 evalrun_xyz789")
            
            return 0
    
    except Exception as e:
        print(f"\n✗ Error: {e}")
        return 1


def main() -> int:
    """Main entry point."""
    try:
        return list_evaluations_and_runs()
    except KeyboardInterrupt:
        print("\n\n⚠ Interrupted by user")
        return 130
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
