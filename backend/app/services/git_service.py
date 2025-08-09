"""
Git Provider Service
Handles integration with Git providers (GitHub, GitLab, Bitbucket) for PR creation
"""

import os
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
import httpx
from abc import ABC, abstractmethod
import logging

logger = logging.getLogger(__name__)

class GitProviderError(Exception):
    """Base exception for Git provider operations"""
    pass

class GitProvider(ABC):
    """Abstract base class for Git providers"""
    
    def __init__(self, base_url: str, token: str):
        self.base_url = base_url
        self.token = token
        
        # Configure SSL settings for corporate environments
        ssl_cert_path = os.getenv("SSL_CERT_PATH", "/app/certs/pypl12.crt")
        ssl_verify = True
        
        # Check if custom certificate exists
        if os.path.exists(ssl_cert_path):
            verify_path = ssl_cert_path
            logger.info(f"Using custom SSL certificate: {ssl_cert_path}")
        else:
            verify_path = True
            logger.info("Using system CA certificates")
        
        self.client = httpx.AsyncClient(
            headers={"Authorization": f"Bearer {token}"},
            timeout=30.0,
            verify=verify_path
        )
    
    @abstractmethod
    async def create_pull_request(self, repo: str, title: str, description: str, 
                                branch: str, base_branch: str = "main") -> Dict[str, Any]:
        """Create a pull request"""
        pass
    
    @abstractmethod
    async def create_branch(self, repo: str, branch_name: str, 
                          base_branch: str = "main") -> Dict[str, Any]:
        """Create a new branch"""
        pass
    
    @abstractmethod
    async def commit_files(self, repo: str, branch: str, files: List[Dict], 
                          message: str) -> Dict[str, Any]:
        """Commit files to a branch"""
        pass
    
    async def close(self):
        """Close the HTTP client"""
        await self.client.aclose()

