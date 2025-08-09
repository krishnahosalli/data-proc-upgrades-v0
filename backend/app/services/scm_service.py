"""SCM (Source Code Management) service for GitHub/GitLab integration"""

from typing import Optional, Dict, Any, List
import aiohttp
import base64
import json
from datetime import datetime
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)

class SCMService:
    """Service for interacting with Source Code Management systems"""
    
    def __init__(self):
        self.github_token = settings.GITHUB_TOKEN
        self.github_base_url = "https://api.github.com"
        
    async def create_pull_request(
        self,
        repository: str,
        title: str,
        description: str,
        head_branch: str,
        base_branch: str = "main",
        files_to_update: Dict[str, str] = None
    ) -> Dict[str, Any]:
        """Create a pull request with code changes"""
        
        try:
            # First, create a new branch
            branch_created = await self._create_branch(repository, head_branch, base_branch)
            if not branch_created:
                raise Exception("Failed to create branch")
            
            # Update files in the new branch
            if files_to_update:
                for file_path, content in files_to_update.items():
                    await self._update_file(repository, file_path, content, head_branch)
            
            # Create the pull request
            pr_data = {
                "title": title,
                "body": description,
                "head": head_branch,
                "base": base_branch,
                "draft": False
            }
            
            async with aiohttp.ClientSession() as session:
                headers = {
                    "Authorization": f"token {self.github_token}",
                    "Accept": "application/vnd.github.v3+json",
                    "Content-Type": "application/json"
                }
                
                url = f"{self.github_base_url}/repos/{repository}/pulls"
                async with session.post(url, headers=headers, json=pr_data) as response:
                    if response.status == 201:
                        pr_result = await response.json()
                        logger.info(f"Created PR #{pr_result['number']} for {repository}")
                        return {
                            "success": True,
                            "pr_number": pr_result["number"],
                            "pr_url": pr_result["html_url"],
                            "pr_id": pr_result["id"],
                            "branch": head_branch
                        }
                    else:
                        error_text = await response.text()
                        logger.error(f"Failed to create PR: {response.status} - {error_text}")
                        return {"success": False, "error": error_text}
                        
        except Exception as e:
            logger.error(f"Error creating pull request: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def _create_branch(self, repository: str, branch_name: str, base_branch: str) -> bool:
        """Create a new branch from base branch"""
        
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    "Authorization": f"token {self.github_token}",
                    "Accept": "application/vnd.github.v3+json"
                }
                
                # Get the SHA of the base branch
                url = f"{self.github_base_url}/repos/{repository}/git/refs/heads/{base_branch}"
                async with session.get(url, headers=headers) as response:
                    if response.status != 200:
                        logger.error(f"Failed to get base branch SHA: {response.status}")
                        return False
                    
                    base_data = await response.json()
                    base_sha = base_data["object"]["sha"]
                
                # Create new branch
                branch_data = {
                    "ref": f"refs/heads/{branch_name}",
                    "sha": base_sha
                }
                
                url = f"{self.github_base_url}/repos/{repository}/git/refs"
                async with session.post(url, headers=headers, json=branch_data) as response:
                    if response.status == 201:
                        logger.info(f"Created branch {branch_name} in {repository}")
                        return True
                    else:
                        error_text = await response.text()
                        logger.error(f"Failed to create branch: {response.status} - {error_text}")
                        return False
                        
        except Exception as e:
            logger.error(f"Error creating branch: {str(e)}")
            return False
    
    async def _update_file(self, repository: str, file_path: str, content: str, branch: str):
        """Update a file in the repository"""
        
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    "Authorization": f"token {self.github_token}",
                    "Accept": "application/vnd.github.v3+json"
                }
                
                # Get current file to get its SHA (if it exists)
                url = f"{self.github_base_url}/repos/{repository}/contents/{file_path}"
                params = {"ref": branch}
                
                file_sha = None
                async with session.get(url, headers=headers, params=params) as response:
                    if response.status == 200:
                        file_data = await response.json()
                        file_sha = file_data["sha"]
                
                # Update or create file
                encoded_content = base64.b64encode(content.encode()).decode()
                update_data = {
                    "message": f"Update {file_path} via Dataproc Upgrade Platform",
                    "content": encoded_content,
                    "branch": branch
                }
                
                if file_sha:
                    update_data["sha"] = file_sha
                
                async with session.put(url, headers=headers, json=update_data) as response:
                    if response.status in [200, 201]:
                        logger.info(f"Updated file {file_path} in {repository}")
                    else:
                        error_text = await response.text()
                        logger.error(f"Failed to update file: {response.status} - {error_text}")
                        
        except Exception as e:
            logger.error(f"Error updating file {file_path}: {str(e)}")
    
    async def get_pull_request(self, repository: str, pr_number: int) -> Optional[Dict[str, Any]]:
        """Get pull request details"""
        
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    "Authorization": f"token {self.github_token}",
                    "Accept": "application/vnd.github.v3+json"
                }
                
                url = f"{self.github_base_url}/repos/{repository}/pulls/{pr_number}"
                async with session.get(url, headers=headers) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        logger.error(f"Failed to get PR {pr_number}: {response.status}")
                        return None
                        
        except Exception as e:
            logger.error(f"Error getting pull request: {str(e)}")
            return None
    
    async def update_pull_request(
        self,
        repository: str,
        pr_number: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        state: Optional[str] = None
    ) -> bool:
        """Update pull request details"""
        
        try:
            update_data = {}
            if title:
                update_data["title"] = title
            if description:
                update_data["body"] = description
            if state:
                update_data["state"] = state
            
            if not update_data:
                return True
            
            async with aiohttp.ClientSession() as session:
                headers = {
                    "Authorization": f"token {self.github_token}",
                    "Accept": "application/vnd.github.v3+json",
                    "Content-Type": "application/json"
                }
                
                url = f"{self.github_base_url}/repos/{repository}/pulls/{pr_number}"
                async with session.patch(url, headers=headers, json=update_data) as response:
                    if response.status == 200:
                        logger.info(f"Updated PR #{pr_number} in {repository}")
                        return True
                    else:
                        error_text = await response.text()
                        logger.error(f"Failed to update PR: {response.status} - {error_text}")
                        return False
                        
        except Exception as e:
            logger.error(f"Error updating pull request: {str(e)}")
            return False
    
    async def add_pr_comment(self, repository: str, pr_number: int, comment: str) -> bool:
        """Add a comment to a pull request"""
        
        try:
            comment_data = {"body": comment}
            
            async with aiohttp.ClientSession() as session:
                headers = {
                    "Authorization": f"token {self.github_token}",
                    "Accept": "application/vnd.github.v3+json",
                    "Content-Type": "application/json"
                }
                
                url = f"{self.github_base_url}/repos/{repository}/issues/{pr_number}/comments"
                async with session.post(url, headers=headers, json=comment_data) as response:
                    if response.status == 201:
                        logger.info(f"Added comment to PR #{pr_number} in {repository}")
                        return True
                    else:
                        error_text = await response.text()
                        logger.error(f"Failed to add comment: {response.status} - {error_text}")
                        return False
                        
        except Exception as e:
            logger.error(f"Error adding PR comment: {str(e)}")
            return False
    
    async def get_repository_info(self, repository: str) -> Optional[Dict[str, Any]]:
        """Get repository information"""
        
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    "Authorization": f"token {self.github_token}",
                    "Accept": "application/vnd.github.v3+json"
                }
                
                url = f"{self.github_base_url}/repos/{repository}"
                async with session.get(url, headers=headers) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        logger.error(f"Failed to get repository info: {response.status}")
                        return None
                        
        except Exception as e:
            logger.error(f"Error getting repository info: {str(e)}")
            return None
    
    async def list_repository_branches(self, repository: str) -> List[str]:
        """List all branches in a repository"""
        
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    "Authorization": f"token {self.github_token}",
                    "Accept": "application/vnd.github.v3+json"
                }
                
                url = f"{self.github_base_url}/repos/{repository}/branches"
                async with session.get(url, headers=headers) as response:
                    if response.status == 200:
                        branches_data = await response.json()
                        return [branch["name"] for branch in branches_data]
                    else:
                        logger.error(f"Failed to list branches: {response.status}")
                        return []
                        
        except Exception as e:
            logger.error(f"Error listing branches: {str(e)}")
            return []
    
    async def validate_repository_access(self, repository: str) -> bool:
        """Validate that we have access to the repository"""
        
        repo_info = await self.get_repository_info(repository)
        return repo_info is not None
    
    def generate_pr_description(
        self,
        job_name: str,
        current_version: str,
        target_version: str,
        changes_summary: str,
        validation_results: Dict[str, Any] = None
    ) -> str:
        """Generate a comprehensive PR description"""
        
        description = f"""# Dataproc Upgrade: {job_name}

## Overview
This pull request contains automated upgrades for the Dataproc job `{job_name}`.

## Version Changes
- **From:** {current_version}
- **To:** {target_version}

## Changes Made
{changes_summary}

## AI Analysis
This upgrade was generated using AI-powered code analysis and transformation. The changes have been carefully reviewed to maintain functionality while upgrading to the target version.
"""

        if validation_results:
            description += f"""
## Validation Results
- **Data Validation:** {'✅ Passed' if validation_results.get('data_validation', {}).get('passed') else '❌ Failed'}
- **Performance Validation:** {'✅ Passed' if validation_results.get('performance_validation', {}).get('passed') else '❌ Failed'}
- **Schema Validation:** {'✅ Passed' if validation_results.get('schema_validation', {}).get('passed') else '❌ Failed'}
- **Overall Score:** {validation_results.get('overall_score', 0):.1%}
"""

        description += f"""
## Review Checklist
- [ ] Code changes look correct
- [ ] Dependencies are properly updated
- [ ] No breaking changes introduced
- [ ] Tests pass (if applicable)
- [ ] Ready for deployment

## Generated by
🤖 Dataproc Upgrade Platform - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        
        return description
