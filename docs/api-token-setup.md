# Repository API Token Setup Guide

## Overview
To enable full repository linking functionality including private repositories, you need to configure API tokens for the supported platforms.

## Required Tokens

### 1. GitHub Personal Access Token
1. Go to GitHub Settings → Developer settings → Personal access tokens → Tokens (classic)
2. Generate new token with these scopes:
   - `repo` (Full control of private repositories)
   - `read:org` (Read org and team membership)
3. Copy the token and add to `.env`:
   ```
   GITHUB_TOKEN=ghp_your_actual_token_here
   ```

### 2. GitLab Access Token
1. Go to GitLab Profile → Access Tokens
2. Create token with these scopes:
   - `api` (Access the authenticated user's API)
   - `read_repository` (Read repository)
3. Copy the token and add to `.env`:
   ```
   GITLAB_TOKEN=glpat_your_actual_token_here
   ```

### 3. Bitbucket App Password
1. Go to Bitbucket Account Settings → App passwords
2. Create app password with these permissions:
   - `Repositories: Read`
   - `Account: Read`
3. Copy the password and add to `.env`:
   ```
   BITBUCKET_TOKEN=your_app_password_here
   ```

### 4. Google Cloud Service Account (for GCS repositories)
1. Create a service account in Google Cloud Console
2. Grant these roles:
   - `Storage Object Viewer`
   - `Storage Bucket Reader`
3. Generate JSON key and add to `.env` as single line:
   ```
   GOOGLE_CLOUD_CREDENTIALS='{"type":"service_account","project_id":"...","private_key_id":"...","private_key":"-----BEGIN PRIVATE KEY-----\\n...\\n-----END PRIVATE KEY-----\\n","client_email":"...","client_id":"...","auth_uri":"...","token_uri":"...","auth_provider_x509_cert_url":"...","client_x509_cert_url":"..."}'
   ```

## Testing Configuration

After setting up tokens, test the configuration:

1. **Test API Access:**
   ```bash
   cd backend
   python -c "
   from app.core.config import settings
   print(f'GitHub Token: {\"✓\" if settings.GITHUB_TOKEN else \"✗\"}')
   print(f'GitLab Token: {\"✓\" if settings.GITLAB_TOKEN else \"✗\"}')
   print(f'Bitbucket Token: {\"✓\" if settings.BITBUCKET_TOKEN else \"✗\"}')
   print(f'GCP Credentials: {\"✓\" if settings.GOOGLE_CLOUD_CREDENTIALS else \"✗\"}')
   "
   ```

2. **Test Repository Validation:**
   Use the repository validation endpoint to test private repository access:
   ```bash
   curl -X POST "http://localhost:8000/api/jobs/repository/validate" \
     -H "Content-Type: application/json" \
     -d '{
       "repository_url": "https://github.com/your-org/private-repo",
       "branch": "main"
     }'
   ```

## Security Notes

- **Never commit tokens to version control**
- Store tokens in environment variables or secure secret management
- Use minimal required permissions for each token
- Regularly rotate tokens for security
- Consider using GitHub Apps or OAuth for production environments

## Troubleshooting

### Common Issues:

1. **403 Forbidden**: Token lacks required permissions
   - Solution: Check token scopes/permissions

2. **401 Unauthorized**: Invalid or expired token
   - Solution: Regenerate token and update configuration

3. **Rate Limiting**: Too many API requests
   - Solution: Implement proper caching and request throttling

4. **Private Repository Access**: "Repository not found" for private repos
   - Solution: Ensure token has access to the specific repository/organization

## Feature Impact

| Feature | Public Repos | Private Repos (with tokens) |
|---------|-------------|------------------------------|
| Repository Validation | ✅ | ✅ |
| Auto-detection | ✅ | ✅ |
| File Existence Check | ✅ | ✅ |
| Metadata Extraction | Limited | Full |
| Framework Detection | Limited | Full |

## Production Recommendations

1. Use environment-specific configurations
2. Implement token rotation strategy
3. Monitor API rate limits
4. Set up alerting for token expiration
5. Use secure secret management (AWS Secrets Manager, HashiCorp Vault, etc.)