class GitHubProvider(GitProvider):
    """GitHub API provider"""
    
    def __init__(self, token: str, base_url: str = "https://api.github.com"):
        super().__init__(base_url, token)
        self.client.headers["Accept"] = "application/vnd.github.v3+json"
    
    async def create_pull_request(self, repo: str, title: str, description: str, 
                                branch: str, base_branch: str = "main") -> Dict[str, Any]:
        """Create a GitHub pull request"""
        try:
            url = f"{self.base_url}/repos/{repo}/pulls"
            
            data = {
                "title": title,
                "body": description,
                "head": branch,
                "base": base_branch,
                "maintainer_can_modify": True
            }
            
            response = await self.client.post(url, json=data)
            response.raise_for_status()
            
            pr_data = response.json()
            
            return {
                "id": pr_data["id"],
                "number": pr_data["number"],
                "url": pr_data["html_url"],
                "api_url": pr_data["url"],
                "status": "open",
                "created_at": pr_data["created_at"]
            }
            
        except httpx.HTTPStatusError as e:
            logger.error(f"GitHub API error: {e.response.status_code} - {e.response.text}")
            raise GitProviderError(f"Failed to create PR: {e.response.text}")
        except Exception as e:
            logger.error(f"Unexpected error creating GitHub PR: {str(e)}")
            raise GitProviderError(f"Unexpected error: {str(e)}")
    
    async def create_branch(self, repo: str, branch_name: str, 
                          base_branch: str = "main") -> Dict[str, Any]:
        """Create a new GitHub branch"""
        try:
            # First, get the base branch SHA
            base_url = f"{self.base_url}/repos/{repo}/git/refs/heads/{base_branch}"
            base_response = await self.client.get(base_url)
            base_response.raise_for_status()
            base_sha = base_response.json()["object"]["sha"]
            
            # Create the new branch
            url = f"{self.base_url}/repos/{repo}/git/refs"
            data = {
                "ref": f"refs/heads/{branch_name}",
                "sha": base_sha
            }
            
            response = await self.client.post(url, json=data)
            response.raise_for_status()
            
            branch_data = response.json()
            
            return {
                "name": branch_name,
                "sha": branch_data["object"]["sha"],
                "url": branch_data["url"]
            }
            
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 422:
                # Branch already exists
                logger.warning(f"Branch {branch_name} already exists in {repo}")
                return {"name": branch_name, "exists": True}
            logger.error(f"GitHub API error: {e.response.status_code} - {e.response.text}")
            raise GitProviderError(f"Failed to create branch: {e.response.text}")
        except Exception as e:
            logger.error(f"Unexpected error creating GitHub branch: {str(e)}")
            raise GitProviderError(f"Unexpected error: {str(e)}")
    
    async def commit_files(self, repo: str, branch: str, files: List[Dict], 
                          message: str) -> Dict[str, Any]:
        """Commit files to a GitHub branch"""
        try:
            # This is a simplified implementation
            # In practice, you'd want to handle large files, binary files, etc.
            
            commits = []
            for file_info in files:
                path = file_info["path"]
                content = file_info["content"]
                
                # Get current file SHA if it exists (for updates)
                try:
                    file_url = f"{self.base_url}/repos/{repo}/contents/{path}"
                    file_response = await self.client.get(file_url, params={"ref": branch})
                    if file_response.status_code == 200:
                        file_data = file_response.json()
                        existing_sha = file_data["sha"]
                    else:
                        existing_sha = None
                except:
                    existing_sha = None
                
                # Create or update file
                data = {
                    "message": message,
                    "content": content,  # Should be base64 encoded
                    "branch": branch
                }
                
                if existing_sha:
                    data["sha"] = existing_sha
                
                response = await self.client.put(file_url, json=data)
                response.raise_for_status()
                
                commits.append({
                    "path": path,
                    "sha": response.json()["content"]["sha"]
                })
            
            return {
                "files": commits,
                "message": message,
                "branch": branch
            }
            
        except httpx.HTTPStatusError as e:
            logger.error(f"GitHub API error: {e.response.status_code} - {e.response.text}")
            raise GitProviderError(f"Failed to commit files: {e.response.text}")
        except Exception as e:
            logger.error(f"Unexpected error committing to GitHub: {str(e)}")
            raise GitProviderError(f"Unexpected error: {str(e)}")

