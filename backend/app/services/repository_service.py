"""Repository management service for linking jobs to Git repositories"""

import asyncio
import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
import httpx
from urllib.parse import urlparse

from app.core.config import settings
from app.core.redis import redis_service

logger = logging.getLogger(__name__)

class RepositoryService:
    """Service for managing job-repository relationships"""
    
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def validate_repository_connection(
        self, 
        repository_url: str, 
        file_path: str = None,
        branch: str = "main"
    ) -> Dict[str, Any]:
        """🔍 Validate repository connection and file accessibility"""
        
        validation_result = {
            'valid': False,
            'repository_type': 'unknown',
            'accessible': False,
            'file_exists': False,
            'metadata': {},
            'error_message': None
        }
        
        try:
            logger.info(f"🔍 Validating repository: {repository_url}")
            
            # Determine repository type
            repo_type = self._detect_repository_type(repository_url)
            validation_result['repository_type'] = repo_type
            
            if repo_type == 'github':
                validation_result = await self._validate_github_repo(repository_url, file_path, branch, validation_result)
            elif repo_type == 'gitlab':
                validation_result = await self._validate_gitlab_repo(repository_url, file_path, branch, validation_result)
            elif repo_type == 'bitbucket':
                validation_result = await self._validate_bitbucket_repo(repository_url, file_path, branch, validation_result)
            elif repo_type == 'gcs':
                validation_result = await self._validate_gcs_repo(repository_url, file_path, validation_result)
            else:
                validation_result['error_message'] = f"Unsupported repository type: {repo_type}"
            
            logger.info(f"✅ Repository validation complete: {validation_result['valid']}")
            
        except Exception as e:
            logger.error(f"❌ Repository validation failed: {str(e)}")
            validation_result['error_message'] = str(e)
        
        return validation_result
    
    async def auto_detect_repository(self, job_metadata: Dict[str, Any]) -> Dict[str, Any]:
        """🤖 Auto-detect repository from job metadata"""
        
        detection_result = {
            'detected': False,
            'repository_url': '',
            'file_path': '',
            'branch': 'main',
            'repository_type': 'unknown',
            'confidence': 0.0,
            'detection_method': 'metadata_analysis',
            'metadata': {}
        }
        
        try:
            # 🔍 Check various metadata sources
            detection_sources = [
                self._detect_from_file_uris,
                self._detect_from_job_labels,
                self._detect_from_environment_vars,
                self._detect_from_cluster_metadata,
                self._detect_from_naming_patterns
            ]
            
            for detection_method in detection_sources:
                result = await detection_method(job_metadata)
                if result['detected'] and result['confidence'] > detection_result['confidence']:
                    detection_result = result
                    
                    # If we have high confidence, stop searching
                    if result['confidence'] >= 0.8:
                        break
            
            # 🔍 Validate the detected repository
            if detection_result['detected']:
                validation = await self.validate_repository_connection(
                    detection_result['repository_url'],
                    detection_result['file_path'],
                    detection_result['branch']
                )
                
                detection_result['validation'] = validation
                detection_result['accessible'] = validation['accessible']
                
        except Exception as e:
            logger.error(f"❌ Auto-detection failed: {str(e)}")
            detection_result['error'] = str(e)
        
        return detection_result
    
    async def link_job_to_repository(
        self, 
        job_id: str, 
        repository_url: str, 
        file_path: str,
        branch: str = "main",
        validate: bool = True
    ) -> Dict[str, Any]:
        """🔗 Manually link a job to a repository"""
        
        link_result = {
            'success': False,
            'repository_url': repository_url,
            'file_path': file_path,
            'branch': branch,
            'validation': {},
            'error_message': None
        }
        
        try:
            # 🔍 Validate repository if requested
            if validate:
                validation = await self.validate_repository_connection(repository_url, file_path, branch)
                link_result['validation'] = validation
                
                if not validation['valid']:
                    link_result['error_message'] = validation.get('error_message', 'Repository validation failed')
                    return link_result
            
            # 🔗 Store repository link
            repository_data = {
                'job_id': job_id,
                'repository_url': repository_url,
                'file_path': file_path,
                'branch': branch,
                'repository_type': self._detect_repository_type(repository_url),
                'linked_at': datetime.now().isoformat(),
                'linked_by': 'manual',
                'validation': link_result.get('validation', {}),
                'metadata': {}
            }
            
            # Cache repository link
            await redis_service.set(
                f"job_repo_link:{job_id}",
                json.dumps(repository_data),
                expire=86400  # 24 hours
            )
            
            link_result['success'] = True
            logger.info(f"✅ Successfully linked job {job_id} to repository {repository_url}")
            
        except Exception as e:
            logger.error(f"❌ Repository linking failed: {str(e)}")
            link_result['error_message'] = str(e)
        
        return link_result
    
    async def get_repository_info(self, job_id: str) -> Optional[Dict[str, Any]]:
        """📋 Get repository information for a job"""
        
        try:
            # Check cache first
            cached_info = await redis_service.get(f"job_repo_link:{job_id}")
            if cached_info:
                return json.loads(cached_info)
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Failed to get repository info: {str(e)}")
            return None
    
    def _detect_repository_type(self, repository_url: str) -> str:
        """🔍 Detect repository type from URL"""
        
        url_lower = repository_url.lower()
        
        if 'github.com' in url_lower:
            return 'github'
        elif 'gitlab.com' in url_lower:
            return 'gitlab'
        elif 'bitbucket.org' in url_lower:
            return 'bitbucket'
        elif url_lower.startswith('gs://'):
            return 'gcs'
        elif 'source.developers.google.com' in url_lower:
            return 'google_source'
        else:
            return 'unknown'
    
    async def _validate_github_repo(self, repo_url: str, file_path: str, branch: str, result: Dict[str, Any]) -> Dict[str, Any]:
        """🐙 Validate GitHub repository"""
        
        try:
            # Parse GitHub URL
            parts = repo_url.replace('https://github.com/', '').split('/')
            owner = parts[0]
            repo = parts[1].replace('.git', '')
            
            # Check repository accessibility
            api_url = f"https://api.github.com/repos/{owner}/{repo}"
            headers = {}
            
            if hasattr(settings, 'GITHUB_TOKEN') and settings.GITHUB_TOKEN:
                headers['Authorization'] = f'token {settings.GITHUB_TOKEN}'
            
            async with self.client as client:
                response = await client.get(api_url, headers=headers)
                
                if response.status_code == 200:
                    repo_data = response.json()
                    result['accessible'] = True
                    result['metadata'] = {
                        'name': repo_data.get('name'),
                        'description': repo_data.get('description'),
                        'language': repo_data.get('language'),
                        'default_branch': repo_data.get('default_branch'),
                        'private': repo_data.get('private'),
                        'updated_at': repo_data.get('updated_at')
                    }
                    
                    # Check if file exists
                    if file_path:
                        file_url = f"https://api.github.com/repos/{owner}/{repo}/contents/{file_path}?ref={branch}"
                        file_response = await client.get(file_url, headers=headers)
                        result['file_exists'] = file_response.status_code == 200
                    
                    result['valid'] = True
                    
                elif response.status_code == 404:
                    result['error_message'] = "Repository not found or not accessible"
                elif response.status_code == 403:
                    result['error_message'] = "Access denied - check authentication"
                else:
                    result['error_message'] = f"GitHub API error: {response.status_code}"
        
        except Exception as e:
            result['error_message'] = f"GitHub validation error: {str(e)}"
        
        return result
    
    async def _validate_gitlab_repo(self, repo_url: str, file_path: str, branch: str, result: Dict[str, Any]) -> Dict[str, Any]:
        """🦊 Validate GitLab repository"""
        
        try:
            # Parse GitLab URL
            parts = repo_url.replace('https://gitlab.com/', '').split('/')
            owner = parts[0]
            repo = parts[1].replace('.git', '')
            project_path = f"{owner}/{repo}"
            
            # Check repository accessibility
            api_url = f"https://gitlab.com/api/v4/projects/{project_path.replace('/', '%2F')}"
            headers = {}
            
            if hasattr(settings, 'GITLAB_TOKEN') and settings.GITLAB_TOKEN:
                headers['Authorization'] = f'Bearer {settings.GITLAB_TOKEN}'
            
            async with self.client as client:
                response = await client.get(api_url, headers=headers)
                
                if response.status_code == 200:
                    repo_data = response.json()
                    result['accessible'] = True
                    result['metadata'] = {
                        'name': repo_data.get('name'),
                        'description': repo_data.get('description'),
                        'default_branch': repo_data.get('default_branch'),
                        'visibility': repo_data.get('visibility'),
                        'updated_at': repo_data.get('last_activity_at')
                    }
                    
                    # Check if file exists
                    if file_path:
                        file_url = f"https://gitlab.com/api/v4/projects/{project_path.replace('/', '%2F')}/repository/files/{file_path.replace('/', '%2F')}?ref={branch}"
                        file_response = await client.get(file_url, headers=headers)
                        result['file_exists'] = file_response.status_code == 200
                    
                    result['valid'] = True
                    
                else:
                    result['error_message'] = f"GitLab API error: {response.status_code}"
        
        except Exception as e:
            result['error_message'] = f"GitLab validation error: {str(e)}"
        
        return result
    
    async def _validate_bitbucket_repo(self, repo_url: str, file_path: str, branch: str, result: Dict[str, Any]) -> Dict[str, Any]:
        """🪣 Validate Bitbucket repository"""
        
        try:
            # Parse Bitbucket URL
            parts = repo_url.replace('https://bitbucket.org/', '').split('/')
            workspace = parts[0]
            repo = parts[1].replace('.git', '')
            
            # Check repository accessibility
            api_url = f"https://api.bitbucket.org/2.0/repositories/{workspace}/{repo}"
            
            async with self.client as client:
                response = await client.get(api_url)
                
                if response.status_code == 200:
                    repo_data = response.json()
                    result['accessible'] = True
                    result['metadata'] = {
                        'name': repo_data.get('name'),
                        'description': repo_data.get('description'),
                        'language': repo_data.get('language'),
                        'is_private': repo_data.get('is_private'),
                        'updated_at': repo_data.get('updated_on')
                    }
                    
                    # Check if file exists
                    if file_path:
                        file_url = f"https://api.bitbucket.org/2.0/repositories/{workspace}/{repo}/src/{branch}/{file_path}"
                        file_response = await client.get(file_url)
                        result['file_exists'] = file_response.status_code == 200
                    
                    result['valid'] = True
                    
                else:
                    result['error_message'] = f"Bitbucket API error: {response.status_code}"
        
        except Exception as e:
            result['error_message'] = f"Bitbucket validation error: {str(e)}"
        
        return result
    
    async def _validate_gcs_repo(self, repo_url: str, file_path: str, result: Dict[str, Any]) -> Dict[str, Any]:
        """📦 Validate Google Cloud Storage repository"""
        
        try:
            from google.cloud import storage
            from google.oauth2 import service_account
            
            # Initialize GCS client
            credentials = None
            if hasattr(settings, 'GOOGLE_CLOUD_CREDENTIALS') and settings.GOOGLE_CLOUD_CREDENTIALS:
                credentials = service_account.Credentials.from_service_account_info(
                    json.loads(settings.GOOGLE_CLOUD_CREDENTIALS)
                )
            
            storage_client = storage.Client(credentials=credentials)
            
            # Parse GCS URL
            bucket_name = repo_url.replace('gs://', '').split('/')[0]
            bucket = storage_client.bucket(bucket_name)
            
            # Check bucket accessibility
            if bucket.exists():
                result['accessible'] = True
                result['metadata'] = {
                    'bucket_name': bucket_name,
                    'location': bucket.location,
                    'storage_class': bucket.storage_class,
                    'created': bucket.time_created.isoformat() if bucket.time_created else None
                }
                
                # Check if file exists
                if file_path:
                    blob_path = '/'.join(repo_url.replace('gs://', '').split('/')[1:]) + '/' + file_path
                    blob = bucket.blob(blob_path)
                    result['file_exists'] = blob.exists()
                
                result['valid'] = True
            else:
                result['error_message'] = "GCS bucket not found or not accessible"
        
        except Exception as e:
            result['error_message'] = f"GCS validation error: {str(e)}"
        
        return result
    
    # Detection methods for auto-discovery
    async def _detect_from_file_uris(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """🔍 Detect repository from file URIs in job metadata"""
        
        result = {
            'detected': False,
            'repository_url': '',
            'file_path': '',
            'branch': 'main',
            'repository_type': 'unknown',
            'confidence': 0.0,
            'detection_method': 'file_uris'
        }
        
        # Check various file URI fields
        uri_fields = [
            'main_python_file_uri',
            'main_jar_file_uri', 
            'query_file_uri',
            'python_file_uris',
            'jar_file_uris',
            'file_uris'
        ]
        
        for field in uri_fields:
            if field in metadata:
                uri_value = metadata[field]
                
                # Handle both single URIs and lists
                uris = uri_value if isinstance(uri_value, list) else [uri_value]
                
                for uri in uris:
                    if any(platform in uri for platform in ['github.com', 'gitlab.com', 'bitbucket.org']):
                        # Direct Git repository URI
                        result['detected'] = True
                        result['repository_url'] = self._extract_repo_url_from_uri(uri)
                        result['file_path'] = self._extract_file_path_from_uri(uri)
                        result['repository_type'] = self._detect_repository_type(uri)
                        result['confidence'] = 0.9
                        return result
                    
                    elif uri.startswith('gs://'):
                        # GCS URI - might contain repository info
                        repo_info = await self._analyze_gcs_uri_for_repo(uri)
                        if repo_info['detected']:
                            result.update(repo_info)
                            result['confidence'] = 0.7
                            return result
        
        return result
    
    async def _detect_from_job_labels(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """🏷️ Detect repository from job labels"""
        
        result = {
            'detected': False,
            'repository_url': '',
            'file_path': '',
            'branch': 'main',
            'repository_type': 'unknown',
            'confidence': 0.0,
            'detection_method': 'job_labels'
        }
        
        labels = metadata.get('labels', {})
        
        # Check for common repository label patterns
        repo_label_keys = [
            'repository', 'repo', 'git-repo', 'source-repo',
            'github-repo', 'gitlab-repo', 'bitbucket-repo'
        ]
        
        for key in repo_label_keys:
            if key in labels:
                repo_url = labels[key]
                if self._is_valid_repo_url(repo_url):
                    result['detected'] = True
                    result['repository_url'] = repo_url
                    result['repository_type'] = self._detect_repository_type(repo_url)
                    result['confidence'] = 0.8
                    
                    # Look for file path in labels
                    file_keys = ['file-path', 'main-file', 'entry-point']
                    for file_key in file_keys:
                        if file_key in labels:
                            result['file_path'] = labels[file_key]
                            break
                    
                    return result
        
        return result
    
    async def _detect_from_environment_vars(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """🌍 Detect repository from environment variables"""
        
        result = {
            'detected': False,
            'repository_url': '',
            'file_path': '',
            'branch': 'main',
            'repository_type': 'unknown',
            'confidence': 0.0,
            'detection_method': 'environment_vars'
        }
        
        # Check job properties for environment variables
        properties = metadata.get('properties', {})
        
        env_keys = [
            'spark.executorEnv.GIT_REPO',
            'spark.executorEnv.REPOSITORY_URL',
            'spark.driverEnv.GIT_REPO',
            'spark.driverEnv.REPOSITORY_URL'
        ]
        
        for key in env_keys:
            if key in properties:
                repo_url = properties[key]
                if self._is_valid_repo_url(repo_url):
                    result['detected'] = True
                    result['repository_url'] = repo_url
                    result['repository_type'] = self._detect_repository_type(repo_url)
                    result['confidence'] = 0.6
                    return result
        
        return result
    
    async def _detect_from_cluster_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """🖥️ Detect repository from cluster metadata"""
        
        result = {
            'detected': False,
            'repository_url': '',
            'file_path': '',
            'branch': 'main',
            'repository_type': 'unknown',
            'confidence': 0.0,
            'detection_method': 'cluster_metadata'
        }
        
        # This would require additional cluster API calls
        # For now, return empty result
        return result
    
    async def _detect_from_naming_patterns(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """📝 Detect repository from naming patterns"""
        
        result = {
            'detected': False,
            'repository_url': '',
            'file_path': '',
            'branch': 'main',
            'repository_type': 'unknown',
            'confidence': 0.0,
            'detection_method': 'naming_patterns'
        }
        
        # Analyze job name for repository hints
        job_name = metadata.get('job_name', '')
        
        # Common patterns: team-project-job, project-environment-job
        naming_patterns = [
            r'([a-zA-Z0-9-]+)-([a-zA-Z0-9-]+)-job',
            r'([a-zA-Z0-9-]+)-([a-zA-Z0-9-]+)-pipeline',
            r'([a-zA-Z0-9-]+)-([a-zA-Z0-9-]+)-etl'
        ]
        
        import re
        for pattern in naming_patterns:
            match = re.match(pattern, job_name)
            if match:
                team_or_project = match.group(1)
                project_or_component = match.group(2)
                
                # Try to construct likely repository URLs
                likely_repos = [
                    f"https://github.com/{team_or_project}/{project_or_component}",
                    f"https://github.com/{team_or_project}/{job_name}",
                    f"https://gitlab.com/{team_or_project}/{project_or_component}",
                    f"https://gitlab.com/{team_or_project}/{job_name}"
                ]
                
                # This would require validation, but for now just return the most likely
                result['detected'] = True
                result['repository_url'] = likely_repos[0]
                result['repository_type'] = 'github'
                result['confidence'] = 0.3  # Low confidence for naming patterns
                break
        
        return result
    
    def _is_valid_repo_url(self, url: str) -> bool:
        """✅ Check if URL looks like a valid repository URL"""
        
        if not url:
            return False
        
        valid_patterns = [
            'github.com',
            'gitlab.com', 
            'bitbucket.org',
            'source.developers.google.com'
        ]
        
        return any(pattern in url.lower() for pattern in valid_patterns)
    
    def _extract_repo_url_from_uri(self, uri: str) -> str:
        """🔗 Extract repository URL from file URI"""
        
        if 'github.com' in uri:
            # Extract repo URL from GitHub file URI
            parts = uri.split('/')
            if len(parts) >= 5:
                return f"https://github.com/{parts[3]}/{parts[4]}"
        
        elif 'gitlab.com' in uri:
            # Extract repo URL from GitLab file URI
            parts = uri.split('/')
            if len(parts) >= 5:
                return f"https://gitlab.com/{parts[3]}/{parts[4]}"
        
        elif 'bitbucket.org' in uri:
            # Extract repo URL from Bitbucket file URI
            parts = uri.split('/')
            if len(parts) >= 5:
                return f"https://bitbucket.org/{parts[3]}/{parts[4]}"
        
        return uri
    
    def _extract_file_path_from_uri(self, uri: str) -> str:
        """📄 Extract file path from repository URI"""
        
        if any(platform in uri for platform in ['github.com', 'gitlab.com', 'bitbucket.org']):
            parts = uri.split('/')
            if len(parts) > 7:  # Skip protocol, domain, user, repo, blob/tree, branch
                return '/'.join(parts[7:])
        
        return ''
    
    async def _analyze_gcs_uri_for_repo(self, uri: str) -> Dict[str, Any]:
        """📦 Analyze GCS URI for repository information"""
        
        result = {
            'detected': False,
            'repository_url': uri,
            'file_path': '',
            'branch': 'main',
            'repository_type': 'gcs',
            'confidence': 0.0
        }
        
        # Extract bucket and path
        bucket_path = uri.replace('gs://', '')
        parts = bucket_path.split('/')
        
        if len(parts) > 1:
            result['file_path'] = '/'.join(parts[1:])
            result['detected'] = True
            result['confidence'] = 0.5  # Medium confidence for GCS
        
        return result
    
    async def extract_repository_metadata(self, repository_url: str, branch: str = "main") -> Dict[str, Any]:
        """🔍 Extract comprehensive repository metadata"""
        
        metadata = {
            'languages': {},
            'frameworks': [],
            'dependencies': [],
            'file_structure': {},
            'last_commit': None,
            'contributors': 0,
            'repository_size': 0
        }
        
        try:
            repo_type = self._detect_repository_type(repository_url)
            
            if repo_type == 'github':
                metadata = await self._extract_github_metadata(repository_url, branch, metadata)
            elif repo_type == 'gitlab':
                metadata = await self._extract_gitlab_metadata(repository_url, branch, metadata)
            elif repo_type == 'bitbucket':
                metadata = await self._extract_bitbucket_metadata(repository_url, branch, metadata)
                
        except Exception as e:
            logger.error(f"❌ Failed to extract repository metadata: {str(e)}")
        
        return metadata
    
    async def _extract_github_metadata(self, repo_url: str, branch: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """🐙 Extract GitHub-specific metadata"""
        
        try:
            parts = repo_url.replace('https://github.com/', '').split('/')
            owner, repo = parts[0], parts[1].replace('.git', '')
            
            headers = {}
            if hasattr(settings, 'GITHUB_TOKEN') and settings.GITHUB_TOKEN:
                headers['Authorization'] = f'token {settings.GITHUB_TOKEN}'
            
            async with self.client as client:
                # Get languages
                lang_response = await client.get(
                    f"https://api.github.com/repos/{owner}/{repo}/languages",
                    headers=headers
                )
                if lang_response.status_code == 200:
                    metadata['languages'] = await lang_response.json()
                
                # Get repository details
                repo_response = await client.get(
                    f"https://api.github.com/repos/{owner}/{repo}",
                    headers=headers
                )
                if repo_response.status_code == 200:
                    repo_data = await repo_response.json()
                    metadata['repository_size'] = repo_data.get('size', 0)
                    metadata['contributors'] = repo_data.get('subscribers_count', 0)
                
                # Get recent commits
                commits_response = await client.get(
                    f"https://api.github.com/repos/{owner}/{repo}/commits?sha={branch}&per_page=1",
                    headers=headers
                )
                if commits_response.status_code == 200:
                    commits = await commits_response.json()
                    if commits:
                        metadata['last_commit'] = commits[0].get('commit', {})
                
                # Detect frameworks from file contents
                metadata['frameworks'] = await self._detect_frameworks_from_files(
                    owner, repo, branch, headers
                )
                
        except Exception as e:
            logger.error(f"❌ GitHub metadata extraction failed: {str(e)}")
        
        return metadata
    
    async def _detect_frameworks_from_files(self, owner: str, repo: str, branch: str, headers: Dict[str, str]) -> List[str]:
        """🔍 Detect frameworks from repository files"""
        
        frameworks = []
        framework_indicators = {
            'requirements.txt': ['python', 'flask', 'django', 'fastapi'],
            'package.json': ['node', 'react', 'vue', 'angular', 'express'],
            'pom.xml': ['java', 'spring', 'maven'],
            'build.gradle': ['java', 'spring', 'gradle'],
            'Cargo.toml': ['rust'],
            'go.mod': ['go'],
            'composer.json': ['php', 'laravel', 'symfony']
        }
        
        try:
            async with self.client as client:
                for filename, indicators in framework_indicators.items():
                    response = await client.get(
                        f"https://api.github.com/repos/{owner}/{repo}/contents/{filename}?ref={branch}",
                        headers=headers
                    )
                    
                    if response.status_code == 200:
                        frameworks.extend(indicators)
                        
                        # Parse file content for more specific frameworks
                        file_data = await response.json()
                        if 'content' in file_data:
                            import base64
                            content = base64.b64decode(file_data['content']).decode('utf-8')
                            frameworks.extend(self._parse_file_for_frameworks(filename, content))
                            
        except Exception as e:
            logger.error(f"❌ Framework detection failed: {str(e)}")
        
        return list(set(frameworks))  # Remove duplicates
    
    def _parse_file_for_frameworks(self, filename: str, content: str) -> List[str]:
        """📝 Parse file content for framework indicators"""
        
        frameworks = []
        content_lower = content.lower()
        
        # Python frameworks
        if filename == 'requirements.txt':
            if 'django' in content_lower:
                frameworks.append('Django')
            if 'flask' in content_lower:
                frameworks.append('Flask')
            if 'fastapi' in content_lower:
                frameworks.append('FastAPI')
            if 'pyspark' in content_lower:
                frameworks.append('PySpark')
            if 'apache-beam' in content_lower:
                frameworks.append('Apache Beam')
        
        # JavaScript frameworks
        elif filename == 'package.json':
            if 'react' in content_lower:
                frameworks.append('React')
            if 'next' in content_lower:
                frameworks.append('Next.js')
            if 'vue' in content_lower:
                frameworks.append('Vue.js')
            if 'angular' in content_lower:
                frameworks.append('Angular')
        
        # Java frameworks
        elif filename in ['pom.xml', 'build.gradle']:
            if 'spring' in content_lower:
                frameworks.append('Spring')
            if 'spark' in content_lower:
                frameworks.append('Apache Spark')
        
        return frameworks

    async def _extract_gitlab_metadata(self, repo_url: str, branch: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """🦊 Extract GitLab-specific metadata"""
        # Similar implementation for GitLab API
        return metadata
    
    async def _extract_bitbucket_metadata(self, repo_url: str, branch: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """🪣 Extract Bitbucket-specific metadata"""  
        # Similar implementation for Bitbucket API
        return metadata

    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()

    async def fetch_file_content(self, repository_url: str, file_path: str, branch: str = "main") -> Optional[str]:
        """🔄 Fetch actual file content from repository"""
        
        try:
            repo_type = self._detect_repository_type(repository_url)
            
            if repo_type == 'github':
                return await self._fetch_github_file(repository_url, file_path, branch)
            elif repo_type == 'gitlab':
                return await self._fetch_gitlab_file(repository_url, file_path, branch)
            elif repo_type == 'bitbucket':
                return await self._fetch_bitbucket_file(repository_url, file_path, branch)
            elif repo_type == 'gcs':
                return await self._fetch_gcs_file(repository_url, file_path)
            else:
                logger.error(f"❌ Unsupported repository type: {repo_type}")
                return None
                
        except Exception as e:
            logger.error(f"❌ Failed to fetch file content from {repository_url}: {str(e)}")
            return None
    
    async def _fetch_github_file(self, repository_url: str, file_path: str, branch: str) -> Optional[str]:
        """🐙 Fetch file content from GitHub"""
        
        try:
            parts = repository_url.replace('https://github.com/', '').replace('.git', '').split('/')
            owner, repo = parts[0], parts[1]
            
            headers = {}
            if hasattr(settings, 'GITHUB_TOKEN') and settings.GITHUB_TOKEN:
                headers['Authorization'] = f'token {settings.GITHUB_TOKEN}'
            
            url = f"https://api.github.com/repos/{owner}/{repo}/contents/{file_path}"
            params = {"ref": branch}
            
            response = await self.client.get(url, headers=headers, params=params)
            if response.status_code == 200:
                file_data = response.json()
                
                if 'content' in file_data:
                    import base64
                    content = base64.b64decode(file_data['content']).decode('utf-8')
                    logger.info(f"✅ Successfully fetched {file_path} from GitHub")
                    return content
                else:
                    logger.warning(f"⚠️ No content field in GitHub response for {file_path}")
                    return None
            else:
                logger.error(f"❌ GitHub API error {response.status_code} for {file_path}")
                return None
                    
        except Exception as e:
            logger.error(f"❌ GitHub file fetch error: {str(e)}")
            return None
    
    async def _fetch_gitlab_file(self, repository_url: str, file_path: str, branch: str) -> Optional[str]:
        """🦊 Fetch file content from GitLab"""
        
        try:
            project_path = repository_url.replace('https://gitlab.com/', '').replace('.git', '')
            
            headers = {}
            if hasattr(settings, 'GITLAB_TOKEN') and settings.GITLAB_TOKEN:
                headers['PRIVATE-TOKEN'] = settings.GITLAB_TOKEN
            
            encoded_project = project_path.replace('/', '%2F')
            encoded_file_path = file_path.replace('/', '%2F')
            url = f"https://gitlab.com/api/v4/projects/{encoded_project}/repository/files/{encoded_file_path}/raw"
            params = {"ref": branch}
            
            response = await self.client.get(url, headers=headers, params=params)
            if response.status_code == 200:
                content = response.text
                logger.info(f"✅ Successfully fetched {file_path} from GitLab")
                return content
            else:
                logger.error(f"❌ GitLab API error {response.status_code} for {file_path}")
                return None
                    
        except Exception as e:
            logger.error(f"❌ GitLab file fetch error: {str(e)}")
            return None
    
    async def _fetch_bitbucket_file(self, repository_url: str, file_path: str, branch: str) -> Optional[str]:
        """🪣 Fetch file content from Bitbucket"""
        
        try:
            workspace_repo = repository_url.replace('https://bitbucket.org/', '').replace('.git', '')
            
            headers = {}
            if hasattr(settings, 'BITBUCKET_TOKEN') and settings.BITBUCKET_TOKEN:
                headers['Authorization'] = f'Bearer {settings.BITBUCKET_TOKEN}'
            
            url = f"https://api.bitbucket.org/2.0/repositories/{workspace_repo}/src/{branch}/{file_path}"
            
            response = await self.client.get(url, headers=headers)
            if response.status_code == 200:
                content = response.text
                logger.info(f"✅ Successfully fetched {file_path} from Bitbucket")
                return content
            else:
                logger.error(f"❌ Bitbucket API error {response.status_code} for {file_path}")
                return None
                    
        except Exception as e:
            logger.error(f"❌ Bitbucket file fetch error: {str(e)}")
            return None
    
    async def _fetch_gcs_file(self, repository_url: str, file_path: str) -> Optional[str]:
        """📦 Fetch file content from Google Cloud Storage"""
        
        try:
            from google.cloud import storage
            from google.oauth2 import service_account
            import json
            
            # Initialize GCS client
            credentials = None
            if hasattr(settings, 'GOOGLE_CLOUD_CREDENTIALS') and settings.GOOGLE_CLOUD_CREDENTIALS:
                credentials = service_account.Credentials.from_service_account_info(
                    json.loads(settings.GOOGLE_CLOUD_CREDENTIALS)
                )
            
            storage_client = storage.Client(credentials=credentials)
            
            # Parse GCS URL
            bucket_name = repository_url.replace('gs://', '').split('/')[0]
            blob_path = '/'.join(repository_url.replace('gs://', '').split('/')[1:]) + '/' + file_path
            
            bucket = storage_client.bucket(bucket_name)
            blob = bucket.blob(blob_path)
            
            if blob.exists():
                content = blob.download_as_text()
                logger.info(f"✅ Successfully fetched {file_path} from GCS")
                return content
            else:
                logger.warning(f"⚠️ File {file_path} not found in GCS bucket {bucket_name}")
                return None
                
        except Exception as e:
            logger.error(f"❌ GCS file fetch error: {str(e)}")
            return None
