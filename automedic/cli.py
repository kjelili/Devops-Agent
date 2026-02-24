"""
Command-line interface for AutoMedic AI
"""
import asyncio
import logging
import sys
from pathlib import Path
from typing import Optional

import click
import yaml
from rich.console import Console
from rich.logging import RichHandler

from automedic.core.policy import RepoPolicy, Runbook, ServiceMap
from automedic.core.workflow import WorkflowOrchestrator
from automedic.core.incident import IncidentEnvelope, Severity
from automedic.intake.sentry import SentryIntake
from automedic.intake.datadog import DatadogIntake
from automedic.intake.cloudwatch import CloudWatchIntake

console = Console()
logger = logging.getLogger(__name__)


def setup_logging(verbose: bool = False):
    """Setup logging configuration"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(console=console, rich_tracebacks=True)],
    )


def load_config(config_path: str) -> dict:
    """Load configuration from YAML file"""
    config_file = Path(config_path)
    if not config_file.exists():
        console.print(f"[red]Error: Config file not found: {config_path}[/red]")
        sys.exit(1)
    
    with open(config_file, "r") as f:
        return yaml.safe_load(f)


def create_policy_from_config(config: dict) -> RepoPolicy:
    """Create RepoPolicy from configuration"""
    repo_config = config.get("repo", {})
    safety_config = config.get("safety", {})
    
    return RepoPolicy(
        repo_url=repo_config.get("url", ""),
        service_name=repo_config.get("service_name", ""),
        environment=repo_config.get("environment", "production"),
        max_severity_auto_fix=safety_config.get("max_severity_auto_fix", "medium"),
        denylist_paths=safety_config.get("denylist_paths", []),
        denylist_patterns=safety_config.get("denylist_patterns", []),
        max_loc_change=safety_config.get("max_loc_change", 100),
        max_files_change=safety_config.get("max_files_change", 5),
        test_command=config.get("testing", {}).get("test_command", "pytest"),
        test_timeout=config.get("testing", {}).get("test_timeout", 300),
        deployment_topology=config.get("deployment", {}).get("topology", "docker-compose"),
        canary_enabled=config.get("deployment", {}).get("canary_enabled", False),
        base_branch=repo_config.get("base_branch", "main"),
        branch_prefix=repo_config.get("branch_prefix", "autofix"),
        risk_threshold_auto_merge=safety_config.get("risk_threshold_auto_merge", 20.0),
        risk_threshold_pr=safety_config.get("risk_threshold_pr", 50.0),
    )


@click.group()
@click.option("--config", default="config/default.yaml", help="Configuration file path")
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose logging")
@click.pass_context
def cli(ctx, config: str, verbose: bool):
    """AutoMedic AI - Self-Healing DevOps Agent"""
    setup_logging(verbose)
    ctx.ensure_object(dict)
    ctx.obj["config"] = load_config(config)
    ctx.obj["policy"] = create_policy_from_config(ctx.obj["config"])


@cli.command()
@click.option("--incident-id", required=True, help="Incident ID from observability platform")
@click.option("--source", default="sentry", type=click.Choice(["sentry", "datadog", "cloudwatch"]))
@click.pass_context
def process(ctx, incident_id: str, source: str):
    """Process an incident and attempt auto-fix"""
    config = ctx.obj["config"]
    policy = ctx.obj["policy"]
    
    console.print(f"[bold blue]Processing incident: {incident_id} from {source}[/bold blue]")
    
    # Create intake adapter
    if source == "sentry":
        obs_config = config.get("observability", {}).get("sentry", {})
        intake = SentryIntake(
            dsn=obs_config.get("dsn"),
            organization=obs_config.get("organization"),
        )
    elif source == "datadog":
        obs_config = config.get("observability", {}).get("datadog", {})
        intake = DatadogIntake(
            api_key=obs_config.get("api_key"),
            app_key=obs_config.get("app_key"),
        )
    else:  # cloudwatch
        obs_config = config.get("observability", {}).get("cloudwatch", {})
        intake = CloudWatchIntake(
            region=obs_config.get("region", "us-east-1"),
            log_group=obs_config.get("log_group"),
        )
    
    # Run workflow
    asyncio.run(_run_workflow(intake, incident_id, policy))


async def _run_workflow(intake, incident_id: str, policy: RepoPolicy):
    """Run the workflow for an incident"""
    # Fetch incident
    console.print("[yellow]Fetching incident...[/yellow]")
    incident = await intake.fetch_incident(incident_id)
    
    if not incident:
        console.print("[red]Error: Could not fetch incident[/red]")
        return
    
    # Create workflow
    runbook = Runbook(name="default", description="Default runbook")
    service_map = ServiceMap()
    
    orchestrator = WorkflowOrchestrator(policy, runbook, service_map)
    orchestrator.context.incident = incident
    
    # Execute workflow
    console.print("[yellow]Executing workflow...[/yellow]")
    result = await orchestrator.execute()
    
    if result.current_state == "completed":
        console.print("[green]✓ Workflow completed successfully[/green]")
        if result.pr_url:
            console.print(f"[green]PR created: {result.pr_url}[/green]")
    elif result.current_state == "escalated":
        console.print("[yellow]⚠ Incident escalated (requires human review)[/yellow]")
    else:
        console.print(f"[red]✗ Workflow failed: {result.error}[/red]")


@cli.command()
@click.pass_context
def validate(ctx):
    """Validate configuration"""
    config = ctx.obj["config"]
    policy = ctx.obj["policy"]
    
    console.print("[bold blue]Validating configuration...[/bold blue]")
    
    # Validate policy
    errors = []
    if not policy.repo_url:
        errors.append("repo.url is required")
    if not policy.service_name:
        errors.append("repo.service_name is required")
    
    if errors:
        console.print("[red]Configuration errors:[/red]")
        for error in errors:
            console.print(f"  [red]✗ {error}[/red]")
        sys.exit(1)
    else:
        console.print("[green]✓ Configuration is valid[/green]")


@cli.command()
def version():
    """Show version information"""
    from automedic import __version__
    console.print(f"AutoMedic AI v{__version__}")


def main():
    """Main entry point"""
    cli()


if __name__ == "__main__":
    main()