class GitLabProvider(GitProvider):
    """GitLab API provider"""
    
    def __init__(self, token: str, base_url: str = "https://gitlab.com/api/v4"):
        super().__init__(base_url, token)
        self.client.headers["PRIVATE-TOKEN"] = token
    
    async def create_pull_request(self, repo: str, title: str, description: str, 
                                branch: str, base_branch: str = "main") -> Dict[str, Any]:
        """Create a GitLab merge request"""
        try:
            # In GitLab, repo is the project ID or path
            url = f"{self.base_url}/projects/{repo}/merge_requests"
            
            data = {
                "title": title,
                "description": description,
                "source_branch": branch,
                "target_branch": base_branch
            }
            
            response = await self.client.post(url, json=data)
            response.raise_for_status()
            
            mr_data = response.json()
            
            return {
                "id": mr_data["id"],
                "number": mr_data["iid"],
                "url": mr_data["web_url"],
                "api_url": mr_data["_links"]["self"],
                "status": mr_data["state"],
                "created_at": mr_data["created_at"]
            }
            
        except httpx.HTTPStatusError as e:
            logger.error(f"GitLab API error: {e.response.status_code} - {e.response.text}")
            raise GitProviderError(f"Failed to create MR: {e.response.text}")
        except Exception as e:
            logger.error(f"Unexpected error creating GitLab MR: {str(e)}")
            raise GitProviderError(f"Unexpected error: {str(e)}")
    
    async def create_branch(self, repo: str, branch_name: str, 
                          base_branch: str = "main") -> Dict[str, Any]:
        """Create a new GitLab branch"""
        try:
            url = f"{self.base_url}/projects/{repo}/repository/branches"
            
            data = {
                "branch": branch_name,
                "ref": base_branch
            }
            
            response = await self.client.post(url, json=data)
            response.raise_for_status()
            
            branch_data = response.json()
            
            return {
                "name": branch_data["name"],
                "sha": branch_data["commit"]["id"],
                "url": branch_data["web_url"]
            }
            
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 400:
                # Branch might already exist
                logger.warning(f"Branch {branch_name} might already exist in {repo}")
                return {"name": branch_name, "exists": True}
            logger.error(f"GitLab API error: {e.response.status_code} - {e.response.text}")
            raise GitProviderError(f"Failed to create branch: {e.response.text}")
        except Exception as e:
            logger.error(f"Unexpected error creating GitLab branch: {str(e)}")
            raise GitProviderError(f"Unexpected error: {str(e)}")
    
    async def commit_files(self, repo: str, branch: str, files: List[Dict], 
                          message: str) -> Dict[str, Any]:
        """Commit files to a GitLab branch"""
        try:
            url = f"{self.base_url}/projects/{repo}/repository/commits"
            
            actions = []
            for file_info in files:
                actions.append({
                    "action": "create",  # or "update" if file exists
                    "file_path": file_info["path"],
                    "content": file_info["content"]
                })
            
            data = {
                "branch": branch,
                "commit_message": message,
                "actions": actions
            }
            
            response = await self.client.post(url, json=data)
            response.raise_for_status()
            
            commit_data = response.json()
            
            return {
                "id": commit_data["id"],
                "message": commit_data["message"],
                "branch": branch,
                "files": [action["file_path"] for action in actions]
            }
            
        except httpx.HTTPStatusError as e:
            logger.error(f"GitLab API error: {e.response.status_code} - {e.response.text}")
            raise GitProviderError(f"Failed to commit files: {e.response.text}")
        except Exception as e:
            logger.error(f"Unexpected error committing to GitLab: {str(e)}")
            raise GitProviderError(f"Unexpected error: {str(e)}")

