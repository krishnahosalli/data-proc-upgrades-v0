"""Add LLM provider configuration tables

Revision ID: add_llm_config_tables
Revises: previous_migration
Create Date: 2024-01-15 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = 'add_llm_config_tables'
down_revision = 'previous_migration'  # Update with actual previous migration
branch_labels = None
depends_on = None


def upgrade():
    # Create LLM provider config table
    op.create_table(
        'llm_provider_configs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, primary_key=True),
        sa.Column('provider_name', sa.String(length=50), nullable=False, unique=True, index=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, default=True),
        sa.Column('is_primary', sa.Boolean(), nullable=False, default=False),
        sa.Column('is_secondary', sa.Boolean(), nullable=False, default=False),
        sa.Column('priority_order', sa.Integer(), nullable=False, default=0),
        sa.Column('model_name', sa.String(length=100), nullable=False),
        sa.Column('max_tokens', sa.Integer(), nullable=False, default=4000),
        sa.Column('temperature', sa.Float(), nullable=False, default=0.1),
        sa.Column('timeout_seconds', sa.Integer(), nullable=False, default=60),
        sa.Column('max_retries', sa.Integer(), nullable=False, default=3),
        sa.Column('min_confidence_threshold', sa.Float(), nullable=False, default=0.7),
        sa.Column('max_complexity_threshold', sa.Float(), nullable=False, default=0.8),
        sa.Column('criticality_levels', postgresql.JSONB(), default=["high", "critical"]),
        sa.Column('cost_per_1k_tokens', sa.Float(), nullable=False, default=0.0),
        sa.Column('daily_token_limit', sa.Integer(), nullable=True),
        sa.Column('requests_per_minute', sa.Integer(), nullable=False, default=60),
        sa.Column('api_config', postgresql.JSONB(), default={}),
        sa.Column('created_at', sa.DateTime(), nullable=False, default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, default=sa.func.now()),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create indexes
    op.create_index('ix_llm_provider_configs_provider_name', 'llm_provider_configs', ['provider_name'])
    op.create_index('ix_llm_provider_configs_is_enabled', 'llm_provider_configs', ['is_enabled'])
    op.create_index('ix_llm_provider_configs_priority_order', 'llm_provider_configs', ['priority_order'])
    
    # Create LLM usage log table
    op.create_table(
        'llm_usage_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, primary_key=True),
        sa.Column('provider_name', sa.String(length=50), nullable=False, index=True),
        sa.Column('model_name', sa.String(length=100), nullable=False),
        sa.Column('operation_type', sa.String(length=50), nullable=False),
        sa.Column('job_id', postgresql.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column('tokens_used', sa.Integer(), nullable=False),
        sa.Column('response_time_ms', sa.Integer(), nullable=False),
        sa.Column('success', sa.Boolean(), nullable=False),
        sa.Column('confidence_score', sa.Float(), nullable=True),
        sa.Column('estimated_cost', sa.Float(), nullable=False),
        sa.Column('request_metadata', postgresql.JSONB(), default={}),
        sa.Column('error_details', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, default=sa.func.now(), index=True),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create indexes for usage logs
    op.create_index('ix_llm_usage_logs_provider_name', 'llm_usage_logs', ['provider_name'])
    op.create_index('ix_llm_usage_logs_job_id', 'llm_usage_logs', ['job_id'])
    op.create_index('ix_llm_usage_logs_user_id', 'llm_usage_logs', ['user_id'])
    op.create_index('ix_llm_usage_logs_created_at', 'llm_usage_logs', ['created_at'])
    op.create_index('ix_llm_usage_logs_operation_type', 'llm_usage_logs', ['operation_type'])
    
    # Insert default configurations
    op.execute("""
        INSERT INTO llm_provider_configs (
            id, provider_name, is_enabled, is_primary, is_secondary, priority_order,
            model_name, max_tokens, temperature, timeout_seconds, max_retries,
            min_confidence_threshold, max_complexity_threshold, criticality_levels,
            cost_per_1k_tokens, requests_per_minute, api_config, created_at, updated_at
        ) VALUES 
        (
            gen_random_uuid(), 'openai', true, true, false, 1,
            'gpt-4-turbo-preview', 4000, 0.1, 60, 3,
            0.7, 0.8, '["high", "critical"]',
            0.03, 60, '{}', now(), now()
        ),
        (
            gen_random_uuid(), 'anthropic', true, false, true, 2,
            'claude-3-5-sonnet-20241022', 4000, 0.1, 60, 3,
            0.7, 0.8, '["high", "critical"]',
            0.015, 60, '{}', now(), now()
        ),
        (
            gen_random_uuid(), 'google', false, false, false, 3,
            'gemini-1.5-pro', 4000, 0.1, 60, 3,
            0.7, 0.8, '["high", "critical"]',
            0.01, 60, '{}', now(), now()
        ),
        (
            gen_random_uuid(), 'groq', false, false, false, 4,
            'llama-3.1-70b-versatile', 4000, 0.1, 60, 3,
            0.7, 0.8, '["high", "critical"]',
            0.005, 60, '{}', now(), now()
        );
    """)


def downgrade():
    # Drop tables
    op.drop_table('llm_usage_logs')
    op.drop_table('llm_provider_configs')