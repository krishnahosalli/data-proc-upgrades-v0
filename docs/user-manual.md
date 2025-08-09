# Dataproc Upgrade Platform - User Manual

## Table of Contents
1. [Getting Started](#getting-started)
2. [Dashboard Overview](#dashboard-overview)
3. [Job Management](#job-management)
4. [Running Upgrades](#running-upgrades)
5. [Parity Validation](#parity-validation)
6. [Pull Request Management](#pull-request-management)
7. [Bulk Operations](#bulk-operations)
8. [Analytics & Reporting](#analytics--reporting)
9. [Troubleshooting](#troubleshooting)

## Getting Started

### Accessing the Platform
1. Navigate to the platform URL (e.g., `https://dataproc-upgrade.yourcompany.com`)
2. Log in with your corporate credentials
3. You'll be redirected to the main dashboard

### User Roles
- **User**: Can view jobs, run upgrades, create PRs
- **Admin**: Full access including user management and system settings
- **Viewer**: Read-only access to jobs and reports

## Dashboard Overview

The dashboard provides a high-level view of your Dataproc ecosystem:

### Key Metrics Cards
- **Total Jobs**: Number of discovered Dataproc jobs
- **Pending Upgrades**: Jobs ready for version upgrades
- **Completed Upgrades**: Successfully upgraded jobs
- **Active Users**: Current platform users

### Quick Actions
- **View Jobs**: Navigate to job inventory
- **Start Upgrade**: Begin upgrade process
- **View Reports**: Access analytics dashboard

### Recent Activity
Shows latest platform activities including:
- Job discoveries
- Upgrade completions
- PR creations
- User actions

## Job Management

### Discovering Jobs

#### Automatic Discovery
The platform automatically discovers Dataproc jobs from your GCP projects:
1. Jobs are scanned every 24 hours
2. New jobs appear with status "DISCOVERED"
3. Metadata is extracted including versions, dependencies, and configurations

#### Manual Job Addition
To manually add a job:
1. Go to **Jobs** → **Add Job**
2. Fill in required fields:
   - **Name**: Descriptive job name
   - **Description**: Purpose and functionality
   - **Team**: Owning team
   - **Project**: GCP project ID
   - **Repository URL**: Git repository location
   - **File Path**: Path to main job file
   - **Current Version**: Current Dataproc version

### Job Details Page

Each job has a detailed view with tabs:

#### Overview Tab
- Basic information (name, description, team)
- Version information (current, target)
- Repository details
- Last run information

#### Dependencies Tab
- Language detection (Python, Scala, Java)
- Dependency list with versions
- Compatibility issues
- Upgrade recommendations

#### History Tab
- Previous upgrade attempts
- Success/failure status
- Execution logs
- Performance metrics

### Job Filtering and Search

Use the filters to find specific jobs:
- **Search**: Text search across job names and descriptions
- **Status**: Filter by job status (Discovered, Ready, Upgrading, etc.)
- **Team**: Filter by owning team
- **Version**: Filter by current Dataproc version
- **Project**: Filter by GCP project

## Running Upgrades

### Prerequisites
Before running an upgrade:
1. Job must be in "DISCOVERED" or "READY_FOR_UPGRADE" status
2. Target version must be specified
3. Repository access must be configured

### Starting an Upgrade

1. **Navigate to Job**: Go to the job details page
2. **Click "Execute Upgrade"**: This opens the upgrade configuration page
3. **Configure Upgrade**:
   - **Target Version**: Enter desired Dataproc version (e.g., "3.5.0")
   - **Validate Before Deploy**: Check to run validation tests
   - **Auto-Deploy**: Check to automatically deploy if validation passes

4. **Review Process**: The upgrade follows these stages:
   - **Analysis**: Code and dependency analysis
   - **Transform**: AI-powered code transformation
   - **Validate**: Optional validation testing
   - **Deploy**: Manual or automatic deployment

5. **Click "Start Upgrade"**: The upgrade begins immediately

### User Confirmation & Safety Controls

The platform provides multiple safety controls and confirmation points:

#### 1. Pre-Upgrade Confirmation
- **Manual Start Required**: Upgrades never start automatically - you must explicitly click "Start Upgrade"
- **Configuration Review**: You review and confirm all upgrade settings before execution
- **Impact Assessment**: The platform shows estimated complexity and risk level

#### 2. Staged Execution with Checkpoints
The upgrade process has built-in safety checkpoints:

**Analysis Stage**: 
- Reviews code and dependencies
- Shows compatibility assessment
- **Checkpoint**: You can cancel if analysis reveals high complexity

**Transform Stage**:
- AI generates upgraded code
- **Checkpoint**: You can review the transformed code before proceeding
- Shows detailed diff of all changes
- Provides rationale for each modification

**Validation Stage** (if enabled):
- Runs automated tests on transformed code
- **Checkpoint**: Upgrade stops if validation fails
- You can review validation results and decide to proceed or abort

**Deploy Stage**:
- **Manual Deploy**: By default, requires manual confirmation
- **Auto-Deploy**: Only if explicitly enabled and validation passes

#### 3. Branch-Based Safety

**No Direct Production Changes**: The platform NEVER modifies your production code directly.

**Branch Workflow**:
1. **New Branch Creation**: Creates a new branch (e.g., `dataproc-upgrade-job-name-timestamp`)
2. **Code Changes**: All upgraded code goes to the new branch
3. **Pull Request**: Creates PR from upgrade branch to your main branch
4. **Team Review**: Your team reviews the PR before merging
5. **Manual Merge**: You control when changes go to production

**Example Branch Names**:
- `dataproc-upgrade-analytics-job-20250106-143022`
- `dataproc-upgrade-etl-pipeline-20250106-143155`

### Monitoring Upgrade Progress

The upgrade run page shows:
- **Current Stage**: Which step is executing
- **Progress Bar**: Completion percentage
- **Logs**: Real-time execution logs
- **Status Updates**: Success/failure notifications

### Upgrade Stages Explained

#### 1. Analysis Stage
- Scans source code for compatibility issues
- Identifies deprecated APIs and functions
- Analyzes dependencies and versions
- Estimates upgrade complexity

#### 2. Transform Stage
- Uses Claude AI to transform code
- Updates deprecated function calls
- Modifies configuration files
- Generates upgrade rationale

#### 3. Validate Stage (Optional)
- Runs syntax validation
- Checks for compilation errors
- Performs basic functionality tests
- Compares with original code

#### 4. Deploy Stage
- Creates deployment artifacts
- Updates job configurations
- Applies changes to target environment
- Verifies deployment success

## Parity Validation

Parity validation ensures your upgraded job produces the same results as the original.

### Starting Parity Validation

1. **Prerequisites**: Upgrade must be completed successfully
2. **Navigate**: Go to job run details → "Validate" tab
3. **Configure Validation**:
   - **Data Validation**: Set row count and quality thresholds
   - **Performance Validation**: Set execution time limits
   - **Schema Validation**: Configure column difference tolerance
   - **Business Validation**: Custom business rule checks

### Validation Configuration

#### Data Validation Settings
- **Row Count Threshold**: Maximum allowed row difference (default: 50)
- **Quality Threshold**: Minimum data quality score (default: 0.9)
- **Sample Size**: Number of rows to compare (default: 10,000)

#### Performance Validation Settings
- **Execution Time Threshold**: Max allowed time difference (default: 20%)
- **Memory Threshold**: Max allowed memory difference (default: 30%)

#### Schema Validation Settings
- **Column Difference Threshold**: Max allowed column count difference (default: 1)

### Understanding Validation Results

The validation report includes:
- **Overall Score**: Combined validation score (0-100%)
- **Individual Scores**: Scores for each validation type
- **Errors**: Critical issues that must be addressed
- **Warnings**: Non-critical issues for review
- **Recommendations**: Suggested improvements

### Validation Status
- **PASSED**: All validations successful, safe to deploy
- **FAILED**: Critical issues found, review required
- **RUNNING**: Validation in progress
- **PENDING**: Validation queued

## Pull Request Management

### Creating Pull Requests

After a successful upgrade:
1. **Navigate**: Go to upgrade run details → "Pull Requests" tab
2. **Click "Create PR"**
3. **Configure PR**:
   - **Repository**: Enter owner/repo-name format
   - **Base Branch**: Select target branch (usually 'main')
   - **Auto-merge**: Enable automatic merging if validation passes

### PR Content

The platform automatically generates:
- **Title**: Descriptive upgrade title
- **Description**: Detailed upgrade summary including:
  - Version changes
  - Code modifications
  - Rationale for changes
  - Testing results
- **Diff Summary**: Overview of file changes

### PR Workflow & Safety

The platform follows a safe, branch-based workflow:

#### 1. Branch Creation
- **Unique Branch**: Each upgrade gets its own branch
- **Naming Convention**: `dataproc-upgrade-{job-name}-{timestamp}`
- **Base Branch**: Branches from your specified base (usually `main`)

#### 2. Code Upload
- **Transformed Code**: Only the AI-upgraded code is uploaded
- **File Preservation**: Original files remain untouched
- **Change Tracking**: Full diff available for review

#### 3. Pull Request Creation
- **Automated PR**: Platform creates PR with detailed description
- **Review Assignment**: Can auto-assign team members for review
- **Status Checks**: Integrates with your existing CI/CD pipeline

#### 4. Review Process
- **Team Review**: Your team reviews all changes
- **Discussion**: Comment and discuss changes in the PR
- **Approval Required**: Follows your repository's approval rules
- **CI/CD Integration**: Your existing tests run automatically

#### 5. Merge Control
- **Manual Merge**: You decide when to merge (unless auto-merge enabled)
- **Merge Options**: Squash, merge commit, or rebase based on your preferences
- **Rollback Capability**: Easy to revert if issues arise

#### 6. Auto-Merge (Optional)
If enabled, auto-merge only occurs when:
- ✅ All validation tests pass
- ✅ All required reviews approved
- ✅ All CI/CD checks pass
- ✅ No merge conflicts exist

**Safety Note**: Even with auto-merge enabled, you can always revert changes through standard Git operations.

### Managing PRs

From the job's PR page you can:
- **View PR Details**: See status, reviewers, checks
- **Update PR**: Modify title, description
- **Sync Status**: Refresh PR status from GitHub/GitLab
- **Close PR**: Close with reason if needed

## Bulk Operations

For managing multiple jobs simultaneously:

### Accessing Bulk Operations
1. Go to **Jobs** → **Bulk Operations**
2. Select jobs using checkboxes
3. Choose operation type

### Bulk Upgrade
1. **Select Jobs**: Choose jobs for upgrade
2. **Set Target Version**: Enter common target version
3. **Configure Options**:
   - Validate before deploy
   - Auto-deploy settings
   - Stagger starts (recommended for large batches)
4. **Start Bulk Upgrade**: Monitor progress in batch status

### Bulk Update
Update job metadata for multiple jobs:
- **Team**: Change owning team
- **Project**: Update GCP project
- **Target Version**: Set target version
- **Description**: Update descriptions

### Bulk Delete
⚠️ **Warning**: This permanently deletes jobs and their history
1. Select jobs to delete
2. Confirm deletion
3. Jobs are removed from the platform

### Monitoring Bulk Operations

The batch status shows:
- **Progress Percentage**: Overall completion
- **Status Counts**: Jobs by status (pending, running, completed, failed)
- **Individual Job Status**: Detailed per-job progress

## Analytics & Reporting

### Analytics Dashboard

Access comprehensive platform analytics:

#### Usage Trends
- **Daily Upgrade Runs**: Volume over time
- **Success Rate Trends**: Success percentage trends
- **User Activity**: Platform engagement metrics

#### Job Analytics
- **Jobs by Status**: Distribution across statuses
- **Top Teams**: Most active teams
- **Version Distribution**: Current version spread

#### Performance Metrics
- **Stage Performance**: Average execution times
- **Failure Analysis**: Common failure points
- **Queue Metrics**: System performance data

#### User Activity
- **User Engagement**: Individual user statistics
- **Success Rates**: Per-user success metrics
- **Activity Patterns**: Usage patterns over time

### Generating Reports

1. **Select Report Type**:
   - Executive Summary
   - Team Performance
   - Upgrade Analysis

2. **Choose Time Period**: 7, 30, or 90 days

3. **Generate Report**: Downloads JSON report file

### Key Metrics to Monitor

- **Success Rate**: Target >90% for healthy operations
- **Average Upgrade Time**: Monitor for performance degradation
- **PR Merge Rate**: Indicates automation effectiveness
- **User Adoption**: Track platform usage growth

## Troubleshooting

### Common Issues

#### Job Not Discovered
**Problem**: Job doesn't appear in inventory
**Solutions**:
- Verify GCP project access
- Check job is actually running in Dataproc
- Wait for next discovery cycle (24 hours)
- Manually add job if needed

#### Upgrade Fails at Analysis Stage
**Problem**: Cannot analyze job code
**Solutions**:
- Verify repository URL is accessible
- Check file path is correct
- Ensure code is in supported language (Python, Scala, Java)
- Review repository permissions

#### Upgrade Fails at Transform Stage
**Problem**: AI transformation fails
**Solutions**:
- Check Claude API key configuration
- Verify code complexity isn't too high
- Review error logs for specific issues
- Try upgrading to intermediate version first

#### Parity Validation Fails
**Problem**: Validation shows data differences
**Solutions**:
- Review validation thresholds (may be too strict)
- Check for non-deterministic operations in code
- Verify test data consistency
- Review business logic changes

#### PR Creation Fails
**Problem**: Cannot create pull request
**Solutions**:
- Verify GitHub/GitLab token permissions
- Check repository exists and is accessible
- Ensure base branch exists
- Review repository settings

### Safety & Recovery

#### Upgrade Safety Guarantees

**No Production Impact**: 
- Original code is never modified directly
- All changes go through PR review process
- You maintain full control over when changes are applied

**Easy Rollback**:
- Standard Git revert operations work
- Original code preserved in Git history
- Can create rollback PRs if needed

**Validation Before Deploy**:
- Syntax checking prevents broken code
- Parity validation ensures functional equivalence
- Performance validation catches regressions

#### Recovery Procedures

**If Upgrade Fails**:
1. Review error logs in upgrade run details
2. Original code remains unchanged
3. Can retry upgrade with different settings
4. Can manually fix issues and re-run

**If PR Has Issues**:
1. Close the PR (doesn't affect original code)
2. Make manual fixes in the upgrade branch
3. Update the PR with fixes
4. Or create a new upgrade run

**If Deployed Code Has Issues**:
1. Use Git revert to rollback changes
2. Create hotfix PR if needed
3. Re-run upgrade with lessons learned
4. Platform tracks all changes for audit

#### Audit Trail

The platform maintains complete audit logs:
- **Who**: User who initiated each action
- **What**: Detailed description of changes made
- **When**: Timestamps for all operations
- **Why**: Rationale provided by AI for each change
- **Result**: Success/failure status and metrics

### Getting Help

#### Log Files
Access detailed logs from:
- Upgrade run details page
- System admin panel (admin users)
- Container logs (infrastructure team)

#### Support Channels
- **Internal Help Desk**: For account and access issues
- **Platform Team**: For technical issues and feature requests
- **Documentation**: This manual and API docs

#### Error Codes
Common error codes and meanings:
- **AUTH_001**: Authentication failure
- **REPO_002**: Repository access denied
- **UPGRADE_003**: Transformation failed
- **VALID_004**: Validation threshold exceeded
- **PR_005**: Pull request creation failed

### Best Practices

#### Before Upgrading
1. Ensure comprehensive test coverage
2. Review dependency compatibility
3. Plan for rollback if needed
4. Coordinate with team members

#### During Upgrades
1. Monitor progress actively
2. Review transformation results
3. Run parity validation
4. Test in staging environment first

#### After Upgrades
1. Monitor production performance
2. Review parity validation results
3. Update documentation
4. Share learnings with team

---

## Quick Reference

### Keyboard Shortcuts
- `Ctrl/Cmd + K`: Global search
- `Ctrl/Cmd + B`: Toggle sidebar
- `Esc`: Close modals/dialogs

### Status Meanings
- **DISCOVERED**: Job found, ready for upgrade
- **READY_FOR_UPGRADE**: Analysis complete, can upgrade
- **UPGRADING**: Upgrade in progress
- **COMPLETED**: Upgrade successful
- **FAILED**: Upgrade failed, review needed

### Support Information
- **Platform Version**: Check footer for current version
- **API Documentation**: Available at `/api/docs`
- **Status Page**: Monitor system health
- **Feedback**: Use in-app feedback form

---

*Last Updated: January 2025*
*Version: 1.0*