class GitProviderService:
    """Service for managing Git provider operations"""
    
    def __init__(self):
        self.providers: Dict[str, GitProvider] = {}
    
    def get_provider(self, provider_type: str, token: str, base_url: Optional[str] = None) -> GitProvider:
        """Get or create a Git provider instance"""
        
        provider_key = f"{provider_type}_{hash(token)}"
        
        if provider_key not in self.providers:
            if provider_type.lower() == "github":
                provider = GitHubProvider(token, base_url or "https://api.github.com")
            elif provider_type.lower() == "gitlab":
                provider = GitLabProvider(token, base_url or "https://gitlab.com/api/v4")
            else:
                raise GitProviderError(f"Unsupported provider type: {provider_type}")
            
            self.providers[provider_key] = provider
        
        return self.providers[provider_key]
    
    async def create_upgrade_pr(self, provider_type: str, token: str, repo: str,
                              cluster_name: str, upgrade_data: Dict[str, Any],
                              base_url: Optional[str] = None) -> Dict[str, Any]:
        """Create a pull request for cluster upgrade"""
        
        provider = self.get_provider(provider_type, token, base_url)
        
        # Generate branch name
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        branch_name = f"dataproc-upgrade/{cluster_name}-{timestamp}"
        
        # Create branch
        await provider.create_branch(repo, branch_name)
        
        # Prepare upgrade files
        files = self._prepare_upgrade_files(cluster_name, upgrade_data)
        
        # Commit files
        commit_message = f"Upgrade Dataproc cluster {cluster_name} to {upgrade_data.get('target_version', 'latest')}"
        await provider.commit_files(repo, branch_name, files, commit_message)
        
        # Create PR
        pr_title = f"Dataproc Upgrade: {cluster_name}"
        pr_description = self._generate_pr_description(cluster_name, upgrade_data)
        
        pr_result = await provider.create_pull_request(
            repo, pr_title, pr_description, branch_name
        )
        
        return {
            **pr_result,
            "branch": branch_name,
            "cluster": cluster_name,
            "upgrade_data": upgrade_data
        }
    
    def _prepare_upgrade_files(self, cluster_name: str, upgrade_data: Dict[str, Any]) -> List[Dict]:
        """Prepare files for the upgrade PR"""
        
        # Generate terraform/configuration files
        # This would typically include:
        # - Terraform files with updated cluster configuration
        # - Documentation updates
        # - Any migration scripts
        
        files = []
        
        # Example terraform file
        terraform_content = self._generate_terraform_config(cluster_name, upgrade_data)
        files.append({
            "path": f"infrastructure/dataproc/{cluster_name}.tf",
            "content": terraform_content
        })
        
        # Migration script if needed
        if upgrade_data.get("requires_migration"):
            migration_content = self._generate_migration_script(cluster_name, upgrade_data)
            files.append({
                "path": f"migrations/{cluster_name}_upgrade.sh",
                "content": migration_content
            })
        
        # Update documentation
        doc_content = self._generate_upgrade_documentation(cluster_name, upgrade_data)
        files.append({
            "path": f"docs/upgrades/{cluster_name}_upgrade.md",
            "content": doc_content
        })
        
        return files
    
    def _generate_terraform_config(self, cluster_name: str, upgrade_data: Dict[str, Any]) -> str:
        """Generate Terraform configuration for cluster upgrade"""
        
        config = f"""
# Dataproc cluster upgrade configuration for {cluster_name}
# Generated automatically by Dataproc Upgrade Platform

resource "google_dataproc_cluster" "{cluster_name.replace('-', '_')}" {{
  name   = "{cluster_name}"
  region = "{upgrade_data.get('region', 'us-central1')}"
  
  cluster_config {{
    software_config {{
      image_version = "{upgrade_data.get('target_version', '2.0-debian10')}"
      
      optional_components = {upgrade_data.get('optional_components', '[]')}
      
      properties = {{
        # Upgraded configuration properties
        {self._format_properties(upgrade_data.get('properties', {}))}
      }}
    }}
    
    master_config {{
      num_instances = {upgrade_data.get('master_instances', 1)}
      machine_type  = "{upgrade_data.get('master_machine_type', 'n1-standard-2')}"
      disk_config {{
        boot_disk_type    = "pd-standard"
        boot_disk_size_gb = {upgrade_data.get('master_disk_size', 100)}
      }}
    }}
    
    worker_config {{
      num_instances = {upgrade_data.get('worker_instances', 2)}
      machine_type  = "{upgrade_data.get('worker_machine_type', 'n1-standard-2')}"
      disk_config {{
        boot_disk_type    = "pd-standard"
        boot_disk_size_gb = {upgrade_data.get('worker_disk_size', 100)}
        num_local_ssds    = {upgrade_data.get('worker_ssd_count', 0)}
      }}
    }}
  }}
  
  labels = {{
    environment = "{upgrade_data.get('environment', 'production')}"
    team       = "{upgrade_data.get('team', 'data-engineering')}"
    upgraded   = "{datetime.now().strftime('%Y-%m-%d')}"
  }}
}}
"""
        return config.strip()
    
    def _format_properties(self, properties: Dict[str, Any]) -> str:
        """Format properties for Terraform"""
        formatted = []
        for key, value in properties.items():
            formatted.append(f'        "{key}" = "{value}"')
        return "\n".join(formatted)
    
    def _generate_migration_script(self, cluster_name: str, upgrade_data: Dict[str, Any]) -> str:
        """Generate migration script for breaking changes"""
        
        script = f"""#!/bin/bash
# Migration script for {cluster_name} upgrade
# Generated automatically by Dataproc Upgrade Platform

set -e

echo "Starting migration for cluster {cluster_name}"

# Backup existing configuration
echo "Creating backup..."
gsutil cp -r gs://{cluster_name}-config gs://{cluster_name}-config-backup-$(date +%Y%m%d-%H%M%S)

# Apply pre-upgrade steps
{self._format_migration_steps(upgrade_data.get('migration_steps', []))}

echo "Migration completed successfully"
"""
        return script.strip()
    
    def _format_migration_steps(self, steps: List[str]) -> str:
        """Format migration steps"""
        if not steps:
            return "# No migration steps required"
        
        formatted_steps = []
        for i, step in enumerate(steps, 1):
            formatted_steps.append(f"echo \"Step {i}: {step}\"")
            formatted_steps.append(f"# {step}")
            formatted_steps.append("")  # Empty line for readability
        
        return "\n".join(formatted_steps)
    
    def _generate_upgrade_documentation(self, cluster_name: str, upgrade_data: Dict[str, Any]) -> str:
        """Generate upgrade documentation"""
        
        doc = f"""# Dataproc Cluster Upgrade: {cluster_name}

## Upgrade Summary

- **Cluster**: {cluster_name}
- **Current Version**: {upgrade_data.get('current_version', 'Unknown')}
- **Target Version**: {upgrade_data.get('target_version', 'Latest')}
- **Upgrade Date**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Changes

### Version Upgrade
- Upgrading from {upgrade_data.get('current_version', 'Unknown')} to {upgrade_data.get('target_version', 'Latest')}

### Configuration Changes
{self._format_config_changes(upgrade_data.get('config_changes', []))}

### Breaking Changes
{self._format_breaking_changes(upgrade_data.get('breaking_changes', []))}

## Pre-Upgrade Checklist

- [ ] Review breaking changes
- [ ] Backup cluster configuration
- [ ] Notify stakeholders
- [ ] Schedule maintenance window

## Post-Upgrade Verification

- [ ] Verify cluster health
- [ ] Test critical workloads
- [ ] Monitor performance metrics
- [ ] Update documentation

## Rollback Plan

In case of issues, rollback procedure:

1. Stop all running jobs
2. Restore from backup configuration
3. Recreate cluster with previous version
4. Verify functionality

## Contact

For questions or issues, contact the Data Engineering team.
"""
        return doc.strip()
    
    def _format_config_changes(self, changes: List[str]) -> str:
        """Format configuration changes"""
        if not changes:
            return "- No configuration changes"
        
        return "\n".join([f"- {change}" for change in changes])
    
    def _format_breaking_changes(self, changes: List[str]) -> str:
        """Format breaking changes"""
        if not changes:
            return "- No breaking changes"
        
        return "\n".join([f"- ⚠️ {change}" for change in changes])
    
    def _generate_pr_description(self, cluster_name: str, upgrade_data: Dict[str, Any]) -> str:
        """Generate PR description"""
        
        description = f"""## Dataproc Cluster Upgrade

This PR contains the configuration changes needed to upgrade the Dataproc cluster `{cluster_name}`.

### Upgrade Details

- **Cluster**: {cluster_name}
- **Current Version**: {upgrade_data.get('current_version', 'Unknown')}
- **Target Version**: {upgrade_data.get('target_version', 'Latest')}
- **Environment**: {upgrade_data.get('environment', 'production')}

### Changes Included

- Updated Terraform configuration
- {"Migration scripts (breaking changes detected)" if upgrade_data.get('requires_migration') else "No migration required"}
- Updated documentation

### Pre-Merge Checklist

- [ ] Review all configuration changes
- [ ] Verify upgrade compatibility
- [ ] Plan maintenance window
- [ ] Notify affected teams

### Testing

Please ensure the following before merging:

1. Terraform plan shows expected changes only
2. No unrelated resources affected
3. Migration scripts tested (if applicable)

### Rollback

This upgrade can be rolled back by reverting this PR and applying the previous configuration.

---

*This PR was generated automatically by the Dataproc Upgrade Platform*
"""
        return description.strip()
    
    async def cleanup(self):
        """Clean up all provider connections"""
        for provider in self.providers.values():
            await provider.close()
        self.providers.clear()

# Singleton instance
git_service = GitProviderService()
